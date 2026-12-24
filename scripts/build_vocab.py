#!/usr/bin/env python3
"""
scripts/build_vocab.py
레벨별 어휘 교재 공용 명령

  python scripts/build_vocab.py select   --level topik34   # 후보 추출 (국립국어원 자료 -> content/topik34.csv)
  python scripts/build_vocab.py check    --level topik34   # 작성 진행률과 오류 점검
  python scripts/build_vocab.py db       --level topik34   # content CSV -> data/ JSON·JS
  python scripts/build_vocab.py book     --level topik34   # 단어장 PDF -> dist/pdf/
  python scripts/build_vocab.py workbook --level topik1    # 워크북 PDF -> dist/pdf/

topik1 은 기존 스크립트(build_topik1_*.py)를 그대로 호출한다. 조판 스크립트 2개는
scripts/workbook/validate_workbook.py 가 해시로 보호하므로 수정하지 않고 CSS·PDF 함수를 불러 쓴다.

topik34, topik56 은 테마·Día 구분이 없는 연속 번호 구성이다. content CSV 의 Estado 열이
'aprobado' 인 단어만 DB 와 PDF 에 들어간다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # validate_workbook.py 가 __pycache__ 를 금지한다.

import argparse
import csv
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import build_topik1_db as t1db
import build_topik1_pdf as t1pdf
import build_topik1_workbook as t1workbook

ROOT_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT_DIR / "content"
DATA_DIR = ROOT_DIR / "data"
PDF_DIR = ROOT_DIR / "dist" / "pdf"
KRVOCAB_JSON = ROOT_DIR / "dist" / "krvocab" / "krvocab.json"

LEVELS = {
    "topik1": {
        "data": "topik1-vocab",
        "book": "TOPIK1_Vocabulario_1500.pdf",
        "workbook": "TOPIK1_Cuaderno_Practica_1500.pdf",
    },
    "topik34": {
        "data": "topik34-vocab",
        "global": "TOPIK34_VOCAB_DB",
        "book": "TOPIK34_Vocabulario.pdf",
        "id_prefix": "M",
        "source_grade": "중급",
        "exclude_levels": ("topik1",),
        "limit": 3000,
        "label": "TOPIK II · Preparación para niveles 3 y 4",
        "short": "TOPIK 3–4",
        "adjective": "Intermedio",
    },
    "topik56": {
        "data": "topik56-vocab",
        "global": "TOPIK56_VOCAB_DB",
        "book": "TOPIK56_Vocabulario.pdf",
        "id_prefix": "A",
        "source_grade": "고급",
        "exclude_levels": ("topik1", "topik34"),
        "limit": 4500,
        "label": "TOPIK II · Preparación para niveles 5 y 6",
        "short": "TOPIK 5–6",
        "adjective": "Avanzado",
    },
}

# 작성해야 하는 열 (topik1 CSV 와 같은 이름) + 참고 열
REQUIRED = ["Vocabulario", "Pronunciación", "Significado", "Tipo", "Ejemplo (KR)", "Ejemplo (ES)"]
FIELDS = ["ID", "Estado", *REQUIRED,
          "Ref. sentido", "Ref. categoría", "Ref. acepciones", "Ref. colocaciones", "Ref. sinónimos",
          "Ref. antónimos", "Ref. frec. 2002", "Ref. frec. 2009", "Ref. aviso", "Ref. fuente"]
STATES = {"candidato", "aprobado", "descartado"}

POS_ES = {
    "명사": "Sustantivo", "의존명사": "Sustantivo", "동사": "Verbo", "형용사": "Adjetivo", "부사": "Adverbio",
    "관형사": "Determinante", "대명사": "Pronombre", "수사": "Numeral", "감탄사": "Interjección",
}
EXCLUDED_POS = {"접사": "접사", "줄어든 말": "준말"}
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


class VocabError(Exception):
    pass


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """엑셀에서 편집하므로 BOM 을 붙인다. 임시 파일에 쓴 뒤 교체한다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for row in rows:
            # '-(으)면' 처럼 시작하는 참고 값이 엑셀에서 수식이 되지 않게 한다.
            w.writerow({k: f" {v}" if str(v)[:1] in tuple("=+-@") else v for k, v in row.items()})
    os.replace(tmp, path)


