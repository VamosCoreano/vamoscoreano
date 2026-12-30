#!/usr/bin/env python3
"""
scripts/build_curriculum_db.py
국립국어원 「국제 통용 한국어 표준 교육과정 적용 연구(4단계)」 자료 -> JSON / CSV 변환기

사용법 (pymupdf 필요):
  python scripts/build_curriculum_db.py                 # 추출 + 검증 + 저장
  python scripts/build_curriculum_db.py --check-only    # 저장 없이 추출·검증만
  python scripts/build_curriculum_db.py --cache DIR     # PDF 읽기 결과를 DIR 에 두고 다시 쓴다(개발용)

입력: sources/new/  (엑셀 1, 보고서 PDF, 보고회 자료집 PDF, 요약본 한국어·스페인어 PDF)
출력: dist/curriculum/  (git 추적 제외 폴더. 이용 조건을 확인하기 전에는 공개하지 않는다)

설계 원칙 (build_krvocab_db.py 와 같다):
  - 원문을 고치지 않는다. 오탈자와 원본끼리의 차이는 report.json 에 기록한다.
  - 같은 내용이 원본 여러 곳에 있으면 서로 대조한다. 건수가 공식 집계와 다르면 저장하지 않는다.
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
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf

import build_krvocab_db as kv
from curriculum_pdf import BULLET, is_hatched, read_pdf

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT_DIR / "sources" / "new"
OUT_DIR = ROOT_DIR / "dist" / "curriculum"
KRVOCAB = ROOT_DIR / "dist" / "krvocab" / "krvocab.csv"

SOURCES = {  # 열쇠 -> 파일 이름에 들어 있는 말
    "xlsx": "등급 목록", "report": "적용 연구(4단계).pdf", "booklet": "보고회", "ko": "_ 한국어", "es": "_ 스페인어",
}
LEVELS = ("1급", "2급", "3급", "4급", "5급", "6급")
VOCAB_COUNTS = dict(zip(LEVELS, (735, 1100, 1655, 2200, 2365, 2580)))  # 보고서 <표35>
GRAMMAR_COUNTS = dict(zip(LEVELS, (45, 45, 67, 67, 56, 56)))           # 보고서 <표45>
SKILLS = {"듣기": ("listening", "Escuchar"), "말하기": ("speaking", "Hablar"),
          "읽기": ("reading", "Leer"), "쓰기": ("writing", "Escribir")}


class PipelineError(Exception):
    """원본 구조가 예상과 다르거나 검증에 실패한 경우."""


class Log:
    """검증 결과와 원본에서 발견한 차이를 모은다."""

    def __init__(self):
        self.checks, self.notes = [], []

    def check(self, name: str, actual, expected, fatal: bool = True) -> None:
        ok = actual == expected
        self.checks.append({"check": name, "actual": actual, "expected": expected, "ok": ok, "fatal": fatal})

    def note(self, kind: str, **detail) -> None:
        self.notes.append({"kind": kind, **detail})

    def spacing(self, where: str, a: str, b: str) -> None:
        """같은 문구가 원본 두 곳에서 띄어쓰기만 다르면 기록한다."""
        tidy = lambda s: re.sub(r"\s*·\s*", "·", re.sub(r"[∙·‧・ㆍ․･⋅•]", "·", flat(s)))
        if squash(a) == squash(b) and tidy(a) != tidy(b):
            self.note("띄어쓰기가 원본 두 곳에서 다름", where=where, first=flat(a), second=flat(b))


# ---------------------------------------------------------------- 공통

def squash(text: str | None) -> str:
    """비교용: 공백과 가운뎃점 표기 차이를 없앤다."""
    return re.sub(r"[\s\u200c]", "", re.sub(r"[∙·‧・ㆍ․･⋅•]", "·", text or "")).replace("‑", "-").replace("­", "")


def bare(text: str) -> str:
    """항목 이름 비교용: 한글과 빗금(/)만 남긴다. 원본이 '바람․희망․기대'와 '바람, 희망, 기대'를 섞어 쓴다."""
    return re.sub(r"[^가-힣/]", "", text)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


LABELS = {  # 표의 이름표가 줄이나 쪽 경계에서 나뉜 것. 바른 표기는 보고서 204쪽과 <표25>에서 확인했다.
    "설득하기와권고하기": "설득하기와 권고하기",
    "1수준정보전달과이해를위한텍스트": "1수준 정보 전달과 이해를 위한 텍스트",
    "2수준문학적반응과표현을위한텍스트": "2수준 문학적 반응과 표현을 위한 텍스트",
    "3수준비판적": "3수준 비판적 분석과 평가를 위한 텍스트",
    "분석과평가를위한텍스트": "3수준 비판적 분석과 평가를 위한 텍스트",
    "4수준사회적상호작용을위한텍스트": "4수준 사회적 상호작용을 위한 텍스트",
    "간판/포장": "간판/포장(제품) 문구",
    "(제품)문구": "간판/포장(제품) 문구",
}


def label(cell: str, previous: str = "") -> str:
    return LABELS.get(squash(cell), flat(cell)) or previous


def cells(row: list) -> list[str]:
    return [c["t"] if c else "" for c in row]


def glue(a: dict, b: dict) -> dict:
    """쪽이 바뀌며 둘로 나뉜 칸을 잇는다."""
    if not a["t"] or not b["t"]:
        return {**a, **b, "t": a["t"] or b["t"]}
    sep = "\n" if BULLET.match(b["t"]) else " " if a.get("e") else ""
    return {**b, "t": a["t"] + sep + b["t"], "L": a.get("L", [a["t"] + " " * a.get("e", 0)]) + b.get("L", [b["t"]])}


def table(pages: list[dict], page: int, index: int = 0) -> list[list]:
    return pages[page - 1]["tables"][index]["rows"]


def bullets(text: str) -> list[str]:
    return [flat(p) for p in re.split(r"\n|(?<![가-힣])(?=[∙･])", text) if flat(p)]  # '비교･대조'의 가운뎃점은 나누지 않는다


def strip_bullet(text: str) -> str:
    return re.sub(r"^[∙･•\-­\s]+", "", text)


def grid_levels(row: list, n: int = 6) -> tuple[list[int], int | None]:
    """(빗금이 칠해진 등급, ● 등급)"""
    tail = row[-n:]
    dots = [i for i, c in enumerate(tail, 1) if c and "●" in c["t"]]
    return [i for i, c in enumerate(tail, 1) if is_hatched(c)], dots[0] if dots else None


# ---------------------------------------------------------------- 엑셀: 어휘, 문법

def read_sheets(path: Path) -> dict[str, dict[int, dict[str, str]]]:
    out = {}
    for name in ("어휘", "문법"):
        kv.SHEET_NAME = name
        out[name] = kv.read_sheet(path)
    return out


def parse_vocab(rows: dict, log: Log) -> list[dict]:
    head = {c: flat(t) for c, t in rows[1].items()}
    if [head.get(c) for c in "ABCDEFGH"] != ["전체 번호", "등급별 번호", "등급", "어휘", "품사", "길잡이말", "어휘교육내용개발(1-4단계)", "등급"]:
        raise PipelineError(f"어휘 시트 머리글이 다릅니다: {head}")
    links = defaultdict(list)
    if KRVOCAB.is_file():
        with KRVOCAB.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                for form in re.split(r"[/·]", r["headword"]):
                    links[form].append(r["id"])
    out = []
    for n in sorted(rows)[1:]:
        c = rows[n]
        flags: list[str] = []
        pos_raw = kv.join_forms(c["E"])
        pos = [p.strip() for p in re.split(r"[/·]", pos_raw)]
        try:
            forms = kv.parse_forms(c["D"], pos, flags)
        except kv.PipelineError as e:
            raise PipelineError(f"어휘 {n}행: {e}") from e
        headword = kv.join_forms(c["D"])
        ids = list(dict.fromkeys(i for part in re.split(r"[/·]", headword) for i in links.get(part, ())))
        out.append({
            "id": f"cv-{int(c['A']):05d}", "no": int(c["A"]), "level_no": int(c["B"]), "level": int(c["C"][0]),
            "headword": headword, "word": forms[0]["form"], "forms": forms, "pos": pos_raw,
            "guide": kv.clean(c.get("F", "")) or None, "band": c["G"].strip(), "krvocab_ids": ids, "flags": flags,
        })
        if c["C"] != c["H"]:
            log.note("어휘 등급 열 불일치", row=n, c=c["C"], h=c["H"])
    log.check("어휘 전체 건수", len(out), 10635)
    log.check("어휘 등급별 건수(<표35>)", {f"{k}급": v for k, v in sorted(Counter(e["level"] for e in out).items())}, VOCAB_COUNTS)
    log.check("어휘 전체 번호 연속", [e["no"] for e in out] == list(range(1, 10636)), True)
    return out


def split_related(text: str) -> dict[str, list[str]]:
    """'-아야 되다, <유의> -어야 하다' -> {variants, synonyms, antonyms}"""
    out = {"variants": [], "synonyms": [], "antonyms": []}
    key = "variants"
    for part in re.split(r"(<[^>]*>)", text):
        if part.startswith("<"):
            key = "synonyms" if "유의" in part else "antonyms" if "반의" in part else key
        else:
            out[key] += [flat(p) for p in re.split(r",", part) if flat(p)]
    return out


def parse_grammar(rows: dict, log: Log) -> list[dict]:
    out = []
    for n in sorted(rows)[1:]:
        c = {k: kv.clean(v) for k, v in rows[n].items()}
        form = c["E"].replace("\xad", "-")
        m = re.fullmatch(r"(.*?)(\d+)?(\(\d\))?,?", form)
        out.append({
            "id": f"cg-{int(c['A']):03d}", "no": int(c["A"]), "level_no": int(c["B"]), "level": int(c["C"][0]),
            "category": c["D"], "form": form, "base": m.group(1).strip(), "homonym": (m.group(2) or "") + (m.group(3) or "") or None,
            "related_raw": c.get("F"), **split_related(c.get("F", "").replace("\xad", "-")),
            "meaning": c.get("G"), "band_stage2": c.get("H"), "band_grammar_study": c.get("I"), "memo": c.get("J"),
        })
        if form.endswith(","):
            log.note("원문 표기", where=f"문법 {c['A']}번", text=form, why="대표형 끝에 쉼표가 남아 있음")
        if "\xad" in c["E"]:
            log.note("원문 표기", where=f"문법 {c['A']}번", text=form, why="붙임표 자리에 보이지 않는 문자(U+00AD)가 있어 '-'로 표시")
    log.check("문법 전체 건수", len(out), 336)
    log.check("문법 등급별 건수(<표45>)", {f"{k}급": v for k, v in sorted(Counter(e["level"] for e in out).items())}, GRAMMAR_COUNTS)
    return out


def check_appendix(pages: list[dict], vocab: list[dict], grammar: list[dict], log: Log) -> None:
    """보고서 부록(PDF)의 어휘·문법 목록을 엑셀과 한 줄씩 대조한다."""
    # 원본 표기를 그대로 비교하되 줄바꿈 때문에 생기는 공백 차이는 무시한다.
    norm = lambda s: re.sub(r"[/·.]", "/", squash(s))
    rows: dict[tuple, list[str]] = {}
    key = None
    for p in range(314, 472):
        for t in pages[p - 1]["tables"]:
            for r in t["rows"]:
                a = cells(r)
                if len(a) != 5 or a[0] == "번호":
                    continue
                if a[0].isdigit():
                    key = (int(a[1][0]), int(a[0]))
                    rows[key] = a[2:]
                elif key:
                    rows[key] = [x + y for x, y in zip(rows[key], a[2:])]
    log.check("부록 1(PDF) 어휘 건수", len(rows), len(vocab))
    diffs = []
    for e in vocab:
        r = rows.get((e["level"], e["level_no"]))
        want = [e["headword"], e["pos"], e["guide"]]
        if r is None or [norm(x) for x in r] != [norm(x) for x in want]:
            diffs.append({"id": e["id"], "level": e["level"], "excel": want, "pdf": r})
            if r and r[2] and norm(r[2]) != norm(want[2]):  # 길잡이말이 서로 다르면 둘 다 남긴다
                e["guide_appendix"] = flat(r[2])
                e["flags"].append("guide_differs")
    log.check("부록 1(PDF)과 엑셀이 같은 어휘 행", len(vocab) - len(diffs), len(vocab), fatal=False)
    for d in diffs:
        log.note("어휘: 엑셀과 보고서 부록이 다름", **d)

    got: dict[tuple, list[str]] = {}
    key = None
    for p in range(472, 487):
        for t in pages[p - 1]["tables"]:
            for r in t["rows"]:
                a = cells(r)
                if len(a) != 8 or a[0] == "번호":
                    continue
                if a[0].isdigit():
                    key = (int(a[1][0]), int(a[0]))
                    got[key] = a[2:]
                elif key:
                    got[key] = [x + y for x, y in zip(got[key], a[2:])]
    log.check("부록 2(PDF) 문법 건수", len(got), len(grammar))
    diffs = []
    for g in grammar:
        r = got.get((g["level"], g["level_no"]))
        want = [g["category"], g["form"], g["related_raw"], g["meaning"], g["band_stage2"], g["band_grammar_study"]]
        if r is None or [squash(x) for x in r] != [squash(x) for x in want]:
            diffs.append({"id": g["id"], "level": g["level"], "excel": want, "pdf": r})
    log.check("부록 2(PDF)와 엑셀이 같은 문법 행", len(grammar) - len(diffs), len(grammar), fatal=False)
    for d in diffs:
        log.note("문법: 엑셀과 보고서 부록이 다름", **d)


# ---------------------------------------------------------------- 주제, 기능

def parse_level_list(pages: list[dict], spans: list[tuple[int, int]]) -> dict[tuple[str, str], list[int]]:
    """'1급 | 개인 신상(이름, 가족), ...' 형식의 표를 {(범주, 항목): [등급]} 으로 읽는다."""
    text: dict[int, dict] = {}
    level = None
    for page, index in spans:
        for r in table(pages, page, index):
            label = r[0]["t"] if r[0] else ""
            if re.fullmatch(r"\d급", label):
                level = int(label[0])
                text[level] = r[1]
            elif level and not label:
                text[level] = glue(text[level], r[1])
    out: dict[tuple[str, str], list[int]] = defaultdict(list)
    for lv, cell in text.items():
        for major, items in re.findall(r"([^(),]+)\(((?:[^()]|\([^()]*\))*)\)", cell["t"].replace("\n", " ")):
            for item in items.split(","):
                out[squash(major), squash(item)].append(lv)
    return out


def parse_topics(pages: list[dict], log: Log) -> dict:
    items, major = [], ""
    for page, index in ((46, 1), (47, 0), (48, 0)):
        for r in table(pages, page, index)[2:]:
            a = cells(r)
            major = label(a[0], major)
            rng, core = grid_levels(r)
            items.append({"id": f"ct-{len(items) + 1:02d}", "category": major, "topic": flat(a[1]), "levels": rng, "core_level": core})
    log.check("주제 항목 수", len(items), 85)
    log.check("주제 범주 수", len({t["category"] for t in items}), 17)
    log.check("주제마다 ● 등급이 하나이고 범위 안에 있음", sum(t["core_level"] in t["levels"] for t in items), 85)
    listed = parse_level_list(pages, [(49, 0), (50, 0)])
    same = 0
    for t in items:
        key = (squash(t["category"]), squash(t["topic"]))
        got = listed.get(key, [])
        if "친구" in t["topic"]:  # 1·2급은 '친구·동료 관계', 3·4급은 '친구·동료·선후배 관계'로 적혀 있다
            got = sorted(lv for k, v in listed.items() if k[1].startswith("친구") for lv in v)
        same += got == t["levels"]
        if got != t["levels"]:
            log.note("주제 등급: <표12> 빗금과 <표13> 목록이 다름", topic=t["topic"], table12=t["levels"], table13=got)
    log.check("주제 등급 <표12>=<표13>", same, 85, fatal=False)

    examples = []
    for (p1, i1), (p2, i2) in (((50, 1), (51, 0)), ((51, 1), (52, 0))):
        rows = [cells(r) for r in table(pages, p1, i1) + table(pages, p2, i2)]
        topic, by = rows[0][1], {r[0]: r[1:] for r in rows[1:]}
        for k, level in enumerate(by["등급"]):
            examples.append({"topic": topic, "level": int(level[0]), "title": by["제목"][k],
                             "activities": by["활동"][k].split("\n"), "example": by["예"][k].split("\n")})
    return {"items": items, "examples": examples}


TASK_END = re.compile(r"기(?:\([^()]*\))?\.?\s*$")  # 과제는 모두 '-하기'류로 끝난다
TASK_GOES_ON = re.compile(r"\s*(?:위해|위한|에 |에서 |를 |을 |와 |과 |및 |등[ )]|[/(,])")


def split_tasks(cell: dict) -> list[str]:
    """'과제의 예' 칸을 과제 단위로 나눈다."""
    out, cur = [], ""
    lines = cell.get("L") or [cell["t"]]
    for line, following in zip(lines, [*lines[1:], ""]):
        cur += line
        if TASK_END.search(cur) and cur.count("(") == cur.count(")") and not TASK_GOES_ON.match(following):
            out.append(flat(cur))
            cur = ""
    if cur.strip():
        out.append(flat(cur))
    return out


def parse_functions(pages: list[dict], log: Log) -> list[dict]:
    items, major = [], ""
    for page, index in ((64, 0), (65, 0)):
        for r in table(pages, page, index)[2:]:
            a = cells(r)
            major = label(a[0], major)
            rng, core = grid_levels(r)
            items.append({"id": f"cf-{len(items) + 1:02d}", "category": major, "function": flat(a[1]), "levels": rng, "core_level": core})
    log.check("기능 항목 수", len(items), 52)
    log.check("기능 범주 수", len({f["category"] for f in items}), 5)
    listed = parse_level_list(pages, [(66, 0), (67, 0)])
    same = 0
    for f in items:
        got = listed.get((squash(f["category"]), squash(f["function"])), [])
        same += got == f["levels"]
        if got != f["levels"]:
            log.note("기능 등급: <표24> 빗금과 <표25> 목록이 다름", function=f["function"], table24=f["levels"], table25=got)
    log.check("기능 등급 <표24>=<표25>", same, 52, fatal=False)

    # <표26>: 기능별 등급, 과제 선택 지침, 과제의 예 (20쪽에 걸쳐 있음)
    detail: dict[str, dict] = {}
    name, field = "", ""
    for page in range(68, 88):
        for r in table(pages, page)[1:]:
            a = cells(r)
            kind = squash(a[2])
            if "등급판정" in kind:
                name, field = flat(a[1]), ""
                detail[bare(name)] = {"grid": grid_levels(r)}
                continue
            if name and not field and not kind:  # 첫 기능만 등급 숫자 줄과 빗금 줄이 따로 있다
                detail[bare(name)]["grid"] = grid_levels(r)
                continue
            if kind:
                field = "tasks" if "과제의예" in kind else "guideline"
            if not name or not field:
                continue
            d = detail[bare(name)]
            d[field] = glue(d[field], r[3]) if field in d else r[3]
    log.check("<표26> 기능 수", len(detail), 52)
    for f in items:
        d = detail.get(bare(f["function"]))
        if not d:
            raise PipelineError(f"<표26>에 '{f['function']}'이(가) 없습니다. 있는 항목: {sorted(detail)}")
        f["guideline"] = flat(d["guideline"]["t"])
        f["tasks"] = split_tasks(d["tasks"])
        if d["grid"] != (f["levels"], f["core_level"]):
            log.note("기능 등급: <표24>와 <표26>이 다름", function=f["function"], table24=[f["levels"], f["core_level"]], table26=list(d["grid"]))
    log.check("기능마다 지침과 과제가 있음", sum(bool(f["guideline"] and f["tasks"]) for f in items), 52)
    return items


# ---------------------------------------------------------------- 발음

def parse_pronunciation(pages: list[dict], log: Log) -> dict:
    items: list[dict] = []
    group = sub = ""
    example: dict = {"t": ""}
    for page in range(134, 139):
        for k, r in enumerate(table(pages, page)[1:]):
            top = k == 0 and page > 134
            group, sub = flat(cells(r)[0]) or group, flat(cells(r)[1]) or sub
            if r[3] is not None:
                if top:
                    merged = glue(example, r[3])
                    example.clear()
                    example.update(merged)
                else:
                    example = dict(r[3])
            if top and items and not items[-1]["text"]["t"].rstrip().endswith("."):
                items[-1]["text"] = glue(items[-1]["text"], r[2])
                continue
            items.append({"group": group, "subgroup": sub, "text": r[2], "example": example})
    tidy = {"음소(분절음)": "음소(분절음)", "운소(초분절음)": "운소(초분절음)"}
    items = [{"id": f"cp-{i:02d}", "group": tidy.get(squash(x["group"]), x["group"]), "subgroup": x["subgroup"],
              "content": flat(x["text"]["t"]), "example": x["example"]["t"] or None} for i, x in enumerate(items, 1)]
    log.check("발음 항목 수", len(items), 72)
    log.check("발음 범주 수", len({p["group"] for p in items}), 5)

    levels: list[list] = []  # <표56>: 같은 항목의 등급
    for page in range(142, 149):
        for r in table(pages, page)[2:]:
            _, core = grid_levels(r)
            text = cells(r)[3]
            if core is None and levels:
                levels[-1][0] += text
            else:
                levels.append([text, core])
    log.check("<표56> 발음 항목 수", len(levels), 72)
    for p, (text, core) in zip(items, levels):
        p["level"] = core
        log.spacing(f"발음 {p['id']} <표54>/<표56>", p["content"], text)
        if squash(text) != squash(p["content"]):
            log.note("발음: <표54>와 <표56>의 문구가 다름", id=p["id"], table54=p["content"], table56=flat(text))
    log.check("발음 문구 <표54>=<표56>", sum(squash(t) == squash(p["content"]) for p, (t, _) in zip(items, levels)), 72, fatal=False)

    rules, part = [], ""
    for r in table(pages, 139)[1:]:
        a = cells(r)
        part = a[1] or part
        rules.append({"article": a[0], "category": part, "content": a[2]})
    return {"items": items, "standard_pronunciation_rules": rules}


# ---------------------------------------------------------------- 언어 기술, 목표, 평가

def parse_blocks(pages: list[dict], spans: list[tuple[int, int]], skip: int = 0) -> list[list[dict]]:
    """여러 쪽에 걸친 표를 행 단위로 잇는다. 첫 칸들이 비어 있는 첫 행은 앞 행의 계속이다."""
    out: list[list[dict]] = []
    for n, (page, index) in enumerate(spans):
        for k, r in enumerate(table(pages, page, index)[skip if n == 0 else 0:]):
            if k == 0 and n > 0 and not any(c and c["t"] for c in r[:-1]):
                out[-1][-1] = glue(out[-1][-1], r[-1])
            else:
                out.append([dict(c) if c else None for c in r])
    return out


def parse_skills(pages: list[dict], booklet: list[dict], log: Log) -> list[dict]:
    spans = {"듣기": [(158, 0), (159, 0), (160, 0)], "말하기": [(169, 0), (170, 0)],
             "읽기": [(178, 0), (179, 0), (180, 0)], "쓰기": [(188, 0), (189, 0)]}
    out = []
    for skill, where in spans.items():
        level = None
        for r in parse_blocks(pages, where):
            a = cells(r)
            if a[0].startswith("세부"):
                continue
            level = int(a[0][0]) if re.match(r"\d\s?급", a[0]) else level
            if a[1] == "목표":
                out.append({"skill": skill, "level": level, "goal": flat(a[2]), "contents": []})
            elif a[1] == "내용" or (not a[1] and a[2] and out and not out[-1]["contents"]):
                if not a[1]:
                    log.note("원문 표기", where=f"{skill} {level}급", text=a[2][:30], why="표에 '내용' 이름표가 빠져 있음(보고서)")
                for b in bullets(a[2]):
                    m = re.search(r"\s*\((\d(?:,\s*\d)*)급\)\s*$", b)
                    out[-1]["contents"].append({"text": strip_bullet(b[:m.start()] if m else b),
                                                "shared_levels": [int(x) for x in re.findall(r"\d", m.group(1))] if m else None})
    log.check("언어 기술: 4기술 x 6등급", len(out), 24)
    log.check("언어 기술: 목표와 내용이 모두 있음", sum(bool(s["goal"] and s["contents"]) for s in out), 24)

    # 보고회 자료집의 등급별 요약(154~165쪽)과 대조
    same = Counter()
    for level in range(1, 7):
        rows = table(booklet, 153 + level * 2)
        kind = ""
        for r in rows[1:]:
            a_raw = cells(r)
            a = [squash(x) for x in a_raw]
            kind = a[0] or kind
            s = next((s for s in out if squash(s["skill"]) == a[1] and s["level"] == level), None)
            if not s:
                continue
            if kind == "목표":
                ok = a[2] == squash(s["goal"])
                here = s["goal"]
            else:
                here = " ".join(c["text"] for c in s["contents"])
                ok = re.sub(r"·|\(\d(,\d)*급\)", "", a[2]) == re.sub("·", "", squash(here))
            same[kind] += ok
            log.spacing(f"{s['skill']} {level}급 {kind} 보고서/자료집", here, re.sub(r"\s*∙\s*", " ", re.sub(r"\(\d(, ?\d)*급\)", " ", a_raw[2])) if kind == "내용" else a_raw[2])
            if not ok:
                log.note(f"언어 기술 {kind}: 보고서와 보고회 자료집의 문구가 다름", skill=s["skill"], level=level,
                         report=here, booklet=flat(cells(r)[2]))
    log.check("언어 기술 목표: 보고서=보고회 자료집", same["목표"], 24, fatal=False)
    log.check("언어 기술 내용: 보고서=보고회 자료집", same["내용"], 24, fatal=False)
    return out


def parse_levels(pages: list[dict], log: Log) -> dict:
    goals = {}
    for r in parse_blocks(pages, [(34, 0)], 1) + parse_blocks(pages, [(35, 0)]):
        a = cells(r)
        goals[int(a[1][0])] = flat(a[2])
    log.check("총괄 목표 등급 수", sorted(goals), [1, 2, 3, 4, 5, 6])

    # <표92>~<표94>: 앞 두 행은 표준 교육과정, 뒤 두 행은 한국어능력시험의 등급 기술
    topik: dict[int, dict] = {}
    seen: Counter = Counter()
    last = None
    for page, index in ((231, 0), (232, 0), (232, 1), (233, 0), (233, 1), (234, 0)):
        for r in table(pages, page, index):
            label = r[1]["t"] if r[1] else ""
            if re.fullmatch(r"\d급", label):
                lv = int(label[0])
                seen[lv] += 1
                last = lv if seen[lv] == 2 else None
                if last:
                    topik[lv] = dict(r[2])
            elif last and r[1] is not None and r[2] and "총괄" not in r[2]["t"]:
                topik[last] = glue(topik[last], r[2])
    log.check("TOPIK 등급 기술 수", sorted(topik), [1, 2, 3, 4, 5, 6])

    evaluation = {}
    for r in parse_blocks(pages, [(235, 0), (236, 0)], 1):
        a = cells(r)
        evaluation[int(a[0][0])] = [strip_bullet(b) for b in bullets(a[1])]
    log.check("평가 총괄 목표 등급 수", sorted(evaluation), [1, 2, 3, 4, 5, 6])

    bands = []
    for band, spans in (("초급", [(237, 0), (238, 0)]), ("중급", [(238, 1), (239, 0)]), ("고급", [(239, 1), (240, 0)])):
        rows: list[list[dict]] = []
        for page, index in spans:
            for k, r in enumerate(table(pages, page, index)):
                label = squash(cells(r)[0])
                if label == "구분":
                    continue
                if page != spans[0][0] and k == 0 and label in ("", "발음)"):  # 쪽이 바뀌며 나뉜 행
                    rows[-1][1] = glue(rows[-1][1], r[1])
                else:
                    rows.append([r[0], r[1]])
        keys = {"평가총괄목표": "goals", "주제": "topics", "기능및과제": "functions_tasks", "언어지식(어휘,문법,발음)": "language_knowledge",
                "언어지식(어휘,문법,": "language_knowledge", "텍스트유형": "text_types"}
        entry = {"band": band}
        for label, body in rows:
            entry[keys[squash(label["t"])]] = [strip_bullet(b) for b in bullets(body["t"])]
        bands.append(entry)
    log.check("평가 내용(초·중·고급) 항목 수", [len(b) - 1 for b in bands], [5, 5, 5])
    return {
        "levels": [{"level": n, "goal_ko": goals[n], "topik_description_ko": topik[n]["t"].split("\n"), "evaluation_goals_ko": evaluation[n]}
                   for n in range(1, 7)],
        "evaluation_by_band": bands,
        "class_hours": {"minimum": {"hours": 72, "basis": "12주*6시간"}, "maximum": {"hours": 200, "basis": "10주*20시간"},
                        "note": "등급별 교육 시간. 언어 지식은 시간과 관계없이 비슷하고 언어 기술과 문화 시간은 기관에 따라 달라진다(보고서 11쪽)."},
    }


# ---------------------------------------------------------------- 텍스트, 문화

def parse_text_types(pages: list[dict], log: Log) -> list[dict]:
    out, major, mid = [], "", ""
    for page in range(205, 212):
        for r in table(pages, page)[2:]:
            a = cells(r)
            major, mid = label(a[0], major), label(a[1], mid)
            rng, _ = grid_levels(r)
            if not squash(a[2]):  # 쪽이 바뀌며 나뉜 행의 아랫부분: 빗금만 이어진다
                if rng != out[-1]["levels"]:
                    log.note("텍스트: 나뉜 행의 빗금이 다름", item=out[-1]["text_type"], upper=out[-1]["levels"], lower=rng)
                continue
            out.append({"id": f"cx-{len(out) + 1:03d}", "category": major, "subcategory": mid, "text_type": flat(a[2]),
                        "spoken": bool(a[3].strip()), "written": bool(a[4].strip()), "levels": rng})
    log.check("텍스트 항목 수", len(out), 144)
    log.check("텍스트 범주 수", len({t["category"] for t in out}), 4)
    log.check("텍스트: 구어/문어와 등급이 모두 있고 등급이 이어짐",
              sum((t["spoken"] or t["written"]) and bool(t["levels"]) and t["levels"][-1] - t["levels"][0] + 1 == len(t["levels"]) for t in out), 144)
    return out


def parse_culture(pages: list[dict], log: Log) -> dict:
    split = {222, 224, 226, 228}  # 첫 행이 앞쪽 마지막 행의 계속인 쪽 (원본에서 확인)
    spans = {"문화 지식": [(p, 0) for p in range(221, 225)], "문화 실행": [(225, 0), (226, 0)],
             "문화 관점": [(227, len(pages[226]["tables"]) - 1), (228, 0), (229, 0)]}
    items = []
    for domain, where in spans.items():
        major = mid = ""
        for page, index in where:
            for k, r in enumerate(table(pages, page, index)[2:]):
                a = cells(r)
                major, mid = flat(a[0]) or major, flat(a[1]) or mid
                if k == 0 and page in split:
                    items[-1]["_c"] = glue(items[-1]["_c"], r[2])
                    continue
                rng, _ = grid_levels(r, 3)
                items.append({"id": f"cc-{len(items) + 1:03d}", "domain": domain, "category": major, "subcategory": mid,
                              "_c": r[2], "bands": ["초급 중급 고급".split()[i - 1] for i in rng]})
    for e in items:
        e["content"] = flat(e.pop("_c")["t"])
    # 공식 집계 '100개 항목'은 문화 지식만 센 것이다. 문화 실행과 문화 관점은 그 밖의 항목이다.
    log.check("문화 지식 항목 수", sum(e["domain"] == "문화 지식" for e in items), 100)
    # 표시는 '그 등급부터' 학습할 수 있다는 뜻이므로(보고서 198쪽) 항상 고급까지 이어져야 한다.
    log.check("문화: 등급 표시가 고급까지 이어짐", sum(e["bands"] == ["초급", "중급", "고급"][-len(e["bands"]):] and bool(e["bands"]) for e in items), len(items))
    goals = re.findall(r"^\d\.\s*(한국.*?)\s*$", pages[218]["text"], re.M)
    log.check("문화 목표 수(<표87>)", len(goals), 8)
    contents, part = [], ""
    for r in table(pages, 220)[1:]:
        a = cells(r)
        part = a[0] or part
        contents.append({"domain": part, "content": re.sub(r"^\d+\.?\s*", "", a[1])})
    log.check("문화 내용 기술 수(<표88>)", len(contents), 20)
    return {"goals": goals, "content_statements": contents, "items": items}


# ---------------------------------------------------------------- 과제 예시, 교수요목

UNIVERSITY_NAMES = {  # <표123>이 줄여 쓴 기능 이름 -> <표24>의 이름 (공백 제거)
    "충고하기": "충고하기/충고구하기", "허락하기": "허락하기/허락구하기", "희망표현하기": "바람희망기대표현하기",
    "가능표현하기": "가능/불가능표현하기", "만족표현하기": "만족/불만족표현하기", "불평표현하기": "불평불만표현하기",
}


def parse_syllabus(pages: list[dict], booklet: list[dict], functions: list[dict], log: Log) -> dict:
    university, name = [], ""
    carry = None
    for page in range(276, 283):
        for k, r in enumerate(table(pages, page)):
            a = cells(r)
            if a[0] == "기능":
                continue
            if page == 280 and carry:  # '희망 / 표현하기' 행이 쪽 경계에서 둘로 나뉨
                university[-1]["function"] = name = "희망 표현하기"
                university[-1]["_c"] = glue(university[-1]["_c"], r[1])
                carry = None
                continue
            name = flat(a[0]) or name
            university.append({"function": name, "_c": r[1]})
            carry = flat(a[0]) == "희망"
    university = [{"function": u["function"], "task": flat(u["_c"]["t"])} for u in university]

    # <표26>의 과제와 대조: 같은 과제가 양쪽에 있어 줄 나누기가 맞는지 확인할 수 있다
    known = {squash(t): t for f in functions for t in f["tasks"]}
    hit = [u for u in university if squash(u["task"]) in known]
    ids = {bare(f["function"]): f for f in functions}
    for u in university:
        u["function"] = re.sub(r"\s*표현하기$", " 표현하기", u["function"])
        u["function_id"] = ids[UNIVERSITY_NAMES.get(bare(u["function"]), bare(u["function"]))]["id"]
        log.spacing(f"과제 {u['function']} <표26>/<표123>", known.get(squash(u["task"]), u["task"]), u["task"])
    log.check("<표123> 과제 중 <표26>에 같은 문구가 있는 수", len(hit), len(university), fatal=False)
    for u in university:
        if squash(u["task"]) not in known:
            log.note("과제: <표123>의 문구가 <표26>에 그대로 없음", **u)

    topic_tasks: dict[str, dict] = {}
    topic = ""
    for page in (119, 120):
        for r in table(booklet, page)[1:]:
            topic = flat(cells(r)[0]) or topic
            topic_tasks[topic] = glue(topic_tasks[topic], r[1]) if topic in topic_tasks else r[1]
    row = table(booklet, 98)[1]
    unit = {"topic": flat(row[0]["t"]), "tasks": split_tasks(row[1]), "grammar": [flat(x) for x in row[2]["L"]], "vocabulary": [flat(x) for x in row[3]["L"]]}
    lesson_rows = [cells(r) for r in table(booklet, 121)]
    words = [cells(r) for r in table(booklet, 122)]
    return {
        "university_tasks": university,
        "topic_tasks": [{"topic": k, "tasks": [strip_bullet(b) for b in bullets(v["t"])]} for k, v in topic_tasks.items()],
        "university_lesson_example": {"plan": lesson_rows, "vocabulary_grammar": words},
        "secondary_unit_example": {"process": [cells(r) for r in table(booklet, 97)], "unit": unit},
        "secondary_hours": [cells(r) for r in table(booklet, 87)],
        "university_program": {
            "outline": [cells(r) for r in table(pages, 289)],
            "schedule": [cells(r) for r in table(pages, 291)],
            "order": [cells(r) for r in table(pages, 293)],
        },
    }


# ---------------------------------------------------------------- 요약본: 스페인어-한국어 짝

def column_blocks(page, x_min: float, x_max: float, y_min: float = 0, y_max: float = 560) -> list[tuple[float, float, str]]:
    """한 단의 줄을 문단으로 묶는다. 줄 끝의 띄어쓰기와 분철 표시(U+00AD)로 원문을 복원한다."""
    lines = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", ()):
            text = "".join(s["text"] for s in l["spans"])
            if text.strip() and x_min <= l["bbox"][0] < x_max and y_min <= l["bbox"][1] < y_max:
                lines.append((l["bbox"][1], text))
    lines.sort()
    gaps = sorted(b[0] - a[0] for a, b in zip(lines, lines[1:]))
    pitch = gaps[len(gaps) // 2] if gaps else 0
    blocks: list[list] = []
    for y, text in lines:
        if blocks and y - blocks[-1][1] < pitch * 1.09:
            blocks[-1][1] = y
            blocks[-1][2] += text
        else:
            blocks.append([y, y, text])
    return [(a, b, flat(t.replace("\xad", ""))) for a, b, t in blocks]


def parse_summaries(paths: dict[str, Path], levels: dict, skills: list[dict], log: Log) -> dict:
    # (쪽, 본문 왼쪽 범위, 위아래 범위, 등급)
    goal_at = {"ko": ((3, 525, 540, 150, 460, (1, 2, 3)), (4, 100, 108, 70, 460, (4, 5, 6))),
               "es": ((3, 530, 545, 150, 520, (1, 2, 3)), (4, 108, 115, 70, 470, (4, 5, 6)))}
    skill_at = {"ko": ((4, 575, 590, 105, 460, (1, 2)), (5, 148, 160, 70, 460, (3, 4)), (5, 575, 590, 70, 450, (5, 6))),
                "es": ((4, 580, 590, 105, 490, (1, 2)), (5, 155, 162, 70, 510, (3, 4)), (5, 580, 590, 70, 510, (5, 6)))}
    got: dict[str, dict] = {"ko": {}, "es": {}}
    full: dict[str, list[str]] = {}
    for lang in ("ko", "es"):
        doc = pymupdf.open(paths[lang])
        full[lang] = [p.get_text() for p in doc]
        for page, x0, x1, y0, y1, lvs in goal_at[lang]:
            blocks = column_blocks(doc[page - 1], x0, x1, y0, y1)
            if len(blocks) != len(lvs):
                raise PipelineError(f"요약본({lang}) {page}쪽 총괄 목표 문단 수 {len(blocks)} != {len(lvs)}")
            got[lang].update({("goal", lv): b[2] for lv, b in zip(lvs, blocks)})
        for page, x0, x1, y0, y1, lvs in skill_at[lang]:
            blocks = column_blocks(doc[page - 1], x0, x1, y0, y1)
            keys = [(s, lv) for lv in lvs for s in SKILLS]
            if len(blocks) != len(keys):
                raise PipelineError(f"요약본({lang}) {page}쪽 언어 기술 문단 수 {len(blocks)} != {len(keys)}: {[b[2][:20] for b in blocks]}")
            got[lang].update({k: b[2] for k, b in zip(keys, blocks)})
    pairs = [{"kind": "goal" if k[0] == "goal" else SKILLS[k[0]][0], "level": k[1], "ko": got["ko"][k], "es": got["es"][k]} for k in got["ko"]]
    log.check("스페인어-한국어 짝(총괄 목표 6 + 언어 기술 24)", len(pairs), 30)
    want = {("goal", l["level"]): l["goal_ko"] for l in levels["levels"]} | {(SKILLS[s["skill"]][0], s["level"]): s["goal"] for s in skills}
    same = 0
    for p in pairs:
        ref = want[p["kind"], p["level"]]
        ok = squash(ref).rstrip(".") == squash(p["ko"]).rstrip(".")
        same += ok
        log.spacing(f"{p['kind']} {p['level']}급 보고서/요약본", ref.rstrip("."), p["ko"].rstrip("."))
        if not ok:
            log.note("요약본과 보고서의 한국어 문구가 다름", kind_level=[p["kind"], p["level"]], report=ref, summary=p["ko"])
    log.check("요약본 한국어=보고서", same, 30, fatal=False)
    return {"pairs": pairs, "full_text": full}


# ---------------------------------------------------------------- 전체 표와 본문

def all_tables(pages: list[dict], source: str) -> list[dict]:
    out = []
    for rec in pages:
        captions = [flat(m) for m in re.findall(r"^\s*(<\s*표\s*\d+\s*>.*|\s표\s\d+\s.*)$", rec["text"], re.M)]
        for i, t in enumerate(rec["tables"], 1):
            out.append({
                "source": source, "page": rec["page"], "index": i, "captions_on_page": captions,
                "rows": [[None if c is None else c["t"] + (" ▒" if is_hatched(c) else "") for c in r] for r in t["rows"]],
            })
    return out


# ---------------------------------------------------------------- 저장

def dump(path: Path, data) -> None:
    """목록은 한 줄에 한 항목씩 적어 grep 과 diff 가 되게 한다."""
    line = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    if isinstance(data, list):
        body = "[\n" + ",\n".join(line(x) for x in data) + "\n]\n"
    else:
        body = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    path.write_text(body, encoding="utf-8", newline="\n")


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    def cell(v):
        if v is None:
            return ""
        if isinstance(v, bool):
            return "O" if v else ""
        if isinstance(v, (list, tuple)):
            v = " | ".join(str(x) for x in v)
        v = str(v)
        return " " + v if v[:1] in tuple("=+-@") else v  # '-고' 를 엑셀이 수식으로 읽지 않게 한다
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows([cell(v) for v in r] for r in rows)


def grid(levels: list[int], core: int | None = None) -> list[str]:
    return ["●" if i == core else "○" if i in levels else "" for i in range(1, 7)]


G6 = [f"{i}급" for i in range(1, 7)]


def write_outputs(out: Path, d: dict, report: dict, readme: str) -> None:
    for name in ("vocabulary", "grammar", "topics", "functions", "pronunciation", "skills", "text_types", "culture",
                 "levels", "syllabus", "summary_es_ko", "report_tables"):
        dump(out / f"{name}.json", d[name])
    dump(out / "report_pages.json", d["report_pages"])
    dump(out / "report.json", report)
    (out / "README.md").write_text(readme, encoding="utf-8", newline="\n")

    write_csv(out / "vocabulary.csv", ["ID", "전체 번호", "등급", "등급별 번호", "어휘", "품사", "길잡이말", "길잡이말(보고서 부록, 다를 때만)", "초중고", "어휘 정보 ID"],
              [[e["id"], e["no"], e["level"], e["level_no"], e["headword"], e["pos"], e["guide"], e.get("guide_appendix"), e["band"], e["krvocab_ids"]] for e in d["vocabulary"]])
    write_csv(out / "grammar.csv", ["ID", "등급", "등급별 번호", "분류", "대표형", "동형어 번호", "이형태·관련형", "유의", "반의", "의미", "2단계 등급", "문법 표현 연구 등급", "메모"],
              [[g["id"], g["level"], g["level_no"], g["category"], g["form"], g["homonym"], g["variants"], g["synonyms"], g["antonyms"],
                g["meaning"], g["band_stage2"], g["band_grammar_study"], g["memo"]] for g in d["grammar"]])
    write_csv(out / "topics.csv", ["ID", "범주", "주제", *G6, "중심 등급"],
              [[t["id"], t["category"], t["topic"], *grid(t["levels"], t["core_level"]), t["core_level"]] for t in d["topics"]["items"]])
    write_csv(out / "functions.csv", ["ID", "범주", "기능", *G6, "중심 등급", "과제 선택 지침", "과제 수"],
              [[f["id"], f["category"], f["function"], *grid(f["levels"], f["core_level"]), f["core_level"], f["guideline"], len(f["tasks"])] for f in d["functions"]])
    write_csv(out / "function_tasks.csv", ["기능 ID", "범주", "기능", "과제"],
              [[f["id"], f["category"], f["function"], t] for f in d["functions"] for t in f["tasks"]])
    write_csv(out / "pronunciation.csv", ["ID", "대분류", "중분류", "등급", "내용", "예시"],
              [[p["id"], p["group"], p["subgroup"], p["level"], p["content"], p["example"]] for p in d["pronunciation"]["items"]])
    write_csv(out / "skills.csv", ["기술", "등급", "구분", "내용", "공통 등급"],
              [row for s in d["skills"] for row in ([s["skill"], s["level"], "목표", s["goal"], None],
                                                    *([s["skill"], s["level"], "내용", c["text"], c["shared_levels"]] for c in s["contents"]))])
    write_csv(out / "text_types.csv", ["ID", "대범주", "중범주", "텍스트", "구어", "문어", *G6],
              [[t["id"], t["category"], t["subcategory"], t["text_type"], t["spoken"], t["written"], *grid(t["levels"])] for t in d["text_types"]])
    write_csv(out / "culture.csv", ["ID", "영역", "대분류", "중분류", "내용", "초급", "중급", "고급"],
              [[c["id"], c["domain"], c["category"], c["subcategory"], c["content"], *(b in c["bands"] for b in ("초급", "중급", "고급"))] for c in d["culture"]["items"]])
    write_csv(out / "levels_es_ko.csv", ["구분", "등급", "한국어", "Español"],
              [[p["kind"], p["level"], p["ko"], p["es"]] for p in d["summary_es_ko"]["pairs"]])


README = """# 국제 통용 한국어 표준 교육과정 추출 데이터

