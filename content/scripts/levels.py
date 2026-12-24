"""
content/scripts/levels.py
레벨별 폴더와 이름. 네 스크립트가 함께 쓴다.

모든 스크립트는 --level topik34(기본값) 또는 --level topik56 을 받는다. 두 레벨은 폴더가 다르므로
청크 번호가 같아도 섞이지 않는다.
"""

from __future__ import annotations

import argparse
from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent.parent

LEVELS = {
    "topik34": {"dir": CONTENT_DIR, "id_prefix": "TOPIK_MID", "total": 3000, "output": "topik_mid_3000"},
    "topik56": {"dir": CONTENT_DIR / "topik56", "id_prefix": "TOPIK_ADV", "total": 4500, "output": "topik_adv_4500"},
}


def add_level_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--level", choices=LEVELS, default="topik34", help="작업할 레벨 (기본값 topik34)")


def _selected() -> str:
    """경로 상수를 import 시점에 정해야 하므로 --level 만 먼저 읽는다."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    add_level_argument(parser)
    return parser.parse_known_args()[0].level


LEVEL = _selected()
CONFIG = LEVELS[LEVEL]
BASE_DIR = CONFIG["dir"]
CHUNKS_DIR = BASE_DIR / "chunks"
