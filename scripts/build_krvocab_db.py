#!/usr/bin/env python3
"""
scripts/build_krvocab_db.py
국립국어원 「한국어 교육 어휘 내용 개발(4단계)」 어휘 정보 엑셀 -> CSV / JSON 변환기

사용법 (외부 패키지 불필요, 표준 라이브러리만 사용):
  python scripts/build_krvocab_db.py                # 변환 + 검증 + 저장
  python scripts/build_krvocab_db.py --check-only   # 저장 없이 변환·검증만
  python scripts/build_krvocab_db.py --source X.xlsx --out-dir DIR

출력 (기본 dist/krvocab/, git 추적 제외 폴더):
  krvocab.json        구조화 JSON {meta, entries}
  krvocab.csv         시스템·DB 적재용 (UTF-8, 영문 헤더, 다중값은 '|' 구분)
  krvocab_excel.csv   엑셀 열람용 (UTF-8 BOM, 한글 헤더)
  krvocab_report.json 건수 대조·이상 항목 보고서

설계 원칙:
  - 행 병합·삭제·채우기(forward fill)를 하지 않는다. 빈 셀은 '정보 없음'이라는 원본의 의미다.
  - 원본 오류는 추측해서 고치지 않고 flags 로 표시한다.
  - 저장한 파일을 다시 읽어 원본 셀과 대조하고, 통과해야만 최종 위치로 옮긴다.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = ROOT_DIR / "sources" / "한국어 교육 어휘 내용 개발 어휘 정보.xlsx"
DEFAULT_OUT_DIR = ROOT_DIR / "dist" / "krvocab"

SHEET_NAME = "한국어교육어휘내용개발(4단계)"
HEADER_ROWS = 2
EXPECTED_ROWS = 12019  # 본책 <표21> 종합 어휘의 수(인쇄 쪽수 29)
OFFICIAL_GRADES = {"초급": 2245, "중급": 4571, "고급": 5203}  # 본책 <표21>

# 열 -> (병합 헤더를 펼친 원본 이름, 출력 필드명)
COLUMNS = {
    "A": ("등급", "grade"),
    "B": ("어휘", "headword"),
    "C": ("품사", "pos"),
    "D": ("길잡이말", "guide_word"),
    "E": ("빈도 정보>조남호(2002)", "freq_nam2002"),
    "F": ("빈도 정보>강범모 외(2009)", "freq_kang2009"),
    "G": ("구 구성 정보>연어", "collocations"),
    "H": ("구 구성 정보>관용어", "idioms"),
    "I": ("관련어>유의어1(기초사전)", "synonyms_basic"),
    "J": ("관련어>유의어2(기초사전 외)", "synonyms_extra"),
    "K": ("관련어>반의어1(기초사전)", "antonyms_basic"),
    "L": ("관련어>반의어2(기초사전 외)", "antonyms_extra"),
    "M": ("관련어>상위어", "hypernyms"),
    "N": ("관련어>하위어", "hyponyms"),
    "O": ("관련어>참조어", "see_also"),
    "P": ("관련어>합성어, 파생어", "compounds_derivatives"),
    "Q": ("관련어>큰말/작은말", "big_small_forms"),
    "R": ("관련어>센말/여린말", "strong_soft_forms"),
    "S": ("관련어>본딧말/준말", "full_short_forms"),
    "T": ("관련어>높임/평말", "honorific_plain_forms"),
    "U": ("화용 정보", "usage_note"),
    "V": ("주제·기능>주제·기능", "topics"),
    "W": ("주제·기능>숙달도", "topic_grade"),
    "X": ("의미범주>대범주", "semantic_major"),
    "Y": ("의미범주>소범주", "semantic_minor"),
}
FIELD = {col: field for col, (_, field) in COLUMNS.items()}
FREQ_COLS = "EF"
ITEM_COLS = "GHIJKLMNOPQRST"  # 줄바꿈으로 여러 항목이 들어 있는 열
RELATION_COLS = "IJKLMNOPQRST"
SCALAR_COLS = "ADUWXY"

GRADES = {"초급", "중급", "고급"}
POS = {"명사", "동사", "형용사", "부사", "관형사", "접사", "의존명사", "대명사", "감탄사", "수사", "줄어든 말"}

DOTS = "∙·‧・"  # 원본에 섞여 있는 가운뎃점 4종
SEP_RE = re.compile(rf"\s*[/.{DOTS}]\s*")
FORM_RE = re.compile(r"(-?[가-힣 ]+-?)(\d{2})?")
RELATION_RE = re.compile(r"-?[가-힣 ]+-?(\d{2})?(/-?[가-힣 ]+-?(\d{2})?)*")
LIST_SEP = "|"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

CSV_FIELDS = (
    ["id", "source_row"] + [FIELD[c] for c in "ABCD"] + ["sense_no", "sense_count"]
    + [FIELD[c] for c in COLUMNS if c > "D"] + ["flags"]
)
EXCEL_HEADER = {field: name for name, field in COLUMNS.values()} | {
    "id": "ID", "source_row": "원본 행", "sense_no": "의미 번호", "sense_count": "의미 수", "flags": "점검 표시",
}


class PipelineError(Exception):
    """원본 구조가 예상과 다르거나 검증에 실패한 경우."""


# ---------------------------------------------------------------- 1. 추출

def read_sheet(path: Path) -> dict[int, dict[str, str]]:
    """{행 번호: {열: 원본 문자열}}. 값이 없는 셀은 키 자체가 없다."""
    with zipfile.ZipFile(path) as z:
        shared = [
            "".join(t.text or "" for t in si.findall(f"{NS}t") + si.findall(f"{NS}r/{NS}t"))
            for si in ET.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        sheets = {s.get("name"): s.get(REL_ID) for s in ET.fromstring(z.read("xl/workbook.xml")).iter(f"{NS}sheet")}
        if SHEET_NAME not in sheets:
            raise PipelineError(f"시트 '{SHEET_NAME}' 없음. 현재 시트: {list(sheets)}")
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        root = ET.fromstring(z.read("xl/" + rels[sheets[SHEET_NAME]]))

    rows: dict[int, dict[str, str]] = {}
    for row in root.find(f"{NS}sheetData"):
        cells = {}
        for c in row:
            v = c.find(f"{NS}v")
            if v is None or v.text is None:
                continue
            kind = c.get("t", "n")
            if kind not in ("s", "n") or c.find(f"{NS}f") is not None:
                raise PipelineError(f"{c.get('r')}: 예상하지 못한 셀 유형(수식/{kind})")
            cells[re.match(r"[A-Z]+", c.get("r")).group()] = shared[int(v.text)] if kind == "s" else v.text
        if cells:
            rows[int(row.get("r"))] = cells
    return rows


def check_structure(rows: dict[int, dict[str, str]]) -> None:
    top, sub = rows.get(1, {}), rows.get(2, {})
    group = ""
    for col, (expected, _) in COLUMNS.items():
        group = top.get(col, group)
        actual = f"{group}>{sub[col]}" if col in sub else group
        if re.sub(r"\s", "", actual) != re.sub(r"\s", "", expected):
            raise PipelineError(f"{col}열 헤더 불일치: 예상 '{expected}', 실제 '{actual}'")
    data = [n for n in rows if n > HEADER_ROWS]
    if len(data) != EXPECTED_ROWS or max(data) != HEADER_ROWS + EXPECTED_ROWS:
        raise PipelineError(f"데이터 행 수 불일치: 예상 {EXPECTED_ROWS}, 실제 {len(data)} (마지막 행 {max(data)})")
    extra = {c for n in data for c in rows[n]} - set(COLUMNS)
    if extra:
        raise PipelineError(f"정의되지 않은 열에 값이 있음: {sorted(extra)}")


# ---------------------------------------------------------------- 2. 정제

def clean(text: str) -> str:
    """엑셀 제어문자 이스케이프(_x000D_)와 중복·앞뒤 공백을 제거한다."""
    return re.sub(r"\s+", " ", text.replace("_x000D_", " ")).strip()


def split_items(text: str) -> list[dict]:
    """줄바꿈 목록을 분리한다. 맨 앞 '$'는 '-하다' 파생형 표지로 분리한다."""
    items = []
    for line in text.split("\n"):
        line = clean(line)
        if re.search(r"[가-힣]", line):
            items.append({"text": line.lstrip("$").strip(), "hada": line.startswith("$")})
    return items


def parse_freq(text: str | None) -> dict:
    """'1,250/없음' -> [1250, None]. 빈 셀은 [] 로, 명시적 '없음'은 [None] 으로 구분한다."""
    raw = clean(text or "")
    values = []
    for part in SEP_RE.split(raw) if raw else []:
        number = part.replace(",", "")
        if part != "없음" and not number.isdigit():
            raise PipelineError(f"해석할 수 없는 빈도 값: {text!r}")
        values.append(None if part == "없음" else int(number))
    return {"raw": raw or None, "values": values}


def join_forms(text: str) -> str:
    """'독립적01∙\\n독립적02' -> '독립적01·독립적02' (가운뎃점 통일)."""
    text = re.sub(rf"\s*[.{DOTS}]\s*", "·", clean(text))
    return re.sub(r"\s*/\s*", "/", text)


def parse_forms(headword_raw: str, pos: list[str], flags: list[str]) -> list[dict]:
    parts = SEP_RE.split(clean(headword_raw))
    if len(parts) == 1 and "\n" in headword_raw.strip():  # 구분자 없이 줄만 바뀐 표제어
        parts = [clean(p) for p in headword_raw.strip().split("\n")]
        flags.append("suspect_headword")
    if len(parts) > 1 and len(parts) != len(pos) and "suspect_headword" not in flags:
        flags.append("form_pos_mismatch")
    forms = []
    for i, part in enumerate(parts):
        m = FORM_RE.fullmatch(part)
        if not m:
            raise PipelineError(f"해석할 수 없는 표제어: {headword_raw!r}")
        forms.append({
            "form": m.group(1),
            "homonym": m.group(2),
            "pos": [pos[i]] if len(parts) == len(pos) else pos,
        })
    return forms


def transform(rows: dict[int, dict[str, str]]) -> list[dict]:
    entries = []
    for n in sorted(r for r in rows if r > HEADER_ROWS):
        cell = rows[n]
        try:
            flags: list[str] = []
            pos = SEP_RE.split(clean(cell["C"]))
            scalars = {FIELD[c]: clean(cell.get(c, "")) or None for c in SCALAR_COLS}
            if scalars["grade"] not in GRADES or scalars["topic_grade"] not in GRADES | {None}:
                raise PipelineError("알 수 없는 등급")
            if not set(pos) <= POS:
                raise PipelineError(f"알 수 없는 품사: {cell['C']!r}")

            forms = parse_forms(cell["B"], pos, flags)
            freq = {FIELD[c]: parse_freq(cell.get(c)) for c in FREQ_COLS}
            counts = {len(f["values"]) for f in freq.values()}
            if 0 in counts:
                flags.append("missing_frequency")
            if counts - {0, max(len(forms), len(pos))} and "suspect_headword" not in flags:
                flags.append("frequency_form_mismatch")
            if (scalars["semantic_major"] is None) != (scalars["semantic_minor"] is None):
                flags.append("missing_semantic_minor")
        except (PipelineError, KeyError) as e:
            raise PipelineError(f"{n}행: {e}") from e

        entries.append({
            "id": f"kv-{n - HEADER_ROWS:05d}",
            "source_row": n,
            "grade": scalars["grade"],
            "headword": join_forms(cell["B"]),
            "forms": forms,
            "pos": join_forms(cell["C"]),
            "guide_word": scalars["guide_word"],
            "sense_no": 0,
            "sense_count": 0,
            **freq,
            **{FIELD[c]: split_items(cell.get(c, "")) for c in ITEM_COLS},
            "usage_note": scalars["usage_note"],
            "topics": [clean(t).lstrip("#") for t in cell.get("V", "").split("\n") if clean(t)],
            "topic_grade": scalars["topic_grade"],
            "semantic_major": scalars["semantic_major"],
            "semantic_minor": scalars["semantic_minor"],
            "flags": flags,
        })

    # 다의 항목 번호와 중복 표시 (행은 삭제하지 않는다)
    senses, contents, guides = defaultdict(list), defaultdict(list), defaultdict(list)
    for e in entries:
        senses[e["headword"], e["pos"]].append(e)
        guides[e["headword"], e["pos"], e["guide_word"]].append(e)
        contents[json.dumps({k: v for k, v in e.items() if k not in ("id", "source_row")}, ensure_ascii=False)].append(e)
    for group in senses.values():
        for i, e in enumerate(group, 1):
            e["sense_no"], e["sense_count"] = i, len(group)
    for groups, flag in ((contents, "duplicate_row"), (guides, "duplicate_guide_word")):
        for group in groups.values():
            if len(group) > 1:
                for e in group:
                    e["flags"].append(flag)
    return entries


# ---------------------------------------------------------------- 3. 직렬화

def item_text(item: dict) -> str:
    return ("$" if item["hada"] else "") + item["text"]


def to_flat(entry: dict) -> dict[str, str]:
    flat = {}
    for field in CSV_FIELDS:
        v = entry[field]
        if isinstance(v, dict):
            v = LIST_SEP.join("없음" if x is None else str(x) for x in v["values"])
        elif isinstance(v, list):
            v = LIST_SEP.join(item_text(x) if isinstance(x, dict) else x for x in v)
        flat[field] = "" if v is None else str(v)
    return flat


def write_outputs(out: Path, meta: dict, entries: list[dict], report: dict) -> None:
    def dump(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

    # 항목당 한 줄: 용량은 작게 유지하면서 diff 와 grep 이 가능하다.
    body = ",\n".join(dump(e) for e in entries)
    (out / "krvocab.json").write_text(
        f'{{"meta":{dump(meta)},\n"entries":[\n{body}\n]}}\n', encoding="utf-8", newline="\n")
    (out / "krvocab_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    flat = [to_flat(e) for e in entries]
    with (out / "krvocab.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CSV_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(flat)
    with (out / "krvocab_excel.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([EXCEL_HEADER[c] for c in CSV_FIELDS])
        for row in flat:
            # '-가02' 같은 접사를 엑셀이 수식으로 읽지 않도록 원본처럼 앞에 공백을 둔다.
            w.writerow([" " + v if v[:1] in tuple("=+-@") else v for v in row.values()])


# ---------------------------------------------------------------- 4. 검증

def squash(col: str, text: str) -> str:
    """원본 셀에서 서식 요소만 지운 비교용 문자열. 변환 코드의 분리 로직과 독립적이다."""
    text = re.sub(r"\s", "", text.replace("_x000D_", ""))
    if col in "BC":
        return re.sub(rf"[/.{DOTS}]", "", text)
    if col in FREQ_COLS:
        return re.sub(rf"[/{DOTS}]", "|", text.replace(",", ""))
    if col == "V":
        return text.replace("#", "")
    return re.sub(r"\$+", "$", text)


def verify(out: Path, rows: dict[int, dict[str, str]]) -> dict[str, int]:
    """저장된 파일을 다시 읽어 모든 원본 셀과 대조한다."""
    entries = json.loads((out / "krvocab.json").read_text(encoding="utf-8"))["entries"]
    with (out / "krvocab.csv").open(encoding="utf-8", newline="") as f:
        table = list(csv.DictReader(f))
    with (out / "krvocab_excel.csv").open(encoding="utf-8-sig", newline="") as f:
        excel = list(csv.reader(f))[1:]
    if not len(entries) == len(table) == len(excel) == EXPECTED_ROWS:
        raise PipelineError(f"출력 행 수 불일치: {len(entries)}/{len(table)}/{len(excel)}")
    if len({e["id"] for e in entries}) != EXPECTED_ROWS:
        raise PipelineError("ID 중복")

    compared = 0
    errors = []
    for e, line, xl in zip(entries, table, excel):
        if to_flat(e) != line:
            errors.append(f"{e['id']}: JSON 과 CSV 불일치")
        if [v.lstrip(" ") for v in xl] != list(line.values()):
            errors.append(f"{e['id']}: CSV 와 엑셀용 CSV 불일치")
        source = rows[int(line["source_row"])]
        for col in COLUMNS:
            expected = squash(col, source.get(col, ""))
            if col in ITEM_COLS and not re.search(r"[가-힣]", expected):
                expected = ""  # 한글이 전혀 없는 잔여 문자(보고서에 기록)
            actual = line[FIELD[col]]
            if col not in FREQ_COLS:
                actual = actual.replace(LIST_SEP, "")
            compared += 1
            if expected != squash(col, actual):
                errors.append(f"{line['source_row']}행 {col}열: 원본 {expected!r} != 출력 {actual!r}")
    if errors:
        raise PipelineError(f"원본 대조 실패 {len(errors)}건\n  " + "\n  ".join(errors[:20]))
    return {"rows": len(table), "cells_compared": compared, "mismatches": 0}


def build_report(rows: dict[int, dict[str, str]], entries: list[dict]) -> dict:
    grades = Counter(e["grade"] for e in entries)
    flagged = defaultdict(list)
    for e in entries:
        for flag in e["flags"]:
            flagged[flag].append({"id": e["id"], "source_row": e["source_row"], "headword": e["headword"]})
    return {
        "counts": {
            "entries": len(entries),
            "distinct_headwords": len({e["headword"] for e in entries}),
            "by_grade": {g: {"output": grades[g], "official_table21": n, "diff": grades[g] - n}
                         for g, n in OFFICIAL_GRADES.items()},
            "filled": {field: sum(bool(e[field]["values"] if col in FREQ_COLS else e[field]) for e in entries)
                       for col, field in FIELD.items()},
            "items": {FIELD[c]: sum(len(e[FIELD[c]]) for e in entries) for c in ITEM_COLS},
        },
        "flags": {k: {"count": len(v), "entries": v} for k, v in sorted(flagged.items())},
        "irregular_relation_items": [
            {"id": e["id"], "source_row": e["source_row"], "field": FIELD[c], "text": i["text"]}
            for e in entries for c in RELATION_COLS for i in e[FIELD[c]] if not RELATION_RE.fullmatch(i["text"])
        ],
        "dropped_residue": [
            {"source_row": n, "field": FIELD[c], "text": clean(line)}
            for n in sorted(rows) if n > HEADER_ROWS for c in ITEM_COLS
            for line in rows[n].get(c, "").split("\n")
            if clean(line) and not re.search(r"[가-힣]", line)
        ],
    }


# ---------------------------------------------------------------- 실행

def run(source: Path, out_dir: Path, check_only: bool) -> None:
    if not source.is_file():
        raise PipelineError(f"원본 파일이 없습니다: {source}")
    rows = read_sheet(source)
    check_structure(rows)
    entries = transform(rows)
    report = build_report(rows, entries)
    meta = {
        "title": "한국어 교육 어휘 내용 개발(4단계) 어휘 정보",
        "publisher": "국립국어원",
        "source_file": source.name,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "sheet": SHEET_NAME,
        "count": len(entries),
        "notes": {
            "frequency": "values 의 null 은 원본의 '없음', 빈 배열은 원본의 빈 셀",
            "hada": "원본 '$' 표지. 접사 '-하다' 파생형 관련 항목(본책 유의어 지침의 밑줄 기호로 추정)",
            "sense_no": "표제어와 품사가 같은 행의 원본 순서",
        },
    }

    # 같은 드라이브에 임시 저장 -> 재검증 -> 교체. 실패하면 기존 결과물은 그대로 남는다.
    base = None if check_only else out_dir.parent
    if base:
        base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".krvocab-", dir=base) as tmp_name:
        tmp = Path(tmp_name)
        write_outputs(tmp, meta, entries, report)
        result = verify(tmp, rows)
        sizes = {p.name: p.stat().st_size for p in sorted(tmp.iterdir())}
        if not check_only:
            out_dir.mkdir(exist_ok=True)
            for name in sizes:
                try:
                    os.replace(tmp / name, out_dir / name)
                except PermissionError as e:
                    raise PipelineError(f"{out_dir / name} 을(를) 교체할 수 없습니다. 엑셀 등에서 열려 있으면 닫고 다시 실행하세요.") from e

    print(f"검증 통과: {result['rows']:,}행, 셀 {result['cells_compared']:,}개 원본 대조, 불일치 0")
    for g, c in report["counts"]["by_grade"].items():
        print(f"  {g}: {c['output']:,} (공식 집계 {c['official_table21']:,}, 차이 {c['diff']:+d})")
    print("점검 표시:", ", ".join(f"{k} {v['count']}" for k, v in report["flags"].items()))
    print(f"비정형 관련어 {len(report['irregular_relation_items'])}건, 제외한 잔여 문자 {len(report['dropped_residue'])}건")
    for name, size in sizes.items():
        print(f"  {'(미저장) ' if check_only else ''}{name}: {size:,} bytes")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="한국어 교육 어휘 정보 엑셀 -> CSV/JSON")
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--check-only", action="store_true", help="저장하지 않고 변환과 검증만 수행")
    args = ap.parse_args()
    try:
        run(args.source, args.out_dir, args.check_only)
    except (PipelineError, zipfile.BadZipFile) as e:
        print(f"[실패] {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
