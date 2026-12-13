#!/usr/bin/env python3
"""Gate 1 Deterministic Validator for Vamos Coreano token_fire/ deliverables."""
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(r"c:\Project\vamoscoreano\token_fire")
TOKEN_CSS = Path(r"c:\Project\vamoscoreano\css\token.css")

DOUBLE_BATCHIM_JONG = {3, 5, 6, 9, 10, 11, 12, 13, 14, 15, 18}
VALID_ACCENTS = {"blue", "orange", "coral"}
VALID_QUIZ_POS = {"particula", "combinacion", "contraste", "expresion"}
ROMANIZATION_BAN = re.compile(r"\b(eun/neun|i/ga|eul/reul|euro/ro|wa/gwa|ege/hante)\b", re.I)
SPANISH_TYPO_BAN = re.compile(
    r"\b(pronuciaci[oó]n|tambien|dificil|facil|rapido|pagina|silaba|unico|ultim[oa]|proxim[oa]|metodo)\b",
    re.I,
)

errors = []
warnings = []


def err(cat, msg):
    errors.append(f"[{cat}] {msg}")


def warn(cat, msg):
    warnings.append(f"[{cat}] {msg}")


def normalize_key(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def validate_db():
    db_path = ROOT / "data" / "particulas-db.json"
    deck_path = ROOT / "data" / "particulas-quiz-deck.json"
    if not db_path.exists():
        err("DB", f"Missing {db_path}")
        return
    db = json.loads(db_path.read_text(encoding="utf-8"))
    deck = json.loads(deck_path.read_text(encoding="utf-8"))

    # 1. Counts
    expected = {
        "modules": (db.get("modules", []), 10),
        "particles": (db.get("particles", []), 21),
        "stackingRules": (db.get("stackingRules", []), 12),
        "contrastPairs": (db.get("contrastPairs", []), 16),
        "spanishTraps": (db.get("spanishTraps", []), 20),
        "nounLab": (db.get("nounLab", []), 60),
        "contextQuiz": (db.get("contextQuiz", []), 180),
        "quizDeck.items": (deck.get("items", []), 180),
    }
    for name, (arr, exp_n) in expected.items():
        if len(arr) != exp_n:
            err("COUNT", f"{name} has {len(arr)} items, expected {exp_n}")

    # 2. Modules & Particles referential integrity
    mod_ids = {m["id"] for m in db["modules"]}
    part_ids = {p["id"] for p in db["particles"]}
    for m in db["modules"]:
        if m.get("accent") not in VALID_ACCENTS:
            err("MODULE", f"{m['id']} has invalid accent '{m.get('accent')}'")
        for pid in m.get("particleIds", []):
            if pid not in part_ids:
                err("MODULE", f"{m['id']} references unknown particleId '{pid}'")

    for p in db["particles"]:
        if p.get("moduleId") not in mod_ids:
            err("PARTICLE", f"{p['id']} has unknown moduleId '{p.get('moduleId')}'")
        allo = p.get("allomorph", {})
        fbc = allo.get("formsByCondition", {})
        for cond in ("none", "consonant_general", "consonant_rieul"):
            if cond not in fbc:
                err("ALLOMORPH", f"{p['id']} missing formsByCondition.{cond}")
        if len(allo.get("variants", [])) != 3:
            err("ALLOMORPH", f"{p['id']} variants count={len(allo.get('variants', []))}, expected 3")
        if p["id"] == "p-euro":
            if fbc.get("consonant_rieul") != "로" or fbc.get("consonant_general") != "으로" or fbc.get("none") != "로":
                err("ALLOMORPH", f"p-euro rieul rule broken: {fbc}")
        if len(p.get("examples", [])) < 3:
            err("PARTICLE", f"{p['id']} has < 3 examples")

    # 3. NounLab Unicode mathematical proof (60 nouns)
    coda_counts = Counter()
    seen_nouns = set()
    for n in db["nounLab"]:
        kr = n["kr"]
        if kr in seen_nouns:
            err("NOUN", f"Duplicate noun '{kr}'")
        seen_nouns.add(kr)
        last = n["lastSyllable"]
        if not kr.endswith(last):
            err("NOUN", f"{kr}: lastSyllable '{last}' mismatch")
        cp = ord(last)
        if not (0xAC00 <= cp <= 0xD7A3):
            err("NOUN", f"{kr}: '{last}' is not a Hangul syllable")
            continue
        actual_jong = (cp - 0xAC00) % 28
        if n["jongIdx"] != actual_jong:
            err("NOUN", f"{kr}: jongIdx={n['jongIdx']} != actual {actual_jong}")
        expected_coda = "vowel" if actual_jong == 0 else ("rieul" if actual_jong == 8 else "consonant")
        if n["codaType"] != expected_coda:
            err("NOUN", f"{kr}: codaType={n['codaType']} != expected {expected_coda}")
        expected_double = actual_jong in DOUBLE_BATCHIM_JONG
        if bool(n.get("isDoubleBatchim")) != expected_double:
            err("NOUN", f"{kr}: isDoubleBatchim={n.get('isDoubleBatchim')} != expected {expected_double}")
        coda_counts[n["codaType"]] += 1

    for ct in ("vowel", "consonant", "rieul"):
        if coda_counts[ct] != 20:
            err("NOUN", f"codaType '{ct}' count={coda_counts[ct]}, expected 20")

    # 4. ContextQuiz 180 items integrity
    q_ids = set()
    seen_sent = set()
    seen_comp = set()
    idx_dist = Counter()
    mod_q_counts = Counter()
    diff_counts = Counter()

    for q in db["contextQuiz"]:
        qid = q["id"]
        if qid in q_ids:
            err("QUIZ", f"Duplicate question id {qid}")
        q_ids.add(qid)
        mod_q_counts[q["moduleId"]] += 1
        diff_counts[q["difficulty"]] += 1

        if q.get("targetParticleId") not in part_ids:
            err("QUIZ", f"{qid}: unknown targetParticleId '{q.get('targetParticleId')}'")

        sent = q["sentenceKr"]
        comp = q["completedKr"]
        if sent.count("___") != 1:
            err("QUIZ", f"{qid}: sentenceKr must have exactly 1 '___': {sent}")
        if sent in seen_sent:
            err("QUIZ", f"{qid}: duplicate sentenceKr '{sent}'")
        seen_sent.add(sent)
        if comp in seen_comp:
            err("QUIZ", f"{qid}: duplicate completedKr '{comp}'")
        seen_comp.add(comp)

        opts = q["options"]
        ci = q["correctIndex"]
        if len(opts) != 4 or len(set(opts)) != 4:
            err("QUIZ", f"{qid}: options must be 4 unique strings: {opts}")
        if ci not in (0, 1, 2, 3):
            err("QUIZ", f"{qid}: invalid correctIndex {ci}")
        else:
            idx_dist[ci] += 1
            rebuilt = sent.replace("___", opts[ci], 1)
            if rebuilt != comp:
                err("QUIZ", f"{qid}: substitution mismatch: '{rebuilt}' != '{comp}'")

            wrong_opts = {opts[i] for i in range(4) if i != ci}
            wrong_map = q.get("wrongReasonByOption", {})
            if set(wrong_map.keys()) != wrong_opts:
                err("QUIZ", f"{qid}: wrongReasonByOption keys {set(wrong_map.keys())} != wrong options {wrong_opts}")
            for k, v in wrong_map.items():
                if not str(v).strip() or len(str(v).strip()) < 10:
                    err("QUIZ", f"{qid}: empty/too-short wrongReason for '{k}'")

        # 7th Linguistic Constitution: never contrast 에 vs 에서 with 살다
        if ("살아" in sent or "살고" in sent or "살았" in sent) and ("에" in opts and "에서" in opts):
            err("LING_CONST_7", f"{qid}: ambiguous 살다 with both 에 and 에서 in options!")

    # Check index balance (ideal 45 each; allow 35..55)
    for idx in (0, 1, 2, 3):
        c = idx_dist[idx]
        if not (35 <= c <= 55):
            err("QUIZ_BIAS", f"correctIndex={idx} appears {c} times (expected balanced 35..55): {dict(idx_dist)}")
    for mid in [f"M{i}" for i in range(1, 11)]:
        if mod_q_counts[mid] != 18:
            err("QUIZ_MOD", f"{mid} has {mod_q_counts[mid]} contextQuiz items, expected 18")

    # 5. QuizEngineCompatibleDeck 180 items zero-collision check (exact mirror of quiz-engine.js!)
    d_ids = set()
    kr_set = set()
    es_set = set()
    d_mod_counts = Counter()
    for it in deck["items"]:
        iid = it["id"]
        if iid in d_ids:
            err("DECK", f"Duplicate item id {iid}")
        d_ids.add(iid)
        krc = str(it.get("krClean", "")).strip()
        nes = normalize_key(it.get("es", ""))
        if not krc or not nes:
            err("DECK", f"{iid}: empty krClean or es")
        if krc in kr_set:
            err("DECK_COLLISION", f"{iid}: duplicate krClean '{krc}'")
        kr_set.add(krc)
        if nes in es_set:
            err("DECK_COLLISION", f"{iid}: duplicate normalized es '{it['es']}'")
        es_set.add(nes)
        if it.get("pos") not in VALID_QUIZ_POS:
            err("DECK", f"{iid}: invalid pos '{it.get('pos')}'")
        expected_pc = (str(it.get("pron", "")).strip() != krc)
        if bool(it.get("phoneticChange")) != expected_pc:
            warn("DECK_PRON", f"{iid}: phoneticChange={it.get('phoneticChange')} vs (pron='{it.get('pron')}' != krClean='{krc}')")
        d_mod_counts[int(it["moduleId"])] += 1

    for mid in range(1, 11):
        if d_mod_counts[mid] != 18:
            err("DECK_MOD", f"moduleId={mid} has {d_mod_counts[mid]} deck items, expected 18")

    # 6. Global text scan on JSON for romanization, Spanish typos, raw backticks, RAE punctuation
    raw_txt = db_path.read_text(encoding="utf-8")
    for m in ROMANIZATION_BAN.finditer(raw_txt):
        err("ROMANIZATION", f"Forbidden romanization '{m.group(0)}' found in particulas-db.json")
    for m in SPANISH_TYPO_BAN.finditer(raw_txt):
        err("ES_TYPO", f"Possible Spanish typo '{m.group(0)}' in particulas-db.json")
    if "`" in raw_txt:
        err("RAW_BACKTICK", f"Raw Markdown backtick (`) found {raw_txt.count('`')} times in particulas-db.json")
    if re.search(r"\bBusan\b", raw_txt):
        err("ES_ACCENT", "Unaccented 'Busan' found in particulas-db.json (use 'Busán')")
    if "?." in raw_txt or "…." in raw_txt:
        err("RAE_PUNCT", "Forbidden RAE punctuation '?.' or '….' found in particulas-db.json")

    # 7. Hangul spoiler check in quizDeck.items[].es
    hangul_re = re.compile(r"[\uAC00-\uD7A3\u3131-\u3163]")
    spoiler_hits = [it["id"] for it in deck["items"] if hangul_re.search(it.get("es", ""))]
    if spoiler_hits:
        err("DECK_SPOILER", f"{len(spoiler_hits)} quizDeck items contain Hangul in 'es': {spoiler_hits[:10]}")

    # 8. Incompatibility suggestedParticleId & deictic time guard
    trap_ids = {t["id"] for t in db["spanishTraps"]}
    for n in db["nounLab"]:
        for inc in n.get("incompatibilities", []):
            sug = inc.get("suggestedParticleId")
            if sug and sug not in part_ids:
                err("NOUN_INC", f"{n['id']} suggests unknown particleId '{sug}'")
            if n.get("isDeicticTimeNoE") and sug in ("p-e", "p-eseo"):
                err("NOUN_DEICTIC", f"Deictic time noun {n['id']} illegally suggests '{sug}' for {inc.get('particleId')}")

    # 9. relatedTrapId referential integrity & trap coverage
    linked_traps = 0
    for q in db["contextQuiz"]:
        rt = q.get("relatedTrapId")
        if rt is not None:
            if rt not in trap_ids:
                err("QUIZ_TRAP_REF", f"{q['id']} references unknown relatedTrapId '{rt}'")
            linked_traps += 1
    if linked_traps == 0:
        err("QUIZ_TRAP_REF", "Zero contextQuiz questions linked to relatedTrapId")

    print(f"  [DB] correctIndex distribution: {dict(sorted(idx_dist.items()))}")
    print(f"  [DB] difficulty distribution:   {dict(sorted(diff_counts.items()))}")
    print(f"  [DB] nounLab coda counts:       {dict(sorted(coda_counts.items()))}")
    print(f"  [DB] quizDeck unique krClean={len(kr_set)}/180, unique es={len(es_set)}/180, spoilers={len(spoiler_hits)}")
    print(f"  [DB] relatedTrapId linked:      {linked_traps}/180 questions")


def validate_css():
    css_path = ROOT / "web" / "particulas.css"
    if not css_path.exists():
        err("CSS", f"Missing {css_path}")
        return
    tok_txt = TOKEN_CSS.read_text(encoding="utf-8")
    defined_tokens = set(re.findall(r"(--[a-zA-Z0-9-]+)\s*:", tok_txt))
    txt = css_path.read_text(encoding="utf-8")
    clean = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)

    for i, line in enumerate(clean.splitlines(), 1):
        if re.search(r"#[0-9a-fA-F]{3,8}\b", line):
            err("CSS_HEX", f"particulas.css:{i} hardcoded hex: {line.strip()}")
        if re.search(r"\brgba?\s*\(", line):
            err("CSS_RGB", f"particulas.css:{i} hardcoded rgb/rgba: {line.strip()}")
        if re.search(r"var\(--p-", line):
            err("CSS_PALETTE", f"particulas.css:{i} palette --p-* leak: {line.strip()}")
        if re.search(r"var\(--(?:bg|tx|bd|bl|or|cr|ink|mu|sf|ln|co)\s*[),]", line):
            err("CSS_LEGACY", f"particulas.css:{i} legacy 2-char alias: {line.strip()}")
        if re.search(r"var\(--(?:s10|s13)\b", line):
            err("CSS_UNDEF", f"particulas.css:{i} undefined spacing token --s10/--s13: {line.strip()}")
        if re.search(r"\bcolor\s*:\s*var\(--bg-(?:surface|canvas)\b", line):
            err("CSS_DARKBUG", f"particulas.css:{i} text using --bg-surface/--bg-canvas instead of --text-on-accent: {line.strip()}")
        for m in re.finditer(r"var\((--[a-zA-Z0-9-]+)", line):
            v = m.group(1)
            if v not in defined_tokens and not v.startswith("--pt-"):
                err("CSS_UNDEF_VAR", f"particulas.css:{i} undefined var({v})")
        if "@media" in line:
            for m in re.finditer(r"(?:min|max)-width\s*:\s*([0-9.]+(?:px|em|rem))", line):
                bp = m.group(1)
                if bp not in ("960px", "760px", "761px"):
                    err("CSS_BP", f"particulas.css:{i} non-official breakpoint {bp}")
        if "!important" in line and "prefers-reduced-motion" not in clean[: clean.find(line) + len(line)].split("@media")[-1]:
            warn("CSS_IMP", f"particulas.css:{i} !important outside reduced-motion: {line.strip()}")

    if "prefers-reduced-motion" not in clean:
        err("CSS_A11Y", "particulas.css missing @media (prefers-reduced-motion: reduce)")
    print(f"  [CSS] Checked {len(txt.splitlines())} lines of web/particulas.css")


