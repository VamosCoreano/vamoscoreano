#!/usr/bin/env python3
"""
scripts/build_topik1_workbook.py
data/topik1-vocab.json -> Vamos Coreano TOPIK I 공식 워크북 PDF 자동 조판·빌드 스크립트

레이아웃 규격 (A4 가로 297x210mm = 좌·우 A5 세로 2페이지 펼침):
  - 1장: 화이트 잉크절약 표지 (Portada) + 60일 워크북 체크 트래커 (Mapa de práctica)
  - 2~61장 (60장 / A5 120쪽): Día 01 ~ Día 60 (하루 25단어 100% 커버)
      [좌측 A5] ① Escritura y pronunciación (5단어 · 십자 보조선 따라쓰기+백지)
               ② Conexión rápida (11문항 · 한↔스 매칭)
      [우측 A5] ③ Recuerdo activo (9문항 · 스→한 음절 수 네모칸 쓰기)
               ④ Completa en contexto (5문항 · 넓은 필기 빈칸 24~40mm x 6mm + 보기 박스)
               우상단 Fecha : ___ / ___ 기입란
  - 62~91장 (30장 / A5 60쪽): Solucionario (Día 01 ~ Día 60 깔끔한 정답지)

사용법:
  python scripts/build_topik1_workbook.py                        # 전권 60일 워크북 PDF 생성
  python scripts/build_topik1_workbook.py --days 1,2,28,47,52,60 # 특정 Day만 검수 생성
"""

from __future__ import annotations

import argparse
import html
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_JSON = ROOT_DIR / "data" / "topik1-vocab.json"
OUT_PDF_DIR = ROOT_DIR / "assets" / "pdf"

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

POS_SHORT = {
    "sustantivo": "sus.",
    "verbo": "v.",
    "adjetivo": "adj.",
    "adverbio": "adv.",
    "numeral": "num.",
    "particula": "part.",
    "pronombre": "pron.",
    "expresion": "expr.",
    "determinante": "det.",
    "interjeccion": "interj.",
}


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def find_browser() -> Path:
    for cand in CHROME_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError("Chrome 또는 Edge 실행 파일을 찾을 수 없습니다.")


def can_exact_cloze(item: dict) -> bool:
    clean = item["krClean"]
    ex = item["exKr"]
    if len(clean) >= 2 and clean in ex:
        return True
    if len(clean) == 1:
        pattern = rf"(?:^|\s){re.escape(clean)}(?:[\s,.?!]|은|는|이|가|을|를|의|에|도|요|야|$)"
        return bool(re.search(pattern, ex))
    return False


def cloze_blank_width_mm(clean: str) -> int:
    """정답 한글 음절 수에 비례해 필기하기 넉넉한 빈칸 폭(mm)을 계산합니다."""
    n = len(clean.replace(" ", ""))
    if n <= 2:
        return 24
    if n == 3:
        return 29
    if n == 4:
        return 34
    return 40


def make_cloze_sentence(item: dict) -> str:
    clean = item["krClean"]
    ex = item["exKr"]
    w_mm = cloze_blank_width_mm(clean)
    blank_html = f'<span class="cloze-blank" style="min-width:{w_mm}mm"></span>'

    if len(clean) >= 2 and clean in ex:
        idx = ex.index(clean)
        return esc(ex[:idx]) + blank_html + esc(ex[idx + len(clean) :])

    pattern = re.compile(rf"(^|\s)({re.escape(clean)})(?=[\s,.?!]|은|는|이|가|을|를|의|에|도|요|야|$)")
    match = pattern.search(ex)
    if match:
        start, end = match.span(2)
        return esc(ex[:start]) + blank_html + esc(ex[end:])

    return esc(ex)


def build_day_missions(day_num: int, day_items: list[dict]) -> dict:
    """하루 25단어를 결정론적으로 배분합니다: ②(11) + ③(9) + ④(5) = 25단어 100% 커버 + ①(5) 쓰기 워밍업."""
    rng = random.Random(day_num * 7919 + 42)

    # 1. Mission ④ (Cloze 5문항): 2음절 이상 exact match 최우선, 지나치게 긴 예문(>95자)은 가급적 후순위
    cloze_long_neat = [
        it for it in day_items
        if len(it["krClean"]) >= 2 and it["krClean"] in it["exKr"] and len(it["exEs"]) <= 92
    ]
    cloze_long_extra = [
        it for it in day_items
        if len(it["krClean"]) >= 2 and it["krClean"] in it["exKr"] and it not in cloze_long_neat
    ]
    cloze_short = [
        it for it in day_items
        if it not in cloze_long_neat and it not in cloze_long_extra and can_exact_cloze(it)
    ]
    rng.shuffle(cloze_long_neat)
    rng.shuffle(cloze_long_extra)
    rng.shuffle(cloze_short)
    cloze_pool = (cloze_long_neat + cloze_long_extra + cloze_short)[:5]
    cloze_ids = {it["id"] for it in cloze_pool}

    # 2. 나머지 20단어 -> Mission ②(매칭 11개) + Mission ③(능동 쓰기 9개)
    remaining = [it for it in day_items if it["id"] not in cloze_ids]
    # 6글자 이상 긴 표현이나 뜻이 아주 긴 항목은 매칭(②)에 배치해 ③의 네모칸 여유 확보
    long_rem = [
        it for it in remaining
        if len(it["krClean"].replace(" ", "")) >= 6 or len(it["es"]) >= 50
    ]
    normal_rem = [it for it in remaining if it not in long_rem]
    rng.shuffle(normal_rem)

    match_items = (long_rem + normal_rem)[:11]
    match_ids = {it["id"] for it in match_items}
    recall_items = [it for it in remaining if it["id"] not in match_ids]

    rng.shuffle(match_items)
    rng.shuffle(recall_items)

    # 매칭 우측 스페인어 셔플
    match_right = list(match_items)
    rng.shuffle(match_right)
    if sum(1 for a, b in zip(match_items, match_right) if a["id"] == b["id"]) > 2:
        rng.shuffle(match_right)
    letter_by_id = {it["id"]: chr(ord("a") + idx) for idx, it in enumerate(match_right)}

    # 3. Mission ① (쓰기 & 발음 집중 5단어): 발음 변화 단어 최우선 (5자 이하)
    phonetic_first = [
        it for it in day_items
        if it.get("phoneticChange") and len(it["krClean"].replace(" ", "")) <= 5
    ]
    other_write = [
        it for it in day_items
        if it not in phonetic_first and 2 <= len(it["krClean"].replace(" ", "")) <= 5
    ]
    fallback_write = [it for it in day_items if it not in phonetic_first and it not in other_write]
    write_items = (phonetic_first + other_write + fallback_write)[:5]

    cloze_bank = list(cloze_pool)
    rng.shuffle(cloze_bank)

    return {
        "write": write_items,
        "match_left": match_items,
        "match_right": match_right,
        "match_answers": letter_by_id,
        "recall": recall_items,
        "cloze": cloze_pool,
        "cloze_bank": cloze_bank,
    }


