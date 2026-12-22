"""HTML & inline vector SVG template engine for Vamos Coreano printable PDF workbooks."""

from __future__ import annotations

import html
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Final, Literal, NotRequired, TypedDict

from .qr_utils import render_qr_svg

ROOT_DIR: Final[Path] = Path(__file__).resolve().parents[3]
CORE_DIR: Final[Path] = Path(__file__).resolve().parent
BASE_CSS_PATH: Final[Path] = CORE_DIR / "base.css"
WORDMARK_SVG_PATH: Final[Path] = ROOT_DIR / "assets" / "logo" / "svg" / "vamoscoreano-wordmark-light.svg"
LOCKUP_SVG_PATH: Final[Path] = ROOT_DIR / "assets" / "logo" / "svg" / "vamoscoreano-lockup-light.svg"

GOOGLE_FONTS_URL: Final[str] = (
    "https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700;800"
    "&family=Gowun+Batang:wght@400;700&display=swap"
)
PRETENDARD_CSS_URL: Final[str] = (
    "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css"
)
FOOTER_RESOURCE_URL: Final[str] = "https://vamoscoreano.link/resource.html"

_HANGUL_RUN_RE: Final[re.Pattern[str]] = re.compile(r"[\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F]+")

GridType = Literal["grid-single", "grid-cv-v", "grid-cv-h", "grid-cvc"]


class HeaderMeta(TypedDict):
    series_label: str
    part_label: str
    unit_label: str
    page_num: int
    total_pages: int


class PracticeCellSpec(TypedDict):
    kind: Literal["svg", "trace-dark", "trace-light", "blank"]
    text: str
    svg_html: str
    grid_type: NotRequired[GridType]


class PracticeRowSpec(TypedDict):
    label: str
    grid_type: GridType
    cells: list[PracticeCellSpec]


class PayoffItemSpec(TypedDict):
    kr: str
    es: str
    trace_cells: int
    blank_cells: int


class CoverConfig(TypedDict):
    eyebrow: str
    title: str
    subtitle_ko: str
    goal: str
    badge: str
    footer_note: str
    site_url: str


class IntroLicenseConfig(TypedDict):
    steps: list[dict[str, str]]
    license_quote: str
    golden_rule_title: str
    golden_rule_body: str
    roadmap_rows: list[dict[str, str]]


class HangulPracticeConfig(TypedDict):
    mode: Literal["jamo", "cv_matrix", "cv_drill"]
    char: NotRequired[str]
    char_type: NotRequired[Literal["vowel", "consonant"]]
    name_label: NotRequired[str]
    stroke_svg: NotRequired[str]
    es_approx: NotRequired[str]
    es_hint: NotRequired[str]
    trap_label: NotRequired[str]
    trap_text: NotRequired[str]
    qr_url: str
    qr_label: str
    rows: list[PracticeRowSpec]
    payoff_title: NotRequired[str]
    payoff_note: NotRequired[str]
    payoff_items: NotRequired[list[PayoffItemSpec]]
    matrix_consonants: NotRequired[list[str]]
    matrix_vowels: NotRequired[list[str]]
    matrix_cells: NotRequired[list[list[str]]]
    drill_title: NotRequired[str]
    drill_desc: NotRequired[str]
    mini_check_items: NotRequired[list[dict[str, str]]]


class VocabItemSpec(TypedDict):
    num: int
    kr: str
    es: str
    pron: NotRequired[str]


class VocabPracticeConfig(TypedDict):
    intro_title: str
    intro_desc: str
    items: list[VocabItemSpec]
    challenge_title: str
    challenge_prompt: str
    qr_url: str
    qr_label: str


class CheatsheetConfig(TypedDict):
    title: str
    subtitle: str
    vowels_vertical: list[dict[str, str]]
    vowels_horizontal: list[dict[str, str]]
    consonant_groups: list[dict[str, Any]]
    cv_rules: list[dict[str, str]]
    qr_url: str
    qr_label: str


class MissionCompleteConfig(TypedDict):
    kicker: str
    title: str
    subtitle: str
    stamp_label: str
    sns_handle: str
    sns_prompt: str
    qr_cards: list[dict[str, str]]


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _mark_ko(text: Any) -> str:
    """Escape text safely and wrap contiguous Hangul segments in <span lang="ko">."""
    escaped = _esc(text)
    return _HANGUL_RUN_RE.sub(lambda m: f'<span lang="ko">{m.group(0)}</span>', escaped)


@lru_cache(maxsize=1)
def _load_base_css() -> str:
    return BASE_CSS_PATH.read_text(encoding="utf-8")


@lru_cache(maxsize=4)
def _load_inline_svg(svg_path: Path, css_class: str, id_suffix: str = "") -> str:
    raw = svg_path.read_text(encoding="utf-8").strip()
    raw = re.sub(r"^<\?xml[^>]*\?>\s*", "", raw)
    # Strip fixed pixel width/height attributes so CSS physical mm sizing governs cleanly while viewBox preserves aspect ratio.
    raw = re.sub(r'\s+(?:width|height)="[^"]*"', "", raw, count=2)
    raw = raw.replace("<svg ", f'<svg class="{_esc(css_class)}" ', 1)
    if id_suffix:
        raw = raw.replace('id="vc-mark-bg"', f'id="vc-mark-bg-{id_suffix}"')
        raw = raw.replace("url(#vc-mark-bg)", f"url(#vc-mark-bg-{id_suffix})")
    return raw