# ---------------------------------------------------------------- select

def spelling_variants(form: str) -> set[str]:
    """'가능' 과 '가능하다' 를 같은 단어로 본다."""
    out = {form, form + "하다", form + "되다"}
    if form.endswith(("하다", "되다")) and len(form) > 2:
        out.add(form[:-2])
    return out


def known_spellings(level: str) -> set[str]:
    if level != "topik1":  # 아직 DB 가 없을 수 있으므로 후보 CSV 를 읽는다. 제외한 단어는 다시 쓸 수 있다.
        path = CONTENT_DIR / f"{level}.csv"
        if not path.exists():
            raise VocabError(f"{path.relative_to(ROOT_DIR)} 이(가) 없습니다. 먼저 {level} 후보를 추출하세요.")
        with path.open(encoding="utf-8-sig", newline="") as f:
            return {t1db.parse_homonym(r["Vocabulario"].strip())[0] for r in csv.DictReader(f)
                    if r["Estado"].strip() != "descartado"} - {""}
    items = json.loads((DATA_DIR / f"{LEVELS[level]['data']}.json").read_text(encoding="utf-8"))["items"]
    out = set()
    for it in items:
        for part in re.split(r"[/,]", re.sub(r"\(.*?\)", "", it["krClean"])):
            out.add(t1db.parse_homonym(part.strip())[0])
    return out - {""}


def freq_total(group: list[dict], field: str) -> int | None:
    """표제어의 빈도. 품사통용은 합산하고, 원본이 빈칸이면 None('없음' 은 0)."""
    totals = [sum(v or 0 for v in e[field]["values"]) for e in group if e[field]["values"]]
    return max(totals) if totals else None


def pick_candidates(entries: list[dict], cfg: dict) -> tuple[list[dict], list[dict]]:
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for e in entries:
        if e["grade"] == cfg["source_grade"]:
            groups[e["headword"], e["pos"]].append(e)
    known = {level: known_spellings(level) for level in cfg["exclude_levels"]}

    pool, excluded = [], []
    for (headword, pos), group in groups.items():
        spellings = {f["form"] for f in group[0]["forms"]}
        word = {
            "headword": headword, "pos": pos, "group": group,
            "clean": group[0]["forms"][0]["form"],
            "f2002": freq_total(group, "freq_nam2002"), "f2009": freq_total(group, "freq_kang2009"),
        }
        if len(spellings) != 1:
            reason = "표제어 형태가 여러 개"
        elif pos in EXCLUDED_POS:
            reason = EXCLUDED_POS[pos]
        elif overlap := next((lv for lv, words in known.items()
                              if any(spelling_variants(s) & words for s in spellings)), None):
            reason = {"topik1": "TOPIK 1 과 철자 중복", "topik34": "TOPIK 3-4 와 철자 중복"}[overlap]
        else:
            pool.append(word)
            continue
        excluded.append({**word, "reason": reason})

    # 두 빈도 자료의 순위 합으로 정렬한다. 단위가 달라 값을 직접 더하지 않는다.
    for field in ("f2002", "f2009"):
        ordered = sorted((w[field] for w in pool if w[field] is not None), reverse=True)
        rank = {}
        for i, value in enumerate(ordered):
            rank.setdefault(value, i)
        for w in pool:
            w[f"r_{field}"] = rank.get(w[field])
    for w in pool:
        ranks = [r for r in (w["r_f2002"], w["r_f2009"]) if r is not None]
        w["score"] = sum(ranks) / len(ranks) if ranks else None

    # 원본에 빈도가 비어 있는 단어는 '저빈도' 가 아니므로 탈락시키지 않고 후보 끝에 둔다.
    unknown = [w for w in pool if w["score"] is None]
    ranked = sorted((w for w in pool if w["score"] is not None), key=lambda w: (w["score"], w["headword"], w["pos"]))
    cut = cfg["limit"] - len(unknown)
    excluded += [{**w, "reason": "빈도 순위 밖"} for w in ranked[cut:]]
    return ranked[:cut] + unknown, excluded


def reference(group: list[dict], *fields: str) -> str:
    texts = [i["text"] for e in group for f in fields for i in e[f]]
    return " | ".join(dict.fromkeys(texts))


