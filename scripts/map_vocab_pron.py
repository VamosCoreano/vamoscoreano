#!/usr/bin/env python3
"""
scripts/map_vocab_pron.py
표준국어대사전 로컬 SQLite(dist/stdict/stdict.sqlite) + krvocab.json + 예문 파이프라인 결과
(topik_mid_3000.json / topik_adv_4500.json)를 결합하여 TOPIK 3-4(3,000어)와
TOPIK 5-6(4,500어) 전수 발음 매핑 및 진단 리포트를 생성한다.

중요 원칙:
  - krvocab.json의 동음이의어 번호(한국어기초사전 체계)는 표준국어대사전 번호와
    일치하지 않으므로 번호 기반 강제 매핑을 절대 하지 않는다.
  - 동일 표제어+호환 품사 후보들 간에 정규화 발음이 2개 이상으로 갈리면
    전부 REVIEW_HOMONYM_CONFLICT로 격리해 뜻풀이·원어·길잡이말 대조 검수를 강제한다.
  - 품사 불일치(예: krvocab에서 명사를 동사로 잘못 표기한 사례)도 REVIEW_POS_MISMATCH로 격리한다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "dist" / "stdict" / "stdict.sqlite"
KRVOCAB_PATH = ROOT_DIR / "dist" / "krvocab" / "krvocab.json"
OUT_DIR = ROOT_DIR / "dist" / "vocab_pipeline"

SUP_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+$")

CHOSEONG = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNGSEONG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONGSEONG = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"

POS_COMPAT = {
    "명사": {"명사"},
    "의존명사": {"의존 명사", "명사"},
    "동사": {"동사"},
    "형용사": {"형용사"},
    "부사": {"부사"},
    "관형사": {"관형사"},
    "대명사": {"대명사"},
    "수사": {"수사"},
    "감탄사": {"감탄사"},
    "조사": {"조사"},
}

CODA_7 = {
    "ㄱ": "ㄱ", "ㄲ": "ㄱ", "ㅋ": "ㄱ", "ㄳ": "ㄱ", "ㄺ": "ㄱ",
    "ㄴ": "ㄴ", "ㄵ": "ㄴ", "ㄶ": "ㄴ",
    "ㄷ": "ㄷ", "ㅌ": "ㄷ", "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅎ": "ㄷ",
    "ㄹ": "ㄹ", "ㄼ": "ㄹ", "ㄽ": "ㄹ", "ㄾ": "ㄹ", "ㅀ": "ㄹ",
    "ㅁ": "ㅁ", "ㄻ": "ㅁ",
    "ㅂ": "ㅂ", "ㅍ": "ㅂ", "ㅄ": "ㅂ", "ㄿ": "ㅂ",
    "ㅇ": "ㅇ",
}
TENSE_MAP = {"ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ"}
NASAL_MAP = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}
ASPIRATE_MAP = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}


def split_syl(ch: str) -> tuple[int, int, int] | None:
    code = ord(ch) - 0xAC00
    if 0 <= code < 11172:
        return code // 588, (code % 588) // 28, code % 28
    return None


def join_syl(c: int, v: int, f: int) -> str:
    return chr(0xAC00 + c * 588 + v * 28 + f)


def is_trivial_vowel_variant(base: str, alt: str) -> bool:
    if len(base) != len(alt):
        return False
    diff_found = False
    for ch1, ch2 in zip(base, alt):
        if ch1 == ch2:
            continue
        s1, s2 = split_syl(ch1), split_syl(ch2)
        if not s1 or not s2 or s1[0] != s2[0] or s1[2] != s2[2]:
            return False
        j1, j2 = JUNGSEONG[s1[1]], JUNGSEONG[s2[1]]
        if (j1 == "ㅚ" and j2 == "ㅞ") or (j1 == "ㅖ" and j2 == "ㅔ" and CHOSEONG[s1[0]] not in ("ㅇ", "ㄹ")):
            diff_found = True
        else:
            return False
    return diff_found


def is_ui_to_i_variant(base: str, alt: str) -> bool:
    if len(base) != len(alt):
        return False
    diff_found = False
    for ch1, ch2 in zip(base, alt):
        if ch1 == ch2:
            continue
        s1, s2 = split_syl(ch1), split_syl(ch2)
        if not s1 or not s2 or s1[0] != s2[0] or s1[2] != s2[2]:
            return False
        j1, j2 = JUNGSEONG[s1[1]], JUNGSEONG[s2[1]]
        if j1 == "ㅢ" and j2 == "ㅣ":
            diff_found = True
        else:
            return False
    return diff_found


def normalize_stdict_pron(pron_spaced: str) -> tuple[str, str, list[str]]:
    variants = [v.strip() for v in pron_spaced.split("/") if v.strip()]
    if not variants:
        return "", "EMPTY", []
    if len(variants) == 1:
        return variants[0], "SINGLE", variants

    kept = [variants[0]]
    has_ui_i = False
    has_other_multi = False

    for v in variants[1:]:
        if is_trivial_vowel_variant(variants[0], v):
            continue
        v_restore = []
        ok_combo = len(variants[0]) == len(v)
        if ok_combo:
            for ch1, ch2 in zip(variants[0], v):
                if ch1 == ch2:
                    v_restore.append(ch2)
                    continue
                s1, s2 = split_syl(ch1), split_syl(ch2)
                if not s1 or not s2 or s1[0] != s2[0] or s1[2] != s2[2]:
                    ok_combo = False
                    break
                j1, j2 = JUNGSEONG[s1[1]], JUNGSEONG[s2[1]]
                if j1 == "ㅚ" and j2 == "ㅞ":
                    v_restore.append(ch1)
                elif j1 == "ㅖ" and j2 == "ㅔ" and CHOSEONG[s1[0]] not in ("ㅇ", "ㄹ"):
                    v_restore.append(ch1)
                elif j1 == "ㅢ" and j2 == "ㅣ":
                    v_restore.append(ch2)
                else:
                    ok_combo = False
                    break
        if ok_combo:
            restored = "".join(v_restore)
            if restored != variants[0] and is_ui_to_i_variant(variants[0], restored):
                has_ui_i = True
                if restored not in kept:
                    kept.append(restored)
                continue
        if is_ui_to_i_variant(variants[0], v):
            has_ui_i = True
            if v not in kept:
                kept.append(v)
            continue
        has_other_multi = True
        if v not in kept:
            kept.append(v)

    if len(kept) == 1:
        return kept[0], "MULTI_TRIVIAL_VOWEL_DROPPED", kept
    if has_ui_i and not has_other_multi:
        return " / ".join(kept), "MULTI_UI_I_KEPT", kept
    return " / ".join(kept), "MULTI_PHONOLOGICAL_REVIEW", kept


def draft_korean_pron(word: str, is_predicate: bool = False) -> str:
    """외래어/XLS 누락어용 표준발음법 초안 계산(반드시 검수 통과 필요)."""
    chars = list(word)
    syls = [split_syl(ch) for ch in chars]
    if any(s is None for s in syls):
        return word

    n = len(syls)
    res = [list(s) for s in syls]

    for i in range(n - 1):
        c1, v1, f1 = res[i]
        c2, v2, f2 = res[i + 1]
        jong = JONGSEONG[f1]
        cho = CHOSEONG[c2]
        if jong == " ":
            continue

        # 용언 어간 받침 ㄴ/ㅁ/ㄵ/ㄻ/ㄾ/ㄼ + ㄱ/ㄷ/ㅅ/ㅈ 경음화 (표준발음법 제24항, 제25항)
        if is_predicate and i == n - 2 and word.endswith("다") and cho == "ㄷ":
            if jong in ("ㄴ", "ㅁ", "ㄵ", "ㄻ", "ㄾ", "ㄼ", "ㄺ", "ㅄ", "ㄳ"):
                rep = CODA_7.get(jong, jong)
                res[i][2] = JONGSEONG.index(rep)
                res[i + 1][0] = CHOSEONG.index("ㄸ")
                continue

        # 연음
        if cho == "ㅇ" and jong not in ("ㅇ", "ㅎ"):
            if jong in CHOSEONG:
                res[i][2] = 0
                res[i + 1][0] = CHOSEONG.index(jong)
                continue
            double_split = {
                "ㄳ": ("ㄱ", "ㅆ"), "ㄵ": ("ㄴ", "ㅈ"), "ㄺ": ("ㄹ", "ㄱ"),
                "ㄻ": ("ㄹ", "ㅁ"), "ㄼ": ("ㄹ", "ㅂ"), "ㄽ": ("ㄹ", "ㅆ"),
                "ㄾ": ("ㄹ", "ㅌ"), "ㄿ": ("ㄹ", "ㅍ"), "ㅄ": ("ㅂ", "ㅆ"),
            }
            if jong in double_split:
                keep, move = double_split[jong]
                res[i][2] = JONGSEONG.index(keep)
                res[i + 1][0] = CHOSEONG.index(move)
                continue

        # ㅎ 처리
        if jong == "ㅎ":
            if cho == "ㅇ":
                res[i][2] = 0
                continue
            if cho in ASPIRATE_MAP:
                res[i][2] = 0
                res[i + 1][0] = CHOSEONG.index(ASPIRATE_MAP[cho])
                continue
            if cho == "ㅅ":
                res[i][2] = 0
                res[i + 1][0] = CHOSEONG.index("ㅆ")
                continue
            if cho == "ㄴ":
                res[i][2] = JONGSEONG.index("ㄴ")
                continue
        if jong in ("ㄶ", "ㅀ") and cho == "ㅇ":
            res[i][2] = JONGSEONG.index("ㄴ" if jong == "ㄶ" else "ㄹ")
            continue
        if jong in ("ㄶ", "ㅀ") and cho in ASPIRATE_MAP:
            res[i][2] = JONGSEONG.index("ㄴ" if jong == "ㄶ" else "ㄹ")
            res[i + 1][0] = CHOSEONG.index(ASPIRATE_MAP[cho])
            continue

        # 받침 + ㅎ 격음화
        if cho == "ㅎ":
            rep = CODA_7.get(jong, jong)
            if rep in ASPIRATE_MAP:
                res[i][2] = 0
                res[i + 1][0] = CHOSEONG.index(ASPIRATE_MAP[rep])
                continue
            if jong == "ㄺ":
                res[i][2] = JONGSEONG.index("ㄹ")
                res[i + 1][0] = CHOSEONG.index("ㅋ")
                continue
            if jong == "ㄼ":
                res[i][2] = JONGSEONG.index("ㄹ")
                res[i + 1][0] = CHOSEONG.index("ㅍ")
                continue

        # 7종성 중화
        rep = CODA_7.get(jong, jong)
        res[i][2] = JONGSEONG.index(rep)

        # 비음화
        if rep in NASAL_MAP and cho in ("ㄴ", "ㅁ"):
            res[i][2] = JONGSEONG.index(NASAL_MAP[rep])
            continue
        if cho == "ㄹ":
            if rep in ("ㅁ", "ㅇ"):
                res[i + 1][0] = CHOSEONG.index("ㄴ")
                continue
            if rep in NASAL_MAP:
                res[i][2] = JONGSEONG.index(NASAL_MAP[rep])
                res[i + 1][0] = CHOSEONG.index("ㄴ")
                continue

        # 유음화
        if (rep == "ㄴ" and cho == "ㄹ") or (rep == "ㄹ" and cho == "ㄴ"):
            res[i][2] = JONGSEONG.index("ㄹ")
            res[i + 1][0] = CHOSEONG.index("ㄹ")
            continue

        # 경음화
        if rep in ("ㄱ", "ㄷ", "ㅂ") and cho in TENSE_MAP:
            res[i + 1][0] = CHOSEONG.index(TENSE_MAP[cho])
            continue

    last_jong = JONGSEONG[res[-1][2]]
    if last_jong != " ":
        res[-1][2] = JONGSEONG.index(CODA_7.get(last_jong, last_jong))

    return "".join(join_syl(c, v, f) for c, v, f in res)


def pos_matches(kr_pos_str: str, stdict_pos_str: str) -> bool:
    if not kr_pos_str or not stdict_pos_str:
        return False
    kr_parts = [p.strip() for p in re.split(r"[/·,]", kr_pos_str) if p.strip()]
    st_parts = {p.strip() for p in stdict_pos_str.split(",") if p.strip()}
    allowed = set()
    for p in kr_parts:
        allowed |= POS_COMPAT.get(p, {p})
    return bool(allowed & st_parts)


def match_level(
    level: str,
    csv_path: Path,
    examples_json_path: Path,
    cur: sqlite3.Cursor,
    kv_by_id: dict[str, dict],
) -> dict:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    examples = json.loads(examples_json_path.read_text(encoding="utf-8"))
    assert len(csv_rows) == len(examples), f"{level}: CSV({len(csv_rows)}) != JSON({len(examples)})"

    records = []
    status_counts: Counter[str] = Counter()
    norm_kind_counts: Counter[str] = Counter()

    for idx, (row, ex) in enumerate(zip(csv_rows, examples), 1):
        vocab = row["Vocabulario"].strip()
        assert vocab == ex["word"].strip(), f"{level} row {idx}: {vocab} != {ex['word']}"
        clean = SUP_RE.sub("", vocab).strip()
        kr_pos = row["Ref. categoría"].strip()
        tipo = row["Tipo"].strip()
        is_pred = tipo in ("Verbo", "Adjetivo") or any(p in kr_pos for p in ("동사", "형용사"))

        cands = cur.execute(
            "SELECT * FROM entries WHERE clean_word = ? AND unit = '단어'", (clean,)
        ).fetchall()
        if not cands:
            cands = cur.execute(
                "SELECT * FROM entries WHERE clean_spaced = ?", (clean,)
            ).fetchall()

        pos_cands = [c for c in cands if pos_matches(kr_pos, c["pos_list"])]
        pos_fallback = bool(cands and not pos_cands)
        use_cands = pos_cands if pos_cands else cands

        # 발음이 비어있지 않은 후보들 추출 (단, 외래어 homonym이 섞인 경우 비어있는 후보도 기록)
        prons_nonempty = [c for c in use_cands if c["pron_spaced"]]
        prons_empty = [c for c in use_cands if not c["pron_spaced"]]

        normed_entries = []
        for c in prons_nonempty:
            np, nk, _ = normalize_stdict_pron(c["pron_spaced"])
            normed_entries.append((np, nk, c))

        unique_normed = list(dict.fromkeys(x[0] for x in normed_entries))
        stdict_raw_prons = list(dict.fromkeys(c["pron_raw"] for c in prons_nonempty))

        cand_summaries = [
            {
                "raw": c["raw_headword"],
                "hom": c["homonym"],
                "pos": c["pos_list"],
                "origin": c["origin_type"],
                "hanja": c["hanja"],
                "pron_raw": c["pron_raw"],
                "pron_norm": normalize_stdict_pron(c["pron_spaced"])[0] if c["pron_spaced"] else "",
                "def": c["definition"][:180],
            }
            for c in use_cands[:12]
        ]

        match_status = ""
        norm_kind = ""
        proposed_pron = ""
        review_reason = ""

        if not cands:
            match_status = "UNMATCHED_NOT_IN_STDICT"
            norm_kind = "RULE_DRAFT"
            proposed_pron = draft_korean_pron(clean, is_predicate=is_pred)
            review_reason = "표준국어대사전 XLS 덤프에 표제어 없음(누락 구간 또는 신어/합성어) — 표준발음법 검수 필수"
        elif pos_fallback:
            match_status = "REVIEW_POS_MISMATCH"
            norm_kind = normed_entries[0][1] if normed_entries else "LOANWORD_DRAFT"
            proposed_pron = unique_normed[0] if unique_normed else draft_korean_pron(clean, is_predicate=is_pred)
            review_reason = f"품사 불일치(krvocab={kr_pos} vs stdict={list(dict.fromkeys(c['pos_list'] for c in cands))}) — 품사·발음·예문 검수 필수"
        elif not prons_nonempty:
            match_status = "STDICT_EMPTY_PRON"
            norm_kind = "LOANWORD_DRAFT"
            proposed_pron = draft_korean_pron(clean, is_predicate=is_pred)
            origins = list(dict.fromkeys(c["origin_type"] for c in use_cands if c["origin_type"]))
            review_reason = f"표준국어대사전 발음 공란(어종: {','.join(origins) or '미상'}) — 발음 검수 필수"
        elif len(unique_normed) > 1:
            # 호환 품사 내 동음이의어 간 발음이 서로 다름 -> 무조건 길잡이말/뜻풀이 대조 검수!
            match_status = "REVIEW_HOMONYM_CONFLICT"
            norm_kind = "CONFLICT"
            proposed_pron = unique_normed[0]
            review_reason = f"동음이의어 간 발음 충돌({unique_normed}) — 길잡이말·원어·뜻풀이로 확정 필수"
        else:
            proposed_pron = unique_normed[0]
            norm_kind = normed_entries[0][1]
            # 혹시 외래어(발음 공란) 동음이의어와 고유어/한자어 동음이의어가 함께 존재하는 경우 (예: 사인, 쇼, 팬 등)
            has_loanword_hom = any(c["origin_type"] == "외래어" for c in prons_empty)
            if norm_kind == "MULTI_PHONOLOGICAL_REVIEW":
                match_status = "REVIEW_MULTI_PRON"
                review_reason = f"단일 표제어 복수 표준발음({prons_nonempty[0]['pron_spaced']}) — 대표/병기 확정 필요"
            elif has_loanword_hom and proposed_pron != clean:
                match_status = "REVIEW_HOMONYM_CONFLICT"
                review_reason = f"외래어 동음이의어(발음공란)와 한자어/고유어({proposed_pron}) 혼재 — 뜻 대조 필수"
            else:
                match_status = "AUTO_EXACT"

        status_counts[match_status] += 1
        norm_kind_counts[norm_kind] += 1

        records.append({
            "seq": idx,
            "id": row["ID"].strip(),
            "ex_id": ex["id"].strip(),
            "vocab": vocab,
            "clean": clean,
            "tipo": tipo,
            "kr_pos": kr_pos,
            "ref_sentido": row["Ref. sentido"].strip(),
            "ref_aviso": row["Ref. aviso"].strip(),
            "ref_fuente": row["Ref. fuente"].strip(),
            "meaning_es": ex["meaning_es"].strip(),
            "example_ko": ex["example_ko"].strip(),
            "example_es": ex["example_es"].strip(),
            "grammar_note_es": ex["grammar_note_es"].strip(),
            "match_status": match_status,
            "norm_kind": norm_kind,
            "proposed_pron": proposed_pron,
            "stdict_raw_prons": stdict_raw_prons,
            "review_reason": review_reason,
            "stdict_candidates": cand_summaries,
        })

    return {
        "level": level,
        "total": len(records),
        "status_counts": dict(status_counts),
        "norm_kind_counts": dict(norm_kind_counts),
        "records": records,
    }


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    kv_data = json.loads(KRVOCAB_PATH.read_text(encoding="utf-8"))
    kv_by_id = {e["id"]: e for e in kv_data["entries"]}

    summary = {}
    for level, csv_p, ex_p in [
        ("topik34", ROOT_DIR / "content" / "topik34.csv", ROOT_DIR / "content" / "output" / "topik_mid_3000.json"),
        ("topik56", ROOT_DIR / "content" / "topik56.csv", ROOT_DIR / "content" / "topik56" / "output" / "topik_adv_4500.json"),
    ]:
        res = match_level(level, csv_p, ex_p, cur, kv_by_id)
        out_path = OUT_DIR / f"{level}_mapped.json"
        out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        review_items = [r for r in res["records"] if r["match_status"] != "AUTO_EXACT"]
        rev_path = OUT_DIR / f"{level}_review_queue.json"
        rev_path.write_text(json.dumps(review_items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        summary[level] = {
            "total": res["total"],
            "status_counts": res["status_counts"],
            "norm_kind_counts": res["norm_kind_counts"],
            "review_queue_count": len(review_items),
        }
        print(f"\n=== {level.upper()} ({res['total']:,} words) ===")
        for k, v in Counter(res["status_counts"]).most_common():
            print(f"  {k:28s}: {v:4d} ({v*100/res['total']:.2f}%)")
        print("  norm_kinds:", res["norm_kind_counts"])
        print(f"  -> review_queue: {len(review_items)} items")

    (OUT_DIR / "mapping_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