def render_stroke_svg(jamo_entry: dict[str, Any], size_mm: float = 12.5) -> str:
    """Render a 100x100 viewBox stroke-order guide SVG for a single Jamo."""
    char = str(jamo_entry.get("char", ""))
    strokes = sorted(jamo_entry.get("strokes", []), key=lambda s: int(s.get("order", 0)))

    paths_html: list[str] = []
    markers_html: list[str] = []

    for idx, st in enumerate(strokes, start=1):
        order = int(st.get("order", idx))
        d = _esc(st.get("d", ""))
        sx, sy = st.get("start", [50, 50])
        bx, by = st.get("badge", [sx, sy])
        arrow = st.get("arrow", {})
        ax = arrow.get("x", st.get("end", [sx, sy])[0])
        ay = arrow.get("y", st.get("end", [sx, sy])[1])
        angle = arrow.get("angle", 0)

        paths_html.append(
            f'<path d="{d}" stroke="#0F172A" stroke-width="5.5" '
            f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        )
        markers_html.append(
            f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="3.0" fill="#2563EB"/>'
            f'<polygon points="5,0 -4,-3.5 -4,3.5" fill="#2563EB" '
            f'transform="translate({ax:.2f},{ay:.2f}) rotate({angle:.2f})"/>'
            f'<circle cx="{bx:.2f}" cy="{by:.2f}" r="6.0" fill="#2563EB"/>'
            f'<text x="{bx:.2f}" y="{by:.2f}" text-anchor="middle" '
            f'dominant-baseline="central" fill="#FFFFFF" '
            f'font-family="Pretendard, sans-serif" font-size="7.5" font-weight="800">{order}</text>'
        )

    return (
        f'<svg class="stroke-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 100 100" width="{size_mm}mm" height="{size_mm}mm" '
        f'role="img" aria-label="Orden de trazos para {_esc(char)}">'
        f'<g class="stroke-paths">{"".join(paths_html)}</g>'
        f'<g class="stroke-markers">{"".join(markers_html)}</g>'
        f"</svg>"
    )


_SVG_TOKEN_RE: Final[re.Pattern[str]] = re.compile(
    r"[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"
)


def _transform_svg_path_d(
    d: str, tx: float, ty: float, sx: float, sy: float
) -> str:
    """Pre-transform absolute SVG path commands (M, L, H, V, Q, C, S, T, A, Z) into 0..100 viewBox space."""
    tokens = _SVG_TOKEN_RE.findall(d)
    out: list[str] = []
    i = 0
    cmd = ""
    while i < len(tokens):
        tk = tokens[i]
        if tk.isalpha():
            cmd = tk
            i += 1
            if cmd in ("Z", "z"):
                out.append("Z")
                continue
        if not cmd or cmd.islower():
            raise ValueError(f"Unsupported SVG path command {cmd!r} in {d!r}")

        if cmd in ("M", "L", "T"):
            x = tx + sx * float(tokens[i])
            y = ty + sy * float(tokens[i + 1])
            out.append(f"{cmd} {x:.2f} {y:.2f}")
            i += 2
            if cmd == "M":
                cmd = "L"
        elif cmd == "H":
            x = tx + sx * float(tokens[i])
            out.append(f"H {x:.2f}")
            i += 1
        elif cmd == "V":
            y = ty + sy * float(tokens[i])
            out.append(f"V {y:.2f}")
            i += 1
        elif cmd in ("Q", "S"):
            c1x = tx + sx * float(tokens[i])
            c1y = ty + sy * float(tokens[i + 1])
            x = tx + sx * float(tokens[i + 2])
            y = ty + sy * float(tokens[i + 3])
            out.append(f"{cmd} {c1x:.2f} {c1y:.2f} {x:.2f} {y:.2f}")
            i += 4
        elif cmd == "C":
            c1x = tx + sx * float(tokens[i])
            c1y = ty + sy * float(tokens[i + 1])
            c2x = tx + sx * float(tokens[i + 2])
            c2y = ty + sy * float(tokens[i + 3])
            x = tx + sx * float(tokens[i + 4])
            y = ty + sy * float(tokens[i + 5])
            out.append(
                f"C {c1x:.2f} {c1y:.2f} {c2x:.2f} {c2y:.2f} {x:.2f} {y:.2f}"
            )
            i += 6
        elif cmd == "A":
            rx = sx * float(tokens[i])
            ry = sy * float(tokens[i + 1])
            x_rot = float(tokens[i + 2])
            large_arc = int(float(tokens[i + 3]))
            sweep = int(float(tokens[i + 4]))
            x = tx + sx * float(tokens[i + 5])
            y = ty + sy * float(tokens[i + 6])
            rot_str = "0" if abs(x_rot) < 1e-9 else f"{x_rot:g}"
            out.append(
                f"A {rx:.2f} {ry:.2f} {rot_str} {large_arc} {sweep} {x:.2f} {y:.2f}"
            )
            i += 7
        else:
            raise ValueError(f"Unsupported SVG path command {cmd!r} in {d!r}")

    return " ".join(out)