def render_grid_boxes(word_clean: str, trace: bool = False, box_class: str = "gbox") -> str:
    out = []
    for ch in word_clean:
        if ch == " ":
            out.append('<span class="gspace"></span>')
        else:
            ghost = f'<span class="ghost-ch" lang="ko">{esc(ch)}</span>' if trace else ""
            out.append(f'<span class="{box_class}">{ghost}</span>')
    return f'<span class="gword">{"".join(out)}</span>'


def build_css() -> str:
    return """
@page {
  size: 297mm 210mm;
  margin: 0;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}

html, body {
  width: 297mm;
  background: #FFFFFF;
  color: #0F172A;
  font-family: "Pretendard", "Noto Sans KR", "Noto Sans", "Malgun Gothic", sans-serif;
  line-height: 1.28;
}

.sheet {
  width: 297mm;
  height: 210mm;
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: 148.5mm 148.5mm;
  page-break-after: always;
  break-after: page;
  background: #FFFFFF;
}

.sheet:last-child {
  page-break-after: auto;
  break-after: auto;
}

.sheet::after {
  content: "";
  position: absolute;
  top: 7mm;
  bottom: 7mm;
  left: 148.5mm;
  width: 0;
  border-left: 0.35mm dashed #CBD5E1;
  pointer-events: none;
}

.fold-mark-top,
.fold-mark-bottom {
  position: absolute;
  left: 148.5mm;
  transform: translateX(-50%);
  width: 0.4mm;
  height: 4mm;
  background: #94A3B8;
}
.fold-mark-top { top: 1.5mm; }
.fold-mark-bottom { bottom: 1.5mm; }

.half-page {
  width: 148.5mm;
  height: 210mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
}

.half-left {
  padding: 8.5mm 11mm 8mm 12.5mm;
}

.half-right {
  padding: 8.5mm 12.5mm 8mm 11mm;
}

/* ==========================================================================
   [SHEET 1] 표지 (Portada) & 60일 연습 트래커 (Mapa de práctica)
   ========================================================================== */
.cover-page {
  justify-content: space-between;
  padding: 13mm 12mm 11mm 14mm;
}

.cover-watermark {
  position: absolute;
  right: 8mm;
  bottom: 24mm;
  font-size: 64pt;
  font-weight: 900;
  color: #FFF7ED;
  line-height: 1;
  letter-spacing: -0.04em;
  pointer-events: none;
  z-index: 0;
}

.cover-top {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 4mm;
  border-bottom: 0.5mm solid #0F172A;
}

.brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: 2.2mm;
  font-size: 10pt;
  font-weight: 800;
  color: #0F172A;
  letter-spacing: -0.02em;
}

.brand-mark {
  display: inline-grid;
  place-items: center;
  width: 7mm;
  height: 7mm;
  border-radius: 1.8mm;
  background: #F97316;
  color: #FFFFFF;
  font-size: 9pt;
  font-weight: 800;
}

.version-pill {
  padding: 1mm 2.8mm;
  border-radius: 99px;
  background: #FFF7ED;
  border: 0.3mm solid #FED7AA;
  color: #C2410C;
  font-size: 7.5pt;
  font-weight: 800;
  letter-spacing: 0.05em;
}

.cover-main {
  position: relative;
  z-index: 1;
  margin-top: 14mm;
  margin-bottom: auto;
}

.cover-eyebrow {
  font-size: 8.5pt;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #F97316;
  margin-bottom: 3mm;
}

.cover-title {
  font-size: 27pt;
  font-weight: 900;
  line-height: 1.05;
  letter-spacing: -0.035em;
  color: #0F172A;
  margin-bottom: 4mm;
}

.cover-title em {
  font-style: normal;
  color: #F97316;
}

.cover-accent-bar {
  width: 18mm;
  height: 1.3mm;
  border-radius: 99px;
  background: #2563EB;
  margin-bottom: 5mm;
}

.cover-sub {
  font-size: 9.8pt;
  font-weight: 600;
  line-height: 1.5;
  color: #334155;
  max-width: 108mm;
  margin-bottom: 9mm;
}

.cover-stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 2.5mm;
}

.cover-stat {
  padding: 3mm 3.5mm;
  border-radius: 2.2mm;
  border: 0.3mm solid #E2E8F0;
  background: #F8FAFC;
}

.cover-stat strong {
  display: block;
  font-size: 11.5pt;
  font-weight: 900;
  color: #0F172A;
  line-height: 1.15;
  margin-bottom: 0.5mm;
}

.cover-stat span {
  font-size: 7.1pt;
  font-weight: 600;
  color: #64748B;
}

.cover-bottom {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 4mm;
}

.cover-owner {
  display: flex;
  align-items: baseline;
  gap: 2.5mm;
  font-size: 8pt;
  font-weight: 700;
  color: #475569;
}

.cover-owner-line {
  flex: 1;
  border-bottom: 0.3mm solid #94A3B8;
  height: 1px;
}

.cover-foot {
  display: flex;
  justify-content: space-between;
  padding-top: 3mm;
  border-top: 0.3mm solid #E2E8F0;
  font-size: 7.2pt;
  color: #64748B;
}

.guide-box {
  padding: 2.5mm 3.2mm;
  border-radius: 2.2mm;
  background: #F8FAFC;
  border: 0.3mm solid #E2E8F0;
  margin-bottom: 2.8mm;
  font-size: 7pt;
  line-height: 1.45;
  color: #334155;
}

.guide-box strong {
  color: #0F172A;
}

.tracker-list {
  display: flex;
  flex-direction: column;
  gap: 1.5mm;
  flex: 1;
}

.tracker-row {
  display: grid;
  grid-template-columns: 7.5mm 1fr auto;
  align-items: center;
  gap: 2mm;
  padding: 1.8mm 2.4mm;
  border-radius: 1.8mm;
  border: 0.25mm solid #E2E8F0;
  background: #FFFFFF;
}

.tr-no {
  font-size: 7.2pt;
  font-weight: 800;
  color: #F97316;
  font-variant-numeric: tabular-nums;
}

.tr-info { min-width: 0; }

.tr-name {
  font-size: 7.8pt;
  font-weight: 800;
  color: #0F172A;
  line-height: 1.15;
}

.tr-range {
  font-size: 6.3pt;
  color: #64748B;
  font-variant-numeric: tabular-nums;
}

.tr-days {
  display: inline-flex;
  gap: 1.2mm;
}

.tr-day-chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 7.6mm;
  height: 5.4mm;
  border-radius: 1mm;
  border: 0.28mm solid #CBD5E1;
  background: #F8FAFC;
  font-size: 6pt;
  font-weight: 700;
  color: #475569;
  font-variant-numeric: tabular-nums;
}

/* ==========================================================================
   [BODY PAGES] 공통 헤더 & 푸터 (불필요한 알약 제거)
   ========================================================================== */
.pg-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 3mm;
  padding-bottom: 2mm;
  border-bottom: 0.45mm solid #0F172A;
  margin-bottom: 2.5mm;
  flex: none;
}

.pg-kicker {
  font-size: 6.5pt;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: #F97316;
  text-transform: uppercase;
  margin-bottom: 0.5mm;
}

.pg-title {
  font-size: 10.5pt;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: #0F172A;
  line-height: 1.15;
}

.day-pill {
  display: inline-block;
  padding: 0.7mm 2.5mm;
  border-radius: 99px;
  background: #FFF7ED;
  border: 0.3mm solid #FED7AA;
  color: #C2410C;
  font-size: 7.3pt;
  font-weight: 800;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.pg-fecha {
  display: inline-flex;
  align-items: baseline;
  gap: 1mm;
  font-size: 7.4pt;
  font-weight: 700;
  color: #475569;
  white-space: nowrap;
  flex: none;
}

.fecha-line {
  display: inline-block;
  width: 7mm;
  border-bottom: 0.3mm solid #94A3B8;
  height: 1px;
  transform: translateY(-0.3mm);
}

.pg-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 1.6mm;
  border-top: 0.25mm solid #E2E8F0;
  font-size: 6.5pt;
  color: #64748B;
  margin-top: 1.8mm;
  flex: none;
}

.pg-foot strong {
  color: #0F172A;
  font-weight: 700;
}

.pg-body {
  display: flex;
  flex-direction: column;
  gap: 2.5mm;
  flex: 1;
  min-height: 0;
}

/* 미션 섹션 헤더 (우측 알약 없음 — 깔끔한 번호 + 제목) */
.mission-head {
  display: flex;
  align-items: center;
  gap: 1.6mm;
  margin-bottom: 1.6mm;
}

.mission-num {
  display: inline-grid;
  place-items: center;
  width: 4.5mm;
  height: 4.5mm;
  border-radius: 50%;
  background: #0F172A;
  color: #FFFFFF;
  font-size: 6.8pt;
  font-weight: 800;
  flex: none;
}

.mission-title {
  font-size: 8.2pt;
  font-weight: 800;
  color: #0F172A;
  letter-spacing: -0.015em;
}

/* ==========================================================================
   [MISSION 1] Escritura y pronunciación (5단어 · 십자 보조선 쓰기 칸)
   ========================================================================== */
.write-list {
  display: flex;
  flex-direction: column;
  gap: 1.4mm;
}

.write-row {
  display: grid;
  grid-template-columns: 45mm 1fr;
  align-items: center;
  gap: 2mm;
  padding: 1.25mm 2mm;
  border-radius: 1.8mm;
  border: 0.25mm solid #E2E8F0;
  background: #FFFFFF;
}

.wr-model {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.wr-kr-line {
  display: flex;
  align-items: baseline;
  gap: 1.2mm;
  flex-wrap: wrap;
}

.wr-kr {
  font-size: 9.8pt;
  font-weight: 800;
  color: #0F172A;
}

.wr-pron {
  font-size: 6.7pt;
  font-weight: 700;
  color: #2563EB;
}

.wr-es {
  font-size: 6.6pt;
  color: #64748B;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.wr-grids {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 2.8mm;
}

.gword {
  display: inline-flex;
  align-items: center;
  gap: 0.7mm;
}

.gspace {
  display: inline-block;
  width: 1.8mm;
}

.gbox {
  position: relative;
  display: inline-grid;
  place-items: center;
  width: 7.4mm;
  height: 7.4mm;
  border: 0.3mm solid #94A3B8;
  border-radius: 0.8mm;
  background: #FFFFFF;
}

.gbox::before {
  content: "";
  position: absolute;
  left: 50%;
  top: 0.5mm;
  bottom: 0.5mm;
  border-left: 0.2mm dashed #E2E8F0;
}

.gbox::after {
  content: "";
  position: absolute;
  top: 50%;
  left: 0.5mm;
  right: 0.5mm;
  border-top: 0.2mm dashed #E2E8F0;
}

.gbox-sm {
  width: 6.2mm;
  height: 6.2mm;
}

.ghost-ch {
  position: relative;
  z-index: 1;
  font-size: 11.2pt;
  font-weight: 600;
  color: #CBD5E1;
  line-height: 1;
}

.gbox-sm .ghost-ch {
  font-size: 9.6pt;
}

/* ==========================================================================
   [MISSION 2] Conexión rápida (11문항 · 한 ↔ 스 매칭)
   ========================================================================== */
.match-box {
  border: 0.25mm solid #E2E8F0;
  border-radius: 2mm;
  padding: 1.2mm 2.2mm;
  background: #FFFFFF;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.match-row {
  display: grid;
  grid-template-columns: 7.2mm 34mm 3.8mm 10mm 3.8mm 1fr;
  align-items: center;
  gap: 1.1mm;
  min-height: 7.9mm;
  padding: 0.5mm 0;
  border-bottom: 0.2mm dashed #F1F5F9;
}

.match-row:last-child {
  border-bottom: 0;
}

.m-ans-slot {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 6.2mm;
  height: 5.2mm;
  border: 0.28mm solid #CBD5E1;
  border-radius: 0.8mm;
  background: #F8FAFC;
}

.m-left-word {
  display: flex;
  align-items: baseline;
  gap: 1.1mm;
  font-size: 8.6pt;
  font-weight: 800;
  color: #0F172A;
  min-width: 0;
}

.m-no {
  font-size: 6.4pt;
  font-weight: 700;
  color: #94A3B8;
  font-variant-numeric: tabular-nums;
}

.m-dot {
  display: block;
  width: 2.2mm;
  height: 2.2mm;
  border-radius: 50%;
  border: 0.35mm solid #64748B;
  background: #FFFFFF;
  margin: 0 auto;
}

.m-right-es {
  display: flex;
  align-items: baseline;
  gap: 1.1mm;
  font-size: 7.4pt;
  font-weight: 600;
  color: #1E293B;
  line-height: 1.15;
  min-width: 0;
}

.m-letter {
  font-size: 6.8pt;
  font-weight: 800;
  color: #2563EB;
  flex: none;
}

/* ==========================================================================
   [MISSION 3] Recuerdo activo (9문항 · 스 → 한 음절 수 네모칸)
   ========================================================================== */
.recall-list {
  display: flex;
  flex-direction: column;
  border: 0.25mm solid #E2E8F0;
  border-radius: 2mm;
  padding: 0.5mm 2.2mm;
  background: #FFFFFF;
}

.recall-row {
  display: grid;
  grid-template-columns: 5mm 1fr auto;
  align-items: center;
  gap: 1.5mm;
  min-height: 6.7mm;
  padding: 0.4mm 0;
  border-bottom: 0.2mm solid #F1F5F9;
}

.recall-row:last-child {
  border-bottom: 0;
}

.rc-num {
  font-size: 6.6pt;
  font-weight: 800;
  color: #94A3B8;
  font-variant-numeric: tabular-nums;
}

.rc-es-wrap {
  display: flex;
  align-items: baseline;
  gap: 1.2mm;
  min-width: 0;
}

.rc-es {
  font-size: 7.7pt;
  font-weight: 700;
  color: #0F172A;
  line-height: 1.15;
}

.rc-pos {
  font-size: 6pt;
  font-weight: 700;
  color: #64748B;
  flex: none;
}

.rbox {
  display: inline-block;
  width: 5.5mm;
  height: 5.5mm;
  border: 0.3mm solid #94A3B8;
  border-radius: 0.75mm;
  background: #FFFFFF;
}

/* ==========================================================================
   [MISSION 4] Completa en contexto (넓고 쾌적한 필기 빈칸!)
   ========================================================================== */
.word-bank {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 1.4mm;
  padding: 1.5mm 2.4mm;
  border-radius: 1.8mm;
  background: #F8FAFC;
  border: 0.28mm solid #CBD5E1;
  margin-bottom: 1.6mm;
}

.wb-label {
  font-size: 7pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #2563EB;
  margin-right: 0.8mm;
}

.wb-chip {
  padding: 0.45mm 2.3mm;
  border-radius: 99px;
  background: #FFFFFF;
  border: 0.25mm solid #CBD5E1;
  font-size: 8.6pt;
  font-weight: 800;
  color: #0F172A;
}

.cloze-list {
  display: flex;
  flex-direction: column;
  gap: 1.5mm;
}

.cloze-item {
  display: grid;
  grid-template-columns: 4.5mm 1fr;
  gap: 1.1mm;
  padding: 1.4mm 2mm 1.3mm;
  border-radius: 1.8mm;
  border: 0.24mm solid #E2E8F0;
  background: #FFFFFF;
}

.cl-no {
  font-size: 7pt;
  font-weight: 800;
  color: #F97316;
  padding-top: 1.2mm;
}

.cl-kr {
  font-size: 8.1pt;
  font-weight: 600;
  color: #0F172A;
  line-height: 1.82;
  margin-bottom: 0.5mm;
}

/* 학생들이 볼펜·애플펜슬로 여유롭게 적을 수 있는 6mm 높이 x 24~40mm 폭 필기 빈칸 */
.cloze-blank {
  display: inline-block;
  min-width: 26mm;
  height: 5.8mm;
  border-bottom: 0.45mm solid #2563EB;
  border-left: 0.2mm solid #DBEAFE;
  border-right: 0.2mm solid #DBEAFE;
  border-top: 0.2mm solid #DBEAFE;
  background: #F8FBFF;
  border-radius: 0.9mm 0.9mm 0 0;
  margin: 0 1mm;
  vertical-align: -1.1mm;
}

.cl-es {
  font-size: 6.7pt;
  color: #64748B;
  line-height: 1.2;
}

/* 우측 페이지 긴 문장 자동 미세 보정 (60일 전권 넘침 0% 방어) */
.pg-body.is-dense-right {
  gap: 1.8mm;
}

.pg-body.is-dense-right .recall-row {
  min-height: 6.1mm;
  padding: 0.3mm 0;
}

.pg-body.is-dense-right .rbox {
  width: 5.1mm;
  height: 5.1mm;
}

.pg-body.is-dense-right .cloze-list {
  gap: 1.1mm;
}

.pg-body.is-dense-right .cloze-item {
  padding: 1mm 1.8mm;
}

.pg-body.is-dense-right .cl-kr {
  font-size: 7.7pt;
  line-height: 1.65;
}

.pg-body.is-dense-right .cloze-blank {
  height: 5.1mm;
  vertical-align: -0.9mm;
}

.pg-body.is-dense-right .cl-es {
  font-size: 6.3pt;
  line-height: 1.15;
}

/* ==========================================================================
   [SOLUCIONARIO] 깔끔한 정답지 (포인트 표기 및 Consejo 제거)
   ========================================================================== */
.sol-section {
  padding: 2.4mm 3mm;
  border-radius: 2mm;
  border: 0.25mm solid #E2E8F0;
  background: #FFFFFF;
}

.sol-title {
  font-size: 7.8pt;
  font-weight: 800;
  color: #1D4ED8;
  margin-bottom: 1.8mm;
  padding-bottom: 1mm;
  border-bottom: 0.25mm solid #E2E8F0;
}

.sol-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.2mm 3.5mm;
}

.sol-row {
  display: flex;
  align-items: baseline;
  gap: 1.4mm;
  font-size: 7.6pt;
  line-height: 1.3;
}

.sol-no {
  font-weight: 800;
  color: #64748B;
  font-variant-numeric: tabular-nums;
  min-width: 4.5mm;
}

.sol-val {
  font-weight: 800;
  color: #0F172A;
}

.sol-sub {
  font-size: 6.7pt;
  color: #64748B;
}

.sol-cloze-list {
  display: flex;
  flex-direction: column;
  gap: 1.6mm;
}

.sol-cloze-row {
  font-size: 7.5pt;
  line-height: 1.35;
  color: #334155;
}

.sol-cloze-row b {
  color: #1D4ED8;
  font-weight: 800;
}
"""


