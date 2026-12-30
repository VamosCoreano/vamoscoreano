#!/usr/bin/env python3
"""
scripts/validate_stdict_topik1.py
표준국어대사전 SQLite 인덱스(dist/stdict/stdict.sqlite)와 content/topik1.csv 1,500어를
전수 대조하여 발음 정규화 규약을 검증하고 리포트를 생성한다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "dist" / "stdict" / "stdict.sqlite"
TOPIK1_CSV = ROOT_DIR / "content" / "topik1.csv"
OUT_JSON = ROOT_DIR / "dist" / "stdict" / "topik1_validation.json"

SUP_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+$")


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    with TOPIK1_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        t1 = list(csv.DictReader(f))

    stats: Counter[str] = Counter()
    mismatches = []
    multi_first = []
    multi_kept_full = []
    empty_pron_diff = []
    not_found = []

    for row in t1:
        kr = row["Vocabulario"].strip()
        kr_clean = SUP_RE.sub("", kr).strip()
        t1_pron = re.sub(r"\s*/\s*", " / ", row["Pronunciación"].strip())
        pos = row["Tipo"].strip()
        es = row["Significado"].strip()

        cands = cur.execute(
            "SELECT * FROM entries WHERE clean_word = ? AND unit = '단어'", (kr_clean,)
        ).fetchall()
        if not cands:
            cands = cur.execute(
                "SELECT * FROM entries WHERE clean_spaced = ?", (kr_clean,)
            ).fetchall()
        if not cands:
            cands = cur.execute(
                "SELECT * FROM entries WHERE clean_word = ?", (kr_clean.replace(" ", ""),)
            ).fetchall()

        if not cands:
            stats["not_in_stdict"] += 1
            not_found.append({"id": row["ID"], "kr": kr, "t1_pron": t1_pron, "pos": pos, "es": es})
            continue

        prons = list(dict.fromkeys(c["pron_spaced"] for c in cands if c["pron_spaced"]))
        if not prons:
            stats["stdict_empty_pron"] += 1
            if t1_pron != kr_clean:
                empty_pron_diff.append({
                    "id": row["ID"], "kr": kr, "t1_pron": t1_pron,
                    "pos": pos, "origin": cands[0]["origin_type"],
                })
            continue

        first_variants = list(dict.fromkeys(p.split(" / ")[0] for p in prons))
        all_variants = list(dict.fromkeys(v for p in prons for v in p.split(" / ")))

        if t1_pron in prons:
            stats["exact_match_full"] += 1
            if "/" in t1_pron:
                multi_kept_full.append({"id": row["ID"], "kr": kr, "t1_pron": t1_pron, "stdict_prons": prons})
        elif t1_pron in first_variants:
            stats["exact_match_first_variant"] += 1
            multi_first.append({"id": row["ID"], "kr": kr, "t1_pron": t1_pron, "stdict_prons": prons})
        elif t1_pron in all_variants:
            stats["match_other_variant"] += 1
            mismatches.append({
                "kind": "OTHER_VARIANT", "id": row["ID"], "kr": kr, "t1_pron": t1_pron,
                "stdict_prons": prons, "pos": pos, "es": es,
            })
        else:
            stats["mismatch"] += 1
            mismatches.append({
                "kind": "MISMATCH", "id": row["ID"], "kr": kr, "t1_pron": t1_pron,
                "stdict_prons": prons, "pos": pos, "es": es,
                "cands": [
                    {"raw": c["raw_headword"], "pos": c["pos_list"], "pron": c["pron_raw"], "def": c["definition"][:80]}
                    for c in cands[:5]
                ],
            })

    report = {
        "total": len(t1),
        "stats": dict(stats),
        "multi_kept_full": multi_kept_full,
        "multi_first_count": len(multi_first),
        "multi_first_sample": multi_first,
        "empty_pron_diff": empty_pron_diff,
        "mismatches": mismatches,
        "not_found": not_found,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== TOPIK 1 vs STDICT SUMMARY ===")
    for k, v in stats.most_common():
        print(f"  {k}: {v}")
    print(f"\n--- multi_kept_full ({len(multi_kept_full)}) ---")
    for x in multi_kept_full:
        print(" ", x)
    print(f"\n--- stdict_empty_pron where t1_pron != kr_clean ({len(empty_pron_diff)}) ---")
    for x in empty_pron_diff:
        print(" ", x)
    print(f"\n--- mismatches & other_variant ({len(mismatches)}) ---")
    for x in mismatches:
        print(f"  [{x['kind']}] {x['id']} {x['kr']}: t1='{x['t1_pron']}' vs stdict={x['stdict_prons']} ({x['pos']}, {x['es'][:30]})")
    print(f"\n--- multi_first sample (total={len(multi_first)}) ---")
    for x in multi_first[:35]:
        print(f"  {x['id']} {x['kr']}: t1='{x['t1_pron']}' vs stdict={x['stdict_prons']}")
    print(f"\n--- not_in_stdict ({len(not_found)}) ---")
    for x in not_found[:30]:
        print(f"  {x['id']} {x['kr']}: t1='{x['t1_pron']}' ({x['pos']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