def render_cv_stroke_svg(
    consonant_entry: dict[str, Any],
    vowel_entry: dict[str, Any],
    layout: Literal["vertical", "horizontal"],
    size_mm: float = 14.0,
) -> str:
    """Compose a deterministic 100x100 dual-Jamo CV stroke-order SVG from consonant & vowel entries."""
    if layout == "vertical":
        tx_c, ty_c, sx_c, sy_c = 4.0, 12.0, 0.46, 0.76
        tx_v, ty_v, sx_v, sy_v = 50.0, 8.0, 0.46, 0.84
    elif layout == "horizontal":
        tx_c, ty_c, sx_c, sy_c = 16.0, 4.0, 0.68, 0.44
        tx_v, ty_v, sx_v, sy_v = 12.0, 50.0, 0.76, 0.46
    else:
        raise ValueError(f"Unsupported CV layout: {layout!r}")

    c_char = str(consonant_entry.get("char", ""))
    v_char = str(vowel_entry.get("char", ""))
    c_strokes = sorted(consonant_entry.get("strokes", []), key=lambda s: int(s.get("order", 0)))
    v_strokes = sorted(vowel_entry.get("strokes", []), key=lambda s: int(s.get("order", 0)))

    zones = [
        ("cv-c", c_strokes, tx_c, ty_c, sx_c, sy_c, 1),
        ("cv-v", v_strokes, tx_v, ty_v, sx_v, sy_v, len(c_strokes) + 1),
    ]

    # Precompute transformed stroke geometry and start dots across both zones
    zone_paths: list[str] = []
    stroke_items: list[dict[str, Any]] = []
    all_starts: list[tuple[float, float]] = []

    for role, strokes, tx, ty, sx, sy, start_order in zones:
        paths: list[str] = []
        for idx, st in enumerate(strokes):
            order = start_order + idx
            d_transformed = _transform_svg_path_d(str(st.get("d", "")), tx, ty, sx, sy)
            paths.append(
                f'<path d="{_esc(d_transformed)}" stroke="#0F172A" stroke-width="3.2" '
                f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            )

            lsx, lsy = st.get("start", [50, 50])
            lbx, lby = st.get("badge", [lsx, lsy])
            arrow = st.get("arrow", {})
            lax = arrow.get("x", st.get("end", [lsx, lsy])[0])
            lay = arrow.get("y", st.get("end", [lsx, lsy])[1])
            langle = math.radians(float(arrow.get("angle", 0.0)))

            gsx = tx + sx * float(lsx)
            gsy = ty + sy * float(lsy)
            gax = tx + sx * float(lax)
            gay = ty + sy * float(lay)
            gangle = math.degrees(
                math.atan2(sy * math.sin(langle), sx * math.cos(langle))
            )

            all_starts.append((gsx, gsy))
            stroke_items.append(
                {
                    "order": order,
                    "gsx": gsx,
                    "gsy": gsy,
                    "gax": gax,
                    "gay": gay,
                    "gangle": gangle,
                    "dx": sx * (float(lbx) - float(lsx)),
                    "dy": sy * (float(lby) - float(lsy)),
                }
            )

        zone_paths.append(f'<g data-role="{role}">{"".join(paths)}</g>')

    placed_badges: list[tuple[float, float]] = []
    markers: list[str] = []

    def _is_clear(bx: float, by: float) -> bool:
        if any(math.hypot(bx - px, by - py) < 9.0 for px, py in placed_badges):
            return False
        if any(math.hypot(bx - sx_pt, by - sy_pt) < 8.2 for sx_pt, sy_pt in all_starts):
            return False
        return True

    for item in stroke_items:
        gsx = item["gsx"]
        gsy = item["gsy"]
        dx = item["dx"]
        dy = item["dy"]
        dist_s = math.hypot(dx, dy)
        if dist_s < 1e-6:
            ux, uy = -0.70710678, -0.70710678
        else:
            ux, uy = dx / dist_s, dy / dist_s

        base_angle = math.atan2(uy, ux)
        target_dist = max(8.5, dist_s)
        cand_x = max(5.0, min(95.0, gsx + ux * target_dist))
        cand_y = max(5.0, min(95.0, gsy + uy * target_dist))

        if not _is_clear(cand_x, cand_y):
            chosen: tuple[float, float] | None = None
            best_fallback: tuple[float, float, float] | None = None
            for radius in (8.8, 10.5, 12.2, 14.0):
                for deg_off in (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180):
                    ang = base_angle + math.radians(deg_off)
                    cx = max(5.0, min(95.0, gsx + math.cos(ang) * radius))
                    cy = max(5.0, min(95.0, gsy + math.sin(ang) * radius))
                    if _is_clear(cx, cy):
                        chosen = (cx, cy)
                        break
                    min_b = min((math.hypot(cx - px, cy - py) for px, py in placed_badges), default=99.0)
                    min_st = min((math.hypot(cx - sx_pt, cy - sy_pt) for sx_pt, sy_pt in all_starts), default=99.0)
                    score = min(min_b, min_st)
                    if best_fallback is None or score > best_fallback[0]:
                        best_fallback = (score, cx, cy)
                if chosen is not None:
                    break
            if chosen is not None:
                cand_x, cand_y = chosen
            elif best_fallback is not None:
                cand_x, cand_y = best_fallback[1], best_fallback[2]

        placed_badges.append((cand_x, cand_y))
        gax = item["gax"]
        gay = item["gay"]
        gangle = item["gangle"]
        order = item["order"]

        markers.append(
            f'<circle cx="{gsx:.2f}" cy="{gsy:.2f}" r="1.9" fill="#2563EB"/>'
            f'<polygon points="3.6,0 -2.6,-2.3 -2.6,2.3" fill="#2563EB" '
            f'transform="translate({gax:.2f},{gay:.2f}) rotate({gangle:.2f})"/>'
            f'<circle cx="{cand_x:.2f}" cy="{cand_y:.2f}" r="4.2" fill="#2563EB"/>'
            f'<text x="{cand_x:.2f}" y="{cand_y:.2f}" text-anchor="middle" '
            f'dominant-baseline="central" fill="#FFFFFF" '
            f'font-family="Pretendard, sans-serif" font-size="6.0" font-weight="800">{order}</text>'
        )

    return (
        f'<svg class="stroke-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 100 100" width="{size_mm}mm" height="{size_mm}mm" '
        f'role="img" aria-label="Orden de trazos para {_esc(c_char + v_char)}">'
        f'<g class="stroke-paths">{"".join(zone_paths)}</g>'
        f'<g class="stroke-markers">{"".join(markers)}</g>'
        f"</svg>"
    )