def render_cover_and_tracker(db: dict) -> str:
    meta = db["meta"]
    version = meta.get("version", "1.0")
    themes = db["themes"]

    tracker_rows = []
    for th in themes:
        d_start, d_end = th["days"]
        r_start, r_end = th["range"]
        chips = "".join(f'<span class="tr-day-chip">D{d:02d}</span>' for d in range(d_start, d_end + 1))
        p_start = (d_start - 1) * 2 + 1
        p_end = d_end * 2
        tracker_rows.append(
            f"""
            <div class="tracker-row">
              <span class="tr-no">{th['id']:02d}</span>
              <div class="tr-info">
                <div class="tr-name">{esc(th['name'])}</div>
                <div class="tr-range">#{r_start}–{r_end} · Pág. {p_start:03d}–{p_end:03d}</div>
              </div>
              <div class="tr-days">{chips}</div>
            </div>"""
        )

    return f"""
    <section class="sheet">
      <span class="fold-mark-top"></span>
      <span class="fold-mark-bottom"></span>

      <!-- LEFT A5: PORTADA -->
      <div class="half-page cover-page">
        <div class="cover-watermark" lang="ko">연습</div>

        <div class="cover-top">
          <div class="brand-lockup">
            <span class="brand-mark" lang="ko">한</span>
            <span>Vamos Coreano</span>
          </div>
          <span class="version-pill">V {esc(version)}</span>
        </div>

        <div class="cover-main">
          <div class="cover-eyebrow">TOPIK I · Niveles 1 y 2 (A1–A2)</div>
          <h1 class="cover-title">Cuaderno de<br>Práctica <em>1500</em></h1>
          <div class="cover-accent-bar"></div>
          <p class="cover-sub">
            Entrena activamente las 1.500 palabras esenciales del TOPIK I en 60 días: escritura en cuadrícula,
            asociación rápida, recuerdo activo en Hangul y práctica en contexto real.
          </p>

          <div class="cover-stats">
            <div class="cover-stat">
              <strong>60 días</strong>
              <span>1 hoja A4 por día · 25 palabras</span>
            </div>
            <div class="cover-stat">
              <strong>4 actividades</strong>
              <span>Escritura · Unión · Recuerdo · Contexto</span>
            </div>
            <div class="cover-stat">
              <strong>1.500</strong>
              <span>Cobertura 100% del vocabulario</span>
            </div>
            <div class="cover-stat">
              <strong>Solucionario</strong>
              <span>Respuestas completas al final</span>
            </div>
          </div>
        </div>

        <div class="cover-bottom">
          <div class="cover-owner">
            <span>Estudiante:</span>
            <span class="cover-owner-line"></span>
          </div>
          <div class="cover-foot">
            <span>© 2026 Vamos Coreano</span>
            <span>vamoscoreano.com</span>
          </div>
        </div>
      </div>

      <!-- RIGHT A5: MAPA DE PRÁCTICA -->
      <div class="half-page half-right">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">Plan de práctica · 60 días</div>
            <div class="pg-title">Mapa de ejercicios</div>
          </div>
        </header>

        <div class="guide-box">
          <strong>Rutina recomendada:</strong> después de repasar el vocabulario del día, completa las 4 actividades de
          esta hoja sin mirar el libro. Al terminar, corrige tus respuestas con el <strong>Solucionario</strong> del
          final y repasa en 3 días las palabras que te costaron más.
        </div>

        <div class="tracker-list">
          {''.join(tracker_rows)}
        </div>

        <footer class="pg-foot">
          <span><strong>Vamos Coreano</strong> · Cuaderno TOPIK I · V {esc(version)}</span>
          <span>Índice</span>
        </footer>
      </div>
    </section>"""


