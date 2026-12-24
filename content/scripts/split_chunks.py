#!/usr/bin/env python3
"""
content/scripts/split_chunks.py
input/words.xlsx 또는 input/words.csv -> chunks/raw/001.json ~ (50개 단위)

  python scripts/split_chunks.py            # raw 가 비어 있을 때만 생성
  python scripts/split_chunks.py --force    # raw 를 지우고 다시 생성
  python scripts/split_chunks.py --level topik56   # topik56/ 폴더에서 실행

행 순서대로 TOPIK_MID_0001 (topik56 은 TOPIK_ADV_0001) 부터 ID 를 붙인다. 첫 행은 열 이름이어야 하고 단어 열은 필수다.
품사와 길잡이말(hint) 열은 있으면 함께 옮긴다. hint 는 다의어·동음이의어의 뜻을 정하는 데만 쓴다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

from levels import BASE_DIR, CHUNKS_DIR, CONFIG, add_level_argument

INPUT_DIR = BASE_DIR / "input"
RAW_DIR = CHUNKS_DIR / "raw"

CHUNK_SIZE = 50
EXPECTED_TOTAL = CONFIG["total"]

# 앞에 있는 이름을 먼저 찾는다. content/topik34.csv, topik56.csv 의 열 이름도 포함한다.
COLUMNS = {
    "word": ("word", "단어", "표제어", "어휘", "vocabulario", "vocabulary"),
    "pos": ("pos", "품사", "tipo", "part of speech"),
    "hint": ("hint", "길잡이말", "ref. sentido", "의미", "뜻", "meaning"),
}


class InputError(Exception):
    pass


def find_input() -> Path:
    for name in ("words.xlsx", "words.csv"):
        if (INPUT_DIR / name).exists():
            return INPUT_DIR / name
    raise InputError("input/words.xlsx 또는 input/words.csv 가 없습니다.")


def read_csv_rows(path: Path) -> list[list[str]]:
    data = path.read_bytes()
    # 한국어 엑셀의 기본 CSV 는 CP949 로 저장된다.
    for encoding in ("utf-8-sig", "cp949"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise InputError(f"{path.name}: UTF-8 도 CP949 도 아닙니다.")
    return list(csv.reader(io.StringIO(text, newline="")))


def read_xlsx_rows(path: Path) -> list[list[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise InputError("xlsx 를 읽으려면 openpyxl 이 필요합니다. "
                         "python -m pip install openpyxl 을 실행하거나 words.csv 로 저장하세요.") from None
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0]
        return [["" if v is None else str(v) for v in row] for row in sheet.iter_rows(values_only=True)]
    finally:
        book.close()


def load_words(path: Path) -> list[dict]:
    rows = read_xlsx_rows(path) if path.suffix == ".xlsx" else read_csv_rows(path)
    if not rows:
        raise InputError(f"{path.name}: 빈 파일입니다.")
    header = [h.strip().lower() for h in rows[0]]
    index = {}
    for field, aliases in COLUMNS.items():
        index[field] = next((header.index(a) for a in aliases if a in header), None)
    if index["word"] is None:
        raise InputError(f"{path.name}: 단어 열을 찾지 못했습니다. 첫 행: {rows[0]}\n"
                         f"       사용할 수 있는 이름: {', '.join(COLUMNS['word'])}")

    words = []
    for line, row in enumerate(rows[1:], 2):
        if not any(cell.strip() for cell in row):
            continue
        item = {f: " ".join(row[i].split()) if i is not None and i < len(row) else "" for f, i in index.items()}
        if not item["word"]:
            raise InputError(f"{path.name} {line}행: 단어가 비어 있습니다.")
        words.append(item)
    if not words:
        raise InputError(f"{path.name}: 단어가 없습니다.")
    return words


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="원본 단어 목록을 50개 단위 청크로 나눈다")
    ap.add_argument("--force", action="store_true", help="이미 있는 raw 청크를 지우고 다시 만든다")
    add_level_argument(ap)
    args = ap.parse_args()

    existing = sorted(RAW_DIR.glob("*.json"))
    if existing and not args.force:
        print(f"[건너뜀] chunks/raw/ 에 {len(existing)}개 파일이 있어 덮어쓰지 않았습니다. 다시 만들려면 --force 를 쓰세요.")
        return 0

    try:
        path = find_input()
        words = load_words(path)
    except InputError as e:
        print(f"[실패] {e}", file=sys.stderr)
        return 1

    if existing:
        started = [d for d in ("draft", "passed") if any((CHUNKS_DIR / d).glob("*.json"))]
        if started:
            print(f"[주의] {', '.join(started)} 에 작업한 청크가 있습니다. 입력 순서가 바뀌었다면 ID 가 어긋납니다.")
        for old in existing:
            old.unlink()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for n, w in enumerate(words, 1):
        item = {"id": f"{CONFIG['id_prefix']}_{n:04d}", "word": w["word"], "pos": w["pos"]}
        if w["hint"]:
            item["hint"] = w["hint"]
        items.append(item)
    chunks = [items[i:i + CHUNK_SIZE] for i in range(0, len(items), CHUNK_SIZE)]
    for no, chunk in enumerate(chunks, 1):
        text = json.dumps(chunk, ensure_ascii=False, indent=2) + "\n"
        (RAW_DIR / f"{no:03d}.json").write_text(text, encoding="utf-8", newline="\n")

    print(f"[OK] {path.name}: 단어 {len(items):,}개 -> chunks/raw/ {len(chunks)}개 파일")
    if len(items) != EXPECTED_TOTAL:
        print(f"[주의] 목표 {EXPECTED_TOTAL:,}개와 다릅니다.")
    repeated = [w for w, n in Counter(it["word"] for it in items).items() if n > 1]
    if repeated:
        print(f"[주의] 같은 표기가 여러 번 나옵니다 ({len(repeated)}개): {', '.join(repeated[:10])}")
    if any(not it["pos"] for it in items):
        print("[주의] 품사가 비어 있는 단어가 있습니다. generator 가 채웁니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
