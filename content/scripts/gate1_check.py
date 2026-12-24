#!/usr/bin/env python3
"""
content/scripts/gate1_check.py
Gate 1: chunks/draft/{id}.json 을 chunks/raw/{id}.json 과 대조하는 결정론적 검사

  python scripts/gate1_check.py 001
  python scripts/gate1_check.py 001 --level topik56

결과는 항상 JSON 으로 출력한다. 통과하면 exit 0, 실패하면 exit 1, raw 가 없으면 exit 2.
failures 는 실패한 ID 와 사유, warnings 는 통과를 막지 않는 확인용 안내다.
fatal 이 true 면 파일 구조가 깨져 항목별로 고칠 수 없다는 뜻이다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import json
import re
import unicodedata
from collections import Counter

from levels import CHUNKS_DIR, add_level_argument

FIELDS = ("id", "word", "pos", "meaning_es", "example_ko", "example_es", "grammar_note_es")
LENGTHS = {"example_ko": (15, 100), "example_es": (15, 180)}
NO_HANGUL = ("meaning_es", "example_es")
HANGUL = re.compile("[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7ff]")

# '다' 로 끝나도 활용하지 않는 품사 (예: 바다)
NOT_PREDICATE = ("명사", "의존명사", "대명사", "수사", "부사", "관형사", "감탄사", "조사",
                 "sust", "adv", "pron", "num", "det", "interj", "noun")


# ---------------------------------------------------------------- 문자 검사

def bad_characters(text: str) -> list[str]:
    """제어 문자, 폭 없는 문자, 대체 문자(U+FFFD) 등 깨진 문자의 코드."""
    bad = {c for c in text if c == "\ufffd" or unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn")}
    return sorted(f"U+{ord(c):04X}" for c in bad)


# ---------------------------------------------------------------- 표제어 포함 검사

VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
FINALS = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
# 모음으로 끝난 어간이 '-아/어' 와 합쳐질 때의 모음 (하->해, 쓰->써, 모으->모아, 되->돼, 그러->그래)
CONTRACTIONS = {"ㅏ": "ㅐ", "ㅓ": "ㅐ", "ㅗ": "ㅘ", "ㅜ": "ㅝㅓ", "ㅡ": "ㅓㅏ", "ㅣ": "ㅕ", "ㅚ": "ㅙ"}
# ㅎ 불규칙 (빨갛->빨개, 퍼렇->퍼레, 하얗->하얘, 허옇->허예)
H_CONTRACTIONS = {"ㅏ": "ㅐ", "ㅓ": "ㅐㅔ", "ㅑ": "ㅒ", "ㅕ": "ㅖ"}


def split_syllable(ch: str) -> tuple[int, str, str]:
    code = ord(ch) - 0xAC00
    return code // 588, VOWELS[code % 588 // 28], FINALS[code % 28]


def join_syllable(lead: int, vowel: str, final: str = " ") -> str:
    return chr(0xAC00 + lead * 588 + VOWELS.index(vowel) * 28 + FINALS.index(final))


def conjugated_stems(stem: str) -> set[str]:
    """어간 끝 음절이 활용에서 바뀔 수 있는 모양. 규칙 축약과 불규칙 활용을 함께 만든다."""
    head, last = stem[:-1], stem[-1]
    if not "가" <= last <= "힣":
        return set()
    lead, vowel, final = split_syllable(last)
    tails = set()
    if final == " ":
        for v in vowel + CONTRACTIONS.get(vowel, "") + ("ㅔ" if last == "시" else ""):  # 드시다 -> 드세요
            tails |= {join_syllable(lead, v, f) for f in " ㄴㄹㅁㅂㅆ"}
        if last == "르" and head and "가" <= head[-1] <= "힣":  # 모르다 -> 몰라
            p_lead, p_vowel, p_final = split_syllable(head[-1])
            if p_final == " ":
                doubled = head[:-1] + join_syllable(p_lead, p_vowel, "ㄹ")
                return {head + t for t in tails} | {doubled + t for t in "라러랐렀"}
    elif final == "ㄹ":  # 만들다 -> 만드는, 만든, 만듭니다
        tails = {join_syllable(lead, vowel, f) for f in " ㄴㅂㄻ"}
    elif final == "ㄷ":  # 깨닫다 -> 깨달아
        tails = {join_syllable(lead, vowel, "ㄹ")}
    elif final == "ㅅ":  # 짓다 -> 지어
        tails = {join_syllable(lead, vowel)}
    elif final == "ㅂ":  # 돕다 -> 도와, 춥다 -> 추워
        tails = {join_syllable(lead, vowel) + t for t in "우운울움웁워웠와왔"}
    elif final == "ㅎ":  # 그렇다 -> 그런, 그래
        tails = {join_syllable(lead, vowel, f) for f in " ㄴㄹㅁㅂ"}
        tails |= {join_syllable(lead, v, f) for v in H_CONTRACTIONS.get(vowel, "") for f in " ㅆ"}
    return {head + t for t in tails}


def headword_forms(word: str) -> list[str]:
    """'따르다¹' -> ['따르다'], '네/예' -> ['네', '예']. 어깨번호와 괄호 설명을 뗀다."""
    text = re.sub(r"\(.*?\)", "", word)
    parts = (re.sub(r"[0-9⁰¹²³⁴-⁹~\-]", "", p).strip() for p in re.split(r"[/,·]", text))
    return [p for p in parts if p]


def is_predicate(form: str, pos: str) -> bool:
    tokens = [t for t in re.split(r"[/·,\s]+", pos.lower()) if t]
    return len(form) > 1 and form.endswith("다") and not any(t.startswith(NOT_PREDICATE) for t in tokens)


def find_headword(word: str, pos: str, example: str) -> str:
    """'found' 확인됨, 'unsure' 활용형으로 추정(경고), 'missing' 명백한 누락(실패)."""
    result = "missing"
    for form in headword_forms(word):
        text = example
        if " " in form:  # 여러 단어로 된 표현은 띄어쓰기 차이를 무시한다.
            form, text = form.replace(" ", ""), example.replace(" ", "")
        if not is_predicate(form, pos):
            if form in text:
                return "found"
            continue
        stem = form[:-1]
        if stem in text:
            return "found"
        if any(s in text for s in conjugated_stems(stem)):
            if len(stem) > 1:
                return "found"
            result = "unsure"  # 한 음절 어간은 우연히 같은 글자일 수 있다.
        elif has_split_form(stem, text) or (form.endswith("하다") and len(stem) > 2 and stem[:-1] in text):
            result = "unsure"  # 뒤쪽은 '운전을 아주 잘한다' 처럼 사이에 다른 말이 낀 경우
    return result


def has_split_form(stem: str, text: str) -> bool:
    """조사가 끼어 갈라진 합성 용언. '화나다' -> '화가 났다', '공부하다' -> '공부를 했다'"""
    for i in range(1, len(stem)):
        tails = "|".join(map(re.escape, sorted(conjugated_stems(stem[i:]) | {stem[i:]})))
        if re.search(f"{re.escape(stem[:i])}(?:이|가|을|를|은|는|도|만)\\s?(?:{tails})", text):
            return True
    return False


# ---------------------------------------------------------------- 청크 검사

def check_item(item: dict, raw: dict) -> tuple[list[str], list[str]]:
    reasons, warnings = [], []
    for field in FIELDS:
        value = item.get(field)
        if not isinstance(value, str) or not value.strip():
            reasons.append(f"{field}: 비어 있거나 문자열이 아님")
            continue
        bad = bad_characters(value)
        if bad:
            reasons.append(f"{field}: 깨진 문자 또는 제어 문자 {', '.join(bad)}")
        elif unicodedata.normalize("NFC", value) != value:
            reasons.append(f"{field}: 자모나 악센트가 분리된 문자(NFC 아님)")
    extra = sorted(set(item) - set(FIELDS))
    if extra:
        warnings.append(f"스키마에 없는 필드 {extra} (최종 결과에서 빠짐)")
    if reasons:
        return reasons, warnings

    if item["word"] != raw["word"]:
        reasons.append(f"word: raw 의 '{raw['word']}' 와 다름 ('{item['word']}')")
    if raw.get("pos") and item["pos"] != raw["pos"]:
        reasons.append(f"pos: raw 의 '{raw['pos']}' 와 다름 ('{item['pos']}')")
    for field, (low, high) in LENGTHS.items():
        size = len(item[field].strip())
        if not low <= size <= high:
            reasons.append(f"{field}: {size}자 (허용 {low}~{high}자)")
    for field in NO_HANGUL:
        if HANGUL.search(item[field]):
            reasons.append(f"{field}: 한글이 섞여 있음")
    match = find_headword(raw["word"], item["pos"], item["example_ko"])
    if match == "missing":
        reasons.append(f"example_ko: 표제어 '{raw['word']}' 가 보이지 않음")
    elif match == "unsure":
        warnings.append(f"example_ko: 표제어 '{raw['word']}' 의 활용형인지 확인 필요")
    return reasons, warnings


def check_chunk(chunk_id: str, folder: str = "draft") -> dict:
    """raw 와 {folder}/{chunk_id}.json 을 대조한다. merge_final.py 는 folder='passed' 로 다시 부른다."""
    raw = json.loads((CHUNKS_DIR / "raw" / f"{chunk_id}.json").read_text(encoding="utf-8"))
    result = {"chunk_id": chunk_id, "passed": False, "fatal": False, "expected_count": len(raw),
              "failures": [], "warnings": []}

    def fatal(reason: str) -> dict:
        result["fatal"] = True
        result["failures"] = [{"id": "*", "word": "", "reasons": [reason]}]
        return result

    path = CHUNKS_DIR / folder / f"{chunk_id}.json"
    if not path.exists():
        return fatal(f"chunks/{folder}/{chunk_id}.json 이 없음")
    try:
        items = json.loads(path.read_bytes().decode("utf-8-sig"))
    except UnicodeDecodeError as e:
        return fatal(f"UTF-8 이 아님: {e}")
    except json.JSONDecodeError as e:
        return fatal(f"JSON 문법 오류: {e}")
    if not isinstance(items, list) or not all(isinstance(it, dict) for it in items):
        return fatal("최상위가 객체의 배열이 아님")

    raw_by_id = {r["id"]: r for r in raw}
    counts = Counter(str(it.get("id")) for it in items)
    reasons: dict[str, list[str]] = {}
    for rid, r in raw_by_id.items():
        if not counts[rid]:
            known = ", ".join(f"{k}={r[k]}" for k in ("word", "pos", "hint") if r.get(k))
            reasons[rid] = [f"id: draft 에 없음 ({known})"]
    for iid, n in counts.items():
        if iid not in raw_by_id:
            reasons[iid] = ["id: raw 에 없는 ID"]
        elif n > 1:
            reasons[iid] = [f"id: {n}번 중복"]
    for it in items:
        r = raw_by_id.get(str(it.get("id")))
        if r is None:
            continue
        item_reasons, item_warnings = check_item(it, r)
        if item_reasons:
            reasons.setdefault(r["id"], []).extend(item_reasons)
        result["warnings"] += [{"id": r["id"], "word": r["word"], "message": m} for m in item_warnings]

    result["failures"] = [{"id": i, "word": raw_by_id.get(i, {}).get("word", ""), "reasons": rs}
                          for i, rs in sorted(reasons.items())]
    result["passed"] = not reasons
    return result


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Gate 1 결정론적 검사")
    ap.add_argument("chunk_id", help="청크 번호 (예: 001)")
    add_level_argument(ap)
    chunk_id = ap.parse_args().chunk_id.zfill(3)
    if not (CHUNKS_DIR / "raw" / f"{chunk_id}.json").exists():
        print(json.dumps({"chunk_id": chunk_id, "passed": False, "error": f"chunks/raw/{chunk_id}.json 이 없음"},
                         ensure_ascii=False, indent=2))
        return 2
    result = check_chunk(chunk_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
