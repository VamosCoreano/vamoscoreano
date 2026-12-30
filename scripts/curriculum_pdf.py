#!/usr/bin/env python3
"""
scripts/curriculum_pdf.py
한글(HWP)로 만든 보고서 PDF의 표를 글자 단위로 읽는 모듈. build_curriculum_db.py 가 불러 쓴다.

표 추출기가 잃어버리는 세 가지를 보존한다.
  1. 줄바꿈의 종류: 띄어쓰기에서 바뀐 줄, 단어 중간에서 끊긴 줄, 새 문단을 구분해 원문을 복원한다.
  2. 빗금: 등급 범위는 글자가 아니라 빗금으로만 표시되어 있어 칸의 픽셀로 판정한다.
  3. 각주 번호: 작은 글자로 붙은 번호를 본문에서 떼어 fn 에 따로 둔다.

외부 패키지: pymupdf
"""

from __future__ import annotations

import re
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pymupdf

DPI = 100
SCALE = DPI / 72
DARK = bytes(1 if v < 200 else 0 for v in range(256))
HATCHED = 0.05  # 실측: 빗금 칸 0.16~0.22, 빈 칸 0.00~0.03
WORKERS = 5
CHUNK = 12
PADDING = 5.3  # 한글 표의 기본 칸 여백(pt)
SPACE = 4.0    # 띄어쓰기 한 칸의 최소 폭(pt)
BULLET = re.compile(r"\s*(?:[∙･•●▪※☞]|­\s|예\)|=>|\d+\.\s|[가-힣+]{2,12}:\s)")


# ---------------------------------------------------------------- 칸 안의 글자 -> 원문

def _visual_lines(chars: list[tuple]) -> list[dict]:
    lines: list[list] = []
    for ch in sorted(chars, key=lambda c: c[2]):
        if lines and abs(ch[2] - lines[-1][0]) < max(3, ch[3] * .45):
            lines[-1][1].append(ch)
        else:
            lines.append([ch[2], [ch]])
    out = []
    for _, cs in lines:
        cs.sort(key=lambda c: c[0])
        ink = [c for c in cs if not c[4].isspace()]
        if ink:
            text = "".join(c[4] for c in cs)
            first = text.split()[0]
            head = [c for c in ink][:len(first)]
            out.append({"x0": ink[0][0], "x1": ink[-1][1], "text": text,
                        "first_word": head[-1][1] - head[0][0]})
    return out


def join_lines(lines: list[dict], x0: float, x1: float) -> str:
    """시각적 줄 목록을 원문으로 잇는다. 새 문단은 줄바꿈 문자로 남긴다."""
    if not lines:
        return ""
    left = [l["x0"] - x0 for l in lines]
    right = [x1 - l["x1"] for l in lines]
    centred = all(abs(a - b) < 4 for a, b in zip(left, right))
    margin = min(min(right), PADDING)
    out = lines[0]["text"]
    for i, (prev, cur) in enumerate(zip(lines, lines[1:])):
        spaced = prev["text"][-1:].isspace()
        # 이 줄에 남아 있던 자리. 다음 단어가 들어갈 수 있었는데도 줄이 바뀌었으면 문단 끝이다.
        room = left[i] + right[i] - 2 * PADDING if centred else right[i] - margin
        fits = cur["first_word"] + SPACE < room
        if BULLET.match(cur["text"]):
            new_paragraph = True
        elif out.count("(") > out.count(")") or out.count("[") > out.count("]"):
            new_paragraph = False
        elif spaced:
            new_paragraph = fits and not centred
        elif re.search(r"[.?!]$", prev["text"]) or re.search(r"[)가-힣]$", prev["text"]) and re.match(r"-[(가-힣]", cur["text"]):
            new_paragraph = True  # 띄어쓰기 없이 문장이 끝났거나 문법 항목이 새로 시작함
        elif centred:
            new_paragraph = fits
        else:  # 단어 중간에서 끊긴 줄은 오른쪽 끝까지 차 있다. 여백이 1~4pt 면 글로 구분한다('-하기'는 항목의 끝).
            new_paragraph = room > 4.0 or room > 1.0 and prev["text"].endswith("기")
        if new_paragraph:
            out = out.rstrip() + "\n" + cur["text"].lstrip()
        else:
            out += (" " if prev["text"].endswith(",") else "") + cur["text"]
    return "\n".join(re.sub(r"[ \t\u3000\xa0]+", " ", p).strip() for p in out.split("\n"))


