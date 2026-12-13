#!/usr/bin/env python3
"""
scripts/build_topik1_db.py
scripts/source/TOPIK 1_E - DATABASE.csv (Single Source of Truth) -> 정제된 JSON / JS DB 자동 변환기

사용법:
  python scripts/build_topik1_db.py
  python scripts/build_topik1_db.py --pretty          # 사람이 읽기 쉬운 들여쓰기 JSON 출력
  python scripts/build_topik1_db.py --check-only      # 파일 쓰기 없이 CSV 무결성만 검증
  python scripts/build_topik1_db.py --export-anki     # Anki 임포트용 TSV 함께 생성

출력 파일:
  - data/topik1-vocab.json  (웹 fetch, Python PDF/워크북 생성기, 외부 툴 공용 표준 JSON)
  - data/topik1-vocab.js    (로컬 file:// 및 정적 HTML 무-CORS 즉시 로드용 JS 번들)
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT_DIR / "scripts" / "source" / "TOPIK 1_E - DATABASE.csv"
DEFAULT_OUT_DIR = ROOT_DIR / "data"

REQUIRED_COLUMNS = [
    "ID",
    "Número",
    "Tema",
    "Parte",
    "Vocabulario",
    "Pronunciación",
    "Significado",
    "Tipo",
    "Ejemplo (KR)",
    "Ejemplo (ES)",
]

SUPERSCRIPT_MAP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
SUPERSCRIPT_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+$")


def slugify(text: str) -> str:
    """스페인어 악센트/기호를 제거해 일관된 URL·필터용 slug로 변환합니다."""
    normalized = unicodedata.normalize("NFD", text.strip().lower())
    without_accents = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    slug = re.sub(r"[^a-z0-9]+", "-", without_accents).strip("-")
    return slug


def normalize_whitespace(text: str) -> str:
    """연속 공백과 앞뒤 공백을 정리합니다."""
    return re.sub(r"\s+", " ", (text or "").strip())


def normalize_pronunciation(text: str) -> str:
    """발음 표기 내 슬래시('/') 간격을 ' / '로 통일합니다."""
    cleaned = normalize_whitespace(text)
    cleaned = re.sub(r"\s*/\s*", " / ", cleaned)
    return cleaned


def parse_homonym(vocab: str) -> tuple[str, int | None]:
    """동음이의어 위첨자(예: 배¹, 만²)를 분리해 (순수 한글, 번호)를 반환합니다."""
    match = SUPERSCRIPT_RE.search(vocab)
    if not match:
        return vocab, None
    homonym_num = int(match.group(0).translate(SUPERSCRIPT_MAP))
    clean = vocab[: match.start()].strip()
    return clean, homonym_num


def parse_csv_to_db(csv_path: Path, version: str = "1.0") -> tuple[dict, list[str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_path}")

    warnings: list[str] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 헤더가 비어 있습니다.")

        missing_cols = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing_cols:
            raise ValueError(f"필수 컬럼이 누락되었습니다: {missing_cols}")

        raw_rows = list(reader)

    theme_index: dict[str, int] = {}
    theme_stats: dict[int, dict] = {}
    pos_counts: Counter[tuple[str, str]] = Counter()

    seen_ids: set[str] = set()
    seen_nums: set[int] = set()
    items: list[dict] = []

    phonetic_change_count = 0
    homonym_count = 0

    for row_idx, row in enumerate(raw_rows, start=2):
        # 1. 공백 정제 및 빈 값 검증
        item_id = normalize_whitespace(row["ID"])
        num_str = normalize_whitespace(row["Número"])
        tema = normalize_whitespace(row["Tema"])
        parte_str = normalize_whitespace(row["Parte"])
        kr = normalize_whitespace(row["Vocabulario"])
        pron = normalize_pronunciation(row["Pronunciación"])
        es = normalize_whitespace(row["Significado"])
        pos_label = normalize_whitespace(row["Tipo"])
        ex_kr = normalize_whitespace(row["Ejemplo (KR)"])
        ex_es = normalize_whitespace(row["Ejemplo (ES)"])

        for col_name, val in [
            ("ID", item_id),
            ("Número", num_str),
            ("Tema", tema),
            ("Parte", parte_str),
            ("Vocabulario", kr),
            ("Pronunciación", pron),
            ("Significado", es),
            ("Tipo", pos_label),
            ("Ejemplo (KR)", ex_kr),
            ("Ejemplo (ES)", ex_es),
        ]:
            if not val:
                warnings.append(f"Row {row_idx} ({item_id or 'UNKNOWN'}): '{col_name}' 값이 비어 있습니다.")

        try:
            num = int(num_str)
            part = int(parte_str)
        except ValueError as exc:
            raise ValueError(f"Row {row_idx}: Número/Parte 숫자 변환 실패 ({num_str}, {parte_str})") from exc

        if item_id in seen_ids:
            warnings.append(f"Row {row_idx}: 중복 ID 발견 ({item_id})")
        seen_ids.add(item_id)

        if num in seen_nums:
            warnings.append(f"Row {row_idx}: 중복 Número 발견 ({num})")
        seen_nums.add(num)

        # 2. Tema 등록 및 60일(Día 1~60) 커리큘럼 번호 산출
        if tema not in theme_index:
            theme_id = len(theme_index) + 1
            theme_index[tema] = theme_id
            theme_stats[theme_id] = {
                "id": theme_id,
                "slug": slugify(tema),
                "name": tema,
                "count": 0,
                "minNum": num,
                "maxNum": num,
                "parts": set(),
            }
        else:
            theme_id = theme_index[tema]

        t_stat = theme_stats[theme_id]
        t_stat["count"] += 1
        t_stat["minNum"] = min(t_stat["minNum"], num)
        t_stat["maxNum"] = max(t_stat["maxNum"], num)
        t_stat["parts"].add(part)

        # 12개 테마 × 각 5파트 = 총 60일(Día 01 ~ Día 60) 자동 매핑
        day = (theme_id - 1) * 5 + part

        # 3. 동음이의어 분리 & 발음 변화 여부(phoneticChange) 판별
        kr_clean, homonym = parse_homonym(kr)
        if homonym is not None:
            homonym_count += 1

        phonetic_change = kr_clean != pron
        if phonetic_change:
            phonetic_change_count += 1

        # 4. 품사 슬러그 생성
        pos_slug = slugify(pos_label)
        pos_counts[(pos_slug, pos_label)] += 1

        items.append(
            {
                "id": item_id,
                "num": num,
                "day": day,
                "themeId": theme_id,
                "theme": tema,
                "part": part,
                "kr": kr,
                "krClean": kr_clean,
                "homonym": homonym,
                "pron": pron,
                "phoneticChange": phonetic_change,
                "es": es,
                "pos": pos_slug,
                "posLabel": pos_label,
                "exKr": ex_kr,
                "exEs": ex_es,
            }
        )

    # 테마 메타 정리
    themes = []
    for tid in sorted(theme_stats):
        st = theme_stats[tid]
        parts_sorted = sorted(st["parts"])
        day_start = (tid - 1) * 5 + parts_sorted[0]
        day_end = (tid - 1) * 5 + parts_sorted[-1]
        themes.append(
            {
                "id": st["id"],
                "slug": st["slug"],
                "name": st["name"],
                "count": st["count"],
                "range": [st["minNum"], st["maxNum"]],
                "days": [day_start, day_end],
            }
        )

    # 품사 메타 정리 (빈도 내림차순)
    pos_types = [
        {"slug": slug, "label": label, "count": cnt}
        for (slug, label), cnt in pos_counts.most_common()
    ]

    kst = timezone(timedelta(hours=9))
    db = {
        "meta": {
            "version": version,
            "source": csv_path.name,
            "generatedAt": datetime.now(kst).isoformat(timespec="seconds"),
            "totalWords": len(items),
            "totalThemes": len(themes),
            "totalDays": max((it["day"] for it in items), default=0),
            "wordsPerDay": 25,
            "phoneticChangeCount": phonetic_change_count,
            "homonymCount": homonym_count,
        },
        "themes": themes,
        "posTypes": pos_types,
        "items": items,
    }
    return db, warnings


def export_anki_tsv(db: dict, out_path: Path) -> None:
    """Anki 바로 가져오기용 탭 구분(TSV) 파일 생성 (태그 자동 포함)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        for it in db["items"]:
            pron_display = f"[{it['pron']}]" if it["phoneticChange"] else ""
            tags = f"TOPIK1::Tema{it['themeId']:02d} TOPIK1::Dia{it['day']:02d} POS::{it['pos']}"
            if it["phoneticChange"]:
                tags += " TOPIK1::Pronunciacion"
            writer.writerow(
                [
                    it["id"],
                    it["kr"],
                    pron_display,
                    it["es"],
                    it["posLabel"],
                    it["exKr"],
                    it["exEs"],
                    f"{it['theme']} · Parte {it['part']}",
                    tags,
                ]
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="TOPIK I CSV -> JSON/JS 단일 DB 변환기")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="입력 CSV 경로")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="출력 폴더 경로")
    parser.add_argument("--version", type=str, default="1.0", help="데이터베이스 버전 표기")
    parser.add_argument("--pretty", action="store_true", help="JSON을 들여쓰기 형식으로 출력")
    parser.add_argument("--check-only", action="store_true", help="파일 생성 없이 무결성 검사만 수행")
    parser.add_argument("--export-anki", action="store_true", help="Anki 임포트용 TSV도 함께 생성")
    args = parser.parse_args()

    db, warnings = parse_csv_to_db(args.csv, version=args.version)

    meta = db["meta"]
    print(f"[OK] CSV 파싱 완료: {meta['source']}")
    print(
        f"     총 단어: {meta['totalWords']}개 | 테마: {meta['totalThemes']}개 | "
        f"학습일수(Day): {meta['totalDays']}일 | 발음변화: {meta['phoneticChangeCount']}개 | "
        f"동음이의어: {meta['homonymCount']}개"
    )

    if warnings:
        print(f"[WARN] 경고 {len(warnings)}건:")
        for w in warnings[:20]:
            print(f"  - {w}")
    else:
        print("[OK] 무결성 경고 0건 (결측치·중복 없음)")

    if args.check_only:
        return 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.out_dir / "topik1-vocab.json"
    js_path = args.out_dir / "topik1-vocab.js"

    if args.pretty:
        json_text = json.dumps(db, ensure_ascii=False, indent=2)
    else:
        json_text = json.dumps(db, ensure_ascii=False, separators=(",", ":"))

    json_path.write_text(json_text + "\n", encoding="utf-8")

    # 로컬 file:// 미리보기와 정적 HTML에서 CORS 없이 즉시 사용 가능한 JS 번들 동시 생성
    compact_text = json.dumps(db, ensure_ascii=False, separators=(",", ":"))
    js_header = (
        "/* Auto-generated by scripts/build_topik1_db.py — 직접 수정하지 말고 CSV 수정 후 스크립트를 재실행하세요. */\n"
    )
    js_path.write_text(f"{js_header}window.TOPIK1_VOCAB_DB={compact_text};\n", encoding="utf-8")

    print(f"[WRITE] {json_path.relative_to(ROOT_DIR)} ({json_path.stat().st_size / 1024:.1f} KB)")
    print(f"[WRITE] {js_path.relative_to(ROOT_DIR)} ({js_path.stat().st_size / 1024:.1f} KB)")

    if args.export_anki:
        anki_path = args.out_dir / "topik1-anki.tsv"
        export_anki_tsv(db, anki_path)
        print(f"[WRITE] {anki_path.relative_to(ROOT_DIR)} ({anki_path.stat().st_size / 1024:.1f} KB)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
