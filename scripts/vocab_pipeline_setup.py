#!/usr/bin/env python3
"""
scripts/vocab_pipeline_setup.py
백업 생성 + Track A(고위험 발음·동음이의어·외래어·누락어·품사불일치·의/이·TOPIK1 불일치) 청크 분할 +
LEDGER.json 초기화(이미 존재하는 완료 상태는 보존).
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import os
import shutil
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PIPE_DIR = ROOT_DIR / "dist" / "vocab_pipeline"
BACKUP_DIR = PIPE_DIR / "backups"
TRACK_A_DIR = PIPE_DIR / "track_a"
TRACK_B_DIR = PIPE_DIR / "track_b"
LEDGER_PATH = PIPE_DIR / "LEDGER.json"


def atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)


def backup_originals() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("topik1.csv", "topik34.csv", "topik56.csv"):
        src = ROOT_DIR / "content" / name
        dst = BACKUP_DIR / f"{name}.orig"
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)
            print(f"[BACKUP] {src.relative_to(ROOT_DIR)} -> {dst.relative_to(ROOT_DIR)}")


def chunk_list(items: list, size: int) -> list[list]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def build_track_a_chunks() -> list[dict]:
    chunks_dir = TRACK_A_DIR / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("pass1", "compiled", "pass2", "pass3", "passed"):
        (TRACK_A_DIR / sub).mkdir(parents=True, exist_ok=True)

    units = []
    cid_num = 1

    # Priority order inside each level: POS mismatch -> Homonym conflict -> Unmatched -> Multi-pron -> Loanword/empty -> UI/I
    PRIORITY = {
        "REVIEW_POS_MISMATCH": 0,
        "REVIEW_HOMONYM_CONFLICT": 1,
        "UNMATCHED_NOT_IN_STDICT": 2,
        "REVIEW_MULTI_PRON": 3,
        "STDICT_EMPTY_PRON": 4,
    }

    for level in ("topik34", "topik56"):
        mapped = json.loads((PIPE_DIR / f"{level}_mapped.json").read_text(encoding="utf-8"))
        recs = mapped["records"]

        review_q = [r for r in recs if r["match_status"] != "AUTO_EXACT"]
        review_q.sort(key=lambda r: (PRIORITY.get(r["match_status"], 9), r["seq"]))

        for part in chunk_list(review_q, 32):
            cid = f"PA{cid_num:02d}"
            cid_num += 1
            categories = sorted({r["match_status"] for r in part})
            payload = {
                "chunk_id": cid,
                "track": "track_a",
                "level": level,
                "categories": categories,
                "count": len(part),
                "items": part,
            }
            out_file = chunks_dir / f"{cid}.json"
            atomic_write_json(out_file, payload)
            units.append({
                "unitId": cid,
                "track": "track_a",
                "level": level,
                "categories": categories,
                "count": len(part),
                "inputFile": str(out_file),
                "status": "pending",
                "pass1Done": False,
                "pass2Done": False,
                "pass3Needed": False,
                "pass3Done": False,
                "findingsCount": 0,
                "lastError": None,
            })

        # Also include MULTI_UI_I_KEPT items for verification
        ui_items = [r for r in recs if r["match_status"] == "AUTO_EXACT" and r["norm_kind"] == "MULTI_UI_I_KEPT"]
        if ui_items:
            cid = f"PA{cid_num:02d}"
            cid_num += 1
            payload = {
                "chunk_id": cid,
                "track": "track_a",
                "level": level,
                "categories": ["MULTI_UI_I_KEPT"],
                "count": len(ui_items),
                "items": ui_items,
            }
            out_file = chunks_dir / f"{cid}.json"
            atomic_write_json(out_file, payload)
            units.append({
                "unitId": cid,
                "track": "track_a",
                "level": level,
                "categories": ["MULTI_UI_I_KEPT"],
                "count": len(ui_items),
                "inputFile": str(out_file),
                "status": "pending",
                "pass1Done": False,
                "pass2Done": False,
                "pass3Needed": False,
                "pass3Done": False,
                "findingsCount": 0,
                "lastError": None,
            })

    # TOPIK 1 validation discrepancies (report-only chunk PT01)
    t1_val = json.loads((ROOT_DIR / "dist" / "stdict" / "topik1_validation.json").read_text(encoding="utf-8"))
    pt01_items = t1_val["mismatches"]
    pt01_file = chunks_dir / "PT01.json"
    atomic_write_json(pt01_file, {
        "chunk_id": "PT01",
        "track": "track_a_topik1_report",
        "level": "topik1",
        "categories": ["TOPIK1_DISCREPANCY_REPORT_ONLY"],
        "count": len(pt01_items),
        "items": pt01_items,
    })
    units.append({
        "unitId": "PT01",
        "track": "track_a_topik1_report",
        "level": "topik1",
        "categories": ["TOPIK1_DISCREPANCY_REPORT_ONLY"],
        "count": len(pt01_items),
        "inputFile": str(pt01_file),
        "status": "pending",
        "pass1Done": False,
        "pass2Done": False,
        "pass3Needed": False,
        "pass3Done": False,
        "findingsCount": 0,
        "lastError": None,
    })

    return units


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    backup_originals()
    track_a_units = build_track_a_chunks()

    # Preserve existing ledger progress if re-run
    existing_units = {}
    if LEDGER_PATH.exists():
        old = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        for u in old.get("track_a", []):
            existing_units[u["unitId"]] = u

    merged_a = []
    for u in track_a_units:
        prev = existing_units.get(u["unitId"])
        if prev and prev.get("status") in ("pass1_done", "pass2_done", "passed"):
            merged_a.append(prev)
        else:
            merged_a.append(u)

    ledger = {
        "version": "1.0",
        "createdAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "track_a": merged_a,
        "track_b": existing_units.get("_track_b_placeholder", []) if not LEDGER_PATH.exists() else json.loads(LEDGER_PATH.read_text(encoding="utf-8")).get("track_b", []),
    }
    if not LEDGER_PATH.exists():
        ledger["track_b"] = []
    atomic_write_json(LEDGER_PATH, ledger)

    print(f"[OK] Track A 청크 {len(merged_a)}개 생성 완료:")
    for u in merged_a:
        print(f"  {u['unitId']:5s} | {u['level']:7s} | {u['count']:2d}개 | {','.join(u['categories'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
