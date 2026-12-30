#!/usr/bin/env python3
"""
scripts/build_stdict_index.py
sources/dict/*.xls (국립국어원 표준국어대사전 전체 내려받기) -> dist/stdict/stdict.sqlite

사용법:
  python scripts/build_stdict_index.py
  python scripts/build_stdict_index.py --force

출력:
  - dist/stdict/stdict.sqlite (433,588건 로컬 고속 조회 DB, git 제외)
  - dist/stdict/index_meta.json (구축 통계 및 검증 메타)
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import glob
import json
import os
import re
import sqlite3
import time
from collections import Counter
from pathlib import Path

import xlrd

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "sources" / "dict"
OUT_DIR = ROOT_DIR / "dist" / "stdict"
DB_PATH = OUT_DIR / "stdict.sqlite"
META_PATH = OUT_DIR / "index_meta.json"

HOMONYM_RE = re.compile(r"\((\d+)\)\s*$")
POS_TAG_RE = re.compile(r"「([^」]+)」")
LENGTH_MARK_RE = re.compile(r"[ː:]")


def parse_headword(raw: str) -> tuple[str, str, str]:
    """
    표준국어대사전 어휘 문자열을 파싱한다.
    예: '대솔(03)' -> ('대솔', '대솔', '03')
        '대솔-하다' -> ('대솔하다', '대솔하다', '')
        '가^있다'   -> ('가있다', '가 있다', '')
        '-가(02)'  -> ('-가', '-가', '02')  (선행/후행 하이픈은 접사 표지이므로 별도 보존)
    """
    s = raw.strip()
    homonym = ""
    m = HOMONYM_RE.search(s)
    if m:
        homonym = m.group(1)
        s = s[: m.start()].strip()

    # 접사/어미 선행·후행 하이픈은 구분 유지하되 내부 합성어 경계 '-' 제거
    leading_dash = s.startswith("-")
    trailing_dash = s.endswith("-") and len(s) > 1
    core = s.strip("-")
    clean_spaced = re.sub(r"\s+", " ", core.replace("-", "").replace("^", " ")).strip()
    clean_compact = clean_spaced.replace(" ", "")
    if leading_dash:
        clean_compact = "-" + clean_compact
        clean_spaced = "-" + clean_spaced
    if trailing_dash:
        clean_compact = clean_compact + "-"
        clean_spaced = clean_spaced + "-"
    return clean_compact, clean_spaced, homonym


def parse_pos(raw: str) -> str:
    tags = POS_TAG_RE.findall(raw or "")
    if not tags:
        cleaned = (raw or "").strip()
        return cleaned if cleaned else ""
    return ",".join(dict.fromkeys(t.strip() for t in tags if t.strip()))


def normalize_pron_raw(pron_raw: str) -> tuple[str, str]:
    """
    '[대ː외/대ː웨]' -> ('대외/대웨', '대외 / 대웨')
    장음표(ː)와 대괄호([])를 제거한 기본 정규화 발음을 만든다.
    """
    s = (pron_raw or "").strip()
    if not s:
        return "", ""
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1].strip()
    no_len = LENGTH_MARK_RE.sub("", s)
    # 중복 후보 제거 (장음만 다르던 복수 발음이 장음 제거 후 같아지는 경우: 예 [눈ː/눈] -> 눈)
    parts = [p.strip() for p in no_len.split("/") if p.strip()]
    deduped = list(dict.fromkeys(parts))
    return "/".join(deduped), " / ".join(deduped)


def build_index(force: bool = False) -> None:
    if DB_PATH.exists() and not force:
        print(f"[SKIP] 이미 존재합니다: {DB_PATH} (--force 로 재구축)")
        return

    files = sorted(SRC_DIR.glob("*.xls"))
    if not files:
        raise FileNotFoundError(f"사전 XLS 파일이 없습니다: {SRC_DIR}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_db = DB_PATH.with_name(DB_PATH.name + ".tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    t0 = time.time()
    conn = sqlite3.connect(str(tmp_db))
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA journal_mode = OFF;
        PRAGMA synchronous = OFF;
        PRAGMA temp_store = MEMORY;

        CREATE TABLE entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_headword TEXT NOT NULL,
            clean_word TEXT NOT NULL,
            clean_spaced TEXT NOT NULL,
            homonym TEXT NOT NULL,
            unit TEXT NOT NULL,
            origin_type TEXT NOT NULL,
            hanja TEXT NOT NULL,
            pron_raw TEXT NOT NULL,
            pron_norm TEXT NOT NULL,
            pron_spaced TEXT NOT NULL,
            pos_list TEXT NOT NULL,
            conjugation TEXT NOT NULL,
            definition TEXT NOT NULL,
            category TEXT NOT NULL,
            source_file TEXT NOT NULL,
            source_row INTEGER NOT NULL
        );
        """
    )

    total = 0
    unit_counts: Counter[str] = Counter()
    pron_nonempty = 0
    pron_multi = 0
    pos_counts: Counter[str] = Counter()

    insert_sql = """
        INSERT INTO entries (
            raw_headword, clean_word, clean_spaced, homonym, unit, origin_type,
            hanja, pron_raw, pron_norm, pron_spaced, pos_list, conjugation,
            definition, category, source_file, source_row
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    for fpath in files:
        wb = xlrd.open_workbook(str(fpath), on_demand=True)
        sh = wb.sheet_by_index(0)
        hdr = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
        col = {name: i for i, name in enumerate(hdr)}

        batch = []
        for r in range(1, sh.nrows):
            raw_hw = str(sh.cell_value(r, col["어휘"])).strip()
            clean_w, clean_sp, hom = parse_headword(raw_hw)
            unit = str(sh.cell_value(r, col["구성 단위"])).strip()
            origin_type = str(sh.cell_value(r, col["고유어 여부"])).strip()
            hanja = str(sh.cell_value(r, col["원어"])).strip()
            pron_raw = str(sh.cell_value(r, col["발음"])).strip()
            pron_norm, pron_sp = normalize_pron_raw(pron_raw)
            pos_list = parse_pos(str(sh.cell_value(r, col["품사"])))
            conj = str(sh.cell_value(r, col["활용"])).strip()
            defn = re.sub(r"\s+", " ", str(sh.cell_value(r, col["뜻풀이"])).strip())
            cat = re.sub(r"\s+", " ", str(sh.cell_value(r, col["범주"])).strip())

            unit_counts[unit] += 1
            if pron_norm:
                pron_nonempty += 1
                if "/" in pron_norm:
                    pron_multi += 1
            if pos_list:
                pos_counts[pos_list.split(",")[0]] += 1

            batch.append((
                raw_hw, clean_w, clean_sp, hom, unit, origin_type,
                hanja, pron_raw, pron_norm, pron_sp, pos_list, conj,
                defn[:600], cat[:200], fpath.name, r + 1,
            ))
            total += 1
            if len(batch) >= 10000:
                cur.executemany(insert_sql, batch)
                batch.clear()
        if batch:
            cur.executemany(insert_sql, batch)
        wb.release_resources()

    cur.executescript(
        """
        CREATE INDEX idx_clean_word ON entries(clean_word);
        CREATE INDEX idx_clean_spaced ON entries(clean_spaced);
        CREATE INDEX idx_clean_hom ON entries(clean_word, homonym);
        CREATE INDEX idx_unit_clean ON entries(unit, clean_word);
        """
    )
    conn.commit()
    conn.close()
    os.replace(tmp_db, DB_PATH)

    elapsed = round(time.time() - t0, 2)
    meta = {
        "sourceDir": str(SRC_DIR),
        "sourceFiles": len(files),
        "totalEntries": total,
        "pronNonEmpty": pron_nonempty,
        "pronMultiCandidate": pron_multi,
        "unitCounts": dict(unit_counts),
        "topPosCounts": dict(pos_counts.most_common(20)),
        "elapsedSeconds": elapsed,
    }
    META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] {DB_PATH} 구축 완료 ({total:,}건, 발음보유 {pron_nonempty:,}건, 복수발음 {pron_multi:,}건, {elapsed}s)")


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="표준국어대사전 XLS -> SQLite 로컬 인덱스 구축")
    ap.add_argument("--force", action="store_true", help="기존 DB 덮어쓰기")
    args = ap.parse_args()
    build_index(force=args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
