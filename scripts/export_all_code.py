#!/usr/bin/env python3
"""
scripts/export_all_code.py
Vamos Coreano 저장소의 모든 텍스트 파일 경로와 내용을 단일(또는 분할) 텍스트로 내보내는 도구.

사용 예:
  python scripts/export_all_code.py --mode full              # 모든 텍스트 파일 100% 전체 내보내기
  python scripts/export_all_code.py --mode no-staging        # normas_staging/ 제외 전체 (프로덕션 + token_fire)
  python scripts/export_all_code.py --mode core              # 다른 AI 모델 컨텍스트 창 최적화용 (대용량 데이터는 요약)
  python scripts/export_all_code.py --mode full --split-mb 5 # 5MB 단위로 분할 저장
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT_DIR / "all_code_exports"

EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "node_modules",
    "all_code_exports",
    "audit_staging",
    "_archive",
    "sources",
    "base_data_staging",
}

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".bmp", ".tiff",
    ".pdf", ".zip", ".gz", ".7z", ".rar", ".woff", ".woff2", ".ttf", ".otf",
    ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".pyc", ".exe", ".dll",
}

DATA_HEAVY_PREFIXES = (
    "normas_staging/",
    "token_fire/_parts/",
    "token_fire/media/",
)

DATA_HEAVY_FILES = {
    "data/topik1-vocab.json",
    "data/topik1-vocab.js",
    "content/topik1.csv",
    "token_fire/data/particulas-db.json",
    "token_fire/data/particulas-db.js",
    "token_fire/data/particulas-quiz-deck.json",
    "token_fire/data/particulas-quiz-deck.js",
}


def is_binary_bytes(sample: bytes) -> bool:
    if b"\x00" in sample:
        return True
    try:
        sample.decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def collect_files(root: Path, mode: str) -> tuple[list[Path], list[tuple[str, str]]]:
    included: list[Path] = []
    skipped: list[tuple[str, str]] = []

    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        parts = rel.split("/")

        if any(part in EXCLUDED_DIRS for part in parts):
            continue
        if rel == "all_code.txt":
            continue
        if mode in ("no-staging", "core") and parts[0] == "normas_staging":
            skipped.append((rel, f"excluded by mode={mode}"))
            continue
        if p.suffix.lower() in BINARY_EXTS:
            skipped.append((rel, f"binary ext ({p.suffix.lower()})"))
            continue

        raw_head = p.read_bytes()[:8192]
        if is_binary_bytes(raw_head):
            skipped.append((rel, "binary / non-utf8 bytes"))
            continue

        included.append(p)

    return included, skipped


def format_file_block(root: Path, path: Path, mode: str) -> str:
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    size = path.stat().st_size

    is_heavy = (
        rel in DATA_HEAVY_FILES
        or any(rel.startswith(pref) for pref in DATA_HEAVY_PREFIXES)
    )

    if mode == "core" and is_heavy:
        preview = "\n".join(lines[:15])
        if len(preview) > 1200:
            preview = preview[:1200] + "\n... [line truncated]"
        body = (
            f"[SUMMARY ONLY in core mode — full file has {size:,} bytes, {len(lines):,} lines]\n"
            f"--- PREVIEW ---\n{preview}\n"
        )
    else:
        body = text if text.endswith("\n") else text + "\n"

    header = (
        f"\n{'=' * 80}\n"
        f"FILE: {rel} | SIZE: {size:,} bytes | LINES: {len(lines):,}\n"
        f"{'=' * 80}\n"
    )
    return header + body


def write_output(out_path: Path, chunks: list[str], split_mb: float) -> list[Path]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if split_mb <= 0:
        out_path.write_text("".join(chunks), encoding="utf-8")
        return [out_path]

    max_bytes = int(split_mb * 1024 * 1024)
    written: list[Path] = []
    part_idx = 1
    buf: list[str] = []
    buf_bytes = 0

    def flush():
        nonlocal part_idx, buf, buf_bytes
        if not buf:
            return
        part_path = out_path.with_name(f"{out_path.stem}_part{part_idx:02d}{out_path.suffix}")
        part_path.write_text("".join(buf), encoding="utf-8")
        written.append(part_path)
        part_idx += 1
        buf = []
        buf_bytes = 0

    for chunk in chunks:
        cb = len(chunk.encode("utf-8"))
        if buf and buf_bytes + cb > max_bytes:
            flush()
        buf.append(chunk)
        buf_bytes += cb
    flush()
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Vamos Coreano 전체 코드/텍스트 덤프 생성기")
    parser.add_argument(
        "--mode",
        choices=("full", "no-staging", "core"),
        default="full",
        help="full=모든 텍스트 100%%, no-staging=normas_staging 제외, core=AI 컨텍스트 최적화(대형 데이터 요약)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="출력 파일 경로 (기본값: all_code_exports/all_code_<mode>.txt)",
    )
    parser.add_argument(
        "--split-mb",
        type=float,
        default=0.0,
        help="0보다 크면 지정 MB 단위로 분할 저장 (예: --split-mb 4)",
    )
    args = parser.parse_args()

    out_path = args.out or (DEFAULT_OUT_DIR / f"all_code_{args.mode}.txt")
    files, skipped = collect_files(ROOT_DIR, args.mode)

    kst = timezone(timedelta(hours=9))
    now_iso = datetime.now(kst).isoformat(timespec="seconds")

    index_lines = [
        f"VAMOS COREANO CODE EXPORT (mode={args.mode})",
        f"Generated: {now_iso}",
        f"Root: {ROOT_DIR}",
        f"Included files: {len(files)}",
        f"Skipped files: {len(skipped)}",
        "",
        "--- FILE INDEX ---",
    ]
    for p in files:
        rel = p.relative_to(ROOT_DIR).as_posix()
        index_lines.append(f"  {rel} ({p.stat().st_size:,} B)")
    if skipped:
        index_lines.append("")
        index_lines.append("--- SKIPPED (BINARY / MODE FILTER) ---")
        for rel, reason in skipped[:120]:
            index_lines.append(f"  {rel} [{reason}]")
        if len(skipped) > 120:
            index_lines.append(f"  ... and {len(skipped) - 120} more skipped entries")
    index_lines.append("")

    chunks = ["\n".join(index_lines)]
    for p in files:
        chunks.append(format_file_block(ROOT_DIR, p, args.mode))

    written = write_output(out_path, chunks, args.split_mb)
    total_bytes = sum(w.stat().st_size for w in written)
    print(f"[OK] mode={args.mode} | files={len(files)} | skipped={len(skipped)} | total={total_bytes/1024/1024:.2f} MB")
    for w in written:
        print(f"  -> {w} ({w.stat().st_size/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
