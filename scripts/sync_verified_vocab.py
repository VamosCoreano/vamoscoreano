#!/usr/bin/env python3
"""
scripts/sync_verified_vocab.py
Track A + Track B 검수 완료 결과를 content/topik34.csv, content/topik56.csv 및
dist/vocab_pipeline/final/* (풍부화 JSON/CSV)로 원자적 반영하고,
scripts/build_vocab.py check (및 전수 통과 시 db)까지 검증한다.

- Track B passed 청크: Estado = 'aprobado' (2~3중 독립 검수 확정!)
- 아직 Track B 미도달 청크(중단/이어달리기 시): Track A 확정 발음+예문은 채우되 Estado = 'candidato' 유지
  -> 언제 멈춰도 데이터 정합성 100% 보장, 이어달리기 시 passed 청크만 자동으로 aprobado로 승격!
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import csv
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PIPE_DIR = ROOT_DIR / "dist" / "vocab_pipeline"
TRACK_B_PASSED = PIPE_DIR / "track_b" / "passed"
FINAL_DIR = PIPE_DIR / "final"
BACKUP_DIR = PIPE_DIR / "backups"

CSV_FIELDS = [
    "ID", "Estado", "Vocabulario", "Pronunciación", "Significado", "Tipo",
    "Ejemplo (KR)", "Ejemplo (ES)",
    "Ref. sentido", "Ref. categoría", "Ref. acepciones", "Ref. colocaciones",
    "Ref. sinónimos", "Ref. antónimos", "Ref. frec. 2002", "Ref. frec. 2009",
    "Ref. aviso", "Ref. fuente",
]


def write_csv_atomic(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for row in rows:
            w.writerow({k: f" {v}" if str(v)[:1] in tuple("=+-@") else v for k, v in row.items()})
    os.replace(tmp, path)


def sync_level(level: str, prefix: str) -> dict:
    # Always read original Ref.* columns from backup (or current CSV) so Ref.* never degrades
    orig_csv = BACKUP_DIR / f"{level}.csv.orig"
    if not orig_csv.exists():
        orig_csv = ROOT_DIR / "content" / f"{level}.csv"
    with orig_csv.open("r", encoding="utf-8-sig", newline="") as f:
        orig_rows = list(csv.DictReader(f))

    ta_resolved = json.loads((PIPE_DIR / f"{level}_track_a_resolved.json").read_text(encoding="utf-8"))
    ta_by_id = {r["id"]: r for r in ta_resolved["records"]}

    tb_by_id: dict[str, dict] = {}
    passed_chunks = 0
    for p in sorted(TRACK_B_PASSED.glob(f"{prefix}*.json")):
        ch = json.loads(p.read_text(encoding="utf-8"))
        passed_chunks += 1
        for it in ch["items"]:
            tb_by_id[it["id"]] = it

    out_rows = []
    enriched_items = []
    states: Counter[str] = Counter()

    for orig in orig_rows:
        item_id = orig["ID"].strip()
        ta = ta_by_id[item_id]
        tb = tb_by_id.get(item_id)
        src = tb if tb else ta
        estado = "aprobado" if tb else "candidato"
        states[estado] += 1

        row = dict(orig)
        row["Estado"] = estado
        row["Pronunciación"] = src["pron"]
        row["Significado"] = src["meaning_es"]
        row["Tipo"] = src["tipo"]
        row["Ejemplo (KR)"] = src["example_ko"]
        row["Ejemplo (ES)"] = src["example_es"]
        out_rows.append(row)

        enriched_items.append({
            "id": item_id,
            "ex_id": ta["ex_id"],
            "estado": estado,
            "vocab": row["Vocabulario"].strip(),
            "clean": ta["clean"],
            "pron": src["pron"],
            "phoneticChange": ta["clean"] != src["pron"],
            "tipo": src["tipo"],
            "kr_pos": row["Ref. categoría"].strip(),
            "meaning_es": src["meaning_es"],
            "example_ko": src["example_ko"],
            "example_es": src["example_es"],
            "grammar_note_es": src["grammar_note_es"],
            "ref_sentido": row["Ref. sentido"].strip(),
            "stdict_raw_prons": ta["stdict_raw_prons"],
            "match_status": ta["match_status"],
            "track_a_verified": ta["track_a_verified"],
            "track_b_passed": bool(tb),
        })

    target_csv = ROOT_DIR / "content" / f"{level}.csv"
    write_csv_atomic(target_csv, CSV_FIELDS, out_rows)

    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    enriched_path = FINAL_DIR / f"{level}_enriched.json"
    tmp_j = enriched_path.with_name(enriched_path.name + ".tmp")
    tmp_j.write_text(json.dumps({
        "level": level,
        "total": len(enriched_items),
        "aprobado": states["aprobado"],
        "candidato": states["candidato"],
        "passed_chunks": passed_chunks,
        "phoneticChangeCount": sum(1 for x in enriched_items if x["phoneticChange"]),
        "items": enriched_items,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_j, enriched_path)

    print(f"[SYNC] {level}: passed_chunks={passed_chunks} | aprobado={states['aprobado']:,} | candidato={states['candidato']:,} -> content/{level}.csv")
    return {
        "level": level,
        "total": len(enriched_items),
        "passed_chunks": passed_chunks,
        "aprobado": states["aprobado"],
        "candidato": states["candidato"],
        "phoneticChangeCount": sum(1 for x in enriched_items if x["phoneticChange"]),
    }


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="검수 확정 결과를 content CSV 및 최종 DB로 동기화")
    ap.add_argument("--build-db", action="store_true", help="전수 승인(aprobado)된 레벨의 data/*.json·.js도 빌드")
    args = ap.parse_args()

    stats = []
    for level, prefix in (("topik34", "M"), ("topik56", "A")):
        st = sync_level(level, prefix)
        stats.append(st)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "build_vocab.py"), "check", "--level", level],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )
        print(proc.stdout.strip())
        if proc.returncode != 0:
            print(proc.stderr.strip(), file=sys.stderr)
            return proc.returncode

        if args.build_db and st["aprobado"] == st["total"]:
            proc2 = subprocess.run(
                [sys.executable, str(ROOT_DIR / "scripts" / "build_vocab.py"), "db", "--level", level],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
            print(proc2.stdout.strip())
            if proc2.returncode != 0:
                print(proc2.stderr.strip(), file=sys.stderr)
                return proc2.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