class StrictHTMLAuditor(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.ids = Counter()
        self.h1_count = 0
        self.headings = []
        self.buttons_missing_type = []
        self.blank_missing_rel = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        line = self.getpos()[0]
        if "id" in d and d["id"]:
            self.ids[d["id"]] += 1
        if tag == "h1":
            self.h1_count += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append((line, int(tag[1])))
        if tag == "button" and "type" not in d:
            self.buttons_missing_type.append(line)
        if tag == "a" and d.get("target") == "_blank":
            rel = (d.get("rel") or "").lower()
            if "noopener" not in rel:
                self.blank_missing_rel.append(line)
        if tag not in self.VOID:
            self.stack.append((tag, line))

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        line = self.getpos()[0]
        if not self.stack:
            err("HTML_NEST", f"particulas.html:{line} stray </{tag}>")
            return
        top, open_line = self.stack[-1]
        if top == tag:
            self.stack.pop()
        else:
            err("HTML_NEST", f"particulas.html:{line} expected </{top}> (opened L{open_line}), got </{tag}>")


def validate_html():
    html_path = ROOT / "web" / "particulas.html"
    if not html_path.exists():
        err("HTML", f"Missing {html_path}")
        return
    txt = html_path.read_text(encoding="utf-8")
    p = StrictHTMLAuditor()
    p.feed(txt)
    if p.stack:
        err("HTML_NEST", f"Unclosed tags: {p.stack[:5]}")
    for k, c in p.ids.items():
        if c > 1:
            err("HTML_ID", f"Duplicate id='{k}' ({c} times)")
    if p.h1_count != 1:
        err("HTML_H1", f"Expected exactly 1 <h1>, found {p.h1_count}")
    prev = 0
    for line, lvl in p.headings:
        if prev and lvl > prev + 1:
            err("HTML_HEADING", f"particulas.html:{line} heading skip h{prev} -> h{lvl}")
        prev = lvl
    for line in p.buttons_missing_type:
        err("HTML_BTN", f"particulas.html:{line} <button> missing explicit type='button'")
    for line in p.blank_missing_rel:
        err("HTML_REL", f"particulas.html:{line} target='_blank' missing rel='noopener'")
    if "viewport-fit=cover" not in txt:
        err("HTML_VP", "particulas.html missing viewport-fit=cover")
    if 'class="sub-bar"' not in txt:
        err("HTML_SUBBAR", "particulas.html missing unified .sub-bar")
    if 'class="orb"' not in txt:
        err("HTML_ORB", "particulas.html missing single-source .orb")
    print(f"  [HTML] Checked {len(txt.splitlines())} lines, {len(p.ids)} unique ids, {len(p.headings)} headings")


def validate_js():
    js_path = ROOT / "web" / "particulas-engine.js"
    if not js_path.exists():
        err("JS", f"Missing {js_path}")
        return
    txt = js_path.read_text(encoding="utf-8")
    # strip line comments and block comments for security regexes
    clean = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    clean = re.sub(r"//[^\n]*", "", clean)
    for pat, label in [
        (r"\binnerHTML\b", "innerHTML"),
        (r"\bouterHTML\b", "outerHTML"),
        (r"\binsertAdjacentHTML\b", "insertAdjacentHTML"),
        (r"\bdocument\.write\b", "document.write"),
        (r"\beval\s*\(", "eval()"),
        (r"\blocalStorage\b", "localStorage"),
        (r"\bsessionStorage\b", "sessionStorage"),
        (r'["\']p-ege["\']', 'broken particle ID "p-ege" (use "p-ege-hante")'),
    ]:
        if re.search(pat, clean):
            err("JS_SEC", f"particulas-engine.js contains forbidden '{label}'")

    # Quick lexer bracket balance (ignoring strings/regex/comments)
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    in_str = None
    esc = False
    i = 0
    n = len(txt)
    while i < n:
        ch = txt[i]
        nxt = txt[i + 1] if i + 1 < n else ""
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
            i += 1
            continue
        if ch == "/" and nxt == "/":
            i = txt.find("\n", i)
            if i == -1:
                break
            continue
        if ch == "/" and nxt == "*":
            end = txt.find("*/", i + 2)
            if end == -1:
                err("JS_SYNTAX", "Unclosed block comment")
                break
            i = end + 2
            continue
        if ch in ('"', "'", "`"):
            in_str = ch
        elif ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                err("JS_SYNTAX", f"Mismatched closing '{ch}' around offset {i}")
                break
            stack.pop()
        i += 1
    if stack:
        err("JS_SYNTAX", f"Unclosed brackets remaining: {stack[:10]}")
    print(f"  [JS] Checked {len(txt.splitlines())} lines of web/particulas-engine.js")


if __name__ == "__main__":
    print("=== GATE 1 DETERMINISTIC VALIDATOR (token_fire/) ===")
    validate_db()
    validate_css()
    validate_html()
    validate_js()
    print(f"\nSUMMARY: {len(errors)} ERRORS, {len(warnings)} WARNINGS")
    for w in warnings[:30]:
        print("  WARN:", w)
    for e in errors[:50]:
        print("  FAIL:", e)
    sys.exit(1 if errors else 0)