def calc_right_density(missions: dict) -> int:
    """우측 페이지(③ 9문항 + ④ 5문항)의 예상 텍스트 부하를 계산해 밀집 페이지를 자동 보정합니다."""
    score = 0
    for it in missions["recall"]:
        if len(it["es"]) > 38:
            score += 2
    for it in missions["cloze"]:
        score += len(it["exKr"]) + len(it["exEs"])
        if len(it["exKr"]) >= 24:
            score += 45
        if len(it["exEs"]) >= 64:
            score += 45
    return score


def render_workbook_sheet(day_num: int, day_items: list[dict], missions: dict, version: str) -> tuple[str, bool]:
    first = day_items[0]
    theme_id = first["themeId"]
    theme_name = first["theme"]
    part_num = first["part"]

    # Mission ① (5 words)
    write_rows = []
    for it in missions["write"]:
        clean = it["krClean"]
        pron_html = f'<span class="wr-pron">[{esc(it["pron"])}]</span>' if it.get("phoneticChange") else ""
        char_len = len(clean.replace(" ", ""))
        if char_len <= 4:
            grids = render_grid_boxes(clean, trace=True) + render_grid_boxes(clean, trace=False)
        else:
            grids = render_grid_boxes(clean, trace=True, box_class="gbox gbox-sm") + render_grid_boxes(
                clean, trace=False, box_class="gbox gbox-sm"
            )
        write_rows.append(
            f"""
            <div class="write-row">
              <div class="wr-model">
                <div class="wr-kr-line">
                  <span class="wr-kr" lang="ko">{esc(it['kr'])}</span>
                  {pron_html}
                </div>
                <span class="wr-es">{esc(it['es'])}</span>
              </div>
              <div class="wr-grids">{grids}</div>
            </div>"""
        )

    # Mission ② (11 pairs)
    match_rows = []
    for idx, (left_it, right_it) in enumerate(zip(missions["match_left"], missions["match_right"]), start=1):
        letter = chr(ord("a") + idx - 1)
        match_rows.append(
            f"""
            <div class="match-row">
              <span class="m-ans-slot"></span>
              <span class="m-left-word"><span class="m-no">{idx:02d}</span><span lang="ko">{esc(left_it['kr'])}</span></span>
              <span class="m-dot"></span>
              <span></span>
              <span class="m-dot"></span>
              <span class="m-right-es"><span class="m-letter">{letter}.</span><span>{esc(right_it['es'])}</span></span>
            </div>"""
        )

    # Mission ③ (9 active recall)
    recall_rows = []
    for idx, it in enumerate(missions["recall"], start=1):
        pos_abbr = POS_SHORT.get(it["pos"], "")
        boxes = render_grid_boxes(it["krClean"], trace=False, box_class="rbox")
        recall_rows.append(
            f"""
            <div class="recall-row">
              <span class="rc-num">{idx:02d}</span>
              <div class="rc-es-wrap">
                <span class="rc-es">{esc(it['es'])}</span>
                <span class="rc-pos">({esc(pos_abbr)})</span>
              </div>
              <div>{boxes}</div>
            </div>"""
        )

    # Mission ④ (5 Cloze sentences with generous writing blanks)
    bank_chips = "".join(f'<span class="wb-chip" lang="ko">{esc(it["krClean"])}</span>' for it in missions["cloze_bank"])
    cloze_rows = []
    for idx, it in enumerate(missions["cloze"], start=1):
        masked_kr = make_cloze_sentence(it)
        cloze_rows.append(
            f"""
            <div class="cloze-item">
              <span class="cl-no">{idx}.</span>
              <div>
                <div class="cl-kr" lang="ko">{masked_kr}</div>
                <div class="cl-es">{esc(it['exEs'])}</div>
              </div>
            </div>"""
        )

    # 하단 오답 박스 제거로 v1.0 전 60일이 축소 없이 100% 균일 규격으로 여유롭게 배치됨 (향후 초장문 추가 대비 안전망 유지)
    is_dense_right = calc_right_density(missions) >= 1200
    right_body_cls = "pg-body is-dense-right" if is_dense_right else "pg-body"

    p_left = (day_num - 1) * 2 + 1
    p_right = day_num * 2

    html_sheet = f"""
    <section class="sheet">
      <span class="fold-mark-top"></span>
      <span class="fold-mark-bottom"></span>

      <!-- LEFT A5: Mission ① + Mission ② -->
      <div class="half-page half-left">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">Cuaderno de práctica · Tema {theme_id:02d} (Parte {part_num})</div>
            <div class="pg-title">{esc(theme_name)}</div>
          </div>
          <span class="day-pill">DÍA {day_num:02d}</span>
        </header>

        <div class="pg-body">
          <div class="mission-block">
            <div class="mission-head">
              <span class="mission-num">1</span>
              <span class="mission-title">Escritura y pronunciación</span>
            </div>
            <div class="write-list">
              {''.join(write_rows)}
            </div>
          </div>

          <div class="mission-block" style="flex:1;display:flex;flex-direction:column;">
            <div class="mission-head">
              <span class="mission-num">2</span>
              <span class="mission-title">Conexión rápida (Coreano ↔ Español)</span>
            </div>
            <div class="match-box">
              {''.join(match_rows)}
            </div>
          </div>
        </div>

        <footer class="pg-foot">
          <span><strong>Vamos Coreano</strong> · Cuaderno TOPIK I · V {esc(version)}</span>
          <span>Pág. {p_left:03d}</span>
        </footer>
      </div>

      <!-- RIGHT A5: Mission ③ + Mission ④ -->
      <div class="half-page half-right">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">DÍA {day_num:02d} · Práctica activa y contexto</div>
            <div class="pg-title">{esc(theme_name)}</div>
          </div>
          <span class="pg-fecha">Fecha: <span class="fecha-line"></span> / <span class="fecha-line"></span></span>
        </header>

        <div class="{right_body_cls}">
          <div class="mission-block">
            <div class="mission-head">
              <span class="mission-num">3</span>
              <span class="mission-title">Recuerdo activo (Escribe en Hangul)</span>
            </div>
            <div class="recall-list">
              {''.join(recall_rows)}
            </div>
          </div>

          <div class="mission-block">
            <div class="mission-head">
              <span class="mission-num">4</span>
              <span class="mission-title">Completa en contexto</span>
            </div>
            <div class="word-bank">
              <span class="wb-label">Banco:</span>
              {bank_chips}
            </div>
            <div class="cloze-list">
              {''.join(cloze_rows)}
            </div>
          </div>
        </div>

        <footer class="pg-foot">
          <span>Solucionario al final del cuaderno</span>
          <span>Pág. {p_right:03d}</span>
        </footer>
      </div>
    </section>"""
    return html_sheet, is_dense_right


