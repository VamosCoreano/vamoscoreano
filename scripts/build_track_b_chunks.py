#!/usr/bin/env python3
"""
scripts/build_track_b_chunks.py
Track A 확정 결과(dist/vocab_pipeline/track_a/passed/*.json)를 7,500어 매핑 데이터에 병합하고,
Gate 1 결정론적 무결성 검사를 통과시킨 뒤, 전수 2차·3차 병렬 검수용 Track B 청크
(M001..M060 = 3,000어, A001..A090 = 4,500어, 각 50어)를 생성하고 LEDGER.json에 등록한다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import os
import re
import time
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PIPE_DIR = ROOT_DIR / "dist" / "vocab_pipeline"
TRACK_A_PASSED = PIPE_DIR / "track_a" / "passed"
TRACK_B_DIR = PIPE_DIR / "track_b"
LEDGER_PATH = PIPE_DIR / "LEDGER.json"

VALID_TIPOS = {
    "Sustantivo", "Verbo", "Adjetivo", "Adverbio",
    "Determinante", "Pronombre", "Numeral", "Interjección",
}
PRON_VALID_RE = re.compile(r"^[가-힣]+(?: / [가-힣]+)*$")


def atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)


def normalize_pron_spacing(p: str) -> str:
    s = re.sub(r"\s+", " ", (p or "").strip())
    s = s.replace("ː", "").replace(":", "").replace("[", "").replace("]", "")
    s = re.sub(r"\s*/\s*", " / ", s)
    parts = list(dict.fromkeys(x.strip() for x in s.split("/") if x.strip()))
    return " / ".join(parts)


def load_track_a_resolutions() -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    for p in sorted(TRACK_A_PASSED.glob("PA*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for it in data.get("items", []):
            by_id[it["id"]] = it
    return by_id


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")

    ta_map = load_track_a_resolutions()
    print(f"[INFO] Track A 확정 항목 로드: {len(ta_map):,}건")

    for sub in ("chunks", "pass1", "patched", "pass2", "pass3", "passed"):
        (TRACK_B_DIR / sub).mkdir(parents=True, exist_ok=True)

    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    existing_b = {u["unitId"]: u for u in ledger.get("track_b", [])}
    new_track_b = []

    gate1_errors = []
    change_stats: Counter[str] = Counter()

    for level, prefix in (("topik34", "M"), ("topik56", "A")):
        mapped = json.loads((PIPE_DIR / f"{level}_mapped.json").read_text(encoding="utf-8"))
        resolved_records = []

        for r in mapped["records"]:
            rec = dict(r)
            ta = ta_map.get(rec["id"])
            if ta:
                new_pron = normalize_pron_spacing(ta["pron"])
                if new_pron != rec["proposed_pron"]:
                    change_stats[f"{level}_pron_changed_by_track_a"] += 1
                rec["pron"] = new_pron
                if ta.get("tipo") and ta["tipo"] != rec["tipo"]:
                    change_stats[f"{level}_tipo_changed_by_track_a"] += 1
                    rec["tipo"] = ta["tipo"]
                for k in ("meaning_es", "example_ko", "example_es", "grammar_note_es"):
                    if ta.get(k) and ta[k] != rec[k]:
                        change_stats[f"{level}_{k}_changed_by_track_a"] += 1
                        rec[k] = ta[k]
                rec["track_a_verified"] = True
            else:
                rec["pron"] = normalize_pron_spacing(rec["proposed_pron"])
                rec["track_a_verified"] = False

            rec["phoneticChange"] = rec["clean"] != rec["pron"]

            # Gate 1 mechanical invariants
            if not PRON_VALID_RE.match(rec["pron"]):
                gate1_errors.append(f"{rec['id']} {rec['vocab']}: 비정상 발음 표기 '{rec['pron']}'")
            if rec["tipo"] not in VALID_TIPOS:
                gate1_errors.append(f"{rec['id']} {rec['vocab']}: 비정상 Tipo '{rec['tipo']}'")
            for f_name in ("meaning_es", "example_ko", "example_es", "grammar_note_es"):
                if not rec[f_name].strip():
                    gate1_errors.append(f"{rec['id']} {rec['vocab']}: 빈 필드 '{f_name}'")

            resolved_records.append(rec)

        atomic_write_json(PIPE_DIR / f"{level}_track_a_resolved.json", {
            "level": level,
            "total": len(resolved_records),
            "phoneticChangeCount": sum(1 for x in resolved_records if x["phoneticChange"]),
            "trackAVerifiedCount": sum(1 for x in resolved_records if x["track_a_verified"]),
            "records": resolved_records,
        })

        # Split into 50-word chunks (M001..M060, A001..A090)
        for idx in range(0, len(resolved_records), 50):
            cnum = idx // 50 + 1
            cid = f"{prefix}{cnum:03d}"
            chunk_items = []
            for rec in resolved_records[idx : idx + 50]:
                # Keep chunk compact & high-signal for zero-skim 50-item audit
                chunk_items.append({
                    "seq": rec["seq"],
                    "id": rec["id"],
                    "ex_id": rec["ex_id"],
                    "vocab": rec["vocab"],
                    "clean": rec["clean"],
                    "pron": rec["pron"],
                    "phoneticChange": rec["phoneticChange"],
                    "match_status": rec["match_status"],
                    "track_a_verified": rec["track_a_verified"],
                    "stdict_raw_prons": rec["stdict_raw_prons"],
                    "tipo": rec["tipo"],
                    "kr_pos": rec["kr_pos"],
                    "ref_sentido": rec["ref_sentido"],
                    "ref_aviso": rec["ref_aviso"],
                    "meaning_es": rec["meaning_es"],
                    "example_ko": rec["example_ko"],
                    "example_es": rec["example_es"],
                    "grammar_note_es": rec["grammar_note_es"],
                })
            out_file = TRACK_B_DIR / "chunks" / f"{cid}.json"
            atomic_write_json(out_file, {
                "chunk_id": cid,
                "track": "track_b",
                "level": level,
                "count": len(chunk_items),
                "items": chunk_items,
            })

            prev = existing_b.get(cid)
            if prev and prev.get("status") in ("pass1_done", "pass2_done", "passed"):
                new_track_b.append(prev)
            else:
                new_track_b.append({
                    "unitId": cid,
                    "track": "track_b",
                    "level": level,
                    "count": len(chunk_items),
                    "inputFile": str(out_file),
                    "status": "pending",
                    "pass1Done": False,
                    "pass1Findings": 0,
                    "pass2Done": False,
                    "pass2Findings": 0,
                    "pass3Needed": False,
                    "pass3Done": False,
                    "lastError": None,
                })

    ledger["track_b"] = new_track_b
    ledger["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    atomic_write_json(LEDGER_PATH, ledger)

    print(f"[STATS] Track A 반영 변경 내역: {dict(change_stats)}")
    print(f"[OK] Track B 청크 {len(new_track_b)}개 생성 완료 (M001~M060: 60개, A001~A090: 90개)")
    if gate1_errors:
        print(f"[ERROR] Gate 1 오류 {len(gate1_errors)}건:", file=sys.stderr)
        for e in gate1_errors[:30]:
            print("  -", e, file=sys.stderr)
        return 1
    print("[OK] Gate 1 전수 무결성 0건 오류 통과!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