def _render_header(header: HeaderMeta) -> str:
    series = _esc(header["series_label"])
    part = _esc(header["part_label"])
    unit = _mark_ko(header["unit_label"])
    page_num = int(header["page_num"])
    total_pages = int(header["total_pages"])
    return (
        f'<header class="wb-header">'
        f'<span class="wb-header-series">{series} · {part}</span>'
        f'<div class="wb-header-right">'
        f'<span class="wb-header-unit">{unit}</span>'
        f'<span class="wb-header-page">{page_num:02d} / {total_pages:02d}</span>'
        f"</div>"
        f"</header>"
    )


def _render_footer() -> str:
    wordmark_svg = _load_inline_svg(WORDMARK_SVG_PATH, "wb-footer-wordmark")
    return (
        f'<footer class="wb-footer">'
        f'<div class="wb-footer-brand">{wordmark_svg}</div>'
        f'<div class="wb-footer-center" aria-hidden="true"></div>'
        f'<a class="wb-footer-link" href="{_esc(FOOTER_RESOURCE_URL)}">'
        f'<span class="wb-footer-copy">Más recursos 100% gratis</span>'
        f'<span class="wb-footer-dot"> · </span>'
        f'<span class="wb-footer-url">vamoscoreano.link</span>'
        f"</a>"
        f"</footer>"
    )


def _render_practice_rows(rows: list[PracticeRowSpec]) -> str:
    row_blocks: list[str] = []
    for row in rows:
        row_grid: GridType = row["grid_type"]
        cells_html: list[str] = []
        for cell in row["cells"]:
            cell_grid: GridType = cell.get("grid_type") or row_grid
            kind = cell["kind"]
            if kind == "svg":
                state_cls = "is-svg-guide"
                inner = cell["svg_html"]
            elif kind == "trace-dark":
                state_cls = "is-trace-dark"
                inner = f'<span class="trace-char" lang="ko">{_esc(cell["text"])}</span>'
            elif kind == "trace-light":
                state_cls = "is-trace-light"
                inner = f'<span class="trace-char" lang="ko">{_esc(cell["text"])}</span>'
            else:
                state_cls = "is-blank"
                inner = ""

            cells_html.append(
                f'<div class="trace-cell {_esc(cell_grid)} {state_cls}">'
                f'<span class="bp-guide" aria-hidden="true"></span>'
                f"{inner}"
                f"</div>"
            )

        row_blocks.append(
            f'<div class="practice-row-block">'
            f'<div class="practice-row-label">{_mark_ko(row["label"])}</div>'
            f'<div class="practice-row">{"".join(cells_html)}</div>'
            f"</div>"
        )
    return f'<div class="practice-grid">{"".join(row_blocks)}</div>'


def render_cover_page(cfg: CoverConfig) -> str:
    """Render Type 1 Cover Page (no header, no footer)."""
    lockup_svg = _load_inline_svg(LOCKUP_SVG_PATH, "cover-lockup", id_suffix="cover")
    site_url = cfg["site_url"]
    href = site_url if site_url.startswith("http") else f"https://{site_url}"

    return (
        f'<section class="page page-cover">'
        f'<div class="cover-top">'
        f"{lockup_svg}"
        f'<span class="cover-badge">{_esc(cfg["badge"])}</span>'
        f"</div>"
        f'<div class="cover-hero">'
        f'<div class="cover-eyebrow">{_esc(cfg["eyebrow"])}</div>'
        f'<h1 class="cover-title">{_mark_ko(cfg["title"])}</h1>'
        f'<div class="cover-accent-rule"></div>'
        f'<p class="cover-subtitle-ko" lang="ko">{_esc(cfg["subtitle_ko"])}</p>'
        f'<div class="cover-goal-card">{_mark_ko(cfg["goal"])}</div>'
        f'<div class="cover-pillars">'
        f'<div class="cover-pillar">'
        f'<span class="cover-pillar-num">24</span>'
        f'<span class="cover-pillar-label">Bloques básicos con orden de trazos vectorial</span>'
        f"</div>"
        f'<div class="cover-pillar">'
        f'<span class="cover-pillar-num">140</span>'
        f'<span class="cover-pillar-label">Sílabas CV combinadas para lectura directa</span>'
        f"</div>"
        f'<div class="cover-pillar">'
        f'<span class="cover-pillar-num">0%</span>'
        f'<span class="cover-pillar-label">Inglés y romanización en todo el cuaderno</span>'
        f"</div>"
        f"</div>"
        f"</div>"
        f'<div class="cover-bottom">'
        f'<div class="cover-student-row">'
        f"<span>Estudiante:</span>"
        f'<span class="cover-student-line"></span>'
        f"</div>"
        f'<div class="cover-meta-bar">'
        f'<span class="cover-footer-note">{_mark_ko(cfg["footer_note"])}</span>'
        f'<a class="cover-site-url" href="{_esc(href)}">{_esc(site_url)}</a>'
        f"</div>"
        f"</div>"
        f"</section>"
    )