def render_solution_sheets(day_records: list[tuple[int, list[dict], dict]], version: str) -> str:
    """2개 Day씩 묶어 A4 가로 1장(좌 A5 / 우 A5)으로 정답지를 생성합니다 (포인트 표기·Consejo 없음)."""

    def render_half(side_class: str, rec: tuple[int, list[dict], dict] | None, sol_no: int) -> str:
        if rec is None:
            return f'<div class="half-page {side_class}"></div>'
        day_num, day_items, missions = rec
        theme_name = day_items[0]["theme"]

        m2_rows = []
        for idx, it in enumerate(missions["match_left"], start=1):
            ans_letter = missions["match_answers"][it["id"]]
            m2_rows.append(
                f'<div class="sol-row"><span class="sol-no">{idx:02d}.</span><span class="sol-val">{ans_letter}</span><span class="sol-sub">(<span lang="ko">{esc(it["kr"])}</span>)</span></div>'
            )

        m3_rows = []
        for idx, it in enumerate(missions["recall"], start=1):
            pron = f' [{esc(it["pron"])}]' if it.get("phoneticChange") else ""
            m3_rows.append(
                f'<div class="sol-row"><span class="sol-no">{idx:02d}.</span><span class="sol-val" lang="ko">{esc(it["krClean"])}</span><span class="sol-sub">{pron}</span></div>'
            )

        m4_rows = []
        for idx, it in enumerate(missions["cloze"], start=1):
            m4_rows.append(
                f'<div class="sol-cloze-row"><b>{idx}. <span lang="ko">{esc(it["krClean"])}</span></b> — <span lang="ko">{esc(it["exKr"])}</span></div>'
            )

        return f"""
        <div class="half-page {side_class}">
          <header class="pg-head">
            <div>
              <div class="pg-kicker">Solucionario · Día {day_num:02d}</div>
              <div class="pg-title">{esc(theme_name)}</div>
            </div>
          </header>

          <div class="pg-body">
            <div class="sol-section">
              <div class="sol-title">② Conexión rápida</div>
              <div class="sol-grid-2">{''.join(m2_rows)}</div>
            </div>

            <div class="sol-section">
              <div class="sol-title">③ Recuerdo activo</div>
              <div class="sol-grid-2">{''.join(m3_rows)}</div>
            </div>

            <div class="sol-section">
              <div class="sol-title">④ Completa en contexto</div>
              <div class="sol-cloze-list">{''.join(m4_rows)}</div>
            </div>
          </div>

          <footer class="pg-foot">
            <span><strong>Vamos Coreano</strong> · Solucionario TOPIK I · V {esc(version)}</span>
            <span>Sol. {sol_no:02d}</span>
          </footer>
        </div>"""

    sheets = []
    for i in range(0, len(day_records), 2):
        left_rec = day_records[i]
        right_rec = day_records[i + 1] if i + 1 < len(day_records) else None
        sheets.append(
            f"""
            <section class="sheet">
              <span class="fold-mark-top"></span>
              <span class="fold-mark-bottom"></span>
              {render_half("half-left", left_rec, i + 1)}
              {render_half("half-right", right_rec, i + 2)}
            </section>"""
        )
    return "".join(sheets)