def _cell(chars: list[tuple], box: tuple, buf: bytes, stride: int) -> dict:
    x0, y0, x1, y1 = box
    inside = [c for c in chars if y0 <= c[2] < y1 and x0 - 1 <= (c[0] + c[1]) / 2 < x1 + (3 if c[4].isspace() else 0)]
    note = ""
    sizes = [c[5] for c in inside if not c[4].isspace()]
    if len(sizes) > 1:
        body = max(statistics.mode(sizes), sizes[0])  # 짧은 낱말은 각주 글자 수가 더 많을 수 있다
        small = [c for c in inside if c[5] < body * .8 and re.match(r"[\d)]", c[4])]
        note = "".join(c[4] for c in sorted(small, key=lambda c: c[0]))
        inside = [c for c in inside if c not in small]
    lines = _visual_lines(inside)
    text = join_lines(lines, x0, x1)
    cell = {"t": text, "b": [round(v, 1) for v in box]}
    if lines and lines[-1]["text"][-1:].isspace():
        cell["e"] = 1  # 띄어쓰기로 끝남: 다음 쪽으로 이어지는 칸을 붙일 때 쓴다
    if len(lines) > 1:
        cell["L"] = [l["text"] for l in lines]
    if note:
        cell["fn"] = note
    if len(text) <= 1:
        cell["h"] = _hatch(buf, stride, box)
    return cell


def _hatch(buf: bytes, stride: int, box: tuple) -> float:
    """칸 왼쪽 1/4의 어두운 픽셀 비율. 테두리와 가운데의 ● 는 제외한다."""
    x0, y0, x1, y1 = (v * SCALE for v in box)
    w, h = x1 - x0, y1 - y0
    xa, xb = int(x0 + w * .10), int(x0 + w * .33)
    ya, yb = int(y0 + h * .2), int(y1 - h * .2)
    n = (xb - xa) * (yb - ya)
    return round(sum(buf[y * stride + xa: y * stride + xb].count(1) for y in range(ya, yb)) / n, 3) if n > 0 else 0.0


# ---------------------------------------------------------------- 쪽 -> 표

def _read(job: tuple[str, list[int]]) -> list[dict]:
    path, pages = job
    doc = pymupdf.open(path)
    out = []
    for i in pages:
        page = doc[i]
        tables = page.find_tables().tables
        rec = {"page": i + 1, "text": page.get_text(), "tables": []}
        if tables:
            pix = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
            buf, stride = pix.samples.translate(DARK), pix.stride
            chars = [(c["bbox"][0], c["bbox"][2], (c["bbox"][1] + c["bbox"][3]) / 2, c["bbox"][3] - c["bbox"][1], c["c"], round(s["size"], 1))
                     for b in page.get_text("rawdict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)["blocks"]
                     for l in b.get("lines", ()) for s in l["spans"] for c in s["chars"]]
            for t in tables:
                rec["tables"].append({
                    "bbox": [round(v, 1) for v in t.bbox],
                    # None 은 위 칸이나 왼쪽 칸과 병합된 자리, 빈 문자열은 실제로 비어 있는 칸이다.
                    "rows": [[_cell(chars, box, buf, stride) if box else None for box in row.cells] for row in t.rows],
                })
        out.append(rec)
    return out


def read_pdf(path: Path) -> list[dict]:
    """모든 쪽을 병렬로 읽는다. 결과는 쪽 순서다."""
    with pymupdf.open(path) as doc:
        n = len(doc)
    jobs = [(str(path), list(range(a, min(a + CHUNK, n)))) for a in range(0, n, CHUNK)]
    with ProcessPoolExecutor(WORKERS) as pool:
        return [rec for part in pool.map(_read, jobs) for rec in part]


def is_hatched(cell: dict | None) -> bool:
    return bool(cell) and cell.get("h", 0) > HATCHED