def render_intro_license_page(cfg: IntroLicenseConfig, header: HeaderMeta) -> str:
    """Render Type 2 Intro & Free-Share License Page."""
    steps_html: list[str] = []
    for step in cfg["steps"]:
        steps_html.append(
            f'<div class="step-card">'
            f'<span class="step-num">{_esc(step["num"])}</span>'
            f'<h2 class="step-title">{_mark_ko(step["title"])}</h2>'
            f'<p class="step-desc">{_mark_ko(step["desc"])}</p>'
            f"</div>"
        )

    roadmap_html: list[str] = []
    for row in cfg["roadmap_rows"]:
        roadmap_html.append(
            f"<tr>"
            f'<td><span class="roadmap-check" aria-hidden="true"></span></td>'
            f'<td class="roadmap-unit">{_mark_ko(row["unit"])}</td>'
            f'<td class="roadmap-pages">{_esc(row["pages"])}</td>'
            f"<td>{_mark_ko(row['focus'])}</td>"
            f"</tr>"
        )

    return (
        f'<section class="page page-intro-license">'
        f"{_render_header(header)}"
        f'<div class="page-body intro-body">'
        f"<div>"
        f'<h1 class="section-heading">Cómo usar este cuaderno</h1>'
        f'<div class="steps-grid">{"".join(steps_html)}</div>'
        f"</div>"
        f'<div class="license-box">'
        f'<p class="license-kicker">Licencia de uso libre</p>'
        f'<p class="license-quote">«{_mark_ko(cfg["license_quote"])}»</p>'
        f"</div>"
        f'<div class="golden-rule-box">'
        f'<h2 class="golden-rule-title">{_mark_ko(cfg["golden_rule_title"])}</h2>'
        f'<p class="golden-rule-body">{_mark_ko(cfg["golden_rule_body"])}</p>'
        f"</div>"
        f'<div class="roadmap-card">'
        f'<h2 class="section-heading">Mapa del cuaderno</h2>'
        f'<table class="roadmap-table">'
        f"<thead><tr>"
        f'<th style="width:9mm">Listo</th>'
        f'<th style="width:52mm">Unidad</th>'
        f'<th style="width:24mm">Páginas</th>'
        f"<th>Enfoque principal</th>"
        f"</tr></thead>"
        f'<tbody>{"".join(roadmap_html)}</tbody>'
        f"</table>"
        f"</div>"
        f"</div>"
        f"{_render_footer()}"
        f"</section>"
    )


def _render_jamo_mode(cfg: HangulPracticeConfig) -> str:
    char = cfg.get("char", "")
    name_label = cfg.get("name_label", "")
    stroke_svg = cfg.get("stroke_svg", "")
    es_approx = cfg.get("es_approx", "")
    es_hint = cfg.get("es_hint", "")
    trap_label = cfg.get("trap_label", "Clave")
    trap_text = cfg.get("trap_text", "")
    qr_svg = render_qr_svg(cfg["qr_url"], size_mm=14.0, aria_label=f'{cfg["qr_label"]}: {cfg["qr_url"]}')

    payoff_cards: list[str] = []
    for item in cfg.get("payoff_items", []):
        kr = item["kr"]
        char_len = max(1, min(4, len(kr.replace(" ", ""))))
        cells_html: list[str] = []
        for _ in range(int(item.get("trace_cells", 1))):
            cells_html.append(
                f'<div class="payoff-cell">'
                f'<span class="payoff-trace len-{char_len}" lang="ko">{_esc(kr)}</span>'
                f"</div>"
            )
        for _ in range(int(item.get("blank_cells", 2))):
            cells_html.append('<div class="payoff-cell"></div>')

        payoff_cards.append(
            f'<div class="payoff-card">'
            f'<div class="payoff-word-row">'
            f'<span class="payoff-kr" lang="ko">{_esc(kr)}</span>'
            f'<span class="payoff-es">{_mark_ko(item["es"])}</span>'
            f"</div>"
            f'<div class="payoff-cells">{"".join(cells_html)}</div>'
            f"</div>"
        )

    payoff_html = (
        f'<div class="payoff-strip">'
        f'<div class="payoff-head">'
        f'<h2 class="payoff-title">{_mark_ko(cfg.get("payoff_title", ""))}</h2>'
        f'<span class="payoff-note">{_mark_ko(cfg.get("payoff_note", ""))}</span>'
        f"</div>"
        f'<div class="payoff-items">{"".join(payoff_cards)}</div>'
        f"</div>"
    )

    return (
        f'<div class="page-body jamo-body">'
        f'<div class="concept-strip">'
        f'<div class="concept-left">'
        f'<div class="concept-char-col">'
        f'<span class="concept-char" lang="ko">{_esc(char)}</span>'
        f'<span class="concept-type-pill">{_esc(name_label)}</span>'
        f"</div>"
        f'<div class="concept-stroke-box">{stroke_svg}</div>'
        f'<div class="concept-compare">'
        f'<div class="compare-mini"><span class="compare-tag">Impresa</span><span class="compare-print" lang="ko">{_esc(char)}</span></div>'
        f'<div class="compare-mini"><span class="compare-tag">Trazo</span><span class="compare-hand" lang="ko">{_esc(char)}</span></div>'
        f"</div>"
        f"</div>"
        f'<div class="concept-center">'
        f'<div class="concept-sound-row">'
        f'<div class="concept-approx">{_mark_ko(es_approx)}</div>'
        f'<p class="concept-hint">{_mark_ko(es_hint)}</p>'
        f"</div>"
        f'<div class="trap-box">'
        f'<span class="trap-label">{_esc(trap_label)}:</span>'
        f"{_mark_ko(trap_text)}"
        f"</div>"
        f"</div>"
        f'<div class="concept-qr">'
        f"{qr_svg}"
        f'<span class="qr-label">{_esc(cfg["qr_label"])}</span>'
        f"</div>"
        f"</div>"
        f'{_render_practice_rows(cfg["rows"])}'
        f"{payoff_html}"
        f"</div>"
    )