def render_pdf(browser_exe: Path, html_path: Path, pdf_path: Path, profile_dir: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    profile_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(browser_exe),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-pdf-header-footer",
        f"--user-data-dir={profile_dir}",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"PDF 생성 실패 (code={proc.returncode}): {proc.stderr}")


def count_pdf_pages(pdf_path: Path) -> int:
    raw = pdf_path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page(?!s)\b", raw))


def parse_days_arg(days_str: str, max_day: int) -> list[int]:
    if days_str.lower() == "all":
        return list(range(1, max_day + 1))
    result: list[int] = []
    for part in days_str.split(","):
        part = part.strip()
        if "-" in part:
            s, e = part.split("-", 1)
            result.extend(range(int(s), int(e) + 1))
        elif part:
            result.append(int(part))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Vamos Coreano TOPIK I 1500 공식 워크북 PDF 생성기")
    parser.add_argument("--data", type=Path, default=DATA_JSON)
    parser.add_argument("--days", type=str, default="all", help="all 또는 예: 1,2,28,47,52,60")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--no-cover", action="store_true")
    parser.add_argument("--no-solutions", action="store_true")
    parser.add_argument("--profile-dir", type=Path, default=None)
    args = parser.parse_args()

    db = json.loads(args.data.read_text(encoding="utf-8"))
    version = db["meta"].get("version", "1.0")
    max_day = db["meta"].get("totalDays", 60)
    target_days = parse_days_arg(args.days, max_day)

    by_day: dict[int, list[dict]] = {}
    for it in db["items"]:
        by_day.setdefault(it["day"], []).append(it)

    sheets: list[str] = []
    if not args.no_cover:
        sheets.append(render_cover_and_tracker(db))

    day_records: list[tuple[int, list[dict], dict]] = []
    dense_cnt = 0
    for d in target_days:
        if d not in by_day:
            continue
        missions = build_day_missions(d, by_day[d])
        sheet_html, is_dense = render_workbook_sheet(d, by_day[d], missions, version)
        sheets.append(sheet_html)
        day_records.append((d, by_day[d], missions))
        if is_dense:
            dense_cnt += 1

    if not args.no_solutions:
        sheets.append(render_solution_sheets(day_records, version))

    full_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>TOPIK I · Cuaderno de Práctica 1500 (V {esc(version)}) | Vamos Coreano</title>
  <style>{build_css()}</style>