def cmd_select(level: str, args) -> None:
    cfg = LEVELS[level]
    if "source_grade" not in cfg:
        raise VocabError(f"{level} 은 후보 추출 대상이 아닙니다.")
    out = CONTENT_DIR / f"{level}.csv"
    if out.exists():
        raise VocabError(f"{out.relative_to(ROOT_DIR)} 이(가) 이미 있습니다. 작성한 내용을 덮어쓰지 않습니다.\n"
                         "       다시 추출하려면 기존 파일의 이름을 먼저 바꾸세요.")
    if not KRVOCAB_JSON.exists():
        raise VocabError("dist/krvocab/krvocab.json 이 없습니다. 먼저 python scripts/build_krvocab_db.py 를 실행하세요.")
    entries = json.loads(KRVOCAB_JSON.read_text(encoding="utf-8"))["entries"]
    chosen, excluded = pick_candidates(entries, cfg)

    same_spelling = Counter(w["clean"] for w in chosen)
    seen: Counter[str] = Counter()
    rows = []
    for n, w in enumerate(chosen, 1):
        clean, group = w["clean"], w["group"]
        seen[clean] += 1
        notes = []
        if same_spelling[clean] > 1:
            notes.append("동음이의어")
        if len(group) > 1:
            notes.append("다의어")
        if w["score"] is None:
            notes.append("빈도 정보 없음")
        rows.append({
            "ID": f"{cfg['id_prefix']}{n:05d}",
            "Estado": "candidato",
            "Vocabulario": clean + (str(seen[clean]).translate(SUPERSCRIPT) if same_spelling[clean] > 1 else ""),
            "Tipo": POS_ES[re.split(r"[/·]", w["pos"])[0]],
            "Ref. sentido": " | ".join(dict.fromkeys(e["guide_word"] for e in group if e["guide_word"])),
            "Ref. categoría": w["pos"],
            "Ref. acepciones": len(group),
            "Ref. colocaciones": reference(group, "collocations"),
            "Ref. sinónimos": reference(group, "synonyms_basic", "synonyms_extra"),
            "Ref. antónimos": reference(group, "antonyms_basic", "antonyms_extra"),
            "Ref. frec. 2002": "" if w["f2002"] is None else w["f2002"],
            "Ref. frec. 2009": "" if w["f2009"] is None else w["f2009"],
            "Ref. aviso": " | ".join(notes),
            "Ref. fuente": " ".join(e["id"] for e in group),
        })
    write_csv(out, FIELDS, rows)

    ex_path = ROOT_DIR / "dist" / level / "excluidos.csv"
    write_csv(ex_path, ["표제어", "품사", "길잡이말", "제외 이유", "빈도 2002", "빈도 2009", "원본 ID"], [
        {"표제어": w["headword"], "품사": w["pos"],
         "길잡이말": " | ".join(e["guide_word"] for e in w["group"] if e["guide_word"]),
         "제외 이유": w["reason"], "빈도 2002": w["f2002"], "빈도 2009": w["f2009"],
         "원본 ID": " ".join(e["id"] for e in w["group"])}
        for w in sorted(excluded, key=lambda w: (w["reason"], w["headword"]))
    ])
    print(f"[OK] 후보 {len(rows):,}개 -> {out.relative_to(ROOT_DIR)}")
    print(f"     제외 {len(excluded):,}개 -> {ex_path.relative_to(ROOT_DIR)}")
    for reason, count in Counter(w["reason"] for w in excluded).most_common():
        print(f"       {reason}: {count:,}")


# ---------------------------------------------------------------- check / db

def example_has_word(word: str, pos: str, example: str) -> bool:
    """활용을 고려한 느슨한 확인. 용언은 어간 첫 글자, 그 밖은 전체 표기를 찾는다."""
    if pos in ("Verbo", "Adjetivo"):
        return word[0] in example if len(word) <= 3 else word[: len(word) - 2] in example
    return word in example