def _render_cv_matrix_mode(cfg: HangulPracticeConfig) -> str:
    consonants = cfg.get("matrix_consonants", [])
    vowels = cfg.get("matrix_vowels", [])
    cells = cfg.get("matrix_cells", [])
    qr_svg = render_qr_svg(cfg["qr_url"], size_mm=14.0, aria_label=f'{cfg["qr_label"]}: {cfg["qr_url"]}')

    head_cells = "".join(f'<th lang="ko">{_esc(v)}</th>' for v in vowels)
    body_rows: list[str] = []
    for c_idx, c in enumerate(consonants):
        row_cells = cells[c_idx] if c_idx < len(cells) else []
        tds = "".join(f'<td lang="ko">{_esc(syl)}</td>' for syl in row_cells)
        body_rows.append(f'<tr><td class="matrix-row-head" lang="ko">{_esc(c)}</td>{tds}</tr>')

    return (
        f'<div class="page-body jamo-body">'
        f'<div class="cv-geometry-grid">'
        f'<div class="cv-geo-card">'
        f"<div>"
        f'<h2 class="cv-geo-title">Vocal vertical (C + V)</h2>'
        f'<p class="cv-geo-desc">Consonante a la izquierda y vocal de pie a la derecha (<span lang="ko">ㅏ, ㅑ, ㅓ, ㅕ, ㅣ</span>).</p>'
        f"</div>"
        f'<span class="cv-geo-example" lang="ko">가</span>'
        f"</div>"
        f'<div class="cv-geo-card">'
        f"<div>"
        f'<h2 class="cv-geo-title">Vocal horizontal (C / V)</h2>'
        f'<p class="cv-geo-desc">Consonante arriba y vocal acostada debajo (<span lang="ko">ㅗ, ㅛ, ㅜ, ㅠ, ㅡ</span>).</p>'
        f"</div>"
        f'<span class="cv-geo-example" lang="ko">고</span>'
        f"</div>"
        f"</div>"
        f'<div class="cv-matrix-wrap">'
        f'<table class="cv-matrix-table">'
        f'<thead><tr><th class="matrix-corner">C \\ V</th>{head_cells}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        f"</table>"
        f"</div>"
        f'{_render_practice_rows(cfg["rows"])}'
        f'<div class="cv-qr-strip">'
        f'<div class="cv-qr-text"><strong>Laboratorio de sílabas:</strong> practica combinaciones C+V y escucha cada sílaba en el taller interactivo web.</div>'
        f'<div class="cv-qr-right">'
        f"{qr_svg}"
        f'<span class="qr-label">{_esc(cfg["qr_label"])}</span>'
        f"</div>"
        f"</div>"
        f"</div>"
    )


def _render_cv_drill_mode(cfg: HangulPracticeConfig) -> str:
    qr_svg = render_qr_svg(cfg["qr_url"], size_mm=14.0, aria_label=f'{cfg["qr_label"]}: {cfg["qr_url"]}')
    check_cards: list[str] = []
    for item in cfg.get("mini_check_items", []):
        check_cards.append(
            f'<div class="mini-check-item">'
            f'<span class="mini-check-prompt">{_mark_ko(item["prompt"])}</span>'
            f'<span class="mini-check-blank" aria-hidden="true"></span>'
            f"</div>"
        )

    return (
        f'<div class="page-body jamo-body">'
        f'<div class="drill-intro-box">'
        f'<h1 class="drill-intro-title">{_mark_ko(cfg.get("drill_title", ""))}</h1>'
        f'<p class="drill-intro-desc">{_mark_ko(cfg.get("drill_desc", ""))}</p>'
        f"</div>"
        f'{_render_practice_rows(cfg["rows"])}'
        f'<div class="drill-bottom">'
        f'<div class="mini-check-card">'
        f'<h2 class="mini-check-title">Verificación rápida de lectura</h2>'
        f'<div class="mini-check-grid">{"".join(check_cards)}</div>'
        f"</div>"
        f'<div class="drill-qr-card">'
        f"{qr_svg}"
        f'<span class="qr-label">{_esc(cfg["qr_label"])}</span>'
        f"</div>"
        f"</div>"
        f"</div>"
    )


def render_hangul_practice_page(cfg: HangulPracticeConfig, header: HeaderMeta) -> str:
    """Render Type 3 Hangul Practice Page across modes ('jamo', 'cv_matrix', 'cv_drill')."""
    mode = cfg["mode"]
    if mode == "jamo":
        body = _render_jamo_mode(cfg)
    elif mode == "cv_matrix":
        body = _render_cv_matrix_mode(cfg)
    elif mode == "cv_drill":
        body = _render_cv_drill_mode(cfg)
    else:
        raise ValueError(f"Unsupported hangul-practice mode: {mode!r}")

    return (
        f'<section class="page page-hangul-practice mode-{_esc(mode)}">'
        f"{_render_header(header)}"
        f"{body}"
        f"{_render_footer()}"
        f"</section>"
    )


