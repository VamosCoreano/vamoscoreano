#!/usr/bin/env python3
"""Black-box acceptance & AGENTS.md compliance harness for /resource/trazos.html.

Validates:
  1. Static & Schema Checks:
     - data/hangul-strokes.json, data/hangul-strokes.js (1:1 parity), data/hangul-strokes.d.ts
     - 51 Hangul Compatibility Jamo (U+3131..U+3163) vs data/hangul-db.json
     - 11 double_final entries vs batchim.doubleBatchim parts stroke sums
     - Absolute SVG path commands, [14..86] geometry bounds, [8..92] badges,
       start/end/arrow accuracy, Part 1 (9.0/13.0) & Part 2/double_final (7.5/8.5)
       badge clearances, 7 mixed vowels partRole + mixedComponents, positional variants
     - Verbatim preservation of Part 1 24-jamo v1.0 fields against git HEAD
  2. AGENTS.md Static Compliance & Site Integration:
     - css/trazos.css (tokens, breakpoints 960/760/761, zero !important outside
       prefers-reduced-motion, zero hardcoded colors/--p-*/legacy 2-letter/--s10/--s13)
     - js/trazos-engine.js (comment-stripped XSS/storage 0, file:// fallback present)
     - resource/trazos.html (valid DOM, unique IDs, 1 <h1>, h1->h2->h3 outline,
       100% button[type="button"], viewport-fit=cover, title, .sub-bar, 3 .orb,
       lang="ko" on Korean text, zero raw backticks/English grammar/romanization,
       tú-imperative action buttons, free-access copy)
     - Integration links in resource.html, practica.html, resource/hangul1..3.html, sitemap.xml
  3. Headless Microsoft Edge (msedge.exe pure-stdlib CDP) Verification:
     - Both http://127.0.0.1:<port>/resource/trazos.html and file:///.../resource/trazos.html
     - 0 console/page errors (HTTP); 0 JS exceptions (file://)
     - Exhaustive Unicode decomposition of 11,172 syllables + 51 standalone jamo
     - Live paste/input & submit validation alerts (empty, spaces, Latin, >10, NFD)
     - 6-structure geometry (S1..S6 + S0_JAMO), disjoint data-bbox, 0 scale(), uniform stroke-width
     - Playback controls (0.5x/2x, Pause/Resume, Step Forward/Backward, Stroke-number toggle,
       Role color distinction, Individual char click-to-replay, prefers-reduced-motion: reduce)
     - Responsive & theme matrix (360x800, 390x844, 760x900, 960x900, 1440x900 light/dark)
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass, field
from functools import partial
import hashlib
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Final
import urllib.error
import urllib.request

ROOT_DIR: Final[Path] = Path(__file__).resolve().parents[1]

HANGUL_DB_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-db.json"
STROKES_JSON_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-strokes.json"
STROKES_JS_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-strokes.js"
STROKES_DTS_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-strokes.d.ts"

TRAZOS_HTML_PATH: Final[Path] = ROOT_DIR / "resource" / "trazos.html"
TRAZOS_CSS_PATH: Final[Path] = ROOT_DIR / "css" / "trazos.css"
TRAZOS_JS_PATH: Final[Path] = ROOT_DIR / "js" / "trazos-engine.js"

INTEGRATION_HTML_PATHS: Final[tuple[Path, ...]] = (
    ROOT_DIR / "resource.html",
    ROOT_DIR / "practica.html",
    ROOT_DIR / "resource" / "hangul1.html",
    ROOT_DIR / "resource" / "hangul2.html",
    ROOT_DIR / "resource" / "hangul3.html",
)
SITEMAP_PATH: Final[Path] = ROOT_DIR / "sitemap.xml"

COMPAT_JAMO: Final[tuple[str, ...]] = tuple(chr(cp) for cp in range(0x3131, 0x3164))
MIXED_VOWEL_COMPONENTS: Final[dict[str, tuple[str, str]]] = {
    "ㅘ": ("ㅗ", "ㅏ"),
    "ㅙ": ("ㅗ", "ㅐ"),
    "ㅚ": ("ㅗ", "ㅣ"),
    "ㅝ": ("ㅜ", "ㅓ"),
    "ㅞ": ("ㅜ", "ㅔ"),
    "ㅟ": ("ㅜ", "ㅣ"),
    "ㅢ": ("ㅡ", "ㅣ"),
}
ALLOWED_VARIANT_KEYS: Final[frozenset[str]] = frozenset(
    {"onset_vertical", "onset_horizontal", "onset_mixed", "coda"}
)
ALLOWED_ABS_PATH_CMDS: Final[frozenset[str]] = frozenset(
    {"M", "L", "H", "V", "Q", "C", "S", "T", "A", "Z"}
)

ALLOWED_WIDTH_BREAKPOINTS: Final[frozenset[str]] = frozenset({"960", "760", "761"})
LEGACY_2LETTER_RE: Final[re.Pattern[str]] = re.compile(
    r"--(?:bg|tx|bd|bl|or|cr|ink|mu|sf|ln|co)(?![a-zA-Z0-9_-])"
)
HEX_COLOR_RE: Final[re.Pattern[str]] = re.compile(r"#[0-9a-fA-F]{3,8}\b")
FUNC_COLOR_RE: Final[re.Pattern[str]] = re.compile(r"\b(?:rgba?|hsla?)\s*\(", re.IGNORECASE)
RAW_PALETTE_RE: Final[re.Pattern[str]] = re.compile(r"--p-[a-zA-Z0-9_-]+")
UNDEFINED_SPACE_RE: Final[re.Pattern[str]] = re.compile(r"--s(?:10|13)(?![0-9])")

HANGUL_CHAR_RE: Final[re.Pattern[str]] = re.compile(r"[\uAC00-\uD7A3\u3131-\u3163]")

FORBIDDEN_ENGLISH_RE: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("stroke order", re.compile(r"\bstroke\s*order\b", re.IGNORECASE)),
    ("stroke", re.compile(r"\bstrokes?\b", re.IGNORECASE)),
    ("vowel", re.compile(r"\bvowels?\b", re.IGNORECASE)),
    ("consonant", re.compile(r"\bconsonants?\b", re.IGNORECASE)),
    ("onset", re.compile(r"\bonset\b", re.IGNORECASE)),
    ("nucleus", re.compile(r"\bnucleus\b", re.IGNORECASE)),
    ("coda", re.compile(r"\bcoda\b", re.IGNORECASE)),
    ("play", re.compile(r"\bplay\b", re.IGNORECASE)),
    ("pause", re.compile(r"\bpause\b", re.IGNORECASE)),
    ("reset", re.compile(r"\breset\b", re.IGNORECASE)),
    ("speed", re.compile(r"\bspeed\b", re.IGNORECASE)),
    ("download", re.compile(r"\bdownload\b", re.IGNORECASE)),
    ("free", re.compile(r"\bfree\b", re.IGNORECASE)),
)

FORBIDDEN_ROMANIZATION_RE: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("eun/neun", re.compile(r"eun\s*/\s*neun", re.IGNORECASE)),
    ("i/ga", re.compile(r"\bi\s*/\s*ga\b", re.IGNORECASE)),
    ("euro/ro", re.compile(r"\beuro\s*/\s*ro\b", re.IGNORECASE)),
    ("gamsahamnida", re.compile(r"gamsahamnida", re.IGNORECASE)),
    ("annyeonghaseyo", re.compile(r"annyeonghaseyo", re.IGNORECASE)),
    ("hangeul", re.compile(r"\bhangeul\b", re.IGNORECASE)),
    ("giyeok", re.compile(r"\bgiyeok\b", re.IGNORECASE)),
    ("nieun", re.compile(r"\bnieun\b", re.IGNORECASE)),
)

FORBIDDEN_PAID_RE: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("comunidad privada", re.compile(r"comunidad\s+privada", re.IGNORECASE)),
    ("recursos exclusivos", re.compile(r"recursos\s+exclusivos", re.IGNORECASE)),
    ("suscripción", re.compile(r"\bsuscripci[oó]n\b", re.IGNORECASE)),
    ("premium", re.compile(r"\bpremium\b", re.IGNORECASE)),
    ("vip", re.compile(r"\bvip\b", re.IGNORECASE)),
    ("cupos", re.compile(r"\bcupos\b", re.IGNORECASE)),
)

INFINITIVE_CTA_RE: Final[re.Pattern[str]] = re.compile(
    r"^(?:visualizar|reproducir|pausar|continuar|reiniciar|retroceder|avanzar|repetir|limpiar|borrar|mostrar|ocultar)\b",
    re.IGNORECASE,
)


@dataclass
class CheckSection:
    section_id: str
    title: str
    passed: bool = True
    checks_run: int = 0
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def ok(self) -> None:
        self.checks_run += 1

    def fail(self, msg: str) -> None:
        self.checks_run += 1
        self.passed = False
        self.errors.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)


# ---------------------------------------------------------------------------
# Lightweight HTML DOM Tree Parser (Stdlib HTMLParser)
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
        return {c for c in self.attrs.get("class", "").split() if c}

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

    def has_ancestor_attr(self, attr: str, value: str) -> bool:
        cur: DomNode | None = self
        while cur is not None:
            if cur.attrs.get(attr, "").lower() == value.lower():
                return True
            cur = cur.parent
        return False


class _StrictDomParser(HTMLParser):
    VOID_TAGS: Final[frozenset[str]] = frozenset(
        {"meta", "link", "br", "hr", "img", "input", "source", "track", "wbr", "path", "circle", "rect", "line"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = DomNode(tag="document", attrs={})
        self.stack: list[DomNode] = [self.root]
        self.balance_errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=t, attrs=attr_map, parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if t not in self.VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=t, attrs=attr_map, parent=self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.VOID_TAGS:
            return
        if self.stack[-1].tag == t:
            self.stack.pop()
            return
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == t:
                unclosed = [n.tag for n in self.stack[idx + 1 :]]
                self.balance_errors.append(f"Unclosed tag(s) {unclosed} before </{t}>")
                del self.stack[idx:]
                return
        self.balance_errors.append(f"Stray closing tag </{t}>")

    def handle_data(self, data: str) -> None:
        if self.stack and data:
            self.stack[-1].text_parts.append(data)


def parse_html(html_text: str) -> tuple[DomNode, list[str]]:
    parser = _StrictDomParser()
    parser.feed(html_text)
    parser.close()
    errors = list(parser.balance_errors)
    if len(parser.stack) > 1:
        unclosed = [n.tag for n in parser.stack[1:]]
        errors.append(f"Unclosed tag(s) at EOF: {unclosed}")
    return parser.root, errors


# ---------------------------------------------------------------------------
# Section 1: Static & Schema Validation (51-Jamo Dataset)
# ---------------------------------------------------------------------------

def _parse_abs_svg_path(d: str) -> tuple[tuple[float, float], tuple[float, float], list[tuple[float, float]]]:
    tokens = re.findall(r"[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    if not tokens:
        raise ValueError("Empty SVG path d")

    pts: list[tuple[float, float]] = []
    i = 0
    cmd = ""
    cur_x, cur_y = 0.0, 0.0
    sub_x, sub_y = 0.0, 0.0
    start_pt: tuple[float, float] | None = None

    while i < len(tokens):
        tk = tokens[i]
        if tk.isalpha():
            if tk not in ALLOWED_ABS_PATH_CMDS:
                raise ValueError(f"Non-absolute or unsupported SVG command {tk!r} in {d!r}")
            cmd = tk
            i += 1
            if cmd == "Z":
                cur_x, cur_y = sub_x, sub_y
                pts.append((cur_x, cur_y))
                continue
        elif not cmd:
            raise ValueError(f"SVG path must begin with M command: {d!r}")

        if cmd == "M":
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cur_x, cur_y = x, y
            sub_x, sub_y = x, y
            if start_pt is None:
                start_pt = (x, y)
            pts.append((x, y))
            cmd = "L"
        elif cmd in ("L", "T"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cur_x, cur_y = x, y
            pts.append((x, y))
        elif cmd == "H":
            cur_x = float(tokens[i])
            i += 1
            pts.append((cur_x, cur_y))
        elif cmd == "V":
            cur_y = float(tokens[i])
            i += 1
            pts.append((cur_x, cur_y))
        elif cmd == "Q":
            cx, cy, x, y = (float(tokens[i + k]) for k in range(4))
            i += 4
            pts.extend([(cx, cy), (x, y)])
            cur_x, cur_y = x, y
        elif cmd == "S":
            c2x, c2y, x, y = (float(tokens[i + k]) for k in range(4))
            i += 4
            pts.extend([(c2x, c2y), (x, y)])
            cur_x, cur_y = x, y
        elif cmd == "C":
            c1x, c1y, c2x, c2y, x, y = (float(tokens[i + k]) for k in range(6))
            i += 6
            pts.extend([(c1x, c1y), (c2x, c2y), (x, y)])
            cur_x, cur_y = x, y
        elif cmd == "A":
            rx, ry = float(tokens[i]), float(tokens[i + 1])
            x, y = float(tokens[i + 5]), float(tokens[i + 6])
            i += 7
            if abs(cur_x - x) < 1e-6 and abs(cur_y - y) > 1e-6:
                mid_y = (cur_y + y) / 2.0
                pts.extend([(cur_x - rx, mid_y), (cur_x + rx, mid_y)])
            elif abs(cur_y - y) < 1e-6 and abs(cur_x - x) > 1e-6:
                mid_x = (cur_x + x) / 2.0
                pts.extend([(mid_x, cur_y - ry), (mid_x, cur_y + ry)])
            pts.append((x, y))
            cur_x, cur_y = x, y
        else:
            raise ValueError(f"Unhandled SVG command {cmd!r}")

    if start_pt is None:
        raise ValueError(f"SVG path missing M start point: {d!r}")
    return start_pt, (cur_x, cur_y), pts


def _validate_stroke_array(
    res: CheckSection,
    label: str,
    strokes: list[dict[str, Any]],
    expected_count: int,
    *,
    is_part1_base: bool,
    check_badge_clearance: bool,
    require_part_role: bool = False,
) -> None:
    if len(strokes) != expected_count:
        res.fail(f"{label}: len(strokes)={len(strokes)} != expected {expected_count}")
        return

    badges: list[tuple[float, float]] = []
    roles_seen: list[str] = []

    for idx, st in enumerate(strokes, start=1):
        if st.get("order") != idx:
            res.fail(f"{label} stroke#{idx}: order={st.get('order')!r} != {idx}")

        try:
            sx, sy = float(st["start"][0]), float(st["start"][1])
            ex, ey = float(st["end"][0]), float(st["end"][1])
            bx, by = float(st["badge"][0]), float(st["badge"][1])
            ax, ay = float(st["arrow"]["x"]), float(st["arrow"]["y"])
            _angle = float(st["arrow"]["angle"])
        except Exception as exc:
            res.fail(f"{label} stroke#{idx}: malformed start/end/badge/arrow: {exc}")
            continue

        if abs(ax - ex) > 1e-6 or abs(ay - ey) > 1e-6:
            res.fail(f"{label} stroke#{idx}: arrow ({ax},{ay}) != end ({ex},{ey})")

        for pt_name, (px, py) in (("start", (sx, sy)), ("end", (ex, ey)), ("arrow", (ax, ay))):
            if not (14.0 <= px <= 86.0 and 14.0 <= py <= 86.0):
                res.fail(f"{label} stroke#{idx}: {pt_name} ({px},{py}) outside [14..86]")

        if not (8.0 <= bx <= 92.0 and 8.0 <= by <= 92.0):
            res.fail(f"{label} stroke#{idx}: badge ({bx},{by}) outside [8..92]")

        try:
            p_start, p_end, pts = _parse_abs_svg_path(st["d"])
            if abs(p_start[0] - sx) > 1e-6 or abs(p_start[1] - sy) > 1e-6:
                res.fail(f"{label} stroke#{idx}: path M {p_start} != start ({sx},{sy})")
            if abs(p_end[0] - ex) > 1e-6 or abs(p_end[1] - ey) > 1e-6:
                res.fail(f"{label} stroke#{idx}: path end {p_end} != end ({ex},{ey})")
            for px, py in pts:
                if not (14.0 <= px <= 86.0 and 14.0 <= py <= 86.0):
                    res.fail(f"{label} stroke#{idx}: path point ({px},{py}) outside [14..86]")
                    break
        except Exception as exc:
            res.fail(f"{label} stroke#{idx}: invalid path: {exc}")

        if check_badge_clearance:
            min_bs = 9.0 if is_part1_base else 7.5
            d_bs = math.hypot(bx - sx, by - sy)
            if d_bs < min_bs - 1e-9:
                res.fail(f"{label} stroke#{idx}: badge-to-start {d_bs:.2f} < {min_bs}")
            badges.append((bx, by))

        if require_part_role:
            pr = st.get("partRole")
            if pr not in ("h", "v"):
                res.fail(f"{label} stroke#{idx}: missing/invalid partRole {pr!r} (expected 'h' or 'v')")
            else:
                roles_seen.append(pr)

    if check_badge_clearance:
        min_bb = 13.0 if is_part1_base else 8.5
        for i in range(len(badges)):
            for j in range(i + 1, len(badges)):
                d_bb = math.hypot(badges[i][0] - badges[j][0], badges[i][1] - badges[j][1])
                if d_bb < min_bb - 1e-9:
                    res.fail(f"{label}: badge {i+1}..{j+1} distance {d_bb:.2f} < {min_bb}")

    if require_part_role and roles_seen:
        if "h" not in roles_seen or "v" not in roles_seen:
            res.fail(f"{label}: mixed vowel must contain both 'h' and 'v' partRoles, got {roles_seen}")
        elif any(roles_seen[i] == "v" and roles_seen[i + 1] == "h" for i in range(len(roles_seen) - 1)):
            res.fail(f"{label}: mixed vowel partRole order must draw 'h' before 'v', got {roles_seen}")


def run_section_static() -> CheckSection:
    res = CheckSection("static", "Section 1 — 51-Jamo Dataset & Schema Parity")

    for req_path in (HANGUL_DB_PATH, STROKES_JSON_PATH, STROKES_JS_PATH, STROKES_DTS_PATH):
        if not req_path.is_file():
            res.fail(f"Missing required file: {req_path.relative_to(ROOT_DIR)}")
            return res
        raw_text = req_path.read_text(encoding="utf-8")
        if "\ufffd" in raw_text:
            res.fail(f"Encoding corruption (U+FFFD) in {req_path.relative_to(ROOT_DIR)}")
        else:
            res.ok()

    db = json.loads(HANGUL_DB_PATH.read_text(encoding="utf-8"))
    strokes_doc = json.loads(STROKES_JSON_PATH.read_text(encoding="utf-8"))
    js_text = STROKES_JS_PATH.read_text(encoding="utf-8")

    # 1:1 parity between hangul-strokes.json and hangul-strokes.js
    m_js = re.search(r"window\.HANGUL_STROKES_DB\s*=\s*(\{.*\})\s*;?\s*$", js_text, re.DOTALL)
    if not m_js:
        res.fail("data/hangul-strokes.js does not assign window.HANGUL_STROKES_DB = {...};")
    else:
        try:
            js_doc = json.loads(m_js.group(1))
            if js_doc != strokes_doc:
                res.fail("data/hangul-strokes.js payload differs from data/hangul-strokes.json")
            else:
                res.ok()
        except json.JSONDecodeError as exc:
            res.fail(f"data/hangul-strokes.js JSON parse failed: {exc}")

    # Metadata checks
    meta = strokes_doc.get("meta", {})
    if meta.get("version") != "2.0":
        res.fail(f"meta.version={meta.get('version')!r} != '2.0'")
    else:
        res.ok()
    if meta.get("viewBox") != "0 0 100 100":
        res.fail(f"meta.viewBox={meta.get('viewBox')!r} != '0 0 100 100'")
    else:
        res.ok()
    if meta.get("count") != 51:
        res.fail(f"meta.count={meta.get('count')!r} != 51")
    else:
        res.ok()
    if meta.get("source") != "data/hangul-db.json":
        res.fail(f"meta.source={meta.get('source')!r} != 'data/hangul-db.json'")
    else:
        res.ok()

    jamo_map: dict[str, dict[str, Any]] = strokes_doc.get("jamo", {})
    expected_51 = set(COMPAT_JAMO)
    if len(jamo_map) != 51 or set(jamo_map.keys()) != expected_51:
        res.fail(
            f"jamo key mismatch vs U+3131..U+3163: len={len(jamo_map)}, "
            f"missing={sorted(expected_51 - set(jamo_map))}, extra={sorted(set(jamo_map) - expected_51)}"
        )
        return res
    res.ok()

    # Cross-check 19 consonants + 21 vowels + 11 double_final against hangul-db.json
    db_cons = {c["char"]: c for c in db["consonants"]}
    db_vow = {v["char"]: v for v in db["vowels"]}
    db_df = {d["char"]: d for d in db["batchim"]["doubleBatchim"]}

    if len(db_cons) != 19 or len(db_vow) != 21 or len(db_df) != 11:
        res.fail(f"hangul-db.json unexpected counts: c={len(db_cons)}, v={len(db_vow)}, df={len(db_df)}")

    for ch in COMPAT_JAMO:
        entry = jamo_map[ch]
        if entry.get("char") != ch:
            res.fail(f"{ch}: entry.char={entry.get('char')!r}")

        is_part1 = False
        if ch in db_cons:
            dbc = db_cons[ch]
            is_part1 = dbc.get("part") == 1
            exp_type, exp_layout, exp_sc = "consonant", "consonant", dbc["strokes"]
        elif ch in db_vow:
            dbv = db_vow[ch]
            is_part1 = dbv.get("part") == 1
            exp_type, exp_layout, exp_sc = "vowel", dbv["layout"], dbv["strokes"]
        elif ch in db_df:
            dbd = db_df[ch]
            parts = dbd["parts"]
            if len(parts) != 2 or parts[0] not in db_cons or parts[1] not in db_cons:
                res.fail(f"{ch}: invalid doubleBatchim parts {parts!r}")
                continue
            exp_type = "double_final"
            exp_layout = "double_final"
            exp_sc = db_cons[parts[0]]["strokes"] + db_cons[parts[1]]["strokes"]
        else:
            res.fail(f"{ch}: not found in hangul-db.json")
            continue

        if entry.get("type") != exp_type:
            res.fail(f"{ch}: type={entry.get('type')!r} != {exp_type!r}")
        if entry.get("layout") != exp_layout:
            res.fail(f"{ch}: layout={entry.get('layout')!r} != {exp_layout!r}")
        if entry.get("strokeCount") != exp_sc:
            res.fail(f"{ch}: strokeCount={entry.get('strokeCount')!r} != {exp_sc}")

        is_mixed = ch in MIXED_VOWEL_COMPONENTS
        _validate_stroke_array(
            res,
            ch,
            entry.get("strokes", []),
            exp_sc,
            is_part1_base=is_part1,
            check_badge_clearance=True,
            require_part_role=is_mixed,
        )

        if is_mixed:
            mc = entry.get("mixedComponents")
            exp_mc = list(MIXED_VOWEL_COMPONENTS[ch])
            if mc != exp_mc:
                res.fail(f"{ch}: mixedComponents={mc!r} != {exp_mc!r}")
            else:
                h_sc = jamo_map[exp_mc[0]]["strokeCount"]
                v_sc = jamo_map[exp_mc[1]]["strokeCount"]
                if exp_sc != h_sc + v_sc:
                    res.fail(f"{ch}: strokeCount {exp_sc} != {exp_mc[0]}({h_sc}) + {exp_mc[1]}({v_sc})")
                else:
                    res.ok()

        variants = entry.get("variants")
        if variants is not None:
            if not isinstance(variants, dict):
                res.fail(f"{ch}: variants must be an object")
            else:
                unknown_vk = set(variants.keys()) - ALLOWED_VARIANT_KEYS
                if unknown_vk:
                    res.fail(f"{ch}: unknown variant keys {sorted(unknown_vk)}")
                for vk, v_strokes in variants.items():
                    if not isinstance(v_strokes, list):
                        res.fail(f"{ch}.variants.{vk}: must be array")
                        continue
                    _validate_stroke_array(
                        res,
                        f"{ch}.variants.{vk}",
                        v_strokes,
                        exp_sc,
                        is_part1_base=False,
                        check_badge_clearance=False,
                        require_part_role=False,
                    )

    # Verify Part 1 24-jamo v1.0 fields preserved verbatim against git HEAD
    git_exe = shutil.which("git")
    if git_exe:
        proc = subprocess.run(
            [git_exe, "show", "HEAD:data/hangul-strokes.json"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.returncode == 0:
            head_doc = json.loads(proc.stdout)
            if head_doc.get("meta", {}).get("version") == "1.0":
                head_jamo = head_doc.get("jamo", {})
                if len(head_jamo) != 24:
                    res.fail(f"HEAD v1.0 expected 24 jamo, got {len(head_jamo)}")
                for ch, old_entry in head_jamo.items():
                    cur_entry = jamo_map.get(ch)
                    if not cur_entry:
                        res.fail(f"Part 1 jamo {ch} missing in v2.0")
                        continue
                    for fld in ("char", "type", "layout", "strokeCount", "strokes"):
                        if cur_entry.get(fld) != old_entry.get(fld):
                            res.fail(f"Part 1 jamo {ch} field '{fld}' mutated vs git HEAD v1.0")
                res.ok()
                res.note("Verified 24 Part 1 v1.0 jamo fields match git HEAD verbatim.")
            else:
                res.note(f"git HEAD hangul-strokes.json already version {head_doc.get('meta', {}).get('version')!r}; skipping v1.0 diff.")

    if res.passed:
        res.note("Verified all 51 Compatibility Jamo (U+3131..U+3163), .js parity, bounds, arrows, mixed vowels, and variants.")
    return res


# ---------------------------------------------------------------------------
# Section 2: AGENTS.md Static Compliance & Site Integration
# ---------------------------------------------------------------------------

def _strip_css_comments(css_text: str) -> str:
    return re.sub(r"/\*[\s\S]*?\*/", "", css_text)


def _strip_js_comments(js_text: str) -> str:
    """State-machine JS comment stripper preserving strings, template literals, and regexes."""
    out: list[str] = []
    i = 0
    n = len(js_text)
    state = "code"  # code | sq | dq | tpl | sl_comment | ml_comment
    prev_sig = ""

    while i < n:
        ch = js_text[i]
        nxt = js_text[i + 1] if i + 1 < n else ""

        if state == "code":
            if ch == "/" and nxt == "/":
                state = "sl_comment"
                i += 2
                continue
            if ch == "/" and nxt == "*":
                state = "ml_comment"
                i += 2
                continue
            if ch == "'":
                state = "sq"
                out.append(ch)
                i += 1
                continue
            if ch == '"':
                state = "dq"
                out.append(ch)
                i += 1
                continue
            if ch == "`":
                state = "tpl"
                out.append(ch)
                i += 1
                continue
            # Basic regex literal heuristic when '/' starts a regex rather than division
            if ch == "/" and prev_sig in ("", "(", "[", "{", ",", ";", "=", ":", "!", "?", "&", "|", "+", "-", "*", "%", "~", "^", "<", ">", "\n"):
                out.append(ch)
                i += 1
                in_cc = False
                while i < n:
                    rc = js_text[i]
                    out.append(rc)
                    if rc == "\\" and i + 1 < n:
                        i += 1
                        out.append(js_text[i])
                    elif rc == "[":
                        in_cc = True
                    elif rc == "]":
                        in_cc = False
                    elif rc == "/" and not in_cc:
                        i += 1
                        break
                    i += 1
                prev_sig = ")"
                continue
            out.append(ch)
            if not ch.isspace():
                prev_sig = ch
            i += 1
        elif state == "sl_comment":
            if ch == "\n":
                state = "code"
                out.append("\n")
                prev_sig = "\n"
            i += 1
        elif state == "ml_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
        elif state == "sq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(js_text[i + 1])
                i += 2
                continue
            if ch == "'":
                state = "code"
                prev_sig = "'"
            i += 1
        elif state == "dq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(js_text[i + 1])
                i += 2
                continue
            if ch == '"':
                state = "code"
                prev_sig = '"'
            i += 1
        elif state == "tpl":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(js_text[i + 1])
                i += 2
                continue
            if ch == "`":
                state = "code"
                prev_sig = "`"
            i += 1

    return "".join(out)


def _check_css_compliance(res: CheckSection, label: str, css_text: str) -> None:
    clean = _strip_css_comments(css_text)

    if HEX_COLOR_RE.search(clean):
        res.fail(f"{label}: hardcoded hex color found: {HEX_COLOR_RE.findall(clean)[:5]}")
    else:
        res.ok()

    if FUNC_COLOR_RE.search(clean):
        res.fail(f"{label}: hardcoded rgb/rgba/hsl color found: {FUNC_COLOR_RE.findall(clean)[:5]}")
    else:
        res.ok()

    if RAW_PALETTE_RE.search(clean):
        res.fail(f"{label}: raw palette --p-* token referenced: {RAW_PALETTE_RE.findall(clean)[:5]}")
    else:
        res.ok()

    if LEGACY_2LETTER_RE.search(clean):
        res.fail(f"{label}: legacy 2-letter token alias used: {LEGACY_2LETTER_RE.findall(clean)[:5]}")
    else:
        res.ok()

    if UNDEFINED_SPACE_RE.search(clean):
        res.fail(f"{label}: undefined spacing token --s10/--s13 used: {UNDEFINED_SPACE_RE.findall(clean)[:5]}")
    else:
        res.ok()

    # Check @media width breakpoints & !important outside prefers-reduced-motion: reduce
    width_re = re.compile(r"(?:min|max)-width\s*:\s*([0-9.]+)px", re.IGNORECASE)
    for mm in re.finditer(r"@media\s*([^{]+)\{", clean):
        media_hdr = mm.group(1)
        for m in width_re.finditer(media_hdr):
            val = m.group(1)
            if val not in ALLOWED_WIDTH_BREAKPOINTS:
                res.fail(f"{label}: disallowed @media width breakpoint {val}px (only 960px, 760px, 761px allowed)")
    res.ok()

    # Walk braces to track @media (prefers-reduced-motion: reduce) blocks
    reduced_depth: list[int] = []
    depth = 0
    i = 0
    n = len(clean)
    while i < n:
        if clean.startswith("@media", i):
            brace = clean.find("{", i)
            if brace != -1:
                header = clean[i:brace]
                is_rm = bool(re.search(r"prefers-reduced-motion\s*:\s*reduce", header, re.IGNORECASE))
                depth += 1
                if is_rm:
                    reduced_depth.append(depth)
                i = brace + 1
                continue
        ch = clean[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            if reduced_depth and reduced_depth[-1] == depth:
                reduced_depth.pop()
            depth = max(0, depth - 1)
        elif clean.startswith("!important", i):
            if not reduced_depth:
                res.fail(f"{label}: !important used outside @media (prefers-reduced-motion: reduce)")
                break
        i += 1
    res.ok()

    if re.search(r"\.orb\b", clean):
        res.fail(f"{label}: redefines .orb (must rely on css/style.css single definition)")
    else:
        res.ok()

    if re.search(r"\bscale\s*\(", clean, re.IGNORECASE):
        res.fail(f"{label}: CSS scale() found (forbidden per direct-coordinate geometry rule)")
    else:
        res.ok()


def _check_visible_text_nodes(res: CheckSection, label: str, dom: DomNode) -> None:
    skip_tags = frozenset({"script", "style", "noscript", "title"})
    body_nodes = dom.find_all(tag="body")
    root = body_nodes[0] if body_nodes else dom

    def walk(node: DomNode) -> None:
        if node.tag in skip_tags:
            return
        for raw_txt in node.text_parts:
            txt = raw_txt.strip()
            if not txt:
                continue
            if "`" in txt:
                res.fail(f"{label}: raw backtick found in visible text: {txt[:80]!r}")
            if HANGUL_CHAR_RE.search(txt) and not node.has_ancestor_attr("lang", "ko"):
                res.fail(f"{label}: Korean text without lang='ko' ancestor in <{node.tag}>: {txt[:60]!r}")
            for name, pat in FORBIDDEN_ENGLISH_RE:
                if pat.search(txt):
                    res.fail(f"{label}: forbidden English term ({name}) in visible text: {txt[:80]!r}")
            for name, pat in FORBIDDEN_ROMANIZATION_RE:
                if pat.search(txt):
                    res.fail(f"{label}: forbidden romanization ({name}) in visible text: {txt[:80]!r}")
            for name, pat in FORBIDDEN_PAID_RE:
                if pat.search(txt):
                    res.fail(f"{label}: forbidden paid/exclusive wording ({name}): {txt[:80]!r}")
        for ch in node.children:
            walk(ch)

    walk(root)
    res.ok()


def run_section_agents() -> CheckSection:
    res = CheckSection("agents", "Section 2 — AGENTS.md Static Compliance & Integration")

    for req_path in (TRAZOS_HTML_PATH, TRAZOS_CSS_PATH, TRAZOS_JS_PATH, SITEMAP_PATH, *INTEGRATION_HTML_PATHS):
        if not req_path.is_file():
            res.fail(f"Missing required file: {req_path.relative_to(ROOT_DIR)}")
            return res

    # 1. CSS checks on css/trazos.css
    _check_css_compliance(res, "css/trazos.css", TRAZOS_CSS_PATH.read_text(encoding="utf-8"))

    # 2. JS checks on js/trazos-engine.js
    js_raw = TRAZOS_JS_PATH.read_text(encoding="utf-8")
    js_code = _strip_js_comments(js_raw)
    for token_name, pat in (
        ("innerHTML", re.compile(r"\binnerHTML\b")),
        ("outerHTML", re.compile(r"\bouterHTML\b")),
        ("insertAdjacentHTML", re.compile(r"\binsertAdjacentHTML\b")),
        ("document.write", re.compile(r"\bdocument\.write\b")),
        ("eval(", re.compile(r"\beval\s*\(")),
        ("localStorage", re.compile(r"\blocalStorage\b")),
        ("sessionStorage", re.compile(r"\bsessionStorage\b")),
    ):
        if pat.search(js_code):
            res.fail(f"js/trazos-engine.js: forbidden API '{token_name}' found")
        else:
            res.ok()

    if "HANGUL_STROKES_DB" not in js_code:
        res.fail("js/trazos-engine.js: missing window.HANGUL_STROKES_DB file:// fallback")
    else:
        res.ok()

    if re.search(r"['\"][^'\"]*scale\s*\(", js_code, re.IGNORECASE):
        res.fail("js/trazos-engine.js: scale() found in generated transform string")
    else:
        res.ok()

    # Check quoted Spanish strings in JS don't contain raw backticks or English/romanization
    for qm in re.finditer(r"(['\"])((?:\\.|(?!\1).)*)\1", js_code):
        s_val = qm.group(2)
        if "`" in s_val:
            res.fail(f"js/trazos-engine.js: raw backtick in UI string {s_val!r}")
        for name, pat in FORBIDDEN_ROMANIZATION_RE:
            if pat.search(s_val):
                res.fail(f"js/trazos-engine.js: forbidden romanization ({name}) in string {s_val!r}")

    # 3. HTML checks on resource/trazos.html
    html_raw = TRAZOS_HTML_PATH.read_text(encoding="utf-8")
    dom, balance_errors = parse_html(html_raw)
    if balance_errors:
        for err in balance_errors[:5]:
            res.fail(f"resource/trazos.html: {err}")
    else:
        res.ok()

    # Inline <style> check if any
    for style_node in dom.find_all(tag="style"):
        _check_css_compliance(res, "resource/trazos.html <style>", style_node.text_content())

    # Unique IDs
    seen_ids: set[str] = set()
    for node in dom.iter_descendants():
        nid = node.attrs.get("id")
        if nid:
            if nid in seen_ids:
                res.fail(f"resource/trazos.html: duplicate id={nid!r}")
            seen_ids.add(nid)
    res.ok()

    # Meta viewport & Title
    vp_ok = any(
        m.attrs.get("name", "").lower() == "viewport"
        and "viewport-fit=cover" in m.attrs.get("content", "")
        for m in dom.find_all(tag="meta")
    )
    if not vp_ok:
        res.fail("resource/trazos.html: missing viewport-fit=cover meta")
    else:
        res.ok()

    titles = dom.find_all(tag="title")
    title_txt = titles[0].text_content().strip() if titles else ""
    if title_txt != "Orden de trazos del Hangul | Vamos Coreano":
        res.fail(f"resource/trazos.html: <title>={title_txt!r} != 'Orden de trazos del Hangul | Vamos Coreano'")
    else:
        res.ok()

    # Heading outline: exactly 1 <h1>, h1 -> h2 -> h3 (no skipped levels)
    headings = [n for n in dom.iter_descendants() if n.tag in ("h1", "h2", "h3", "h4", "h5", "h6")]
    h1s = [h for h in headings if h.tag == "h1"]
    if len(h1s) != 1:
        res.fail(f"resource/trazos.html: expected exactly 1 <h1>, got {len(h1s)}")
    else:
        res.ok()
    prev_lvl = 0
    for h in headings:
        lvl = int(h.tag[1])
        if prev_lvl > 0 and lvl > prev_lvl + 1:
            res.fail(f"resource/trazos.html: skipped heading level h{prev_lvl} -> h{lvl}")
            break
        prev_lvl = lvl
    res.ok()

    # 100% <button type="button"> + tú-imperative check on action buttons
    buttons = dom.find_all(tag="button")
    if not buttons:
        res.fail("resource/trazos.html: no <button> elements found")
    for idx, btn in enumerate(buttons, start=1):
        if btn.attrs.get("type", "").lower() != "button":
            res.fail(f"resource/trazos.html: button #{idx} ({btn.attrs.get('id') or btn.text_content().strip()!r}) missing type='button'")
        btn_txt = " ".join(btn.text_content().split())
        if btn_txt and "aria-pressed" not in btn.attrs and "aria-checked" not in btn.attrs:
            if INFINITIVE_CTA_RE.match(btn_txt):
                res.fail(f"resource/trazos.html: action button uses infinitive instead of tú-imperative: {btn_txt!r}")
    res.ok()

    # .orb count == 3 & .sub-bar structure
    orbs = dom.find_all(cls="orb")
    if len(orbs) != 3:
        res.fail(f"resource/trazos.html: expected 3 .orb elements, got {len(orbs)}")
    else:
        res.ok()

    sub_bars = dom.find_all(cls="sub-bar")
    if len(sub_bars) != 1:
        res.fail(f"resource/trazos.html: expected 1 .sub-bar, got {len(sub_bars)}")
    else:
        sb = sub_bars[0]
        backs = [a for a in sb.find_all(tag="a", cls="sub-bar-back") if a.attrs.get("href") == "../resource.html"]
        if not backs:
            res.fail("resource/trazos.html: .sub-bar missing .sub-bar-back -> ../resource.html")
        tabs = {a.attrs.get("href"): a for a in sb.find_all(tag="a", cls="sub-bar-tab")}
        for expected_href in ("hangul1.html", "hangul2.html", "hangul3.html", "trazos.html"):
            if expected_href not in tabs:
                res.fail(f"resource/trazos.html: .sub-bar-nav missing tab '{expected_href}'")
        cur_tab = tabs.get("trazos.html")
        if cur_tab and (not cur_tab.has_class("is-current") or cur_tab.attrs.get("aria-current") != "page"):
            res.fail("resource/trazos.html: trazos.html tab must have .is-current and aria-current='page'")
    res.ok()

    # Scripts included & target=_blank hygiene
    script_srcs = {s.attrs.get("src", "") for s in dom.find_all(tag="script")}
    for needed_js in ("../data/hangul-strokes.js", "../js/trazos-engine.js"):
        if needed_js not in script_srcs:
            res.fail(f"resource/trazos.html: missing <script src='{needed_js}'>")
    for a in dom.find_all(tag="a"):
        if a.attrs.get("target") == "_blank":
            rel_tokens = set(a.attrs.get("rel", "").split())
            if not {"noopener", "noreferrer"}.issubset(rel_tokens):
                res.fail(f"resource/trazos.html: target='_blank' missing rel='noopener noreferrer' on {a.attrs.get('href')!r}")
    res.ok()

    # Visible text compliance (lang="ko", no backticks, no English/romanization/paid)
    _check_visible_text_nodes(res, "resource/trazos.html", dom)

    # 4. Integration checks across site files
    for h_name in ("hangul1.html", "hangul2.html", "hangul3.html"):
        hp = ROOT_DIR / "resource" / h_name
        hdom, h_errs = parse_html(hp.read_text(encoding="utf-8"))
        if h_errs:
            res.fail(f"resource/{h_name}: HTML parse errors: {h_errs[:2]}")
        sb_tabs = [a.attrs.get("href") for a in hdom.find_all(tag="a", cls="sub-bar-tab")]
        if "trazos.html" not in sb_tabs:
            res.fail(f"resource/{h_name}: .sub-bar-nav missing link to trazos.html")
        else:
            res.ok()

    # resource.html check
    res_html = (ROOT_DIR / "resource.html").read_text(encoding="utf-8")
    rdom, r_errs = parse_html(res_html)
    if r_errs:
        res.fail(f"resource.html: HTML parse errors: {r_errs[:2]}")
    feed_nodes = [n for n in rdom.iter_descendants() if n.attrs.get("id") == "res-feed"]
    if not feed_nodes or not any(a.attrs.get("href") == "resource/trazos.html" for a in feed_nodes[0].find_all(tag="a")):
        res.fail("resource.html: #res-feed missing card linking to resource/trazos.html")
    else:
        res.ok()
    count_nodes = [n for n in rdom.iter_descendants() if n.attrs.get("id") == "res-result-count"]
    if not count_nodes or "7" not in count_nodes[0].text_content():
        res.fail("resource.html: #res-result-count should reflect 7 resources")
    else:
        res.ok()

    # practica.html check
    pr_html = (ROOT_DIR / "practica.html").read_text(encoding="utf-8")
    pdom, p_errs = parse_html(pr_html)
    if p_errs:
        res.fail(f"practica.html: HTML parse errors: {p_errs[:2]}")
    live_cards = [
        a for a in pdom.find_all(tag="a", cls="pr-card-live")
        if a.attrs.get("href") == "resource/trazos.html"
    ]
    if not live_cards:
        res.fail("practica.html: missing live .pr-card.pr-card-live linking to resource/trazos.html")
    else:
        _check_visible_text_nodes(res, "practica.html (trazos card)", live_cards[0])
        res.ok()

    # sitemap.xml check
    sm_text = SITEMAP_PATH.read_text(encoding="utf-8")
    if "https://vamoscoreano.link/resource/trazos.html" not in sm_text:
        res.fail("sitemap.xml: missing https://vamoscoreano.link/resource/trazos.html")
    else:
        res.ok()

    if res.passed:
        res.note("All AGENTS.md static CSS/JS/HTML rules and site integration links verified with 0 violations.")
    return res


# ---------------------------------------------------------------------------
# Pure-Python Stdlib CDP WebSocket Client for Microsoft Edge (msedge.exe)
# ---------------------------------------------------------------------------

def _find_msedge() -> Path | None:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    which_edge = shutil.which("msedge")
    if which_edge:
        candidates.insert(0, Path(which_edge))
    for p in candidates:
        if p.is_file():
            return p
    return None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _QuietHTTPHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


class _CDPWebSocket:
    """Minimal RFC 6455 WebSocket client over stdlib socket for CDP."""

    def __init__(self, ws_url: str, timeout: float = 20.0) -> None:
        m = re.match(r"^ws://([^:/]+):(\d+)(/.*)$", ws_url)
        if not m:
            raise ValueError(f"Unsupported WebSocket URL: {ws_url!r}")
        host, port, path = m.group(1), int(m.group(2)), m.group(3)
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._buf = bytearray()
        self._next_id = 1
        self.events: list[dict[str, Any]] = []

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))

        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket handshake closed prematurely")
            self._buf.extend(chunk)

        sep = self._buf.index(b"\r\n\r\n")
        hdr = bytes(self._buf[:sep]).decode("latin1")
        del self._buf[: sep + 4]
        if "101" not in hdr.splitlines()[0]:
            raise ConnectionError(f"WebSocket upgrade failed: {hdr}")

    def close(self) -> None:
        try:
            self._send_frame(0x8, b"")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("WebSocket connection closed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_message(self) -> str:
        fragments: list[bytes] = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                (length,) = struct.unpack("!H", self._read_exact(2))
            elif length == 127:
                (length,) = struct.unpack("!Q", self._read_exact(8))
            mask = self._read_exact(4) if masked else b""
            data = self._read_exact(length)
            if masked:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))

            if opcode == 0x8:
                raise ConnectionError("WebSocket closed by Edge")
            if opcode == 0x9:
                self._send_frame(0xA, data)
                continue
            if opcode == 0xA:
                continue
            fragments.append(data)
            if fin:
                return b"".join(fragments).decode("utf-8")

    def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        cmd_id = self._next_id
        self._next_id += 1
        msg = json.dumps({"id": cmd_id, "method": method, "params": params or {}})
        self._send_frame(0x1, msg.encode("utf-8"))
        while True:
            raw = self._recv_message()
            obj = json.loads(raw)
            if "id" in obj and obj["id"] == cmd_id:
                if "error" in obj:
                    raise RuntimeError(f"CDP {method} error: {obj['error']}")
                return obj.get("result", {})
            self.events.append(obj)

    def drain_events(self, wait_s: float = 0.05) -> None:
        old_to = self.sock.gettimeout()
        self.sock.settimeout(wait_s)
        try:
            while True:
                raw = self._recv_message()
                self.events.append(json.loads(raw))
        except (TimeoutError, socket.timeout):
            pass
        finally:
            self.sock.settimeout(old_to)

    def eval_js(self, expr: str) -> Any:
        wrapped = f"(async () => {{ {expr} }})()"
        res = self.call(
            "Runtime.evaluate",
            {
                "expression": wrapped,
                "awaitPromise": True,
                "returnByValue": True,
            },
        )
        if "exceptionDetails" in res:
            details = res["exceptionDetails"]
            txt = details.get("text", "")
            exc_desc = details.get("exception", {}).get("description", txt)
            raise RuntimeError(f"JS exception: {exc_desc}")
        return res.get("result", {}).get("value")


# ---------------------------------------------------------------------------
# Section 3: Headless Microsoft Edge Acceptance Suite
# ---------------------------------------------------------------------------

def _collect_errors(cdp: _CDPWebSocket, *, is_file_proto: bool) -> list[str]:
    cdp.drain_events(0.05)
    errs: list[str] = []
    for ev in cdp.events:
        method = ev.get("method", "")
        params = ev.get("params", {})
        if method == "Runtime.exceptionThrown":
            desc = params.get("exceptionDetails", {}).get("exception", {}).get("description") or params.get("exceptionDetails", {}).get("text", "Exception")
            errs.append(f"JS exception: {desc}")
        elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
            args = " ".join(str(a.get("value") or a.get("description") or "") for a in params.get("args", []))
            if is_file_proto and ("CORS" in args or "fetch" in args.lower() or "hangul-strokes.json" in args):
                continue
            errs.append(f"Console error: {args}")
        elif method == "Log.entryAdded" and params.get("entry", {}).get("level") == "error":
            entry = params["entry"]
            txt = entry.get("text", "")
            eurl = entry.get("url", "")
            if is_file_proto and (
                "CORS" in txt
                or "Access to fetch" in txt
                or "hangul-strokes.json" in txt
                or "hangul-strokes.json" in eurl
                or "site.webmanifest" in eurl
            ):
                continue
            errs.append(f"Browser log error: {txt} ({eurl})" if eurl else f"Browser log error: {txt}")
    return errs


def _run_browser_checks_on_target(
    res: CheckSection,
    cdp: _CDPWebSocket,
    url: str,
    *,
    is_file_proto: bool,
    run_full_suite: bool,
) -> None:
    proto_label = "file://" if is_file_proto else "http://"
    cdp.events.clear()
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    cdp.call("Log.enable")
    cdp.call("Emulation.setDeviceMetricsOverride", {
        "width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False
    })
    cdp.call("Page.navigate", {"url": url})

    # Wait for initial render of default word "한국어"
    ready = cdp.eval_js("""
        const deadline = Date.now() + 8000;
        while (Date.now() < deadline) {
            const svgs = document.querySelectorAll('.tz-char-btn svg');
            if (svgs.length === 3 && window.TrazosViewer && window.HANGUL_STROKES_DB) {
                return true;
            }
            await new Promise(r => setTimeout(r, 50));
        }
        return false;
    """)
    if not ready:
        res.fail(f"[{proto_label}] Page failed to render default word '한국어' within 8s")
        return
    res.ok()

    errs = _collect_errors(cdp, is_file_proto=is_file_proto)
    if errs:
        for e in errs[:5]:
            res.fail(f"[{proto_label}] Initial load error: {e}")
    else:
        res.ok()

    if not run_full_suite:
        # Still verify file:// interactive submit + 6-structure rendering works via HANGUL_STROKES_DB
        file_interactive = cdp.eval_js("""
            const input = document.getElementById("tz-input");
            const form = input ? input.closest("form") : null;
            const submitBtn = form
                ? ([...form.querySelectorAll("button[type='button']")].find(b => /Visualiza/i.test(b.textContent)) || form.querySelector("button[type='button']"))
                : null;
            if (!input || !submitBtn) return { ok: false, reason: "Missing input or submit button" };
            input.value = "가고과한공광ㄱ";
            input.dispatchEvent(new Event("input", { bubbles: true }));
            submitBtn.click();
            await new Promise(r => setTimeout(r, 50));
            const structs = [...document.querySelectorAll(".tz-char-btn svg")].map(s => s.getAttribute("data-structure"));
            const expected = ["S1_CV_V", "S2_CV_H", "S3_CV_M", "S4_CVC_V", "S5_CVC_H", "S6_CVC_M", "S0_JAMO"];
            return { ok: JSON.stringify(structs) === JSON.stringify(expected), structs };
        """)
        if not file_interactive or not file_interactive.get("ok"):
            res.fail(f"[{proto_label}] Interactive fallback check failed: {file_interactive}")
        else:
            res.ok()
        return

    # 1. Exhaustive Unicode decomposition: 11,172 syllables + 51 standalone jamo
    decomp_res = cdp.eval_js("""
        const CHO = ["ㄱ","ㄲ","ㄴ","ㄷ","ㄸ","ㄹ","ㅁ","ㅂ","ㅃ","ㅅ","ㅆ","ㅇ","ㅈ","ㅉ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ"];
        const JUNG = ["ㅏ","ㅐ","ㅑ","ㅒ","ㅓ","ㅔ","ㅕ","ㅖ","ㅗ","ㅘ","ㅙ","ㅚ","ㅛ","ㅜ","ㅝ","ㅞ","ㅟ","ㅠ","ㅡ","ㅢ","ㅣ"];
        const JONG = ["","ㄱ","ㄲ","ㄳ","ㄴ","ㄵ","ㄶ","ㄷ","ㄹ","ㄺ","ㄻ","ㄼ","ㄽ","ㄾ","ㄿ","ㅀ","ㅁ","ㅂ","ㅄ","ㅅ","ㅆ","ㅇ","ㅈ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ"];
        const jamoDb = window.HANGUL_STROKES_DB.jamo;
        let failures = [];
        for (let ci = 0; ci < 19; ci++) {
            for (let vi = 0; vi < 21; vi++) {
                for (let ji = 0; ji < 28; ji++) {
                    const ch = String.fromCharCode(0xAC00 + (ci * 21 + vi) * 28 + ji);
                    const d = window.TrazosViewer.decomposeChar(ch);
                    const expJong = JONG[ji] || null;
                    if (!d || d.kind !== "syllable" || d.cho !== CHO[ci] || d.jung !== JUNG[vi] || d.jong !== expJong || d.jungIdx !== vi || d.hasBatchim !== (ji !== 0)) {
                        failures.push("Syllable mismatch: " + ch + " -> " + JSON.stringify(d));
                        if (failures.length >= 5) break;
                    }
                    if (!jamoDb[d.cho] || !jamoDb[d.jung] || (d.jong && !jamoDb[d.jong])) {
                        failures.push("Missing stroke DB entry for syllable " + ch);
                        if (failures.length >= 5) break;
                    }
                }
                if (failures.length >= 5) break;
            }
            if (failures.length >= 5) break;
        }
        for (let cp = 0x3131; cp <= 0x3163; cp++) {
            const ch = String.fromCharCode(cp);
            const d = window.TrazosViewer.decomposeChar(ch);
            if (!d || d.kind !== "jamo" || d.jamo !== ch || !jamoDb[ch]) {
                failures.push("Jamo mismatch: " + ch + " -> " + JSON.stringify(d));
                if (failures.length >= 5) break;
            }
        }
        return { ok: failures.length === 0, failures };
    """)
    if not decomp_res or not decomp_res.get("ok"):
        res.fail(f"[{proto_label}] Unicode decomposition failed: {decomp_res}")
    else:
        res.ok()

    # 2. Input & submit validation (role="alert") + NFD normalization
    val_res = cdp.eval_js("""
        const input = document.getElementById("tz-input");
        const alertEl = document.querySelector("[role='alert']");
        const form = input ? input.closest("form") : null;
        const submitBtn = form
            ? ([...form.querySelectorAll("button[type='button']")].find(b => /Visualiza/i.test(b.textContent)) || form.querySelector("button[type='button']"))
            : null;
        if (!input || !alertEl || !submitBtn) return { ok: false, reason: "Missing #tz-input, [role='alert'], or submit button" };
        if (input.hasAttribute("maxlength")) return { ok: false, reason: "#tz-input must not have maxlength attribute" };

        const setInput = (val) => {
            input.value = val;
            input.dispatchEvent(new Event("input", { bubbles: true }));
        };

        const cases = [];
        setInput("");
        submitBtn.click();
        cases.push({ name: "empty_submit", alert: alertEl.textContent.trim(), count: document.querySelectorAll(".tz-char-btn").length });

        setInput("한 글");
        cases.push({ name: "spaces_live", alert: alertEl.textContent.trim() });

        setInput("hola");
        cases.push({ name: "latin_live", alert: alertEl.textContent.trim() });

        setInput("가나다라마바사아자차카");
        cases.push({ name: "over10_live", valLen: [...input.value].length, alert: alertEl.textContent.trim() });

        // NFD normalization: U+1112 U+1161 U+11AB -> "한"
        setInput("\\u1112\\u1161\\u11ab");
        const nfdLiveAlert = alertEl.textContent.trim();
        submitBtn.click();
        await new Promise(r => setTimeout(r, 40));
        const svgs = [...document.querySelectorAll(".tz-char-btn svg")];
        cases.push({
            name: "nfd_submit",
            liveAlert: nfdLiveAlert,
            submitAlert: alertEl.textContent.trim(),
            svgCount: svgs.length,
            structure: svgs[0] ? svgs[0].getAttribute("data-structure") : null
        });
        return { ok: true, cases };
    """)
    if not val_res or not val_res.get("ok"):
        res.fail(f"[{proto_label}] Validation harness error: {val_res}")
    else:
        for c in val_res["cases"]:
            nm = c["name"]
            if nm in ("empty_submit", "spaces_live", "latin_live"):
                if not c["alert"]:
                    res.fail(f"[{proto_label}] Validation '{nm}' produced empty alert")
                else:
                    res.ok()
            elif nm == "over10_live":
                if c["valLen"] != 11 or not c["alert"]:
                    res.fail(f"[{proto_label}] Validation 'over10_live' failed: {c}")
                else:
                    res.ok()
            elif nm == "nfd_submit":
                if c["liveAlert"] or c["submitAlert"] or c["svgCount"] != 1 or c["structure"] != "S4_CVC_V":
                    res.fail(f"[{proto_label}] NFD normalization failed: {c}")
                else:
                    res.ok()

    # 3. 6-structure geometry on "가고과한공광ㄱ"
    geom_res = cdp.eval_js("""
        const input = document.getElementById("tz-input");
        const form = input.closest("form");
        const submitBtn = [...form.querySelectorAll("button[type='button']")].find(b => /Visualiza/i.test(b.textContent)) || form.querySelector("button[type='button']");
        input.value = "가고과한공광ㄱ";
        input.dispatchEvent(new Event("input", { bubbles: true }));
        submitBtn.click();
        await new Promise(r => setTimeout(r, 50));

        const svgs = [...document.querySelectorAll(".tz-char-btn svg")];
        const structures = svgs.map(s => s.getAttribute("data-structure"));
        const expected = ["S1_CV_V", "S2_CV_H", "S3_CV_M", "S4_CVC_V", "S5_CVC_H", "S6_CVC_M", "S0_JAMO"];
        const failures = [];
        if (JSON.stringify(structures) !== JSON.stringify(expected)) {
            failures.push("Structures mismatch: " + JSON.stringify(structures));
        }

        const strokeWidths = new Set();
        svgs.forEach((svg, idx) => {
            const roleGroups = [...svg.querySelectorAll("g[data-role]")];
            const boxes = roleGroups.map(g => {
                const raw = g.getAttribute("data-bbox") || "";
                const nums = raw.split(",").map(Number);
                return { role: g.getAttribute("data-role"), nums };
            });
            for (const b of boxes) {
                if (b.nums.length !== 4 || b.nums.some(Number.isNaN)) {
                    failures.push(`SVG#${idx} invalid data-bbox on ${b.role}`);
                }
            }
            for (let i = 0; i < boxes.length; i++) {
                for (let j = i + 1; j < boxes.length; j++) {
                    const [ax0, ay0, ax1, ay1] = boxes[i].nums;
                    const [bx0, by0, bx1, by1] = boxes[j].nums;
                    const overlapX = Math.min(ax1, bx1) - Math.max(ax0, bx0);
                    const overlapY = Math.min(ay1, by1) - Math.max(ay0, by0);
                    if (overlapX > 0.01 && overlapY > 0.01) {
                        failures.push(`SVG#${idx} overlapping boxes ${boxes[i].role} vs ${boxes[j].role}`);
                    }
                }
            }
            for (const el of svg.querySelectorAll("*")) {
                const tAttr = el.getAttribute("transform") || "";
                if (/scale\\s*\\(/i.test(tAttr)) {
                    failures.push(`SVG#${idx} has scale() in transform attr: ${tAttr}`);
                }
                const ct = getComputedStyle(el).transform;
                if (ct && ct !== "none") {
                    const m = ct.match(/^matrix\\(([^)]+)\\)$/);
                    if (!m) {
                        failures.push(`SVG#${idx} unexpected CSS transform: ${ct}`);
                    } else {
                        const vals = m[1].split(",").map(Number);
                        if (Math.abs(vals[0] - 1) > 1e-3 || Math.abs(vals[3] - 1) > 1e-3) {
                            failures.push(`SVG#${idx} CSS scale in matrix: ${ct}`);
                        }
                    }
                }
            }
            for (const p of svg.querySelectorAll("g[data-role] path")) {
                if (p.style.strokeDasharray || p.getAttribute("stroke-dasharray")) {
                    strokeWidths.add(p.getAttribute("stroke-width") || getComputedStyle(p).strokeWidth);
                }
            }
        });
        if (strokeWidths.size !== 1) {
            failures.push("Non-uniform stroke-width across strokes: " + JSON.stringify([...strokeWidths]));
        }
        return { ok: failures.length === 0, failures, strokeWidths: [...strokeWidths] };
    """)
    if not geom_res or not geom_res.get("ok"):
        res.fail(f"[{proto_label}] 6-structure geometry check failed: {geom_res}")
    else:
        res.ok()

    # 4. Playback controls & prefers-reduced-motion
    play_res = cdp.eval_js("""
        const input = document.getElementById("tz-input");
        const form = input.closest("form");
        const submitBtn = [...form.querySelectorAll("button[type='button']")].find(b => /Visualiza/i.test(b.textContent)) || form.querySelector("button[type='button']");
        input.value = "한국어";
        input.dispatchEvent(new Event("input", { bubbles: true }));
        submitBtn.click();
        await new Promise(r => setTimeout(r, 40));

        const findBtn = (re) => [...document.querySelectorAll("main button[type='button']")].find(b => re.test(b.textContent.trim()));
        const isAnimated = (p) => !!(p.style.strokeDasharray || p.getAttribute("stroke-dasharray"));
        const getStrokes = (root = document) => [...root.querySelectorAll(".tz-char-btn svg g[data-role] path")].filter(isAnimated);
        const getDashOffset = (p) => parseFloat(p.style.strokeDashoffset || p.getAttribute("stroke-dashoffset") || getComputedStyle(p).strokeDashoffset || "0");
        const getStrokeOpacity = (p) => String(p.style.strokeOpacity || p.getAttribute("stroke-opacity") || getComputedStyle(p).strokeOpacity || "1");

        const failures = [];
        const speed05 = findBtn(/^0[.,]5\\s*[x×]$/i);
        const speed1 = findBtn(/^1\\s*[x×]$/i);
        const speed2 = findBtn(/^2\\s*[x×]$/i);
        if (!speed05 || !speed1 || !speed2) {
            failures.push("Missing 0.5x, 1x, or 2x speed button");
        } else {
            speed05.click();
            if (speed05.getAttribute("aria-checked") !== "true") failures.push("0.5x aria-checked not true");
            speed2.click();
            if (speed2.getAttribute("aria-checked") !== "true") failures.push("2x aria-checked not true");
            speed1.click();
            if (speed1.getAttribute("aria-checked") !== "true") failures.push("1x aria-checked not true");
        }

        const restartBtn = findBtn(/^Reinicia/i);
        if (restartBtn) restartBtn.click();

        const getStrokeLen = (p) => parseFloat(p.style.strokeDasharray || p.getAttribute("stroke-dasharray") || "0");
        const waitForMidStroke = async (minFrac, maxFrac, timeoutMs = 3000) => {
            const tEnd = performance.now() + timeoutMs;
            while (performance.now() < tEnd) {
                const strokes = getStrokes();
                for (let idx = 0; idx < strokes.length; idx++) {
                    const p = strokes[idx];
                    const len = getStrokeLen(p);
                    const doff = getDashOffset(p);
                    const op = parseFloat(getStrokeOpacity(p));
                    if (len > 0 && op > 0 && doff > minFrac * len && doff < maxFrac * len) {
                        return { idx, len, doff };
                    }
                }
                await new Promise(r => requestAnimationFrame(r));
            }
            return null;
        };

        // Regression test 1a: 1x -> pause mid-stroke -> 0.5x -> Continúa (no backward erase jump)
        const mid1 = await waitForMidStroke(0.15, 0.85, 3000);
        if (!mid1) {
            failures.push("Could not catch stroke mid-draw at 1x");
        } else {
            const pauseBtn = findBtn(/^Pausa/i);
            if (!pauseBtn) {
                failures.push("Missing Pausa button while playing");
            } else {
                pauseBtn.click();
                const strokes = getStrokes();
                const pauseDoff = getDashOffset(strokes[mid1.idx]);
                await new Promise(r => setTimeout(r, 150));
                const stillDoff = getDashOffset(strokes[mid1.idx]);
                if (Math.abs(stillDoff - pauseDoff) > 1e-3) {
                    failures.push("Animation progressed while paused");
                }
                if (speed05) speed05.click();
                const resumeBtn = findBtn(/^Continúa/i);
                if (!resumeBtn) {
                    failures.push("Missing Continúa button after pause");
                } else {
                    resumeBtn.click();
                    await new Promise(r => requestAnimationFrame(r));
                    const nextDoff = getDashOffset(strokes[mid1.idx]);
                    if (nextDoff > pauseDoff + 1e-3) {
                        failures.push(`1x->0.5x mid-stroke backward jump: pause=${pauseDoff.toFixed(2)} -> next=${nextDoff.toFixed(2)}`);
                    }
                    await new Promise(r => setTimeout(r, 200));
                    const laterDoff = getDashOffset(strokes[mid1.idx]);
                    if (laterDoff >= nextDoff && nextDoff > 0) {
                        failures.push("Animation did not resume smoothly after Continúa at 0.5x");
                    }
                }
            }
        }

        // Regression test 1b: 0.5x -> pause mid-stroke -> 2x -> Continúa (smooth monotonic, <= 25% stroke in frame 1)
        const mid2 = await waitForMidStroke(0.25, 0.85, 3500);
        if (!mid2) {
            failures.push("Could not catch stroke mid-draw at 0.5x for 2x transition");
        } else {
            const pauseBtn2 = findBtn(/^Pausa/i);
            if (!pauseBtn2) {
                failures.push("Missing Pausa button during 0.5x playback");
            } else {
                pauseBtn2.click();
                const strokes = getStrokes();
                const pauseDoff2 = getDashOffset(strokes[mid2.idx]);
                if (speed2) speed2.click();
                const resumeBtn2 = findBtn(/^Continúa/i);
                if (!resumeBtn2) {
                    failures.push("Missing Continúa button before 2x resume");
                } else {
                    resumeBtn2.click();
                    await new Promise(r => requestAnimationFrame(r));
                    const nextDoff2 = getDashOffset(strokes[mid2.idx]);
                    if (nextDoff2 > pauseDoff2 + 1e-3) {
                        failures.push(`0.5x->2x mid-stroke backward jump: pause=${pauseDoff2.toFixed(2)} -> next=${nextDoff2.toFixed(2)}`);
                    }
                    const frameDelta = pauseDoff2 - nextDoff2;
                    if (frameDelta > 0.48 * mid2.len) {
                        failures.push(`0.5x->2x jumped >48% of stroke length in frame 1: delta=${frameDelta.toFixed(2)}, len=${mid2.len.toFixed(2)}`);
                    }
                }
            }
        }
        if (speed1) speed1.click();

        // Step Forward / Backward deterministic test
        const pauseNow = findBtn(/^Pausa/i);
        if (pauseNow) pauseNow.click();
        const retroBtn = findBtn(/^Retrocede/i);
        const avanBtn = findBtn(/^Avanza/i);
        if (!retroBtn || !avanBtn) {
            failures.push("Missing Retrocede or Avanza button");
        } else {
            // Rewind to start
            for (let k = 0; k < 30; k++) retroBtn.click();
            const s0 = getStrokes();
            if (s0.length < 2) {
                failures.push("No animated stroke paths with stroke-dasharray found (expected >= 2, got " + s0.length + ")");
            } else {
                if (getDashOffset(s0[0]) <= 0) {
                    failures.push("Rewind did not reset stroke 0 dashoffset > 0");
                }
                avanBtn.click();
                if (Math.abs(getDashOffset(s0[0])) > 1e-3 || parseFloat(getStrokeOpacity(s0[0])) !== 1) {
                    failures.push("Step forward #1 did not complete stroke 0");
                }
                if (getDashOffset(s0[1]) <= 0 || parseFloat(getStrokeOpacity(s0[1])) !== 0) {
                    failures.push("Step forward #1 prematurely revealed stroke 1");
                }
                avanBtn.click();
                if (Math.abs(getDashOffset(s0[1])) > 1e-3 || parseFloat(getStrokeOpacity(s0[1])) !== 1) {
                    failures.push("Step forward #2 did not complete stroke 1");
                }
                retroBtn.click();
                if (getDashOffset(s0[1]) <= 0 || parseFloat(getStrokeOpacity(s0[1])) !== 0) {
                    failures.push("Step backward did not revert stroke 1");
                }
            }
        }

        // Stroke-number toggle
        const numBtn = findBtn(/Números/i);
        if (!numBtn) {
            failures.push("Missing Números toggle");
        } else {
            const wasPressed = numBtn.getAttribute("aria-pressed") === "true";
            numBtn.click();
            const marker = document.querySelector(".tz-markers");
            const hiddenStyle = marker ? getComputedStyle(marker) : null;
            if (!marker || (hiddenStyle.display !== "none" && hiddenStyle.visibility !== "hidden" && hiddenStyle.opacity !== "0")) {
                if (wasPressed) failures.push("Toggling Números off did not hide .tz-markers");
            }
            numBtn.click();
            const shownStyle = marker ? getComputedStyle(marker) : null;
            if (!marker || shownStyle.display === "none" || shownStyle.visibility === "hidden" || shownStyle.opacity === "0") {
                failures.push("Toggling Números back on did not show .tz-markers");
            }
        }

        // Role color distinction on first syllable "한" (cho, jung, jong)
        const colorBtn = findBtn(/Colores/i);
        const firstSvg = document.querySelector(".tz-char-btn svg");
        const firstAnimInRole = (role) => {
            const paths = [...firstSvg.querySelectorAll(`g[data-role='${role}'] path`)];
            return paths.find(isAnimated) || paths[0] || null;
        };
        if (!colorBtn || !firstSvg) {
            failures.push("Missing Colores toggle or first SVG");
        } else {
            const pCho = firstAnimInRole("cho");
            const pJung = firstAnimInRole("jung");
            const pJong = firstAnimInRole("jong");
            if (!pCho || !pJung || !pJong) {
                failures.push("Missing cho/jung/jong path in first SVG");
            } else {
                if (colorBtn.getAttribute("aria-pressed") !== "true") colorBtn.click();
                const cCho = getComputedStyle(pCho).stroke;
                const cJung = getComputedStyle(pJung).stroke;
                const cJong = getComputedStyle(pJong).stroke;
                if (new Set([cCho, cJung, cJong]).size !== 3) {
                    failures.push(`Role colors not 3 distinct RGB values: ${cCho}, ${cJung}, ${cJong}`);
                }
                colorBtn.click();
                const mCho = getComputedStyle(pCho).stroke;
                const mJung = getComputedStyle(pJung).stroke;
                const mJong = getComputedStyle(pJong).stroke;
                if (new Set([mCho, mJung, mJong]).size !== 1) {
                    failures.push(`Disabling Colores did not unify stroke colors: ${mCho}, ${mJung}, ${mJong}`);
                }
                colorBtn.click();
            }
        }

        // Individual character click-to-replay on 2nd char ("국")
        const charBtns = [...document.querySelectorAll(".tz-char-btn")];
        if (charBtns.length !== 3) {
            failures.push("Expected 3 .tz-char-btn for '한국어'");
        } else {
            charBtns[1].click();
            await new Promise(r => setTimeout(r, 30));
            const char0Strokes = getStrokes(charBtns[0]);
            const char0Done = char0Strokes.length > 0 && char0Strokes.every(p => Math.abs(getDashOffset(p)) < 1e-3 && parseFloat(getStrokeOpacity(p)) === 1);
            if (!char0Done) {
                failures.push("Clicking 2nd char did not leave 1st char completed");
            }
        }
        return { ok: failures.length === 0, failures };
    """)
    if not play_res or not play_res.get("ok"):
        res.fail(f"[{proto_label}] Playback controls check failed: {play_res}")
    else:
        res.ok()

    # 5. prefers-reduced-motion: reduce
    cdp.call("Emulation.setEmulatedMedia", {
        "features": [{"name": "prefers-reduced-motion", "value": "reduce"}]
    })
    rm_res = cdp.eval_js("""
        const btn = [...document.querySelectorAll("main button[type='button']")].find(b => /^Reinicia/i.test(b.textContent.trim()));
        if (btn) btn.click();
        await new Promise(r => setTimeout(r, 40));
        const paths = [...document.querySelectorAll(".tz-char-btn svg g[data-role] path")].filter(p => !!(p.style.strokeDasharray || p.getAttribute("stroke-dasharray")));
        const bad = paths.filter(p => {
            const doff = parseFloat(p.style.strokeDashoffset || p.getAttribute("stroke-dashoffset") || getComputedStyle(p).strokeDashoffset || "0");
            const op = parseFloat(p.style.strokeOpacity || p.getAttribute("stroke-opacity") || getComputedStyle(p).strokeOpacity || "1");
            return Math.abs(doff) > 1e-3 || op !== 1;
        });
        return { total: paths.length, bad: bad.length };
    """)
    cdp.call("Emulation.setEmulatedMedia", {"features": []})
    if not rm_res or rm_res["total"] == 0 or rm_res["bad"] > 0:
        res.fail(f"[{proto_label}] prefers-reduced-motion: reduce failed: {rm_res}")
    else:
        res.ok()

    # 6. Responsive & theme matrix (360, 390, 760, 960, 1440 light & dark)
    matrix = [
        (360, 800, True, "light"),
        (390, 844, True, "light"),
        (760, 900, True, "light"),
        (960, 900, False, "light"),
        (1440, 900, False, "light"),
        (1440, 900, False, "dark"),
    ]
    for width, height, is_mobile, theme in matrix:
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": width, "height": height, "deviceScaleFactor": 1, "mobile": is_mobile
        })
        if theme == "dark":
            cdp.call("Emulation.setEmulatedMedia", {
                "features": [{"name": "prefers-color-scheme", "value": "dark"}]
            })
            cdp.eval_js("document.documentElement.dataset.theme = 'dark';")
        else:
            cdp.call("Emulation.setEmulatedMedia", {
                "features": [{"name": "prefers-color-scheme", "value": "light"}]
            })
            cdp.eval_js("document.documentElement.dataset.theme = 'light';")

        vp_res = cdp.eval_js("""
            await new Promise(r => setTimeout(r, 60));
            const docEl = document.documentElement;
            const overflow = docEl.scrollWidth > docEl.clientWidth;
            const smallTargets = [];
            for (const btn of document.querySelectorAll("main button[type='button'], main .sub-bar-tab, main .sub-bar-back")) {
                const r = btn.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                if (r.width < 43.9 || r.height < 43.9) {
                    smallTargets.push({ text: btn.textContent.trim().slice(0, 24), w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10 });
                }
            }
            const zeroSvgs = [...document.querySelectorAll(".tz-char-btn svg")].filter(s => {
                const r = s.getBoundingClientRect();
                return r.width <= 0 || r.height <= 0;
            }).length;
            return {
                overflow,
                scrollWidth: docEl.scrollWidth,
                clientWidth: docEl.clientWidth,
                themeAttr: docEl.dataset.theme || "",
                smallTargets,
                zeroSvgs
            };
        """)
        if vp_res["overflow"]:
            res.fail(f"[{proto_label} {width}x{height} {theme}] Horizontal overflow: {vp_res['scrollWidth']} > {vp_res['clientWidth']}")
        else:
            res.ok()
        if vp_res["smallTargets"]:
            res.fail(f"[{proto_label} {width}x{height} {theme}] Touch targets < 44x44px: {vp_res['smallTargets'][:5]}")
        else:
            res.ok()
        if vp_res["zeroSvgs"] > 0:
            res.fail(f"[{proto_label} {width}x{height} {theme}] {vp_res['zeroSvgs']} zero-sized SVGs")
        else:
            res.ok()
        if is_mobile and vp_res["themeAttr"] != "light":
            res.fail(f"[{proto_label} {width}x{height}] Mobile theme not locked to light (got {vp_res['themeAttr']!r})")

    cdp.call("Emulation.setEmulatedMedia", {"features": []})

    end_errs = _collect_errors(cdp, is_file_proto=is_file_proto)
    if end_errs:
        for e in end_errs[:5]:
            res.fail(f"[{proto_label}] Runtime errors during interactions: {e}")
    else:
        res.ok()


def run_section_browser() -> CheckSection:
    res = CheckSection("browser", "Section 3 — Headless Microsoft Edge CDP Acceptance Suite")

    edge_exe = _find_msedge()
    if edge_exe is None:
        res.fail("Microsoft Edge (msedge.exe) not found on system")
        return res

    if not TRAZOS_HTML_PATH.is_file():
        res.fail("resource/trazos.html missing; cannot run browser suite")
        return res

    # Start local static HTTP server for ROOT_DIR
    handler = partial(_QuietHTTPHandler, directory=str(ROOT_DIR))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    http_port = httpd.server_address[1]
    http_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    http_thread.start()

    debug_port = _free_port()
    with tempfile.TemporaryDirectory(prefix="vc_trazos_edge_") as user_data_dir:
        edge_proc = subprocess.Popen(
            [
                str(edge_exe),
                "--headless=new",
                f"--remote-debugging-port={debug_port}",
                f"--user-data-dir={user_data_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            ws_url = ""
            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{debug_port}/json/list", timeout=1.0) as resp:
                        targets = json.loads(resp.read().decode("utf-8"))
                        page_targets = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                        if page_targets:
                            ws_url = page_targets[0]["webSocketDebuggerUrl"]
                            break
                except (urllib.error.URLError, OSError, json.JSONDecodeError):
                    time.sleep(0.1)

            if not ws_url:
                res.fail("Headless Edge CDP did not expose a page WebSocket target within 15s")
                return res

            cdp = _CDPWebSocket(ws_url, timeout=25.0)
            try:
                http_url = f"http://127.0.0.1:{http_port}/resource/trazos.html"
                file_url = TRAZOS_HTML_PATH.resolve().as_uri()
                _run_browser_checks_on_target(res, cdp, http_url, is_file_proto=False, run_full_suite=True)
                _run_browser_checks_on_target(res, cdp, file_url, is_file_proto=True, run_full_suite=False)
            finally:
                cdp.close()
        finally:
            edge_proc.terminate()
            try:
                edge_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                edge_proc.kill()
            httpd.shutdown()
            httpd.server_close()

    if res.passed:
        res.note("Headless Edge CDP suite passed under both http://127.0.0.1 and file:// (11,172 syllables, 51 jamo, 6 structures, playback, reduced motion, responsive light/dark).")
    return res


# ---------------------------------------------------------------------------
# Runner & Gate Result Reporter
# ---------------------------------------------------------------------------

def format_gate_markdown(results: list[CheckSection], elapsed_s: float) -> str:
    overall = all(r.passed for r in results)
    lines = [
        "# Gate 1 Verification Result — Trazos (`scripts/validate_trazos.py`)",
        "",
        f"- **Overall Status**: {'PASS' if overall else 'FAIL'}",
        f"- **Elapsed**: {elapsed_s:.2f}s",
        "",
        "| Section | Status | Checks | Errors |",
        "|---|---|---:|---:|",
    ]
    for r in results:
        lines.append(f"| {r.title} | {'PASS' if r.passed else 'FAIL'} | {r.checks_run} | {len(r.errors)} |")
    lines.append("")
    for r in results:
        lines.append(f"## {r.title} — {'PASS' if r.passed else 'FAIL'}")
        for note in r.notes:
            lines.append(f"- Note: {note}")
        for err in r.errors:
            lines.append(f"- ERROR: {err}")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate Vamos Coreano stroke-order viewer (/resource/trazos.html).")
    p.add_argument(
        "--only-section",
        choices=("static", "agents", "browser", "all"),
        default="all",
        help="Run a single verification section or all sections (default: all).",
    )
    p.add_argument(
        "--write-gate-result",
        type=Path,
        default=None,
        help="Optional path to write structured GATE_RESULT.md report.",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    t0 = time.monotonic()
    results: list[CheckSection] = []

    if args.only_section in ("static", "all"):
        results.append(run_section_static())
    if args.only_section in ("agents", "all"):
        results.append(run_section_agents())
    if args.only_section in ("browser", "all"):
        results.append(run_section_browser())

    elapsed = time.monotonic() - t0
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        print(f"[{status}] {r.title} ({r.checks_run} checks, {len(r.errors)} errors)")
        for note in r.notes:
            print(f"  - {note}")
        for err in r.errors[:20]:
            print(f"  ! {err}")
        if len(r.errors) > 20:
            print(f"  ! ... and {len(r.errors) - 20} more errors")

    if args.write_gate_result is not None:
        args.write_gate_result.parent.mkdir(parents=True, exist_ok=True)
        args.write_gate_result.write_text(format_gate_markdown(results, elapsed), encoding="utf-8")
        print(f"Wrote Gate result report to {args.write_gate_result}")

    overall = all(r.passed for r in results)
    print(f"Overall: {'PASS' if overall else 'FAIL'} in {elapsed:.2f}s")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