def load_content(level: str) -> tuple[list[dict], Counter, list[str], list[str]]:
    path = CONTENT_DIR / f"{level}.csv"
    if not path.exists():
        raise VocabError(f"{path.relative_to(ROOT_DIR)} 이(가) 없습니다. 먼저 select 를 실행하세요.")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in ["ID", "Estado", *REQUIRED] if c not in (reader.fieldnames or [])]
        if missing:
            raise VocabError(f"필수 열이 없습니다: {missing}")
        rows = [{k: t1db.normalize_whitespace(v) for k, v in row.items() if k} for row in reader]

    states, errors, warnings = Counter(), [], []
    ids, words = Counter(), Counter()
    approved = []
    for line, row in enumerate(rows, 2):
        where = f"{line}행 {row['ID']} {row['Vocabulario']}"
        ids[row["ID"]] += 1
        states[row["Estado"]] += 1
        if row["Estado"] not in STATES:
            errors.append(f"{where}: 알 수 없는 Estado '{row['Estado']}' (사용 가능: {', '.join(sorted(STATES))})")
        if row["Estado"] != "aprobado":
            continue
        blank = [c for c in ["ID", *REQUIRED] if not row[c]]
        if blank:
            errors.append(f"{where}: 승인됐지만 빈 열이 있음 {blank}")
            continue
        words[row["Vocabulario"]] += 1
        clean, _ = t1db.parse_homonym(row["Vocabulario"])
        if not example_has_word(clean, row["Tipo"], row["Ejemplo (KR)"]):
            warnings.append(f"{where}: 예문에 단어가 보이지 않음 '{row['Ejemplo (KR)']}'")
        approved.append(row)
    errors += [f"ID 중복: {k}" for k, n in ids.items() if n > 1]
    errors += [f"승인 단어 중복: {k}" for k, n in words.items() if n > 1]
    return approved, states, errors, warnings


def report_content(level: str) -> list[dict]:
    approved, states, errors, warnings = load_content(level)
    print(f"[{level}] 전체 {sum(states.values()):,} | " + " | ".join(f"{k} {v:,}" for k, v in states.most_common()))
    for w in warnings[:20]:
        print(f"  [확인] {w}")
    if len(warnings) > 20:
        print(f"  [확인] 외 {len(warnings) - 20}건")
    if errors:
        raise VocabError(f"오류 {len(errors)}건\n  " + "\n  ".join(errors[:20]))
    return approved


def build_db(level: str) -> dict:
    rows = report_content(level)
    if not rows:
        raise VocabError("Estado 가 'aprobado' 인 단어가 없습니다. 뜻·발음·예문을 채우고 승인한 뒤 실행하세요.")
    items = []
    for num, row in enumerate(rows, 1):
        clean, homonym = t1db.parse_homonym(row["Vocabulario"])
        pron = t1db.normalize_pronunciation(row["Pronunciación"])
        items.append({
            "id": row["ID"], "num": num, "kr": row["Vocabulario"], "krClean": clean, "homonym": homonym,
            "pron": pron, "phoneticChange": clean != pron, "es": row["Significado"],
            "pos": t1db.slugify(row["Tipo"]), "posLabel": row["Tipo"],
            "exKr": row["Ejemplo (KR)"], "exEs": row["Ejemplo (ES)"],
        })
    pos = Counter((it["pos"], it["posLabel"]) for it in items)
    return {
        "meta": {"version": "1.0", "level": level, "source": f"{level}.csv", "totalWords": len(items),
                 "phoneticChangeCount": sum(it["phoneticChange"] for it in items),
                 "homonymCount": sum(it["homonym"] is not None for it in items)},
        "posTypes": [{"slug": s, "label": l, "count": c} for (s, l), c in pos.most_common()],
        "items": items,
    }


def cmd_check(level: str, args) -> None:
    if level == "topik1":
        run_topik1(t1db, ["--check-only"])
    else:
        report_content(level)
        print("[OK] 오류 0건")


def cmd_db(level: str, args) -> None:
    if level == "topik1":
        return run_topik1(t1db, [])
    db = build_db(level)
    text = json.dumps(db, ensure_ascii=False, separators=(",", ":"))
    base = DATA_DIR / LEVELS[level]["data"]
    base.with_suffix(".json").write_text(text + "\n", encoding="utf-8")
    base.with_suffix(".js").write_text(
        f"/* Auto-generated by scripts/build_vocab.py — content/{level}.csv 를 수정한 뒤 다시 실행하세요. */\n"
        f"window.{LEVELS[level]['global']}={text};\n", encoding="utf-8")
    print(f"[WRITE] data/{base.name}.json, data/{base.name}.js ({db['meta']['totalWords']:,}개)")