def render_vocab_practice_page(cfg: VocabPracticeConfig, header: HeaderMeta) -> str:
    """Render Type 4 Vocab Practice Page (10 words per page with 6x 11mm syllable grid)."""
    rows_html: list[str] = []
    for item in cfg["items"]:
        num = int(item["num"])
        kr = item["kr"]
        pron = item.get("pron", "")
        pron_html = f'<span class="vocab-pron" lang="ko">[{_esc(pron)}]</span>' if pron else ""

        syllables = [ch for ch in kr if not ch.isspace()]
        cell_specs: list[tuple[str, str]] = []
        if len(syllables) == 1:
            cell_specs = [
                ("is-trace-dark", syllables[0]),
                ("is-trace-light", syllables[0]),
                ("is-trace-light", syllables[0]),
                ("is-blank", ""),
                ("is-blank", ""),
                ("is-blank", ""),
            ]
        elif len(syllables) == 2:
            cell_specs = [
                ("is-trace-dark", syllables[0]),
                ("is-trace-dark", syllables[1]),
                ("is-trace-light", syllables[0]),
                ("is-trace-light", syllables[1]),
                ("is-blank", ""),
                ("is-blank", ""),
            ]
        elif len(syllables) == 3:
            cell_specs = [
                ("is-trace-dark", syllables[0]),
                ("is-trace-dark", syllables[1]),
                ("is-trace-dark", syllables[2]),
                ("is-blank", ""),
                ("is-blank", ""),
                ("is-blank", ""),
            ]
        else:
            for i in range(6):
                if i < len(syllables):
                    cell_specs.append(("is-trace-dark", syllables[i]))
                else:
                    cell_specs.append(("is-blank", ""))

        grid_cells: list[str] = []
        for cls, syl in cell_specs:
            inner = f'<span class="vocab-trace" lang="ko">{_esc(syl)}</span>' if syl else ""
            grid_cells.append(f'<div class="vocab-cell {cls}">{inner}</div>')

        rows_html.append(
            f'<div class="vocab-row">'
            f'<div class="vocab-info">'
            f'<span class="vocab-check" aria-hidden="true"></span>'
            f'<span class="vocab-num">{num:02d}</span>'
            f'<span class="vocab-kr" lang="ko">{_esc(kr)}</span>'
            f"{pron_html}"
            f'<span class="vocab-es">{_mark_ko(item["es"])}</span>'
            f"</div>"
            f'<div class="vocab-grid">{"".join(grid_cells)}</div>'
            f"</div>"
        )

    qr_svg = render_qr_svg(cfg["qr_url"], size_mm=14.0, aria_label=f'{cfg["qr_label"]}: {cfg["qr_url"]}')

    return (
        f'<section class="page page-vocab-practice">'
        f"{_render_header(header)}"
        f'<div class="page-body vocab-body">'
        f'<div class="vocab-intro">'
        f'<h1 class="vocab-intro-title">{_mark_ko(cfg["intro_title"])}</h1>'
        f'<p class="vocab-intro-desc">{_mark_ko(cfg["intro_desc"])}</p>'
        f"</div>"
        f'<div class="vocab-list">{"".join(rows_html)}</div>'
        f'<div class="vocab-challenge">'
        f'<div class="vocab-challenge-left">'
        f'<h2 class="vocab-challenge-title">{_mark_ko(cfg["challenge_title"])}</h2>'
        f'<p class="vocab-challenge-prompt">{_mark_ko(cfg["challenge_prompt"])}</p>'
        f'<div class="vocab-write-lines">'
        f'<div class="vocab-write-line"></div>'
        f'<div class="vocab-write-line"></div>'
        f"</div>"
        f"</div>"
        f'<div class="vocab-challenge-qr">'
        f"{qr_svg}"
        f'<span class="qr-label">{_esc(cfg["qr_label"])}</span>'
        f"</div>"
        f"</div>"
        f"</div>"
        f"{_render_footer()}"
        f"</section>"
    )


