#!/usr/bin/env python3
"""Builder for Vamos Coreano Printable PDF Workbook: Hangul Parte 1 (El Código).

Generates exact 32-page standalone HTML previews and dual-size PDFs (A4 & US Letter)
from `data/hangul-db.json`, `data/hangul-strokes.json`, and `data/topik1-vocab.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Final, Literal

ROOT_DIR: Final[Path] = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.workbook.core import (
    CheatsheetConfig,
    CoverConfig,
    GridType,
    HangulPracticeConfig,
    HeaderMeta,
    IntroLicenseConfig,
    MissionCompleteConfig,
    PayoffItemSpec,
    PracticeCellSpec,
    PracticeRowSpec,
    VocabItemSpec,
    VocabPracticeConfig,
    count_pdf_pages,
    render_cheatsheet_page,
    render_cover_page,
    render_cv_stroke_svg,
    render_hangul_practice_page,
    render_intro_license_page,
    render_mission_complete_page,
    render_pdf,
    render_stroke_svg,
    render_vocab_practice_page,
    render_workbook_html,
)

HANGUL_DB_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-db.json"
STROKES_DB_PATH: Final[Path] = ROOT_DIR / "data" / "hangul-strokes.json"
TOPIK1_DB_PATH: Final[Path] = ROOT_DIR / "data" / "topik1-vocab.json"

PREVIEW_DIR: Final[Path] = ROOT_DIR / "dist" / "preview"
PDF_DIR: Final[Path] = ROOT_DIR / "dist" / "pdf"

TOTAL_PAGES: Final[int] = 32
SERIES_LABEL: Final[str] = "HANGUL"
PART_LABEL: Final[str] = "PART 01"

URL_HANGUL_LEARN: Final[str] = "https://vamoscoreano.link/resource/hangul1.html#hg-learn"
URL_HANGUL_LAB: Final[str] = "https://vamoscoreano.link/resource/hangul1.html#hg-lab"
URL_HANGUL_CHECK: Final[str] = "https://vamoscoreano.link/resource/hangul1.html#hg-check"
URL_PRACTICA_QUIZ: Final[str] = "https://vamoscoreano.link/practica/quiz.html"
URL_RESOURCES: Final[str] = "https://vamoscoreano.link/resource.html"

# Curated Spanish overrides preventing romanization, batchim jargon, or untaught jamo from leaking out of read-only hangul-db.json
TRAP_ES_OVERRIDES: Final[dict[str, str]] = {
    "ㅕ": "¡No redondees los labios! Mantén la boca relajada y abierta, igual que en ㅓ, pero con una «i» rápida al inicio.",
    "ㅜ": "Adelanta y redondea bien los labios en forma de beso, como una U española bien cerrada, sin estirarlos.",
    "ㅡ": "¡No la leas como dos vocales («e-u»)! Es una sola vocal plana pronunciada con los labios estirados en sonrisa.",
    "ㄱ": "Es una consonante suave y relajada: no sueltes un golpe fuerte de aire ni tenses la garganta al pronunciarla.",
    "ㄹ": "Nunca la pronuncies como la RR fuerte de «rosa» o «perro»; solo suena como L cuando aparece al final de sílaba (batchim, en la Parte 3).",
    "ㅂ": "Junta ambos labios y ábrelos suavemente sin soltar una ráfaga fuerte de aire; suena más relajada que la P explosiva.",
    "ㅅ": "Ante ㅣ, ㅑ, ㅕ, ㅛ, ㅠ se suaviza hacia una «sh» ligera sin golpe de aire (por ejemplo, en 시 y 샤).",
    "ㅇ": "Al inicio de sílaba es completamente muda (아 suena «a»); solo adquiere sonido nasal al final de sílaba (batchim, en la Parte 3).",
    "ㅓ": "¡Jamás la leas como dos vocales seguidas («e-o»)! Es un solo sonido abierto entre la O y la A, con los labios relajados.",
    "ㅌ": "A diferencia de ㄷ (que es suave), en ㅌ debes apoyar la lengua tras los dientes y liberar una ráfaga clara de aire.",
}

ES_HINT_OVERRIDES: Final[dict[str, str]] = {
    "ㅅ": "Como la S de 'sol' (y suave «sh» delante de ㅣ, ㅑ, ㅕ, ㅛ, ㅠ)",
}

# Strict cumulative Tier-4 Payoff words per Jamo page (Pages 3–26): zero batchim, strictly learned Jamo only
VOWEL_PAYOFFS: Final[dict[str, tuple[str, list[PayoffItemSpec]]]] = {
    "ㅏ": (
        "Con esta primera vocal ya lees «아». Cada nueva vocal desbloqueará palabras completas.",
        [{"kr": "아", "es": "¡Ah! (exclamación)", "trace_cells": 1, "blank_cells": 2}],
    ),
    "ㅑ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "야", "es": "¡Oye!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아야", "es": "¡Ay! (dolor)", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아", "es": "¡Ah!", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅓ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "어", "es": "¿Eh? / Sí (coloq.)", "trace_cells": 1, "blank_cells": 2},
            {"kr": "야", "es": "¡Oye!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아야", "es": "¡Ay! (dolor)", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅕ": (
        "Repaso acumulado (sin consonantes nuevas aún)",
        [
            {"kr": "어", "es": "¿Eh? / Sí (coloq.)", "trace_cells": 1, "blank_cells": 2},
            {"kr": "야", "es": "¡Oye!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아야", "es": "¡Ay! (dolor)", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅗ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "오", "es": "Cinco / ¡Oh!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "어", "es": "¿Eh? / Sí (coloq.)", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아야", "es": "¡Ay! (dolor)", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅛ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "요", "es": "Terminación de cortesía", "trace_cells": 1, "blank_cells": 2},
            {"kr": "오", "es": "Cinco / ¡Oh!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아야", "es": "¡Ay! (dolor)", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅜ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "아우", "es": "Hermano menor", "trace_cells": 1, "blank_cells": 2},
            {"kr": "오", "es": "Cinco / ¡Oh!", "trace_cells": 1, "blank_cells": 2},
            {"kr": "야", "es": "¡Oye!", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅠ": (
        "Solo con ㅇ muda y las vocales vistas hasta aquí",
        [
            {"kr": "우유", "es": "Leche", "trace_cells": 1, "blank_cells": 2},
            {"kr": "여유", "es": "Calma / Holgura", "trace_cells": 1, "blank_cells": 2},
            {"kr": "아우", "es": "Hermano menor", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅡ": (
        "Repaso acumulado (sin consonantes nuevas aún)",
        [
            {"kr": "우유", "es": "Leche", "trace_cells": 1, "blank_cells": 2},
            {"kr": "여유", "es": "Calma / Holgura", "trace_cells": 1, "blank_cells": 2},
            {"kr": "오", "es": "Cinco / ¡Oh!", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
    "ㅣ": (
        "¡Las 10 vocales completas! Lee tus primeras palabras:",
        [
            {"kr": "아이", "es": "Niño/a", "trace_cells": 1, "blank_cells": 2},
            {"kr": "오이", "es": "Pepino", "trace_cells": 1, "blank_cells": 2},
            {"kr": "이유", "es": "Razón / Motivo", "trace_cells": 1, "blank_cells": 2},
        ],
    ),
}

CONSONANT_CV_VOWELS: Final[dict[str, tuple[str, str, str]]] = {
    "ㄱ": ("ㅏ", "ㅗ", "ㅜ"),
    "ㄴ": ("ㅏ", "ㅜ", "ㅣ"),
    "ㄷ": ("ㅏ", "ㅜ", "ㅣ"),
    "ㄹ": ("ㅏ", "ㅗ", "ㅣ"),
    "ㅁ": ("ㅏ", "ㅓ", "ㅗ"),
    "ㅂ": ("ㅏ", "ㅜ", "ㅣ"),
    "ㅅ": ("ㅏ", "ㅜ", "ㅡ"),
    "ㅇ": ("ㅏ", "ㅓ", "ㅜ"),
    "ㅈ": ("ㅏ", "ㅜ", "ㅣ"),
    "ㅊ": ("ㅏ", "ㅜ", "ㅣ"),
    "ㅋ": ("ㅏ", "ㅗ", "ㅣ"),
    "ㅌ": ("ㅏ", "ㅗ", "ㅡ"),
    "ㅍ": ("ㅏ", "ㅗ", "ㅣ"),
    "ㅎ": ("ㅏ", "ㅗ", "ㅜ"),
}

CONSONANT_PAYOFFS: Final[dict[str, list[PayoffItemSpec]]] = {
    "ㄱ": [
        {"kr": "가구", "es": "Mueble", "trace_cells": 1, "blank_cells": 2},
        {"kr": "고기", "es": "Carne", "trace_cells": 1, "blank_cells": 2},
        {"kr": "야구", "es": "Béisbol", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㄴ": [
        {"kr": "누나", "es": "Hermana mayor", "trace_cells": 1, "blank_cells": 2},
        {"kr": "나이", "es": "Edad", "trace_cells": 1, "blank_cells": 2},
        {"kr": "누구", "es": "Quién", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㄷ": [
        {"kr": "구두", "es": "Zapatos formales", "trace_cells": 1, "blank_cells": 2},
        {"kr": "어디", "es": "Dónde", "trace_cells": 1, "blank_cells": 2},
        {"kr": "가다", "es": "Ir", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㄹ": [
        {"kr": "나라", "es": "País", "trace_cells": 1, "blank_cells": 2},
        {"kr": "요리", "es": "Cocina / Plato", "trace_cells": 1, "blank_cells": 2},
        {"kr": "다리", "es": "Pierna / Puente", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅁ": [
        {"kr": "모기", "es": "Mosquito", "trace_cells": 1, "blank_cells": 2},
        {"kr": "머리", "es": "Cabeza / Cabello", "trace_cells": 1, "blank_cells": 2},
        {"kr": "나무", "es": "Árbol", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅂ": [
        {"kr": "바다", "es": "Mar", "trace_cells": 1, "blank_cells": 2},
        {"kr": "비누", "es": "Jabón", "trace_cells": 1, "blank_cells": 2},
        {"kr": "나비", "es": "Mariposa", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅅ": [
        {"kr": "가수", "es": "Cantante", "trace_cells": 1, "blank_cells": 2},
        {"kr": "사다", "es": "Comprar", "trace_cells": 1, "blank_cells": 2},
        {"kr": "버스", "es": "Autobús", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅇ": [
        {"kr": "우유", "es": "Leche", "trace_cells": 1, "blank_cells": 2},
        {"kr": "아기", "es": "Bebé", "trace_cells": 1, "blank_cells": 2},
        {"kr": "아이", "es": "Niño/a", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅈ": [
        {"kr": "모자", "es": "Gorra / Sombrero", "trace_cells": 1, "blank_cells": 2},
        {"kr": "여자", "es": "Mujer", "trace_cells": 1, "blank_cells": 2},
        {"kr": "주다", "es": "Dar", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅊ": [
        {"kr": "기차", "es": "Tren", "trace_cells": 1, "blank_cells": 2},
        {"kr": "고추", "es": "Ají / Chile", "trace_cells": 1, "blank_cells": 2},
        {"kr": "치마", "es": "Falda", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅋ": [
        {"kr": "코", "es": "Nariz", "trace_cells": 1, "blank_cells": 2},
        {"kr": "키", "es": "Estatura", "trace_cells": 1, "blank_cells": 2},
        {"kr": "카드", "es": "Tarjeta", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅌ": [
        {"kr": "마트", "es": "Supermercado", "trace_cells": 1, "blank_cells": 2},
        {"kr": "기타", "es": "Guitarra", "trace_cells": 1, "blank_cells": 2},
        {"kr": "타다", "es": "Subirse / Tomar", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅍ": [
        {"kr": "포도", "es": "Uva", "trace_cells": 1, "blank_cells": 2},
        {"kr": "소파", "es": "Sofá", "trace_cells": 1, "blank_cells": 2},
        {"kr": "피자", "es": "Pizza", "trace_cells": 1, "blank_cells": 2},
    ],
    "ㅎ": [
        {"kr": "하마", "es": "Hipopótamo", "trace_cells": 1, "blank_cells": 2},
        {"kr": "오후", "es": "Tarde (p. m.)", "trace_cells": 1, "blank_cells": 2},
        {"kr": "하나", "es": "Uno", "trace_cells": 1, "blank_cells": 2},
    ],
}

EXTRA_TOPIK_WORDS: Final[list[tuple[str, str]]] = [
    ("구두", "Zapatos de vestir / formales"),
    ("포도", "Uva"),
    ("머리", "Cabeza / Cabello"),
    ("기차", "Tren"),
]


def _compose_cv(cho_idx: int, jung_idx: int) -> str:
    return chr(0xAC00 + (cho_idx * 21 + jung_idx) * 28)


def _header(unit_label: str, page_num: int) -> HeaderMeta:
    return {
        "series_label": SERIES_LABEL,
        "part_label": PART_LABEL,
        "unit_label": unit_label,
        "page_num": page_num,
        "total_pages": TOTAL_PAGES,
    }


def _make_standard_row(
    label: str,
    text: str,
    grid_type: GridType,
    svg_html: str,
) -> PracticeRowSpec:
    cells: list[PracticeCellSpec] = [
        {"kind": "svg", "text": text, "svg_html": svg_html},
        {"kind": "trace-dark", "text": text, "svg_html": ""},
        {"kind": "trace-dark", "text": text, "svg_html": ""},
        {"kind": "trace-light", "text": text, "svg_html": ""},
        {"kind": "trace-light", "text": text, "svg_html": ""},
        {"kind": "trace-light", "text": text, "svg_html": ""},
        {"kind": "blank", "text": "", "svg_html": ""},
        {"kind": "blank", "text": "", "svg_html": ""},
        {"kind": "blank", "text": "", "svg_html": ""},
        {"kind": "blank", "text": "", "svg_html": ""},
    ]
    return {"label": label, "grid_type": grid_type, "cells": cells}


def _make_contrast_row(
    label: str,
    syl_v: str,
    svg_v: str,
    syl_h: str,
    svg_h: str,
) -> PracticeRowSpec:
    cells: list[PracticeCellSpec] = [
        {"kind": "svg", "text": syl_v, "svg_html": svg_v, "grid_type": "grid-cv-v"},
        {"kind": "trace-dark", "text": syl_v, "svg_html": "", "grid_type": "grid-cv-v"},
        {"kind": "trace-dark", "text": syl_v, "svg_html": "", "grid_type": "grid-cv-v"},
        {"kind": "trace-light", "text": syl_v, "svg_html": "", "grid_type": "grid-cv-v"},
        {"kind": "blank", "text": "", "svg_html": "", "grid_type": "grid-cv-v"},
        {"kind": "svg", "text": syl_h, "svg_html": svg_h, "grid_type": "grid-cv-h"},
        {"kind": "trace-dark", "text": syl_h, "svg_html": "", "grid_type": "grid-cv-h"},
        {"kind": "trace-dark", "text": syl_h, "svg_html": "", "grid_type": "grid-cv-h"},
        {"kind": "trace-light", "text": syl_h, "svg_html": "", "grid_type": "grid-cv-h"},
        {"kind": "blank", "text": "", "svg_html": "", "grid_type": "grid-cv-h"},
    ]
    return {"label": label, "grid_type": "grid-cv-v", "cells": cells}


def _build_cover() -> str:
    cfg: CoverConfig = {
        "eyebrow": "CUADERNO DE PRÁCTICA · 01",
        "title": "Hangul · Parte 1: El Código",
        "subtitle_ko": "한글 기본 모음 10 · 기본 자음 14",
        "goal": (
            "Domina las 10 vocales básicas, las 14 consonantes básicas y la combinación de "
            "sílabas C+V mediante trazo guiado paso a paso, con lectura directa desde el primer día."
        ),
        "badge": "100% GRATUITO",
        "footer_note": "Sin inglés · Sin romanización · 100% para hispanohablantes",
        "site_url": "vamoscoreano.link",
    }
    return render_cover_page(cfg)


def _build_intro() -> str:
    cfg: IntroLicenseConfig = {
        "steps": [
            {
                "num": "1",
                "title": "Observa el trazo",
                "desc": (
                    "Sigue los números azules y las flechas en la primera casilla de cada fila. "
                    "En coreano se escribe siempre de izquierda a derecha y de arriba abajo."
                ),
            },
            {
                "num": "2",
                "title": "Traza y suelta",
                "desc": (
                    "Repasa los modelos grises oscuros, continúa con los más claros y escribe de "
                    "memoria en las casillas vacías apoyándote en las guías."
                ),
            },
            {
                "num": "3",
                "title": "Lee palabras reales",
                "desc": (
                    "Al pie de cada página comprobarás cómo las letras aprendidas forman palabras "
                    "reales que ya puedes leer sin transcripciones."
                ),
            },
        ],
        "license_quote": (
            "Puedes imprimir, fotocopiar y compartir este cuaderno libremente con amigos, "
            "clases o comunidades de estudio, siempre gratis y manteniendo el crédito de Vamos Coreano."
        ),
        "golden_rule_title": "Regla de oro: la consonante muda ㅇ al inicio",
        "golden_rule_body": (
            "En coreano, ninguna vocal puede escribirse sola dentro de una sílaba. Cuando una sílaba "
            "empieza por sonido vocálico, siempre lleva delante la consonante muda ㅇ (como la H muda "
            "del español): 아 suena simplemente «a», 오 suena «o» y 우 suena «u»."
        ),
        "roadmap_rows": [
            {
                "unit": "01 · Vocales básicas (10)",
                "pages": "Págs. 03–12",
                "focus": "ㅏ, ㅑ, ㅓ, ㅕ, ㅗ, ㅛ, ㅜ, ㅠ, ㅡ, ㅣ y sílabas con ㅇ muda",
            },
            {
                "unit": "02 · Consonantes básicas (14)",
                "pages": "Págs. 13–26",
                "focus": "ㄱ a ㅎ, dirección de trazos y combinación CV gradual",
            },
            {
                "unit": "03 · Sílabas CV (Matriz)",
                "pages": "Pág. 27",
                "focus": "Tabla completa 14×10 y geometría vertical frente a horizontal",
            },
            {
                "unit": "03 · Sílabas CV (Práctica)",
                "pages": "Pág. 28",
                "focus": "Contraste directo C+V frente a C/V y verificación de lectura",
            },
            {
                "unit": "04 · Primeras 20 palabras",
                "pages": "Págs. 29–30",
                "focus": "Escritura por sílabas de 20 palabras reales sin consonante final (batchim)",
            },
            {
                "unit": "05–06 · Resumen y cierre",
                "pages": "Págs. 31–32",
                "focus": "Guía visual en una hoja, certificado y práctica web",
            },
        ],
    }
    return render_intro_license_page(cfg, _header("00 · Guía de uso", 2))


def _build_vowel_pages(
    vowels_part1: list[dict[str, Any]],
    consonants_by_char: dict[str, dict[str, Any]],
    strokes_map: dict[str, dict[str, Any]],
) -> list[str]:
    pages: list[str] = []
    silent_o = consonants_by_char["ㅇ"]
    silent_o_stroke = strokes_map["ㅇ"]

    for idx, v in enumerate(vowels_part1):
        page_num = 3 + idx
        ch = v["char"]
        v_stroke = strokes_map[ch]
        layout: Literal["vertical", "horizontal"] = v["layout"]
        cv_grid: GridType = "grid-cv-v" if layout == "vertical" else "grid-cv-h"

        jamo_svg_18 = render_stroke_svg(v_stroke, size_mm=18.0)
        jamo_svg_12 = render_stroke_svg(v_stroke, size_mm=12.5)
        cv_svg_14 = render_cv_stroke_svg(silent_o_stroke, v_stroke, layout, size_mm=14.0)

        syl = _compose_cv(silent_o["choIdx"], v["jungIdx"])
        geo_tag = "C + V" if layout == "vertical" else "C / V"

        raw_trap = TRAP_ES_OVERRIDES.get(ch) or v.get("trapEs")
        if raw_trap:
            trap_label = "¡Ojo! Trampa"
            trap_text = raw_trap
        else:
            trap_label = "Clave"
            trap_text = v.get("tipEs", "")

        payoff_note, payoff_items = VOWEL_PAYOFFS[ch]

        rows: list[PracticeRowSpec] = [
            _make_standard_row(f"Trazo aislado · {ch} (guía paso a paso)", ch, "grid-single", jamo_svg_12),
            _make_standard_row(f"Trazo aislado · {ch} (repaso guiado)", ch, "grid-single", jamo_svg_12),
            _make_standard_row(f"Trazo aislado · {ch} (práctica libre)", ch, "grid-single", jamo_svg_12),
            _make_standard_row(f"Sílaba con ㅇ muda · {syl} ({geo_tag})", syl, cv_grid, cv_svg_14),
            _make_standard_row(f"Bloque silábico · {syl} (repaso guiado)", syl, cv_grid, cv_svg_14),
            _make_standard_row(f"Consolidación · {syl} (práctica libre)", syl, cv_grid, cv_svg_14),
        ]

        cfg: HangulPracticeConfig = {
            "mode": "jamo",
            "char": ch,
            "char_type": "vowel",
            "name_label": "Vocal básica",
            "stroke_svg": jamo_svg_18,
            "es_approx": f"Sonido: {v['esApprox']}",
            "es_hint": ES_HINT_OVERRIDES.get(ch) or v["esHint"],
            "trap_label": trap_label,
            "trap_text": trap_text,
            "qr_url": URL_HANGUL_LEARN,
            "qr_label": "Guía web",
            "rows": rows,
            "payoff_title": "Lectura acumulada con lo aprendido",
            "payoff_note": payoff_note,
            "payoff_items": payoff_items,
        }
        pages.append(render_hangul_practice_page(cfg, _header("01 · Vocales básicas", page_num)))
    return pages


def _build_consonant_pages(
    consonants_part1: list[dict[str, Any]],
    vowels_by_char: dict[str, dict[str, Any]],
    strokes_map: dict[str, dict[str, Any]],
) -> list[str]:
    pages: list[str] = []

    for idx, c in enumerate(consonants_part1):
        page_num = 13 + idx
        ch = c["char"]
        c_stroke = strokes_map[ch]

        jamo_svg_18 = render_stroke_svg(c_stroke, size_mm=18.0)
        jamo_svg_12 = render_stroke_svg(c_stroke, size_mm=12.5)

        raw_trap = TRAP_ES_OVERRIDES.get(ch) or c.get("trapEs")
        if raw_trap:
            trap_label = "¡Ojo! Trampa"
            trap_text = raw_trap
        else:
            trap_label = "Clave"
            trap_text = c.get("tipEs", "")

        name_label = "Consonante aspirada" if c.get("ui_group") == "aspirated" else "Consonante básica"

        rows: list[PracticeRowSpec] = [
            _make_standard_row(f"Trazo aislado · {ch} (guía paso a paso)", ch, "grid-single", jamo_svg_12),
            _make_standard_row(f"Trazo aislado · {ch} (repaso guiado)", ch, "grid-single", jamo_svg_12),
            _make_standard_row(f"Trazo aislado · {ch} (práctica libre)", ch, "grid-single", jamo_svg_12),
        ]

        for v_char in CONSONANT_CV_VOWELS[ch]:
            v = vowels_by_char[v_char]
            v_stroke = strokes_map[v_char]
            layout: Literal["vertical", "horizontal"] = v["layout"]
            cv_grid: GridType = "grid-cv-v" if layout == "vertical" else "grid-cv-h"
            syl = _compose_cv(c["choIdx"], v["jungIdx"])
            geo_tag = "C + V" if layout == "vertical" else "C / V"
            cv_svg_14 = render_cv_stroke_svg(c_stroke, v_stroke, layout, size_mm=14.0)
            rows.append(
                _make_standard_row(
                    f"Sílaba · {syl} = {ch} + {v_char} ({geo_tag})",
                    syl,
                    cv_grid,
                    cv_svg_14,
                )
            )

        cfg: HangulPracticeConfig = {
            "mode": "jamo",
            "char": ch,
            "char_type": "consonant",
            "name_label": name_label,
            "stroke_svg": jamo_svg_18,
            "es_approx": f"Sonido: {c['esApprox']}",
            "es_hint": ES_HINT_OVERRIDES.get(ch) or c["esHint"],
            "trap_label": trap_label,
            "trap_text": trap_text,
            "qr_url": URL_HANGUL_LEARN,
            "qr_label": "Guía web",
            "rows": rows,
            "payoff_title": "Palabras reales que ya puedes leer",
            "payoff_note": "Solo con letras vistas hasta esta página (sin consonante final)",
            "payoff_items": CONSONANT_PAYOFFS[ch],
        }
        pages.append(render_hangul_practice_page(cfg, _header("02 · Consonantes básicas", page_num)))
    return pages


def _build_cv_matrix_page(
    consonants_part1: list[dict[str, Any]],
    vowels_part1: list[dict[str, Any]],
    consonants_by_char: dict[str, dict[str, Any]],
    vowels_by_char: dict[str, dict[str, Any]],
    strokes_map: dict[str, dict[str, Any]],
) -> str:
    matrix_consonants = [c["char"] for c in consonants_part1]
    matrix_vowels = [v["char"] for v in vowels_part1]
    matrix_cells: list[list[str]] = [
        [_compose_cv(c["choIdx"], v["jungIdx"]) for v in vowels_part1]
        for c in consonants_part1
    ]

    guided_specs: list[tuple[str, str, str]] = [
        ("ㄱ", "ㅏ", "Bloque vertical (C + V) · 가 = ㄱ + ㅏ"),
        ("ㄱ", "ㅗ", "Bloque horizontal (C / V) · 고 = ㄱ + ㅗ"),
        ("ㅅ", "ㅜ", "Bloque horizontal (C / V) · 수 = ㅅ + ㅜ"),
    ]
    rows: list[PracticeRowSpec] = []
    for c_ch, v_ch, label in guided_specs:
        c = consonants_by_char[c_ch]
        v = vowels_by_char[v_ch]
        layout: Literal["vertical", "horizontal"] = v["layout"]
        grid_type: GridType = "grid-cv-v" if layout == "vertical" else "grid-cv-h"
        syl = _compose_cv(c["choIdx"], v["jungIdx"])
        svg_html = render_cv_stroke_svg(strokes_map[c_ch], strokes_map[v_ch], layout, size_mm=14.0)
        rows.append(_make_standard_row(label, syl, grid_type, svg_html))

    cfg: HangulPracticeConfig = {
        "mode": "cv_matrix",
        "qr_url": URL_HANGUL_LAB,
        "qr_label": "Lab web",
        "rows": rows,
        "matrix_consonants": matrix_consonants,
        "matrix_vowels": matrix_vowels,
        "matrix_cells": matrix_cells,
    }
    return render_hangul_practice_page(cfg, _header("03 · Sílabas CV (Matriz)", 27))


def _build_cv_drill_page(
    consonants_by_char: dict[str, dict[str, Any]],
    vowels_by_char: dict[str, dict[str, Any]],
    strokes_map: dict[str, dict[str, Any]],
) -> str:
    pairs: list[tuple[str, str, str]] = [
        ("ㄱ", "ㅏ", "ㅗ"),
        ("ㅂ", "ㅏ", "ㅗ"),
        ("ㅅ", "ㅏ", "ㅗ"),
        ("ㅈ", "ㅏ", "ㅜ"),
        ("ㅎ", "ㅏ", "ㅜ"),
        ("ㅇ", "ㅏ", "ㅗ"),
    ]
    rows: list[PracticeRowSpec] = []
    for c_ch, v_vert, v_horiz in pairs:
        c = consonants_by_char[c_ch]
        vv = vowels_by_char[v_vert]
        vh = vowels_by_char[v_horiz]
        syl_v = _compose_cv(c["choIdx"], vv["jungIdx"])
        syl_h = _compose_cv(c["choIdx"], vh["jungIdx"])
        svg_v = render_cv_stroke_svg(strokes_map[c_ch], strokes_map[v_vert], "vertical", size_mm=14.0)
        svg_h = render_cv_stroke_svg(strokes_map[c_ch], strokes_map[v_horiz], "horizontal", size_mm=14.0)
        rows.append(
            _make_contrast_row(
                f"Contraste · {syl_v} (C + V) / {syl_h} (C / V)",
                syl_v,
                svg_v,
                syl_h,
                svg_h,
            )
        )

    cfg: HangulPracticeConfig = {
        "mode": "cv_drill",
        "drill_title": "Contraste de bloques: C + V frente a C / V",
        "drill_desc": (
            "En las casillas 1–5 la vocal va a la derecha de la consonante; en las casillas 6–10 va debajo. "
            "Comprueba la proporción equilibrada de cada bloque."
        ),
        "rows": rows,
        "mini_check_items": [
            {"prompt": "ㄱ + ㅏ →", "answer": "가"},
            {"prompt": "ㅂ + ㅗ →", "answer": "보"},
            {"prompt": "ㅅ + ㅜ →", "answer": "수"},
            {"prompt": "ㅎ + ㅗ →", "answer": "호"},
        ],
        "qr_url": URL_HANGUL_LAB,
        "qr_label": "Lab web",
    }
    return render_hangul_practice_page(cfg, _header("03 · Sílabas CV (Práctica)", 28))


def _build_vocab_pages(
    part1_words: list[dict[str, Any]],
    topik_items: list[dict[str, Any]],
) -> list[str]:
    topik_by_kr: dict[str, dict[str, Any]] = {item["krClean"]: item for item in topik_items}

    items_p29: list[VocabItemSpec] = [
        {"num": idx + 1, "kr": w["kr"], "es": w["es"]}
        for idx, w in enumerate(part1_words[:10])
    ]

    items_p30: list[VocabItemSpec] = [
        {"num": 11 + idx, "kr": w["kr"], "es": w["es"]}
        for idx, w in enumerate(part1_words[10:16])
    ]

    for offset, (kr, concise_es) in enumerate(EXTRA_TOPIK_WORDS):
        if kr not in topik_by_kr:
            raise ValueError(f"La palabra TOPIK 1 requerida '{kr}' no existe en data/topik1-vocab.json")
        if bool(topik_by_kr[kr].get("phoneticChange")):
            raise ValueError(f"La palabra '{kr}' tiene phoneticChange=True; se requiere palabra sin cambio fonético.")
        items_p30.append({"num": 17 + offset, "kr": kr, "es": concise_es})

    cfg_29: VocabPracticeConfig = {
        "intro_title": "Bloque 1 · Palabras 01–10",
        "intro_desc": "Lee en voz alta y escribe sílaba por sílaba usando solo el código Hangul.",
        "items": items_p29,
        "challenge_title": "Reto rápido de lectura (01–10)",
        "challenge_prompt": (
            "Tapa la columna izquierda, lee las palabras que trazaste y anota aquí dos palabras "
            "con su significado en español:"
        ),
        "qr_url": URL_HANGUL_CHECK,
        "qr_label": "Quiz web",
    }

    cfg_30: VocabPracticeConfig = {
        "intro_title": "Bloque 2 · Palabras 11–20",
        "intro_desc": "Completa las últimas 10 palabras reales sin consonante final (batchim) y afianza tu velocidad lectora.",
        "items": items_p30,
        "challenge_title": "Reto final de lectura (11–20)",
        "challenge_prompt": (
            "Elige dos palabras nuevas de esta página y escribe una nota breve en español para "
            "recordarlas sin mirar arriba:"
        ),
        "qr_url": URL_PRACTICA_QUIZ,
        "qr_label": "Quiz web",
    }

    return [
        render_vocab_practice_page(cfg_29, _header("04 · Primeras 20 palabras", 29)),
        render_vocab_practice_page(cfg_30, _header("04 · Primeras 20 palabras", 30)),
    ]


def _build_cheatsheet_page() -> str:
    cfg: CheatsheetConfig = {
        "title": "Resumen visual · El Código del Hangul (Parte 1)",
        "subtitle": (
            "Ten a mano esta hoja maestra con las 10 vocales básicas, las 14 consonantes básicas "
            "y las reglas de combinación C+V."
        ),
        "vowels_vertical": [
            {"char": "ㅏ", "hint": "a"},
            {"char": "ㅑ", "hint": "ia"},
            {"char": "ㅓ", "hint": "o abierta"},
            {"char": "ㅕ", "hint": "io abierta"},
            {"char": "ㅣ", "hint": "i"},
        ],
        "vowels_horizontal": [
            {"char": "ㅗ", "hint": "o cerrada"},
            {"char": "ㅛ", "hint": "io cerrada"},
            {"char": "ㅜ", "hint": "u"},
            {"char": "ㅠ", "hint": "iu"},
            {"char": "ㅡ", "hint": "u sonrisa"},
        ],
        "consonant_groups": [
            {
                "label": "Suaves básicas (1)",
                "items": [
                    {"char": "ㄱ", "hint": "g / k suave"},
                    {"char": "ㄴ", "hint": "n"},
                    {"char": "ㄷ", "hint": "d / t suave"},
                    {"char": "ㄹ", "hint": "r suave"},
                ],
            },
            {
                "label": "Suaves básicas (2)",
                "items": [
                    {"char": "ㅁ", "hint": "m"},
                    {"char": "ㅂ", "hint": "b / p suave"},
                    {"char": "ㅅ", "hint": "s suave"},
                    {"char": "ㅇ", "hint": "muda inicio"},
                ],
            },
            {
                "label": "Africada y fricativa",
                "items": [
                    {"char": "ㅈ", "hint": "ch suave"},
                    {"char": "ㅎ", "hint": "h aspirada"},
                ],
            },
            {
                "label": "Aspiradas (con aire)",
                "items": [
                    {"char": "ㅊ", "hint": "ch aire"},
                    {"char": "ㅋ", "hint": "k aire"},
                    {"char": "ㅌ", "hint": "t aire"},
                    {"char": "ㅍ", "hint": "p aire"},
                ],
            },
        ],
        "cv_rules": [
            {
                "label": "Bloque vertical",
                "formula": "C + V (lado a lado)",
                "example": "ㄱ + ㅏ = 가 · ㄴ + ㅣ = 니",
            },
            {
                "label": "Bloque horizontal",
                "formula": "C / V (arriba / abajo)",
                "example": "ㄱ + ㅗ = 고 · ㅅ + ㅜ = 수",
            },
            {
                "label": "ㅇ muda inicial",
                "formula": "ㅇ + V = solo vocal",
                "example": "ㅇ + ㅏ = 아 · ㅇ + ㅠ = 유",
            },
        ],
        "qr_url": URL_HANGUL_LEARN,
        "qr_label": "Guía web",
    }
    return render_cheatsheet_page(cfg, _header("05 · Resumen visual", 31))


def _build_mission_complete_page() -> str:
    cfg: MissionCompleteConfig = {
        "kicker": "CERTIFICADO DE COMPLETADO · PARTE 1",
        "title": "¡Misión cumplida! Ya lees Hangul básico",
        "subtitle": (
            "Has completado las 10 vocales básicas, las 14 consonantes básicas, 140 sílabas C+V "
            "y tus primeras 20 palabras reales sin inglés ni romanización."
        ),
        "stamp_label": "PARTE 1 · EL CÓDIGO COMPLETADO",
        "sns_handle": "@vamos.coreano",
        "sns_prompt": (
            "¿Terminaste este cuaderno? Sube una foto de tu página favorita o de este certificado "
            "y etiquétanos para celebrar tu progreso:"
        ),
        "qr_cards": [
            {
                "url": URL_HANGUL_LAB,
                "label": "Lab web",
                "desc": "Combina consonantes y vocales en el laboratorio interactivo.",
            },
            {
                "url": URL_PRACTICA_QUIZ,
                "label": "Quiz web",
                "desc": "Pon a prueba tu lectura rápida con retos interactivos.",
            },
            {
                "url": URL_RESOURCES,
                "label": "Más recursos",
                "desc": "Descarga guías gratuitas y avanza hacia la Parte 2.",
            },
        ],
    }
    return render_mission_complete_page(cfg, _header("06 · Misión cumplida", 32))


def build_pages() -> list[str]:
    """Assemble all 32 HTML page sections for Hangul Parte 1."""
    hangul_db = json.loads(HANGUL_DB_PATH.read_text(encoding="utf-8"))
    strokes_db = json.loads(STROKES_DB_PATH.read_text(encoding="utf-8"))
    topik_db = json.loads(TOPIK1_DB_PATH.read_text(encoding="utf-8"))

    strokes_map: dict[str, dict[str, Any]] = strokes_db["jamo"]

    vowels_part1 = [v for v in hangul_db["vowels"] if v.get("part") == 1]
    consonants_part1 = [c for c in hangul_db["consonants"] if c.get("part") == 1]

    if len(vowels_part1) != 10:
        raise ValueError(f"Se esperaban 10 vocales Parte 1, se encontraron {len(vowels_part1)}")
    if len(consonants_part1) != 14:
        raise ValueError(f"Se esperaban 14 consonantes Parte 1, se encontraron {len(consonants_part1)}")

    vowels_by_char = {v["char"]: v for v in vowels_part1}
    consonants_by_char = {c["char"]: c for c in consonants_part1}

    pages: list[str] = [
        _build_cover(),
        _build_intro(),
        *_build_vowel_pages(vowels_part1, consonants_by_char, strokes_map),
        *_build_consonant_pages(consonants_part1, vowels_by_char, strokes_map),
        _build_cv_matrix_page(
            consonants_part1,
            vowels_part1,
            consonants_by_char,
            vowels_by_char,
            strokes_map,
        ),
        _build_cv_drill_page(consonants_by_char, vowels_by_char, strokes_map),
        *_build_vocab_pages(hangul_db["practiceWords"]["part1"], topik_db["items"]),
        _build_cheatsheet_page(),
        _build_mission_complete_page(),
    ]

    if len(pages) != TOTAL_PAGES:
        raise RuntimeError(f"El cuaderno debe tener exactamente {TOTAL_PAGES} páginas, generó {len(pages)}")
    return pages


def build_hangul_part1(
    *,
    size: Literal["a4", "letter", "both"] = "both",
    preview: bool = False,
    preview_only: bool = False,
    engine: Literal["browser", "playwright"] = "browser",
) -> dict[str, dict[str, Any]]:
    """Build HTML previews and/or PDF deliverables for Hangul Parte 1."""
    pages_html = build_pages()
    sizes: list[Literal["a4", "letter"]] = ["a4", "letter"] if size == "both" else [size]
    results: dict[str, dict[str, Any]] = {}

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    for paper_size in sizes:
        doc_title = "Hangul · Parte 1: El Código | Vamos Coreano"
        html_doc = render_workbook_html(
            doc_title,
            pages_html,
            paper_size=paper_size,
            theme_class="theme-part1",
        )
        preview_path = PREVIEW_DIR / f"vamoscoreano_hangul_part1_{paper_size}_v1.html"
        preview_path.write_text(html_doc, encoding="utf-8")

        entry: dict[str, Any] = {
            "html": preview_path if preview or preview_only else None,
            "pdf": None,
            "pages": None,
        }

        if not preview_only:
            pdf_path = PDF_DIR / f"vamoscoreano_hangul_part1_{paper_size}_v1.pdf"
            render_pdf(preview_path, pdf_path, engine=engine)
            page_count = count_pdf_pages(pdf_path)
            if page_count != TOTAL_PAGES:
                raise RuntimeError(
                    f"Conteo de páginas inválido en {pdf_path}: {page_count} (esperado {TOTAL_PAGES})"
                )
            entry["pdf"] = pdf_path
            entry["pages"] = page_count

            if not preview and preview_path.is_file():
                preview_path.unlink()

        results[paper_size] = entry

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera los cuadernos PDF imprimibles de Vamos Coreano: Hangul Parte 1 (El Código)."
    )
    parser.add_argument(
        "--size",
        choices=("a4", "letter", "both"),
        default="both",
        help="Tamaño de papel a generar (por defecto: both).",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Conserva los HTML independientes en dist/preview/.",
    )
    parser.add_argument(
        "--preview-only",
        action="store_true",
        help="Genera solo los HTML de vista previa sin exportar PDF.",
    )
    parser.add_argument(
        "--engine",
        choices=("browser", "playwright"),
        default="browser",
        help="Motor de exportación PDF (por defecto: browser).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    results = build_hangul_part1(
        size=args.size,
        preview=args.preview,
        preview_only=args.preview_only,
        engine=args.engine,
    )
    for paper_size, info in results.items():
        html_info = f"HTML={info['html']}" if info["html"] else "HTML=omitido"
        if info["pdf"]:
            size_kb = info["pdf"].stat().st_size / 1024.0
            print(f"[{paper_size.upper()}] {html_info} | PDF={info['pdf']} ({info['pages']} págs, {size_kb:.1f} KB)")
        else:
            print(f"[{paper_size.upper()}] {html_info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
