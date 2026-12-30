#!/usr/bin/env python3
"""Deterministic 8-Gate Validator (Gate 1 Suite) for Vamos Coreano PDF Workbooks.

Validates:
  1. Encoding & Fonts (UTF-8, 0 U+FFFD, Gowun Batang handwriting token & PDF embedding)
  2. Zero English & Zero Romanization + Cumulative Tier-4 Payoff & Part 1 Vocab SSOT
  3. Zero Overflow / Clipping & Exact Page Count / Page Boxes (A4 & US Letter)
  4. Footer Integrity (no footer on Page 1; wordmark + blank center + resource.html on 2..32)
  5. Header Integrity (no header on Page 1; HANGUL · PART 01 + unit + NN / 32 on 2..32)
  6. Link & QR Validity (pure-Python ISO/IEC 18004 SVG QR decoder + BCH/RS + URI checks)
  7. Stroke-Order SSOT (data/hangul-strokes.json vs data/hangul-db.json geometry & rules)
  8. Grayscale Legibility & Workspace Hygiene (in-memory csGRAY luminance + preserved SHA-256)
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Final

try:
    import pymupdf  # type: ignore[import-not-found]
except ImportError:
    import fitz as pymupdf  # type: ignore[import-not-found,no-redef]

from PIL import Image

ROOT_DIR: Final[Path] = Path(__file__).resolve().parents[2]

DEFAULT_A4_PDF: Final[Path] = ROOT_DIR / "dist" / "pdf" / "vamoscoreano_hangul_part1_a4_v1.pdf"
DEFAULT_LETTER_PDF: Final[Path] = ROOT_DIR / "dist" / "pdf" / "vamoscoreano_hangul_part1_letter_v1.pdf"
DEFAULT_A4_HTML: Final[Path] = ROOT_DIR / "dist" / "preview" / "vamoscoreano_hangul_part1_a4_v1.html"
DEFAULT_LETTER_HTML: Final[Path] = ROOT_DIR / "dist" / "preview" / "vamoscoreano_hangul_part1_letter_v1.html"

BASE_CSS_PATH: Final[Path] = ROOT_DIR / "scripts" / "workbook" / "core" / "base.css"
HANGUL_DB_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-db.json"
HANGUL_STROKES_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-strokes.json"
TOPIK1_VOCAB_PATH: Final[Path] = ROOT_DIR / "data" / "topik1-vocab.json"

PT_PER_MM: Final[float] = 72.0 / 25.4
EXPECTED_PAGES: Final[int] = 32
A4_WIDTH_PT: Final[float] = 210.0 * PT_PER_MM
A4_HEIGHT_PT: Final[float] = 297.0 * PT_PER_MM
LETTER_WIDTH_PT: Final[float] = 215.9 * PT_PER_MM
LETTER_HEIGHT_PT: Final[float] = 279.4 * PT_PER_MM
MARGIN_X_PT: Final[float] = 14.0 * PT_PER_MM
MARGIN_Y_PT: Final[float] = 12.0 * PT_PER_MM

FOOTER_URL: Final[str] = "https://vamoscoreano.link/resource.html"
ALLOWED_URI_TARGETS: Final[frozenset[str]] = frozenset(
    {
        "https://vamoscoreano.link",
        "https://vamoscoreano.link/",
        FOOTER_URL,
        "https://vamoscoreano.link/resource/hangul1.html#hg-learn",
        "https://vamoscoreano.link/resource/hangul1.html#hg-lab",
        "https://vamoscoreano.link/resource/hangul1.html#hg-check",
        "https://vamoscoreano.link/practica/quiz.html",
    }
)

ALLOWED_QR_LABELS_BY_URL: Final[dict[str, set[str]]] = {
    "https://vamoscoreano.link/resource/hangul1.html#hg-learn": {"Guía web"},
    "https://vamoscoreano.link/resource/hangul1.html#hg-lab": {"Lab web"},
    "https://vamoscoreano.link/resource/hangul1.html#hg-check": {"Quiz web"},
    "https://vamoscoreano.link/practica/quiz.html": {"Quiz web"},
    "https://vamoscoreano.link/resource.html": {"Más recursos"},
}

FORBIDDEN_ENGLISH_RE: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("Workbook", re.compile(r"\bworkbook\b", re.IGNORECASE)),
    ("Practice", re.compile(r"\bpractice\b", re.IGNORECASE)),
    ("Stroke", re.compile(r"\bstroke\b", re.IGNORECASE)),
    ("Vowel", re.compile(r"\bvowel\b", re.IGNORECASE)),
    ("Consonant", re.compile(r"\bconsonant\b", re.IGNORECASE)),
    ("Audio web", re.compile(r"\baudio\s+web\b", re.IGNORECASE)),
    ("Cheat Sheet", re.compile(r"\bcheat\s*sheet\b", re.IGNORECASE)),
    ("Mission Complete", re.compile(r"\bmission\s+complete\b", re.IGNORECASE)),
    ("Free", re.compile(r"\bfree\b", re.IGNORECASE)),
    ("Download", re.compile(r"\bdownload\b", re.IGNORECASE)),
)

FORBIDDEN_ROMANIZATION_RE: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("gamsahamnida", re.compile(r"gamsahamnida", re.IGNORECASE)),
    ("annyeonghaseyo", re.compile(r"annyeonghaseyo", re.IGNORECASE)),
    ("eun/neun", re.compile(r"eun\s*/\s*neun", re.IGNORECASE)),
    ("i/ga", re.compile(r"\bi\s*/\s*ga\b", re.IGNORECASE)),
    ("'shi'", re.compile(r"['\"«“]shi['\"»”]", re.IGNORECASE)),
    ("'sha'", re.compile(r"['\"«“]sha['\"»”]", re.IGNORECASE)),
    ("'shu'", re.compile(r"['\"«“]shu['\"»”]", re.IGNORECASE)),
    ("'shui'", re.compile(r"['\"«“]shui['\"»”]", re.IGNORECASE)),
    ("eo", re.compile(r"\beo\b", re.IGNORECASE)),
    ("eu", re.compile(r"\beu\b", re.IGNORECASE)),
)

CHOSEONG: Final[tuple[str, ...]] = (
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ",
    "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)
JUNGSEONG: Final[tuple[str, ...]] = (
    "ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ",
    "ㅙ", "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ",
)
PART1_VOWELS: Final[tuple[str, ...]] = ("ㅏ", "ㅑ", "ㅓ", "ㅕ", "ㅗ", "ㅛ", "ㅜ", "ㅠ", "ㅡ", "ㅣ")
PART1_CONSONANTS: Final[tuple[str, ...]] = (
    "ㄱ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅅ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)

PRESERVED_SHA256: Final[dict[str, str]] = {
    "scripts/build_topik1_pdf.py": "f7902d29b192d9b6b622acba8df547bbc36db5c1ad8d34c63b3c150504282390",
    "scripts/build_topik1_workbook.py": "b6e16d1686d4b9ab78a1b0c6a46e53120a4747ec434ad06576da28cd3fc1c169",
    "data/hangul-db.json": "5dba12c0882d540b098bc48b9100afa91733c60d8ac02f9a23155c4f3b68539e",
}
PRESERVED_TOKEN_FIRE_DIGEST: Final[str] = (
    "27edda25590d2722f9a02497f1c30bc059d79545cadeed79c05de80ff93badd7"
)


@dataclass
class GateResult:
    gate_num: int
    name: str
    passed: bool = True
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def fail(self, msg: str) -> None:
        self.passed = False
        self.errors.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)


# ---------------------------------------------------------------------------
# Lightweight DOM Tree Parser (Stdlib HTMLParser)
# ---------------------------------------------------------------------------

@dataclass
class DomNode:
    tag: str
    attrs: dict[str, str]
    children: list[DomNode] = field(default_factory=list)
    text_parts: list[str] = field(default_factory=list)
    parent: DomNode | None = None

    @property
    def classes(self) -> set[str]:
        raw = self.attrs.get("class", "")
        return {c for c in raw.split() if c}

    def has_class(self, cls: str) -> bool:
        return cls in self.classes

    def iter_descendants(self) -> list[DomNode]:
        out: list[DomNode] = []
        stack = list(reversed(self.children))
        while stack:
            node = stack.pop()
            out.append(node)
            stack.extend(reversed(node.children))
        return out

    def find_all(self, *, tag: str | None = None, cls: str | None = None) -> list[DomNode]:
        out: list[DomNode] = []
        for node in self.iter_descendants():
            if tag is not None and node.tag != tag:
                continue
            if cls is not None and not node.has_class(cls):
                continue
            out.append(node)
        return out

    def text_content(self, *, exclude_tags: frozenset[str] = frozenset()) -> str:
        parts: list[str] = []

        def walk(n: DomNode) -> None:
            if n.tag in exclude_tags:
                return
            parts.extend(n.text_parts)
            for ch in n.children:
                walk(ch)

        walk(self)
        return "".join(parts)


class _DomParser(HTMLParser):
    VOID_TAGS: Final[frozenset[str]] = frozenset(
        {"meta", "link", "br", "hr", "img", "input", "source", "track", "wbr"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = DomNode(tag="document", attrs={})
        self.stack: list[DomNode] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=tag.lower(), attrs=attr_map, parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if node.tag not in self.VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=tag.lower(), attrs=attr_map, parent=self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == t:
                del self.stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if self.stack:
            self.stack[-1].text_parts.append(data)


def parse_html_dom(html_text: str) -> DomNode:
    parser = _DomParser()
    parser.feed(html_text)
    parser.close()
    return parser.root


# ---------------------------------------------------------------------------
# Independent Pure-Python ISO/IEC 18004 QR Decoder
# ---------------------------------------------------------------------------

_QR_GF_EXP: list[int] = [0] * 512
_QR_GF_LOG: list[int] = [0] * 256
for _i in range(255):
    if _i == 0:
        _val = 1
    else:
        _val <<= 1
        if _val & 0x100:
            _val ^= 0x11D
    _QR_GF_EXP[_i] = _val
    _QR_GF_LOG[_val] = _i
for _i in range(255, 512):
    _QR_GF_EXP[_i] = _QR_GF_EXP[_i - 255]


def _qr_gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _QR_GF_EXP[_QR_GF_LOG[a] + _QR_GF_LOG[b]]


def _qr_rs_syndromes(codeword: list[int], ec_count: int) -> list[int]:
    syndromes: list[int] = []
    for i in range(ec_count):
        alpha = _QR_GF_EXP[i]
        acc = 0
        for coeff in codeword:
            acc = _qr_gf_mul(acc, alpha) ^ coeff
        syndromes.append(acc)
    return syndromes


_QR_EC_TABLE: Final[dict[tuple[int, str], tuple[int, int, int, int, int]]] = {
    (1, "L"): (7, 1, 19, 0, 0), (1, "M"): (10, 1, 16, 0, 0),
    (1, "Q"): (13, 1, 13, 0, 0), (1, "H"): (17, 1, 9, 0, 0),
    (2, "L"): (10, 1, 34, 0, 0), (2, "M"): (16, 1, 28, 0, 0),
    (2, "Q"): (22, 1, 22, 0, 0), (2, "H"): (28, 1, 16, 0, 0),
    (3, "L"): (15, 1, 55, 0, 0), (3, "M"): (26, 1, 44, 0, 0),
    (3, "Q"): (18, 2, 17, 0, 0), (3, "H"): (22, 2, 13, 0, 0),
    (4, "L"): (20, 1, 80, 0, 0), (4, "M"): (18, 2, 32, 0, 0),
    (4, "Q"): (26, 2, 24, 0, 0), (4, "H"): (16, 4, 9, 0, 0),
    (5, "L"): (26, 1, 108, 0, 0), (5, "M"): (24, 2, 43, 0, 0),
    (5, "Q"): (18, 2, 15, 2, 16), (5, "H"): (22, 2, 11, 2, 12),
    (6, "L"): (18, 2, 68, 0, 0), (6, "M"): (16, 4, 27, 0, 0),
    (6, "Q"): (24, 4, 19, 0, 0), (6, "H"): (28, 4, 15, 0, 0),
    (7, "L"): (20, 2, 78, 0, 0), (7, "M"): (18, 4, 31, 0, 0),
    (7, "Q"): (18, 2, 14, 4, 15), (7, "H"): (26, 4, 13, 1, 14),
    (8, "L"): (24, 2, 97, 0, 0), (8, "M"): (22, 2, 38, 2, 39),
    (8, "Q"): (22, 4, 18, 2, 19), (8, "H"): (26, 4, 14, 2, 15),
    (9, "L"): (30, 2, 116, 0, 0), (9, "M"): (22, 3, 36, 2, 37),
    (9, "Q"): (20, 4, 16, 4, 17), (9, "H"): (24, 4, 12, 4, 13),
    (10, "L"): (18, 2, 68, 2, 69), (10, "M"): (26, 4, 43, 1, 44),
    (10, "Q"): (24, 6, 19, 2, 20), (10, "H"): (28, 6, 15, 2, 16),
}

_QR_ALIGN: Final[dict[int, list[int]]] = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
    6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50],
}

_QR_EC_BITS_INV: Final[dict[int, str]] = {0b01: "L", 0b00: "M", 0b11: "Q", 0b10: "H"}


def _qr_bch_remainder(val: int, gen: int, data_bits: int, total_bits: int) -> int:
    rem = val
    for shift in range(data_bits - 1, -1, -1):
        top_bit = total_bits - data_bits + shift
        if rem & (1 << top_bit):
            rem ^= gen << shift
    return rem


def _qr_parse_svg_grid(svg_node: DomNode) -> list[list[bool]]:
    vb_raw = svg_node.attrs.get("viewbox") or svg_node.attrs.get("viewBox", "")
    vb = vb_raw.split()
    if len(vb) != 4:
        raise ValueError(f"QR SVG missing valid viewBox: {vb_raw!r}")
    dim_w = int(float(vb[2]))
    dim_h = int(float(vb[3]))
    if dim_w != dim_h or dim_w < 21:
        raise ValueError(f"Invalid QR viewBox dimensions: {dim_w}x{dim_h}")

    paths = svg_node.find_all(tag="path")
    if not paths:
        raise ValueError("QR SVG contains no <path> element")

    grid = [[False] * dim_w for _ in range(dim_h)]
    run_re = re.compile(r"M\s*(-?\d+)\s+(-?\d+)\s*h\s*(-?\d+)\s*v\s*(-?\d+)\s*h\s*(-?\d+)\s*[Zz]")
    for pnode in paths:
        d = pnode.attrs.get("d", "")
        matches = list(run_re.finditer(d))
        if not matches:
            raise ValueError(f"Unrecognized QR <path> d syntax: {d[:60]!r}")
        for m in matches:
            x, y, w, h, w2 = (int(m.group(i)) for i in range(1, 6))
            if w <= 0 or h <= 0 or w2 != -w:
                raise ValueError(f"Unexpected QR run geometry: {m.group(0)!r}")
            for ry in range(y, y + h):
                for cx in range(x, x + w):
                    if not (0 <= ry < dim_h and 0 <= cx < dim_w):
                        raise ValueError(f"QR run out of viewBox bounds: ({cx},{ry})")
                    grid[ry][cx] = True
    return grid


def decode_qr_svg(svg_node: DomNode) -> str:
    """Independently decode an inline vector QR <svg> back to its UTF-8 Byte payload."""
    grid = _qr_parse_svg_grid(svg_node)
    dim = len(grid)

    dark_rows = [r for r in range(dim) if any(grid[r])]
    dark_cols = [c for c in range(dim) if any(grid[r][c] for r in range(dim))]
    if not dark_rows or not dark_cols:
        raise ValueError("Empty QR matrix (no dark modules)")

    r0, r1 = dark_rows[0], dark_rows[-1]
    c0, c1 = dark_cols[0], dark_cols[-1]
    n = r1 - r0 + 1
    if c1 - c0 + 1 != n or n < 21 or (n - 17) % 4 != 0:
        raise ValueError(f"Invalid QR symbol bounding box: {n}x{c1 - c0 + 1}")
    if min(r0, c0, dim - 1 - r1, dim - 1 - c1) < 4:
        raise ValueError("QR symbol lacks mandatory 4-module quiet zone")

    version = (n - 17) // 4
    if not (1 <= version <= 10):
        raise ValueError(f"Unsupported QR version for validator: V{version}")

    m = [grid[r][c0 : c1 + 1] for r in range(r0, r1 + 1)]

    # Verify three 7x7 finder patterns
    for tr, lc in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(7):
            for dc in range(7):
                expected = (dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))
                if m[tr + dr][lc + dc] != expected:
                    raise ValueError(f"Corrupt finder pattern at ({tr},{lc})")

    # Verify timing patterns
    for i in range(8, n - 8):
        bit = (i % 2) == 0
        if m[6][i] != bit or m[i][6] != bit:
            raise ValueError(f"Corrupt timing pattern at index {i}")

    # Verify dark module
    if not m[4 * version + 9][8]:
        raise ValueError("Missing mandatory dark module")

    # Read & BCH-verify format info strips
    coords_1 = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    coords_2 = [
        (n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8), (n - 5, 8), (n - 6, 8), (n - 7, 8),
        (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5), (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1),
    ]
    fmt1 = 0
    fmt2 = 0
    for r, c in coords_1:
        fmt1 = (fmt1 << 1) | (1 if m[r][c] else 0)
    for r, c in coords_2:
        fmt2 = (fmt2 << 1) | (1 if m[r][c] else 0)
    fmt1 ^= 0x5412
    fmt2 ^= 0x5412
    if fmt1 != fmt2:
        raise ValueError(f"QR format strip mismatch: {fmt1:#06x} != {fmt2:#06x}")
    if _qr_bch_remainder(fmt1, 0x537, 5, 15) != 0:
        raise ValueError(f"QR format BCH syndrome non-zero: {fmt1:#06x}")

    ec_bits = (fmt1 >> 13) & 0b11
    mask_id = (fmt1 >> 10) & 0b111
    ec = _QR_EC_BITS_INV[ec_bits]

    # Verify version info if V7..V10
    if version >= 7:
        v1 = 0
        v2 = 0
        for i in range(18):
            r_bl = n - 11 + (i % 3)
            c_bl = i // 3
            if m[r_bl][c_bl]:
                v1 |= 1 << i
            if m[c_bl][r_bl]:
                v2 |= 1 << i
        if v1 != v2 or _qr_bch_remainder(v1, 0x1F25, 6, 18) != 0 or (v1 >> 12) != version:
            raise ValueError("Corrupt QR Golay version info")

    # Build function module mask
    is_fn = [[False] * n for _ in range(n)]
    for tr, lc in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = tr + dr, lc + dc
                if 0 <= rr < n and 0 <= cc < n:
                    is_fn[rr][cc] = True
    for i in range(8, n - 8):
        is_fn[6][i] = True
        is_fn[i][6] = True
    for cr in _QR_ALIGN[version]:
        for cc in _QR_ALIGN[version]:
            if (cr <= 8 and cc <= 8) or (cr <= 8 and cc >= n - 8) or (cr >= n - 8 and cc <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    is_fn[cr + dr][cc + dc] = True
    is_fn[4 * version + 9][8] = True
    for r, c in coords_1:
        is_fn[r][c] = True
    for r, c in coords_2:
        is_fn[r][c] = True
    if version >= 7:
        for i in range(18):
            r_bl = n - 11 + (i % 3)
            c_bl = i // 3
            is_fn[r_bl][c_bl] = True
            is_fn[c_bl][r_bl] = True

    def mask_cond(r: int, c: int) -> bool:
        if mask_id == 0:
            return (r + c) % 2 == 0
        if mask_id == 1:
            return r % 2 == 0
        if mask_id == 2:
            return c % 3 == 0
        if mask_id == 3:
            return (r + c) % 3 == 0
        if mask_id == 4:
            return ((r // 2) + (c // 3)) % 2 == 0
        if mask_id == 5:
            return ((r * c) % 2) + ((r * c) % 3) == 0
        if mask_id == 6:
            return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
        return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0

    # Extract zigzag bitstream
    bits: list[int] = []
    upward = True
    col = n - 1
    while col > 0:
        if col == 6:
            col -= 1
        row_iter = range(n - 1, -1, -1) if upward else range(n)
        for row in row_iter:
            for dc in (0, -1):
                c = col + dc
                if not is_fn[row][c]:
                    val = m[row][c]
                    if mask_cond(row, c):
                        val = not val
                    bits.append(1 if val else 0)
        upward = not upward
        col -= 2

    ec_per_blk, g1_b, g1_d, g2_b, g2_d = _QR_EC_TABLE[(version, ec)]
    total_data_cw = g1_b * g1_d + g2_b * g2_d
    total_ec_cw = (g1_b + g2_b) * ec_per_blk
    total_cw = total_data_cw + total_ec_cw

    if len(bits) < total_cw * 8:
        raise ValueError(f"Insufficient QR bitstream length: {len(bits)} < {total_cw * 8}")

    codewords: list[int] = []
    for i in range(0, total_cw * 8, 8):
        b = 0
        for bit in bits[i : i + 8]:
            b = (b << 1) | bit
        codewords.append(b)

    # De-interleave blocks
    block_lengths = [g1_d] * g1_b + [g2_d] * g2_b
    data_blocks: list[list[int]] = [[] for _ in range(len(block_lengths))]
    ec_blocks: list[list[int]] = [[] for _ in range(len(block_lengths))]

    idx = 0
    max_d = max(block_lengths)
    for col_i in range(max_d):
        for blk_i, blen in enumerate(block_lengths):
            if col_i < blen:
                data_blocks[blk_i].append(codewords[idx])
                idx += 1
    for _ in range(ec_per_blk):
        for blk_i in range(len(block_lengths)):
            ec_blocks[blk_i].append(codewords[idx])
            idx += 1

    # Verify Reed-Solomon syndromes == 0 for every block
    for blk_i, (d_blk, e_blk) in enumerate(zip(data_blocks, ec_blocks)):
        syn = _qr_rs_syndromes(d_blk + e_blk, ec_per_blk)
        if any(s != 0 for s in syn):
            raise ValueError(f"QR Reed-Solomon syndrome error in block {blk_i}: {syn}")

    # Decode Byte mode payload
    data_bits: list[int] = []
    for d_blk in data_blocks:
        for cw in d_blk:
            for shift in range(7, -1, -1):
                data_bits.append((cw >> shift) & 1)

    def read_bits(pos: int, count: int) -> tuple[int, int]:
        v = 0
        for k in range(count):
            v = (v << 1) | data_bits[pos + k]
        return v, pos + count

    mode, p = read_bits(0, 4)
    if mode != 0b0100:
        raise ValueError(f"Expected QR Byte mode (0b0100), got {mode:#06b}")
    cc_bits = 8 if version <= 9 else 16
    byte_count, p = read_bits(p, cc_bits)
    raw_bytes = bytearray()
    for _ in range(byte_count):
        bval, p = read_bits(p, 8)
        raw_bytes.append(bval)

    return raw_bytes.decode("utf-8")


# ---------------------------------------------------------------------------
# Gate Implementations
# ---------------------------------------------------------------------------

def _decompose_hangul_syllable(ch: str) -> tuple[str, str, int] | None:
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        offset = code - 0xAC00
        cho = CHOSEONG[offset // 588]
        jung = JUNGSEONG[(offset % 588) // 28]
        jong_idx = offset % 28
        return cho, jung, jong_idx
    return None


def _check_text_forbidden(
    text: str, location: str, res: GateResult
) -> None:
    if "\ufffd" in text:
        res.fail(f"{location}: contains U+FFFD replacement character")
    for label, pat in FORBIDDEN_ENGLISH_RE:
        m = pat.search(text)
        if m:
            snippet = text[max(0, m.start() - 20) : m.end() + 20].replace("\n", " ")
            res.fail(f"{location}: forbidden English term {label!r} in {snippet!r}")
    for label, pat in FORBIDDEN_ROMANIZATION_RE:
        m = pat.search(text)
        if m:
            snippet = text[max(0, m.start() - 20) : m.end() + 20].replace("\n", " ")
            res.fail(f"{location}: forbidden romanization {label!r} in {snippet!r}")


def run_gate_1(
    *,
    a4_pdf: Path,
    letter_pdf: Path,
    a4_html: Path,
    letter_html: Path,
) -> GateResult:
    res = GateResult(1, "Encoding & Fonts")

    # Check base.css --vc-font-handwriting
    if not BASE_CSS_PATH.is_file():
        res.fail(f"Missing base.css: {BASE_CSS_PATH}")
    else:
        css_text = BASE_CSS_PATH.read_text(encoding="utf-8")
        m = re.search(r"--vc-font-handwriting\s*:\s*([^;]+);", css_text)
        if not m:
            res.fail("base.css missing --vc-font-handwriting custom property")
        else:
            val = m.group(1)
            if "Gowun Batang" not in val:
                res.fail(f"base.css --vc-font-handwriting must use Gowun Batang, got {val!r}")
            if "Pretendard" in val:
                res.fail(f"base.css --vc-font-handwriting must NEVER use Pretendard, got {val!r}")

    # Check HTML files
    html_paths = [p for p in (a4_html, letter_html) if p.is_file()]
    if not html_paths:
        res.fail(f"No preview HTML found at {a4_html} or {letter_html}")
    for hp in html_paths:
        try:
            raw = hp.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            res.fail(f"{hp.name}: UTF-8 decode error: {exc}")
            continue
        if "\ufffd" in raw:
            res.fail(f"{hp.name}: contains U+FFFD replacement character")

        dom = parse_html_dom(raw)
        style_text = "\n".join(n.text_content() for n in dom.find_all(tag="style"))
        m = re.search(r"--vc-font-handwriting\s*:\s*([^;]+);", style_text)
        if not m or "Gowun Batang" not in m.group(1) or "Pretendard" in m.group(1):
            res.fail(f"{hp.name}: --vc-font-handwriting check failed")

        practice_pages = dom.find_all(tag="section", cls="page-hangul-practice")
        if len(practice_pages) != 26:
            res.fail(f"{hp.name}: expected 26 page-hangul-practice sections, found {len(practice_pages)}")
        for p_idx, page_node in enumerate(practice_pages, start=3):
            is_drill = page_node.has_class("mode-cv_drill")
            rows = page_node.find_all(tag="div", cls="practice-row")
            if not rows:
                res.fail(f"{hp.name} p{p_idx}: no .practice-row found")
            for r_idx, row in enumerate(rows, start=1):
                cells = [c for c in row.children if c.has_class("trace-cell")]
                if len(cells) != 10:
                    res.fail(f"{hp.name} p{p_idx} row {r_idx}: expected 10 cells, got {len(cells)}")
                    continue
                if is_drill:
                    svg_indices, trace_indices = (0, 5), (1, 2, 3, 6, 7, 8)
                else:
                    svg_indices, trace_indices = (0,), (1, 2, 3, 4, 5)
                for ci in svg_indices:
                    if not cells[ci].find_all(tag="svg", cls="stroke-svg"):
                        res.fail(f"{hp.name} p{p_idx} row {r_idx} cell {ci+1}: missing .stroke-svg")
                for ci in trace_indices:
                    if not cells[ci].find_all(tag="span", cls="trace-char"):
                        res.fail(f"{hp.name} p{p_idx} row {r_idx} cell {ci+1}: missing .trace-char")

    # Check PDF fonts & U+FFFD
    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            if len(doc) != EXPECTED_PAGES:
                res.fail(f"{label} PDF: expected {EXPECTED_PAGES} pages, got {len(doc)}")
            for pno in range(len(doc)):
                page = doc[pno]
                txt = page.get_text("text")
                if "\ufffd" in txt:
                    res.fail(f"{label} p{pno+1}: U+FFFD found in PDF text")
                if 2 <= pno <= 29:  # Pages 3..30 (practice pages)
                    fonts = page.get_fonts(full=True)
                    font_names = [str(f[3]) for f in fonts]
                    has_gowun = any("gowun" in fn.lower() for fn in font_names)
                    if not has_gowun:
                        res.fail(
                            f"{label} p{pno+1}: GowunBatang not embedded in page fonts ({font_names})"
                        )
                    for fn in font_names:
                        fn_l = fn.lower()
                        if ("batang" in fn_l and "gowun" not in fn_l) or "malgun" in fn_l:
                            res.fail(
                                f"{label} p{pno+1}: forbidden silent fallback font {fn!r}"
                            )
        finally:
            doc.close()

    if res.passed:
        res.note("UTF-8, 0 U+FFFD, .stroke-svg/.trace-char structure, and GowunBatang embedding verified (A4 + Letter).")
    return res


def run_gate_2(
    *,
    a4_pdf: Path,
    letter_pdf: Path,
    a4_html: Path,
    letter_html: Path,
) -> GateResult:
    res = GateResult(2, "Zero English & Zero Romanization + Payoff/Vocab SSOT")

    db = json.loads(HANGUL_DB_PATH.read_text(encoding="utf-8"))
    topik1 = json.loads(TOPIK1_VOCAB_PATH.read_text(encoding="utf-8"))
    topik1_map: dict[str, dict[str, Any]] = {it["krClean"]: it for it in topik1["items"]}
    part1_practice_words = [w["kr"] for w in db["practiceWords"]["part1"]]
    part1_jamo_set = set(PART1_VOWELS) | set(PART1_CONSONANTS)

    # Scan HTML visible text nodes & verify Tier-4 Payoff + Pages 29-30 vocab
    html_paths = [p for p in (a4_html, letter_html) if p.is_file()]
    if not html_paths:
        res.fail("No preview HTML available for Gate 2")

    ordered_jamo_pages = list(PART1_VOWELS) + list(PART1_CONSONANTS)  # 24 pages -> pages 3..26

    for hp in html_paths:
        dom = parse_html_dom(hp.read_text(encoding="utf-8"))
        visible_text = dom.text_content(exclude_tags=frozenset({"style", "script"}))
        _check_text_forbidden(visible_text, f"{hp.name} visible text", res)

        pages = dom.find_all(tag="section", cls="page")
        if len(pages) != EXPECTED_PAGES:
            res.fail(f"{hp.name}: expected {EXPECTED_PAGES} <section class='page'>, found {len(pages)}")
            continue

        # Tier-4 cumulative Payoff check on Pages 3..26 (indices 2..25)
        cumulative: set[str] = {"ㅇ"}
        for idx in range(24):
            page_num = idx + 3
            target_jamo = ordered_jamo_pages[idx]
            cumulative.add(target_jamo)
            page_node = pages[page_num - 1]
            payoff_words = [n.text_content().strip() for n in page_node.find_all(tag="span", cls="payoff-kr")]
            if not payoff_words:
                res.fail(f"{hp.name} p{page_num} ({target_jamo}): no .payoff-kr words found")
                continue
            for word in payoff_words:
                for ch in word:
                    if ch.isspace():
                        continue
                    decomp = _decompose_hangul_syllable(ch)
                    if decomp is None:
                        if ch not in cumulative:
                            res.fail(
                                f"{hp.name} p{page_num} ({target_jamo}): non-syllable {ch!r} in {word!r} not in cumulative Jamo"
                            )
                    else:
                        cho, jung, jong_idx = decomp
                        if jong_idx != 0:
                            res.fail(
                                f"{hp.name} p{page_num} ({target_jamo}): payoff word {word!r} has batchim in {ch!r}"
                            )
                        if cho not in cumulative or jung not in cumulative:
                            res.fail(
                                f"{hp.name} p{page_num} ({target_jamo}): payoff word {word!r} uses unlearned Jamo ({cho},{jung}) not in {sorted(cumulative)}"
                            )

        # Pages 29-30 Vocab check (indices 28, 29)
        p29_words = [n.text_content().strip() for n in pages[28].find_all(tag="span", cls="vocab-kr")]
        p30_words = [n.text_content().strip() for n in pages[29].find_all(tag="span", cls="vocab-kr")]
        all_vocab_words = p29_words + p30_words
        if len(p29_words) != 10 or len(p30_words) != 10:
            res.fail(f"{hp.name}: expected 10+10 vocab words on p29-30, got {len(p29_words)}+{len(p30_words)}")

        missing_p1 = [w for w in part1_practice_words if w not in all_vocab_words]
        if missing_p1:
            res.fail(f"{hp.name}: missing practiceWords.part1 on p29-30: {missing_p1}")

        extra_words = [w for w in all_vocab_words if w not in set(part1_practice_words)]
        if len(extra_words) != 4:
            res.fail(f"{hp.name}: expected 4 extra vocab words beyond practiceWords.part1, got {extra_words}")
        for ew in extra_words:
            entry = topik1_map.get(ew)
            if not entry:
                res.fail(f"{hp.name}: extra vocab word {ew!r} not found in data/topik1-vocab.json")
                continue
            if entry.get("pos") != "sustantivo":
                res.fail(f"{hp.name}: extra vocab word {ew!r} has pos={entry.get('pos')!r}, expected 'sustantivo'")
            for ch in ew:
                decomp = _decompose_hangul_syllable(ch)
                if decomp is None or decomp[2] != 0 or decomp[0] not in part1_jamo_set or decomp[1] not in part1_jamo_set:
                    res.fail(f"{hp.name}: extra vocab word {ew!r} is not coda-free Part 1 CV")

    # Scan PDF extracted text
    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            for pno in range(len(doc)):
                txt = doc[pno].get_text("text")
                _check_text_forbidden(txt, f"{label} PDF p{pno+1}", res)
        finally:
            doc.close()

    if res.passed:
        res.note("0 English UI terms, 0 romanization, cumulative Tier-4 payoff invariant, and all 20 vocab words verified.")
    return res


def run_gate_3(*, a4_pdf: Path, letter_pdf: Path) -> GateResult:
    res = GateResult(3, "Zero Overflow / Clipping & Page Count")
    specs = (
        ("A4", a4_pdf, A4_WIDTH_PT, A4_HEIGHT_PT),
        ("Letter", letter_pdf, LETTER_WIDTH_PT, LETTER_HEIGHT_PT),
    )
    tol = 1.0

    for label, pdf_path, exp_w, exp_h in specs:
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            if len(doc) != EXPECTED_PAGES:
                res.fail(f"{label}: expected {EXPECTED_PAGES} pages, got {len(doc)}")
                continue
            for pno in range(len(doc)):
                page = doc[pno]
                rect = page.rect
                if abs(rect.width - exp_w) > tol or abs(rect.height - exp_h) > tol:
                    res.fail(
                        f"{label} p{pno+1}: size {rect.width:.2f}x{rect.height:.2f}pt != expected {exp_w:.2f}x{exp_h:.2f}pt"
                    )

                words = page.get_text("words")
                drawings = page.get_drawings()
                if not words and not drawings:
                    res.fail(f"{label} p{pno+1}: blank page (no text and no drawings)")
                    continue

                min_x = MARGIN_X_PT - tol
                max_x = rect.width - MARGIN_X_PT + tol
                min_y = MARGIN_Y_PT - tol
                max_y = rect.height - MARGIN_Y_PT + tol

                for w in words:
                    x0, y0, x1, y1, word_txt = w[0], w[1], w[2], w[3], w[4]
                    if x0 < min_x or x1 > max_x or y0 < min_y or y1 > max_y:
                        res.fail(
                            f"{label} p{pno+1}: text {word_txt!r} bbox ({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}) "
                            f"exceeds margins ({min_x:.1f},{min_y:.1f},{max_x:.1f},{max_y:.1f})"
                        )
                        break

                for d in drawings:
                    dr = d.get("rect")
                    if dr is None:
                        continue
                    # Ignore Chromium full-page white canvas background fill rect
                    is_full_canvas = (
                        dr.x0 <= 1.0
                        and dr.y0 <= 1.0
                        and dr.x1 >= rect.width - 1.0
                        and dr.y1 >= rect.height - 1.0
                        and d.get("color") is None
                        and d.get("fill") == (1.0, 1.0, 1.0)
                    )
                    if is_full_canvas:
                        continue
                    if dr.x0 < min_x or dr.x1 > max_x or dr.y0 < min_y or dr.y1 > max_y:
                        res.fail(
                            f"{label} p{pno+1}: drawing bbox ({dr.x0:.1f},{dr.y0:.1f},{dr.x1:.1f},{dr.y1:.1f}) "
                            f"exceeds margins ({min_x:.1f},{min_y:.1f},{max_x:.1f},{max_y:.1f})"
                        )
                        break
        finally:
            doc.close()

    if res.passed:
        res.note("Both A4 and Letter PDFs have 32 non-blank pages, exact dimensions, and zero overflow/clipping.")
    return res


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def run_gate_4(
    *,
    a4_pdf: Path,
    letter_pdf: Path,
    a4_html: Path,
    letter_html: Path,
) -> GateResult:
    res = GateResult(4, "Footer Integrity")
    expected_footer_text = "Más recursos 100% gratis · vamoscoreano.link"

    # HTML checks
    for hp in [p for p in (a4_html, letter_html) if p.is_file()]:
        dom = parse_html_dom(hp.read_text(encoding="utf-8"))
        pages = dom.find_all(tag="section", cls="page")
        for idx, page_node in enumerate(pages, start=1):
            footers = page_node.find_all(tag="footer", cls="wb-footer")
            if idx == 1:
                if footers:
                    res.fail(f"{hp.name} p1: cover page must have 0 .wb-footer")
                continue
            if len(footers) != 1:
                res.fail(f"{hp.name} p{idx}: expected 1 .wb-footer, found {len(footers)}")
                continue
            ft = footers[0]
            if not ft.find_all(tag="svg", cls="wb-footer-wordmark"):
                res.fail(f"{hp.name} p{idx}: footer missing inline wordmark SVG")
            centers = ft.find_all(tag="div", cls="wb-footer-center")
            if len(centers) != 1 or centers[0].text_content().strip():
                res.fail(f"{hp.name} p{idx}: footer center must be blank")
            links = ft.find_all(tag="a", cls="wb-footer-link")
            if len(links) != 1 or links[0].attrs.get("href") != FOOTER_URL:
                res.fail(f"{hp.name} p{idx}: footer link href must be {FOOTER_URL}")
            elif _normalize_ws(links[0].text_content()) != expected_footer_text:
                res.fail(
                    f"{hp.name} p{idx}: footer text {_normalize_ws(links[0].text_content())!r} != {expected_footer_text!r}"
                )

    # PDF checks
    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            for pno in range(len(doc)):
                page = doc[pno]
                rect = page.rect
                footer_clip = pymupdf.Rect(
                    0,
                    rect.height - MARGIN_Y_PT - (12.5 * PT_PER_MM),
                    rect.width,
                    rect.height,
                )
                footer_txt = _normalize_ws(page.get_text("text", clip=footer_clip))
                links = page.get_links()
                footer_uris = [
                    lk.get("uri", "")
                    for lk in links
                    if lk.get("uri") and pymupdf.Rect(lk["from"]).intersects(footer_clip)
                ]

                if pno == 0:
                    if "Más recursos 100% gratis" in footer_txt or FOOTER_URL in footer_uris:
                        res.fail(f"{label} p1: cover page must not contain footer or resource.html link")
                    continue

                if expected_footer_text not in footer_txt:
                    res.fail(f"{label} p{pno+1}: footer missing {expected_footer_text!r} (got {footer_txt!r})")

                # Assert 0 page numbers in footer rect
                cleaned = footer_txt.replace(expected_footer_text, "").strip()
                if re.search(r"\d", cleaned):
                    res.fail(f"{label} p{pno+1}: unexpected digits/page-number in footer: {cleaned!r}")

                # Check left wordmark vector drawing & blank center
                left_wordmark = [
                    d for d in page.get_drawings()
                    if d.get("rect")
                    and pymupdf.Rect(d["rect"]).intersects(footer_clip)
                    and d["rect"].x1 < rect.width * 0.45
                    and d["rect"].height > 2.0
                ]
                if not left_wordmark:
                    res.fail(f"{label} p{pno+1}: footer missing left wordmark vector drawing")

                if FOOTER_URL not in footer_uris:
                    res.fail(f"{label} p{pno+1}: footer missing URI annotation to {FOOTER_URL}")
        finally:
            doc.close()

    if res.passed:
        res.note("Page 1 has 0 footer; Pages 2-32 have wordmark, blank center, exact CTA link & PDF URI annotation.")
    return res


def run_gate_5(
    *,
    a4_pdf: Path,
    letter_pdf: Path,
    a4_html: Path,
    letter_html: Path,
) -> GateResult:
    res = GateResult(5, "Header Integrity")

    unit_by_page: dict[int, str] = {}
    for hp in [p for p in (a4_html, letter_html) if p.is_file()]:
        dom = parse_html_dom(hp.read_text(encoding="utf-8"))
        pages = dom.find_all(tag="section", cls="page")
        for idx, page_node in enumerate(pages, start=1):
            headers = page_node.find_all(tag="header", cls="wb-header")
            if idx == 1:
                if headers:
                    res.fail(f"{hp.name} p1: cover page must have 0 .wb-header")
                continue
            if len(headers) != 1:
                res.fail(f"{hp.name} p{idx}: expected 1 .wb-header, found {len(headers)}")
                continue
            hdr = headers[0]
            series = _normalize_ws("".join(n.text_content() for n in hdr.find_all(tag="span", cls="wb-header-series")))
            unit = _normalize_ws("".join(n.text_content() for n in hdr.find_all(tag="span", cls="wb-header-unit")))
            pg = _normalize_ws("".join(n.text_content() for n in hdr.find_all(tag="span", cls="wb-header-page")))
            if series != "HANGUL · PART 01":
                res.fail(f"{hp.name} p{idx}: header series {series!r} != 'HANGUL · PART 01'")
            if not unit:
                res.fail(f"{hp.name} p{idx}: empty header unit label")
            else:
                unit_by_page[idx] = unit
            exp_pg = f"{idx:02d} / {EXPECTED_PAGES:02d}"
            if pg != exp_pg:
                res.fail(f"{hp.name} p{idx}: header page fraction {pg!r} != {exp_pg!r}")

    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            for pno in range(len(doc)):
                page = doc[pno]
                rect = page.rect
                header_clip = pymupdf.Rect(
                    0,
                    0,
                    rect.width,
                    MARGIN_Y_PT + (13.0 * PT_PER_MM),
                )
                header_txt = _normalize_ws(page.get_text("text", clip=header_clip))
                if pno == 0:
                    if "HANGUL · PART 01" in header_txt or "01 / 32" in header_txt:
                        res.fail(f"{label} p1: cover page must not contain header")
                    continue

                pnum = pno + 1
                exp_pg = f"{pnum:02d} / {EXPECTED_PAGES:02d}"
                if "HANGUL · PART 01" not in header_txt:
                    res.fail(f"{label} p{pnum}: header missing 'HANGUL · PART 01' (got {header_txt!r})")
                if exp_pg not in header_txt:
                    res.fail(f"{label} p{pnum}: header missing {exp_pg!r} (got {header_txt!r})")
                exp_unit = unit_by_page.get(pnum, "")
                if exp_unit and exp_unit not in header_txt:
                    res.fail(f"{label} p{pnum}: header missing unit {exp_unit!r} (got {header_txt!r})")
        finally:
            doc.close()

    if res.passed:
        res.note("Page 1 has 0 header; Pages 2-32 have HANGUL · PART 01, unit label, and 02 / 32 .. 32 / 32.")
    return res


def run_gate_6(
    *,
    a4_pdf: Path,
    letter_pdf: Path,
    a4_html: Path,
    letter_html: Path,
) -> GateResult:
    res = GateResult(6, "Link & QR Validity (Pure-Python ISO Decoder)")

    decoded_qr_count = 0
    html_paths = [p for p in (a4_html, letter_html) if p.is_file()]
    if not html_paths:
        res.fail("No preview HTML available for Gate 6")

    for hp in html_paths:
        dom = parse_html_dom(hp.read_text(encoding="utf-8"))
        pages = dom.find_all(tag="section", cls="page")
        for p_idx, page_node in enumerate(pages, start=1):
            # Collect QR labels on this page and enforce uniqueness + no 'Audio web'
            labels_on_page: list[str] = []
            for lbl_node in page_node.find_all(cls="qr-label") + page_node.find_all(cls="mission-qr-label"):
                lbl = _normalize_ws(lbl_node.text_content())
                if "audio web" in lbl.lower():
                    res.fail(f"{hp.name} p{p_idx}: forbidden QR label {lbl!r}")
                labels_on_page.append(lbl)
            if len(labels_on_page) != len(set(labels_on_page)):
                res.fail(f"{hp.name} p{p_idx}: duplicate QR labels on same page: {labels_on_page}")

            # Decode every .qr-svg on the page
            qr_svgs = page_node.find_all(tag="svg", cls="qr-svg")
            for q_idx, qr_svg in enumerate(qr_svgs, start=1):
                attr_url = qr_svg.attrs.get("data-qr-url", "")
                if attr_url not in ALLOWED_QR_LABELS_BY_URL:
                    res.fail(f"{hp.name} p{p_idx} QR#{q_idx}: disallowed data-qr-url {attr_url!r}")
                    continue

                try:
                    decoded_url = decode_qr_svg(qr_svg)
                    decoded_qr_count += 1
                except Exception as exc:
                    res.fail(f"{hp.name} p{p_idx} QR#{q_idx} ({attr_url}): QR decode failed: {exc}")
                    continue

                if decoded_url != attr_url:
                    res.fail(
                        f"{hp.name} p{p_idx} QR#{q_idx}: decoded URL {decoded_url!r} != data-qr-url {attr_url!r}"
                    )

                # Verify adjacent label matches allowed label for this URL
                parent = qr_svg.parent
                adj_labels: list[str] = []
                if parent is not None:
                    for sib in parent.find_all(cls="qr-label") + parent.find_all(cls="mission-qr-label"):
                        adj_labels.append(_normalize_ws(sib.text_content()))
                expected_labels = ALLOWED_QR_LABELS_BY_URL[attr_url]
                if not adj_labels or adj_labels[0] not in expected_labels:
                    res.fail(
                        f"{hp.name} p{p_idx} QR#{q_idx}: adjacent label {adj_labels!r} not in {expected_labels}"
                    )

    # Check all PDF URI annotations
    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            for pno in range(len(doc)):
                for lk in doc[pno].get_links():
                    uri = lk.get("uri")
                    if uri is not None and uri not in ALLOWED_URI_TARGETS:
                        res.fail(f"{label} p{pno+1}: disallowed PDF URI annotation {uri!r}")
        finally:
            doc.close()

    if decoded_qr_count == 0:
        res.fail("No QR SVGs were decoded")
    if res.passed:
        res.note(f"Decoded and RS/BCH-verified {decoded_qr_count} vector QR SVGs; all PDF URI annotations valid.")
    return res


def _extract_svg_path_points(d: str) -> list[tuple[float, float]]:
    """Extract coordinate pairs from SVG path d, treating Arc (A/a) parameters carefully."""
    tokens = re.findall(r"[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    pts: list[tuple[float, float]] = []
    i = 0
    cmd = ""
    cur_x, cur_y = 0.0, 0.0
    while i < len(tokens):
        tk = tokens[i]
        if tk.isalpha():
            cmd = tk
            i += 1
            if cmd in ("Z", "z"):
                continue
        if cmd in ("M", "L", "T"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            cur_x, cur_y = x, y
            pts.append((x, y))
            i += 2
        elif cmd == "H":
            cur_x = float(tokens[i])
            pts.append((cur_x, cur_y))
            i += 1
        elif cmd == "V":
            cur_y = float(tokens[i])
            pts.append((cur_x, cur_y))
            i += 1
        elif cmd == "Q":
            cx, cy, x, y = float(tokens[i]), float(tokens[i + 1]), float(tokens[i + 2]), float(tokens[i + 3])
            pts.extend([(cx, cy), (x, y)])
            cur_x, cur_y = x, y
            i += 4
        elif cmd == "C":
            c1x, c1y, c2x, c2y, x, y = (float(tokens[i + k]) for k in range(6))
            pts.extend([(c1x, c1y), (c2x, c2y), (x, y)])
            cur_x, cur_y = x, y
            i += 6
        elif cmd == "A":
            rx, ry = float(tokens[i]), float(tokens[i + 1])
            x, y = float(tokens[i + 5]), float(tokens[i + 6])
            # For semicircle/circle arcs along vertical/horizontal diameter, include arc extreme bounds
            if abs(cur_x - x) < 1e-6 and abs(cur_y - y) > 1e-6:
                mid_y = (cur_y + y) / 2.0
                pts.extend([(cur_x - rx, mid_y), (cur_x + rx, mid_y)])
            pts.append((x, y))
            cur_x, cur_y = x, y
            i += 7
        else:
            raise ValueError(f"Unsupported SVG path command {cmd!r} in {d!r}")
    return pts


def _check_cv_stroke_svgs(a4_html: Path, res: GateResult) -> None:
    if not a4_html.is_file():
        res.fail(f"Preview HTML missing for CV stroke SVG check: {a4_html}")
        return
    dom = parse_html_dom(a4_html.read_text(encoding="utf-8"))
    stroke_svgs = dom.find_all(tag="svg", cls="stroke-svg")
    cv_count = 0
    for svg_idx, svg in enumerate(stroke_svgs, start=1):
        path_groups = svg.find_all(tag="g", cls="stroke-paths")
        if not path_groups:
            continue
        sub_groups = [
            ch for ch in path_groups[0].children
            if ch.tag == "g" and (ch.attrs.get("data-role") in ("cv-c", "cv-v") or "transform" in ch.attrs)
        ]
        if len(sub_groups) != 2:
            continue
        cv_count += 1
        label = svg.attrs.get("aria-label", f"CV SVG #{svg_idx}")

        # 1. stroke-width <= 3.5 and no vector-effect="non-scaling-stroke" on every path inside the 2 CV sub-groups
        for sg in sub_groups:
            if "transform" in sg.attrs:
                res.fail(f"{label}: CV sub-group should pre-transform path coordinates instead of transform attribute")
            for pnode in sg.find_all(tag="path"):
                if "vector-effect" in pnode.attrs:
                    res.fail(f"{label}: CV <path> must not use vector-effect={pnode.attrs['vector-effect']!r}")
                sw_raw = pnode.attrs.get("stroke-width", "")
                try:
                    sw = float(sw_raw)
                except ValueError:
                    res.fail(f"{label}: invalid stroke-width {sw_raw!r}")
                    continue
                if sw > 3.5 + 1e-9:
                    res.fail(f"{label}: CV stroke-width {sw:.2f} > 3.5")

        # 2. Badge bounds [4..96], badge-to-own-start >= 7.8, badge-to-badge >= 8.5
        marker_groups = svg.find_all(tag="g", cls="stroke-markers")
        if not marker_groups:
            res.fail(f"{label}: missing .stroke-markers group")
            continue
        mg = marker_groups[0]
        circles = [
            (float(c.attrs["cx"]), float(c.attrs["cy"]))
            for c in mg.find_all(tag="circle")
            if "cx" in c.attrs and "cy" in c.attrs
        ]
        texts = [
            (float(t.attrs["x"]), float(t.attrs["y"]))
            for t in mg.find_all(tag="text")
            if "x" in t.attrs and "y" in t.attrs
        ]
        used_circle_idx: set[int] = set()
        badges: list[tuple[float, float]] = []
        for tx, ty in texts:
            best_idx = -1
            best_d = 1e9
            for ci, (cx, cy) in enumerate(circles):
                if ci in used_circle_idx:
                    continue
                d = math.hypot(cx - tx, cy - ty)
                if d < best_d:
                    best_d = d
                    best_idx = ci
            if best_idx < 0 or best_d > 0.5:
                res.fail(f"{label}: could not pair badge <text> ({tx:.2f},{ty:.2f}) with circle")
                continue
            used_circle_idx.add(best_idx)
            badges.append(circles[best_idx])

        starts = [c for ci, c in enumerate(circles) if ci not in used_circle_idx]
        if len(starts) != len(badges) or not badges:
            res.fail(f"{label}: start/badge count mismatch ({len(starts)} starts vs {len(badges)} badges)")
            continue

        for bi, (bx, by) in enumerate(badges, start=1):
            if not (4.0 <= bx <= 96.0 and 4.0 <= by <= 96.0):
                res.fail(f"{label}: badge #{bi} ({bx:.2f},{by:.2f}) outside [4..96]")

        for bi, ((sx, sy), (bx, by)) in enumerate(zip(starts, badges), start=1):
            d_bs = math.hypot(bx - sx, by - sy)
            if d_bs < 7.8 - 1e-9:
                res.fail(f"{label}: badge #{bi} to own start distance {d_bs:.2f} < 7.8")

        for i in range(len(badges)):
            for j in range(i + 1, len(badges)):
                d_bb = math.hypot(badges[i][0] - badges[j][0], badges[i][1] - badges[j][1])
                if d_bb < 8.5 - 1e-9:
                    res.fail(f"{label}: badge {i+1}..{j+1} distance {d_bb:.2f} < 8.5")

    if cv_count == 0:
        res.fail(f"No CV .stroke-svg elements found in {a4_html}")
    elif res.passed:
        res.note(f"Verified {cv_count} CV .stroke-svg elements in {a4_html.name} (stroke-width<=3.5, badges in [4..96], start>=7.8, badge-badge>=8.5).")


def run_gate_7(*, a4_html: Path = DEFAULT_A4_HTML) -> GateResult:
    res = GateResult(7, "Stroke-Order SSOT (data/hangul-strokes.json)")

    db = json.loads(HANGUL_DB_PATH.read_text(encoding="utf-8"))
    strokes_doc = json.loads(HANGUL_STROKES_PATH.read_text(encoding="utf-8"))

    all_vowels = {v["char"]: v for v in db["vowels"]}
    all_consonants = {c["char"]: c for c in db["consonants"]}
    double_finals = {df["char"]: df for df in db["batchim"]["doubleBatchim"]}
    expected_51 = {chr(cp) for cp in range(0x3131, 0x3164)}

    part1_chars = {v["char"] for v in db["vowels"] if v.get("part") == 1} | {
        c["char"] for c in db["consonants"] if c.get("part") == 1
    }

    jamo_map: dict[str, dict[str, Any]] = strokes_doc.get("jamo", {})
    if strokes_doc.get("meta", {}).get("count") != 51 or len(jamo_map) != 51:
        res.fail(
            f"Expected 51 Jamo in hangul-strokes.json, got meta.count={strokes_doc.get('meta', {}).get('count')}, len={len(jamo_map)}"
        )
    if set(jamo_map.keys()) != expected_51:
        res.fail(f"Jamo keys mismatch vs U+3131..U+3163: diff={set(jamo_map.keys()) ^ expected_51}")

    def _validate_stroke_list(
        label: str,
        strokes: list[dict[str, Any]],
        exp_sc: int,
        min_start_dist: float,
        min_badge_dist: float,
        require_part_role: bool = False,
    ) -> None:
        if len(strokes) != exp_sc:
            res.fail(f"{label}: len(strokes)={len(strokes)} != expected {exp_sc}")
            return
        badges: list[tuple[float, float]] = []
        for idx, st in enumerate(strokes, start=1):
            if st.get("order") != idx:
                res.fail(f"{label} stroke#{idx}: order={st.get('order')} != {idx}")

            if require_part_role and st.get("partRole") not in ("h", "v"):
                res.fail(f"{label} stroke#{idx}: missing/invalid partRole={st.get('partRole')!r}")

            sx, sy = st["start"]
            ex, ey = st["end"]
            bx, by = st["badge"]
            arrow = st["arrow"]
            ax, ay = arrow["x"], arrow["y"]

            if ax != ex or ay != ey:
                res.fail(f"{label} stroke#{idx}: arrow ({ax},{ay}) != end ({ex},{ey})")

            for name, pt in (("start", (sx, sy)), ("end", (ex, ey)), ("arrow", (ax, ay))):
                if not (14.0 <= pt[0] <= 86.0 and 14.0 <= pt[1] <= 86.0):
                    res.fail(f"{label} stroke#{idx}: {name} {pt} outside [14..86]")

            if not (8.0 <= bx <= 92.0 and 8.0 <= by <= 92.0):
                res.fail(f"{label} stroke#{idx}: badge ({bx},{by}) outside [8..92]")

            try:
                pts = _extract_svg_path_points(st["d"])
                for px, py in pts:
                    if not (14.0 <= px <= 86.0 and 14.0 <= py <= 86.0):
                        res.fail(f"{label} stroke#{idx}: path point ({px},{py}) outside [14..86]")
                        break
            except Exception as exc:
                res.fail(f"{label} stroke#{idx}: path parse failed: {exc}")

            dist_start = math.hypot(bx - sx, by - sy)
            if dist_start < min_start_dist - 1e-9:
                res.fail(f"{label} stroke#{idx}: badge-to-start distance {dist_start:.2f} < {min_start_dist}")

            badges.append((float(bx), float(by)))

        for i in range(len(badges)):
            for j in range(i + 1, len(badges)):
                d_bb = math.hypot(badges[i][0] - badges[j][0], badges[i][1] - badges[j][1])
                if d_bb < min_badge_dist - 1e-9:
                    res.fail(f"{label}: badge {i+1}..{j+1} distance {d_bb:.2f} < {min_badge_dist}")

    allowed_variant_keys = {"onset_vertical", "onset_horizontal", "onset_mixed", "coda"}

    for ch in sorted(expected_51):
        entry = jamo_map.get(ch)
        if not entry:
            continue

        if ch in all_vowels:
            db_entry = all_vowels[ch]
            exp_type = "vowel"
            exp_layout = db_entry["layout"]
            exp_sc = int(db_entry["strokes"])
        elif ch in all_consonants:
            db_entry = all_consonants[ch]
            exp_type = "consonant"
            exp_layout = "consonant"
            exp_sc = int(db_entry["strokes"])
        elif ch in double_finals:
            df_entry = double_finals[ch]
            exp_type = "double_final"
            exp_layout = "double_final"
            exp_sc = sum(int(all_consonants[p]["strokes"]) for p in df_entry["parts"])
            db_entry = df_entry
        else:
            res.fail(f"{ch}: not found in hangul-db.json consonants, vowels, or doubleBatchim")
            continue

        if entry.get("char") != ch:
            res.fail(f"{ch}: entry.char={entry.get('char')!r}")
        if entry.get("type") != exp_type:
            res.fail(f"{ch}: type={entry.get('type')!r} != {exp_type!r}")
        if entry.get("layout") != exp_layout:
            res.fail(f"{ch}: layout={entry.get('layout')!r} != {exp_layout!r}")

        sc = entry.get("strokeCount")
        strokes = entry.get("strokes", [])
        if sc != exp_sc or len(strokes) != sc:
            res.fail(f"{ch}: strokeCount={sc}, len(strokes)={len(strokes)} != expected={exp_sc}")
            continue

        is_mixed = exp_type == "vowel" and exp_layout == "mixed"
        if is_mixed:
            mc = entry.get("mixedComponents")
            if mc != db_entry.get("formula"):
                res.fail(f"{ch}: mixedComponents={mc!r} != db formula={db_entry.get('formula')!r}")

        is_part1 = ch in part1_chars
        min_s = 9.0 if is_part1 else 7.5
        min_b = 13.0 if is_part1 else 8.5
        _validate_stroke_list(ch, strokes, exp_sc, min_s, min_b, require_part_role=is_mixed)

        variants = entry.get("variants")
        if variants is not None:
            if not isinstance(variants, dict):
                res.fail(f"{ch}: variants must be an object")
            else:
                for vkey, vstrokes in variants.items():
                    if vkey not in allowed_variant_keys:
                        res.fail(f"{ch}: unknown variant key {vkey!r}")
                        continue
                    _validate_stroke_list(f"{ch}.{vkey}", vstrokes, exp_sc, 7.5, 8.5, require_part_role=False)

    _check_cv_stroke_svgs(a4_html, res)

    if res.passed:
        res.note(
            "All 51 Jamo (19 consonants, 21 vowels, 11 double finals), mixed vowel metadata, positional variants, safe boxes, arrow endpoints, and badge clearances verified."
        )
    return res


def _check_preserved_files(res: GateResult) -> None:
    # 1. Check git CLI if installed, otherwise pure-Python .git/index check
    git_exe = shutil.which("git")
    if git_exe:
        proc = subprocess.run(
            [git_exe, "status", "--porcelain", "--", "scripts/build_topik1_pdf.py", "scripts/build_topik1_workbook.py", "data/hangul-db.json"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            res.fail(f"Git reports modifications in preserved files: {proc.stdout.strip()}")

    git_index = ROOT_DIR / ".git" / "index"
    if git_index.is_file():
        idx = git_index.read_bytes()
        sig, ver, cnt = struct.unpack(">4sII", idx[:12])
        if sig == b"DIRC":
            pos = 12
            entries: dict[str, str] = {}
            for _ in range(cnt):
                entry_start = pos
                sha1 = idx[pos + 40 : pos + 60].hex()
                flags, = struct.unpack(">H", idx[pos + 60 : pos + 62])
                pos += 62
                if ver >= 3 and (flags & 0x4000):
                    pos += 2
                end = idx.index(b"\x00", pos)
                name = idx[pos:end].decode("utf-8")
                pos = end + 1
                while (pos - entry_start) % 8 != 0:
                    pos += 1
                entries[name] = sha1

            for rel in ("scripts/build_topik1_pdf.py", "scripts/build_topik1_workbook.py", "data/hangul-db.json"):
                fp = ROOT_DIR / rel
                if not fp.is_file():
                    res.fail(f"Preserved file missing: {rel}")
                    continue
                data = fp.read_bytes()
                blob_sha = hashlib.sha1(f"blob {len(data)}\x00".encode() + data).hexdigest()
                if entries.get(rel) != blob_sha:
                    res.fail(f"Preserved file {rel} modified vs .git/index")

    # 2. Check SHA-256 baseline for all preserved files & token_fire/
    for rel, exp_sha in PRESERVED_SHA256.items():
        fp = ROOT_DIR / rel
        if not fp.is_file():
            res.fail(f"Preserved file missing: {rel}")
            continue
        actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
        if actual_sha != exp_sha:
            res.fail(f"Preserved file {rel} SHA-256 changed: {actual_sha} != {exp_sha}")

    tf_dir = ROOT_DIR / "token_fire"
    if not tf_dir.is_dir():
        res.fail("Preserved directory token_fire/ missing")
    else:
        # Exclude root-level blueprint/report Markdown files (token_fire/*.md) while protecting code/data assets
        tf_hashes = {
            str(p.relative_to(ROOT_DIR)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(tf_dir.rglob("*"))
            if p.is_file() and not (p.parent == tf_dir and p.suffix.lower() == ".md")
        }
        digest = hashlib.sha256(
            "\n".join(f"{k}:{v}" for k, v in sorted(tf_hashes.items())).encode()
        ).hexdigest()
        if digest != PRESERVED_TOKEN_FIRE_DIGEST:
            res.fail(f"Preserved directory token_fire/ modified (digest {digest} != {PRESERVED_TOKEN_FIRE_DIGEST})")


def run_gate_8(*, a4_pdf: Path, letter_pdf: Path) -> GateResult:
    res = GateResult(8, "Grayscale Legibility & Workspace Hygiene")

    # 1. In-memory csGRAY luminance separation check on sample hangul-practice pages (Pages 3 & 13)
    dpi = 216
    scale = dpi / 72.0
    for label, pdf_path in (("A4", a4_pdf), ("Letter", letter_pdf)):
        if not pdf_path.is_file():
            res.fail(f"{label} PDF missing: {pdf_path}")
            continue
        doc = pymupdf.open(pdf_path)
        try:
            for pno in (2, 12):  # 0-indexed Pages 3 and 13
                page = doc[pno]
                pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
                img = Image.frombytes("L", (pix.width, pix.height), pix.samples)

                # Extract span colors & bboxes to locate primary ink, trace_dark, trace_light glyphs
                ink_boxes: list[tuple[float, float, float, float]] = []
                dark_boxes: list[tuple[float, float, float, float]] = []
                light_boxes: list[tuple[float, float, float, float]] = []

                text_dict = page.get_text("dict")
                for blk in text_dict.get("blocks", []):
                    for line in blk.get("lines", []):
                        for sp in line.get("spans", []):
                            txt = sp.get("text", "").strip()
                            if not txt:
                                continue
                            color = sp.get("color", 0)
                            size = sp.get("size", 0)
                            bbox = sp.get("bbox")
                            if color == 0x0F172A and size >= 14:
                                ink_boxes.append(bbox)
                            elif color == 0xCBD5E1 and size > 25:
                                dark_boxes.append(bbox)
                            elif color == 0xE2E8F0 and size > 25:
                                light_boxes.append(bbox)

                def median_nonwhite_luma(boxes: list[tuple[float, float, float, float]]) -> int:
                    px_all: list[int] = []
                    for x0, y0, x1, y1 in boxes:
                        dy = (y1 - y0) * 0.20
                        cx0 = max(0, int(x0 * scale))
                        cy0 = max(0, int((y0 + dy) * scale))
                        cx1 = min(img.width, int(math.ceil(x1 * scale)))
                        cy1 = min(img.height, int(math.ceil((y1 - dy) * scale)))
                        if cx1 <= cx0 or cy1 <= cy0:
                            continue
                        crop = img.crop((cx0, cy0, cx1, cy1))
                        raw_px = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
                        px_all.extend(int(p) for p in raw_px if p < 240)
                    if not px_all:
                        return -1
                    px_all.sort()
                    return px_all[len(px_all) // 2]

                ink_luma = median_nonwhite_luma(ink_boxes)
                dark_luma = median_nonwhite_luma(dark_boxes)
                light_luma = median_nonwhite_luma(light_boxes)
                # Sample top-left page corner white margin
                margin_crop = img.crop((2, 2, 20, 20))
                margin_px = margin_crop.get_flattened_data() if hasattr(margin_crop, "get_flattened_data") else margin_crop.getdata()
                white_luma = int(sum(margin_px) / (18 * 18))

                if ink_luma < 0 or dark_luma < 0 or light_luma < 0:
                    res.fail(
                        f"{label} p{pno+1}: failed to locate ink/trace_dark/trace_light spans "
                        f"({len(ink_boxes)}, {len(dark_boxes)}, {len(light_boxes)})"
                    )
                    continue

                if not (ink_luma < dark_luma < light_luma < white_luma):
                    res.fail(
                        f"{label} p{pno+1}: grayscale luminance order violated: "
                        f"ink={ink_luma}, trace_dark={dark_luma}, trace_light={light_luma}, white={white_luma}"
                    )
                elif (dark_luma - ink_luma) < 100 or (light_luma - dark_luma) < 10 or (white_luma - light_luma) < 10:
                    res.fail(
                        f"{label} p{pno+1}: insufficient grayscale contrast separation: "
                        f"ink={ink_luma}, trace_dark={dark_luma}, trace_light={light_luma}, white={white_luma}"
                    )
                else:
                    res.note(
                        f"{label} p{pno+1} csGRAY luma: ink={ink_luma} < trace_dark={dark_luma} "
                        f"< trace_light={light_luma} < white={white_luma}"
                    )
        finally:
            doc.close()

    # 2. Preserved files integrity
    _check_preserved_files(res)

    # 3. Zero __pycache__ and zero temp dump files
    pycache_dirs = [
        str(p.relative_to(ROOT_DIR))
        for p in ROOT_DIR.rglob("__pycache__")
        if p.is_dir()
    ]
    if pycache_dirs:
        res.fail(f"Found __pycache__ directories in repo: {pycache_dirs}")

    temp_dumps = [name for name in ("all_code.txt", "temp_dump.txt") if (ROOT_DIR / name).exists()]
    if temp_dumps:
        res.fail(f"Found temporary dump files in repo root: {temp_dumps}")

    if res.passed:
        res.note("Preserved files unmodified, 0 __pycache__ directories, and grayscale legibility verified.")
    return res


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Vamos Coreano Global Printable PDF Workbook 8-Gate Validator"
    )
    parser.add_argument("--a4", type=Path, default=DEFAULT_A4_PDF, help="Path to A4 PDF")
    parser.add_argument("--letter", type=Path, default=DEFAULT_LETTER_PDF, help="Path to US Letter PDF")
    parser.add_argument("--preview-a4", type=Path, default=DEFAULT_A4_HTML, help="Path to A4 preview HTML")
    parser.add_argument("--preview-letter", type=Path, default=DEFAULT_LETTER_HTML, help="Path to Letter preview HTML")
    parser.add_argument(
        "--only-gates",
        type=str,
        default="1,2,3,4,5,6,7,8",
        help="Comma-separated gate numbers to run (default: 1,2,3,4,5,6,7,8)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    selected = {int(x.strip()) for x in args.only_gates.split(",") if x.strip()}

    results: list[GateResult] = []
    if 1 in selected:
        results.append(run_gate_1(a4_pdf=args.a4, letter_pdf=args.letter, a4_html=args.preview_a4, letter_html=args.preview_letter))
    if 2 in selected:
        results.append(run_gate_2(a4_pdf=args.a4, letter_pdf=args.letter, a4_html=args.preview_a4, letter_html=args.preview_letter))
    if 3 in selected:
        results.append(run_gate_3(a4_pdf=args.a4, letter_pdf=args.letter))
    if 4 in selected:
        results.append(run_gate_4(a4_pdf=args.a4, letter_pdf=args.letter, a4_html=args.preview_a4, letter_html=args.preview_letter))
    if 5 in selected:
        results.append(run_gate_5(a4_pdf=args.a4, letter_pdf=args.letter, a4_html=args.preview_a4, letter_html=args.preview_letter))
    if 6 in selected:
        results.append(run_gate_6(a4_pdf=args.a4, letter_pdf=args.letter, a4_html=args.preview_a4, letter_html=args.preview_letter))
    if 7 in selected:
        results.append(run_gate_7(a4_html=args.preview_a4))
    if 8 in selected:
        results.append(run_gate_8(a4_pdf=args.a4, letter_pdf=args.letter))

    all_passed = all(r.passed for r in results)
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        print(f"[Gate {r.gate_num}] {status} - {r.name}")
        for note in r.notes:
            print(f"  + {note}")
        for err in r.errors:
            print(f"  ! {err}")

    print(f"\nOverall Gate 1 Suite: {'PASS' if all_passed else 'FAIL'} ({sum(r.passed for r in results)}/{len(results)} gates passed)")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
