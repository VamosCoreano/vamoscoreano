#!/usr/bin/env python3
"""
content/scripts/merge_final.py
chunks/passed/ -> output/topik_mid_3000.json, output/topik_mid_3000.csv

  python scripts/merge_final.py
  python scripts/merge_final.py --level topik56    # -> topik56/output/topik_adv_4500.*

raw 의 모든 청크가 passed 에 있어야 병합한다. 확정 뒤에 바뀐 파일이 섞이지 않도록 Gate 1 검사를
한 번 더 하고, 문제가 있으면 아무것도 쓰지 않고 exit 1 로 끝낸다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import csv
import hashlib
import io
import json
from collections import Counter

from gate1_check import FIELDS, check_chunk
from levels import BASE_DIR, CHUNKS_DIR, CONFIG, add_level_argument

OUTPUT_DIR = BASE_DIR / "output"
NAME = CONFIG["output"]
EXPECTED_TOTAL = CONFIG["total"]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="확정된 청크를 병합한다")
    add_level_argument(ap)
    ap.parse_args()
    chunk_ids = [p.stem for p in sorted((CHUNKS_DIR / "raw").glob("*.json"))]
    if not chunk_ids:
        print("[실패] chunks/raw/ 가 비어 있습니다.", file=sys.stderr)
        return 1
    missing = [c for c in chunk_ids if not (CHUNKS_DIR / "passed" / f"{c}.json").exists()]
    if missing:
        manual = [c for c in missing if (CHUNKS_DIR / "manual_review" / f"{c}.json").exists()]
        print(f"[실패] 확정되지 않은 청크 {len(missing)}/{len(chunk_ids)}개: {', '.join(missing)}", file=sys.stderr)
        if manual:
            print(f"       그중 수동 검토 대기: {', '.join(manual)}", file=sys.stderr)
        return 1
    broken = [r for r in (check_chunk(c, "passed") for c in chunk_ids) if not r["passed"]]
    if broken:
        print("[실패] passed 청크가 Gate 1 을 통과하지 못했습니다.", file=sys.stderr)
        print(json.dumps(broken, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    items = []
    for c in chunk_ids:
        chunk = json.loads((CHUNKS_DIR / "passed" / f"{c}.json").read_bytes().decode("utf-8-sig"))
        items += [{f: it[f] for f in FIELDS} for it in chunk]
    items.sort(key=lambda it: it["id"])
    duplicates = [i for i, n in Counter(it["id"] for it in items).items() if n > 1]
    if duplicates:
        print(f"[실패] 중복 ID {len(duplicates)}건: {', '.join(duplicates[:20])}", file=sys.stderr)
        return 1

    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, FIELDS)
    writer.writeheader()
    writer.writerows(items)
    outputs = {
        f"{NAME}.json": (json.dumps(items, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        f"{NAME}.csv": buffer.getvalue().encode("utf-8-sig"),
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, data in outputs.items():
        (OUTPUT_DIR / name).write_bytes(data)

    print(f"[OK] 청크 {len(chunk_ids)}개, 총 단어 {len(items):,}개, 중복 ID 0건")
    if len(items) != EXPECTED_TOTAL:
        print(f"[주의] 목표 {EXPECTED_TOTAL:,}개와 다릅니다.")
    for name, data in outputs.items():
        print(f"     output/{name}  SHA-256 {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
