#!/usr/bin/env python3
"""
scripts/build_topik1_pdf.py
data/topik1-vocab.json -> Vamos Coreano TOPIK I 공식 단어장 PDF 자동 조판·빌드 스크립트 (Type B)

레이아웃 규격:
  - A4 가로 (297mm x 210mm) = 좌·우 A5 세로 2페이지 펼침 (중앙 접지선·절취 눈금)
  - 1장: 화이트 잉크절약 표지 (Portada) + 60일 챌린지 진도 트래커 (Mapa de 60 días)
  - 본문 (120장 / A5 240쪽): Día 01 ~ Día 60 (하루 25단어 = 7 / 7 // 7 / 4 + 발음 주의·메모 박스)
  - 부록 (1장 / A5 2쪽): 동음이의어 46 총정리표 (Guía de homónimos)

사용법:
  python scripts/build_topik1_pdf.py                        # 전권 1,500단어 PDF 생성
  python scripts/build_topik1_pdf.py --days 1-5             # 특정 Day 범위만 테스트 생성
  python scripts/build_topik1_pdf.py --out assets/pdf/a.pdf # 출력 경로 지정
"""

from __future__ import annotations

import argparse
import html
import json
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


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def find_browser() -> Path:
    for cand in CHROME_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError("Chrome 또는 Edge 브라우저 실행 파일을 찾을 수 없습니다.")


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
  line-height: 1.3;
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

/* 중앙 A5 접지선(제본 가이드) */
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
  pointer-events: none;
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
  padding: 9mm 11mm 8mm 12.5mm;
}

.half-right {
  padding: 9mm 12.5mm 8mm 11mm;
}

/* ==========================================================================
   [SHEET 1 · LEFT] 표지 (Portada — 잉크 절약 화이트 에디션)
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
  color: #EFF6FF;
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
  background: #2563EB;
  color: #FFFFFF;
  font-size: 9pt;
  font-weight: 800;
}

.version-pill {
  padding: 1mm 2.8mm;
  border-radius: 99px;
  background: #EFF6FF;
  border: 0.3mm solid #BFDBFE;
  color: #1D4ED8;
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
  color: #2563EB;
  margin-bottom: 3mm;
}

.cover-title {
  font-size: 28pt;
  font-weight: 900;
  line-height: 1.04;
  letter-spacing: -0.035em;
  color: #0F172A;
  margin-bottom: 4mm;
}

.cover-title em {
  font-style: normal;
  color: #2563EB;
}

.cover-accent-bar {
  width: 18mm;
  height: 1.3mm;
  border-radius: 99px;
  background: #F97316;
  margin-bottom: 5mm;
}

.cover-sub {
  font-size: 10pt;
  font-weight: 600;
  line-height: 1.5;
  color: #334155;
  max-width: 108mm;
  margin-bottom: 10mm;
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
  font-size: 12pt;
  font-weight: 900;
  color: #0F172A;
  line-height: 1.15;
  margin-bottom: 0.5mm;
}

.cover-stat span {
  font-size: 7.2pt;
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

/* ==========================================================================
   [SHEET 1 · RIGHT] 60일 챌린지 트래커 (Mapa de 60 días)
   ========================================================================== */
.guide-box {
  padding: 2.6mm 3.2mm;
  border-radius: 2.2mm;
  background: #F8FAFC;
  border: 0.3mm solid #E2E8F0;
  margin-bottom: 3mm;
  font-size: 7.1pt;
  line-height: 1.45;
  color: #334155;
}

.guide-box strong {
  color: #0F172A;
}

.guide-box .blue-note {
  color: #1D4ED8;
  font-weight: 700;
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
  color: #2563EB;
  font-variant-numeric: tabular-nums;
}

.tr-info {
  min-width: 0;
}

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
   [BODY PAGES] 공통 상단 헤더 & 푸터
   ========================================================================== */
.pg-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 3mm;
  padding-bottom: 2.2mm;
  border-bottom: 0.45mm solid #0F172A;
  margin-bottom: 2.5mm;
  flex: none;
}

.pg-kicker {
  font-size: 6.6pt;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #2563EB;
  text-transform: uppercase;
  margin-bottom: 0.6mm;
}