# ---------------------------------------------------------------- PDF

WORDS_PER_PAGE = 7


def es_number(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def render_card(it: dict) -> str:
    esc = t1pdf.esc
    pron = f'<span class="pron-tag">[{esc(it["pron"])}]</span>' if it["phoneticChange"] else ""
    return f"""
      <article class="word-card">
        <div class="wc-top">
          <div class="wc-left">
            <span class="checks-3"><i></i><i></i><i></i></span>
            <span class="wc-num">{it['num']:04d}</span>
            <span class="wc-kr" lang="ko">{esc(it['kr'])}</span>
            {pron}
          </div>
          <span class="pos-chip">{esc(it['posLabel'])}</span>
        </div>
        <div class="wc-es">{esc(it['es'])}</div>
        <div class="wc-ex">
          <div class="wc-ex-kr" lang="ko">{esc(it['exKr'])}</div>
          <div class="wc-ex-es">{esc(it['exEs'])}</div>
        </div>
      </article>"""


def render_word_page(cfg: dict, items: list[dict], page: int, side: str, version: str) -> str:
    if not items:
        return f'<div class="half-page {side}"></div>'
    span = f"{items[0]['num']:04d}–{items[-1]['num']:04d}"
    dense = " is-dense" if t1pdf.calc_chunk_density(items) >= 740 else ""
    # 마지막 쪽은 카드가 늘어나지 않도록 남은 칸을 비워 둔다.
    filler = '<div style="flex:1"></div>' * (WORDS_PER_PAGE - len(items))
    return f"""
    <div class="half-page {side}">
      <header class="pg-head">
        <div><div class="pg-kicker">Vocabulario {cfg['adjective'].lower()}</div><div class="pg-title">{cfg['short']}</div></div>
        <div class="pg-right-meta"><span class="day-pill">{span}</span></div>
      </header>
      <div class="pg-body is-seven{dense}">{''.join(map(render_card, items))}{filler}</div>
      <footer class="pg-foot">
        <span><strong>Vamos Coreano</strong> · {cfg['short']} · V {version}</span><span>Pág. {page:03d}</span>
      </footer>
    </div>"""


def render_cover(cfg: dict, meta: dict) -> str:
    total, version = meta["totalWords"], meta["version"]
    step = max(50, -(-total // (12 * 50)) * 50)  # 진도표는 최대 12줄
    rows = []
    for no, start in enumerate(range(1, total + 1, step), 1):
        end = min(start + step - 1, total)
        p1, p2 = (start - 1) // WORDS_PER_PAGE + 1, (end - 1) // WORDS_PER_PAGE + 1
        rows.append(f"""
          <div class="tracker-row"><span class="tr-no">{no:02d}</span>
            <div class="tr-info"><div class="tr-name">Palabras {start:04d}–{end:04d}</div>
              <div class="tr-range">Pág. {p1:03d}–{p2:03d}</div></div>
            <div class="tr-days"><span class="tr-day-chip">1ª</span><span class="tr-day-chip">2ª</span><span class="tr-day-chip">3ª</span></div>
          </div>""")
    return f"""
    <section class="sheet"><span class="fold-mark-top"></span><span class="fold-mark-bottom"></span>
      <div class="half-page cover-page">
        <div class="cover-watermark" lang="ko">어휘</div>
        <div class="cover-top">
          <div class="brand-lockup"><span class="brand-mark" lang="ko">한</span><span>Vamos Coreano</span></div>
          <span class="version-pill">V {version}</span>
        </div>
        <div class="cover-main">
          <div class="cover-eyebrow">{cfg['label']}</div>
          <h1 class="cover-title">Vocabulario<br>{cfg['adjective']} <em>{es_number(total)}</em></h1>
          <div class="cover-accent-bar"></div>
          <p class="cover-sub">Vocabulario {cfg['adjective'].lower()} ordenado por frecuencia de uso, con pronunciación real en Hangul y
            ejemplos prácticos traducidos al español.</p>
          <div class="cover-stats">
            <div class="cover-stat"><strong>{es_number(total)}</strong><span>Palabras con ejemplo</span></div>
            <div class="cover-stat"><strong>{es_number(meta['phoneticChangeCount'])}</strong><span>Cambios fonéticos marcados</span></div>
          </div>
        </div>
        <div class="cover-bottom">
          <div class="cover-owner"><span>Estudiante:</span><span class="cover-owner-line"></span></div>
          <div class="cover-foot"><span>© 2026 Vamos Coreano</span><span>vamoscoreano.link</span></div>
        </div>
      </div>
      <div class="half-page half-right">
        <header class="pg-head">
          <div><div class="pg-kicker">Estudia a tu ritmo</div><div class="pg-title">Mapa de progreso</div></div>
        </header>
        <div class="guide-box"><strong>Cómo usar este libro:</strong> marca una casilla en cada repaso. Las palabras con
          <span class="blue-note">[corchetes azules]</span> cambian de pronunciación al leerlas.</div>
        <div class="tracker-list">{''.join(rows)}</div>
        <footer class="pg-foot"><span><strong>Vamos Coreano</strong> · {cfg['short']} · V {version}</span><span>Índice</span></footer>
      </div>
    </section>"""


def build_book(cfg: dict, db: dict, out: Path) -> None:
    items, version = db["items"], db["meta"]["version"]
    pages = [items[i:i + WORDS_PER_PAGE] for i in range(0, len(items), WORDS_PER_PAGE)]
    if len(pages) % 2:
        pages.append([])
    sheets = [render_cover(cfg, db["meta"])]
    for i in range(0, len(pages), 2):
        sheets.append('<section class="sheet"><span class="fold-mark-top"></span><span class="fold-mark-bottom"></span>'
                      + render_word_page(cfg, pages[i], i + 1, "half-left", version)
                      + render_word_page(cfg, pages[i + 1], i + 2, "half-right", version) + "</section>")
    # 카드 번호가 4자리라 토픽1(2자리)보다 번호 칸이 넓어야 한다.
    html = (f'<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>{cfg["short"]} · Vocabulario | Vamos '
            f'Coreano</title><style>{t1pdf.build_css()}\n.wc-num {{ width: auto; min-width: 0; }}</style></head>'
            f'<body>{"".join(sheets)}</body></html>')
    with tempfile.TemporaryDirectory(prefix="vc_vocab_") as tmp:
        page = Path(tmp) / "book.html"
        page.write_text(html, encoding="utf-8")
        t1pdf.render_pdf(t1pdf.find_browser(), page, out, Path(tmp) / "profile")
    actual = t1pdf.count_pdf_pages(out)
    if actual != len(sheets):
        raise VocabError(f"PDF 장수 불일치: 예상 {len(sheets)}, 실제 {actual}. 넘침을 확인하세요: {out}")
    print(f"[OK] {out} (A4 {actual}장, 단어 {len(items):,}개)")


def run_topik1(module, argv: list[str]) -> None:
    saved, sys.argv = sys.argv, [module.__file__, *argv]
    try:
        code = module.main()
    finally:
        sys.argv = saved
    if code:
        raise VocabError(f"{Path(module.__file__).name} 실패 (code={code})")


def cmd_book(level: str, args) -> None:
    out = args.out or PDF_DIR / LEVELS[level]["book"]
    if level == "topik1":
        return run_topik1(t1pdf, ["--out", str(out)])
    build_book(LEVELS[level], build_db(level), out)


def cmd_workbook(level: str, args) -> None:
    if level != "topik1":
        raise VocabError(f"{level} 워크북은 아직 없습니다. 기존 워크북은 하루 25단어 구성을 전제로 합니다.")
    run_topik1(t1workbook, ["--out", str(args.out or PDF_DIR / LEVELS[level]["workbook"])])


COMMANDS = {"select": cmd_select, "check": cmd_check, "db": cmd_db, "book": cmd_book, "workbook": cmd_workbook}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="레벨별 어휘 교재 공용 명령")
    ap.add_argument("command", choices=COMMANDS)
    ap.add_argument("--level", choices=LEVELS, required=True)
    ap.add_argument("--out", type=Path, help="book·workbook 의 출력 PDF 경로")
    args = ap.parse_args()
    try:
        COMMANDS[args.command](args.level, args)
    except VocabError as e:
        print(f"[실패] {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
