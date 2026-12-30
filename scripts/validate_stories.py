#!/usr/bin/env python3
"""
scripts/validate_stories.py
Deterministic Gate 1 validator & shared metrics/vocab-coverage engine for Vamos Coreano Stories.

CLI:
  python scripts/validate_stories.py [--level intro | --episode S01_INTRO_001 | --all] [--json] [--root PATH]
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- Constants & Regexes

VALID_LEVELS = ("intro", "topik12", "topik34", "topik56")
VALID_SUBLEVELS = (1, 2, 3)
VALID_GENRES = (
    "daily_slice",
    "comedy_twist",
    "culture_bridge",
    "work_career",
    "podcast_talk",
    "debate_issue",
)
VALID_CHARACTER_IDS = (
    "mateo",
    "valentina",
    "santiago",
    "sofia",
    "carlos",
    "elena",
    "antonio",
    "maria",
    "hyunho",
)
CAST_CHARACTER_IDS = tuple(c for c in VALID_CHARACTER_IDS if c != "hyunho")
VALID_REGISTERS = ("haeyo", "hapsho", "banmal", "haera_narrator")
VALID_EMOTIONS = (
    "neutral",
    "warm",
    "cheerful",
    "curious",
    "surprised",
    "flustered",
    "dry_witty",
    "rushed",
    "empathetic",
    "serious",
    "proud",
    "whisper_aside",
)
VALID_VOCAB_DBS = ("topik1", "topik34", "topik56", "particulas", "custom")
VALID_POS_SLUGS = (
    "sustantivo",
    "verbo",
    "adjetivo",
    "adverbio",
    "numeral",
    "particula",
    "pronombre",
    "determinante",
    "interjeccion",
    "expresion",
)

HANGUL_RE = re.compile(r"[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7ff]")
HANGUL_SYLLABLE_RE = re.compile(r"[가-힣]")
ASCII_LATIN_RE = re.compile(r"[A-Za-z]")
EDGE_PUNCT_RE = re.compile(r'^[\s.,!?…"\'“”‘’«»()\[\]{}<>~:;·\-—]+|[\s.,!?…"\'“”‘’«»()\[\]{}<>~:;·\-—]+$')

VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
FINALS = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
CONTRACTIONS = {"ㅏ": "ㅐ", "ㅓ": "ㅐ", "ㅗ": "ㅘ", "ㅜ": "ㅝㅓ", "ㅡ": "ㅓㅏ", "ㅣ": "ㅕ", "ㅚ": "ㅙ"}
H_CONTRACTIONS = {"ㅏ": "ㅐ", "ㅓ": "ㅐㅔ", "ㅑ": "ㅒ", "ㅕ": "ㅖ"}

NOT_PREDICATE_POS = (
    "명사",
    "의존명사",
    "대명사",
    "수사",
    "부사",
    "관형사",
    "감탄사",
    "조사",
    "sust",
    "adv",
    "pron",
    "num",
    "det",
    "interj",
    "noun",
)

# Constitutional text hygiene patterns
ENGLISH_GRAMMAR_META_TERMS = (
    "noun",
    "nouns",
    "verb",
    "verbs",
    "adjective",
    "adjectives",
    "adverb",
    "adverbs",
    "particle",
    "particles",
    "subject",
    "subjects",
    "object",
    "objects",
    "pronoun",
    "pronouns",
    "tense",
    "tenses",
    "honorific",
    "honorifics",
    "vowel",
    "vowels",
    "consonant",
    "consonants",
    "syllable",
    "syllables",
    "sentence",
    "sentences",
    "speaker",
    "listener",
    "glossary",
    "romanization",
)
ENGLISH_META_RE = re.compile(
    r"(?<![a-záéíóúüñ])(?:" + "|".join(ENGLISH_GRAMMAR_META_TERMS) + r")(?![a-záéíóúüñ])",
    re.IGNORECASE,
)

ROMANIZATION_SLASH_RE = re.compile(
    r"(?<![a-záéíóúüñ])(?:eun/neun|i/ga|eul/reul|euro/ro)(?![a-záéíóúüñ])",
    re.IGNORECASE,
)
ROMANIZATION_WORDS = (
    r"annyeong[a-z]*",
    r"gamsa[a-z]*",
    r"joesong[a-z]*",
    r"haeyo",
    r"banmal",
    r"hapsho",
    r"hangeul",
    r"oppa",
    r"hyung",
    r"noona",
    r"unnie",
    r"ahjussi",
    r"halmeoni",
    r"daebak",
    r"aigoo",
    r"batchim",
)
ROMANIZATION_WORD_RE = re.compile(
    r"(?<![a-záéíóúüñ])(?:" + "|".join(ROMANIZATION_WORDS) + r")(?![a-záéíóúüñ])",
    re.IGNORECASE,
)

STANDALONE_TWO_DOT_RE = re.compile(r"(?<!\.)\.\.(?!\.)")

# Spanish sentence boundary helpers
RAE_ABBREV_RE = re.compile(r"\b(?:Sr|Sra|Dr|Dra)\.|(?:\b[ap]\.\s*m\.)", re.IGNORECASE)
ELLIPSIS_RE = re.compile(r"\.\.\.|…")

# Speech register regexes (intro haeyo lock)
TRAILING_VOCATIVE_RE = re.compile(
    r",\s*[가-힣]+(?:\s+(?:씨|님|선생님|할머니|할아버지|아저씨|기사님|셰프님|누나|형|오빠|언니))?([.!?])$"
)

PRE_COMMA_VOCATIVE_OR_INTERJ = {
    "아",
    "어",
    "자",
    "네",
    "예",
    "어머",
    "하하",
    "아이고",
    "여보세요",
    "휴",
    "그럼",
    "그래서",
    "그리고",
    "하지만",
    "그런데",
    "그러면",
    "마테오",
    "발렌티나",
    "산티아고",
    "소피아",
    "카를로스",
    "엘레나",
    "안토니오",
    "마리아",
    "현호",
    "할머니",
    "할아버지",
    "선생님",
    "아저씨",
    "기사님",
    "셰프님",
    "누나",
    "형",
    "오빠",
    "언니",
    "엄마",
    "아빠",
    "친구",
    "우와",
    "와",
    "세상에",
    "어이쿠",
    "아이쿠",
    "글쎄요",
    "아니요",
    "때",
    "그때",
    "아까",
    "이제",
    "원래",
    "벌써",
    "아마",
    "진짜",
    "혼자",
    "먼저",
    "모두",
    "아직",
    "지금",
    "오늘",
    "내일",
    "어제",
    "모레",
    "여기",
    "거기",
    "저기",
    "커피",
    "차",
    "물",
    "빵",
    "피자",
    "파스타",
    "라떼",
    "아메리카노",
    "케이크",
    "사과",
    "우유",
    "김밥",
    "떡볶이",
    "고양이",
    "강아지",
    "사이다",
    "콜라",
    "바나나",
    "망고",
    "토마토",
    "치즈",
    "버터",
    "아침",
    "저녁",
    "시간",
    "씨",
    "님",
}

A1_CORE_SURFACE_TOKENS: dict[str, list[str]] = {
    "씨": [],
    "그": [],
    "그럼": ["V00625"],  # contraction of 그러면
    "자": [],
    "어머": [],
    "아": [],
    "와": [],
    "하하": [],
    "휴": [],
}

OBSTRUENT_CODAS = set("ㄱㄲㅋㄳㄺㄷㅅㅆㅈㅊㅌㅂㅍㅄㄿ")
LAX_OBSTRUENT_LEADS = {0, 3, 7, 9, 12}  # ㄱ, ㄷ, ㅂ, ㅅ, ㅈ
NASAL_LEADS = {2, 6}  # ㄴ, ㅁ

MARIA_SUBJECT_RE = re.compile(
    r"마리아\s+(?:할머니(?:가|는|께서|도|만)|선생님(?:이|은|께서|도|만))"
)
SUBJECT_HONORIFIC_SUFFIXES = (
    "세요",
    "으세요",
    "셔요",
    "으셔요",
    "셨어요",
    "으셨어요",
    "시네요",
    "으시네요",
    "시군요",
    "으시군요",
    "시죠",
    "으시죠",
    "시나요",
    "으시나요",
    "실까요",
    "으실까요",
    "실래요",
    "으실래요",
    "시겠어요",
    "으시겠어요",
    "시거든요",
    "으시거든요",
    "시잖아요",
    "으시잖아요",
    "시는데요",
    "으시는데요",
    "신",
    "으신",
    "실",
    "으실",
    "시는",
    "으시는",
    "시고",
    "으시고",
    "셔서",
    "으셔서",
    "시니",
    "으시니",
    "시니까",
    "으시니까",
    "시면",
    "으시면",
    "시면서",
    "으시면서",
    "시며",
    "으시며",
    "시던",
    "으시던",
    "셨던",
    "으셨던",
    "셨고",
    "으셨고",
    "셨는데",
    "으셨는데",
    "셨지만",
    "으셨지만",
    "셨을",
    "으셨을",
    "시다가",
    "으시다가",
    "시자",
    "으시자",
    "시려고",
    "으시려고",
    "셔도",
    "으셔도",
    "셨겠어요",
    "으셨겠어요",
    "계세요",
    "드세요",
    "주무세요",
    "말씀하세요",
)
SUBJECT_HONORIFIC_STEMS = ("계시", "계셨", "드시", "드셨", "주무시", "주무셨", "말씀하", "편찮으")

PRE_COMMA_BANMAL_FINITE = {
    "괜찮아",
    "고마워",
    "미안해",
    "사랑해",
    "좋아해",
    "싫어해",
    "알아",
    "몰라",
    "맞아",
    "아니야",
    "그래",
    "있어",
    "없어",
    "먹어",
    "마셔",
    "봐",
    "와",
    "가",
    "해",
    "줘",
    "알겠어",
    "어때",
    "그렇지",
    "있지",
    "없지",
    "맞지",
    "좋지",
    "고맙다",
    "미안하다",
    "반갑다",
    "맛있어",
    "맛없어",
    "재미있어",
    "예뻐",
    "귀여워",
    "추워",
    "더워",
    "아파",
    "바빠",
    "피곤해",
    "배고파",
    "행복해",
    "잘가",
    "빨리와",
    "조심해",
    "기다려",
    "앉아",
    "일어나",
}

# Obligatory lexical phonological triggers (rule 6b)
OBLIGATORY_LEXICAL_PRON = ("학교", "학생", "식당", "같이", "어떻게")

# Proper nouns & true loanwords (excluded from evaluated_tokens ONLY if not found in TOPIK 1/34/56)
PROPER_NOUNS = {
    "마테오",
    "발렌티나",
    "산티아고",
    "소피아",
    "카를로스",
    "엘레나",
    "안토니오",
    "마리아",
    "현호",
    "아르헨티나",
    "칠레",
    "페루",
    "도미니카",
    "도미니카공화국",
    "코스타리카",
    "에스파냐",
    "강남",
    "홍대",
    "명동",
    "제주도",
    "한강",
    "경복궁",
    "남산",
    "인사동",
    "이태원",
}

TRUE_LOANWORDS = {
    "아메리카노",
    "아이스",
    "라떼",
    "에스프레소",
    "카푸치노",
    "핫초코",
    "아이스티",
    "레몬티",
    "밀크티",
    "스무디",
    "바닐라",
    "초코",
    "초콜릿",
    "쿠키",
    "머핀",
    "크루아상",
    "피자",
    "파스타",
    "샐러드",
    "샌드위치",
    "치즈",
    "버터",
    "햄버거",
    "스테이크",
    "타코",
    "엠파나다",
    "아레파",
    "알파호르",
    "츄러스",
    "아이스크림",
    "오렌지",
    "레몬",
    "바나나",
    "망고",
    "아보카도",
    "토마토",
    "스티커",
    "블록",
    "헤드폰",
    "이어폰",
    "셰프",
    "마테",
    "와이파이",
    "스마트폰",
    "노트북",
    "마이크",
    "유튜브",
    "팟캐스트",
    "인스타그램",
    "카톡",
    "테니스",
    "배드민턴",
    "리모컨",
    "에어컨",
    "엘리베이터",
    "에스컬레이터",
    "버스",
    "마트",
    "슈퍼마켓",
    "로비",
    "와인",
    "소파",
    "테이블",
    "컵",
    "포크",
    "나이프",
    "스푼",
    "냅킨",
    "티슈",
    "수프",
    "가운",
    "디저트",
    "필름",
    "카메라",
    "메뉴",
    "메뉴판",
    "알바",
    "아저씨",  # Mandated Character-Bible address honorific for Antonio (not present in TOPIK DBs)
}

# Particle stripping rules: ordered longest-first where needed, mapping surface -> canonical particle ID
PARTICLE_STRIP_TABLE: list[tuple[str, str]] = [
    ("에게서", "p-egeseo-hanteseo"),
    ("한테서", "p-egeseo-hanteseo"),
    ("에서", "p-eseo"),
    ("께서", "p-kkeseo"),
    ("으로", "p-euro"),
    ("하고", "p-hago"),
    ("이랑", "p-irang"),
    ("에게", "p-ege-hante"),
    ("한테", "p-ege-hante"),
    ("부터", "p-buteo"),
    ("까지", "p-kkaji"),
    ("보다", "p-boda"),
    ("처럼", "p-cheoreom-gachi"),
    ("같이", "p-cheoreom-gachi"),
    ("이나", "p-ina"),
    ("은", "p-eun-neun"),
    ("는", "p-eun-neun"),
    ("이", "p-i-ga"),
    ("가", "p-i-ga"),
    ("을", "p-eul-reul"),
    ("를", "p-eul-reul"),
    ("에", "p-e"),
    ("로", "p-euro"),
    ("도", "p-do"),
    ("만", "p-man"),
    ("와", "p-wa-gwa"),
    ("과", "p-wa-gwa"),
    ("랑", "p-irang"),
    ("께", "p-kke"),
    ("의", "p-ui"),
    ("나", "p-ina"),
    ("서", "p-eseo"),
]

PARTICLE_SUFFIXES_FOR_GLOSSARY = tuple(
    sorted(
        {
            p[0]
            for p in PARTICLE_STRIP_TABLE
        }
        | {
            "이에요",
            "예요",
            "이요",
            "요",
            "이죠",
            "죠",
            "이었어요",
            "였어요",
            "이고",
            "이나",
            "들이",
            "들은",
            "들을",
            "들의",
            "들도",
            "들만",
            "들에",
            "들에게",
            "들한테",
            "들하고",
            "들",
            "님",
            "님이",
            "님은",
            "님을",
            "님께",
            "님께서",
            "님도",
            "님만",
            "님하고",
            "에서도",
            "에서만",
            "에는",
            "에도",
            "에만",
            "으로는",
            "으로도",
            "으로만",
            "로는",
            "로도",
            "로만",
            "부터도",
            "부터는",
            "까지도",
            "까지는",
            "께서는",
            "께서도",
            "에게는",
            "에게도",
            "한테는",
            "한테도",
        },
        key=len,
        reverse=True,
    )
)

COPULA_AND_NOUN_ENDINGS = (
    "이었어요",
    "였어요",
    "이에요",
    "예요",
    "인가요",
    "인데요",
    "이군요",
    "이네요",
    "이죠",
    "이요",
    "이고",
    "이라서",
    "여서",
    "죠",
    "요",
)

PREDICATE_ENDINGS = (
    "으시겠어요",
    "시겠어요",
    "으셨어요",
    "셨어요",
    "시었어요",
    "으셨네요",
    "셨네요",
    "으세요",
    "세요",
    "으셔요",
    "셔요",
    "시네요",
    "시군요",
    "시죠",
    "시고",
    "으시면",
    "시면",
    "으셔서",
    "셔서",
    "으시는",
    "시는",
    "으신",
    "신",
    "으실",
    "실",
    "었어요",
    "았어요",
    "였어요",
    "했어요",
    "겠어요",
    "을까요",
    "ㄹ까요",
    "을래요",
    "ㄹ래요",
    "을게요",
    "ㄹ게요",
    "는데요",
    "은데요",
    "ㄴ데요",
    "거든요",
    "잖아요",
    "으려고요",
    "려고요",
    "어요",
    "아요",
    "여요",
    "해요",
    "네요",
    "군요",
    "나요",
    "은가요",
    "ㄴ가요",
    "지요",
    "죠",
    "고요",
    "서요",
    "요",
    "어서",
    "아서",
    "여서",
    "해서",
    "서",
    "으러",
    "러",
    "지만",
    "는데",
    "은데",
    "ㄴ데",
    "으면",
    "면",
    "으니까",
    "니까",
    "기도",
    "기는",
    "기를",
    "고",
    "기",
    "게",
    "지",
    "는",
    "은",
    "을",
)

T34_EXTRA_COPULA_ENDINGS = (
    "이거든요",
    "이잖아요",
    "이더라고요",
    "이던데요",
    "이라면서요",
    "이래요",
    "이대요",
    "이야",
    "야",
    "이거든",
    "이잖아",
    "이던데",
    "이라서",
    "라서",
    "이니",
    "인지",
    "인",
    "입니다",
    "입니까",
    "이었습니다",
    "였습니다",
    "이었군요",
    "였군요",
    "이었네요",
    "였네요",
    "이었죠",
    "였죠",
    "이었거든요",
    "였거든요",
    "이었잖아요",
    "였잖아요",
    "이었는데",
    "였는데",
    "이었어",
    "였어",
    "이네",
    "이군",
    "인데",
    "네",
    "잖아",
    "거든",
    "던데",
    "엔",
    "이라는",
    "라는",
    "이라면",
    "라면",
    "이라",
    "이니까",
    "니까",
    "이자",
    "자",
    "이신",
    "신",
    "이지만",
    "지만",
    "이지",
    "지",
    "대로",
)

T34_EXTRA_PREDICATE_ENDINGS = (
    "으시더라고요",
    "시더라고요",
    "으시던데요",
    "시던데요",
    "으시거든요",
    "시거든요",
    "으시잖아요",
    "시잖아요",
    "으셨거든요",
    "셨거든요",
    "으셨잖아요",
    "셨잖아요",
    "으셨더라고요",
    "셨더라고요",
    "으셨던데요",
    "셨던데요",
    "으셨는데",
    "셨는데",
    "으셨죠",
    "셨죠",
    "으셨나요",
    "셨나요",
    "으셨대요",
    "셨대요",
    "으십니다",
    "십니다",
    "으십니까",
    "십니까",
    "으셨습니다",
    "셨습니다",
    "었거든요",
    "았거든요",
    "였거든요",
    "했거든요",
    "었잖아요",
    "았잖아요",
    "였잖아요",
    "했잖아요",
    "었더라고요",
    "았더라고요",
    "였더라고요",
    "했더라고요",
    "었었는데",
    "았었는데",
    "했었는데",
    "었네요",
    "았네요",
    "였네요",
    "했네요",
    "었군요",
    "았군요",
    "였군요",
    "했군요",
    "었죠",
    "았죠",
    "였죠",
    "했죠",
    "었나요",
    "았나요",
    "였나요",
    "했나요",
    "었대요",
    "았대요",
    "였대요",
    "했대요",
    "었거든",
    "았거든",
    "였거든",
    "했거든",
    "었잖아",
    "았잖아",
    "였잖아",
    "했잖아",
    "었더니",
    "았더니",
    "였더니",
    "했더니",
    "었는지",
    "았는지",
    "였는지",
    "했는지",
    "었는데",
    "았는데",
    "였는데",
    "했는데",
    "었으면",
    "았으면",
    "였으면",
    "했으면",
    "었습니다",
    "았습니다",
    "였습니다",
    "했습니다",
    "겠습니다",
    "겠네요",
    "겠군요",
    "겠어요",
    "겠어",
    "겠지",
    "더라고요",
    "던데요",
    "다면서요",
    "다면서",
    "느라고",
    "느라",
    "다가는",
    "다가",
    "더니",
    "더라도",
    "을수록",
    "ㄹ수록",
    "을텐데",
    "ㄹ텐데",
    "을걸요",
    "ㄹ걸요",
    "을게요",
    "을게",
    "ㄹ게",
    "을래",
    "ㄹ래",
    "을지",
    "ㄹ지",
    "을지도",
    "ㄹ지도",
    "어야지",
    "아야지",
    "해야지",
    "어야죠",
    "아야죠",
    "해야죠",
    "어야",
    "아야",
    "여야",
    "해야",
    "어도",
    "아도",
    "여도",
    "해도",
    "다고요",
    "냐고요",
    "라고요",
    "자고요",
    "다고",
    "냐고",
    "라고",
    "자고",
    "대요",
    "래요",
    "재요",
    "냐고",
    "거든",
    "잖아",
    "던데",
    "네요",
    "군요",
    "구나",
    "네",
    "군",
    "습니다",
    "습니까",
    "ㅂ니다",
    "ㅂ니까",
    "는다",
    "는다니",
    "는지",
    "은지",
    "ㄴ지",
    "었어",
    "았어",
    "였어",
    "했어",
    "었지",
    "았지",
    "였지",
    "했지",
    "었니",
    "았니",
    "했니",
    "어",
    "아",
    "여",
    "해",
    "니",
    "냐",
    "자",
    "다",
    "던",
    "며",
    "으며",
    "면서",
    "으면서",
    "도록",
    "려고",
    "으려고",
    "거나",
    "든지",
    "ㄴ다",
    "ㄴ대요",
    "ㄴ다고",
    "게요",
    "까요",
    "까",
    "래요",
    "래",
    "자마자",
    "다시피",
    "던가요",
    "던데",
    "나",
    "으니",
    "았으니",
    "었으니",
    "했으니",
    "았나",
    "었나",
    "했나",
    "셨나",
    "으셨나",
    "시니",
    "으시니",
    "시니까",
    "으시니까",
    "시잖아요",
    "으시잖아요",
    "시거든요",
    "으시거든요",
    "았다고",
    "었다고",
    "했다고",
    "았냐고",
    "었냐고",
    "했냐고",
    "기만",
    "기로",
    "기에는",
    "기에",
    "한데",
    "할게요",
    "할까요",
    "할래요",
    "할까",
    "할지",
    "해야",
    "해도",
    "해서",
    "했어",
    "했다",
    "했는데",
    "됐어요",
    "됐네요",
    "됐거든요",
    "됐잖아요",
    "됐죠",
    "됐는데",
    "돼요",
    "돼",
    "될게요",
    "될까요",
    "될",
    "된",
    "되는",
    "되는데",
    "되면서",
    "드릴게요",
    "드려요",
    "드렸어요",
    "드리고",
    "드리면",
    "드리려고",
    "주실게요",
    "주실까요",
    "주셔서",
    "주셨어요",
    "주셨네요",
    "주시니",
    "주세요",
    "줄게요",
    "줄래요",
    "줄까",
    "줘요",
    "줬어요",
    "줘서",
    "어쩌죠",
    "어쩌지",
    "에요",
    "니까요",
    "으니까요",
    "는데도",
    "은데도",
    "ㄴ데도",
    "었는데도",
    "았는데도",
    "였는데도",
    "했는데도",
    "면서도",
    "으면서도",
    "으시면서",
    "시면서",
    "으시며",
    "시며",
    "으시고",
    "시고",
    "으시네요",
    "으셔도",
    "셔도",
    "으셨겠어요",
    "셨겠어요",
    "을까",
    "ㄹ까",
    "더라",
    "으려면",
    "려면",
    "겠는데",
    "겠구나",
    "야겠네요",
    "어야겠네요",
    "아야겠네요",
    "해야겠네요",
    "야겠어요",
    "어야겠어요",
    "아야겠어요",
    "해야겠어요",
    "해졌어요",
    "해졌네요",
    "해졌다고",
    "해지면",
    "해지네요",
    "해져요",
    "해져서",
    "해지고",
    "어졌어요",
    "아졌어요",
    "어지면",
    "아지면",
    "어져요",
    "아져요",
    "어졌다고",
    "아졌다고",
    "니다",
    "니까",
    "실래요",
    "으실래요",
    "셨을",
    "으셨을",
    "시다가",
    "으시다가",
    "시던",
    "으시던",
    "시기에",
    "으시기에",
    "시다시피",
    "으시다시피",
    "셨다시피",
    "으셨다시피",
    "시길",
    "으시길",
    "길",
    "다니",
    "셨다니",
    "으셨다니",
    "ㄴ가요",
    "은가요",
    "인가요",
    "겠네",
    "겠다고",
    "겠다던",
    "기는",
    "기가",
    "기를",
    "기까지",
    "기보다",
    "하기보다",
    "긴",
    "라",
    "느냐가",
    "느냐",
    "다는",
    "ㄴ다는",
    "는다는",
    "어지다",
    "아지다",
    "해지다",
    "어지고",
    "아지고",
    "해지고",
    "어지기",
    "아지기",
    "해지기",
    "어질",
    "아질",
    "해질",
    "어질지도",
    "아질지도",
    "해질지도",
    "어진",
    "아진",
    "해진",
    "어진다고",
    "아진다고",
    "해진다고",
    "어지는데",
    "아지는데",
    "해지는데",
    "어지더라고요",
    "아지더라고요",
    "해지더라고요",
    "어져서",
    "아져서",
    "해져서",
    "어졌어요",
    "아졌어요",
    "해졌어요",
    "어져요",
    "아져요",
    "해져요",
    "어지네요",
    "아지네요",
    "해지네요",
    "여져요",
    "여졌어요",
    "여져서",
    "여지네요",
    "워졌어요",
    "워지고",
    "워져서",
    "워하시는",
    "워하기보다",
)

T34_HADA_SUFFIXES = (
    "하면서도",
    "했는데도",
    "하셨어요",
    "하시네요",
    "하시면서",
    "하시며",
    "하세요",
    "하려고",
    "할게요",
    "할까요",
    "할래요",
    "했어요",
    "했네요",
    "했는데",
    "하면서",
    "하네요",
    "하군요",
    "할게",
    "할까",
    "했다",
    "해서",
    "해야",
    "해도",
    "해요",
    "하고",
    "하면",
    "하며",
    "하는",
    "하지",
    "하게",
    "하죠",
    "해",
    "한",
    "할",
)

T34_EXTRA_COPULA_SUFFIXES = (
    "끼리",
    "짜리",
    "째",
    "에도",
    "에만",
    "에는",
    "뿐이에요",
    "뿐이거든요",
    "뿐이잖아요",
    "뿐인데",
    "뿐이다",
    "뿐",
    "분들이",
    "분들은",
    "분들을",
    "분들께",
    "분들",
    "분이",
    "분은",
    "분을",
    "분께",
    "분께서",
    "분",
    "따라",
    "마다",
    "씩",
    "쯤",
    "밖에",
    "조차",
    "마저",
    "로는",
    "로도",
    "로만",
    "으로는",
    "으로도",
    "으로만",
    "보다",
    "보다도",
    "처럼",
    "같이",
    "만큼",
    "라도",
    "이라도",
    "라든지",
    "이라든지",
    "든지",
    "이든지",
    "나마",
    "이나마",
    "야말로",
    "이야말로",
    "이라고",
    "라고",
    "이란",
    "란",
    "히",
    "이",
)

T34_CORE_FUNCTION_WORDS = {
    "것",
    "거",
    "거예요",
    "거야",
    "거든",
    "거죠",
    "걸요",
    "걸",
    "게",
    "건",
    "수",
    "뿐",
    "만큼",
    "줄",
    "편",
    "뻔",
    "적",
    "채",
    "듯",
    "쪽",
    "데",
    "바",
    "중",
    "채로",
    "대로",
    "이제",
    "아까",
    "아까는",
    "그때",
    "그때는",
    "훨씬",
    "그렇게",
    "이렇게",
    "저렇게",
    "어떻게",
    "어때",
    "어때요",
    "어쩌죠",
    "어쩌지",
    "뭐라고",
    "뭐라",
    "뭐",
    "뭔가",
    "세상에",
    "앗",
    "어이쿠",
    "허",
    "응",
    "야",
    "어",
    "아",
    "와",
    "우와",
    "휴",
    "하하",
    "호호",
    "음",
    "글쎄",
    "글쎄요",
    "진짜",
    "완전히",
    "평소",
    "평소보다",
    "정각",
    "정각에",
    "하마터면",
    "이쪽으로",
    "저쪽으로",
    "그쪽으로",
    "이쪽",
    "저쪽",
    "그쪽",
    "요리",
    "출근",
    "퇴근",
    "도착",
    "출발",
    "시작",
    "준비",
    "공부",
    "운동",
    "연습",
    "설명",
    "질문",
    "대답",
    "약속",
    "걱정",
    "생각",
    "기억",
    "인사",
    "감사",
    "사과",
    "부탁",
    "추천",
    "예약",
    "주문",
    "배달",
    "포장",
    "결혼",
    "졸업",
    "입학",
    "이해",
    "노력",
    "도전",
    "성공",
    "실패",
    "포기",
    "확인",
    "저장",
    "검색",
    "선택",
    "결정",
    "고민",
    "집중",
    "표현",
    "정리",
    "청소",
    "빨래",
    "이사",
    "산책",
    "구경",
    "쇼핑",
    "교환",
    "환불",
    "취소",
    "다이어트",
    "필요",
    "가능",
    "불가능",
    "부족",
    "충분",
    "간단",
    "완벽",
    "정확",
    "자연",
    "특별",
    "모셔다",
    "모시",
    "옷",
    "생활",
    "최고",
    "이미",
    "어서",
    "옛날",
    "무척",
    "푹",
    "이틀",
    "그날",
    "그건",
    "뭘",
    "뭘까",
    "테니",
    "텐데",
    "텐데요",
    "터",
    "댁",
    "물론",
    "잠시",
    "대한",
    "위해",
    "위해서",
    "다들",
    "첫",
    "모든",
    "옛",
    "만한",
    "그렇죠",
    "무엇보다",
    "오랫동안",
    "세상",
    "말씀",
    "대학",
    "고등학교",
    "음료",
    "보름달",
    "수의사",
    "반려동물",
    "웃음",
    "최근",
    "일부",
    "정",
}

T34_CORE_PRED_STEMS = {
    "싶",
    "두",
    "갖",
    "가지",
    "데려오",
    "데려와",
    "내려오",
    "내려와",
    "올라오",
    "올라와",
    "바라보",
    "바라봐",
    "맛보",
    "맛봐",
    "받아들이",
    "받아들여",
    "책임지",
    "책임져",
    "돌리",
    "돌려",
    "흔들",
    "굵",
    "진하",
    "인정하",
    "대비하",
    "마치",
    "마쳐",
    "불안하",
    "조급하",
    "여유롭",
    "든든하",
    "깔끔하",
    "성실하",
}

# Common 1-syllable TOPIK 1 nouns safe for compound decomposition (excluding particles/verbs)
COMPOUND_SAFE_1SYL_NOUNS = {
    "꽃",
    "집",
    "방",
    "차",
    "물",
    "빵",
    "밥",
    "문",
    "길",
    "비",
    "눈",
    "손",
    "발",
    "입",
    "귀",
    "코",
    "배",
    "돈",
    "일",
    "책",
    "병",
    "약",
    "옷",
    "신",
    "맛",
    "끝",
    "앞",
    "옆",
    "뒤",
    "위",
    "밑",
    "안",
    "밖",
    "산",
    "강",
    "달",
    "해",
    "별",
    "밤",
    "낮",
    "봄",
    "꿈",
    "힘",
    "말",
    "글",
    "잔",
    "개",
    "명",
    "시",
    "분",
    "초",
    "원",
    "층",
    "번",
    "권",
    "살",
    "반",
    "법",
    "줄",
    "쪽",
    "새",
    "첫",
    "한",
    "두",
    "세",
    "네",
}


# ---------------------------------------------------------------- Syllable & Morphological Helpers

def split_syllable(ch: str) -> tuple[int, str, str]:
    code = ord(ch) - 0xAC00
    return code // 588, VOWELS[code % 588 // 28], FINALS[code % 28]


def join_syllable(lead: int, vowel: str, final: str = " ") -> str:
    return chr(0xAC00 + lead * 588 + VOWELS.index(vowel) * 28 + FINALS.index(final))


REGULAR_S_STEMS = {"씻", "웃", "벗", "솟", "빼앗", "빗"}


def conjugated_stems(stem: str, include_rieul_drop: bool = True) -> set[str]:
    """Generate conjugated/irregular stem variants (aligned with gate1_check.py + extended A1 irregulars)."""
    if not stem:
        return set()
    head, last = stem[:-1], stem[-1]
    if not ("가" <= last <= "힣"):
        return set()
    lead, vowel, final = split_syllable(last)
    tails: set[str] = set()
    if final == " ":
        for v in vowel + CONTRACTIONS.get(vowel, "") + ("ㅔ" if last == "시" else ""):
            tails |= {join_syllable(lead, v, f) for f in " ㄴㄹㅁㅂㅆ"}
        # '푸다' -> '퍼'
        if stem == "푸":
            tails |= {"퍼", "펐"}
        # '르' irregular (모르다 -> 몰라, 부르다 -> 불러, 빠르다 -> 빨라)
        if last == "르" and head and ("가" <= head[-1] <= "힣"):
            p_lead, p_vowel, p_final = split_syllable(head[-1])
            if p_final == " ":
                doubled = head[:-1] + join_syllable(p_lead, p_vowel, "ㄹ")
                return {head + t for t in tails} | {doubled + t for t in "라러랐렀"}
    elif final == "ㄹ":
        if include_rieul_drop:
            tails = {join_syllable(lead, vowel, f) for f in " ㄴㅂㄻ"}
        else:
            tails = {join_syllable(lead, vowel, f) for f in "ㄴㄹㅁㅂ"}
    elif final == "ㄷ":
        tails = {join_syllable(lead, vowel, "ㄹ")}
    elif final == "ㅅ":
        if stem not in REGULAR_S_STEMS and not any(stem.endswith(r) for r in REGULAR_S_STEMS):
            tails = {join_syllable(lead, vowel)}
    elif final == "ㅂ":
        tails = {join_syllable(lead, vowel) + t for t in "우운울움웁워웠와왔"}
    elif final == "ㅎ":
        tails = {join_syllable(lead, vowel, f) for f in " ㄴㄹㅁㅂ"}
        tails |= {join_syllable(lead, v, f) for v in H_CONTRACTIONS.get(vowel, "") for f in " ㅆ"}
    return {head + t for t in tails}


def headword_forms(word: str) -> list[str]:
    text = re.sub(r"\(.*?\)", "", word)
    parts = (re.sub(r"[0-9⁰¹²³⁴-⁹~\-]", "", p).strip() for p in re.split(r"[/,·]", text))
    return [p for p in parts if p]


def is_predicate_entry(form: str, pos: str) -> bool:
    if form in ("이다", "아니다"):
        return True
    tokens = [t for t in re.split(r"[/·,\s]+", pos.lower()) if t]
    return len(form) > 1 and form.endswith("다") and not any(t.startswith(NOT_PREDICATE_POS) for t in tokens)


def strip_edge_punct(token: str) -> str:
    return EDGE_PUNCT_RE.sub("", token)


# ---------------------------------------------------------------- Lexicon Bundle

@dataclass
class Lexicons:
    topik1_by_id: dict[str, dict]
    topik1_day1_12_ids: set[str]
    topik34_by_id: dict[str, dict]
    topik56_by_id: dict[str, dict]
    particulas_by_id: dict[str, dict]

    # Lookup maps: surface/stem -> list of IDs (sorted deterministically)
    t1_forms: dict[str, list[str]]
    t1_pred_stems: dict[str, list[str]]
    t1_compound_parts: dict[str, list[str]]

    t34_forms: dict[str, list[str]]
    t34_pred_stems: dict[str, list[str]]

    t56_forms: dict[str, list[str]]
    t56_pred_stems: dict[str, list[str]]

    particle_forms: dict[str, str]
    # Stem-internal phoneticChange triggers from topik1-vocab.json
    phonetic_stem_triggers: list[tuple[str, bool, str]]  # (surface_stem, require_consonant_after, label)


def _add_form(mapping: dict[str, list[str]], form: str, item_id: str) -> None:
    if not form:
        return
    bucket = mapping.setdefault(form, [])
    if item_id not in bucket:
        bucket.append(item_id)


def _index_vocab_items(
    items: list[dict],
    word_key: str,
    pos_key: str,
    forms_map: dict[str, list[str]],
    pred_map: dict[str, list[str]],
) -> None:
    for item in items:
        item_id = item["id"]
        raw_word = item[word_key]
        pos = item.get(pos_key, "")
        for form in headword_forms(raw_word):
            _add_form(forms_map, form, item_id)
            if " " in form:
                for sub in form.split():
                    if len(sub) >= 2:
                        _add_form(forms_map, sub, item_id)
            if is_predicate_entry(form, pos):
                stem = form[:-1]
                _add_form(pred_map, stem, item_id)
                for c_stem in conjugated_stems(stem, include_rieul_drop=True):
                    _add_form(pred_map, c_stem, item_id)


def _build_phonetic_triggers(t1_items: list[dict]) -> list[tuple[str, bool, str]]:
    """Build stem-internal phoneticChange triggers from topik1-vocab.json per SPEC §5.6."""
    triggers: list[tuple[str, bool, str]] = []
    seen: set[tuple[str, bool]] = set()
    for item in t1_items:
        if not item.get("phoneticChange"):
            continue
        kr = item["krClean"]
        pos = item.get("pos", "")
        pron_variants = [p.strip() for p in item["pron"].split("/")]
        pron0 = pron_variants[0]

        # Exclude 1-syllable items to avoid substring collisions like 의 in 의사/의자
        # (몇 is handled in rule 6b; coda+vowel boundaries like 앞에/낮에 are handled in rule 6b).
        if len(kr) <= 1:
            continue

        # Skip slash items whose first pronunciation option is unchanged (optional)
        if len(pron_variants) > 1 and pron0 == kr:
            continue

        # Skip hapsho expressions forbidden by haeyo lock anyway
        if kr in ("감사합니다", "죄송합니다"):
            continue

        if pos in ("verbo", "adjetivo") and kr.endswith("다") and pron0.endswith(("다", "따", "타")):
            stem = kr[:-1]
            pron_stem = pron0[:-1]
            # Exclude citation-only '-다 -> -따' changes (e.g., 작다->작따, 귀엽다->귀엽따, 가깝다->가깝따)
            if stem == pron_stem:
                continue
            # Check if ONLY the final coda of stem neutralized (e.g. 있다->읻따, 좋다->조타, 앉다->안따)
            if len(stem) >= 1 and len(pron_stem) == len(stem) and stem[:-1] == pron_stem[:-1]:
                s_last, p_last = stem[-1], pron_stem[-1]
                if "가" <= s_last <= "힣" and "가" <= p_last <= "힣":
                    sl, sv, _ = split_syllable(s_last)
                    pl, pv, _ = split_syllable(p_last)
                    if sl == pl and sv == pv:
                        # Before vowel, rule 6b handles it; before consonant (있고, 없지만, 좋지만), require pron
                        key = (stem, True)
                        if key not in seen:
                            seen.add(key)
                            triggers.append((stem, True, f"{kr}->{pron0}"))
                        continue

            # Genuine stem-internal change (e.g. 일어나다->이러나다, 시작하다->시자카다, 필요하다->피료하다)
            key = (stem, False)
            if key not in seen:
                seen.add(key)
                triggers.append((stem, False, f"{kr}->{pron0}"))
            if stem.endswith("하"):
                hae_stem = stem[:-1] + "해"
                key_hae = (hae_stem, False)
                if key_hae not in seen:
                    seen.add(key_hae)
                    triggers.append((hae_stem, False, f"{kr}->{pron0}"))
        else:
            # Non-predicate multi-syllable item
            if " " in kr:
                continue
            # Check if ONLY final coda neutralized (이것->이걷, 다섯->다섣, 여덟->여덜)
            if len(kr) == len(pron0) and kr[:-1] == pron0[:-1]:
                s_last, p_last = kr[-1], pron0[-1]
                if "가" <= s_last <= "힣" and "가" <= p_last <= "힣":
                    sl, sv, _ = split_syllable(s_last)
                    pl, pv, _ = split_syllable(p_last)
                    if sl == pl and sv == pv:
                        key = (kr, True)
                        if key not in seen:
                            seen.add(key)
                            triggers.append((kr, True, f"{kr}->{pron0}"))
                        continue
            key = (kr, False)
            if key not in seen:
                seen.add(key)
                triggers.append((kr, False, f"{kr}->{pron0}"))
    return triggers


def load_lexicons(root: Path) -> Lexicons:
    t1_raw = json.loads((root / "data" / "topik1-vocab.json").read_text(encoding="utf-8"))
    t34_raw = json.loads((root / "data" / "topik34-vocab.json").read_text(encoding="utf-8"))
    t56_raw = json.loads((root / "content" / "topik56" / "output" / "topik_adv_4500.json").read_text(encoding="utf-8"))
    pt_raw = json.loads((root / "data" / "particulas-db.json").read_text(encoding="utf-8"))

    t1_items = t1_raw["items"]
    t34_items = t34_raw["items"]
    t56_items = t56_raw if isinstance(t56_raw, list) else t56_raw["items"]
    pt_items = pt_raw["particles"]

    topik1_by_id = {it["id"]: it for it in t1_items}
    topik1_day1_12_ids = {it["id"] for it in t1_items if it.get("day", 99) <= 12}
    topik34_by_id = {it["id"]: it for it in t34_items}
    topik56_by_id = {it["id"]: it for it in t56_items}
    particulas_by_id = {it["id"]: it for it in pt_items}

    t1_forms: dict[str, list[str]] = {}
    t1_pred_stems: dict[str, list[str]] = {}
    _index_vocab_items(t1_items, "krClean", "pos", t1_forms, t1_pred_stems)

    # Explicit contractions & spoken forms per SPEC §5.9
    contraction_map = {
        "한": "V00126",   # 하나 -> 한
        "두": "V00127",   # 둘 -> 두
        "세": "V00128",   # 셋 -> 세
        "네": "V00129",   # 넷 -> 네 (and V00022 네)
        "스무": "V00136", # 스물 -> 스무
        "제": "V00001",   # 저 + 의 -> 제
        "내": "V00002",   # 나 + 의 -> 내
        "네": "V00002",   # 너 + 의
        "내가": "V00002", # 나 + 가
        "제가": "V00001", # 저 + 가
        "네가": "V00002", # 너 + 가
        "누가": "V00020", # 누구 + 가
        "이거": "V00101", # 이것 -> 이거
        "그거": "V00102", # 그것 -> 그거
        "저거": "V00103", # 저것 -> 저거
    }
    for form, vid in contraction_map.items():
        if vid in topik1_by_id:
            _add_form(t1_forms, form, vid)

    # Compound-noun safe parts from topik1
    t1_compound_parts: dict[str, list[str]] = {}
    for it in t1_items:
        pos = it.get("pos", "")
        kr = it["krClean"]
        if pos in ("sustantivo", "numeral", "determinante"):
            if len(kr) >= 2 or kr in COMPOUND_SAFE_1SYL_NOUNS:
                _add_form(t1_compound_parts, kr, it["id"])
    for c_form, vid in (("한", "V00126"), ("두", "V00127"), ("세", "V00128"), ("네", "V00129")):
        if vid in topik1_by_id:
            _add_form(t1_compound_parts, c_form, vid)

    t34_forms: dict[str, list[str]] = {}
    t34_pred_stems: dict[str, list[str]] = {}
    _index_vocab_items(t34_items, "krClean", "pos", t34_forms, t34_pred_stems)

    t56_forms: dict[str, list[str]] = {}
    t56_pred_stems: dict[str, list[str]] = {}
    _index_vocab_items(t56_items, "word", "pos", t56_forms, t56_pred_stems)

    particle_forms: dict[str, str] = {}
    for surface, pid in PARTICLE_STRIP_TABLE:
        if pid in particulas_by_id:
            particle_forms[surface] = pid
    for pt in pt_items:
        for cf in pt.get("canonicalForms", []):
            particle_forms.setdefault(cf, pt["id"])

    phonetic_stem_triggers = _build_phonetic_triggers(t1_items)

    return Lexicons(
        topik1_by_id=topik1_by_id,
        topik1_day1_12_ids=topik1_day1_12_ids,
        topik34_by_id=topik34_by_id,
        topik56_by_id=topik56_by_id,
        particulas_by_id=particulas_by_id,
        t1_forms=t1_forms,
        t1_pred_stems=t1_pred_stems,
        t1_compound_parts=t1_compound_parts,
        t34_forms=t34_forms,
        t34_pred_stems=t34_pred_stems,
        t56_forms=t56_forms,
        t56_pred_stems=t56_pred_stems,
        particle_forms=particle_forms,
        phonetic_stem_triggers=phonetic_stem_triggers,
    )


# ---------------------------------------------------------------- Token Analysis & Metrics

CONTRACTION_PARTICLES: dict[str, str] = {
    "제가": "p-i-ga",
    "내가": "p-i-ga",
    "네가": "p-i-ga",
    "누가": "p-i-ga",
    "제": "p-ui",
    "내": "p-ui",
}


def _strip_particles_iter(
    token: str,
    known_bases: set[str] | None = None,
    non_pred_bases: set[str] | None = None,
) -> tuple[str, list[str]]:
    """Iteratively strip trailing Korean particles (e.g. 집에서도 -> 집 + 에서 + 도)."""
    cur = token
    found_particles: list[str] = []
    for _ in range(3):
        if known_bases and cur in known_bases:
            break
        stripped = False
        for suf, pid in PARTICLE_STRIP_TABLE:
            if len(cur) > len(suf) and cur.endswith(suf):
                cand = cur[: -len(suf)]
                # '서' (colloquial contraction of '에서') only strips off known non-predicate place/noun bases (e.g. 여기서 -> 여기)
                if suf == "서" and (not non_pred_bases or cand not in non_pred_bases):
                    continue
                cur = cand
                found_particles.append(pid)
                stripped = True
                break
        if not stripped:
            break
    return cur, found_particles


def _decompose_compound(token: str, parts_map: dict[str, list[str]]) -> list[str] | None:
    """Decompose a compound noun into 2+ parts from topik1_compound_parts (DP)."""
    n = len(token)
    if n < 2:
        return None
    dp: list[list[str] | None] = [None] * (n + 1)
    dp[0] = []
    for i in range(n):
        if dp[i] is None:
            continue
        for j in range(i + 1, n + 1):
            piece = token[i:j]
            if piece in parts_map and len(piece) < n:
                cand = dp[i] + [parts_map[piece][0]]
                if dp[j] is None or len(cand) < len(dp[j]):
                    dp[j] = cand
    if dp[n] is not None and len(dp[n]) >= 2:
        return dp[n]
    return None


def _match_tier_token(
    eo: str,
    lex: Lexicons,
    preferred_t1_ids: set[str],
    level: str | None = None,
    preferred_t34_ids: set[str] | None = None,
) -> tuple[str, list[str], list[str], list[str], list[str]]:
    """
    Classify a single punctuation-stripped eojeol into:
      tier: 'excluded' | 'topik1' | 'topik34' | 'topik56' | 'oov'
      t1_ids, t34_ids, t56_ids, particle_ids
    """
    if not eo:
        return "excluded", [], [], [], []

    # Strip trailing direct-quote particles like 식사하셨어요?'라고 -> 식사하셨어요
    if level in ("topik34", "topik56"):
        m_quote = re.match(r"^([가-힣]+)[.!?…]*['\"”’](?:라고|이라고|고|하고|라며)$", eo)
        if m_quote:
            eo = m_quote.group(1)

    pref34 = preferred_t34_ids or set()

    def pick_id(ids: list[str]) -> str:
        for i in ids:
            if i in preferred_t1_ids or i in pref34:
                return i
        return ids[0]

    # Pure Arabic digits (e.g., "2", "10", "5,000") -> numeral in topik1 tier
    if re.fullmatch(r"[0-9,]+", eo):
        return "topik1", [], [], [], []

    # Direct contraction particle check (제가, 내가, 누가, 제, 내)
    extra_particles: list[str] = []
    if eo in CONTRACTION_PARTICLES:
        extra_particles.append(CONTRACTION_PARTICLES[eo])

    # 1. ALL TOPIK 1 & exclusion checks BEFORE any TOPIK 34 / TOPIK 56 fallback
    if eo in lex.t1_forms:
        return "topik1", [pick_id(lex.t1_forms[eo])], [], [], extra_particles
    if eo in A1_CORE_SURFACE_TOKENS:
        return "topik1", list(A1_CORE_SURFACE_TOKENS[eo]), [], [], extra_particles
    if level in ("topik34", "topik56") and eo in T34_CORE_FUNCTION_WORDS:
        return "topik1", [], [], [], extra_particles

    # Check proper noun / loanword directly
    if eo in PROPER_NOUNS or eo in TRUE_LOANWORDS:
        return "excluded", [], [], [], extra_particles

    # Direct bare predicate stem in TOPIK 1 (e.g., "가" in "가 주세요", "서" in "서 있어요")
    if eo in lex.t1_pred_stems:
        return "topik1", [pick_id(lex.t1_pred_stems[eo])], [], [], extra_particles

    # 2. Try stripping copula / noun endings & particles, and predicate endings
    non_pred_bases = set(lex.t1_forms) | set(A1_CORE_SURFACE_TOKENS) | PROPER_NOUNS | TRUE_LOANWORDS
    all_t1_known = non_pred_bases | set(lex.t1_pred_stems)
    all_t34_known = set(lex.t34_forms) | set(lex.t34_pred_stems)
    all_t56_known = set(lex.t56_forms) | set(lex.t56_pred_stems)
    all_known = all_t1_known | all_t34_known | all_t56_known

    # Generate candidate bases by stripping particles and/or copula/plural/honorific/predicate suffixes
    candidates: list[tuple[str, list[str]]] = []

    # Branch A: iterative particle stripping stopping if a known form is hit
    base_p, p_ids = _strip_particles_iter(eo, all_known, non_pred_bases)
    candidates.append((base_p, p_ids))

    # Branch B: strip copula/noun ending then particles (e.g., 마테오예요, 책이에요, 할머니께서요)
    copula_endings = (
        COPULA_AND_NOUN_ENDINGS + T34_EXTRA_COPULA_ENDINGS + T34_EXTRA_COPULA_SUFFIXES
        if level in ("topik34", "topik56")
        else COPULA_AND_NOUN_ENDINGS
    )
    for end in copula_endings:
        if len(eo) > len(end) and eo.endswith(end):
            stem_c = eo[: -len(end)]
            candidates.append((stem_c, []))
            b_cp, cp_ids = _strip_particles_iter(stem_c, all_known, non_pred_bases)
            candidates.append((b_cp, cp_ids))
            if stem_c.endswith("들") and len(stem_c) > 1:
                candidates.append((stem_c[:-1], []))
            if level in ("topik34", "topik56") and len(stem_c) >= 2:
                # Allow stripping compound suffixes like 분+들+이, 뿐+이+거든요
                for end2 in T34_EXTRA_COPULA_SUFFIXES:
                    if len(stem_c) > len(end2) and stem_c.endswith(end2):
                        candidates.append((stem_c[: -len(end2)], []))

    # Branch C: plural -들 / honorific -님 / -씨 after particle stripping
    if base_p.endswith("들") and len(base_p) > 1:
        candidates.append((base_p[:-1], p_ids))
    if base_p.endswith(("님", "씨")) and len(base_p) > 1:
        candidates.append((base_p[:-1], p_ids))

    # Branch D: digits + counter (e.g., "2시", "2시에", "10분", "1,000원")
    for base_cand, pids_cand in list(candidates):
        m_num = re.match(r"^[0-9,]+([가-힣]+)$", base_cand)
        if m_num:
            candidates.append((m_num.group(1), pids_cand))

    # Branch E: predicate endings
    pred_endings = (
        PREDICATE_ENDINGS + T34_EXTRA_PREDICATE_ENDINGS
        if level in ("topik34", "topik56")
        else PREDICATE_ENDINGS
    )
    pred_candidates: list[tuple[str, list[str]]] = []
    if eo.endswith("세요") and len(eo) > 2:
        # Prefer -시다 stems (드시다->드세, 계시다->계세, 주무시다->주무세) before stripping -세요
        pred_candidates.append((eo[:-1], []))
    for end in pred_endings:
        if len(eo) > len(end) and eo.endswith(end):
            if end == "서" and eo == "어서":
                continue
            stem_v = eo[: -len(end)]
            pred_candidates.append((stem_v, []))
    pred_candidates.append((eo, []))

    # Evaluate ALL TOPIK 1 stages completely BEFORE any TOPIK 34 / TOPIK 56 fallback
    for cand, c_pids in candidates:
        if cand in lex.t1_forms:
            return "topik1", [pick_id(lex.t1_forms[cand])], [], [], extra_particles + c_pids
        if cand in A1_CORE_SURFACE_TOKENS:
            return "topik1", list(A1_CORE_SURFACE_TOKENS[cand]), [], [], extra_particles + c_pids
    for cand, c_pids in pred_candidates:
        if cand in lex.t1_pred_stems:
            return "topik1", [pick_id(lex.t1_pred_stems[cand])], [], [], extra_particles + c_pids

    # Check compound decomposition in T1 BEFORE falling back to T34/T56 or OOV
    for cand, c_pids in candidates:
        if len(cand) >= 2:
            comp_ids = _decompose_compound(cand, lex.t1_compound_parts)
            if comp_ids:
                return "topik1", comp_ids, [], [], extra_particles + c_pids

    # Pure particle form (e.g. "까지")
    if eo in lex.particle_forms:
        return "topik1", [], [], [], extra_particles + [lex.particle_forms[eo]]

    # Proper nouns & loanwords after stripping particles/copula
    for cand, c_pids in candidates:
        if cand in PROPER_NOUNS or cand in TRUE_LOANWORDS:
            return "excluded", [], [], [], extra_particles + c_pids

    # 3. TOPIK 34 fallback
    if eo in lex.t34_forms:
        return "topik34", [], [pick_id(lex.t34_forms[eo])], [], extra_particles
    for cand, c_pids in candidates:
        if cand in lex.t34_forms:
            return "topik34", [], [pick_id(lex.t34_forms[cand])], [], extra_particles + c_pids
    for cand, c_pids in pred_candidates:
        if cand in lex.t34_pred_stems:
            return "topik34", [], [pick_id(lex.t34_pred_stems[cand])], [], extra_particles + c_pids
    if level in ("topik34", "topik56"):
        # Add noun root stripped from noun+하다 conjugations (e.g., 처방해 -> 처방, 간호할게요 -> 간호)
        for hsuf in T34_HADA_SUFFIXES:
            if len(eo) > len(hsuf) + 1 and eo.endswith(hsuf):
                candidates.append((eo[: -len(hsuf)], []))
        for cand, c_pids in candidates:
            if cand in T34_CORE_FUNCTION_WORDS:
                return "topik1", [], [], [], extra_particles + c_pids
            if cand in lex.t1_forms:
                return "topik1", [pick_id(lex.t1_forms[cand])], [], [], extra_particles + c_pids
            if cand in lex.t34_forms:
                return "topik34", [], [pick_id(lex.t34_forms[cand])], [], extra_particles + c_pids
            # Match noun root of a -하다/-되다/-히다/-리다/-기다 predicate in TOPIK 1/34
            if len(cand) >= 2:
                if (cand + "하") in lex.t1_pred_stems or (cand + "되") in lex.t1_pred_stems:
                    return "topik1", [pick_id(lex.t1_pred_stems.get(cand + "하") or lex.t1_pred_stems[cand + "되"])], [], [], extra_particles + c_pids
                if (cand + "하") in lex.t34_pred_stems or (cand + "되") in lex.t34_pred_stems:
                    return "topik34", [], [pick_id(lex.t34_pred_stems.get(cand + "하") or lex.t34_pred_stems[cand + "되"])], [], extra_particles + c_pids
        # Check core intermediate stems, passive/causative/aux compound stems, and fused ㄹ/ㄴ/ㅆ codas
        for cand, c_pids in pred_candidates:
            if cand in T34_CORE_PRED_STEMS:
                return "topik1", [], [], [], extra_particles + c_pids
            # Compound aux stems ending in 가/오/주/드리/보 (e.g., 걸어가세요 -> 걸어가 -> 걸, 돌려드릴게요 -> 돌려)
            for aux_end in ("어가", "아가", "어오", "아오", "어주", "아주", "어드리", "아드리", "여드리", "어보", "아보"):
                if len(cand) > len(aux_end) and cand.endswith(aux_end):
                    aux_root = cand[: -len(aux_end)]
                    if aux_root in lex.t1_pred_stems or aux_root in T34_CORE_PRED_STEMS:
                        ids = [pick_id(lex.t1_pred_stems[aux_root])] if aux_root in lex.t1_pred_stems else []
                        return "topik1", ids, [], [], extra_particles + c_pids
                    if aux_root in lex.t34_pred_stems:
                        return "topik34", [], [pick_id(lex.t34_pred_stems[aux_root])], [], extra_particles + c_pids
            if len(cand) >= 2:
                if (cand + "하") in lex.t1_pred_stems or (cand + "되") in lex.t1_pred_stems:
                    return "topik1", [pick_id(lex.t1_pred_stems.get(cand + "하") or lex.t1_pred_stems[cand + "되"])], [], [], extra_particles + c_pids
                if (cand + "하") in lex.t34_pred_stems or (cand + "되") in lex.t34_pred_stems:
                    return "topik34", [], [pick_id(lex.t34_pred_stems.get(cand + "하") or lex.t34_pred_stems[cand + "되"])], [], extra_particles + c_pids
                if cand[-1] in ("히", "리", "기", "이", "추", "춰", "혀", "려", "겨") and len(cand) >= 2:
                    root = cand[:-1]
                    if root in lex.t1_pred_stems:
                        return "topik1", [pick_id(lex.t1_pred_stems[root])], [], [], extra_particles + c_pids
                    if root in lex.t34_pred_stems:
                        return "topik34", [], [pick_id(lex.t34_pred_stems[root])], [], extra_particles + c_pids
            # Strip final fused ㄹ/ㄴ/ㅆ/ㅂ coda for -(으)ㄹ게요 / -(으)ㄴ데 / -았/었 / -ㅂ니다 (e.g., 갈 -> 가, 합 -> 하, 십 -> 시, 쁩 -> 쁘)
            if len(cand) >= 1:
                last_c = cand[-1]
                if "가" <= last_c <= "힣":
                    l_i, v_i, f_i = split_syllable(last_c)
                    if f_i in ("ㄹ", "ㄴ", "ㅆ", "ㅂ"):
                        unfused = cand[:-1] + join_syllable(l_i, v_i, " ")
                        if unfused in lex.t1_pred_stems or unfused in T34_CORE_PRED_STEMS:
                            ids = [pick_id(lex.t1_pred_stems[unfused])] if unfused in lex.t1_pred_stems else []
                            return "topik1", ids, [], [], extra_particles + c_pids
                        if unfused in lex.t34_pred_stems:
                            return "topik34", [], [pick_id(lex.t34_pred_stems[unfused])], [], extra_particles + c_pids
                        # Also handle honorific -시 + ㅂ니다 (e.g. 안녕하십 -> 안녕하시 -> 안녕하)
                        if unfused.endswith("시") and len(unfused) >= 2:
                            hon_base = unfused[:-1]
                            if hon_base in lex.t1_pred_stems or hon_base in T34_CORE_PRED_STEMS:
                                ids = [pick_id(lex.t1_pred_stems[hon_base])] if hon_base in lex.t1_pred_stems else []
                                return "topik1", ids, [], [], extra_particles + c_pids
                            if hon_base in lex.t34_pred_stems:
                                return "topik34", [], [pick_id(lex.t34_pred_stems[hon_base])], [], extra_particles + c_pids
                        # Also handle ㅂ-irregular before -워지다 (e.g. 가벼워졌어요 -> 가벼 -> 가볍)
                        if f_i == " ":
                            b_stem = cand[:-1] + join_syllable(l_i, v_i, "ㅂ")
                            if b_stem in lex.t1_pred_stems or b_stem in T34_CORE_PRED_STEMS:
                                ids = [pick_id(lex.t1_pred_stems[b_stem])] if b_stem in lex.t1_pred_stems else []
                                return "topik1", ids, [], [], extra_particles + c_pids
                            if b_stem in lex.t34_pred_stems:
                                return "topik34", [], [pick_id(lex.t34_pred_stems[b_stem])], [], extra_particles + c_pids
                    elif f_i == " ":
                        b_stem = cand[:-1] + join_syllable(l_i, v_i, "ㅂ")
                        if b_stem in lex.t1_pred_stems or b_stem in T34_CORE_PRED_STEMS:
                            ids = [pick_id(lex.t1_pred_stems[b_stem])] if b_stem in lex.t1_pred_stems else []
                            return "topik1", ids, [], [], extra_particles + c_pids
                        if b_stem in lex.t34_pred_stems:
                            return "topik34", [], [pick_id(lex.t34_pred_stems[b_stem])], [], extra_particles + c_pids

    # 4. TOPIK 56 fallback
    if eo in lex.t56_forms:
        return "topik56", [], [], [lex.t56_forms[eo][0]], extra_particles
    for cand, c_pids in candidates:
        if cand in lex.t56_forms:
            return "topik56", [], [], [lex.t56_forms[cand][0]], extra_particles + c_pids
    for cand, c_pids in pred_candidates:
        if cand in lex.t56_pred_stems:
            return "topik56", [], [], [lex.t56_pred_stems[cand][0]], extra_particles + c_pids

    # Final check: if base_p is a pure particle form (e.g. "까지")
    if eo in lex.particle_forms:
        return "topik1", [], [], [], extra_particles + [lex.particle_forms[eo]]

    return "oov", [], [], [], extra_particles + p_ids


def compute_episode_metrics(
    episode: dict,
    lexicons: Lexicons,
    roadmap_entry: dict | None = None,
) -> tuple[dict, dict]:
    """
    Shared deterministic metrics & vocab coverage calculator (used by Gate 1 & build_stories_bundle.py).
    Returns (metrics_dict, vocab_ledger_record).
    """
    turns = episode.get("turns", [])
    turn_count = len(turns)
    all_sentences: list[dict] = []
    for t in turns:
        all_sentences.extend(t.get("sentences", []))
    sentence_count = len(all_sentences)

    ep_level = episode.get("level")
    preferred_t1_ids: set[str] = set()
    preferred_t34_ids: set[str] = set()
    if roadmap_entry:
        for vid in roadmap_entry.get("assignedVocabIds", []):
            if vid.startswith("V"):
                preferred_t1_ids.add(vid)
            elif vid.startswith("M"):
                preferred_t34_ids.add(vid)
    glossary_vocab_ids: list[str] = []
    for g in episode.get("glossary", []):
        vref = g.get("vocabRef", {})
        if vref.get("id"):
            glossary_vocab_ids.append(vref["id"])
            if vref.get("db") == "topik1":
                preferred_t1_ids.add(vref["id"])
            elif vref.get("db") == "topik34":
                preferred_t34_ids.add(vref["id"])

    total_eojeols = 0
    n_t1 = 0
    n_t34 = 0
    n_t56 = 0
    n_oov = 0

    detected_t1: set[str] = set()
    detected_t34: set[str] = set()
    detected_t56: set[str] = set()
    detected_particles: set[str] = set(episode.get("learningFocus", {}).get("targetParticleIds", []))
    for g in episode.get("glossary", []):
        vref = g.get("vocabRef", {})
        if vref.get("db") == "particulas" and vref.get("id"):
            detected_particles.add(vref["id"])

    oov_tokens: list[str] = []

    ko_only_sum = 0.0
    es_only_sum = 0.0

    for s in all_sentences:
        ko = s.get("ko", "")
        es = s.get("es", "")
        audio = s.get("audio", {})
        tts_ko = audio.get("ttsSpeedKo", 0.8) or 0.8
        tts_es = audio.get("ttsSpeedEs", 1.0) or 1.0
        pause_ko = audio.get("pauseAfterKoMs", 1300) or 0
        pause_es = audio.get("pauseAfterEsMs", 600) or 0

        ko_no_space_len = len(re.sub(r"\s+", "", ko))
        ko_only_sum += ko_no_space_len / (4.5 * tts_ko) + (pause_ko / 1000.0)
        es_only_sum += len(es.split()) / (2.5 * tts_es) + (pause_es / 1000.0)

        raw_eojeols = ko.split()
        total_eojeols += len(raw_eojeols)
        for raw_eo in raw_eojeols:
            eo = strip_edge_punct(raw_eo)
            if not eo:
                continue
            tier, t1_ids, t34_ids, t56_ids, p_ids = _match_tier_token(
                eo, lexicons, preferred_t1_ids, level=ep_level, preferred_t34_ids=preferred_t34_ids
            )
            detected_particles.update(p_ids)
            if tier == "excluded":
                continue
            elif tier == "topik1":
                n_t1 += 1
                detected_t1.update(t1_ids)
            elif tier == "topik34":
                n_t34 += 1
                detected_t34.update(t34_ids)
            elif tier == "topik56":
                n_t56 += 1
                detected_t56.update(t56_ids)
            else:
                n_oov += 1
                oov_tokens.append(eo)

    denom = max(1, n_t1 + n_t34 + n_t56 + n_oov)
    avg_ko_words = round(total_eojeols / max(1, sentence_count), 2)
    ko_only_sec = round(ko_only_sum, 1)
    bilingual_sec = round(ko_only_sec + es_only_sum, 1)

    metrics = {
        "turnCount": turn_count,
        "sentenceCount": sentence_count,
        "avgKoreanWordsPerSentence": avg_ko_words,
        "estimatedAudioSec": {
            "koOnly": ko_only_sec,
            "bilingualPair": bilingual_sec,
        },
        "vocabCoverage": {
            "topik1Ratio": round(n_t1 / denom, 4),
            "topik34Ratio": round(n_t34 / denom, 4),
            "topik56Ratio": round(n_t56 / denom, 4),
            "oovRatio": round(n_oov / denom, 4),
        },
    }

    ledger_record = {
        "level": episode.get("level"),
        "subLevel": episode.get("subLevel"),
        "glossaryVocabIds": glossary_vocab_ids,
        "detectedTopik1Ids": sorted(detected_t1),
        "detectedTopik34Ids": sorted(detected_t34),
        "detectedTopik56Ids": sorted(detected_t56),
        "detectedParticleIds": sorted(detected_particles),
        "oovTokens": oov_tokens,
    }
    return metrics, ledger_record


# ---------------------------------------------------------------- Hygiene & Text Checks

def _check_unicode_recursive(obj: Any, path: str, issues: list[dict], target_id: str) -> None:
    if isinstance(obj, str):
        bad = sorted(
            {
                f"U+{ord(c):04X}"
                for c in obj
                if c == "\ufffd" or unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn")
            }
        )
        if bad:
            issues.append(
                {
                    "id": target_id,
                    "rule": "UNICODE_CONTROL_CHAR",
                    "path": path,
                    "message": f"Broken or control character(s) found: {', '.join(bad)}",
                }
            )
        if unicodedata.normalize("NFC", obj) != obj:
            issues.append(
                {
                    "id": target_id,
                    "rule": "UNICODE_NOT_NFC",
                    "path": path,
                    "message": "Text is not NFC-normalized",
                }
            )
        if "`" in obj or "**" in obj:
            issues.append(
                {
                    "id": target_id,
                    "rule": "RAW_MARKDOWN",
                    "path": path,
                    "message": "Raw markdown (` or **) is forbidden",
                }
            )
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _check_unicode_recursive(item, f"{path}[{idx}]", issues, target_id)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _check_unicode_recursive(v, f"{path}.{k}", issues, target_id)


def _check_paired_rae_punct(text: str, allow_korean_citations: bool) -> list[str]:
    errors: list[str] = []
    check_text = text
    if allow_korean_citations:
        check_text = re.sub(r"(?<=[가-힣])[?!]+", "", check_text)

    for open_ch, close_ch in (("¿", "?"), ("¡", "!")):
        depth = 0
        unmatched_close = False
        for ch in check_text:
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                if depth == 0:
                    unmatched_close = True
                else:
                    depth -= 1
        if unmatched_close or depth != 0:
            errors.append(f"Unpaired RAE punctuation '{open_ch}...{close_ch}'")

    if "?." in text or "!." in text or "…." in text:
        errors.append("Invalid punctuation sequence ('?.', '!.', or '….')")
    if STANDALONE_TWO_DOT_RE.search(text):
        errors.append("Standalone '..' is forbidden (use '...' or '…')")
    return errors


def _check_spanish_hygiene(
    text: str,
    path: str,
    target_id: str,
    issues: list[dict],
    forbid_hangul: bool,
    allow_korean_citations: bool = False,
) -> None:
    if forbid_hangul and HANGUL_RE.search(text):
        issues.append(
            {
                "id": target_id,
                "rule": "HANGUL_IN_SPANISH",
                "path": path,
                "message": f"Hangul characters forbidden in '{path}': {text}",
            }
        )

    m_eng = ENGLISH_META_RE.search(text)
    if m_eng:
        issues.append(
            {
                "id": target_id,
                "rule": "ENGLISH_META_TERM",
                "path": path,
                "message": f"English grammar/meta term '{m_eng.group(0)}' forbidden in '{path}'",
            }
        )

    m_rom_slash = ROMANIZATION_SLASH_RE.search(text)
    if m_rom_slash:
        issues.append(
            {
                "id": target_id,
                "rule": "ROMANIZATION_IN_SPANISH",
                "path": path,
                "message": f"Romanized Korean '{m_rom_slash.group(0)}' forbidden in '{path}'",
            }
        )

    m_rom_word = ROMANIZATION_WORD_RE.search(text)
    if m_rom_word:
        issues.append(
            {
                "id": target_id,
                "rule": "ROMANIZATION_IN_SPANISH",
                "path": path,
                "message": f"Romanized Korean '{m_rom_word.group(0)}' forbidden in '{path}'",
            }
        )

    for err in _check_paired_rae_punct(text, allow_korean_citations):
        issues.append(
            {
                "id": target_id,
                "rule": "RAE_PUNCTUATION",
                "path": path,
                "message": f"{err} in '{path}': {text}",
            }
        )


def _check_korean_no_latin(text: str, path: str, target_id: str, issues: list[dict]) -> None:
    if ASCII_LATIN_RE.search(text):
        issues.append(
            {
                "id": target_id,
                "rule": "LATIN_IN_KOREAN",
                "path": path,
                "message": f"ASCII Latin letters forbidden in Korean field '{path}': {text}",
            }
        )


# ---------------------------------------------------------------- Alignment & Register Checks

def _has_internal_ko_boundary(ko: str) -> bool:
    masked = ELLIPSIS_RE.sub(" ", ko)
    masked = re.sub(r"(?<=\d)\.(?=\d)", " ", masked)
    return bool(re.search(r"[.!?]\s+\S", masked.strip()))


def _has_internal_es_boundary(es: str) -> bool:
    masked = RAE_ABBREV_RE.sub("ABBR", es)
    masked = ELLIPSIS_RE.sub(" ", masked)
    masked = re.sub(r"(?<=\d)\.(?=\d)", " ", masked)
    return bool(re.search(r'[.!?](?:["”»])?\s+\S', masked.strip()))


def _has_coda_rieul_or_bieup_nida(word: str) -> bool:
    if len(word) < 2:
        return False
    if word.endswith(("습니다", "습니까")):
        return True
    if word.endswith(("니다", "니까")):
        prev = word[-3] if len(word) >= 3 else ""
        if "가" <= prev <= "힣":
            _, _, coda = split_syllable(prev)
            return coda == "ㅂ"
    return False


def _has_coda_n_da(word: str) -> bool:
    if len(word) < 2 or not word.endswith("다"):
        return False
    if word.endswith(("는다", "었다", "았다", "였다", "했다", "겠다", "이다", "아니다", "란다", "단다")):
        return True
    prev = word[-2]
    if "가" <= prev <= "힣":
        _, _, coda = split_syllable(prev)
        return coda in ("ㄴ", "ㄶ")
    return False


def _is_general_banmal_pre_comma(tok: str, lex: Lexicons | None) -> bool:
    if tok.endswith(("요", "죠")):
        return False
    if tok in PRE_COMMA_VOCATIVE_OR_INTERJ or tok in PROPER_NOUNS or tok in TRUE_LOANWORDS:
        return False
    if lex is not None:
        non_pred_bases = set(lex.t1_forms) | set(lex.t34_forms) | set(A1_CORE_SURFACE_TOKENS) | PROPER_NOUNS | TRUE_LOANWORDS
        base_tok, _ = _strip_particles_iter(tok, non_pred_bases, non_pred_bases)
        if tok in lex.t1_forms or tok in lex.t34_forms or base_tok in non_pred_bases:
            return False
    if tok in PRE_COMMA_BANMAL_FINITE:
        return True
    if re.search(r"(?:었어|았어|였어|했어|겠어|을게|ㄹ게|을래|ㄹ래|어야지|아야지|했지|었지|았지|이야)$", tok):
        return True
    last_ch = tok[-1]
    if "가" <= last_ch <= "힣":
        _, vowel, coda = split_syllable(last_ch)
        if coda == " " and vowel in ("ㅏ", "ㅓ", "ㅐ", "ㅕ", "ㅘ", "ㅝ", "ㅙ", "ㅑ"):
            return True
        if last_ch in ("지", "니"):
            # Exclude connective -(으)니 (e.g., 많으니, 없으니, 좋으니, 얻었으니) from banmal interrogative -니
            if tok.endswith(("으니", "었으니", "았으니", "했으니", "였으니")):
                return False
            return True
    return False


def _has_subject_honorific(ko: str) -> bool:
    for raw_tok in ko.split():
        eo = strip_edge_punct(raw_tok)
        if not eo:
            continue
        if eo.endswith(SUBJECT_HONORIFIC_SUFFIXES):
            return True
        if any(st in eo for st in SUBJECT_HONORIFIC_STEMS):
            return True
    return False


def _check_haeyo_sentence(
    ko: str,
    speaker: str,
    path: str,
    ep_id: str,
    issues: list[dict],
    lex: Lexicons | None = None,
) -> None:
    stripped = ko.strip()
    # 1. Maria honorific guard (SPEC §5.5)
    if speaker != "maria" and "마리아" in stripped:
        for m in re.finditer(r"마리아", stripped):
            after = stripped[m.end() :]
            if not (after.startswith(" 할머니") or after.startswith(" 선생님")):
                issues.append(
                    {
                        "id": ep_id,
                        "rule": "MARIA_HONORIFIC_GUARD",
                        "path": path,
                        "message": f"Mention of 마리아 by '{speaker}' must be '마리아 할머니' or '마리아 선생님': {ko}",
                    }
                )
                break

    # 1b. Maria subject honorific -(으)시- guard
    if MARIA_SUBJECT_RE.search(stripped) and not _has_subject_honorific(stripped):
        issues.append(
            {
                "id": ep_id,
                "rule": "MARIA_SUBJECT_HONORIFIC",
                "path": path,
                "message": f"Subject '마리아 할머니/선생님' requires subject honorific -(으)시- in predicate: {ko}",
            }
        )

    # 2. Strip trailing vocative ONLY when matching exact pattern
    core = TRAILING_VOCATIVE_RE.sub(r"\1", stripped)

    # 3. Reject internal pre-comma finite banmal/hapsho endings
    for m in re.finditer(r"([가-힣]+)\s*,", core):
        tok = m.group(1)
        if _has_coda_rieul_or_bieup_nida(tok):
            issues.append(
                {
                    "id": ep_id,
                    "rule": "HAEYO_LOCK_PRE_COMMA",
                    "path": path,
                    "message": f"Pre-comma hapsho ending '{tok},' forbidden in intro: {ko}",
                }
            )
        elif _has_coda_n_da(tok) or tok.endswith(("었다", "았다", "였다", "겠다", "한다", "는다")):
            issues.append(
                {
                    "id": ep_id,
                    "rule": "HAEYO_LOCK_PRE_COMMA",
                    "path": path,
                    "message": f"Pre-comma haera/plain ending '{tok},' forbidden in intro: {ko}",
                }
            )
        elif _is_general_banmal_pre_comma(tok, lex):
            issues.append(
                {
                    "id": ep_id,
                    "rule": "HAEYO_LOCK_PRE_COMMA",
                    "path": path,
                    "message": f"Pre-comma banmal finite ending '{tok},' forbidden in intro: {ko}",
                }
            )

    # 4. Final clause check
    clause = re.sub(r'[.!?…"\'”’]+$', "", core).strip()
    if not clause:
        issues.append(
            {
                "id": ep_id,
                "rule": "HAEYO_LOCK_FINAL",
                "path": path,
                "message": f"Empty clause in '{ko}'",
            }
        )
        return

    last_eojeol = strip_edge_punct(clause.split()[-1]) if clause.split() else ""

    if _has_coda_rieul_or_bieup_nida(last_eojeol):
        issues.append(
            {
                "id": ep_id,
                "rule": "HAEYO_LOCK_HAPSHO",
                "path": path,
                "message": f"Hapsho ending '{last_eojeol}' forbidden in intro: {ko}",
            }
        )
        return

    if _has_coda_n_da(last_eojeol) or last_eojeol.endswith("다"):
        issues.append(
            {
                "id": ep_id,
                "rule": "HAEYO_LOCK_HAERA",
                "path": path,
                "message": f"Plain/haera ending '{last_eojeol}' forbidden in intro: {ko}",
            }
        )
        return

    # Valid haeyo endings carry 요 or 죠 (e.g. -요, -세요, -예요, -이에요, -죠, -군요, -나요, -까요, -네요, -래요, -게요)
    if not last_eojeol.endswith(("요", "죠")):
        issues.append(
            {
                "id": ep_id,
                "rule": "HAEYO_LOCK_MISSING",
                "path": path,
                "message": f"Sentence must end in haeyo register (-요/-죠), found '{last_eojeol}': {ko}",
            }
        )


TOPIK3_PLUS_GRAMMAR_RE = re.compile(
    r"(?:거든요|잖아요|던데요|다면서요|다고\s*해요|냐고\s*해요|라고\s*해요|자고\s*해요|기\s*마련|는\s*반면|[을ㄹ]\s*뿐만\s*아니라)"
)


def _check_hapsho_sentence(
    ko: str,
    speaker: str,
    path: str,
    ep_id: str,
    issues: list[dict],
    lex: Lexicons | None = None,
) -> None:
    stripped = ko.strip()
    if speaker != "maria" and "마리아" in stripped:
        for m in re.finditer(r"마리아", stripped):
            after = stripped[m.end() :]
            if not (after.startswith(" 할머니") or after.startswith(" 선생님")):
                issues.append(
                    {
                        "id": ep_id,
                        "rule": "MARIA_HONORIFIC_GUARD",
                        "path": path,
                        "message": f"Mention of 마리아 by '{speaker}' must be '마리아 할머니' or '마리아 선생님': {ko}",
                    }
                )
                break
    if MARIA_SUBJECT_RE.search(stripped) and not _has_subject_honorific(stripped):
        issues.append(
            {
                "id": ep_id,
                "rule": "MARIA_SUBJECT_HONORIFIC",
                "path": path,
                "message": f"Subject '마리아 할머니/선생님' requires subject honorific -(으)시- in predicate: {ko}",
            }
        )
    core = TRAILING_VOCATIVE_RE.sub(r"\1", stripped)
    for m in re.finditer(r"([가-힣]+)\s*,", core):
        tok = m.group(1)
        if _has_coda_rieul_or_bieup_nida(tok):
            continue
        if _is_general_banmal_pre_comma(tok, lex):
            issues.append(
                {
                    "id": ep_id,
                    "rule": "HAPSHO_PRE_COMMA_BANMAL",
                    "path": path,
                    "message": f"Pre-comma banmal ending '{tok},' forbidden in hapsho: {ko}",
                }
            )
    clause = re.sub(r'[.!?…"\'”’]+$', "", core).strip()
    last_eojeol = strip_edge_punct(clause.split()[-1]) if clause.split() else ""
    if not _has_coda_rieul_or_bieup_nida(last_eojeol):
        issues.append(
            {
                "id": ep_id,
                "rule": "HAPSHO_ENDING_MISSING",
                "path": path,
                "message": f"Sentence with register='hapsho' must end in -습니다/-ㅂ니다/-습니까/-ㅂ니까, found '{last_eojeol}': {ko}",
            }
        )


def _check_topik12_ceiling(ko: str, path: str, ep_id: str, issues: list[dict]) -> None:
    m = TOPIK3_PLUS_GRAMMAR_RE.search(ko)
    if m:
        issues.append(
            {
                "id": ep_id,
                "rule": "TOPIK12_GRAMMAR_CEILING",
                "path": path,
                "message": f"TOPIK 3+ grammar '{m.group(0)}' exceeds TOPIK 1-2 ceiling: {ko}",
            }
        )


def _check_banmal_sentence(
    ko: str,
    speaker: str,
    addressed_to: list[str],
    path: str,
    ep_id: str,
    issues: list[dict],
) -> None:
    stripped = ko.strip()
    if speaker == "hyunho":
        issues.append(
            {
                "id": ep_id,
                "rule": "BANMAL_NARRATOR_FORBIDDEN",
                "path": path,
                "message": f"Narrator 'hyunho' must not use banmal: {ko}",
            }
        )
    for elder in ("maria", "antonio"):
        if elder in addressed_to:
            issues.append(
                {
                    "id": ep_id,
                    "rule": "BANMAL_TO_ELDER_FORBIDDEN",
                    "path": path,
                    "message": f"Speaker '{speaker}' must not use banmal addressing '{elder}': {ko}",
                }
            )
    if speaker != "maria" and "마리아" in stripped:
        for m in re.finditer(r"마리아", stripped):
            after = stripped[m.end() :]
            if not (after.startswith(" 할머니") or after.startswith(" 선생님")):
                issues.append(
                    {
                        "id": ep_id,
                        "rule": "MARIA_HONORIFIC_GUARD",
                        "path": path,
                        "message": f"Mention of 마리아 by '{speaker}' must be '마리아 할머니' or '마리아 선생님': {ko}",
                    }
                )
                break
    if MARIA_SUBJECT_RE.search(stripped) and not _has_subject_honorific(stripped):
        issues.append(
            {
                "id": ep_id,
                "rule": "MARIA_SUBJECT_HONORIFIC",
                "path": path,
                "message": f"Subject '마리아 할머니/선생님' requires subject honorific -(으)시- in predicate: {ko}",
            }
        )
    core = TRAILING_VOCATIVE_RE.sub(r"\1", stripped)
    clause = re.sub(r'[.!?…"\'”’]+$', "", core).strip()
    last_eojeol = strip_edge_punct(clause.split()[-1]) if clause.split() else ""
    if last_eojeol.endswith(("요", "죠")) or _has_coda_rieul_or_bieup_nida(last_eojeol):
        issues.append(
            {
                "id": ep_id,
                "rule": "BANMAL_ENDING_MISMATCH",
                "path": path,
                "message": f"Sentence marked register='banmal' ends with polite ending '{last_eojeol}': {ko}",
            }
        )


# ---------------------------------------------------------------- Phonological pron[] Checks

def _check_pron_array(
    sentence: dict,
    lex: Lexicons,
    path: str,
    ep_id: str,
    issues: list[dict],
    warnings: list[dict],
) -> None:
    ko = sentence.get("ko", "")
    pron_list = sentence.get("pron", [])
    if not isinstance(pron_list, list):
        issues.append({"id": ep_id, "rule": "PRON_TYPE", "path": path, "message": "pron must be an array"})
        return

    covered_spans: list[tuple[int, int]] = []
    for idx, p in enumerate(pron_list):
        ppath = f"{path}.pron[{idx}]"
        if not isinstance(p, dict):
            issues.append({"id": ep_id, "rule": "PRON_ITEM_TYPE", "path": ppath, "message": "pron item must be object"})
            continue
        surf = p.get("surface")
        pron_val = p.get("pron")
        if not isinstance(surf, str) or not surf.strip():
            issues.append({"id": ep_id, "rule": "PRON_SURFACE_EMPTY", "path": ppath, "message": "pron.surface empty"})
            continue
        if not isinstance(pron_val, str) or not pron_val.strip():
            issues.append({"id": ep_id, "rule": "PRON_VAL_EMPTY", "path": ppath, "message": "pron.pron empty"})
            continue

        _check_korean_no_latin(surf, f"{ppath}.surface", ep_id, issues)
        _check_korean_no_latin(pron_val, f"{ppath}.pron", ep_id, issues)

        if surf not in ko:
            issues.append(
                {
                    "id": ep_id,
                    "rule": "PRON_SURFACE_NOT_SUBSTRING",
                    "path": ppath,
                    "message": f"pron.surface '{surf}' is not an exact substring of ko '{ko}'",
                }
            )
        else:
            start = 0
            while True:
                pos = ko.find(surf, start)
                if pos == -1:
                    break
                covered_spans.append((pos, pos + len(surf)))
                start = pos + 1

        if "[" in pron_val or "]" in pron_val or not re.fullmatch(
            r"[가-힣]+(?: +[가-힣]+)*(?: / [가-힣]+(?: +[가-힣]+)*)*", pron_val
        ):
            issues.append(
                {
                    "id": ep_id,
                    "rule": "PRON_FORMAT",
                    "path": f"{ppath}.pron",
                    "message": f"pron.pron must be pure Hangul (+ space / ' / ', zero brackets): '{pron_val}'",
                }
            )

        if re.sub(r"\s+", "", surf) == re.sub(r"\s+", "", pron_val):
            warnings.append(
                {
                    "id": ep_id,
                    "rule": "PRON_NO_CHANGE",
                    "path": ppath,
                    "message": f"pron.pron '{pron_val}' equals surface '{surf}'",
                }
            )

        # Reject invalid un-nasalized ㅂ/ㅍ + ㅁ/ㄴ (e.g. 김밥만 -> 김빱만)
        surf_ns = re.sub(r"\s+", "", surf)
        for idx_s in range(len(surf_ns) - 1):
            sc1, sc2 = surf_ns[idx_s], surf_ns[idx_s + 1]
            if "가" <= sc1 <= "힣" and "가" <= sc2 <= "힣":
                sl1, sv1, scoda1 = split_syllable(sc1)
                slead2, _, _ = split_syllable(sc2)
                if scoda1 in ("ㅂ", "ㅍ", "ㅄ", "ㄿ") and slead2 in NASAL_LEADS:
                    for pv in pron_val.split("/"):
                        pv_ns = re.sub(r"\s+", "", pv)
                        for idx_p in range(len(pv_ns) - 1):
                            pc1, pc2 = pv_ns[idx_p], pv_ns[idx_p + 1]
                            if "가" <= pc1 <= "힣" and pc2 == sc2:
                                pl1, pv1, pcoda1 = split_syllable(pc1)
                                if pv1 == sv1 and pcoda1 == "ㅂ" and (pl1 == sl1 or (sl1 == 7 and pl1 == 8)):
                                    issues.append(
                                        {
                                            "id": ep_id,
                                            "rule": "PRON_INVALID_NASALIZATION",
                                            "path": f"{ppath}.pron",
                                            "message": f"Invalid un-nasalized ㅂ before ㅁ/ㄴ in '{pron_val}' for '{surf}'",
                                        }
                                    )

        # Reject invalid coda-deleted '마시께' for '맛있게'
        if "맛있게" in surf_ns:
            for pv in pron_val.split("/"):
                pv_ns = re.sub(r"\s+", "", pv)
                if "마시께" in pv_ns or "마시게" in pv_ns:
                    issues.append(
                        {
                            "id": ep_id,
                            "rule": "PRON_INVALID_CODA_DELETION",
                            "path": f"{ppath}.pron",
                            "message": f"Invalid coda-deleted pronunciation '{pron_val}' for '{surf}' (expected 마딛께/마싣께)",
                        }
                    )

        # Ratchet: Reject vowel typo '멷' (ㅁ+ㅕ+ㄷ = 몇) for '멋' (ㅁ+ㅓ+ㅅ -> expected '먿' ㅁ+ㅓ+ㄷ)
        if "멋" in surf_ns and "멷" in pron_val:
            issues.append(
                {
                    "id": ep_id,
                    "rule": "PRON_VOWEL_TYPO_MEOT",
                    "path": f"{ppath}.pron",
                    "message": f"Invalid vowel typo '멷' (몇) in '{pron_val}' for '{surf}' (expected '먿' ㅁ+ㅓ+ㄷ)",
                }
            )

    def is_covered(span_start: int, span_end: int) -> bool:
        return any(cs <= span_start and span_end <= ce for cs, ce in covered_spans)

    # Parse eojeols with character offsets in ko
    for m_tok in re.finditer(r"\S+", ko):
        raw_tok = m_tok.group(0)
        tok_start = m_tok.start()
        # Trim leading/trailing punctuation while tracking offset
        lead_match = re.match(r'^[\s.,!?…"\'“”‘’«»()\[\]{}<>~:;·\-—]+', raw_tok)
        lead_len = len(lead_match.group(0)) if lead_match else 0
        eo = strip_edge_punct(raw_tok)
        if not eo:
            continue
        eo_start = tok_start + lead_len

        # Rule 6b (1): Obligatory adjacent-syllable phonological changes inside eojeol
        for i in range(len(eo) - 1):
            c1, c2 = eo[i], eo[i + 1]
            if "가" <= c1 <= "힣" and "가" <= c2 <= "힣":
                _, _, coda1 = split_syllable(c1)
                lead2, _, _ = split_syllable(c2)
                s_pos, e_pos = eo_start + i, eo_start + i + 2
                if coda1 not in (" ", "ㅇ") and lead2 == 11:  # non-ㅇ coda + vowel (ㅇ onset)
                    if not is_covered(s_pos, e_pos):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_RESYLLABIFICATION",
                                "path": path,
                                "message": f"Missing pron[] for obligatory phonological link '{eo[i:i+2]}' in '{eo}'",
                            }
                        )
                elif coda1 in ("ㅇ", "ㅁ") and lead2 == 5:  # ㅇ/ㅁ + ㄹ nasalization (공룡, 음료수)
                    if not is_covered(s_pos, e_pos):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_NASAL_LIQUID",
                                "path": path,
                                "message": f"Missing pron[] for ㅇ/ㅁ+ㄹ nasalization '{eo[i:i+2]}' in '{eo}'",
                            }
                        )
                elif coda1 in OBSTRUENT_CODAS and lead2 == 18:  # ㅂ/ㅊ/ㄷ/ㄱ + ㅎ aspiration (지갑하고, 꽃하고)
                    if not is_covered(s_pos, e_pos):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_ASPIRATION",
                                "path": path,
                                "message": f"Missing pron[] for aspiration '{eo[i:i+2]}' in '{eo}'",
                            }
                        )
                elif coda1 in OBSTRUENT_CODAS and lead2 in LAX_OBSTRUENT_LEADS:  # ㄱ+ㅈ tensification (탁자에, 맛있게)
                    if not is_covered(s_pos, e_pos):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_TENSIFICATION",
                                "path": path,
                                "message": f"Missing pron[] for tensification '{eo[i:i+2]}' in '{eo}'",
                            }
                        )
                elif coda1 in OBSTRUENT_CODAS and lead2 in NASAL_LEADS:  # ㅂ+ㅁ / obstruent+nasal (김밥만, 맛있는)
                    if not is_covered(s_pos, e_pos):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_NASALIZATION",
                                "path": path,
                                "message": f"Missing pron[] for nasalization '{eo[i:i+2]}' in '{eo}'",
                            }
                        )

        # Rule 6b (2): Obligatory lexical patterns
        for lex_word in OBLIGATORY_LEXICAL_PRON:
            idx = eo.find(lex_word)
            if idx != -1:
                if not is_covered(eo_start + idx, eo_start + idx + len(lex_word)):
                    issues.append(
                        {
                            "id": ep_id,
                            "rule": "PRON_MISSING_OBLIGATORY",
                            "path": path,
                            "message": f"Missing pron[] for obligatory phonological word '{lex_word}' in '{eo}'",
                        }
                    )
        if eo.startswith("몇"):
            if not is_covered(eo_start, eo_start + 1):
                issues.append(
                    {
                        "id": ep_id,
                        "rule": "PRON_MISSING_OBLIGATORY",
                        "path": path,
                        "message": f"Missing pron[] for obligatory word '몇' in '{eo}'",
                    }
                )
        if eo == "옆":
            if not is_covered(eo_start, eo_start + 1):
                issues.append(
                    {
                        "id": ep_id,
                        "rule": "PRON_MISSING_OBLIGATORY",
                        "path": path,
                        "message": "Missing pron[] for coda neutralization of '옆' ([엽])",
                    }
                )

        # Rule 6a: Stem-internal topik1 phoneticChange triggers at eojeol/stem start
        for stem, req_cons_after, label in lex.phonetic_stem_triggers:
            if eo.startswith(stem):
                if req_cons_after:
                    if len(eo) > len(stem):
                        nxt = eo[len(stem)]
                        if "가" <= nxt <= "힣":
                            n_lead, _, _ = split_syllable(nxt)
                            if n_lead == 11:  # vowel onset already handled by 6b
                                continue
                        if not is_covered(eo_start, eo_start + len(stem)):
                            issues.append(
                                {
                                    "id": ep_id,
                                    "rule": "PRON_MISSING_TOPIK1",
                                    "path": path,
                                    "message": f"Missing pron[] for '{eo}' (triggered by {label})",
                                }
                            )
                else:
                    if not is_covered(eo_start, eo_start + len(stem)):
                        issues.append(
                            {
                                "id": ep_id,
                                "rule": "PRON_MISSING_TOPIK1",
                                "path": path,
                                "message": f"Missing pron[] for '{eo}' (triggered by {label})",
                            }
                        )


# ---------------------------------------------------------------- Glossary Token-Boundary Match

def _sentence_matches_glossary_surface(
    ko: str,
    surface: str,
    pos: str,
    vocab_db: str,
    lex: Lexicons,
) -> bool:
    eojeols = [strip_edge_punct(tok) for tok in ko.split()]
    eojeols = [e for e in eojeols if e]
    surf = surface.strip()
    if not surf:
        return False

    if " " in surf:
        parts = [strip_edge_punct(p) for p in surf.split() if strip_edge_punct(p)]
        if not parts or len(parts) > len(eojeols):
            return False
        for i in range(len(eojeols) - len(parts) + 1):
            ok = True
            for j, part in enumerate(parts):
                eo = eojeols[i + j]
                if j < len(parts) - 1:
                    if eo != part:
                        ok = False
                        break
                else:
                    if not (eo == part or (eo.startswith(part) and _valid_suffix_remainder(eo[len(part) :], pos))):
                        ok = False
                        break
            if ok:
                return True
        return False

    # Single-word surface
    for eo in eojeols:
        if eo == surf:
            return True
        if eo.startswith(surf) and len(eo) > len(surf):
            if _valid_suffix_remainder(eo[len(surf) :], pos):
                return True
        if (pos == "particula" or vocab_db == "particulas") and surf in lex.particle_forms:
            if len(eo) > len(surf) and eo.endswith(surf):
                # Avoid matching 1-syllable particles inside unrelated nouns (e.g. 도 in 포도)
                if len(surf) == 1 and eo in lex.t1_forms:
                    continue
                return True
    return False


def _valid_suffix_remainder(rem: str, pos: str) -> bool:
    if not rem:
        return True
    if pos in ("verbo", "adjetivo"):
        # Conjugated verb/adj surface at eojeol start
        return True
    # For nouns/pronouns/numerals/adverbs/expressions: remainder must be a particle/copula/plural suffix
    return rem in PARTICLE_SUFFIXES_FOR_GLOSSARY


# ---------------------------------------------------------------- Cross-File Checks

def validate_cross_files(
    root: Path,
    lex: Lexicons,
) -> tuple[list[dict], list[dict], dict | None, dict | None]:
    errors: list[dict] = []
    warnings: list[dict] = []

    char_path = root / "content" / "stories" / "characters.json"
    roadmap_path = root / "content" / "stories" / "roadmap.json"

    characters_data: dict | None = None
    roadmap_data: dict | None = None

    # 1. characters.json
    if not char_path.exists():
        errors.append(
            {
                "id": "characters.json",
                "rule": "MISSING_FILE",
                "path": str(char_path),
                "message": "Missing content/stories/characters.json",
            }
        )
    else:
        try:
            characters_data = json.loads(char_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(
                {
                    "id": "characters.json",
                    "rule": "JSON_PARSE",
                    "path": str(char_path),
                    "message": f"Invalid JSON: {exc}",
                }
            )
            characters_data = None

        if isinstance(characters_data, dict):
            _check_unicode_recursive(characters_data, "characters", errors, "characters.json")
            chars = characters_data.get("characters")
            if not isinstance(chars, list) or len(chars) != 9:
                errors.append(
                    {
                        "id": "characters.json",
                        "rule": "CHARACTER_COUNT",
                        "path": "characters.characters",
                        "message": f"Expected exactly 9 characters, got {len(chars) if isinstance(chars, list) else type(chars).__name__}",
                    }
                )
            else:
                seen_cids: list[str] = []
                narrators: list[str] = []
                for idx, ch in enumerate(chars):
                    cid = ch.get("id")
                    seen_cids.append(cid)
                    if ch.get("isNarrator") is True:
                        narrators.append(cid)
                    vp = ch.get("voiceProfile", {})
                    if not isinstance(vp, dict) or vp.get("provider") != "tbd":
                        errors.append(
                            {
                                "id": "characters.json",
                                "rule": "VOICE_PROVIDER",
                                "path": f"characters[{idx}].voiceProfile.provider",
                                "message": f"voiceProfile.provider must be 'tbd' for {cid}",
                            }
                        )
                    for req_vp in ("voiceIdKo", "voiceIdEs", "basePitchHint", "speakingStyleHint"):
                        if req_vp not in vp or not isinstance(vp.get(req_vp), str):
                            errors.append(
                                {
                                    "id": "characters.json",
                                    "rule": "VOICE_PROFILE_FIELDS",
                                    "path": f"characters[{idx}].voiceProfile.{req_vp}",
                                    "message": f"Missing or non-string {req_vp} for {cid}",
                                }
                            )
                        elif req_vp in ("basePitchHint", "speakingStyleHint") and not vp[req_vp].strip():
                            errors.append(
                                {
                                    "id": "characters.json",
                                    "rule": "VOICE_PROFILE_FIELDS",
                                    "path": f"characters[{idx}].voiceProfile.{req_vp}",
                                    "message": f"Empty {req_vp} for {cid}",
                                }
                            )
                    for es_field in ("nameEs", "countryEs", "occupationEs", "personalityEs"):
                        val = ch.get(es_field, "")
                        if isinstance(val, str) and val:
                            _check_spanish_hygiene(
                                val, f"characters[{idx}].{es_field}", "characters.json", errors, forbid_hangul=True
                            )
                    if isinstance(vp.get("speakingStyleHint"), str) and vp["speakingStyleHint"]:
                        _check_spanish_hygiene(
                            vp["speakingStyleHint"],
                            f"characters[{idx}].voiceProfile.speakingStyleHint",
                            "characters.json",
                            errors,
                            forbid_hangul=False,
                            allow_korean_citations=True,
                        )
                if set(seen_cids) != set(VALID_CHARACTER_IDS) or len(seen_cids) != len(set(seen_cids)):
                    errors.append(
                        {
                            "id": "characters.json",
                            "rule": "CHARACTER_IDS",
                            "path": "characters.characters",
                            "message": f"Characters must match exact set {VALID_CHARACTER_IDS}, got {seen_cids}",
                        }
                    )
                if narrators != ["hyunho"]:
                    errors.append(
                        {
                            "id": "characters.json",
                            "rule": "NARRATOR_UNIQUE",
                            "path": "characters.characters",
                            "message": f"Only 'hyunho' may have isNarrator=true, got {narrators}",
                        }
                    )

    # 2. roadmap.json
    if not roadmap_path.exists():
        errors.append(
            {
                "id": "roadmap.json",
                "rule": "MISSING_FILE",
                "path": str(roadmap_path),
                "message": "Missing content/stories/roadmap.json",
            }
        )
    else:
        try:
            roadmap_data = json.loads(roadmap_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(
                {
                    "id": "roadmap.json",
                    "rule": "JSON_PARSE",
                    "path": str(roadmap_path),
                    "message": f"Invalid JSON: {exc}",
                }
            )
            roadmap_data = None

        if isinstance(roadmap_data, dict):
            _check_unicode_recursive(roadmap_data, "roadmap", errors, "roadmap.json")
            intro_lvl = roadmap_data.get("levels", {}).get("intro", {})
            eps = intro_lvl.get("episodes", [])
            if not isinstance(eps, list) or len(eps) != 20:
                errors.append(
                    {
                        "id": "roadmap.json",
                        "rule": "ROADMAP_INTRO_COUNT",
                        "path": "roadmap.levels.intro.episodes",
                        "message": f"Expected 20 intro roadmap entries, got {len(eps) if isinstance(eps, list) else type(eps).__name__}",
                    }
                )
            else:
                expected_ids = [f"S01_INTRO_{i:03d}" for i in range(1, 21)]
                seen_ids: list[str] = []
                assigned_vocab_owner: dict[str, str] = {}
                for idx, entry in enumerate(eps):
                    eid = entry.get("id", f"idx_{idx}")
                    seen_ids.append(eid)
                    expected_order = idx + 1
                    if entry.get("orderInLevel") != expected_order:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_ORDER",
                                "path": f"roadmap.intro[{idx}].orderInLevel",
                                "message": f"{eid} orderInLevel must be {expected_order}, got {entry.get('orderInLevel')}",
                            }
                        )
                    exp_sub = 1 if expected_order <= 7 else (2 if expected_order <= 14 else 3)
                    if entry.get("subLevel") != exp_sub:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_SUBLEVEL",
                                "path": f"roadmap.intro[{idx}].subLevel",
                                "message": f"{eid} subLevel must be {exp_sub}, got {entry.get('subLevel')}",
                            }
                        )
                    for vid in entry.get("assignedVocabIds", []):
                        if vid not in lex.topik1_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_VOCAB",
                                    "path": f"roadmap.intro[{idx}].assignedVocabIds",
                                    "message": f"{eid} references unknown topik1 ID '{vid}'",
                                }
                            )
                        elif vid in assigned_vocab_owner:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_OVERLAP_VOCAB",
                                    "path": f"roadmap.intro[{idx}].assignedVocabIds",
                                    "message": f"Vocab '{vid}' overlaps between {assigned_vocab_owner[vid]} and {eid}",
                                }
                            )
                        else:
                            assigned_vocab_owner[vid] = eid
                    tpids = entry.get("targetParticleIds", [])
                    if not tpids:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_EMPTY_PARTICLES",
                                "path": f"roadmap.intro[{idx}].targetParticleIds",
                                "message": f"{eid} targetParticleIds is empty",
                            }
                        )
                    for pid in tpids:
                        if pid not in lex.particulas_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_PARTICLE",
                                    "path": f"roadmap.intro[{idx}].targetParticleIds",
                                    "message": f"{eid} references unknown particle ID '{pid}'",
                                }
                            )
                if seen_ids != expected_ids:
                    errors.append(
                        {
                            "id": "roadmap.json",
                            "rule": "ROADMAP_IDS_SEQUENCE",
                            "path": "roadmap.levels.intro.episodes",
                            "message": f"Roadmap intro IDs must be S01_INTRO_001..S01_INTRO_020 in order",
                        }
                    )

            t12_lvl = roadmap_data.get("levels", {}).get("topik12", {})
            t12_eps = t12_lvl.get("episodes", [])
            if isinstance(t12_eps, list) and len(t12_eps) > 0:
                t12_target = t12_lvl.get("targetEpisodeCount")
                t12_planned = t12_lvl.get("plannedCount")
                if t12_planned != len(t12_eps) or t12_target != len(t12_eps):
                    errors.append(
                        {
                            "id": "roadmap.json",
                            "rule": "ROADMAP_T12_COUNT",
                            "path": "roadmap.levels.topik12",
                            "message": f"topik12 targetEpisodeCount ({t12_target}) / plannedCount ({t12_planned}) must equal len(episodes) ({len(t12_eps)})",
                        }
                    )
                expected_t12_ids = [f"S01_T12_{i:03d}" for i in range(1, len(t12_eps) + 1)]
                seen_t12_ids: list[str] = []
                t12_vocab_owner: dict[str, str] = {}
                for idx, entry in enumerate(t12_eps):
                    eid = entry.get("id", f"idx_{idx}")
                    seen_t12_ids.append(eid)
                    expected_order = idx + 1
                    if entry.get("orderInLevel") != expected_order:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_ORDER",
                                "path": f"roadmap.topik12[{idx}].orderInLevel",
                                "message": f"{eid} orderInLevel must be {expected_order}, got {entry.get('orderInLevel')}",
                            }
                        )
                    exp_sub = 1 if expected_order <= 14 else (2 if expected_order <= 28 else 3)
                    if entry.get("subLevel") != exp_sub:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_SUBLEVEL",
                                "path": f"roadmap.topik12[{idx}].subLevel",
                                "message": f"{eid} subLevel must be {exp_sub}, got {entry.get('subLevel')}",
                            }
                        )
                    rp = entry.get("registerProfile", [])
                    if not isinstance(rp, list) or not rp or "haeyo" not in rp or not set(rp).issubset({"haeyo", "hapsho"}):
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_T12_REGISTER",
                                "path": f"roadmap.topik12[{idx}].registerProfile",
                                "message": f"{eid} registerProfile must include 'haeyo' and only use haeyo/hapsho, got {rp}",
                            }
                        )
                    for vid in entry.get("assignedVocabIds", []):
                        if vid not in lex.topik1_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_VOCAB",
                                    "path": f"roadmap.topik12[{idx}].assignedVocabIds",
                                    "message": f"{eid} references unknown topik1 ID '{vid}'",
                                }
                            )
                        elif vid in t12_vocab_owner:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_OVERLAP_VOCAB",
                                    "path": f"roadmap.topik12[{idx}].assignedVocabIds",
                                    "message": f"Vocab '{vid}' overlaps between {t12_vocab_owner[vid]} and {eid}",
                                }
                            )
                        else:
                            t12_vocab_owner[vid] = eid
                    tpids = entry.get("targetParticleIds", [])
                    if not tpids:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_EMPTY_PARTICLES",
                                "path": f"roadmap.topik12[{idx}].targetParticleIds",
                                "message": f"{eid} targetParticleIds is empty",
                            }
                        )
                    for pid in tpids:
                        if pid not in lex.particulas_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_PARTICLE",
                                    "path": f"roadmap.topik12[{idx}].targetParticleIds",
                                    "message": f"{eid} references unknown particle ID '{pid}'",
                                }
                            )
                if seen_t12_ids != expected_t12_ids:
                    errors.append(
                        {
                            "id": "roadmap.json",
                            "rule": "ROADMAP_IDS_SEQUENCE",
                            "path": "roadmap.levels.topik12.episodes",
                            "message": f"Roadmap topik12 IDs must be S01_T12_001..S01_T12_{len(t12_eps):03d} in order",
                        }
                    )

            t34_lvl = roadmap_data.get("levels", {}).get("topik34", {})
            t34_eps = t34_lvl.get("episodes", [])
            if isinstance(t34_eps, list) and len(t34_eps) > 0:
                t34_target = t34_lvl.get("targetEpisodeCount")
                t34_planned = t34_lvl.get("plannedCount")
                if t34_planned != len(t34_eps) or t34_target != len(t34_eps):
                    errors.append(
                        {
                            "id": "roadmap.json",
                            "rule": "ROADMAP_T34_COUNT",
                            "path": "roadmap.levels.topik34",
                            "message": f"topik34 targetEpisodeCount ({t34_target}) / plannedCount ({t34_planned}) must equal len(episodes) ({len(t34_eps)})",
                        }
                    )
                expected_t34_ids = [f"S01_T34_{i:03d}" for i in range(1, len(t34_eps) + 1)]
                seen_t34_ids: list[str] = []
                t34_vocab_owner: dict[str, str] = {}
                for idx, entry in enumerate(t34_eps):
                    eid = entry.get("id", f"idx_{idx}")
                    seen_t34_ids.append(eid)
                    expected_order = idx + 1
                    if entry.get("orderInLevel") != expected_order:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_ORDER",
                                "path": f"roadmap.topik34[{idx}].orderInLevel",
                                "message": f"{eid} orderInLevel must be {expected_order}, got {entry.get('orderInLevel')}",
                            }
                        )
                    exp_sub = 1 if expected_order <= 14 else (2 if expected_order <= 28 else 3)
                    if entry.get("subLevel") != exp_sub:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_SUBLEVEL",
                                "path": f"roadmap.topik34[{idx}].subLevel",
                                "message": f"{eid} subLevel must be {exp_sub}, got {entry.get('subLevel')}",
                            }
                        )
                    rp = entry.get("registerProfile", [])
                    if not isinstance(rp, list) or not rp or "haeyo" not in rp or not set(rp).issubset({"haeyo", "hapsho", "banmal"}):
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_T34_REGISTER",
                                "path": f"roadmap.topik34[{idx}].registerProfile",
                                "message": f"{eid} registerProfile must include 'haeyo' and only use haeyo/hapsho/banmal, got {rp}",
                            }
                        )
                    for vid in entry.get("assignedVocabIds", []):
                        if vid not in lex.topik34_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_VOCAB",
                                    "path": f"roadmap.topik34[{idx}].assignedVocabIds",
                                    "message": f"{eid} references unknown topik34 ID '{vid}'",
                                }
                            )
                        elif vid in t34_vocab_owner:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_OVERLAP_VOCAB",
                                    "path": f"roadmap.topik34[{idx}].assignedVocabIds",
                                    "message": f"Vocab '{vid}' overlaps between {t34_vocab_owner[vid]} and {eid}",
                                }
                            )
                        else:
                            t34_vocab_owner[vid] = eid
                    tpids = entry.get("targetParticleIds", [])
                    if not tpids:
                        errors.append(
                            {
                                "id": "roadmap.json",
                                "rule": "ROADMAP_EMPTY_PARTICLES",
                                "path": f"roadmap.topik34[{idx}].targetParticleIds",
                                "message": f"{eid} targetParticleIds is empty",
                            }
                        )
                    for pid in tpids:
                        if pid not in lex.particulas_by_id:
                            errors.append(
                                {
                                    "id": "roadmap.json",
                                    "rule": "ROADMAP_INVALID_PARTICLE",
                                    "path": f"roadmap.topik34[{idx}].targetParticleIds",
                                    "message": f"{eid} references unknown particle ID '{pid}'",
                                }
                            )
                if seen_t34_ids != expected_t34_ids:
                    errors.append(
                        {
                            "id": "roadmap.json",
                            "rule": "ROADMAP_IDS_SEQUENCE",
                            "path": "roadmap.levels.topik34.episodes",
                            "message": f"Roadmap topik34 IDs must be S01_T34_001..S01_T34_{len(t34_eps):03d} in order",
                        }
                    )

    return errors, warnings, characters_data, roadmap_data


# ---------------------------------------------------------------- Episode Validation

REQUIRED_EPISODE_KEYS = (
    "id",
    "schemaVersion",
    "season",
    "orderInLevel",
    "level",
    "subLevel",
    "genre",
    "titleKo",
    "titleEs",
    "synopsisEs",
    "settingKo",
    "settingEs",
    "cast",
    "registerProfile",
    "learningFocus",
    "turns",
    "glossary",
    "metrics",
    "extensions",
)


def validate_episode(
    ep: dict,
    file_path: Path | None,
    lex: Lexicons,
    roadmap_map: dict[str, dict],
    seen_sids: set[str],
) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []

    ep_id = ep.get("id") if isinstance(ep.get("id"), str) else (file_path.stem if file_path else "UNKNOWN")

    # Check 2: Episode structure, Unicode & IDs
    for k in REQUIRED_EPISODE_KEYS:
        if k not in ep:
            errors.append({"id": ep_id, "rule": "MISSING_KEY", "path": k, "message": f"Missing required key '{k}'"})

    if file_path is not None and ep.get("id") != file_path.stem:
        errors.append(
            {
                "id": ep_id,
                "rule": "ID_FILENAME_MISMATCH",
                "path": "id",
                "message": f"Episode id '{ep.get('id')}' does not match filename '{file_path.name}'",
            }
        )

    if ep.get("schemaVersion") != "1.0":
        errors.append(
            {
                "id": ep_id,
                "rule": "SCHEMA_VERSION",
                "path": "schemaVersion",
                "message": f"schemaVersion must be '1.0', got '{ep.get('schemaVersion')}'",
            }
        )

    level = ep.get("level")
    if level not in VALID_LEVELS:
        errors.append({"id": ep_id, "rule": "INVALID_LEVEL", "path": "level", "message": f"Invalid level '{level}'"})
    if ep.get("subLevel") not in VALID_SUBLEVELS:
        errors.append({"id": ep_id, "rule": "INVALID_SUBLEVEL", "path": "subLevel", "message": f"Invalid subLevel '{ep.get('subLevel')}'"})
    if ep.get("genre") not in VALID_GENRES:
        errors.append({"id": ep_id, "rule": "INVALID_GENRE", "path": "genre", "message": f"Invalid genre '{ep.get('genre')}'"})

    _check_unicode_recursive(ep, ep_id, errors, ep_id)

    # Korean metadata fields
    for ko_meta in ("titleKo", "settingKo"):
        val = ep.get(ko_meta)
        if not isinstance(val, str) or not val.strip():
            errors.append({"id": ep_id, "rule": "EMPTY_FIELD", "path": ko_meta, "message": f"{ko_meta} must be non-empty"})
        else:
            _check_korean_no_latin(val, ko_meta, ep_id, errors)

    # Spanish metadata fields (zero Hangul)
    for es_meta in ("titleEs", "synopsisEs", "settingEs"):
        val = ep.get(es_meta)
        if not isinstance(val, str) or not val.strip():
            errors.append({"id": ep_id, "rule": "EMPTY_FIELD", "path": es_meta, "message": f"{es_meta} must be non-empty"})
        else:
            _check_spanish_hygiene(val, es_meta, ep_id, errors, forbid_hangul=True)

    # Roadmap parity if present
    roadmap_entry = roadmap_map.get(ep_id)
    if roadmap_entry:
        for rk in ("season", "orderInLevel", "level", "subLevel", "genre"):
            if ep.get(rk) != roadmap_entry.get(rk):
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "ROADMAP_PARITY",
                        "path": rk,
                        "message": f"{rk}='{ep.get(rk)}' disagrees with roadmap '{roadmap_entry.get(rk)}'",
                    }
                )
        if set(ep.get("cast", [])) != set(roadmap_entry.get("cast", [])):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "ROADMAP_PARITY",
                    "path": "cast",
                    "message": f"cast {ep.get('cast')} disagrees with roadmap {roadmap_entry.get('cast')}",
                }
            )

    # Cast checks
    cast = ep.get("cast", [])
    if not isinstance(cast, list) or not cast:
        errors.append({"id": ep_id, "rule": "CAST_INVALID", "path": "cast", "message": "cast must be non-empty list"})
        cast_set: set[str] = set()
    else:
        if "hyunho" in cast:
            errors.append({"id": ep_id, "rule": "CAST_NARRATOR", "path": "cast", "message": "'hyunho' must not be in cast"})
        invalid_c = [c for c in cast if c not in CAST_CHARACTER_IDS]
        if invalid_c:
            errors.append({"id": ep_id, "rule": "CAST_UNKNOWN", "path": "cast", "message": f"Unknown cast IDs: {invalid_c}"})
        if len(cast) != len(set(cast)):
            errors.append({"id": ep_id, "rule": "CAST_DUPLICATE", "path": "cast", "message": "Duplicate cast entries"})
        cast_set = set(cast)

    # Register profile
    if level == "intro" and ep.get("registerProfile") != ["haeyo"]:
        errors.append(
            {
                "id": ep_id,
                "rule": "INTRO_REGISTER_PROFILE",
                "path": "registerProfile",
                "message": f"intro registerProfile must be ['haeyo'], got {ep.get('registerProfile')}",
            }
        )
    elif level == "topik12":
        rp = ep.get("registerProfile")
        if not isinstance(rp, list) or not rp or "haeyo" not in rp or not set(rp).issubset({"haeyo", "hapsho"}):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T12_REGISTER_PROFILE",
                    "path": "registerProfile",
                    "message": f"topik12 registerProfile must include 'haeyo' and only use haeyo/hapsho, got {rp}",
                }
            )
    elif level == "topik34":
        rp = ep.get("registerProfile")
        if not isinstance(rp, list) or not rp or "haeyo" not in rp or not set(rp).issubset({"haeyo", "hapsho", "banmal"}):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T34_REGISTER_PROFILE",
                    "path": "registerProfile",
                    "message": f"topik34 registerProfile must include 'haeyo' and only use haeyo/hapsho/banmal, got {rp}",
                }
            )

    # Learning focus & targetParticleIds
    lf = ep.get("learningFocus", {})
    if isinstance(lf, dict):
        tpids = lf.get("targetParticleIds", [])
        if not isinstance(tpids, list) or not tpids:
            errors.append({"id": ep_id, "rule": "TARGET_PARTICLES_EMPTY", "path": "learningFocus.targetParticleIds", "message": "targetParticleIds must be non-empty"})
        else:
            for pid in tpids:
                if pid not in lex.particulas_by_id:
                    errors.append(
                        {
                            "id": ep_id,
                            "rule": "INVALID_PARTICLE_REF",
                            "path": "learningFocus.targetParticleIds",
                            "message": f"Unknown particle ID '{pid}'",
                        }
                    )
            if roadmap_entry and set(tpids) != set(roadmap_entry.get("targetParticleIds", [])):
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "ROADMAP_PARITY",
                        "path": "learningFocus.targetParticleIds",
                        "message": f"targetParticleIds {tpids} disagrees with roadmap {roadmap_entry.get('targetParticleIds')}",
                    }
                )
        tgram = lf.get("targetGrammar", [])
        if not isinstance(tgram, list) or not tgram:
            errors.append({"id": ep_id, "rule": "TARGET_GRAMMAR_EMPTY", "path": "learningFocus.targetGrammar", "message": "targetGrammar must be non-empty"})
        else:
            for tg_idx, tg in enumerate(tgram):
                if not isinstance(tg, str) or not tg.strip():
                    errors.append({"id": ep_id, "rule": "TARGET_GRAMMAR_ITEM", "path": f"learningFocus.targetGrammar[{tg_idx}]", "message": "targetGrammar item must be non-empty string"})
                else:
                    _check_spanish_hygiene(
                        tg, f"learningFocus.targetGrammar[{tg_idx}]", ep_id, errors, forbid_hangul=False, allow_korean_citations=True
                    )
        cp_es = lf.get("culturalPointEs")
        if cp_es is not None:
            if not isinstance(cp_es, str):
                errors.append({"id": ep_id, "rule": "TYPE_ERROR", "path": "learningFocus.culturalPointEs", "message": "culturalPointEs must be string or null"})
            elif cp_es.strip():
                _check_spanish_hygiene(
                    cp_es, "learningFocus.culturalPointEs", ep_id, errors, forbid_hangul=False, allow_korean_citations=True
                )

    # Turns & Sentences
    turns = ep.get("turns", [])
    if not isinstance(turns, list) or not turns:
        errors.append({"id": ep_id, "rule": "TURNS_EMPTY", "path": "turns", "message": "turns must be non-empty list"})
        return errors, warnings

    if level == "intro" and not (8 <= len(turns) <= 12):
        errors.append(
            {
                "id": ep_id,
                "rule": "INTRO_TURN_BOUNDS",
                "path": "turns",
                "message": f"intro episode must have 8..12 turns, got {len(turns)}",
            }
        )
    elif level == "topik12" and not (10 <= len(turns) <= 16):
        errors.append(
            {
                "id": ep_id,
                "rule": "T12_TURN_BOUNDS",
                "path": "turns",
                "message": f"topik12 episode must have 10..16 turns, got {len(turns)}",
            }
        )
    elif level == "topik34" and not (14 <= len(turns) <= 20):
        errors.append(
            {
                "id": ep_id,
                "rule": "T34_TURN_BOUNDS",
                "path": "turns",
                "message": f"topik34 episode must have 14..20 turns, got {len(turns)}",
            }
        )

    speakers_seen: set[str] = set()
    registers_seen: set[str] = set()
    ordered_sentences: list[tuple[str, str]] = []  # (sid, ko)

    for t_idx, turn in enumerate(turns):
        tpath = f"turns[{t_idx}]"
        if not isinstance(turn, dict):
            errors.append({"id": ep_id, "rule": "TURN_TYPE", "path": tpath, "message": "Turn must be object"})
            continue

        expected_tnum = t_idx + 1
        if turn.get("turn") != expected_tnum:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "TURN_NUMBERING",
                    "path": f"{tpath}.turn",
                    "message": f"Expected turn={expected_tnum}, got {turn.get('turn')}",
                }
            )

        speaker = turn.get("speaker")
        kind = turn.get("kind")
        addressed = turn.get("addressedTo")

        if speaker == "hyunho":
            if kind != "narration":
                errors.append({"id": ep_id, "rule": "NARRATOR_KIND", "path": f"{tpath}.kind", "message": "hyunho must have kind='narration'"})
            if addressed != []:
                errors.append({"id": ep_id, "rule": "NARRATOR_ADDRESSED", "path": f"{tpath}.addressedTo", "message": "hyunho must have addressedTo=[]"})
        elif speaker in cast_set:
            speakers_seen.add(speaker)
            if kind != "dialogue":
                errors.append({"id": ep_id, "rule": "DIALOGUE_KIND", "path": f"{tpath}.kind", "message": f"Cast speaker '{speaker}' must have kind='dialogue'"})
            if not isinstance(addressed, list) or not addressed:
                errors.append({"id": ep_id, "rule": "ADDRESSED_EMPTY", "path": f"{tpath}.addressedTo", "message": f"Dialogue turn by '{speaker}' must have non-empty addressedTo"})
            else:
                if speaker in addressed:
                    errors.append({"id": ep_id, "rule": "ADDRESSED_SELF", "path": f"{tpath}.addressedTo", "message": f"Speaker '{speaker}' cannot address self"})
                bad_addr = [a for a in addressed if a not in cast_set]
                if bad_addr:
                    errors.append({"id": ep_id, "rule": "ADDRESSED_INVALID", "path": f"{tpath}.addressedTo", "message": f"addressedTo contains non-cast IDs: {bad_addr}"})
        else:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "SPEAKER_INVALID",
                    "path": f"{tpath}.speaker",
                    "message": f"Speaker '{speaker}' must be 'hyunho' or in episode.cast {cast}",
                }
            )

        if turn.get("sceneBreakEs"):
            _check_spanish_hygiene(
                turn["sceneBreakEs"], f"{tpath}.sceneBreakEs", ep_id, errors, forbid_hangul=False, allow_korean_citations=True
            )

        sents = turn.get("sentences", [])
        if not isinstance(sents, list) or not sents:
            errors.append({"id": ep_id, "rule": "SENTENCES_EMPTY", "path": f"{tpath}.sentences", "message": "Turn must have >=1 sentence"})
            continue

        if level == "intro" and len(sents) != 1:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "INTRO_ONE_SENTENCE_PER_TURN",
                    "path": f"{tpath}.sentences",
                    "message": f"intro turn must have exactly 1 sentence, got {len(sents)}",
                }
            )
        elif level == "topik12" and not (1 <= len(sents) <= 2):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T12_SENTENCES_PER_TURN",
                    "path": f"{tpath}.sentences",
                    "message": f"topik12 turn must have 1..2 sentences, got {len(sents)}",
                }
            )
        elif level == "topik34" and not (1 <= len(sents) <= 3):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T34_SENTENCES_PER_TURN",
                    "path": f"{tpath}.sentences",
                    "message": f"topik34 turn must have 1..3 sentences, got {len(sents)}",
                }
            )

        for s_idx, sent in enumerate(sents):
            spath = f"{tpath}.sentences[{s_idx}]"
            if not isinstance(sent, dict):
                errors.append({"id": ep_id, "rule": "SENTENCE_TYPE", "path": spath, "message": "Sentence must be object"})
                continue

            sid = sent.get("sid", "")
            expected_sid = f"{ep_id}_T{expected_tnum:02d}_S{s_idx + 1:02d}"
            if sid != expected_sid:
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "SID_FORMAT",
                        "path": f"{spath}.sid",
                        "message": f"Expected sid '{expected_sid}', got '{sid}'",
                    }
                )
            if sid in seen_sids:
                errors.append({"id": ep_id, "rule": "SID_DUPLICATE", "path": f"{spath}.sid", "message": f"Duplicate sid '{sid}'"})
            else:
                seen_sids.add(sid)

            ko = sent.get("ko", "")
            es = sent.get("es", "")
            if not isinstance(ko, str) or not ko.strip():
                errors.append({"id": ep_id, "rule": "KO_EMPTY", "path": f"{spath}.ko", "message": "ko must be non-empty string"})
            else:
                ordered_sentences.append((sid, ko))
                _check_korean_no_latin(ko, f"{spath}.ko", ep_id, errors)
                ko_stripped = ko.strip()
                if not HANGUL_SYLLABLE_RE.search(ko_stripped):
                    errors.append({"id": ep_id, "rule": "KO_NO_HANGUL", "path": f"{spath}.ko", "message": f"ko has no Hangul: {ko}"})
                if ko_stripped[-1] not in ".!?":
                    errors.append({"id": ep_id, "rule": "KO_PUNCT_END", "path": f"{spath}.ko", "message": f"ko must end with ., !, or ?: {ko}"})
                if _has_internal_ko_boundary(ko_stripped):
                    errors.append({"id": ep_id, "rule": "KO_MULTI_SENTENCE", "path": f"{spath}.ko", "message": f"ko contains multiple sentences: {ko}"})

                if level == "intro":
                    eo_count = len(ko_stripped.split())
                    if not (2 <= eo_count <= 6):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "INTRO_KO_EOJEOL_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"intro ko eojeol count must be 2..6, got {eo_count}: {ko}",
                            }
                        )
                    elif eo_count > 5:
                        warnings.append(
                            {
                                "id": ep_id,
                                "rule": "INTRO_KO_EOJEOL_WARN",
                                "path": f"{spath}.ko",
                                "message": f"intro ko eojeol count is {eo_count} (>5): {ko}",
                            }
                        )

                    char_len = len(ko_stripped)
                    if not (5 <= char_len <= 28):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "INTRO_KO_CHAR_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"intro ko stripped length must be 5..28, got {char_len}: {ko}",
                            }
                        )
                    hangul_digit_len = sum(1 for c in ko_stripped if ("가" <= c <= "힣") or ("0" <= c <= "9"))
                    if hangul_digit_len < 7 or hangul_digit_len > 22:
                        warnings.append(
                            {
                                "id": ep_id,
                                "rule": "INTRO_KO_DENSITY_WARN",
                                "path": f"{spath}.ko",
                                "message": f"intro ko non-space Hangul/digit length is {hangul_digit_len} (ideal 7..22): {ko}",
                            }
                        )
                elif level == "topik12":
                    eo_count = len(ko_stripped.split())
                    if not (2 <= eo_count <= 10):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "T12_KO_EOJEOL_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"topik12 ko eojeol count must be 2..10, got {eo_count}: {ko}",
                            }
                        )
                    elif eo_count > 9:
                        warnings.append(
                            {
                                "id": ep_id,
                                "rule": "T12_KO_EOJEOL_WARN",
                                "path": f"{spath}.ko",
                                "message": f"topik12 ko eojeol count is {eo_count} (>9): {ko}",
                            }
                        )
                    char_len = len(ko_stripped)
                    if not (5 <= char_len <= 44):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "T12_KO_CHAR_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"topik12 ko stripped length must be 5..44, got {char_len}: {ko}",
                            }
                        )
                    _check_topik12_ceiling(ko_stripped, f"{spath}.ko", ep_id, errors)
                elif level == "topik34":
                    eo_count = len(ko_stripped.split())
                    if not (2 <= eo_count <= 13):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "T34_KO_EOJEOL_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"topik34 ko eojeol count must be 2..13, got {eo_count}: {ko}",
                            }
                        )
                    elif eo_count > 12:
                        warnings.append(
                            {
                                "id": ep_id,
                                "rule": "T34_KO_EOJEOL_WARN",
                                "path": f"{spath}.ko",
                                "message": f"topik34 ko eojeol count is {eo_count} (>12): {ko}",
                            }
                        )
                    char_len = len(ko_stripped)
                    if not (5 <= char_len <= 64):
                        errors.append(
                            {
                                "id": ep_id,
                                "rule": "T34_KO_CHAR_BOUNDS",
                                "path": f"{spath}.ko",
                                "message": f"topik34 ko stripped length must be 5..64, got {char_len}: {ko}",
                            }
                        )

            if not isinstance(es, str) or not es.strip():
                errors.append({"id": ep_id, "rule": "ES_EMPTY", "path": f"{spath}.es", "message": "es must be non-empty string"})
            else:
                es_stripped = es.strip()
                _check_spanish_hygiene(es_stripped, f"{spath}.es", ep_id, errors, forbid_hangul=True)
                if not re.search(r'[.!?](?:["”»])?$', es_stripped):
                    errors.append({"id": ep_id, "rule": "ES_PUNCT_END", "path": f"{spath}.es", "message": f"es must end with ., !, or ? (or closing quote): {es}"})
                if _has_internal_es_boundary(es_stripped):
                    errors.append({"id": ep_id, "rule": "ES_MULTI_SENTENCE", "path": f"{spath}.es", "message": f"es contains multiple sentences: {es}"})

            note_es = sent.get("noteEs")
            if note_es is not None and isinstance(note_es, str) and note_es.strip():
                _check_spanish_hygiene(note_es, f"{spath}.noteEs", ep_id, errors, forbid_hangul=False, allow_korean_citations=True)

            reg = sent.get("register")
            if reg not in VALID_REGISTERS:
                errors.append({"id": ep_id, "rule": "INVALID_REGISTER", "path": f"{spath}.register", "message": f"Invalid register '{reg}'"})
            else:
                registers_seen.add(reg)
            if level == "intro":
                if reg != "haeyo":
                    errors.append({"id": ep_id, "rule": "INTRO_REGISTER_LOCK", "path": f"{spath}.register", "message": f"intro sentence register must be 'haeyo', got '{reg}'"})
                if isinstance(ko, str) and ko.strip():
                    _check_haeyo_sentence(ko, str(speaker), f"{spath}.ko", ep_id, errors, lex)
            elif level == "topik12":
                if reg not in ("haeyo", "hapsho"):
                    errors.append({"id": ep_id, "rule": "T12_REGISTER_LOCK", "path": f"{spath}.register", "message": f"topik12 sentence register must be 'haeyo' or 'hapsho', got '{reg}'"})
                elif isinstance(ko, str) and ko.strip():
                    if reg == "haeyo":
                        _check_haeyo_sentence(ko, str(speaker), f"{spath}.ko", ep_id, errors, lex)
                    else:
                        _check_hapsho_sentence(ko, str(speaker), f"{spath}.ko", ep_id, errors, lex)
            elif level == "topik34":
                if reg not in ("haeyo", "hapsho", "banmal"):
                    errors.append({"id": ep_id, "rule": "T34_REGISTER_LOCK", "path": f"{spath}.register", "message": f"topik34 sentence register must be haeyo/hapsho/banmal, got '{reg}'"})
                elif isinstance(ko, str) and ko.strip():
                    if reg == "haeyo":
                        _check_haeyo_sentence(ko, str(speaker), f"{spath}.ko", ep_id, errors, lex)
                    elif reg == "hapsho":
                        _check_hapsho_sentence(ko, str(speaker), f"{spath}.ko", ep_id, errors, lex)
                    else:
                        _check_banmal_sentence(ko, str(speaker), addressed if isinstance(addressed, list) else [], f"{spath}.ko", ep_id, errors)

            # Audio spec check
            audio = sent.get("audio")
            if not isinstance(audio, dict):
                errors.append({"id": ep_id, "rule": "AUDIO_TYPE", "path": f"{spath}.audio", "message": "audio must be object"})
            else:
                if audio.get("emotion") not in VALID_EMOTIONS:
                    errors.append({"id": ep_id, "rule": "AUDIO_EMOTION", "path": f"{spath}.audio.emotion", "message": f"Invalid emotion '{audio.get('emotion')}'"})
                if level == "intro":
                    if audio.get("ttsSpeedKo") != 0.8:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_KO", "path": f"{spath}.audio.ttsSpeedKo", "message": f"intro ttsSpeedKo must be 0.8, got {audio.get('ttsSpeedKo')}"})
                    if audio.get("ttsSpeedEs") != 1.0:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_ES", "path": f"{spath}.audio.ttsSpeedEs", "message": f"intro ttsSpeedEs must be 1.0, got {audio.get('ttsSpeedEs')}"})
                    p_ko = audio.get("pauseAfterKoMs")
                    if not isinstance(p_ko, (int, float)) or isinstance(p_ko, bool) or not (1200 <= p_ko <= 1500):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_KO", "path": f"{spath}.audio.pauseAfterKoMs", "message": f"intro pauseAfterKoMs must be 1200..1500, got {p_ko}"})
                    p_es = audio.get("pauseAfterEsMs")
                    if not isinstance(p_es, (int, float)) or isinstance(p_es, bool) or not (500 <= p_es <= 800):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_ES", "path": f"{spath}.audio.pauseAfterEsMs", "message": f"intro pauseAfterEsMs must be 500..800, got {p_es}"})
                    for null_key in ("koFile", "esFile", "durationKoMs", "durationEsMs"):
                        if audio.get(null_key) is not None:
                            errors.append({"id": ep_id, "rule": "AUDIO_PRE_SYNTH_NULL", "path": f"{spath}.audio.{null_key}", "message": f"{null_key} must be null prior to TTS"})
                elif level == "topik34":
                    if audio.get("ttsSpeedKo") != 0.95:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_KO", "path": f"{spath}.audio.ttsSpeedKo", "message": f"topik34 ttsSpeedKo must be 0.95, got {audio.get('ttsSpeedKo')}"})
                    if audio.get("ttsSpeedEs") != 1.0:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_ES", "path": f"{spath}.audio.ttsSpeedEs", "message": f"topik34 ttsSpeedEs must be 1.0, got {audio.get('ttsSpeedEs')}"})
                    p_ko = audio.get("pauseAfterKoMs")
                    if not isinstance(p_ko, (int, float)) or isinstance(p_ko, bool) or not (800 <= p_ko <= 1100):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_KO", "path": f"{spath}.audio.pauseAfterKoMs", "message": f"topik34 pauseAfterKoMs must be 800..1100, got {p_ko}"})
                    p_es = audio.get("pauseAfterEsMs")
                    if not isinstance(p_es, (int, float)) or isinstance(p_es, bool) or not (500 <= p_es <= 800):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_ES", "path": f"{spath}.audio.pauseAfterEsMs", "message": f"topik34 pauseAfterEsMs must be 500..800, got {p_es}"})
                    for null_key in ("koFile", "esFile", "durationKoMs", "durationEsMs"):
                        if audio.get(null_key) is not None:
                            errors.append({"id": ep_id, "rule": "AUDIO_PRE_SYNTH_NULL", "path": f"{spath}.audio.{null_key}", "message": f"{null_key} must be null prior to TTS"})
                elif level == "topik12":
                    if audio.get("ttsSpeedKo") != 0.88:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_KO", "path": f"{spath}.audio.ttsSpeedKo", "message": f"topik12 ttsSpeedKo must be 0.88, got {audio.get('ttsSpeedKo')}"})
                    if audio.get("ttsSpeedEs") != 1.0:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_ES", "path": f"{spath}.audio.ttsSpeedEs", "message": f"topik12 ttsSpeedEs must be 1.0, got {audio.get('ttsSpeedEs')}"})
                    p_ko = audio.get("pauseAfterKoMs")
                    if not isinstance(p_ko, (int, float)) or isinstance(p_ko, bool) or not (1000 <= p_ko <= 1300):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_KO", "path": f"{spath}.audio.pauseAfterKoMs", "message": f"topik12 pauseAfterKoMs must be 1000..1300, got {p_ko}"})
                    p_es = audio.get("pauseAfterEsMs")
                    if not isinstance(p_es, (int, float)) or isinstance(p_es, bool) or not (500 <= p_es <= 800):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_ES", "path": f"{spath}.audio.pauseAfterEsMs", "message": f"topik12 pauseAfterEsMs must be 500..800, got {p_es}"})
                    for null_key in ("koFile", "esFile", "durationKoMs", "durationEsMs"):
                        if audio.get(null_key) is not None:
                            errors.append({"id": ep_id, "rule": "AUDIO_PRE_SYNTH_NULL", "path": f"{spath}.audio.{null_key}", "message": f"{null_key} must be null prior to TTS"})
                elif level == "topik34":
                    if audio.get("ttsSpeedKo") != 0.95:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_KO", "path": f"{spath}.audio.ttsSpeedKo", "message": f"topik34 ttsSpeedKo must be 0.95, got {audio.get('ttsSpeedKo')}"})
                    if audio.get("ttsSpeedEs") != 1.0:
                        errors.append({"id": ep_id, "rule": "AUDIO_SPEED_ES", "path": f"{spath}.audio.ttsSpeedEs", "message": f"topik34 ttsSpeedEs must be 1.0, got {audio.get('ttsSpeedEs')}"})
                    p_ko = audio.get("pauseAfterKoMs")
                    if not isinstance(p_ko, (int, float)) or isinstance(p_ko, bool) or not (800 <= p_ko <= 1100):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_KO", "path": f"{spath}.audio.pauseAfterKoMs", "message": f"topik34 pauseAfterKoMs must be 800..1100, got {p_ko}"})
                    p_es = audio.get("pauseAfterEsMs")
                    if not isinstance(p_es, (int, float)) or isinstance(p_es, bool) or not (500 <= p_es <= 800):
                        errors.append({"id": ep_id, "rule": "AUDIO_PAUSE_ES", "path": f"{spath}.audio.pauseAfterEsMs", "message": f"topik34 pauseAfterEsMs must be 500..800, got {p_es}"})
                    for null_key in ("koFile", "esFile", "durationKoMs", "durationEsMs"):
                        if audio.get(null_key) is not None:
                            errors.append({"id": ep_id, "rule": "AUDIO_PRE_SYNTH_NULL", "path": f"{spath}.audio.{null_key}", "message": f"{null_key} must be null prior to TTS"})

            # pron[] check
            if isinstance(ko, str) and ko.strip():
                _check_pron_array(sent, lex, spath, ep_id, errors, warnings)

    if cast_set and speakers_seen != cast_set:
        missing_cast = sorted(cast_set - speakers_seen)
        errors.append(
            {
                "id": ep_id,
                "rule": "CAST_UNUSED",
                "path": "turns",
                "message": f"Every cast member must appear in turns; missing: {missing_cast}",
            }
        )
    if level in ("topik12", "topik34") and isinstance(ep.get("registerProfile"), list):
        if registers_seen != set(ep["registerProfile"]):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "REGISTER_PROFILE_SYNC",
                    "path": "registerProfile",
                    "message": f"registerProfile {ep['registerProfile']} must match registers actually used in turns: {sorted(registers_seen)}",
                }
            )

    # Check 3 & 8: Glossary bounds, refs, token-boundary match & exact firstSid
    glossary = ep.get("glossary", [])
    if not isinstance(glossary, list):
        errors.append({"id": ep_id, "rule": "GLOSSARY_TYPE", "path": "glossary", "message": "glossary must be array"})
    else:
        if level == "intro" and not (3 <= len(glossary) <= 5):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "INTRO_GLOSSARY_BOUNDS",
                    "path": "glossary",
                    "message": f"intro glossary must have 3..5 items, got {len(glossary)}",
                }
            )
        elif level == "topik12" and not (4 <= len(glossary) <= 7):
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T12_GLOSSARY_BOUNDS",
                    "path": "glossary",
                    "message": f"topik12 glossary must have 4..7 items, got {len(glossary)}",
                }
            )
        elif level == "topik34":
            if not (5 <= len(glossary) <= 8):
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "T34_GLOSSARY_BOUNDS",
                        "path": "glossary",
                        "message": f"topik34 glossary must have 5..8 items, got {len(glossary)}",
                    }
                )
            t34_gloss_count = sum(1 for g in glossary if isinstance(g, dict) and isinstance(g.get("vocabRef"), dict) and g["vocabRef"].get("db") == "topik34")
            if t34_gloss_count < 4:
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "T34_GLOSSARY_MIN_T34",
                        "path": "glossary",
                        "message": f"topik34 glossary must include >=4 items from db='topik34', got {t34_gloss_count}",
                    }
                )
        for g_idx, g in enumerate(glossary):
            gpath = f"glossary[{g_idx}]"
            if not isinstance(g, dict):
                errors.append({"id": ep_id, "rule": "GLOSSARY_ITEM_TYPE", "path": gpath, "message": "glossary item must be object"})
                continue
            vref = g.get("vocabRef", {})
            db_name = vref.get("db") if isinstance(vref, dict) else None
            vid = vref.get("id") if isinstance(vref, dict) else None
            if db_name not in VALID_VOCAB_DBS:
                errors.append({"id": ep_id, "rule": "GLOSSARY_DB", "path": f"{gpath}.vocabRef.db", "message": f"Invalid vocabRef.db '{db_name}'"})
            elif db_name == "custom":
                if vid is not None:
                    errors.append({"id": ep_id, "rule": "GLOSSARY_CUSTOM_ID", "path": f"{gpath}.vocabRef.id", "message": "vocabRef.id must be null when db='custom'"})
            else:
                db_map = {
                    "topik1": lex.topik1_by_id,
                    "topik34": lex.topik34_by_id,
                    "topik56": lex.topik56_by_id,
                    "particulas": lex.particulas_by_id,
                }[db_name]
                if not isinstance(vid, str) or vid not in db_map:
                    errors.append({"id": ep_id, "rule": "GLOSSARY_REF_NOT_FOUND", "path": f"{gpath}.vocabRef.id", "message": f"ID '{vid}' not found in '{db_name}'"})

            pos = g.get("pos")
            if pos not in VALID_POS_SLUGS:
                errors.append({"id": ep_id, "rule": "GLOSSARY_POS", "path": f"{gpath}.pos", "message": f"Invalid pos '{pos}'"})

            surf = g.get("surfaceInStory", "")
            lemma = g.get("lemma", "")
            g_pron = g.get("pron")
            meaning_es = g.get("meaningEs", "")
            usage_es = g.get("usageNoteEs")
            first_sid = g.get("firstSid", "")

            if isinstance(surf, str) and surf.strip():
                _check_korean_no_latin(surf, f"{gpath}.surfaceInStory", ep_id, errors)
            else:
                errors.append({"id": ep_id, "rule": "GLOSSARY_SURFACE_EMPTY", "path": f"{gpath}.surfaceInStory", "message": "surfaceInStory empty"})

            if isinstance(lemma, str) and lemma.strip():
                _check_korean_no_latin(lemma, f"{gpath}.lemma", ep_id, errors)
            else:
                errors.append({"id": ep_id, "rule": "GLOSSARY_LEMMA_EMPTY", "path": f"{gpath}.lemma", "message": "lemma empty"})

            if g_pron is not None:
                if not isinstance(g_pron, str) or not g_pron.strip():
                    errors.append({"id": ep_id, "rule": "GLOSSARY_PRON_EMPTY", "path": f"{gpath}.pron", "message": "glossary.pron must be non-empty string or null"})
                else:
                    _check_korean_no_latin(g_pron, f"{gpath}.pron", ep_id, errors)
                    if "[" in g_pron or "]" in g_pron or not re.fullmatch(
                        r"[가-힣]+(?: +[가-힣]+)*(?: / [가-힣]+(?: +[가-힣]+)*)*", g_pron
                    ):
                        errors.append({"id": ep_id, "rule": "GLOSSARY_PRON_FORMAT", "path": f"{gpath}.pron", "message": f"Invalid glossary.pron '{g_pron}'"})

            if isinstance(meaning_es, str) and meaning_es.strip():
                _check_spanish_hygiene(meaning_es, f"{gpath}.meaningEs", ep_id, errors, forbid_hangul=True)
            else:
                errors.append({"id": ep_id, "rule": "GLOSSARY_MEANING_EMPTY", "path": f"{gpath}.meaningEs", "message": "meaningEs empty"})

            if usage_es is not None and isinstance(usage_es, str) and usage_es.strip():
                _check_spanish_hygiene(usage_es, f"{gpath}.usageNoteEs", ep_id, errors, forbid_hangul=False, allow_korean_citations=True)

            if isinstance(surf, str) and surf.strip():
                matched_sid: str | None = None
                for s_sid, s_ko in ordered_sentences:
                    if _sentence_matches_glossary_surface(s_ko, surf, str(pos), str(db_name), lex):
                        matched_sid = s_sid
                        break
                if matched_sid is None:
                    errors.append(
                        {
                            "id": ep_id,
                            "rule": "GLOSSARY_SURFACE_NOT_IN_STORY",
                            "path": f"{gpath}.surfaceInStory",
                            "message": f"surfaceInStory '{surf}' did not match at any token boundary in episode sentences",
                        }
                    )
                elif first_sid != matched_sid:
                    errors.append(
                        {
                            "id": ep_id,
                            "rule": "GLOSSARY_FIRST_SID_MISMATCH",
                            "path": f"{gpath}.firstSid",
                            "message": f"firstSid is '{first_sid}', expected first token-boundary match '{matched_sid}' for '{surf}'",
                        }
                    )

    # Check 9: OOV ceiling & deterministic metrics parity
    computed_metrics, ledger_record = compute_episode_metrics(ep, lex, roadmap_entry)
    oov_ratio = computed_metrics["vocabCoverage"]["oovRatio"]
    oov_limit = 0.03 if level == "intro" else 0.05
    if oov_ratio > oov_limit:
        errors.append(
            {
                "id": ep_id,
                "rule": "OOV_EXCEEDED",
                "path": "metrics.vocabCoverage.oovRatio",
                "message": f"OOV ratio {oov_ratio:.4f} exceeds {oov_limit:.2f} (OOV tokens: {ledger_record['oovTokens']})",
            }
        )
    if level == "topik12":
        t1_ratio = computed_metrics["vocabCoverage"]["topik1Ratio"]
        if t1_ratio < 0.85:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T12_TOPIK1_RATIO_LOW",
                    "path": "metrics.vocabCoverage.topik1Ratio",
                    "message": f"topik12 topik1Ratio {t1_ratio:.4f} is below 0.85 (keep beginner vocabulary dominant)",
                }
            )
    elif level == "topik34":
        t1_ratio = computed_metrics["vocabCoverage"]["topik1Ratio"]
        t34_ratio = computed_metrics["vocabCoverage"]["topik34Ratio"]
        if (t1_ratio + t34_ratio) < 0.88:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T34_COVERAGE_LOW",
                    "path": "metrics.vocabCoverage",
                    "message": f"topik34 combined topik1+topik34 ratio {t1_ratio + t34_ratio:.4f} is below 0.88",
                }
            )
        if t34_ratio < 0.06:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "T34_DENSITY_LOW",
                    "path": "metrics.vocabCoverage.topik34Ratio",
                    "message": f"topik34 topik34Ratio {t34_ratio:.4f} is below 0.06 (ensure genuine TOPIK 3-4 intermediate vocabulary)",
                }
            )

    stored_metrics = ep.get("metrics")
    if isinstance(stored_metrics, dict):
        if stored_metrics.get("turnCount") != computed_metrics["turnCount"]:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "METRICS_MISMATCH",
                    "path": "metrics.turnCount",
                    "message": f"turnCount={stored_metrics.get('turnCount')} != computed {computed_metrics['turnCount']}",
                }
            )
        if stored_metrics.get("sentenceCount") != computed_metrics["sentenceCount"]:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "METRICS_MISMATCH",
                    "path": "metrics.sentenceCount",
                    "message": f"sentenceCount={stored_metrics.get('sentenceCount')} != computed {computed_metrics['sentenceCount']}",
                }
            )
        avg_stored = stored_metrics.get("avgKoreanWordsPerSentence")
        if not isinstance(avg_stored, (int, float)) or abs(avg_stored - computed_metrics["avgKoreanWordsPerSentence"]) > 0.01:
            errors.append(
                {
                    "id": ep_id,
                    "rule": "METRICS_MISMATCH",
                    "path": "metrics.avgKoreanWordsPerSentence",
                    "message": f"avgKoreanWordsPerSentence={avg_stored} != computed {computed_metrics['avgKoreanWordsPerSentence']}",
                }
            )
        aud_stored = stored_metrics.get("estimatedAudioSec", {})
        for ak in ("koOnly", "bilingualPair"):
            av = aud_stored.get(ak) if isinstance(aud_stored, dict) else None
            cv = computed_metrics["estimatedAudioSec"][ak]
            if not isinstance(av, (int, float)) or abs(av - cv) > 0.01:
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "METRICS_MISMATCH",
                        "path": f"metrics.estimatedAudioSec.{ak}",
                        "message": f"{ak}={av} != computed {cv}",
                    }
                )
        cov_stored = stored_metrics.get("vocabCoverage", {})
        for ck in ("topik1Ratio", "topik34Ratio", "topik56Ratio", "oovRatio"):
            sv = cov_stored.get(ck) if isinstance(cov_stored, dict) else None
            cv = computed_metrics["vocabCoverage"][ck]
            if not isinstance(sv, (int, float)) or abs(sv - cv) > 0.01:
                errors.append(
                    {
                        "id": ep_id,
                        "rule": "METRICS_MISMATCH",
                        "path": f"metrics.vocabCoverage.{ck}",
                        "message": f"{ck}={sv} != computed {cv}",
                    }
                )

    return errors, warnings


# ---------------------------------------------------------------- Orchestrator / CLI

def run_validation(
    root: Path,
    level: str | None = None,
    episode_id: str | None = None,
    validate_all: bool = False,
) -> dict:
    lex = load_lexicons(root)
    errors, warnings, _, roadmap_data = validate_cross_files(root, lex)

    roadmap_map: dict[str, dict] = {}
    if isinstance(roadmap_data, dict):
        for lvl_obj in roadmap_data.get("levels", {}).values():
            for entry in lvl_obj.get("episodes", []):
                if isinstance(entry, dict) and entry.get("id"):
                    roadmap_map[entry["id"]] = entry

    episodes_root = root / "content" / "stories" / "episodes"
    target_files: list[Path] = []

    if episode_id:
        matches = list(episodes_root.rglob(f"{episode_id}.json")) if episodes_root.exists() else []
        if not matches:
            errors.append(
                {
                    "id": episode_id,
                    "rule": "MISSING_EPISODE_FILE",
                    "path": str(episodes_root),
                    "message": f"Episode file '{episode_id}.json' not found under {episodes_root}",
                }
            )
        else:
            target_files.extend(sorted(matches))
    else:
        levels_to_scan = VALID_LEVELS if validate_all else (level or "intro",)
        for lvl in levels_to_scan:
            lvl_dir = episodes_root / lvl
            files = sorted(lvl_dir.glob("*.json")) if lvl_dir.exists() else []
            target_files.extend(files)
            if isinstance(roadmap_data, dict):
                expected = [
                    e["id"]
                    for e in roadmap_data.get("levels", {}).get(lvl, {}).get("episodes", [])
                    if isinstance(e, dict) and e.get("id")
                ]
                if not expected:
                    continue
                present_stems = {f.stem for f in files}
                missing = [eid for eid in expected if eid not in present_stems]
                if not files:
                    errors.append(
                        {
                            "id": lvl,
                            "rule": "NO_EPISODE_FILES",
                            "path": str(lvl_dir),
                            "message": f"No episode JSON files found in {lvl_dir}",
                        }
                    )
                elif missing:
                    for mid in missing:
                        entry = roadmap_map.get(mid, {})
                        if entry.get("status") in ("authored", "validated"):
                            errors.append(
                                {
                                    "id": mid,
                                    "rule": "MISSING_AUTHORED_EPISODE",
                                    "path": str(lvl_dir / f"{mid}.json"),
                                    "message": f"Roadmap marks '{mid}' as '{entry.get('status')}' but file is missing",
                                }
                            )
                        else:
                            warnings.append(
                                {
                                    "id": mid,
                                    "rule": "MISSING_PLANNED_EPISODE",
                                    "path": str(lvl_dir / f"{mid}.json"),
                                    "message": f"Planned episode '{mid}' not yet authored",
                                }
                            )

    seen_sids: set[str] = set()
    validated_ids: list[str] = []

    for fpath in target_files:
        try:
            ep_data = json.loads(fpath.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(
                {
                    "id": fpath.stem,
                    "rule": "JSON_PARSE",
                    "path": str(fpath),
                    "message": f"Invalid JSON: {exc}",
                }
            )
            continue
        if not isinstance(ep_data, dict):
            errors.append(
                {
                    "id": fpath.stem,
                    "rule": "EPISODE_TYPE",
                    "path": str(fpath),
                    "message": "Episode JSON root must be an object",
                }
            )
            continue

        ep_errs, ep_warns = validate_episode(ep_data, fpath, lex, roadmap_map, seen_sids)
        errors.extend(ep_errs)
        warnings.extend(ep_warns)
        validated_ids.append(ep_data.get("id", fpath.stem))

    return {
        "passed": len(errors) == 0,
        "episodesChecked": validated_ids,
        "errorCount": len(errors),
        "warningCount": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Gate 1 deterministic validator for Vamos Coreano Stories")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--level", choices=VALID_LEVELS, help="Validate all episodes in a level (default: intro)")
    group.add_argument("--episode", help="Validate a single episode ID (e.g. S01_INTRO_001)")
    group.add_argument("--all", action="store_true", help="Validate all levels")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Workspace root directory (default: repository root)",
    )
    args = parser.parse_args()

    result = run_validation(
        root=args.root.resolve(),
        level=args.level,
        episode_id=args.episode,
        validate_all=args.all,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if result["passed"] else "FAIL"
        print(
            f"[{status}] Episodes checked: {len(result['episodesChecked'])} | "
            f"Errors: {result['errorCount']} | Warnings: {result['warningCount']}"
        )
        for err in result["errors"]:
            print(f"  [ERR] {err['id']} ({err['rule']} @ {err['path']}): {err['message']}")
        for warn in result["warnings"]:
            print(f"  [WARN] {warn['id']} ({warn['rule']} @ {warn['path']}): {warn['message']}")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