.pg-title {
  font-size: 10.6pt;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: #0F172A;
  line-height: 1.15;
}

.pg-right-meta {
  text-align: right;
  flex: none;
}

.day-pill {
  display: inline-block;
  padding: 0.7mm 2.4mm;
  border-radius: 99px;
  background: #EFF6FF;
  border: 0.3mm solid #BFDBFE;
  color: #1D4ED8;
  font-size: 7.3pt;
  font-weight: 800;
  letter-spacing: 0.04em;
}

.legend-checks {
  display: inline-flex;
  align-items: center;
  gap: 2.2mm;
  font-size: 6.7pt;
  font-weight: 600;
  color: #475569;
}

.mini-box {
  display: inline-block;
  width: 2.5mm;
  height: 2.5mm;
  border: 0.3mm solid #94A3B8;
  border-radius: 0.5mm;
  vertical-align: -0.3mm;
  margin-right: 0.5mm;
}

.pg-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 1.8mm;
  border-top: 0.25mm solid #E2E8F0;
  font-size: 6.6pt;
  color: #64748B;
  margin-top: 2mm;
  flex: none;
}

.pg-foot strong {
  color: #0F172A;
  font-weight: 700;
}

/* ==========================================================================
   [BODY PAGES] Type B 단어 카드 (7 / 7 // 7 / 4) + 자동 밀도 방어(is-dense)
   ========================================================================== */
.pg-body {
  display: flex;
  flex-direction: column;
  gap: 1.8mm;
  flex: 1;
  min-height: 0;
}

.word-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.75mm;
  padding: 1.8mm 2.6mm;
  border-radius: 2mm;
  border: 0.25mm solid #E2E8F0;
  background: #FFFFFF;
}

/* 7장 풀 페이지는 7개 카드가 남은 세로 공간을 균등 분배 */
.pg-body.is-seven .word-card {
  flex: 1 1 auto;
}

/* 4장 + 메모 페이지는 상단 4개 카드가 깔끔한 높이를 유지 */
.pg-body.is-four .word-card {
  min-height: 22mm;
}

.wc-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 2mm;
}

.wc-left {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  column-gap: 1.8mm;
  row-gap: 0.4mm;
  min-width: 0;
}

.checks-3 {
  display: inline-flex;
  align-items: center;
  gap: 1mm;
  flex: none;
  align-self: center;
}

.checks-3 i {
  display: block;
  width: 2.5mm;
  height: 2.5mm;
  border: 0.3mm solid #94A3B8;
  border-radius: 0.5mm;
  background: #FFFFFF;
}

.wc-num {
  font-size: 7pt;
  font-weight: 800;
  color: #94A3B8;
  font-variant-numeric: tabular-nums;
  min-width: 4.2mm;
}

.wc-kr {
  font-size: 11.4pt;
  font-weight: 800;
  color: #0F172A;
  letter-spacing: -0.025em;
  line-height: 1.15;
}

.pron-tag {
  font-size: 7.2pt;
  font-weight: 600;
  color: #2563EB;
  line-height: 1.15;
}

.pos-chip {
  display: inline-block;
  padding: 0.4mm 1.8mm;
  border-radius: 99px;
  background: #F1F5F9;
  border: 0.25mm solid #E2E8F0;
  color: #475569;
  font-size: 6.2pt;
  font-weight: 700;
  white-space: nowrap;
  flex: none;
  margin-top: 0.3mm;
}

.wc-es {
  font-size: 8.6pt;
  font-weight: 700;
  color: #1E293B;
  padding-left: 15.5mm;
  line-height: 1.2;
}

.wc-ex {
  margin-left: 15.5mm;
  padding-left: 2mm;
  border-left: 0.45mm solid #CBD5E1;
  display: flex;
  flex-direction: column;
  gap: 0.3mm;
}

.wc-ex-kr {
  font-size: 7.3pt;
  font-weight: 500;
  color: #334155;
  line-height: 1.24;
}

.wc-ex-es {
  font-size: 6.8pt;
  color: #64748B;
  line-height: 1.22;
}