</head>
<body>
{''.join(sheets)}
</body>
</html>
"""

    out_pdf = args.out or (OUT_PDF_DIR / f"TOPIK1_Cuaderno_Practica_1500_v{version}.pdf")
    sol_sheets = 0 if args.no_solutions else (len(day_records) + 1) // 2
    expected_sheets = (0 if args.no_cover else 1) + len(day_records) + sol_sheets

    browser = find_browser()
    print(f"[INFO] PDF 엔진: {browser}")
    print(f"[INFO] 대상 Day: {len(day_records)}일 | 예상 A4 시트: {expected_sheets}장 | 우측 밀도 보정: {dense_cnt}일")

    with tempfile.TemporaryDirectory(prefix="vc_wb_prod_") as tmpdir:
        tmp = Path(tmpdir)
        html_file = tmp / "topik1_workbook.html"
        html_file.write_text(full_html, encoding="utf-8")
        profile = args.profile_dir or (tmp / "chrome_profile")
        render_pdf(browser, html_file, out_pdf, profile)

    actual_sheets = count_pdf_pages(out_pdf)
    size_mb = out_pdf.stat().st_size / (1024 * 1024)
    display_path = out_pdf.relative_to(ROOT_DIR) if out_pdf.resolve().is_relative_to(ROOT_DIR.resolve()) else out_pdf
    print(f"[OK] 생성 완료: {display_path} ({size_mb:.2f} MB, A4 {actual_sheets}장 / A5 {actual_sheets * 2}쪽)")

    if actual_sheets != expected_sheets:
        print(f"[WARN] 예상 페이지({expected_sheets})와 실제 페이지({actual_sheets})가 다릅니다!")
        return 1

    print("[PASS] 페이지 수 100% 일치 (빈 페이지·넘침 0건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