`python scripts/build_curriculum_db.py` 가 만든 폴더다. 직접 고치지 않는다. 원본 문구를 그대로 옮겼다.

**공개 전 확인:** 국립국어원의 이용 조건이 확인되기 전에는 이 폴더의 내용을 웹이나 git 에 올리지 않는다.

| 파일 | 내용 | 건수 |
|---|---|---|
{rows}

- JSON 은 시스템용, CSV 는 엑셀 열람용(UTF-8 BOM)이다. CSV 에서 `-고` 처럼 붙임표로 시작하는 값은 수식으로 읽히지 않게 앞에 공백을 두었다.
- 등급 표의 `●` 는 중심 등급, `○` 는 함께 다룰 수 있는 등급(원본의 빗금)이다.
- `report.json` 의 `checks` 는 검증 결과, `notes` 는 원본끼리 다르거나 원문에 오탈자가 있는 곳이다.
- `vocabulary` 의 `krvocab_ids` 는 `dist/krvocab/` (연어, 유의어, 빈도)의 ID 다.
"""


# ---------------------------------------------------------------- 실행

def load_pages(paths: dict[str, Path], cache: Path | None) -> dict[str, list[dict]]:
    out = {}
    for key in ("report", "booklet"):
        file = cache / f"{key}3.json" if cache else None
        if file and file.is_file():
            out[key] = json.loads(file.read_text(encoding="utf-8"))
            continue
        out[key] = read_pdf(paths[key])
        if file:
            cache.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(out[key], ensure_ascii=False), encoding="utf-8")
    return out


def extract(paths: dict[str, Path], cache: Path | None, log: Log) -> dict:
    with ThreadPoolExecutor(2) as pool:  # 엑셀과 PDF 는 서로 의존하지 않는다
        sheets = pool.submit(read_sheets, paths["xlsx"])
        docs = load_pages(paths, cache)
        rows = sheets.result()
    report, booklet = docs["report"], docs["booklet"]
    d: dict = {}
    d["vocabulary"] = parse_vocab(rows["어휘"], log)
    d["grammar"] = parse_grammar(rows["문법"], log)
    check_appendix(report, d["vocabulary"], d["grammar"], log)
    d["topics"] = parse_topics(report, log)
    d["functions"] = parse_functions(report, log)
    d["pronunciation"] = parse_pronunciation(report, log)
    d["skills"] = parse_skills(report, booklet, log)
    d["levels"] = parse_levels(report, log)
    d["text_types"] = parse_text_types(report, log)
    d["culture"] = parse_culture(report, log)
    d["syllabus"] = parse_syllabus(report, booklet, d["functions"], log)
    d["summary_es_ko"] = parse_summaries(paths, d["levels"], d["skills"], log)
    es = {(p["kind"], p["level"]): p["es"] for p in d["summary_es_ko"]["pairs"]}
    for l in d["levels"]["levels"]:
        l["goal_es"] = es["goal", l["level"]]
    for s in d["skills"]:
        s["goal_es"] = es[SKILLS[s["skill"]][0], s["level"]]
    d["report_tables"] = all_tables(report, "report") + all_tables(booklet, "booklet")
    d["report_pages"] = [{"source": k, "page": r["page"], "text": r["text"]} for k in ("report", "booklet") for r in docs[k]]
    return d


def run(source: Path, out_dir: Path, cache: Path | None, check_only: bool) -> None:
    paths = {}
    for key, word in SOURCES.items():
        found = [p for p in source.iterdir() if word in p.name and not p.name.startswith("~$")]
        if len(found) != 1:
            raise PipelineError(f"원본 '{word}' 파일이 1개여야 하는데 {len(found)}개입니다: {source}")
        paths[key] = found[0]
    log = Log()
    d = extract(paths, cache, log)

    counts = {
        "vocabulary": len(d["vocabulary"]), "grammar": len(d["grammar"]), "topics": len(d["topics"]["items"]),
        "functions": len(d["functions"]), "function_tasks": sum(len(f["tasks"]) for f in d["functions"]),
        "pronunciation": len(d["pronunciation"]["items"]), "skills": sum(1 + len(s["contents"]) for s in d["skills"]),
        "text_types": len(d["text_types"]), "culture": len(d["culture"]["items"]), "levels_es_ko": len(d["summary_es_ko"]["pairs"]),
        "university_tasks": len(d["syllabus"]["university_tasks"]), "topic_tasks": sum(len(t["tasks"]) for t in d["syllabus"]["topic_tasks"]),
        "report_tables": len(d["report_tables"]), "report_pages": len(d["report_pages"]),
    }
    failed = [c for c in log.checks if not c["ok"] and c["fatal"]]
    report = {
        "sources": {k: {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for k, p in paths.items()},
        "counts": counts, "checks": log.checks, "note_counts": dict(Counter(n["kind"] for n in log.notes)), "notes": log.notes,
    }
    for c in log.checks:
        print(("  통과 " if c["ok"] else "  실패 " if c["fatal"] else "  참고 ") + f"{c['check']}: {c['actual']}" + ("" if c["ok"] else f" (기준 {c['expected']})"))
    print("건수:", counts)
    print("원본 차이 기록:", report["note_counts"])
    if failed:
        raise PipelineError(f"검증 실패 {len(failed)}건. 저장하지 않았습니다.")
    if check_only:
        return

    names = {
        "vocabulary": "어휘 1~6급, 길잡이말", "grammar": "문법 1~6급, 이형태·유의·반의", "topics": "주제와 등급 범위, 등급별 활동 예",
        "functions": "의사소통 기능, 등급, 과제 선택 지침", "function_tasks": "기능별 과제 (CSV 전용, JSON 은 functions 안에 있음)",
        "pronunciation": "발음 교육 항목, 등급, 예시, 표준 발음법 목록", "skills": "듣기·말하기·읽기·쓰기 목표와 내용",
        "text_types": "텍스트 유형, 구어/문어, 등급", "culture": "문화 지식·실행·관점, 초·중·고급",
        "levels_es_ko": "총괄 목표와 언어 기술의 한국어-스페인어 짝 (JSON 은 summary_es_ko)",
    }
    rows = "\n".join(f"| `{k}` | {v} | {counts[k]:,} |" for k, v in names.items())
    rows += ("\n| `levels.json` | 등급별 총괄 목표, TOPIK 등급 기술, 평가 목표와 내용 | 6 |"
             f"\n| `syllabus.json` | 대학 과정 과제, 주제별 과제, 단원·수업 예시 | {counts['university_tasks'] + counts['topic_tasks']:,} |"
             f"\n| `report_tables.json` | 보고서와 보고회 자료집의 모든 표(빗금은 ▒) | {counts['report_tables']:,} |"
             f"\n| `report_pages.json` | 두 문서의 쪽별 본문 | {counts['report_pages']:,} |")

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".curriculum-", dir=out_dir.parent) as tmp_name:
        tmp = Path(tmp_name)
        write_outputs(tmp, d, report, README.format(rows=rows))
        for p in tmp.glob("*.json"):
            json.loads(p.read_text(encoding="utf-8"))
        out_dir.mkdir(exist_ok=True)
        for p in sorted(tmp.iterdir()):
            try:
                os.replace(p, out_dir / p.name)
            except PermissionError as e:
                raise PipelineError(f"{out_dir / p.name} 을(를) 교체할 수 없습니다. 엑셀 등에서 열려 있으면 닫고 다시 실행하세요.") from e
    print(f"저장: {out_dir}")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="국제 통용 한국어 표준 교육과정 -> JSON/CSV")
    ap.add_argument("--source", type=Path, default=SOURCE_DIR)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    try:
        run(args.source, args.out_dir, args.cache, args.check_only)
    except (PipelineError, kv.PipelineError) as e:
        print(f"[실패] {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