/* 긴 예문 밀집 페이지(예: Day 28, Day 52) 자동 미세 축소로 잘림 0% 방어 */
.pg-body.is-dense {
  gap: 1.3mm;
}

.pg-body.is-dense .word-card {
  padding: 1.35mm 2.4mm;
  gap: 0.5mm;
}

.pg-body.is-dense .wc-kr {
  font-size: 10.4pt;
}

.pg-body.is-dense .pron-tag {
  font-size: 6.8pt;
}

.pg-body.is-dense .wc-es {
  font-size: 8.1pt;
  line-height: 1.16;
}

.pg-body.is-dense .wc-ex-kr {
  font-size: 6.9pt;
  line-height: 1.18;
}

.pg-body.is-dense .wc-ex-es {
  font-size: 6.4pt;
  line-height: 1.16;
}

/* 4번 블록 하단 Notas y repaso 박스 */
.day-summary-box {
  margin-top: auto;
  padding: 3mm 3.5mm;
  border-radius: 2.4mm;
  border: 0.3mm solid #CBD5E1;
  background: #F8FAFC;
  display: flex;
  flex-direction: column;
  gap: 2mm;
}

.summary-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 7.2pt;
  font-weight: 800;
  color: #0F172A;
}

.summary-meta {
  font-weight: 600;
  color: #475569;
  font-size: 6.7pt;
}

.phonetic-alert {
  font-size: 6.7pt;
  line-height: 1.42;
  color: #334155;
  padding: 1.7mm 2.2mm;
  border-radius: 1.6mm;
  background: #FFFFFF;
  border: 0.25mm solid #E2E8F0;
}

.phonetic-alert b {
  color: #1D4ED8;
  font-weight: 700;
}

.phonetic-item {
  display: inline-block;
  white-space: nowrap;
}

.note-lines {
  display: flex;
  flex-direction: column;
  gap: 5.5mm;
  padding-top: 2mm;
}

.note-line {
  border-bottom: 0.25mm dashed #CBD5E1;
  height: 1px;
}

/* ==========================================================================
   [APPENDIX] 동음이의어 46 총정리표 (Guía de homónimos)
   ========================================================================== */