def render_cheatsheet_page(cfg: CheatsheetConfig, header: HeaderMeta) -> str:
    """Render Type 5 Visual Summary Cheatsheet Page."""
    lockup_svg = _load_inline_svg(LOCKUP_SVG_PATH, "cs-lockup", id_suffix="cs")
    qr_svg = render_qr_svg(cfg["qr_url"], size_mm=14.0, aria_label=f'{cfg["qr_label"]}: {cfg["qr_url"]}')

    def render_vowel_chips(items: list[dict[str, str]]) -> str:
        return "".join(
            f'<div class="cs-chip">'
            f'<span class="cs-chip-char" lang="ko">{_esc(it["char"])}</span>'
            f'<span class="cs-chip-hint">{_mark_ko(it["hint"])}</span>'
            f"</div>"
            for it in items
        )

    cons_groups_html: list[str] = []
    for grp in cfg["consonant_groups"]:
        pills = "".join(
            f'<div class="cs-cons-pill">'
            f'<span class="cs-chip-char" lang="ko">{_esc(it["char"])}</span>'
            f'<span class="cs-chip-hint">{_mark_ko(it["hint"])}</span>'
            f"</div>"
            for it in grp["items"]
        )
        cons_groups_html.append(
            f'<div class="cs-cons-group">'
            f'<h3 class="cs-cons-group-label">{_mark_ko(grp["label"])}</h3>'
            f'<div class="cs-cons-row">{pills}</div>'
            f"</div>"
        )

    rules_html = "".join(
        f'<div class="cs-rule-card">'
        f'<div class="cs-rule-label">{_mark_ko(r["label"])}</div>'
        f'<div class="cs-rule-formula">{_mark_ko(r["formula"])}</div>'
        f'<div class="cs-rule-example">{_mark_ko(r["example"])}</div>'
        f"</div>"
        for r in cfg["cv_rules"]
    )

    return (
        f'<section class="page page-cheatsheet">'
        f"{_render_header(header)}"
        f'<div class="page-body cheatsheet-body">'
        f'<div class="cs-head">'
        f'<h1 class="cs-title">{_mark_ko(cfg["title"])}</h1>'
        f'<p class="cs-subtitle">{_mark_ko(cfg["subtitle"])}</p>'
        f"</div>"
        f'<div class="cs-block">'
        f'<h2 class="cs-block-title">Vocales básicas (10)</h2>'
        f'<div class="cs-vowels-split">'
        f'<div><p class="cs-sub-label">Verticales (C + V)</p><div class="cs-chip-grid">{render_vowel_chips(cfg["vowels_vertical"])}</div></div>'
        f'<div><p class="cs-sub-label">Horizontales (C / V)</p><div class="cs-chip-grid">{render_vowel_chips(cfg["vowels_horizontal"])}</div></div>'
        f"</div>"
        f"</div>"
        f'<div class="cs-block">'
        f'<h2 class="cs-block-title">Consonantes básicas (14)</h2>'
        f'<div class="cs-cons-groups">{"".join(cons_groups_html)}</div>'
        f"</div>"
        f'<div class="cs-block">'
        f'<h2 class="cs-block-title">Reglas de combinación CV</h2>'
        f'<div class="cs-rules-grid">{rules_html}</div>'
        f"</div>"
        f'<div class="cs-bottom-bar">'
        f"{lockup_svg}"
        f'<div class="cs-qr-wrap">'
        f"{qr_svg}"
        f'<span class="qr-label">{_esc(cfg["qr_label"])}</span>'
        f"</div>"
        f"</div>"
        f"</div>"
        f"{_render_footer()}"
        f"</section>"
    )


def render_mission_complete_page(cfg: MissionCompleteConfig, header: HeaderMeta) -> str:
    """Render Type 6 Mission Complete Page."""
    qr_cards_html: list[str] = []
    for card in cfg["qr_cards"]:
        qr_svg = render_qr_svg(
            card["url"],
            size_mm=15.0,
            aria_label=f'{card["label"]}: {card["url"]}',
        )
        qr_cards_html.append(
            f'<div class="mission-qr-card">'
            f"{qr_svg}"
            f'<div class="mission-qr-label">{_esc(card["label"])}</div>'
            f'<p class="mission-qr-desc">{_mark_ko(card["desc"])}</p>'
            f"</div>"
        )

    return (
        f'<section class="page page-mission-complete">'
        f"{_render_header(header)}"
        f'<div class="page-body mission-body">'
        f'<div class="mission-hero">'
        f'<div class="mission-kicker">{_mark_ko(cfg["kicker"])}</div>'
        f'<h1 class="mission-title">{_mark_ko(cfg["title"])}</h1>'
        f'<p class="mission-subtitle">{_mark_ko(cfg["subtitle"])}</p>'
        f'<div class="mission-stamp">{_esc(cfg["stamp_label"])}</div>'
        f'<div class="mission-date-row">Fecha de finalización: ____ / ____ / ________</div>'
        f"</div>"
        f'<div class="mission-sns-card">'
        f'<p class="mission-sns-prompt">{_mark_ko(cfg["sns_prompt"])}</p>'
        f'<span class="mission-sns-handle">{_esc(cfg["sns_handle"])}</span>'
        f"</div>"
        f'<div class="mission-qr-grid">{"".join(qr_cards_html)}</div>'
        f'<div class="mission-footer-note">'
        f"¡Sigue practicando con Vamos Coreano! Sin inglés, sin romanización y 100% gratis."
        f"</div>"
        f"</div>"
        f"{_render_footer()}"
        f"</section>"
    )


def render_workbook_html(
    title: str,
    pages_html: list[str],
    *,
    paper_size: Literal["a4", "letter"],
    theme_class: str = "theme-part1",
) -> str:
    """Assemble a standalone printable HTML5 document for A4 or US Letter."""
    if paper_size == "a4":
        page_rule = "@page { size: 210mm 297mm; margin: 12mm 14mm; }"
    elif paper_size == "letter":
        page_rule = "@page { size: 215.9mm 279.4mm; margin: 12mm 14mm; }"
    else:
        raise ValueError(f"Unsupported paper_size: {paper_size!r}")

    base_css = _load_base_css()
    return (
        f"<!DOCTYPE html>\n"
        f'<html lang="es">\n'
        f"<head>\n"
        f'  <meta charset="UTF-8">\n'
        f'  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{_esc(title)}</title>\n"
        f'  <link rel="preconnect" href="https://fonts.googleapis.com">\n'
        f'  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        f'  <link rel="stylesheet" href="{_esc(GOOGLE_FONTS_URL)}">\n'
        f'  <link rel="stylesheet" href="{_esc(PRETENDARD_CSS_URL)}">\n'
        f"  <style>\n"
        f"{page_rule}\n"
        f"{base_css}\n"
        f"  </style>\n"
        f"</head>\n"
        f'<body class="size-{_esc(paper_size)} {_esc(theme_class)}">\n'
        f'{"".join(pages_html)}\n'
        f"</body>\n"
        f"</html>\n"
    )