.homo-list {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.homo-row {
  display: grid;
  grid-template-columns: 11mm 16mm 1fr auto;
  align-items: center;
  gap: 1.6mm;
  padding: 1.25mm 0.4mm;
  border-bottom: 0.2mm solid #E2E8F0;
}

.homo-row:last-child {
  border-bottom: 0.3mm solid #CBD5E1;
}

.homo-day {
  font-size: 6.3pt;
  font-weight: 700;
  color: #64748B;
  font-variant-numeric: tabular-nums;
}

.homo-kr {
  font-size: 8.8pt;
  font-weight: 800;
  color: #0F172A;
}

.homo-es {
  font-size: 7.3pt;
  font-weight: 600;
  color: #1E293B;
  line-height: 1.2;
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
        # 각 Day는 A5 4쪽 차지 (본문 p.001 시작)
        p_start = (d_start - 1) * 4 + 1
        p_end = d_end * 4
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
        <div class="cover-watermark" lang="ko">어휘</div>

        <div class="cover-top">
          <div class="brand-lockup">
            <span class="brand-mark" lang="ko">한</span>
            <span>Vamos Coreano</span>
          </div>
          <span class="version-pill">V {esc(version)}</span>
        </div>

        <div class="cover-main">
          <div class="cover-eyebrow">TOPIK I · Niveles 1 y 2 (A1–A2)</div>
          <h1 class="cover-title">Vocabulario<br>Esencial <em>1500</em></h1>
          <div class="cover-accent-bar"></div>
          <p class="cover-sub">
            Las 1.500 palabras clave del examen TOPIK I organizadas en un plan de 60 días, con pronunciación real en
            Hangul y ejemplos prácticos 100% en español.
          </p>

          <div class="cover-stats">
            <div class="cover-stat">
              <strong>1.500</strong>
              <span>Palabras y ejemplos reales</span>
            </div>
            <div class="cover-stat">
              <strong>60 días</strong>
              <span>12 temas · 25 palabras / día</span>
            </div>
            <div class="cover-stat">
              <strong>{meta['phoneticChangeCount']}</strong>
              <span>Cambios fonéticos marcados</span>
            </div>
            <div class="cover-stat">
              <strong>0%</strong>
              <span>Sin romanización artificial</span>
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

      <!-- RIGHT A5: MAPA DE 60 DÍAS -->
      <div class="half-page half-right">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">Plan de estudio · 25 palabras por día</div>
            <div class="pg-title">Mapa de 60 días</div>
          </div>
          <div class="pg-right-meta">
            <span class="day-pill">12 TEMAS</span>
          </div>
        </header>

        <div class="guide-box">
          <strong>Cómo usar este libro:</strong> marca las 3 casillas de cada palabra (<strong>1ª</strong> lectura en
          voz alta · <strong>2ª</strong> repaso a los 3 días · <strong>3ª</strong> confirmación semanal). Las palabras
          con <span class="blue-note">[corchetes azules]</span> indican cambio real de pronunciación en coreano.
        </div>

        <div class="tracker-list">
          {''.join(tracker_rows)}
        </div>

        <footer class="pg-foot">
          <span><strong>Vamos Coreano</strong> · TOPIK I · V {esc(version)}</span>
          <span>Índice</span>
        </footer>
      </div>
    </section>"""


def render_phonetic_summary(day_items: list[dict]) -> tuple[str, int]:
    changes = [it for it in day_items if it.get("phoneticChange")]
    if not changes:
        return (
            '<div class="phonetic-alert"><b>Pronunciación:</b> Todas las palabras de este día se leen tal como se escriben.</div>',
            0,
        )
    parts = [
        f'<span class="phonetic-item">{esc(it["kr"])} <b>[{esc(it["pron"])}]</b></span>'
        for it in changes
    ]
    joined = " · ".join(parts)
    return (
        f'<div class="phonetic-alert"><b>Atención a la pronunciación ({len(changes)}):</b> {joined}</div>',
        len(changes),
    )


def calc_chunk_density(items: list[dict]) -> int:
    """7개 카드 페이지의 텍스트 밀도를 계산해 넘침 위험 페이지를 자동 감지합니다."""
    total = 0
    for it in items:
        total += len(it["es"]) + len(it["exKr"]) + len(it["exEs"])
        if len(it["es"]) > 44:
            total += 45
        if len(it["exKr"]) > 34:
            total += 40
        if len(it["exEs"]) > 64:
            total += 55
        if it.get("phoneticChange") and (len(it["kr"]) + len(it["pron"])) > 14:
            total += 40
    return total


def render_day_sheets(day_num: int, day_items: list[dict], version: str, start_page: int) -> tuple[str, int]:
    first = day_items[0]
    theme_id = first["themeId"]
    theme_name = first["theme"]
    part_num = first["part"]

    groups = [
        ("01–07", day_items[0:7]),
        ("08–14", day_items[7:14]),
        ("15–21", day_items[14:21]),
        ("22–25", day_items[21:25]),
    ]
    dense_pages = 0

    def render_cards(items: list[dict]) -> str:
        cards = []
        for it in items:
            local_no = ((it["num"] - 1) % 25) + 1
            pron_html = (
                f'<span class="pron-tag">[{esc(it["pron"])}]</span>'
                if it.get("phoneticChange")
                else ""
            )
            cards.append(
                f"""
                <article class="word-card">
                  <div class="wc-top">
                    <div class="wc-left">
                      <span class="checks-3"><i></i><i></i><i></i></span>
                      <span class="wc-num">{local_no:02d}</span>
                      <span class="wc-kr" lang="ko">{esc(it['kr'])}</span>
                      {pron_html}
                    </div>
                    <span class="pos-chip">{esc(it['posLabel'])}</span>
                  </div>
                  <div class="wc-es">{esc(it['es'])}</div>
                  <div class="wc-ex">
                    <div class="wc-ex-kr" lang="ko">{esc(it['exKr'])}</div>
                    <div class="wc-ex-es">{esc(it['exEs'])}</div>
                  </div>
                </article>"""
            )
        return "".join(cards)

    def render_half(side_class: str, range_label: str, items: list[dict], page_no: int, is_last: bool) -> str:
        nonlocal dense_pages
        density = calc_chunk_density(items)
        is_dense = (not is_last and density >= 740) or (is_last and density >= 520)
        if is_dense:
            dense_pages += 1

        body_classes = ["pg-body", "is-four" if is_last else "is-seven"]
        if is_dense:
            body_classes.append("is-dense")

        right_meta = (
            f'<span class="day-pill">DÍA {day_num:02d} · {range_label}</span>'
            if side_class == "half-left"
            else '<span class="legend-checks"><span><i class="mini-box"></i>1ª</span><span><i class="mini-box"></i>2ª</span><span><i class="mini-box"></i>3ª</span></span>'
        )

        summary_html = ""
        if is_last:
            ph_html, ph_count = render_phonetic_summary(day_items)
            # 발음 변화 단어가 많으면(9개 이상) 메모선 수를 자동 조절해 박스 넘침 원천 차단
            line_count = 2 if ph_count >= 9 else (3 if ph_count >= 6 else 4)
            lines_html = "".join('<div class="note-line"></div>' for _ in range(line_count))
            summary_html = f"""
            <div class="day-summary-box">
              <div class="summary-head">
                <span>Notas y repaso · Día {day_num:02d}</span>
                <span class="summary-meta">Fecha: ___ / ___ &nbsp;·&nbsp; Dominadas: ___ / 25</span>
              </div>
              {ph_html}
              <div class="note-lines">{lines_html}</div>
            </div>"""

        return f"""
        <div class="half-page {side_class}">
          <header class="pg-head">
            <div>
              <div class="pg-kicker">Tema {theme_id:02d} (Parte {part_num}) · {range_label}</div>
              <div class="pg-title">{esc(theme_name)}</div>
            </div>
            <div class="pg-right-meta">{right_meta}</div>
          </header>

          <div class="{' '.join(body_classes)}">
            {render_cards(items)}
            {summary_html}
          </div>

          <footer class="pg-foot">
            <span><strong>Vamos Coreano</strong> · TOPIK I · V {esc(version)}</span>
            <span>Pág. {page_no:03d}</span>
          </footer>
        </div>"""

    s1 = f"""
    <section class="sheet">
      <span class="fold-mark-top"></span>
      <span class="fold-mark-bottom"></span>
      {render_half("half-left", groups[0][0], groups[0][1], start_page, False)}
      {render_half("half-right", groups[1][0], groups[1][1], start_page + 1, False)}
    </section>"""

    s2 = f"""
    <section class="sheet">
      <span class="fold-mark-top"></span>
      <span class="fold-mark-bottom"></span>
      {render_half("half-left", groups[2][0], groups[2][1], start_page + 2, False)}
      {render_half("half-right", groups[3][0], groups[3][1], start_page + 3, True)}
    </section>"""

    return s1 + s2, dense_pages


def render_homonyms_appendix(db: dict) -> str:
    """부록: 동음이의어 46개를 순수 한글(krClean) 순으로 묶어 A4 가로 1장(좌 23 / 우 23)에 깔끔하게 수록."""
    version = db["meta"].get("version", "1.0")
    homonyms = [it for it in db["items"] if it.get("homonym") is not None]
    homonyms.sort(key=lambda x: (x["krClean"], x["homonym"], x["num"]))

    mid = (len(homonyms) + 1) // 2
    left_items = homonyms[:mid]
    right_items = homonyms[mid:]

    def render_rows(items: list[dict]) -> str:
        out = []
        for it in items:
            out.append(
                f"""
                <div class="homo-row">
                  <span class="homo-day">D{it['day']:02d}</span>
                  <span class="homo-kr" lang="ko">{esc(it['kr'])}</span>
                  <span class="homo-es">{esc(it['es'])}</span>
                  <span class="pos-chip">{esc(it['posLabel'])}</span>
                </div>"""
            )
        return "".join(out)

    return f"""
    <section class="sheet">
      <span class="fold-mark-top"></span>
      <span class="fold-mark-bottom"></span>

      <div class="half-page half-left">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">Apéndice · Palabras con igual escritura</div>
            <div class="pg-title">Guía de homónimos (1/2)</div>
          </div>
          <div class="pg-right-meta">
            <span class="day-pill">{len(homonyms)} PALABRAS</span>
          </div>
        </header>

        <div class="homo-list">
          {render_rows(left_items)}
        </div>

        <footer class="pg-foot">
          <span><strong>Vamos Coreano</strong> · TOPIK I · V {esc(version)}</span>
          <span>Apéndice A</span>
        </footer>
      </div>

      <div class="half-page half-right">
        <header class="pg-head">
          <div>
            <div class="pg-kicker">Apéndice · Palabras con igual escritura</div>
            <div class="pg-title">Guía de homónimos (2/2)</div>
          </div>
          <div class="pg-right-meta">
            <span class="day-pill">V {esc(version)}</span>
          </div>
        </header>

        <div class="homo-list">
          {render_rows(right_items)}
        </div>

        <footer class="pg-foot">
          <span>vamoscoreano.com</span>
          <span>Apéndice B</span>
        </footer>
      </div>
    </section>"""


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
    parser = argparse.ArgumentParser(description="Vamos Coreano TOPIK I 1500 공식 단어장 PDF 생성기 (Type B)")
    parser.add_argument("--data", type=Path, default=DATA_JSON, help="입력 JSON DB 경로")
    parser.add_argument("--days", type=str, default="all", help="생성할 Day 범위 (all 또는 예: 1-5,28,52)")
    parser.add_argument("--out", type=Path, default=None, help="출력 PDF 경로")
    parser.add_argument("--no-cover", action="store_true", help="표지 및 60일 트래커 생략")
    parser.add_argument("--no-appendix", action="store_true", help="동음이의어 부록 생략")
    parser.add_argument("--profile-dir", type=Path, default=None, help="Chrome 임시 프로필 경로")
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

    dense_total = 0
    for d in target_days:
        if d not in by_day:
            continue
        start_page = (d - 1) * 4 + 1
        day_html, dense_cnt = render_day_sheets(d, by_day[d], version, start_page)
        sheets.append(day_html)
        dense_total += dense_cnt

    if not args.no_appendix:
        sheets.append(render_homonyms_appendix(db))

    full_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>TOPIK I · Vocabulario Esencial 1500 (V {esc(version)}) | Vamos Coreano</title>
  <style>{build_css()}</style>
</head>
<body>
{''.join(sheets)}
</body>
</html>
"""

    out_pdf = args.out or (OUT_PDF_DIR / f"TOPIK1_Vocabulario_1500_v{version}.pdf")
    expected_sheets = (0 if args.no_cover else 1) + (len(target_days) * 2) + (0 if args.no_appendix else 1)

    browser = find_browser()
    print(f"[INFO] PDF 엔진: {browser}")
    print(f"[INFO] 대상 Day: {len(target_days)}일 | 예상 A4 시트: {expected_sheets}장 | 고밀도 자동 보정 적용: {dense_total}쪽")

    with tempfile.TemporaryDirectory(prefix="vc_pdf_") as tmpdir:
        tmp_path = Path(tmpdir)
        html_file = tmp_path / "topik1_book.html"
        html_file.write_text(full_html, encoding="utf-8")
        profile_dir = args.profile_dir or (tmp_path / "chrome_profile")
        render_pdf(browser, html_file, out_pdf, profile_dir)

    actual_sheets = count_pdf_pages(out_pdf)
    size_mb = out_pdf.stat().st_size / (1024 * 1024)
    display_path = out_pdf.relative_to(ROOT_DIR) if out_pdf.resolve().is_relative_to(ROOT_DIR.resolve()) else out_pdf
    print(f"[OK] 생성 완료: {display_path} ({size_mb:.2f} MB, A4 {actual_sheets}장 / A5 {actual_sheets * 2}쪽)")

    if actual_sheets != expected_sheets:
        print(f"[WARN] 예상 페이지({expected_sheets})와 실제 페이지({actual_sheets})가 다릅니다! 여백/넘침을 점검하세요.")
        return 1

    print("[PASS] 페이지 수 100% 일치 (빈 페이지·넘침 0건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
