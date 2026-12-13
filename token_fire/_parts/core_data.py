# -*- coding: utf-8 -*-
"""
Core curriculum dataset for Vamos Coreano — Módulo Partículas (조사).

Conforms strictly to:
- c:/Project/vamoscoreano/token_fire/data/particulas-db.d.ts
- c:/Project/vamoscoreano/token_fire/01_LINGUISTIC_SPEC_PARTICULAS.md

Exports:
- MODULES (10 ParticleModule dicts, M1..M10)
- PARTICLES (21 ParticleEntry dicts)
- STACKING_RULES (12 StackingRule dicts)
- CONTRAST_PAIRS (16 ContrastPair dicts)
- SPANISH_TRAPS (20 SpanishTrapEntry dicts)
- NOUN_LAB (60 NounLabEntry dicts: 20 vowel, 20 consonant, 20 rieul)
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Internal helpers for deterministic Hangul coda math & NounLab construction
# ---------------------------------------------------------------------------

_DOUBLE_BATCHIM_INDICES = frozenset({3, 5, 6, 9, 10, 11, 12, 13, 14, 15, 18})


def _compute_jong_idx(kr: str) -> int:
    last_char = kr[-1]
    cp = ord(last_char)
    if not (0xAC00 <= cp <= 0xD7A3):
        raise ValueError(f"Expected Hangul syllable at end of {kr!r}")
    return (cp - 0xAC00) % 28


def _coda_type_from_jong(jong: int) -> str:
    if jong == 0:
        return "vowel"
    if jong == 8:
        return "rieul"
    return "consonant"


def _incompatibilities_for_noun(
    kr: str,
    animacy: str,
    is_deictic_time_no_e: bool,
) -> list[dict]:
    warnings: list[dict] = []
    if is_deictic_time_no_e:
        warnings.extend(
            [
                {
                    "particleId": "p-e",
                    "reasonCode": "deictic_time_no_e",
                    "warningEs": (
                        f"«{kr}» es una palabra de tiempo relativa (como ayer, hoy o mañana): "
                        "nunca lleva 에 detrás. Úsala sola o con 부터/까지."
                    ),
                    "suggestedParticleId": "p-buteo",
                },
                {
                    "particleId": "p-eseo",
                    "reasonCode": "semantic_mismatch",
                    "warningEs": (
                        f"«{kr}» es una palabra de tiempo relativa: para marcar un punto de "
                        "inicio temporal usa 부터, nunca la partícula espacial 에서."
                    ),
                    "suggestedParticleId": "p-buteo",
                },
            ]
        )

    if animacy == "inanimate" and is_deictic_time_no_e:
        warnings.extend(
            [
                {
                    "particleId": "p-ege-hante",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» es una palabra de tiempo inanimada, así que no admite 에게/한테 "
                        "(reservados para personas y animales). Para marcar un inicio temporal usa 부터."
                    ),
                    "suggestedParticleId": "p-buteo",
                },
                {
                    "particleId": "p-egeseo-hanteseo",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» es una palabra de tiempo inanimada y no admite 에게서/한테서. "
                        "Para indicar el punto de inicio temporal usa 부터."
                    ),
                    "suggestedParticleId": "p-buteo",
                },
                {
                    "particleId": "p-kke",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» es una palabra de tiempo, no una persona a quien rendir respeto: "
                        "no admite 께. Para indicar un inicio temporal usa 부터."
                    ),
                    "suggestedParticleId": "p-buteo",
                },
                {
                    "particleId": "p-kkeseo",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"께서 solo marca sujetos humanos con trato honorífico. "
                        f"Con «{kr}» usa 이/가."
                    ),
                    "suggestedParticleId": "p-i-ga",
                },
            ]
        )
    elif animacy == "inanimate":
        warnings.extend(
            [
                {
                    "particleId": "p-ege-hante",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» es inanimado, así que no admite 에게/한테 "
                        "(reservados para personas y animales). Usa 에."
                    ),
                    "suggestedParticleId": "p-e",
                },
                {
                    "particleId": "p-egeseo-hanteseo",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» es inanimado: para indicar origen desde lugares o cosas "
                        "usa 에서, no 에게서/한테서."
                    ),
                    "suggestedParticleId": "p-eseo",
                },
                {
                    "particleId": "p-kke",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"«{kr}» no es una persona a quien rendir respeto. "
                        "Usa 에 para destinos o lugares."
                    ),
                    "suggestedParticleId": "p-e",
                },
                {
                    "particleId": "p-kkeseo",
                    "reasonCode": "animacy_inanimate",
                    "warningEs": (
                        f"께서 solo marca sujetos humanos con trato honorífico. "
                        f"Con «{kr}» usa 이/가."
                    ),
                    "suggestedParticleId": "p-i-ga",
                },
            ]
        )
    elif animacy == "animate_plain":
        warnings.extend(
            [
                {
                    "particleId": "p-e",
                    "reasonCode": "animacy_animate",
                    "warningEs": (
                        f"«{kr}» es un ser vivo: para decir «a» o «para» alguien "
                        "usa 에게/한테, no 에."
                    ),
                    "suggestedParticleId": "p-ege-hante",
                },
                {
                    "particleId": "p-eseo",
                    "reasonCode": "animacy_animate",
                    "warningEs": (
                        f"«{kr}» es un ser vivo: para indicar que recibes algo de alguien "
                        "usa 에게서/한테서, no 에서."
                    ),
                    "suggestedParticleId": "p-egeseo-hanteseo",
                },
                {
                    "particleId": "p-kkeseo",
                    "reasonCode": "honorific_clash",
                    "warningEs": (
                        f"께서 es el sujeto honorífico para mayores o superiores "
                        f"(como 선생님 o 할머니). Con «{kr}» usa 이/가."
                    ),
                    "suggestedParticleId": "p-i-ga",
                },
                {
                    "particleId": "p-kke",
                    "reasonCode": "honorific_clash",
                    "warningEs": (
                        f"께 se reserva para personas de respeto (선생님, 할머니). "
                        f"Con «{kr}» usa 에게/한테."
                    ),
                    "suggestedParticleId": "p-ege-hante",
                },
            ]
        )
    elif animacy == "animate_honorific":
        warnings.extend(
            [
                {
                    "particleId": "p-e",
                    "reasonCode": "animacy_animate",
                    "warningEs": (
                        f"«{kr}» es una persona de respeto: usa la partícula honorífica 께, "
                        "nunca 에."
                    ),
                    "suggestedParticleId": "p-kke",
                },
                {
                    "particleId": "p-eseo",
                    "reasonCode": "animacy_animate",
                    "warningEs": (
                        f"Para indicar que recibes algo de «{kr}», usa 께 (con 받다/듣다/배우다), "
                        "nunca 에서."
                    ),
                    "suggestedParticleId": "p-kke",
                },
            ]
        )

    return warnings


def _make_noun(
    noun_id: str,
    kr: str,
    es: str,
    *,
    animacy: str,
    domain: str,
    pron_base: str,
    recommended: list[str],
    is_place: bool = False,
    is_time: bool = False,
    is_deictic_time_no_e: bool = False,
    is_pronoun: bool = False,
    suppletive_ga: str | None = None,
    contraction_ui: str | None = None,
    precomputed: dict[str, dict] | None = None,
) -> dict:
    jong_idx = _compute_jong_idx(kr)
    entry: dict = {
        "id": noun_id,
        "kr": kr,
        "es": es,
        "lastSyllable": kr[-1],
        "jongIdx": jong_idx,
        "codaType": _coda_type_from_jong(jong_idx),
        "isDoubleBatchim": jong_idx in _DOUBLE_BATCHIM_INDICES,
        "animacy": animacy,
        "domain": domain,
        "isPlaceNoun": is_place,
        "isTimeNoun": is_time,
        "isDeicticTimeNoE": is_deictic_time_no_e,
        "isPronoun": is_pronoun,
        "suppletiveBeforeGa": suppletive_ga,
        "contractionWithUi": contraction_ui,
        "pronBase": pron_base,
        "recommendedParticleIds": recommended,
        "incompatibilities": _incompatibilities_for_noun(
            kr, animacy, is_deictic_time_no_e
        ),
    }
    if precomputed:
        entry["precomputedOutputs"] = precomputed
    return entry


# ===========================================================================
# 1. MODULES (10 ParticleModule dicts, M1..M10)
# ===========================================================================

MODULES: list[dict] = [
    {
        "id": "M1",
        "num": 1,
        "slug": "tema-y-sujeto",
        "titleKr": "주제·대조와 주격",
        "titleEs": "Tema vs. Sujeto",
        "subtitleEs": "은/는, 이/가 y el sujeto honorífico 께서",
        "badgeEs": "Esencial · A1",
        "level": "A1",
        "accent": "blue",
        "particleIds": ["p-eun-neun", "p-i-ga", "p-kkeseo"],
        "spanishChallengeEs": (
            "En español no separamos con partículas el tema conocido del sujeto que aporta "
            "información nueva. Por eso al principio cuesta ver por qué «yo» puede ser 저는 "
            "o 제가 según lo que quieras destacar."
        ),
        "keyTakeawaysEs": [
            "은/는 presenta el tema («en cuanto a…») o marca un contraste claro entre dos cosas.",
            "이/가 enfoca información nueva, describe escenas tal como ocurren y marca el complemento ante 아니다 y 되다.",
            "Ante 가 cambian cuatro pronombres: 나→내가, 저→제가, 너→네가 y 누구→누가.",
            "Usa 께서 en lugar de 이/가 cuando el sujeto es una persona mayor o un profesor.",
        ],
        "categoriesIncluded": ["auxiliary", "case_marker"],
    },
    {
        "id": "M2",
        "num": 2,
        "slug": "objeto-directo",
        "titleKr": "목적격과 형용사 함정",
        "titleEs": "Objeto directo y trampa de adjetivos",
        "subtitleEs": "을/를 frente a 좋다, 있다 y la «a» personal del español",
        "badgeEs": "Esencial · A1",
        "level": "A1",
        "accent": "blue",
        "particleIds": ["p-eul-reul"],
        "spanishChallengeEs": (
            "En español «tener» y «necesitar» llevan objeto directo, y las personas llevan «a» "
            "(«espero a María»). En coreano, 있다/없다/필요하다/좋다 son adjetivos y piden 이/가, "
            "mientras que esperar o amar a una persona siempre lleva 을/를."
        ),
        "keyTakeawaysEs": [
            "Usa 을 detrás de consonante final (받침, incluida ㄹ) y 를 detrás de vocal.",
            "El verbo 좋아하다 lleva 을/를 (커피를 좋아해요), pero el adjetivo 좋다 lleva 이/가 (커피가 좋아요).",
            "있다, 없다 y 필요하다 nunca aceptan 을/를: siempre toman 이/가 (시간이 있어요).",
            "Con personas como objeto directo (사랑하다, 기다리다, 만나다) usa 을/를, nunca 에게.",
        ],
        "categoriesIncluded": ["case_marker"],
    },
    {
        "id": "M3",
        "num": 3,
        "slug": "lugar-y-tiempo",
        "titleKr": "위치·도착·시간과 동작 장소",
        "titleEs": "Lugar estático, destino, tiempo y acción",
        "subtitleEs": "에 frente a 에서: desarma el «en / a / de» del español",
        "badgeEs": "Clave · A1",
        "level": "A1",
        "accent": "orange",
        "particleIds": ["p-e", "p-eseo"],
        "spanishChallengeEs": (
            "El español usa «en» tanto para estar en la biblioteca como para estudiar en la "
            "biblioteca. El coreano separa estrictamente dónde existe algo o adónde vas (에) "
            "del escenario donde ocurre una acción o el lugar del que sales (에서)."
        ),
        "keyTakeawaysEs": [
            "에 marca ubicación estática (있다/없다), destino (가다/오다), horas/fechas y proporción.",
            "에서 marca el lugar donde ocurre una acción dinámica (공부하다, 먹다) y el punto de partida («de/desde»).",
            "Nunca pongas 에 detrás de 어제, 오늘, 내일, 모레, 지금 ni 언제.",
            "Con verbos de postura final (앉다, 눕다, 서다) el punto de contacto lleva 에 (의자에 앉아요).",
        ],
        "categoriesIncluded": ["case_marker"],
    },
    {
        "id": "M4",
        "num": 4,
        "slug": "direccion-y-medio",
        "titleKr": "방향·수단과 ㄹ받침 예외",
        "titleEs": "Dirección, medio y excepción ㄹ",
        "subtitleEs": "(으)로 para transporte, idioma, material, rumbo y pedidos",
        "badgeEs": "Excepción ㄹ · A1-A2",
        "level": "A1-A2",
        "accent": "orange",
        "particleIds": ["p-euro"],
        "spanishChallengeEs": (
            "En español decimos «en metro», «en coreano» y «de madera», usando tres preposiciones "
            "distintas. En coreano todo eso es un medio o material y se expresa con (으)로, "
            "que además tiene la famosa excepción de la consonante final ㄹ."
        ),
        "keyTakeawaysEs": [
            "Sin consonante final o con ㄹ simple se usa 로 (버스로, 서울로, 지하철로); con las demás consonantes, 으로 (집으로).",
            "Las consonantes finales dobles como ㄺ, ㄻ, ㄼ, ㅄ NO son ㄹ simple y llevan 으로 (흙으로, 삶으로).",
            "Usa (으)로 para transporte, idiomas, herramientas, dirección («hacia»), materiales y pedidos en café.",
            "Los números 1(일), 7(칠) y 8(팔) terminan en ㄹ y toman 로 (1로, 7로, 8로).",
        ],
        "categoriesIncluded": ["case_marker"],
    },
    {
        "id": "M5",
        "num": 5,
        "slug": "inclusion-y-limite",
        "titleKr": "포함과 한정 · 대치와 결합",
        "titleEs": "Inclusión y exclusividad",
        "subtitleEs": "도 («también / tampoco») y 만 («solo») sin errores de orden",
        "badgeEs": "Orden · A1",
        "level": "A1",
        "accent": "coral",
        "particleIds": ["p-do", "p-man"],
        "spanishChallengeEs": (
            "En español «también» y «solo» van antes de la preposición («solo en casa») y existen "
            "dos palabras separadas para afirmar y negar («también / tampoco»). En coreano, 도 y 만 "
            "reemplazan a 은/는·이/가·을/를, pero van SIEMPRE al final tras 에/에서/에게/(으)로."
        ),
        "keyTakeawaysEs": [
            "도 y 만 reemplazan a 은/는, 이/가 y 을/를: di 저도, 물만 (nunca *저는도 ni *물을만).",
            "Después de 에, 에서, 에게 y (으)로, coloca 도 y 만 al final: 집에서만, 학교에도.",
            "도 + negación (안, 못, 없다, 아니다) equivale directamente a «tampoco» o «ni siquiera».",
            "No confundas la partícula pegada 만 (물만) con el sustantivo dependiente separado 만 (3년 만에).",
        ],
        "categoriesIncluded": ["auxiliary"],
    },
    {
        "id": "M6",
        "num": 6,
        "slug": "compania-y-union",
        "titleKr": "열거와 동반",
        "titleEs": "Conjunción y compañía",
        "subtitleEs": "와/과, 하고 y (이)랑 según el registro y «y» vs. «con»",
        "badgeEs": "Registros · A1-A2",
        "level": "A1-A2",
        "accent": "blue",
        "particleIds": ["p-wa-gwa", "p-hago", "p-irang"],
        "spanishChallengeEs": (
            "El español distingue claramente «y» (unión) de «con» (compañía). En coreano, "
            "와/과, 하고 y (이)랑 cumplen ambas funciones y cambian según el nivel de formalidad."
        ),
        "keyTakeawaysEs": [
            "와/과 es formal o escrito, 하고 es neutro en conversación y (이)랑 es cercano y cotidiano.",
            "Recuerda el patrón inverso de 와/과: tras consonante (incluida ㄹ) va 과 (책과, 서울과), tras vocal va 와 (사과와).",
            "La excepción ㄹ solo existe para (으)로: con (이)랑, palabras como 연필 toman 이랑 (연필이랑).",
            "Añade 같이 o 함께 después de la partícula cuando quieras dejar clarísimo el sentido de «con».",
        ],
        "categoriesIncluded": ["conjunctive", "case_marker"],
    },
    {
        "id": "M7",
        "num": 7,
        "slug": "persona-y-origen",
        "titleKr": "유정 대상과 출처",
        "titleEs": "Destinatario animado y origen",
        "subtitleEs": "에게/한테, el honorífico 께 y 에게서/한테서 frente a 에",
        "badgeEs": "Personas · A1-A2",
        "level": "A1-A2",
        "accent": "orange",
        "particleIds": ["p-ege-hante", "p-kke", "p-egeseo-hanteseo"],
        "spanishChallengeEs": (
            "En español dices «llamo a mi amigo» y «llamo al hospital» con la misma «a». "
            "En coreano debes distinguir si el destinatario es un ser vivo (에게/한테/께) "
            "o un lugar/objeto inanimado (에)."
        ),
        "keyTakeawaysEs": [
            "Usa 에게 (estándar) o 한테 (coloquial) con personas y animales; reserva 에 para lugares y cosas.",
            "Con personas mayores o profesores usa siempre 께 (con 드리다, 여쭙다, 받다) y nunca 한테.",
            "No confundas 께 (a/de una persona respetada) con 께서 (sujeto honorífico).",
            "Fíjate en el último sustantivo del grupo: 친구 집 termina en 집 (lugar), así que lleva 에 (친구 집에).",
        ],
        "categoriesIncluded": ["case_marker"],
    },
    {
        "id": "M8",
        "num": 8,
        "slug": "rango-y-limites",
        "titleKr": "시간·공간의 시작과 끝",
        "titleEs": "Inicio y fin en tiempo y espacio",
        "subtitleEs": "부터 ~ 까지 para tiempo y orden frente a 에서 ~ 까지 para distancia",
        "badgeEs": "Límites · A1-A2",
        "level": "A1-A2",
        "accent": "blue",
        "particleIds": ["p-buteo", "p-kkaji"],
        "spanishChallengeEs": (
            "En español «desde… hasta…» sirve por igual para las horas y para las ciudades. "
            "En coreano, el tiempo exige siempre 부터 ~ 까지 (nunca *9시에서 6시까지), mientras "
            "que la distancia espacial usa naturalmente 에서 ~ 까지."
        ),
        "keyTakeawaysEs": [
            "Para rangos de tiempo usa siempre 부터 ~ 까지 (월요일부터 금요일까지).",
            "Para trayectos y distancias entre lugares usa 에서 ~ 까지 (서울에서 부산까지).",
            "부터 y 까지 son partículas auxiliares: pueden combinarse con palabras como 오늘 (오늘부터) o apilarse (집에서부터).",
            "까지 también expresa inclusión extrema equivalente a «incluso» o «hasta» (일요일까지 일해요).",
        ],
        "categoriesIncluded": ["auxiliary", "case_marker"],
    },
    {
        "id": "M9",
        "num": 9,
        "slug": "posesion",
        "titleKr": "소유·소속과 자연스러운 생략",
        "titleEs": "Posesión y contracción natural",
        "subtitleEs": "의, pronunciación [에], 제/내/네 y el uso cultural de 우리",
        "badgeEs": "Naturalidad · A1-A2",
        "level": "A1-A2",
        "accent": "orange",
        "particleIds": ["p-ui"],
        "spanishChallengeEs": (
            "En español casi siempre usamos «mi / tu» y «de» («la casa de mi amigo»). "
            "Si traduces cada «de» por 의 y cada «mi» por 나의, sonarás rígido y libresco en coreano."
        ),
        "keyTakeawaysEs": [
            "Solo cuando 의 funciona como partícula posesiva se permite pronunciarla [에] (친구의 [친구에]).",
            "En el habla natural contrae 저의→제, 나의→내 y 너의→네 (en coloquial suele sonar [니]).",
            "Omitir 의 entre sustantivos suena mucho más natural al hablar (친구 집, 한국 음식).",
            "Para tu familia, tu casa, tu escuela o tu país usa 우리 sin 의 (우리 엄마, 우리 집).",
        ],
        "categoriesIncluded": ["case_marker"],
    },
    {
        "id": "M10",
        "num": 10,
        "slug": "comparacion-y-eleccion",
        "titleKr": "비교·선택·비유",
        "titleEs": "Comparación, elección y similitud",
        "subtitleEs": "보다, (이)나 y 처럼/같이 sin trampas de orden ni ortografía",
        "badgeEs": "Expresión · A2",
        "level": "A2",
        "accent": "coral",
        "particleIds": ["p-boda", "p-ina", "p-cheoreom-gachi"],
        "spanishChallengeEs": (
            "보다 invierte el orden del «más… que» español, (이)나 solo une sustantivos (nunca verbos) "
            "y 같이 cambia totalmente de significado según vaya pegado («como») o separado («juntos»)."
        ),
        "keyTakeawaysEs": [
            "보다 se pega al punto de referencia («que B»): A은/는 B보다 (더) [adjetivo].",
            "(이)나 une sustantivos («o»), enfatiza cantidades altas («¡nada menos que!») y hace sugerencias suaves.",
            "Nunca uses (이)나 para unir dos verbos: para acciones emplea -거나 (공부하거나 일해요).",
            "Pegado al sustantivo, 같이 equivale a 처럼 («como»); con espacio detrás de 와/과/랑, significa «juntos».",
        ],
        "categoriesIncluded": ["case_marker", "auxiliary"],
    },
]


# ===========================================================================
# 2. PARTICLES (21 ParticleEntry dicts matching all M1..M10 particleIds)
# ===========================================================================

PARTICLES: list[dict] = [
    # --- M1 ---
    {
        "id": "p-eun-neun",
        "moduleId": "M1",
        "moduleNum": 1,
        "orderInModule": 1,
        "level": "A1",
        "displayForm": "은/는",
        "canonicalForms": ["은", "는"],
        "linguisticCategory": "auxiliary",
        "subCategory": "topic_contrast",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "는",
                "consonant_general": "은",
                "consonant_rieul": "은",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "는",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구는",
                    "examplePron": "친구는",
                    "exampleIpa": "[tɕʰin.ɡu.nɯn]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "en cuanto a mi amigo / mi amigo…",
                    "noteEs": "Tras vocal se añade 는 directamente sin cambio de sonido.",
                },
                {
                    "condition": "consonant_general",
                    "form": "은",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책은",
                    "examplePron": "채근",
                    "exampleIpa": "[tɕʰɛ.ɡɯn]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en cuanto al libro / el libro…",
                    "noteEs": "La consonante final ㄱ pasa a la sílaba siguiente y suena suave [채근].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "은",
                    "exampleNounKr": "서울",
                    "exampleCombinedKr": "서울은",
                    "examplePron": "서우른",
                    "exampleIpa": "[sʌ.u.ɾɯn]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en cuanto a Seúl / Seúl…",
                    "noteEs": "ㄹ también toma 은 y pasa a sonar como r suave intervocálica [서우른].",
                },
            ],
            "phonologicalRationaleEs": (
                "은 empieza por vocal y suaviza las palabras terminadas en consonante final (받침, "
                "incluida ㄹ) mediante enlace silábico; 는 añade apoyo consonántico tras vocal."
            ),
        },
        "labelEs": "Partícula de tema y contraste",
        "spanishEquivalents": ["en cuanto a…", "por mi parte…", "…pero…"],
        "coreRuleEs": (
            "은/는 es una partícula auxiliar que marca de qué o de quién estás hablando "
            "(información ya conocida o presentada como tema) o establece un contraste con otra cosa. "
            "No es una marca exclusiva de sujeto: también puede aparecer en objetos y complementos de lugar."
        ),
        "functionsEs": [
            "Presentar el tema principal de la oración (presentaciones, hechos generales y verdades universales).",
            "Contrastar dos elementos («el café sí, pero el té no»).",
            "Encabezar el tema global en oraciones de doble sujeto (코끼리는 코가 길어요).",
            "Apilarse tras 에/에서 para enfocar un lugar o momento en contraste (집에서는 쉬어요).",
        ],
        "predicateGovNotesEs": [
            "Reemplaza a 이/가 y 을/를 cuando pones el sujeto o el objeto directo como tema o contraste.",
            "En cláusulas subordinadas neutrales (비가 오면) se prefiere 이/가; poner 은/는 allí añade fuerte contraste.",
        ],
        "tipEs": (
            "Piensa en 은/는 como un reflector que dice «hablando de esto…» o «en comparación con lo demás…». "
            "Si ya mencionaste a la persona antes, retómala con 은/는 igual que pasas de «un» a «el» en español."
        ),
        "trapEs": (
            "Evita usar 은/는 para responder a «¿Quién…?» (누가?): esa respuesta trae información nueva y pide 이/가."
        ),
        "examples": [
            {
                "kr": "저는 마리아예요.",
                "pron": "저는 마리아예요",
                "phoneticChange": False,
                "es": "Yo soy María.",
                "highlightedChunkKr": "저는",
                "phonologicalRules": ["none"],
                "literalNoteEs": "En cuanto a mí, soy María (presentación de tema).",
            },
            {
                "kr": "커피는 마시지만 차는 안 마셔요.",
                "pron": "커피는 마시지만 차는 안 마셔요",
                "phoneticChange": False,
                "es": "Café sí tomo, pero té no.",
                "highlightedChunkKr": "커피는",
                "phonologicalRules": ["none"],
                "literalNoteEs": "은/는 sustituye a 를 para resaltar el contraste entre café y té.",
            },
            {
                "kr": "코끼리는 코가 길어요.",
                "pron": "코끼리는 코가 기러요",
                "phoneticChange": True,
                "es": "El elefante tiene la trompa larga.",
                "highlightedChunkKr": "코끼리는",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "En cuanto al elefante, la trompa es larga (estructura de doble sujeto).",
            },
            {
                "kr": "집에서는 주로 한국어 책을 읽어요.",
                "pron": "지베서는 주로 한구거 채글 일거요",
                "phoneticChange": True,
                "es": "En casa suelo leer libros en coreano.",
                "highlightedChunkKr": "집에서는",
                "phonologicalRules": ["resyllabification", "double_coda_resyllabification"],
            },
        ],
    },
    {
        "id": "p-i-ga",
        "moduleId": "M1",
        "moduleNum": 1,
        "orderInModule": 2,
        "level": "A1",
        "displayForm": "이/가",
        "canonicalForms": ["이", "가"],
        "linguisticCategory": "case_marker",
        "subCategory": "nominative",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "complement",
        "dualRoleNoteEs": (
            "Además de marcar el sujeto gramatical, 이/가 cumple obligatoriamente la función de "
            "partícula de complemento ante los predicados 아니다 («no ser») y 되다 («llegar a ser»)."
        ),
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "가",
                "consonant_general": "이",
                "consonant_rieul": "이",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "가",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구가",
                    "examplePron": "친구가",
                    "exampleIpa": "[tɕʰin.ɡu.ɡa]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "un amigo / el amigo (sujeto)",
                },
                {
                    "condition": "consonant_general",
                    "form": "이",
                    "exampleNounKr": "꽃",
                    "exampleCombinedKr": "꽃이",
                    "examplePron": "꼬치",
                    "exampleIpa": "[k͈o.tɕʰi]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "la flor (sujeto)",
                    "noteEs": "La consonante final ㅊ conserva su sonido aspirado real al enlazarse [꼬치].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "이",
                    "exampleNounKr": "물",
                    "exampleCombinedKr": "물이",
                    "examplePron": "무리",
                    "exampleIpa": "[mu.ɾi]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "el agua (sujeto)",
                    "noteEs": "Con ㄹ se usa 이 y el sonido pasa de L final a r suave [무리].",
                },
            ],
            "pronounSuppletions": [
                {
                    "basePronounKr": "나",
                    "particleForm": "가",
                    "resultKr": "내가",
                    "forbiddenKr": "*나가",
                    "pron": "내가",
                    "noteEs": "En registro informal, 나 cambia obligatoriamente a 내 ante 가.",
                },
                {
                    "basePronounKr": "저",
                    "particleForm": "가",
                    "resultKr": "제가",
                    "forbiddenKr": "*저가",
                    "pron": "제가",
                    "noteEs": "En registro cortés, 저 cambia obligatoriamente a 제 ante 가.",
                },
                {
                    "basePronounKr": "너",
                    "particleForm": "가",
                    "resultKr": "네가",
                    "forbiddenKr": "*너가",
                    "pron": "네가",
                    "colloquialPron": "니가",
                    "noteEs": "Se escribe 네가; en conversación suele pronunciarse [니가] para distinguirlo de 내가.",
                },
                {
                    "basePronounKr": "누구",
                    "particleForm": "가",
                    "resultKr": "누가",
                    "forbiddenKr": "*누구가",
                    "pron": "누가",
                    "noteEs": "El interrogativo 누구 se acorta a 누 ante 가 («¿quién?»).",
                },
            ],
            "phonologicalRationaleEs": (
                "이 empieza por vocal para enlazar con palabras terminadas en consonante final "
                "(incluida ㄹ), mientras 가 evita el choque vocálico tras palabras abiertas."
            ),
        },
        "labelEs": "Partícula de sujeto y foco nuevo",
        "spanishEquivalents": ["(sujeto nuevo)", "(complemento de 아니다/되다)"],
        "coreRuleEs": (
            "이/가 señala el sujeto gramatical de la oración, introduce información nueva o "
            "específica, describe escenas que acabas de percibir y marca el complemento de 아니다 y 되다."
        ),
        "functionsEs": [
            "Responder a preguntas con foco específico como «¿Quién?» (누가?) o «¿Qué?» (뭐가?).",
            "Describir hechos o fenómenos del momento de forma neutra (눈이 와요, 날씨가 좋아요).",
            "Marcar el elemento que posees, necesitas o te gusta con adjetivos (있다, 없다, 필요하다, 좋다).",
            "Señalar el complemento obligatorio delante de 아니다 («no ser») y 되다 («llegar a ser»).",
        ],
        "predicateGovNotesEs": [
            "Con adjetivos de estado o emoción (좋다, 싫다, 있다, 없다, 필요하다, 아프다, 많다) el elemento afectado lleva siempre 이/가.",
            "Con ㄷ/ㅌ final + 이 se produce palatalización: 밭이 suena [바치], pero 밭에 suena [바테].",
        ],
        "tipEs": (
            "Cada vez que presentes algo nuevo en la escena («¡Mira, viene el autobús!») o contestes "
            "quién hizo algo, elige 이/가. Y recuerda: la transformación 내가/제가/네가/누가 solo ocurre con 가."
        ),
        "trapEs": (
            "Nunca digas *저가 ni *누구가, y jamás pongas 을/를 delante de 아니다, 되다, 있다 o 좋다."
        ),
        "examples": [
            {
                "kr": "누가 피자를 먹었어요? 민수가 먹었어요.",
                "pron": "누가 피자를 머거써요 민수가 머거써요",
                "phoneticChange": True,
                "es": "¿Quién comió la pizza? La comió Minsu.",
                "highlightedChunkKr": "민수가",
                "phonologicalRules": ["pronoun_suppletion", "resyllabification"],
            },
            {
                "kr": "어! 밖에 눈이 와요!",
                "pron": "어 바께 누니 와요",
                "phoneticChange": True,
                "es": "¡Mira! ¡Está nevando afuera!",
                "highlightedChunkKr": "눈이",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 의사가 아니에요.",
                "pron": "저는 의사가 아니에요",
                "phoneticChange": False,
                "es": "Yo no soy médico.",
                "highlightedChunkKr": "의사가",
                "phonologicalRules": ["none"],
                "literalNoteEs": "Con 아니다 («no ser»), el complemento siempre lleva 이/가.",
            },
            {
                "kr": "제 동생은 선생님이 되고 싶어요.",
                "pron": "제 동생은 선생니미 되고 시퍼요",
                "phoneticChange": True,
                "es": "Mi hermano menor quiere llegar a ser profesor.",
                "highlightedChunkKr": "선생님이",
                "phonologicalRules": ["genitive_contraction", "resyllabification"],
            },
        ],
    },
    {
        "id": "p-kkeseo",
        "moduleId": "M1",
        "moduleNum": 1,
        "orderInModule": 3,
        "level": "A2",
        "displayForm": "께서",
        "canonicalForms": ["께서"],
        "linguisticCategory": "case_marker",
        "subCategory": "nominative_honorific",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "honorific",
        "animacy": "animate_honorific_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "께서",
                "consonant_general": "께서",
                "consonant_rieul": "께서",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "께서",
                    "exampleNounKr": "할머니",
                    "exampleCombinedKr": "할머니께서",
                    "examplePron": "할머니께서",
                    "exampleIpa": "[hal.mʌ.ni.k͈e.sʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "la abuela (sujeto honorífico)",
                },
                {
                    "condition": "consonant_general",
                    "form": "께서",
                    "exampleNounKr": "선생님",
                    "exampleCombinedKr": "선생님께서",
                    "examplePron": "선생님께서",
                    "exampleIpa": "[sʌn.sɛŋ.nim.k͈e.sʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "el profesor / la profesora (sujeto honorífico)",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "께서",
                    "exampleNounKr": "선생님들",
                    "exampleCombinedKr": "선생님들께서",
                    "examplePron": "선생님들께서",
                    "exampleIpa": "[sʌn.sɛŋ.nim.dɯl.k͈e.sʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "los profesores (sujeto honorífico)",
                    "noteEs": "No cambia con ninguna consonante final.",
                },
            ],
            "phonologicalRationaleEs": (
                "께서 empieza por consonante tensa ㄲ y mantiene siempre la misma forma, "
                "sin importar si el sustantivo termina en vocal o en consonante final."
            ),
        },
        "labelEs": "Partícula de sujeto honorífico",
        "spanishEquivalents": ["(sujeto con trato de respeto)"],
        "coreRuleEs": (
            "께서 sustituye a 이/가 para mostrar respeto hacia la persona que realiza la acción "
            "o es el sujeto (abuelos, padres, profesores, mayores). Siempre concuerda con un "
            "verbo o adjetivo honorífico con -(으)시- o formas especiales como 계시다 y 주무시다."
        ),
        "functionsEs": [
            "Elevar con respeto al sujeto humano de la oración (할머니께서 오셨어요).",
            "Combinarse con 는 en 께서는 para expresar tema honorífico (선생님께서는 한국 분이세요).",
        ],
        "predicateGovNotesEs": [
            "El predicado debe llevar honorífico: 오셨어요, 계세요, 가르쳐 주셨어요, 잡수세요.",
            "Nunca se usa para hablar de ti mismo ni de objetos inanimados.",
        ],
        "tipEs": (
            "Cuando uses 께서, revisa inmediatamente el final de la frase: el verbo también necesita "
            "su forma de respeto (계세요, 오셨어요, 말씀하셨어요)."
        ),
        "trapEs": (
            "No confundas 께서 (sujeto honorífico) con 께 (a/de una persona respetada). "
            "En 선생님께 선물을 받았어요 («recibí un regalo del profesor») el sujeto eres tú, así que va 께, no 께서."
        ),
        "examples": [
            {
                "kr": "할머니께서 오늘 집에 오셨어요.",
                "pron": "할머니께서 오늘 지베 오셔써요",
                "phoneticChange": True,
                "es": "Mi abuela vino hoy a casa.",
                "highlightedChunkKr": "할머니께서",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "선생님께서 한국어를 아주 쉽게 가르쳐 주셨어요.",
                "pron": "선생님께서 한구거를 아주 쉽께 가르쳐 주셔써요",
                "phoneticChange": True,
                "es": "El profesor nos enseñó coreano de manera muy clara.",
                "highlightedChunkKr": "선생님께서",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "부모님께서 서울에 계세요.",
                "pron": "부모님께서 서우레 계세요",
                "phoneticChange": True,
                "es": "Mis padres están en Seúl.",
                "highlightedChunkKr": "부모님께서",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    # --- M2 ---
    {
        "id": "p-eul-reul",
        "moduleId": "M2",
        "moduleNum": 2,
        "orderInModule": 1,
        "level": "A1",
        "displayForm": "을/를",
        "canonicalForms": ["을", "를"],
        "linguisticCategory": "case_marker",
        "subCategory": "accusative",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "를",
                "consonant_general": "을",
                "consonant_rieul": "을",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "를",
                    "exampleNounKr": "커피",
                    "exampleCombinedKr": "커피를",
                    "examplePron": "커피를",
                    "exampleIpa": "[kʰʌ.pʰi.ɾɯl]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "(el) café (objeto directo)",
                },
                {
                    "condition": "consonant_general",
                    "form": "을",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책을",
                    "examplePron": "채글",
                    "exampleIpa": "[tɕʰɛ.ɡɯl]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "(un/el) libro (objeto directo)",
                    "noteEs": "La ㄱ final pasa a la sílaba siguiente y suena suave [채글].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "을",
                    "exampleNounKr": "물",
                    "exampleCombinedKr": "물을",
                    "examplePron": "무를",
                    "exampleIpa": "[mu.ɾɯl]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "(el) agua (objeto directo)",
                    "noteEs": "Con ㄹ se usa 을 y la primera ㄹ suena como r suave [무를].",
                },
            ],
            "phonologicalRationaleEs": (
                "을 empieza por vocal para absorber por enlace la consonante final anterior "
                "(incluida ㄹ); 를 introduce consonante inicial tras una sílaba abierta."
            ),
        },
        "labelEs": "Partícula de objeto directo",
        "spanishEquivalents": ["(objeto directo)", "a (persona objeto directo)"],
        "coreRuleEs": (
            "을/를 marca el objeto directo: la cosa o la persona sobre la que recae directamente "
            "la acción de un verbo transitivo (leer, beber, ver, amar, esperar, encontrar, tomar)."
        ),
        "functionsEs": [
            "Señalar qué comes, bebes, lees, compras, estudias o miras (책을 읽어요, 커피를 마셔요).",
            "Marcar personas como objeto directo en verbos como 사랑하다, 기다리다, 만나다, 알다, 돕다.",
            "Separar verbos compuestos con 하다 para enfatizar o añadir modificadores (한국어 공부를 해요).",
            "Indicar el vehículo que tomas con 타다 (버스를 타요).",
        ],
        "predicateGovNotesEs": [
            "Solo se combina con verbos transitivos de acción (좋아하다, 먹다, 보다, 가지다).",
            "Nunca aparece con adjetivos de estado (좋다, 싫다, 있다, 없다, 필요하다, 많다, 아프다).",
        ],
        "tipEs": (
            "Haz la prueba rápida: ¿el predicado es una acción que tú haces sobre algo o alguien? "
            "Entonces lleva 을/를. ¿Describe un estado o existencia (있다, 없다, 좋다, 필요하다)? Usa 이/가."
        ),
        "trapEs": (
            "No dejes que la «a» personal del español («amo a mamá», «espero a Juan») te lleve a 에게: "
            "en coreano es 엄마를 사랑해요 y 후안을 기다려요."
        ),
        "examples": [
            {
                "kr": "도서관에서 책을 읽어요.",
                "pron": "도서과네서 채글 일거요",
                "phoneticChange": True,
                "es": "Leo un libro en la biblioteca.",
                "highlightedChunkKr": "책을",
                "phonologicalRules": ["resyllabification", "double_coda_resyllabification"],
            },
            {
                "kr": "저는 커피를 정말 좋아해요.",
                "pron": "저는 커피를 정말 조아해요",
                "phoneticChange": True,
                "es": "Me gusta muchísimo el café.",
                "highlightedChunkKr": "커피를",
                "phonologicalRules": ["none"],
                "literalNoteEs": "좋아하다 es verbo transitivo y siempre exige 을/를.",
            },
            {
                "kr": "매일 저녁에 엄마를 기다려요.",
                "pron": "매일 저녀게 엄마를 기다려요",
                "phoneticChange": True,
                "es": "Todas las tardes espero a mi mamá.",
                "highlightedChunkKr": "엄마를",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "«Esperar a mamá» es objeto directo en coreano: 엄마를, nunca 엄마에게.",
            },
            {
                "kr": "아침마다 버스를 타고 회사에 가요.",
                "pron": "아침마다 버스를 타고 회사에 가요",
                "phoneticChange": False,
                "es": "Cada mañana tomo el autobús para ir a la empresa.",
                "highlightedChunkKr": "버스를",
                "phonologicalRules": ["none"],
            },
        ],
    },
    # --- M3 ---
    {
        "id": "p-e",
        "moduleId": "M3",
        "moduleNum": 3,
        "orderInModule": 1,
        "level": "A1",
        "displayForm": "에",
        "canonicalForms": ["에"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_locative_static",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_goal",
        "dualRoleNoteEs": (
            "에 reúne cuatro usos estáticos o puntuales: ubicación sin acción dinámica (있다/없다), "
            "punto de llegada o superficie de contacto (가다/앉다/넣다), momento temporal exacto y proporción."
        ),
        "register": "neutral",
        "animacy": "inanimate_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": True,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "에",
                "consonant_general": "에",
                "consonant_rieul": "에",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "에",
                    "exampleNounKr": "회사",
                    "exampleCombinedKr": "회사에",
                    "examplePron": "회사에",
                    "exampleIpa": "[hwe.sa.e]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "en / a la empresa",
                },
                {
                    "condition": "consonant_general",
                    "form": "에",
                    "exampleNounKr": "집",
                    "exampleCombinedKr": "집에",
                    "examplePron": "지베",
                    "exampleIpa": "[tɕi.be]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en / a casa",
                    "noteEs": "La ㅂ final se enlaza con 에 y suena como b suave [지베].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "에",
                    "exampleNounKr": "서울",
                    "exampleCombinedKr": "서울에",
                    "examplePron": "서우레",
                    "exampleIpa": "[sʌ.u.ɾe]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en / a Seúl",
                },
            ],
            "phonologicalRationaleEs": (
                "에 es invariable, pero al empezar por vocal enlaza casi cualquier consonante final "
                "anterior (집에 [지베], 한국에 [한구게], 부엌에 [부어케]), salvo ㅇ (방에 [방에])."
            ),
        },
        "labelEs": "Partícula de ubicación estática, destino y tiempo",
        "spanishEquivalents": ["en (ubicación)", "a (destino/hora)", "por (unidad)"],
        "coreRuleEs": (
            "에 señala un punto fijo: dónde está o existe algo, el destino al que llegas, la superficie "
            "donde apoyas o colocas algo, un momento específico del calendario/reloj o una proporción por unidad."
        ),
        "functionsEs": [
            "Ubicación estática con 있다, 없다, 계시다, 많다, 적다 (집에 있어요).",
            "Destino o meta de movimiento con 가다, 오다, 도착하다, 다니다 (학교에 가요).",
            "Superficie o punto de contacto con 앉다, 눕다, 서다, 넣다, 놓다, 쓰다 (의자에 앉아요).",
            "Momento específico del tiempo (월요일에, 3시에, 여름에) y frecuencia por unidad (하루에 두 번).",
        ],
        "predicateGovNotesEs": [
            "Con 살다 («vivir»), tanto 서울에 살아요 (residencia) como 서울에서 살아요 (escenario de vida) son correctas.",
            "Con palabras de tiempo relativas (어제, 오늘, 내일, 모레, 지금, 언제) está prohibido añadir 에.",
        ],
        "tipEs": (
            "Imagina 에 como una chincheta en un mapa o en un calendario: marca un punto quieto, "
            "un destino final o una hora exacta, no una película en movimiento."
        ),
        "trapEs": (
            "Nunca digas *도서관에 공부해요 (estudiar es acción dinámica → 에서) ni *내일에 만나요 "
            "(내일 va sin 에 → 내일 만나요)."
        ),
        "examples": [
            {
                "kr": "교실에 학생이 많아요.",
                "pron": "교시레 학쌩이 마나요",
                "phoneticChange": True,
                "es": "Hay muchos estudiantes en el aula.",
                "highlightedChunkKr": "교실에",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "주말에 친구와 바다에 가요.",
                "pron": "주마레 친구와 바다에 가요",
                "phoneticChange": True,
                "es": "El fin de semana voy al mar con un amigo.",
                "highlightedChunkKr": "바다에",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "월요일 오전 아홉 시에 수업이 있어요.",
                "pron": "워료일 오전 아홉 씨에 수어비 이써요",
                "phoneticChange": True,
                "es": "El lunes a las nueve de la mañana tengo clase.",
                "highlightedChunkKr": "시에",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "이 약은 하루에 두 번 드세요.",
                "pron": "이 야근 하루에 두 번 드세요",
                "phoneticChange": True,
                "es": "Tome este medicamento dos veces al día.",
                "highlightedChunkKr": "하루에",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-eseo",
        "moduleId": "M3",
        "moduleNum": 3,
        "orderInModule": 2,
        "level": "A1",
        "displayForm": "에서",
        "canonicalForms": ["에서"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_locative_dynamic",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_source",
        "dualRoleNoteEs": (
            "에서 cumple dos funciones centrales: señala el escenario donde ocurre una acción dinámica "
            "(«en») y el punto de partida espacial («de / desde»). También puede marcar instituciones como sujeto."
        ),
        "register": "neutral",
        "animacy": "inanimate_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "에서",
                "consonant_general": "에서",
                "consonant_rieul": "에서",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "에서",
                    "exampleNounKr": "회사",
                    "exampleCombinedKr": "회사에서",
                    "examplePron": "회사에서",
                    "exampleIpa": "[hwe.sa.e.sʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "en / desde la empresa",
                },
                {
                    "condition": "consonant_general",
                    "form": "에서",
                    "exampleNounKr": "집",
                    "exampleCombinedKr": "집에서",
                    "examplePron": "지베서",
                    "exampleIpa": "[tɕi.be.sʌ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en / desde casa",
                    "noteEs": "La ㅂ final se enlaza suavemente con 에 [지베서].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "에서",
                    "exampleNounKr": "교실",
                    "exampleCombinedKr": "교실에서",
                    "examplePron": "교시레서",
                    "exampleIpa": "[kjo.ɕi.ɾe.sʌ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "en / desde el aula",
                },
            ],
            "phonologicalRationaleEs": (
                "에서 es invariable y empieza por vocal, por lo que enlaza la consonante final del "
                "lugar anterior (도서관에서 [도서과네서], 한국에서 [한구게서])."
            ),
        },
        "labelEs": "Partícula de lugar de acción y punto de partida",
        "spanishEquivalents": ["en (acción)", "de / desde (origen espacial)"],
        "coreRuleEs": (
            "에서 indica el escenario donde ocurre una actividad activa (estudiar, comer, trabajar, "
            "dormir, reunirse) o el lugar desde el que sales o procedes."
        ),
        "functionsEs": [
            "Escenario de acciones dinámicas: 공부하다, 일하다, 먹다, 자다, 만나다, 운동하다, 읽다.",
            "Punto de partida espacial o procedencia: 오다, 출발하다, 나오다, 내리다 (멕시코에서 왔어요).",
            "Inicio de un trayecto junto a 까지 (서울에서 부산까지).",
            "Sujeto institucional o colectivo en noticias y anuncios (학교에서 공지했어요).",
        ],
        "predicateGovNotesEs": [
            "No uses 에서 con verbos puramente estáticos de ubicación como 있다/없다 (책이 책상 위에 있어요).",
            "Para inicio temporal usa 부터, nunca 에서 (*9시에서 6시까지 es incorrecto).",
        ],
        "tipEs": (
            "Si dentro de ese lugar está pasando algo (alguien estudia, come, corre o duerme), "
            "usa 에서. Y si sales de allí o dices de qué país vienes, también es 에서."
        ),
        "trapEs": (
            "No sobrecorrijas usando 에서 con 있다/없다 (*책상 위에서 있어요) ni con transportes o idiomas "
            "(*버스에서 가요 → 버스로 가요)."
        ),
        "examples": [
            {
                "kr": "도서관에서 한국어를 공부해요.",
                "pron": "도서과네서 한구거를 공부해요",
                "phoneticChange": True,
                "es": "Estudio coreano en la biblioteca.",
                "highlightedChunkKr": "도서관에서",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 멕시코에서 왔어요.",
                "pron": "저는 멕씨코에서 와써요",
                "phoneticChange": True,
                "es": "Vine de México.",
                "highlightedChunkKr": "멕시코에서",
                "phonologicalRules": ["tensification", "resyllabification"],
            },
            {
                "kr": "버스에서 내려요.",
                "pron": "버스에서 내려요",
                "phoneticChange": False,
                "es": "Me bajo del autobús.",
                "highlightedChunkKr": "버스에서",
                "phonologicalRules": ["none"],
            },
            {
                "kr": "우리 회사에서 새 제품을 만들었어요.",
                "pron": "우리 회사에서 새 제푸믈 만드러써요",
                "phoneticChange": True,
                "es": "Nuestra empresa fabricó un producto nuevo.",
                "highlightedChunkKr": "회사에서",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "에서 marca una empresa o institución cuando actúa como sujeto colectivo.",
            },
        ],
    },
    # --- M4 ---
    {
        "id": "p-euro",
        "moduleId": "M4",
        "moduleNum": 4,
        "orderInModule": 1,
        "level": "A1-A2",
        "displayForm": "(으)로",
        "canonicalForms": ["로", "으로"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_instrumental_directional",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "rieul_exception",
            "formsByCondition": {
                "none": "로",
                "consonant_general": "으로",
                "consonant_rieul": "로",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "로",
                    "exampleNounKr": "버스",
                    "exampleCombinedKr": "버스로",
                    "examplePron": "버스로",
                    "exampleIpa": "[pʌ.sɯ.ɾo]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "en autobús",
                },
                {
                    "condition": "consonant_general",
                    "form": "으로",
                    "exampleNounKr": "집",
                    "exampleCombinedKr": "집으로",
                    "examplePron": "지브로",
                    "exampleIpa": "[tɕi.bɯ.ɾo]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "hacia casa",
                    "noteEs": "Con cualquier consonante final distinta de ㄹ simple (incluidos dobles como 흙으로 [흘그로]) se usa 으로.",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "로",
                    "exampleNounKr": "지하철",
                    "exampleCombinedKr": "지하철로",
                    "examplePron": "지하철로",
                    "exampleIpa": "[tɕi.ha.tɕʰʌl.lo]",
                    "phoneticChange": False,
                    "phonologicalRules": ["lateral_gemination"],
                    "exampleEs": "en metro",
                    "noteEs": "Excepción ㄹ: tras ㄹ simple se añade 로 directamente y suena como una L larga [l.l].",
                },
            ],
            "numericOrLoanwordNotesEs": [
                "Números de origen chino: 1(일), 7(칠) y 8(팔) acaban en ㄹ y llevan 로 (1로 [일로], 7로 [칠로], 8로 [팔로]); en cambio 3(삼), 6(육) y 10(십) llevan 으로 (3으로 [사므로], 6으로 [유그로], 10으로 [시브로]).",
                "Consonantes finales dobles (겹받침): aunque empiecen por ㄹ, NO son ㄹ simple y exigen 으로: 흙으로 [흘그로], 닭으로 [달그로], 삶으로 [살므로], 여덟으로 [여덜브로].",
                "Siglas y préstamos extranjeros: manda el último sonido de su lectura coreana (KTX로, PDF로, SNS로 frente a ATM으로 [에이티에므로]).",
            ],
            "phonologicalRationaleEs": (
                "El coreano evita meter la vocal 으 entre una ㄹ final simple y la ㄹ de 로. "
                "Unir directamente ㄹ + 로 produce una L doble fluida (길로 [kil.lo]), mientras "
                "tras las demás consonantes 으로 abre paso con enlace (집으로 [지브로])."
            ),
        },
        "labelEs": "Partícula de dirección, medio, material y elección",
        "spanishEquivalents": ["hacia / a", "en (transporte/idioma)", "con (instrumento)", "de (material)", "como"],
        "coreRuleEs": (
            "(으)로 expresa el rumbo hacia un lugar o el medio con el que haces algo: transporte, "
            "herramienta, idioma, material, elección al pedir, cambio de estado o causa."
        ),
        "functionsEs": [
            "Dirección o rumbo («hacia»): 오른쪽으로 가세요, 집으로 가요.",
            "Medio de transporte, herramienta o idioma: 지하철로 가요, 연필로 써요, 한국어로 말해요.",
            "Material de fabricación: 나무로 만든 책상, 쌀로 떡을 만들어요.",
            "Elección al ordenar comida o bebida: 저는 아메리카노로 주세요.",
            "Cambio de estado o transbordo (얼음이 물로 변했어요, 2호선으로 갈아타세요) y cualidad/causa (학생으로 왔어요, 감기로 쉬었어요).",
        ],
        "predicateGovNotesEs": [
            "집에 가요 enfoca el destino exacto; 집으로 가요 destaca la dirección o el rumbo hacia casa.",
        ],
        "tipEs": (
            "Piensa en (으)로 como «la vía o la herramienta»: en qué viajas, en qué idioma hablas, "
            "con qué escribes y hacia qué lado caminas. Y grábate a fuego: tras ㄹ simple, siempre 로."
        ),
        "trapEs": (
            "Dos errores clásicos: decir *지하철으로/*서울으로 (olvidando la regla de ㄹ) y traducir "
            "«en autobús / en coreano» con 에서 (*버스에서 가요 → 버스로 가요)."
        ),
        "examples": [
            {
                "kr": "매일 지하철로 회사에 가요.",
                "pron": "매일 지하철로 회사에 가요",
                "phoneticChange": False,
                "es": "Voy todos los días a la empresa en metro.",
                "highlightedChunkKr": "지하철로",
                "phonologicalRules": ["lateral_gemination"],
            },
            {
                "kr": "오른쪽으로 조금만 가세요.",
                "pron": "오른쪼그로 조금만 가세요",
                "phoneticChange": True,
                "es": "Ve un poco hacia la derecha, por favor.",
                "highlightedChunkKr": "오른쪽으로",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "한국어로 천천히 말해 주세요.",
                "pron": "한구거로 천천히 말해 주세요",
                "phoneticChange": True,
                "es": "Por favor, háblame despacio en coreano.",
                "highlightedChunkKr": "한국어로",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 따뜻한 아메리카노로 주세요.",
                "pron": "저는 따뜨탄 아메리카노로 주세요",
                "phoneticChange": True,
                "es": "Para mí, un café americano caliente, por favor.",
                "highlightedChunkKr": "아메리카노로",
                "phonologicalRules": ["resyllabification", "aspiration"],
            },
        ],
    },
    # --- M5 ---
    {
        "id": "p-do",
        "moduleId": "M5",
        "moduleNum": 5,
        "orderInModule": 1,
        "level": "A1",
        "displayForm": "도",
        "canonicalForms": ["도"],
        "linguisticCategory": "auxiliary",
        "subCategory": "additive",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "도",
                "consonant_general": "도",
                "consonant_rieul": "도",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "도",
                    "exampleNounKr": "저",
                    "exampleCombinedKr": "저도",
                    "examplePron": "저도",
                    "exampleIpa": "[tɕʌ.do]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "yo también / yo tampoco",
                },
                {
                    "condition": "consonant_general",
                    "form": "도",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책도",
                    "examplePron": "책또",
                    "exampleIpa": "[tɕʰɛk̚.t͈o]",
                    "phoneticChange": True,
                    "phonologicalRules": ["tensification"],
                    "exampleEs": "también un libro / ni un libro",
                    "noteEs": "Tras consonantes oclusivas (ㄱ, ㄷ, ㅂ), 도 se tensa y suena [또].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "도",
                    "exampleNounKr": "물",
                    "exampleCombinedKr": "물도",
                    "examplePron": "물도",
                    "exampleIpa": "[mul.do]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "también agua / ni agua",
                },
            ],
            "phonologicalRationaleEs": (
                "도 no cambia de forma según la consonante final, pero tras ㄱ, ㄷ o ㅂ "
                "(y consonantes que se neutralizan en ellas como ㅅ, ㅈ, ㅊ) se tensa a [또]: 책도 [책또], 옷도 [옫또]."
            ),
        },
        "labelEs": "Partícula de inclusión («también / tampoco»)",
        "spanishEquivalents": ["también", "tampoco", "ni siquiera"],
        "coreRuleEs": (
            "도 añade un elemento más a lo ya dicho. Reemplaza por completo a 은/는, 이/가 y 을/를, "
            "pero se coloca siempre DETRÁS de partículas adverbiales como 에, 에서, 에게 y (으)로."
        ),
        "functionsEs": [
            "Inclusión afirmativa equivalente a «también» (저도 학생이에요).",
            "Inclusión negativa equivalente a «tampoco» o «ni siquiera» al combinarse con negación (저도 안 가요, 물도 못 마셨어요).",
            "Apilarse al final de complementos de lugar, persona o medio (학교에도, 집에서도, 친구에게도, 버스로도).",
        ],
        "predicateGovNotesEs": [
            "Nunca convive con 은/는, 이/가 ni 을/를: si añades 도, esas partículas desaparecen.",
        ],
        "tipEs": (
            "No busques una palabra coreana separada para «tampoco»: basta con usar 도 en el sustantivo "
            "y poner negación en el verbo (저도 안 가요 = «Yo tampoco voy»)."
        ),
        "trapEs": (
            "Jamás digas *저는도, *책을도 ni *학교도에. Reemplaza las centrales (저도, 책도) y pon 도 "
            "siempre al final tras 에/에서 (학교에도, 집에서도)."
        ),
        "examples": [
            {
                "kr": "저도 한국어를 배워요.",
                "pron": "저도 한구거를 배워요",
                "phoneticChange": True,
                "es": "Yo también aprendo coreano.",
                "highlightedChunkKr": "저도",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저도 오늘 안 가요.",
                "pron": "저도 오늘 안 가요",
                "phoneticChange": False,
                "es": "Yo tampoco voy hoy.",
                "highlightedChunkKr": "저도",
                "phonologicalRules": ["none"],
                "literalNoteEs": "도 + negación (안) equivale exactamente a «tampoco».",
            },
            {
                "kr": "어제 너무 바빠서 물도 못 마셨어요.",
                "pron": "어제 너무 바빠서 물도 몬 마셔써요",
                "phoneticChange": True,
                "es": "Ayer estuve tan ocupado que ni siquiera pude beber agua.",
                "highlightedChunkKr": "물도",
                "phonologicalRules": ["nasalization", "resyllabification"],
            },
            {
                "kr": "주말에는 집에서도 일해요.",
                "pron": "주마레는 지베서도 일해요",
                "phoneticChange": True,
                "es": "Los fines de semana trabajo también en casa.",
                "highlightedChunkKr": "집에서도",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-man",
        "moduleId": "M5",
        "moduleNum": 5,
        "orderInModule": 2,
        "level": "A1",
        "displayForm": "만",
        "canonicalForms": ["만"],
        "linguisticCategory": "auxiliary",
        "subCategory": "exclusive",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "만",
                "consonant_general": "만",
                "consonant_rieul": "만",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "만",
                    "exampleNounKr": "커피",
                    "exampleCombinedKr": "커피만",
                    "examplePron": "커피만",
                    "exampleIpa": "[kʰʌ.pʰi.man]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "solo café",
                },
                {
                    "condition": "consonant_general",
                    "form": "만",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책만",
                    "examplePron": "챙만",
                    "exampleIpa": "[tɕʰɛŋ.man]",
                    "phoneticChange": True,
                    "phonologicalRules": ["nasalization"],
                    "exampleEs": "solo libros",
                    "noteEs": "La nasal ㅁ de 만 nasaliza la consonante anterior: ㄱ→ㅇ [챙만], ㅂ→ㅁ [짐만], ㅅ→ㄴ [온만].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "만",
                    "exampleNounKr": "물",
                    "exampleCombinedKr": "물만",
                    "examplePron": "물만",
                    "exampleIpa": "[mul.man]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "solo agua",
                },
            ],
            "phonologicalRationaleEs": (
                "만 es invariable, pero al empezar por la nasal ㅁ provoca asimilación nasal "
                "obligatoria tras consonantes oclusivas: 책만 [챙만], 집만 [짐만], 옷만 [온만]."
            ),
        },
        "labelEs": "Partícula de exclusividad («solo»)",
        "spanishEquivalents": ["solo", "solamente", "únicamente"],
        "coreRuleEs": (
            "만 limita la acción o el enunciado únicamente al elemento marcado y excluye los demás. "
            "Al igual que 도, reemplaza por defecto a 은/는, 이/가 y 을/를, y va al final detrás de 에/에서/에게/(으)로."
        ),
        "functionsEs": [
            "Limitar el sujeto o el objeto directo a una sola opción (저만 가요, 물만 마셔요).",
            "Restringir lugares, personas, tiempos o medios al apilarse detrás (집에서만, 주말에만, 버스로만).",
            "Admitir formas enfáticas cuando 만 va antes de 이/가, 을/를 o 은/는 (너만이, 물만을, 저만은).",
        ],
        "predicateGovNotesEs": [
            "Contrasta con (이)나 en cantidades: 두 시간만 («solo dos horas») frente a 두 시간이나 («¡nada menos que dos horas!»).",
        ],
        "tipEs": (
            "Al pronunciar 만 después de ㄱ, ㅂ o ㄷ/ㅅ, deja que la consonante anterior se vuelva nasal: "
            "집만 suena [짐만] y 옷만 suena [온만]. ¡Así lo oirás siempre en coreano real!"
        ),
        "trapEs": (
            "No pongas 만 antes de 에서 (*집만에서 → 집에서만) ni después de 을/를 (*물을만 → 물만). "
            "Y recuerda separar el sustantivo dependiente 만 de tiempo transcurrido: 3년 만에."
        ),
        "examples": [
            {
                "kr": "아침에는 물만 마셔요.",
                "pron": "아치메는 물만 마셔요",
                "phoneticChange": True,
                "es": "Por la mañana solo bebo agua.",
                "highlightedChunkKr": "물만",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 집에서만 공부해요.",
                "pron": "저는 지베서만 공부해요",
                "phoneticChange": True,
                "es": "Solo estudio en casa.",
                "highlightedChunkKr": "집에서만",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "El orden es inverso al español: «solo en casa» → 집 + 에서 + 만.",
            },
            {
                "kr": "어제 서점에서 책만 샀어요.",
                "pron": "어제 서저메서 챙만 사써요",
                "phoneticChange": True,
                "es": "Ayer en la librería solo compré libros.",
                "highlightedChunkKr": "책만",
                "phonologicalRules": ["resyllabification", "nasalization"],
            },
        ],
    },
    # --- M6 ---
    {
        "id": "p-wa-gwa",
        "moduleId": "M6",
        "moduleNum": 6,
        "orderInModule": 1,
        "level": "A1-A2",
        "displayForm": "와/과",
        "canonicalForms": ["와", "과"],
        "linguisticCategory": "conjunctive",
        "subCategory": "coordinative",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_comitative",
        "dualRoleNoteEs": (
            "Funciona como partícula conjuntiva al unir dos sustantivos al mismo nivel («y») "
            "y como partícula adverbial de compañía o comparación con predicados como 가다, 닮다, 다르다 o 같다 («con / de / a»)."
        ),
        "register": "formal_written",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "와",
                "consonant_general": "과",
                "consonant_rieul": "과",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "와",
                    "exampleNounKr": "사과",
                    "exampleCombinedKr": "사과와",
                    "examplePron": "사과와",
                    "exampleIpa": "[sa.ɡwa.wa]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "manzanas y…",
                },
                {
                    "condition": "consonant_general",
                    "form": "과",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책과",
                    "examplePron": "책꽈",
                    "exampleIpa": "[tɕʰɛk̚.k͈wa]",
                    "phoneticChange": True,
                    "phonologicalRules": ["tensification"],
                    "exampleEs": "libros y…",
                    "noteEs": "Tras consonante oclusiva, 과 se tensa a [꽈]: 책과 [책꽈], 밥과 [밥꽈].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "과",
                    "exampleNounKr": "서울",
                    "exampleCombinedKr": "서울과",
                    "examplePron": "서울과",
                    "exampleIpa": "[sʌ.ul.ɡwa]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "Seúl y…",
                    "noteEs": "Con ㄹ se usa 과, nunca 와 (*서울와 es incorrecto).",
                },
            ],
            "phonologicalRationaleEs": (
                "A diferencia de 은/는 o 이/가, 와/과 invierte el patrón habitual: tras consonante final "
                "(incluida ㄹ) empieza por consonante ㄱ (과), y tras vocal usa la forma sin ㄱ (와)."
            ),
        },
        "labelEs": "Partícula de unión y compañía (formal / escrita)",
        "spanishEquivalents": ["y", "con", "de (con 다르다)"],
        "coreRuleEs": (
            "와/과 conecta dos sustantivos («y») o indica con quién realizas una acción o con qué "
            "comparas algo («con / igual a / diferente de»). Es la opción preferida en textos escritos, "
            "noticias y presentaciones formales."
        ),
        "functionsEs": [
            "Enumerar sustantivos con precisión en escritura o habla cuidada (사과와 배를 샀어요).",
            "Indicar compañía, a menudo reforzada con 함께 (친구와 함께 영화를 봐요).",
            "Introducir el término de comparación con predicados simétricos como 같다, 다르다, 비슷하다, 닮다.",
        ],
        "predicateGovNotesEs": [
            "A diferencia de 하고 y (이)랑, 와/과 normalmente no se repite después del último sustantivo de una lista.",
        ],
        "tipEs": (
            "Acuérdate del truco visual: 과 tiene la consonante ㄱ para «apoyarse» detrás de una palabra "
            "con consonante final (책과, 서울과), y 와 va detrás de vocal (사과와, 친구와)."
        ),
        "trapEs": (
            "No apliques la excepción ㄹ de (으)로 aquí: 서울 termina en ㄹ pero lleva 과 (서울과 부산), nunca *서울와."
        ),
        "examples": [
            {
                "kr": "시장에서 사과와 배를 샀어요.",
                "pron": "시장에서 사과와 배를 사써요",
                "phoneticChange": True,
                "es": "Compré manzanas y peras en el mercado.",
                "highlightedChunkKr": "사과와",
                "phonologicalRules": ["velar_nasal_retention", "resyllabification"],
            },
            {
                "kr": "서울과 부산은 모두 큰 도시예요.",
                "pron": "서울과 부사는 모두 큰 도시예요",
                "phoneticChange": True,
                "es": "Tanto Seúl como Busán son grandes ciudades.",
                "highlightedChunkKr": "서울과",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "한국 음식은 스페인 음식과 조금 달라요.",
                "pron": "한국 음시근 스페인 음식꽈 조금 달라요",
                "phoneticChange": True,
                "es": "La comida coreana es un poco diferente de la comida española.",
                "highlightedChunkKr": "음식과",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "저는 주말에 친구와 함께 영화를 봐요.",
                "pron": "저는 주마레 친구와 함께 영화를 봐요",
                "phoneticChange": True,
                "es": "Los fines de semana veo películas junto con un amigo.",
                "highlightedChunkKr": "친구와",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-hago",
        "moduleId": "M6",
        "moduleNum": 6,
        "orderInModule": 2,
        "level": "A1",
        "displayForm": "하고",
        "canonicalForms": ["하고"],
        "linguisticCategory": "conjunctive",
        "subCategory": "coordinative",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_comitative",
        "dualRoleNoteEs": (
            "Cumple la misma doble función que 와/과 (conjunción «y» + compañía/comparación «con»), "
            "pero en el registro hablado neutro y cotidiano."
        ),
        "register": "neutral_spoken",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "하고",
                "consonant_general": "하고",
                "consonant_rieul": "하고",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "하고",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구하고",
                    "examplePron": "친구하고",
                    "exampleIpa": "[tɕʰin.ɡu.ha.ɡo]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "con un amigo / un amigo y…",
                },
                {
                    "condition": "consonant_general",
                    "form": "하고",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책하고",
                    "examplePron": "채카고",
                    "exampleIpa": "[tɕʰɛ.kʰa.ɡo]",
                    "phoneticChange": True,
                    "phonologicalRules": ["aspiration"],
                    "exampleEs": "libros y…",
                    "noteEs": "ㄱ, ㄷ, ㅂ se funden con ㅎ en consonante aspirada: 책하고 [채카고], 집하고 [지파고], 옷하고 [오타고].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "하고",
                    "exampleNounKr": "연필",
                    "exampleCombinedKr": "연필하고",
                    "examplePron": "연필하고",
                    "exampleIpa": "[jʌn.pʰil.ha.ɡo]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "un lápiz y…",
                },
            ],
            "phonologicalRationaleEs": (
                "하고 es invariable para todos los sustantivos; cuando sigue a ㄱ, ㄷ/ㅅ/ㅊ/ㅌ o ㅂ, "
                "su ㅎ inicial se fusiona por aspiración (책하고 [채카고], 집하고 [지파고])."
            ),
        },
        "labelEs": "Partícula de unión y compañía (habla neutra)",
        "spanishEquivalents": ["y", "con"],
        "coreRuleEs": (
            "하고 es la forma más práctica e invariable para unir sustantivos («y») o expresar "
            "compañía («con») en la conversación cotidiana sin preocuparte por la consonante final."
        ),
        "functionsEs": [
            "Enumerar objetos, comidas o personas en conversación diaria (책하고 연필이 있어요).",
            "Indicar compañía al hacer algo juntos (친구하고 같이 저녁을 먹어요).",
            "En el habla informal puede colocarse también al final de una lista abierta.",
        ],
        "tipEs": (
            "Si al hablar dudas un segundo entre 와 y 과, usa 하고: nunca cambia por la consonante final "
            "y suena completamente natural en cualquier conversación."
        ),
        "trapEs": (
            "Atento al oído: 책하고 suena [채카고] y 집하고 suena [지파고] por la fusión con ㅎ."
        ),
        "examples": [
            {
                "kr": "가방 안에 책하고 연필이 있어요.",
                "pron": "가방 아네 채카고 연피리 이써요",
                "phoneticChange": True,
                "es": "Dentro de la mochila hay libros y lápices.",
                "highlightedChunkKr": "책하고",
                "phonologicalRules": ["aspiration", "resyllabification"],
            },
            {
                "kr": "내일 친구하고 같이 저녁을 먹어요.",
                "pron": "내일 친구하고 가치 저녀글 머거요",
                "phoneticChange": True,
                "es": "Mañana ceno junto con un amigo.",
                "highlightedChunkKr": "친구하고",
                "phonologicalRules": ["palatalization", "resyllabification"],
            },
            {
                "kr": "카페에서 커피하고 케이크를 주문했어요.",
                "pron": "카페에서 커피하고 케이크를 주문해써요",
                "phoneticChange": True,
                "es": "En la cafetería pedí café y pastel.",
                "highlightedChunkKr": "커피하고",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-irang",
        "moduleId": "M6",
        "moduleNum": 6,
        "orderInModule": 3,
        "level": "A1-A2",
        "displayForm": "(이)랑",
        "canonicalForms": ["랑", "이랑"],
        "linguisticCategory": "conjunctive",
        "subCategory": "coordinative",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_comitative",
        "dualRoleNoteEs": (
            "Actúa tanto como conjunción («y») como partícula de compañía o comparación («con / a»), "
            "con el matiz más cálido y coloquial de los tres."
        ),
        "register": "casual_spoken",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "랑",
                "consonant_general": "이랑",
                "consonant_rieul": "이랑",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "랑",
                    "exampleNounKr": "커피",
                    "exampleCombinedKr": "커피랑",
                    "examplePron": "커피랑",
                    "exampleIpa": "[kʰʌ.pʰi.ɾaŋ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "café y…",
                },
                {
                    "condition": "consonant_general",
                    "form": "이랑",
                    "exampleNounKr": "밥",
                    "exampleCombinedKr": "밥이랑",
                    "examplePron": "바비랑",
                    "exampleIpa": "[pa.bi.ɾaŋ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "arroz y…",
                    "noteEs": "La consonante final se enlaza con 이: 밥이랑 [바비랑].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "이랑",
                    "exampleNounKr": "연필",
                    "exampleCombinedKr": "연필이랑",
                    "examplePron": "연피리랑",
                    "exampleIpa": "[jʌn.pʰi.ɾi.ɾaŋ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "lápiz y…",
                    "noteEs": "Con ㄹ también se usa 이랑 (nunca *연필랑).",
                },
            ],
            "phonologicalRationaleEs": (
                "Tras vocal se añade directamente 랑; tras cualquier consonante final (incluida ㄹ) "
                "se inserta la vocal 이 para permitir el enlace silábico fluido."
            ),
        },
        "labelEs": "Partícula de unión y compañía (coloquial)",
        "spanishEquivalents": ["y", "con"],
        "coreRuleEs": (
            "(이)랑 es la opción más cercana y frecuente en diálogos diarios con amigos y familia "
            "para unir sustantivos («y») o expresar compañía («con»)."
        ),
        "functionsEs": [
            "Unir sustantivos en conversaciones cercanas (빵이랑 우유를 먹어요).",
            "Expresar compañía de forma cálida y natural (엄마랑 시장에 갔어요).",
            "En diálogo espontáneo puede repetirse tras el último sustantivo (사과랑 바나나랑 샀어요).",
        ],
        "tipEs": (
            "En charlas con amigos o familia escucharás (이)랑 muchísimo más que 와/과. "
            "Solo evita usarlo en informes formales o discursos académicos."
        ),
        "trapEs": (
            "No dejes que la regla de (으)로 te confunda: con ㄹ final siempre es 이랑 "
            "(연필이랑, 서울이랑), nunca *연필랑."
        ),
        "examples": [
            {
                "kr": "아침에 빵이랑 우유를 먹어요.",
                "pron": "아치메 빵이랑 우유를 머거요",
                "phoneticChange": True,
                "es": "Por la mañana como pan y tomo leche.",
                "highlightedChunkKr": "빵이랑",
                "phonologicalRules": ["velar_nasal_retention", "resyllabification"],
            },
            {
                "kr": "주말에 엄마랑 시장에 갔어요.",
                "pron": "주마레 엄마랑 시장에 가써요",
                "phoneticChange": True,
                "es": "El fin de semana fui al mercado con mi mamá.",
                "highlightedChunkKr": "엄마랑",
                "phonologicalRules": ["resyllabification", "velar_nasal_retention"],
            },
            {
                "kr": "책상 위에 연필이랑 지우개가 있어요.",
                "pron": "책쌍 위에 연피리랑 지우개가 이써요",
                "phoneticChange": True,
                "es": "Encima del escritorio hay un lápiz y un borrador.",
                "highlightedChunkKr": "연필이랑",
                "phonologicalRules": ["tensification", "resyllabification"],
            },
        ],
    },
    # --- M7 ---
    {
        "id": "p-ege-hante",
        "moduleId": "M7",
        "moduleNum": 7,
        "orderInModule": 1,
        "level": "A1",
        "displayForm": "에게/한테",
        "canonicalForms": ["에게", "한테"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_dative",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "animate_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "에게",
                "consonant_general": "에게",
                "consonant_rieul": "에게",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "에게",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구에게",
                    "examplePron": "친구에게",
                    "exampleIpa": "[tɕʰin.ɡu.e.ɡe]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "a un amigo (en habla coloquial: 친구한테)",
                },
                {
                    "condition": "consonant_general",
                    "form": "에게",
                    "exampleNounKr": "사람",
                    "exampleCombinedKr": "사람에게",
                    "examplePron": "사라메게",
                    "exampleIpa": "[sa.ɾa.me.ɡe]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "a una persona (en habla coloquial: 사람한테)",
                    "noteEs": "Con 한테 tras consonante oclusiva ocurre aspiración (동생한테 sin cambio; 가족한테 [가조칸테]).",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "에게",
                    "exampleNounKr": "딸",
                    "exampleCombinedKr": "딸에게",
                    "examplePron": "따레게",
                    "exampleIpa": "[t͈a.ɾe.ɡe]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "a la hija (en habla coloquial: 딸한테)",
                },
            ],
            "phonologicalRationaleEs": (
                "Tanto 에게 (estándar/escrito) como 한테 (habla coloquial) son invariables respecto "
                "a la consonante final; 에게 enlaza la consonante anterior al empezar por vocal."
            ),
        },
        "labelEs": "Partícula de destinatario animado («a / para alguien»)",
        "spanishEquivalents": ["a (persona/animal)", "para (persona/animal)"],
        "coreRuleEs": (
            "에게 (estándar) y 한테 (coloquial) marcan a la persona o al animal que recibe una acción, "
            "un objeto, un mensaje o una llamada. Nunca se usan con lugares ni con cosas inanimadas."
        ),
        "functionsEs": [
            "Indicar el destinatario humano o animal con 주다, 보내다, 말하다, 전화하다, 묻다, 가르치다.",
            "Usar 에게 en textos y conversación neutra, y 한테 en diálogos cercanos con iguales o menores.",
            "En el habla cotidiana, 에게/한테 también se oyen con 받다/듣다/배우다 como versión corta de 에게서/한테서.",
        ],
        "predicateGovNotesEs": [
            "Con lugares, instituciones o plantas (회사, 학교, 병원, 꽃) usa siempre 에, nunca 에게/한테.",
            "Con personas mayores o superiores evita 한테 y usa el honorífico 께.",
        ],
        "tipEs": (
            "Hazte una sola pregunta: ¿el destinatario respira y se mueve? Si es persona o animal, "
            "usa 에게/한테 (o 께 si es mayor); si es un sitio, una empresa o una planta, usa 에."
        ),
        "trapEs": (
            "Cuidado con dos confusiones: *친구 집에게 가요 (el último sustantivo es 집, un lugar → 친구 집에) "
            "y *엄마에게 사랑해요 (사랑하다 pide objeto directo → 엄마를 사랑해요)."
        ),
        "examples": [
            {
                "kr": "생일에 친구에게 선물을 줘요.",
                "pron": "생이레 친구에게 선무를 줘요",
                "phoneticChange": True,
                "es": "En su cumpleaños le doy un regalo a mi amigo.",
                "highlightedChunkKr": "친구에게",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "동생한테 한국어 책을 줬어요.",
                "pron": "동생한테 한구거 채글 줘써요",
                "phoneticChange": True,
                "es": "Le di un libro de coreano a mi hermano menor.",
                "highlightedChunkKr": "동생한테",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "매일 아침 고양이에게 물을 줘요.",
                "pron": "매일 아침 고양이에게 무를 줘요",
                "phoneticChange": True,
                "es": "Todas las mañanas le doy agua al gato.",
                "highlightedChunkKr": "고양이에게",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "어제 친구한테 전화했어요.",
                "pron": "어제 친구한테 전화해써요",
                "phoneticChange": True,
                "es": "Ayer llamé por teléfono a mi amigo.",
                "highlightedChunkKr": "친구한테",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-kke",
        "moduleId": "M7",
        "moduleNum": 7,
        "orderInModule": 2,
        "level": "A2",
        "displayForm": "께",
        "canonicalForms": ["께"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_dative_honorific",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_source_animate",
        "dualRoleNoteEs": (
            "께 funciona tanto como destinatario honorífico («a/para una persona respetada» con 드리다/여쭙다) "
            "como origen honorífico («de una persona respetada» con 받다/듣다/배우다)."
        ),
        "register": "honorific",
        "animacy": "animate_honorific_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "께",
                "consonant_general": "께",
                "consonant_rieul": "께",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "께",
                    "exampleNounKr": "할머니",
                    "exampleCombinedKr": "할머니께",
                    "examplePron": "할머니께",
                    "exampleIpa": "[hal.mʌ.ni.k͈e]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "a / de la abuela (con respeto)",
                },
                {
                    "condition": "consonant_general",
                    "form": "께",
                    "exampleNounKr": "선생님",
                    "exampleCombinedKr": "선생님께",
                    "examplePron": "선생님께",
                    "exampleIpa": "[sʌn.sɛŋ.nim.k͈e]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "al / del profesor (con respeto)",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "께",
                    "exampleNounKr": "선생님들",
                    "exampleCombinedKr": "선생님들께",
                    "examplePron": "선생님들께",
                    "exampleIpa": "[sʌn.sɛŋ.nim.dɯl.k͈e]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "a / de los profesores (con respeto)",
                },
            ],
            "phonologicalRationaleEs": (
                "께 es invariable y se une directamente al sustantivo honorífico sin cambiar "
                "por la consonante final."
            ),
        },
        "labelEs": "Partícula de destinatario y origen honorífico",
        "spanishEquivalents": ["a / para (con respeto)", "de (persona respetada)"],
        "coreRuleEs": (
            "께 es la forma honorífica que reemplaza a 에게/한테 (y también a 에게서/한테서) cuando "
            "das, preguntas, llamas o recibes algo de una persona mayor, tus padres o un profesor."
        ),
        "functionsEs": [
            "Marcar el destinatario respetado junto a verbos humildes: 드리다, 여쭙다, 말씀드리다, 보내드리다.",
            "Marcar la fuente respetada con 받다, 듣다, 배우다 (선생님께 선물을 받았어요).",
        ],
        "predicateGovNotesEs": [
            "Cuando das o preguntas a alguien con 께, usa 드리다 (en vez de 주다) y 여쭙다 (en vez de 묻다).",
            "Nunca uses 께서 para expresar «recibí de»: 께서 es solo para el sujeto honorífico.",
        ],
        "tipEs": (
            "Grábate esta pareja fija: 께 + 드리다 (dar con respeto) y 께 + 받다 (recibir de una persona respetada)."
        ),
        "trapEs": (
            "Nunca digas *할아버지한테 드렸어요 (한테 es demasiado informal para mayores) ni "
            "*선생님께서 선물을 받았어요 si quien recibió el regalo fuiste tú (ahí es 선생님께)."
        ),
        "examples": [
            {
                "kr": "할머니께 자주 전화를 드려요.",
                "pron": "할머니께 자주 전화를 드려요",
                "phoneticChange": False,
                "es": "Llamo con frecuencia a mi abuela.",
                "highlightedChunkKr": "할머니께",
                "phonologicalRules": ["none"],
            },
            {
                "kr": "선생님께 모르는 단어를 여쭤봤어요.",
                "pron": "선생님께 모르는 다너를 여쭤봐써요",
                "phoneticChange": True,
                "es": "Le pregunté al profesor las palabras que no sabía.",
                "highlightedChunkKr": "선생님께",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "어제 선생님께 선물을 받았어요.",
                "pron": "어제 선생님께 선무를 바다써요",
                "phoneticChange": True,
                "es": "Ayer recibí un regalo del profesor.",
                "highlightedChunkKr": "선생님께",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "Aquí tú eres el sujeto y el profesor es el origen: por eso se usa 께, no 께서.",
            },
        ],
    },
    {
        "id": "p-egeseo-hanteseo",
        "moduleId": "M7",
        "moduleNum": 7,
        "orderInModule": 3,
        "level": "A2",
        "displayForm": "에게서/한테서",
        "canonicalForms": ["에게서", "한테서"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_source_animate",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "animate_only",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "에게서",
                "consonant_general": "에게서",
                "consonant_rieul": "에게서",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "에게서",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구에게서",
                    "examplePron": "친구에게서",
                    "exampleIpa": "[tɕʰin.ɡu.e.ɡe.sʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "de un amigo (en habla coloquial: 친구한테서)",
                },
                {
                    "condition": "consonant_general",
                    "form": "에게서",
                    "exampleNounKr": "사람",
                    "exampleCombinedKr": "사람에게서",
                    "examplePron": "사라메게서",
                    "exampleIpa": "[sa.ɾa.me.ɡe.sʌ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "de una persona (en habla coloquial: 사람한테서)",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "에게서",
                    "exampleNounKr": "아들",
                    "exampleCombinedKr": "아들에게서",
                    "examplePron": "아드레게서",
                    "exampleIpa": "[a.dɯ.ɾe.ɡe.sʌ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "del hijo (en habla coloquial: 아들한테서)",
                },
            ],
            "phonologicalRationaleEs": (
                "Se forman añadiendo 서 a 에게 y 한테; ambas son invariables y 에게서 enlaza "
                "la consonante final del sustantivo anterior."
            ),
        },
        "labelEs": "Partícula de origen animado («de alguien»)",
        "spanishEquivalents": ["de (una persona)", "por parte de"],
        "coreRuleEs": (
            "에게서 (estándar) y 한테서 (coloquial) indican la persona de quien recibes, oyes, "
            "aprendes o pides prestado algo. Son el equivalente animado del origen 에서."
        ),
        "functionsEs": [
            "Indicar de quién recibes un objeto, carta o noticia (받다, 오다, 듣다).",
            "Señalar de quién aprendes o tomas algo prestado (배우다, 빌리다).",
        ],
        "predicateGovNotesEs": [
            "En conversación natural suele acortarse a 에게/한테 ante 받다, 듣다 o 배우다 (친구한테 들었어요).",
            "Si el origen es un lugar o institución (banco, país, empresa), usa 에서, no 에게서.",
        ],
        "tipEs": (
            "Fíjate en la simetría perfecta: lugar → 에 (hacia) / 에서 (desde); "
            "persona → 에게·한테 (hacia) / 에게서·한테서 (desde)."
        ),
        "trapEs": (
            "No uses 에서 con personas (*친구에서 편지를 받았어요 → 친구에게서 편지를 받았어요)."
        ),
        "examples": [
            {
                "kr": "오랜만에 친구에게서 편지를 받았어요.",
                "pron": "오랜마네 친구에게서 편지를 바다써요",
                "phoneticChange": True,
                "es": "Después de mucho tiempo recibí una carta de mi amigo.",
                "highlightedChunkKr": "친구에게서",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "그 소식을 언니한테서 들었어요.",
                "pron": "그 소시글 언니한테서 드러써요",
                "phoneticChange": True,
                "es": "Escuché esa noticia de mi hermana mayor.",
                "highlightedChunkKr": "언니한테서",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 한국 친구에게서 요리를 배웠어요.",
                "pron": "저는 한국 친구에게서 요리를 배워써요",
                "phoneticChange": True,
                "es": "Aprendí a cocinar de un amigo coreano.",
                "highlightedChunkKr": "친구에게서",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    # --- M8 ---
    {
        "id": "p-buteo",
        "moduleId": "M8",
        "moduleNum": 8,
        "orderInModule": 1,
        "level": "A1-A2",
        "displayForm": "부터",
        "canonicalForms": ["부터"],
        "linguisticCategory": "auxiliary",
        "subCategory": "boundary_start",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_source",
        "dualRoleNoteEs": (
            "Aunque funcionalmente marca el punto de inicio temporal o secuencial, gramaticalmente "
            "es una partícula auxiliar: puede apilarse tras 에서 (집에서부터), unirse a adverbios "
            "(일찍부터) y reemplazar al sujeto u objeto (너부터 해)."
        ),
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "부터",
                "consonant_general": "부터",
                "consonant_rieul": "부터",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "부터",
                    "exampleNounKr": "어제",
                    "exampleCombinedKr": "어제부터",
                    "examplePron": "어제부터",
                    "exampleIpa": "[ʌ.dʑe.bu.tʰʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "desde ayer",
                },
                {
                    "condition": "consonant_general",
                    "form": "부터",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책부터",
                    "examplePron": "책뿌터",
                    "exampleIpa": "[tɕʰɛk̚.p͈u.tʰʌ]",
                    "phoneticChange": True,
                    "phonologicalRules": ["tensification"],
                    "exampleEs": "empezando por el libro",
                    "noteEs": "Tras consonantes oclusivas (ㄱ, ㄷ, ㅂ), 부 se tensa a [뿌]: 책부터 [책뿌터].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "부터",
                    "exampleNounKr": "오늘",
                    "exampleCombinedKr": "오늘부터",
                    "examplePron": "오늘부터",
                    "exampleIpa": "[o.nɯl.bu.tʰʌ]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "a partir de hoy",
                    "noteEs": "Aunque 오늘 no acepta 에, sí se combina perfectamente con 부터.",
                },
            ],
            "phonologicalRationaleEs": (
                "부터 es invariable en escritura, y su ㅂ inicial se tensa a [ㅃ] detrás de "
                "consonantes oclusivas (책부터 [책뿌터], 집부터 [집뿌터])."
            ),
        },
        "labelEs": "Partícula de inicio («desde / a partir de»)",
        "spanishEquivalents": ["desde", "a partir de", "empezando por"],
        "coreRuleEs": (
            "부터 indica el punto de arranque en el tiempo, en un orden o en una lista. "
            "Se empareja con 까지 para formar rangos temporales (월요일부터 금요일까지) y puede usarse sola."
        ),
        "functionsEs": [
            "Marcar el inicio de un periodo de tiempo (아홉 시부터, 오늘부터, 월요일부터).",
            "Señalar el primer elemento de una secuencia u orden de turno (저부터 할게요, 1쪽부터 읽으세요).",
            "Reforzar un punto de partida espacial apilándose detrás de 에서 (집에서부터 걸어왔어요).",
        ],
        "tipEs": (
            "Recuerda esta división sencilla: horas, días y turnos arrancan con 부터; "
            "distancias entre lugares en el mapa arrancan con 에서."
        ),
        "trapEs": (
            "Nunca uses 에서 para indicar el inicio de un horario (*9시에서 6시까지 → 9시부터 6시까지)."
        ),
        "examples": [
            {
                "kr": "월요일부터 금요일까지 한국어를 공부해요.",
                "pron": "워료일부터 그묘일까지 한구거를 공부해요",
                "phoneticChange": True,
                "es": "Estudio coreano de lunes a viernes.",
                "highlightedChunkKr": "월요일부터",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "오늘부터 매일 운동해요.",
                "pron": "오늘부터 매일 운동해요",
                "phoneticChange": False,
                "es": "A partir de hoy hago ejercicio todos los días.",
                "highlightedChunkKr": "오늘부터",
                "phonologicalRules": ["none"],
            },
            {
                "kr": "시간이 없으니까 저부터 발표할게요.",
                "pron": "시가니 업쓰니까 저부터 발표할께요",
                "phoneticChange": True,
                "es": "Como no hay tiempo, empezaré yo a presentar.",
                "highlightedChunkKr": "저부터",
                "phonologicalRules": ["resyllabification", "double_coda_resyllabification", "tensification"],
            },
            {
                "kr": "집에서부터 학교까지 걸어왔어요.",
                "pron": "지베서부터 학꾜까지 거러와써요",
                "phoneticChange": True,
                "es": "Vine caminando desde mi propia casa hasta la escuela.",
                "highlightedChunkKr": "집에서부터",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
        ],
    },
    {
        "id": "p-kkaji",
        "moduleId": "M8",
        "moduleNum": 8,
        "orderInModule": 2,
        "level": "A1-A2",
        "displayForm": "까지",
        "canonicalForms": ["까지"],
        "linguisticCategory": "auxiliary",
        "subCategory": "boundary_end",
        "secondaryCategory": "case_marker",
        "secondarySubCategory": "adverbial_goal",
        "dualRoleNoteEs": (
            "Es una partícula auxiliar que marca el límite final en tiempo o espacio («hasta») "
            "y además expresa inclusión extrema («incluso / ¡hasta tú!»), pudiendo apilarse tras 에 "
            "(학교에까지) o llevar 도/만 detrás (저녁까지만)."
        ),
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "까지",
                "consonant_general": "까지",
                "consonant_rieul": "까지",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "까지",
                    "exampleNounKr": "여기",
                    "exampleCombinedKr": "여기까지",
                    "examplePron": "여기까지",
                    "exampleIpa": "[jʌ.ɡi.k͈a.dʑi]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "hasta aquí",
                },
                {
                    "condition": "consonant_general",
                    "form": "까지",
                    "exampleNounKr": "집",
                    "exampleCombinedKr": "집까지",
                    "examplePron": "집까지",
                    "exampleIpa": "[tɕip̚.k͈a.dʑi]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "hasta casa",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "까지",
                    "exampleNounKr": "내일",
                    "exampleCombinedKr": "내일까지",
                    "examplePron": "내일까지",
                    "exampleIpa": "[nɛ.il.k͈a.dʑi]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "hasta mañana",
                },
            ],
            "phonologicalRationaleEs": (
                "까지 empieza por consonante tensa ㄲ y permanece completamente invariable "
                "con vocales y con cualquier consonante final."
            ),
        },
        "labelEs": "Partícula de límite final e inclusión extrema («hasta / incluso»)",
        "spanishEquivalents": ["hasta", "a más tardar", "incluso"],
        "coreRuleEs": (
            "까지 cierra un rango de tiempo, espacio o lista («hasta»), fija fechas límite y, "
            "en contextos enfáticos, añade un caso inesperado equivalente a «incluso»."
        ),
        "functionsEs": [
            "Cerrar trayectos espaciales junto a 에서 (집에서 학교까지).",
            "Cerrar rangos temporales junto a 부터 o marcar plazos límite (금요일까지 숙제를 내세요).",
            "Expresar inclusión extrema o sorpresa (일요일까지 일해요, 너까지 왜 그래?).",
            "Combinarse con 만 o 도 al final (저녁까지만, 여기까지도).",
        ],
        "tipEs": (
            "Igual que «hasta» en español sirve para decir «hasta el viernes» y «¡hasta tú llegaste tarde!», "
            "까지 cubre exactamente esos dos matices en coreano."
        ),
        "trapEs": (
            "Si apilas 에 y 까지, el orden es siempre 에 + 까지 (학교에까지), nunca *학교까지에."
        ),
        "examples": [
            {
                "kr": "집에서 학교까지 이십 분 걸려요.",
                "pron": "지베서 학꾜까지 이십 뿐 걸려요",
                "phoneticChange": True,
                "es": "Desde mi casa hasta la escuela se tarda veinte minutos.",
                "highlightedChunkKr": "학교까지",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "금요일까지 숙제를 내세요.",
                "pron": "그묘일까지 숙쩨를 내세요",
                "phoneticChange": True,
                "es": "Entrega la tarea a más tardar el viernes.",
                "highlightedChunkKr": "금요일까지",
                "phonologicalRules": ["resyllabification", "tensification"],
            },
            {
                "kr": "민수는 일요일까지 회사에서 일해요.",
                "pron": "민수는 이료일까지 회사에서 일해요",
                "phoneticChange": True,
                "es": "Minsu trabaja en la empresa incluso los domingos.",
                "highlightedChunkKr": "일요일까지",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "오늘 저녁까지만 여기에 있어요.",
                "pron": "오늘 저녁까지만 여기에 이써요",
                "phoneticChange": True,
                "es": "Estoy aquí solo hasta hoy por la tarde.",
                "highlightedChunkKr": "저녁까지만",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    # --- M9 ---
    {
        "id": "p-ui",
        "moduleId": "M9",
        "moduleNum": 9,
        "orderInModule": 1,
        "level": "A1-A2",
        "displayForm": "의",
        "canonicalForms": ["의"],
        "linguisticCategory": "case_marker",
        "subCategory": "genitive",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "의",
                "consonant_general": "의",
                "consonant_rieul": "의",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "의",
                    "exampleNounKr": "친구",
                    "exampleCombinedKr": "친구의",
                    "examplePron": "친구의 / 친구에",
                    "exampleIpa": "[tɕʰin.ɡu.ɰi / tɕʰin.ɡu.e]",
                    "phoneticChange": True,
                    "phonologicalRules": ["ui_to_e"],
                    "exampleEs": "del amigo / de la amiga",
                    "noteEs": "La pronunciación [친구에] es norma oficial permitida y la más usada al hablar.",
                },
                {
                    "condition": "consonant_general",
                    "form": "의",
                    "exampleNounKr": "한국",
                    "exampleCombinedKr": "한국의",
                    "examplePron": "한구긔 / 한구게",
                    "exampleIpa": "[han.ɡu.ɡɰi / han.ɡu.ɡe]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification", "ui_to_e"],
                    "exampleEs": "de Corea",
                    "noteEs": "En conversación natural suena casi siempre [한구게].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "의",
                    "exampleNounKr": "서울",
                    "exampleCombinedKr": "서울의",
                    "examplePron": "서우릐 / 서우레",
                    "exampleIpa": "[sʌ.u.ɾɰi / sʌ.u.ɾe]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification", "ui_to_e"],
                    "exampleEs": "de Seúl",
                },
            ],
            "pronounSuppletions": [
                {
                    "basePronounKr": "저",
                    "particleForm": "의",
                    "resultKr": "제",
                    "forbiddenKr": "저의 (solo en estilo muy formal)",
                    "pron": "제",
                    "noteEs": "Contracción estándar en habla cortés: 제 이름, 제 가방.",
                },
                {
                    "basePronounKr": "나",
                    "particleForm": "의",
                    "resultKr": "내",
                    "forbiddenKr": "나의 (solo en estilo literario)",
                    "pron": "내",
                    "noteEs": "Contracción estándar en habla informal: 내 책, 내 방.",
                },
                {
                    "basePronounKr": "너",
                    "particleForm": "의",
                    "resultKr": "네",
                    "forbiddenKr": "너의 (poco natural en diálogo)",
                    "pron": "네",
                    "colloquialPron": "니",
                    "noteEs": "Se escribe 네 (네 이름), pero al hablar suele sonar [니] para no confundirlo con 내.",
                },
            ],
            "phonologicalRationaleEs": (
                "La norma oficial de pronunciación coreana autoriza pronunciar la partícula 의 como [에]. "
                "Este privilegio es exclusivo de la partícula 의: en 의사 («médico») siempre suena [의사]."
            ),
        },
        "labelEs": "Partícula posesiva y de pertenencia («de»)",
        "spanishEquivalents": ["de (posesión/pertenencia)"],
        "coreRuleEs": (
            "의 conecta dos sustantivos invirtiendo el orden del español: el poseedor va primero y "
            "lo poseído va después (친구의 책 = «el libro del amigo»). En el habla diaria suele "
            "contraerse (제/내/네) o directamente omitirse."
        ),
        "functionsEs": [
            "Indicar posesión o pertenencia en orden [poseedor + 의 + poseído] (친구의 책, 한국의 문화).",
            "Contraerse con pronombres personales: 저의→제, 나의→내, 너의→네.",
            "Omitirse con total naturalidad en frases cotidianas (친구 집, 한국 음식, 엄마 전화번호).",
        ],
        "predicateGovNotesEs": [
            "No confundas 제 en 제 책 (contracción posesiva 저의→제) con 제가 en 제가 가요 (sujeto 저+가).",
            "Para tu familia, tu casa, tu escuela o tu país usa 우리 sin 의 (우리 엄마, 우리 집, 우리나라).",
        ],
        "tipEs": (
            "No traduzcas cada «de» del español poniendo 의 en todas partes. Al hablar, omitirlo "
            "(친구 집) y usar 우리 para tu familia o casa te hará sonar diez veces más natural."
        ),
        "trapEs": (
            "Evita el calco literal *나의 엄마의 집이에요: en coreano natural se dice 우리 엄마 집이에요. "
            "Y recuerda no pronunciar [에] en palabras que empiezan por 의 como 의사 [의사]."
        ),
        "examples": [
            {
                "kr": "한국의 전통 음식은 아주 맛있어요.",
                "pron": "한구게 전통 음시근 아주 마시써요",
                "phoneticChange": True,
                "es": "La comida tradicional de Corea es muy deliciosa.",
                "highlightedChunkKr": "한국의",
                "phonologicalRules": ["resyllabification", "ui_to_e"],
            },
            {
                "kr": "이것은 제 한국어 책이에요.",
                "pron": "이거슨 제 한구거 채기에요",
                "phoneticChange": True,
                "es": "Este es mi libro de coreano.",
                "highlightedChunkKr": "제",
                "phonologicalRules": ["genitive_contraction", "resyllabification"],
            },
            {
                "kr": "주말에 친구 집에서 영화를 봤어요.",
                "pron": "주마레 친구 지베서 영화를 봐써요",
                "phoneticChange": True,
                "es": "El fin de semana vi una película en casa de mi amigo.",
                "highlightedChunkKr": "친구 집에서",
                "phonologicalRules": ["resyllabification"],
                "literalNoteEs": "En coreano cotidiano se omite 의 (친구 집 en lugar de 친구의 집).",
            },
            {
                "kr": "우리 엄마는 요리를 정말 잘해요.",
                "pron": "우리 엄마는 요리를 정말 잘해요",
                "phoneticChange": False,
                "es": "Mi mamá cocina realmente bien.",
                "highlightedChunkKr": "우리 엄마는",
                "phonologicalRules": ["none"],
                "literalNoteEs": "Para la familia propia se usa 우리 («nuestro») sin 의 en lugar de 나의.",
            },
        ],
    },
    # --- M10 ---
    {
        "id": "p-boda",
        "moduleId": "M10",
        "moduleNum": 10,
        "orderInModule": 1,
        "level": "A2",
        "displayForm": "보다",
        "canonicalForms": ["보다"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_comparative",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "보다",
                "consonant_general": "보다",
                "consonant_rieul": "보다",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "보다",
                    "exampleNounKr": "사과",
                    "exampleCombinedKr": "사과보다",
                    "examplePron": "사과보다",
                    "exampleIpa": "[sa.ɡwa.bo.da]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "que la manzana",
                },
                {
                    "condition": "consonant_general",
                    "form": "보다",
                    "exampleNounKr": "밥",
                    "exampleCombinedKr": "밥보다",
                    "examplePron": "밥뽀다",
                    "exampleIpa": "[pap̚.p͈o.da]",
                    "phoneticChange": True,
                    "phonologicalRules": ["tensification"],
                    "exampleEs": "que el arroz",
                    "noteEs": "Tras consonantes oclusivas (ㄱ, ㄷ, ㅂ), 보 se tensa a [뽀]: 밥보다 [밥뽀다].",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "보다",
                    "exampleNounKr": "겨울",
                    "exampleCombinedKr": "겨울보다",
                    "examplePron": "겨울보다",
                    "exampleIpa": "[kjʌ.ul.bo.da]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "que el invierno",
                },
            ],
            "phonologicalRationaleEs": (
                "보다 mantiene siempre la misma escritura y su ㅂ inicial se tensa a [ㅃ] detrás "
                "de consonantes oclusivas (밥보다 [밥뽀다], 책보다 [책뽀다])."
            ),
        },
        "labelEs": "Partícula de comparación («más… que»)",
        "spanishEquivalents": ["que (en comparaciones)"],
        "coreRuleEs": (
            "보다 se pega directamente al punto de referencia (el elemento B que en español va detrás "
            "de «que»). La estructura básica es [A은/는 B보다 (더) adjetivo/verbo], donde 더 («más») es opcional."
        ),
        "functionsEs": [
            "Comparar dos elementos: 여름은 겨울보다 (더) 더워요 («El verano es más caluroso que el invierno»).",
            "Invertir el orden poniendo primero la referencia con 보다 para resaltar al ganador (겨울보다 여름이 더 좋아요).",
            "Combinarse con adverbios de grado como 더 («más»), 덜 («menos») o 훨씬 («mucho más»).",
        ],
        "tipEs": (
            "Traducción mental infalible: lee «X보다» siempre como «en comparación con X / que X». "
            "El elemento que gana la comparación es el que lleva 은/는, 이/가 o 을/를, nunca el que lleva 보다."
        ),
        "trapEs": (
            "Si cambias de sitio 보다, inviertes el significado: 서울은 부산보다 더 커요 (Seúl > Busán) "
            "significa exactamente lo contrario de 부산은 서울보다 더 커요 (Busán > Seúl)."
        ),
        "examples": [
            {
                "kr": "여름은 겨울보다 더 더워요.",
                "pron": "여르믄 겨울보다 더 더워요",
                "phoneticChange": True,
                "es": "El verano es más caluroso que el invierno.",
                "highlightedChunkKr": "겨울보다",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "저는 밥보다 빵을 더 좋아해요.",
                "pron": "저는 밥뽀다 빵을 더 조아해요",
                "phoneticChange": True,
                "es": "Me gusta más el pan que el arroz.",
                "highlightedChunkKr": "밥보다",
                "phonologicalRules": ["tensification"],
            },
            {
                "kr": "버스보다 지하철이 훨씬 빨라요.",
                "pron": "버스보다 지하처리 훨씬 빨라요",
                "phoneticChange": True,
                "es": "El metro es mucho más rápido que el autobús.",
                "highlightedChunkKr": "버스보다",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-ina",
        "moduleId": "M10",
        "moduleNum": 10,
        "orderInModule": 2,
        "level": "A2",
        "displayForm": "(이)나",
        "canonicalForms": ["나", "이나"],
        "linguisticCategory": "auxiliary",
        "subCategory": "disjunctive_approx",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": True,
        "canStackAfterAdverbial": True,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "binary_coda",
            "formsByCondition": {
                "none": "나",
                "consonant_general": "이나",
                "consonant_rieul": "이나",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "나",
                    "exampleNounKr": "커피",
                    "exampleCombinedKr": "커피나",
                    "examplePron": "커피나",
                    "exampleIpa": "[kʰʌ.pʰi.na]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "café o…",
                },
                {
                    "condition": "consonant_general",
                    "form": "이나",
                    "exampleNounKr": "책",
                    "exampleCombinedKr": "책이나",
                    "examplePron": "채기나",
                    "exampleIpa": "[tɕʰɛ.ɡi.na]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "un libro o…",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "이나",
                    "exampleNounKr": "과일",
                    "exampleCombinedKr": "과일이나",
                    "examplePron": "과이리나",
                    "exampleIpa": "[kwa.i.ɾi.na]",
                    "phoneticChange": True,
                    "phonologicalRules": ["resyllabification"],
                    "exampleEs": "fruta o…",
                    "noteEs": "Con ㄹ se usa 이나, nunca 나 (*과일나 es incorrecto).",
                },
            ],
            "phonologicalRationaleEs": (
                "Tras vocal se añade 나; tras cualquier consonante final (incluida ㄹ) se antepone "
                "la vocal 이 para enlazar con fluidez (책이나 [채기나], 시간이나 [시가니나])."
            ),
        },
        "labelEs": "Partícula de elección, sorpresa cuantitativa y sugerencia",
        "spanishEquivalents": ["o (entre sustantivos)", "¡nada menos que!", "qué tal…"],
        "coreRuleEs": (
            "(이)나 conecta dos sustantivos como alternativa («o»), expresa asombro ante una cantidad "
            "mayor de lo esperado («¡nada menos que!») o propone una opción ligera cuando no hay plan fijo."
        ),
        "functionsEs": [
            "Elegir entre sustantivos (커피나 차를 마셔요).",
            "Enfatizar una cantidad sorprendentemente alta detrás de números y contadores (두 시간이나 기다렸어요).",
            "Hacer una sugerencia relajada o de segunda opción (영화나 볼까요? — evitar con superiores).",
            "Formar indefinidos universales con interrogativos: 누구나 («cualquiera»), 언제나 («siempre»), 어디나 («en cualquier lugar»).",
        ],
        "predicateGovNotesEs": [
            "Solo se adjunta a sustantivos y expresiones nominales; nunca conecta dos verbos ni dos adjetivos.",
            "En cantidades es el opuesto exacto de 만: 두 시간만 («solo dos horas») vs. 두 시간이나 («¡nada menos que dos horas!»).",
        ],
        "tipEs": (
            "Cuando veas (이)나 pegado a un número o contador (두 시간이나, 세 개나), no significa «o»: "
            "significa que al hablante le parece muchísimo («¡hasta dos horas!»)."
        ),
        "trapEs": (
            "Jamás uses (이)나 entre dos verbos (*공부하나 일해요): para unir acciones usa siempre -거나 "
            "(공부하거나 일해요)."
        ),
        "examples": [
            {
                "kr": "아침에 보통 커피나 차를 마셔요.",
                "pron": "아치메 보통 커피나 차를 마셔요",
                "phoneticChange": True,
                "es": "Por la mañana suelo tomar café o té.",
                "highlightedChunkKr": "커피나",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "친구를 두 시간이나 기다렸어요.",
                "pron": "친구를 두 시가니나 기다려써요",
                "phoneticChange": True,
                "es": "¡Esperé a mi amigo nada menos que dos horas!",
                "highlightedChunkKr": "시간이나",
                "phonologicalRules": ["resyllabification"],
            },
            {
                "kr": "심심한데 영화나 볼까요?",
                "pron": "심심한데 영화나 볼까요",
                "phoneticChange": False,
                "es": "Como estamos aburridos, ¿qué tal si vemos una película?",
                "highlightedChunkKr": "영화나",
                "phonologicalRules": ["none"],
            },
            {
                "kr": "이 음악은 누구나 좋아해요.",
                "pron": "이 으마근 누구나 조아해요",
                "phoneticChange": True,
                "es": "Esta música le gusta a cualquiera.",
                "highlightedChunkKr": "누구나",
                "phonologicalRules": ["resyllabification"],
            },
        ],
    },
    {
        "id": "p-cheoreom-gachi",
        "moduleId": "M10",
        "moduleNum": 10,
        "orderInModule": 3,
        "level": "A2",
        "displayForm": "처럼/같이",
        "canonicalForms": ["처럼", "같이"],
        "linguisticCategory": "case_marker",
        "subCategory": "adverbial_similative",
        "secondaryCategory": None,
        "secondarySubCategory": None,
        "dualRoleNoteEs": None,
        "register": "neutral",
        "animacy": "any",
        "replacesCoreCases": False,
        "canStackAfterAdverbial": False,
        "blocksDeicticTimeNouns": False,
        "allomorph": {
            "pattern": "invariant",
            "formsByCondition": {
                "none": "처럼",
                "consonant_general": "처럼",
                "consonant_rieul": "처럼",
            },
            "variants": [
                {
                    "condition": "none",
                    "form": "처럼",
                    "exampleNounKr": "천사",
                    "exampleCombinedKr": "천사처럼",
                    "examplePron": "천사처럼",
                    "exampleIpa": "[tɕʰʌn.sa.tɕʰʌ.ɾʌm]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "como un ángel (también 천사같이 [천사가치])",
                },
                {
                    "condition": "consonant_general",
                    "form": "처럼",
                    "exampleNounKr": "선생님",
                    "exampleCombinedKr": "선생님처럼",
                    "examplePron": "선생님처럼",
                    "exampleIpa": "[sʌn.sɛŋ.nim.tɕʰʌ.ɾʌm]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "como un profesor / una profesora",
                },
                {
                    "condition": "consonant_rieul",
                    "form": "처럼",
                    "exampleNounKr": "별",
                    "exampleCombinedKr": "별처럼",
                    "examplePron": "별처럼",
                    "exampleIpa": "[pjʌl.tɕʰʌ.ɾʌm]",
                    "phoneticChange": False,
                    "phonologicalRules": ["none"],
                    "exampleEs": "como una estrella (también 별같이 [별가치])",
                },
            ],
            "phonologicalRationaleEs": (
                "Tanto 처럼 como la partícula 같이 se pegan sin espacio al sustantivo y no cambian "
                "por la consonante final. En 같이 siempre ocurre palatalización: ㅌ + 이 suena [가치]."
            ),
        },
        "labelEs": "Partículas de similitud y comparación («como»)",
        "spanishEquivalents": ["como", "igual que"],
        "coreRuleEs": (
            "처럼 y 같이 (pegadas sin espacio al sustantivo) expresan parecido o comparación: "
            "«como un cantante», «frío como el hielo». 처럼 es la opción más general y versátil; "
            "같이 es muy expresiva en comparaciones sensoriales o afectivas."
        ),
        "functionsEs": [
            "Comparar la manera de actuar o parecerse a alguien o algo (가수처럼 노래를 잘해요).",
            "Crear comparaciones vívidas y sensoriales con 같이 pegado (얼음같이 차가워요, 가족같이 지내요).",
            "Distinguir la partícula pegada 같이 («como») del adverbio separado 같이 («juntos»).",
        ],
        "tipEs": (
            "Un solo espacio cambia todo el sentido: 가족같이 지내요 (pegado = «nos llevamos como familia») "
            "frente a 가족과 같이 살아요 (separado = «vivo junto con mi familia»)."
        ),
        "trapEs": (
            "Nunca escribas espacio antes de 처럼 ni antes de la partícula 같이 («como»), "
            "y pronuncia siempre 같이 como [가치] (no *[가티])."
        ),
        "examples": [
            {
                "kr": "마리아는 가수처럼 노래를 잘해요.",
                "pron": "마리아는 가수처럼 노래를 잘해요",
                "phoneticChange": False,
                "es": "María canta bien como una cantante.",
                "highlightedChunkKr": "가수처럼",
                "phonologicalRules": ["none"],
            },
            {
                "kr": "겨울에는 손이 얼음같이 차가워요.",
                "pron": "겨우레는 소니 어름가치 차가워요",
                "phoneticChange": True,
                "es": "En invierno tengo las manos frías como el hielo.",
                "highlightedChunkKr": "얼음같이",
                "phonologicalRules": ["resyllabification", "palatalization"],
                "literalNoteEs": "같이 pegado al sustantivo funciona como 처럼 («como») y suena [가치].",
            },
            {
                "kr": "우리는 가족같이 따뜻하게 지내요.",
                "pron": "우리는 가족까치 따뜨타게 지내요",
                "phoneticChange": True,
                "es": "Nos llevamos cálidamente, como una familia.",
                "highlightedChunkKr": "가족같이",
                "phonologicalRules": ["tensification", "palatalization", "aspiration"],
            },
            {
                "kr": "저는 가족과 같이 서울에 살아요.",
                "pron": "저는 가족꽈 가치 서우레 사라요",
                "phoneticChange": True,
                "es": "Vivo en Seúl junto con mi familia.",
                "highlightedChunkKr": "가족과 같이",
                "phonologicalRules": ["tensification", "palatalization", "resyllabification"],
                "literalNoteEs": "Con espacio tras 과, 같이 es el adverbio «juntos», no la partícula «como».",
            },
        ],
    },
]


# ===========================================================================
# 3. STACKING_RULES (12 StackingRule dicts)
# ===========================================================================

STACKING_RULES: list[dict] = [
    {
        "id": "sr-01-do-replaces-eun-neun",
        "moduleId": "M5",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-eun-neun",
        "targetParticleLabel": "은/는",
        "behavior": "replace_target",
        "correctOrderKr": "저도",
        "correctPron": "저도",
        "correctEs": "yo también / yo tampoco",
        "wrongExampleKr": "*저는도 / *저도는",
        "explanationEs": (
            "도 y 은/는 no pueden aparecer juntas sobre el mismo sustantivo: "
            "cuando añades 도, debes eliminar 은/는 por completo."
        ),
    },
    {
        "id": "sr-02-do-replaces-i-ga",
        "moduleId": "M5",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-i-ga",
        "targetParticleLabel": "이/가",
        "behavior": "replace_target",
        "correctOrderKr": "물도",
        "correctPron": "물도",
        "correctEs": "también el agua / ni agua",
        "wrongExampleKr": "*제가도 / *물이도",
        "explanationEs": (
            "도 reemplaza obligatoriamente a la partícula de sujeto 이/가. "
            "Por eso «yo también» es siempre 저도 (sin cambio a 제) y nunca *제가도."
        ),
    },
    {
        "id": "sr-03-do-replaces-eul-reul",
        "moduleId": "M5",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-eul-reul",
        "targetParticleLabel": "을/를",
        "behavior": "replace_target",
        "correctOrderKr": "책도",
        "correctPron": "책또",
        "correctEs": "también libros",
        "wrongExampleKr": "*책을도 / *책도을",
        "explanationEs": (
            "도 sustituye por completo a la partícula de objeto directo 을/를: "
            "di directamente 책도 읽어요 («también leo libros»)."
        ),
    },
    {
        "id": "sr-04-man-replaces-core",
        "moduleId": "M5",
        "delimiterId": "p-man",
        "delimiterLabel": "만",
        "targetParticleId": "p-eul-reul",
        "targetParticleLabel": "을/를",
        "behavior": "replace_target",
        "correctOrderKr": "물만",
        "correctPron": "물만",
        "correctEs": "solo agua",
        "wrongExampleKr": "*물을만 / *제가만",
        "explanationEs": (
            "Por defecto, 만 reemplaza a 은/는, 이/가 y 을/를. Nunca puede colocarse "
            "después de ellas (*물을만, *제가만, *저는만 son agramaticales)."
        ),
        "optionalEmphaticFormKr": "물만을 / 너만이 / 저만은",
        "optionalEmphaticNoteEs": (
            "Solo con énfasis muy marcado se admite poner 만 ANTES de 이/가, 을/를 o 은/는 "
            "(너만이 «únicamente tú», 물만을 «solamente agua», 저만은 «al menos yo»)."
        ),
    },
    {
        "id": "sr-05-do-after-e",
        "moduleId": "M5",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-e",
        "targetParticleLabel": "에",
        "behavior": "stack_after_target",
        "correctOrderKr": "학교에도",
        "correctPron": "학꾜에도",
        "correctEs": "también en / a la escuela",
        "wrongExampleKr": "*학교도에",
        "explanationEs": (
            "Con 에 no se reemplaza la partícula: se apilan en orden fijo [sustantivo + 에 + 도]. "
            "Nunca pongas 도 antes de 에."
        ),
    },
    {
        "id": "sr-06-man-after-eseo",
        "moduleId": "M5",
        "delimiterId": "p-man",
        "delimiterLabel": "만",
        "targetParticleId": "p-eseo",
        "targetParticleLabel": "에서",
        "behavior": "stack_after_target",
        "correctOrderKr": "집에서만",
        "correctPron": "지베서만",
        "correctEs": "solo en casa",
        "wrongExampleKr": "*집만에서",
        "explanationEs": (
            "Aunque en español dices «solo en casa», en coreano la partícula de lugar va primero "
            "y 만 siempre cierra el conjunto: 집 + 에서 + 만."
        ),
    },
    {
        "id": "sr-07-do-after-ege",
        "moduleId": "M7",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-ege-hante",
        "targetParticleLabel": "에게/한테",
        "behavior": "stack_after_target",
        "correctOrderKr": "친구에게도",
        "correctPron": "친구에게도",
        "correctEs": "también a un amigo",
        "wrongExampleKr": "*친구도에게",
        "explanationEs": (
            "Las partículas de destinatario animado (에게, 한테, 께) siempre preceden a 도 y 만: "
            "친구에게도, 선생님께만."
        ),
    },
    {
        "id": "sr-08-do-after-euro",
        "moduleId": "M4",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-euro",
        "targetParticleLabel": "(으)로",
        "behavior": "stack_after_target",
        "correctOrderKr": "버스로도",
        "correctPron": "버스로도",
        "correctEs": "también en autobús",
        "wrongExampleKr": "*버스도로",
        "explanationEs": (
            "(으)로 va pegada primero al medio o dirección y 도 se añade al final (버스로도, 한국어로도). "
            "Invertir el orden a *버스도로 es siempre incorrecto."
        ),
        "optionalEmphaticFormKr": "물만으로",
        "optionalEmphaticNoteEs": (
            "Con 만 existe un contraste sutil: 버스로만 («solo en autobús [y no en otro transporte]») "
            "frente a 물만으로 («con solo agua [sin añadir nada más]»)."
        ),
    },
    {
        "id": "sr-09-do-after-wa-gwa",
        "moduleId": "M6",
        "delimiterId": "p-do",
        "delimiterLabel": "도",
        "targetParticleId": "p-wa-gwa",
        "targetParticleLabel": "와/과",
        "behavior": "stack_after_target",
        "correctOrderKr": "친구와도",
        "correctPron": "친구와도",
        "correctEs": "también con un amigo",
        "wrongExampleKr": "*친구도와",
        "explanationEs": (
            "Cuando 와/과, 하고 o (이)랑 expresan compañía («con»), 도 y 만 se apilan detrás: "
            "친구와도, 친구랑만."
        ),
    },
    {
        "id": "sr-10-eun-neun-after-eseo",
        "moduleId": "M1",
        "delimiterId": "p-eun-neun",
        "delimiterLabel": "은/는",
        "targetParticleId": "p-eseo",
        "targetParticleLabel": "에서",
        "behavior": "stack_after_target",
        "correctOrderKr": "집에서는",
        "correctPron": "지베서는",
        "correctEs": "en casa (en contraste con otros sitios)",
        "wrongExampleKr": "*집은에서",
        "explanationEs": (
            "La partícula de tema/contraste 은/는 se apila detrás de 에 y 에서 (집에서는, 서울에는) "
            "para contrastar ese lugar o momento con otros."
        ),
    },
    {
        "id": "sr-11-buteo-after-eseo",
        "moduleId": "M8",
        "delimiterId": "p-buteo",
        "delimiterLabel": "부터",
        "targetParticleId": "p-eseo",
        "targetParticleLabel": "에서",
        "behavior": "stack_after_target",
        "correctOrderKr": "집에서부터",
        "correctPron": "지베서부터",
        "correctEs": "desde la mismísima casa",
        "wrongExampleKr": "*집부터에서",
        "explanationEs": (
            "Como 부터 es una partícula auxiliar, puede apilarse detrás de 에서 para enfatizar "
            "el punto de salida espacial (집에서부터 학교까지), nunca al revés."
        ),
    },
    {
        "id": "sr-12-kkaji-after-e",
        "moduleId": "M8",
        "delimiterId": "p-kkaji",
        "delimiterLabel": "까지",
        "targetParticleId": "p-e",
        "targetParticleLabel": "에",
        "behavior": "stack_after_target",
        "correctOrderKr": "학교에까지",
        "correctPron": "학꾜에까지",
        "correctEs": "hasta la escuela misma",
        "wrongExampleKr": "*학교까지에",
        "explanationEs": (
            "까지 puede apilarse detrás de 에 para enfatizar el alcance extremo (학교에까지). "
            "A su vez, 도 y 만 pueden ir detrás de 까지 (저녁까지만, 여기까지도)."
        ),
    },
]


# ===========================================================================
# 4. CONTRAST_PAIRS (16 ContrastPair dicts across M1..M10)
# ===========================================================================

CONTRAST_PAIRS: list[dict] = [
    # --- M1 (3 pairs) ---
    {
        "id": "cp-01-intro-vs-focus",
        "moduleId": "M1",
        "titleEs": "Presentación de tema vs. foco exclusivo",
        "contrastAxisEs": "Tema conocido (은/는) vs. Información nueva enfocada (이/가)",
        "left": {
            "particleLabel": "은/는",
            "kr": "저는 마리아예요.",
            "pron": "저는 마리아예요",
            "phoneticChange": False,
            "es": "Yo soy María.",
            "nuanceEs": "Te presentas de forma natural: pones a «yo» como tema y cuentas quién eres.",
        },
        "right": {
            "particleLabel": "이/가",
            "kr": "제가 마리아예요.",
            "pron": "제가 마리아예요",
            "phoneticChange": False,
            "es": "Yo soy María (la persona que buscaban).",
            "nuanceEs": "Respondes a «¿Quién es María?» señalándote con foco exclusivo («María soy yo»).",
        },
        "whyItMattersEs": (
            "Cambiar 저는 por 제가 transforma una presentación cotidiana en una identificación puntual "
            "con foco sobre la persona exacta."
        ),
        "spanishTriggerEs": "«Yo soy María» (misma frase española para dos intenciones distintas)",
    },
    {
        "id": "cp-02-contrast-vs-thetic",
        "moduleId": "M1",
        "titleEs": "Contraste implícito vs. impresión directa",
        "contrastAxisEs": "Contraste (은/는) vs. Descripción pura (이/가)",
        "left": {
            "particleLabel": "은/는",
            "kr": "한국어는 재미있어요.",
            "pron": "한구거는 재미이써요",
            "phoneticChange": True,
            "es": "El coreano sí es divertido (otras materias, quién sabe).",
            "nuanceEs": "은/는 introduce un matiz comparativo: hablas del coreano frente a otras asignaturas.",
        },
        "right": {
            "particleLabel": "이/가",
            "kr": "한국어가 재미있어요.",
            "pron": "한구거가 재미이써요",
            "phoneticChange": True,
            "es": "¡El coreano es divertido!",
            "nuanceEs": "Expresas una impresión pura y directa sin comparar el coreano con nada más.",
        },
        "whyItMattersEs": (
            "Usar 은/는 cuando solo quieres hacer un cumplido o expresar una sensación espontánea "
            "puede sonar como si estuvieras insinuando un «pero…»."
        ),
        "spanishTriggerEs": "«El coreano es divertido» sin marca explícita de contraste",
    },
    {
        "id": "cp-03-double-subject",
        "moduleId": "M1",
        "titleEs": "Oración de doble sujeto: tema general vs. foco en el animal",
        "contrastAxisEs": "Tema + atributo (은/는 + 이/가) vs. Foco en el poseedor (이/가 + 이/가)",
        "left": {
            "particleLabel": "은/는 + 이/가",
            "kr": "코끼리는 코가 길어요.",
            "pron": "코끼리는 코가 기러요",
            "phoneticChange": True,
            "es": "El elefante tiene la trompa larga.",
            "nuanceEs": "Descripción natural de una característica: «En cuanto al elefante, la trompa es larga».",
        },
        "right": {
            "particleLabel": "이/가 + 이/가",
            "kr": "코끼리가 코가 길어요.",
            "pron": "코끼리가 코가 기러요",
            "phoneticChange": True,
            "es": "Es el elefante el que tiene la trompa larga.",
            "nuanceEs": "Responde a «¿Qué animal tiene la trompa larga?», poniendo foco nuevo sobre el elefante.",
        },
        "whyItMattersEs": (
            "En español usas «tener + objeto directo», pero en coreano el rasgo físico (코) lleva 이/가 "
            "y el todo (코끼리) lleva 은/는 si describes un hecho general, o 이/가 si enfocas quién cumple el rasgo."
        ),
        "spanishTriggerEs": "«El elefante tiene la trompa larga» (verbo tener)",
    },
    # --- M2 (2 pairs) ---
    {
        "id": "cp-04-jota-vs-joahada",
        "moduleId": "M2",
        "titleEs": "Adjetivo 좋다 vs. verbo transitivo 좋아하다",
        "contrastAxisEs": "Adjetivo (이/가) vs. Verbo transitivo (을/를)",
        "left": {
            "particleLabel": "이/가 + 좋다",
            "kr": "저는 커피가 좋아요.",
            "pron": "저는 커피가 조아요",
            "phoneticChange": True,
            "es": "Me gusta el café.",
            "nuanceEs": "좋다 es adjetivo («ser bueno/agradable»): funciona igual que «gustar» en español y pide 이/가.",
        },
        "right": {
            "particleLabel": "을/를 + 좋아하다",
            "kr": "저는 커피를 좋아해요.",
            "pron": "저는 커피를 조아해요",
            "phoneticChange": True,
            "es": "Me gusta el café (yo disfruto / quiero el café).",
            "nuanceEs": "좋아하다 es verbo transitivo de acción activa y exige siempre objeto directo con 을/를.",
        },
        "whyItMattersEs": (
            "Cruzar las parejas (*커피를 좋아요 o *커피가 좋아해요) es uno de los errores más frecuentes "
            "entre hispanohablantes. Aprende cada predicado unido a su partícula."
        ),
        "spanishTriggerEs": "Verbo único «gustar» en español",
    },
    {
        "id": "cp-05-itda-iga-vs-eulreul",
        "moduleId": "M2",
        "titleEs": "La trampa de «tener»: 있다 siempre pide 이/가",
        "contrastAxisEs": "Correcto (있다 + 이/가) vs. Calco incorrecto (*있다 + 을/를)",
        "left": {
            "particleLabel": "이/가 + 있다",
            "kr": "저는 시간이 있어요.",
            "pron": "저는 시가니 이써요",
            "phoneticChange": True,
            "es": "Tengo tiempo.",
            "nuanceEs": "Literalmente «En cuanto a mí, existe tiempo»: lo que tienes es sujeto gramatical (이/가).",
        },
        "right": {
            "particleLabel": "*을/를 + 있다",
            "kr": "*저는 시간을 있어요.",
            "pron": "*저는 시가늘 이써요",
            "phoneticChange": True,
            "es": "(Incorrecto: calco literal de «tengo + objeto directo»)",
            "nuanceEs": "있다, 없다 y 필요하다 son adjetivos de existencia/estado y jamás admiten 을/를.",
            "isUngrammatical": True,
        },
        "whyItMattersEs": (
            "Desconectar «tener» de 을/를 te evita errores inmediatos en decenas de frases básicas "
            "con 시간, 돈, 친구, 약속 y 도움."
        ),
        "spanishTriggerEs": "«Tengo tiempo / No tengo dinero / Necesito ayuda»",
    },
    # --- M3 (3 pairs) ---
    {
        "id": "cp-06-static-vs-action",
        "moduleId": "M3",
        "titleEs": "Estar en un lugar vs. realizar una acción en ese lugar",
        "contrastAxisEs": "Ubicación estática (에) vs. Escenario de acción (에서)",
        "left": {
            "particleLabel": "에",
            "kr": "도서관에 있어요.",
            "pron": "도서과네 이써요",
            "phoneticChange": True,
            "es": "Estoy en la biblioteca.",
            "nuanceEs": "Solo indicas tu ubicación estática con 있다: no describes ninguna actividad en curso.",
        },
        "right": {
            "particleLabel": "에서",
            "kr": "도서관에서 공부해요.",
            "pron": "도서과네서 공부해요",
            "phoneticChange": True,
            "es": "Estudio en la biblioteca.",
            "nuanceEs": "공부해요 es una acción dinámica, así que la biblioteca pasa a ser escenario y exige 에서.",
        },
        "whyItMattersEs": (
            "En español ambas frases usan «en», pero en coreano el tipo de verbo decide automáticamente "
            "entre 에 (existencia quieta) y 에서 (acción en movimiento)."
        ),
        "spanishTriggerEs": "Preposición única «en»",
    },
    {
        "id": "cp-07-goal-vs-source",
        "moduleId": "M3",
        "titleEs": "Destino de llegada vs. punto de partida",
        "contrastAxisEs": "Destino «a» (에) vs. Origen «de / desde» (에서)",
        "left": {
            "particleLabel": "에",
            "kr": "학교에 가요.",
            "pron": "학꾜에 가요",
            "phoneticChange": True,
            "es": "Voy a la escuela.",
            "nuanceEs": "에 señala la meta final del desplazamiento hacia la escuela.",
        },
        "right": {
            "particleLabel": "에서",
            "kr": "학교에서 와요.",
            "pron": "학꾜에서 와요",
            "phoneticChange": True,
            "es": "Vengo de la escuela.",
            "nuanceEs": "에서 señala el lugar desde el que acabas de salir o regresar.",
        },
        "whyItMattersEs": (
            "Dominar 에 (meta) frente a 에서 (salida) te permite describir cualquier desplazamiento "
            "sin confundir hacia dónde vas con de dónde vienes."
        ),
        "spanishTriggerEs": "«a» (meta) frente a «de / desde» (origen)",
    },
    {
        "id": "cp-08-result-state-vs-activity",
        "moduleId": "M3",
        "titleEs": "Punto de contacto final vs. actividad en un espacio",
        "contrastAxisEs": "Postura/contacto (에) vs. Actividad física (에서)",
        "left": {
            "particleLabel": "에",
            "kr": "공원 벤치에 앉았어요.",
            "pron": "공원 벤치에 안자써요",
            "phoneticChange": True,
            "es": "Me senté en el banco del parque.",
            "nuanceEs": "Con 앉다, 눕다 y 서다, la superficie donde queda tu cuerpo en reposo lleva 에.",
        },
        "right": {
            "particleLabel": "에서",
            "kr": "공원에서 운동해요.",
            "pron": "공워네서 운동해요",
            "phoneticChange": True,
            "es": "Hago ejercicio en el parque.",
            "nuanceEs": "Hacer ejercicio es una actividad que se desarrolla dentro del parque, así que exige 에서.",
        },
        "whyItMattersEs": (
            "Muchos estudiantes ponen 에서 con 앉다 porque sentarse parece una acción, pero el coreano "
            "enfoca el punto donde tu cuerpo queda apoyado (벤치에 앉았어요)."
        ),
        "spanishTriggerEs": "«Sentarse en el banco» vs. «Hacer ejercicio en el parque»",
    },
    # --- M4 (2 pairs) ---
    {
        "id": "cp-09-e-vs-euro",
        "moduleId": "M4",
        "titleEs": "Destino exacto vs. dirección o rumbo",
        "contrastAxisEs": "Punto de llegada (에) vs. Rumbo «hacia» ((으)로)",
        "left": {
            "particleLabel": "에",
            "kr": "집에 가요.",
            "pron": "지베 가요",
            "phoneticChange": True,
            "es": "Voy a casa.",
            "nuanceEs": "Enfocas la casa como punto final al que vas a llegar.",
        },
        "right": {
            "particleLabel": "(으)로",
            "kr": "집으로 가요.",
            "pron": "지브로 가요",
            "phoneticChange": True,
            "es": "Voy rumbo a casa / hacia casa.",
            "nuanceEs": "Enfocas la dirección o el trayecto que estás tomando hacia tu casa.",
        },
        "whyItMattersEs": (
            "Entender este matiz te ayuda a distinguir «ir a» (에) de «dirigirse hacia» ((으)로), "
            "especialmente al dar o seguir indicaciones."
        ),
        "spanishTriggerEs": "«a casa» vs. «hacia casa»",
    },
    {
        "id": "cp-10-seoul-ro-vs-euro",
        "moduleId": "M4",
        "titleEs": "La regla de oro de la consonante final ㄹ",
        "contrastAxisEs": "Correcto (ㄹ + 로) vs. Error clásico (*ㄹ + 으로)",
        "left": {
            "particleLabel": "로 (tras ㄹ)",
            "kr": "서울로 가요.",
            "pron": "서울로 가요",
            "phoneticChange": False,
            "es": "Voy hacia Seúl.",
            "nuanceEs": "서울 termina en ㄹ simple, así que se comporta como vocal y toma directamente 로.",
        },
        "right": {
            "particleLabel": "*으로 (tras ㄹ)",
            "kr": "*서울으로 가요.",
            "pron": "*서우르로 가요",
            "phoneticChange": True,
            "es": "(Incorrecto: nunca añadas 으 después de una ㄹ simple)",
            "nuanceEs": "Añadir 으로 tras ㄹ simple (서울, 지하철, 연필, 길) es siempre un error gramatical.",
            "isUngrammatical": True,
        },
        "whyItMattersEs": (
            "Las palabras cotidianas terminadas en ㄹ (서울, 지하철, 연필, 물, 길, 교실, 호텔) "
            "aparecen constantemente en exámenes TOPIK I y en la vida diaria."
        ),
        "spanishTriggerEs": "Aplicar mecánicamente «consonante = 으로» sin revisar si es ㄹ",
    },
    # --- M5 (2 pairs) ---
    {
        "id": "cp-11-jeodo-vs-jeoman",
        "moduleId": "M5",
        "titleEs": "Incluirte en el grupo vs. quedarte como único",
        "contrastAxisEs": "Inclusión (도) vs. Exclusividad (만)",
        "left": {
            "particleLabel": "도",
            "kr": "저도 한국어를 배워요.",
            "pron": "저도 한구거를 배워요",
            "phoneticChange": True,
            "es": "Yo también aprendo coreano.",
            "nuanceEs": "Te sumas a otras personas que ya aprenden coreano; 도 reemplaza a 는.",
        },
        "right": {
            "particleLabel": "만",
            "kr": "저만 한국어를 배워요.",
            "pron": "저만 한구거를 배워요",
            "phoneticChange": True,
            "es": "Solo yo aprendo coreano.",
            "nuanceEs": "Excluyes al resto del grupo (nadie más lo aprende); 만 reemplaza a 는/가.",
        },
        "whyItMattersEs": (
            "Un solo carácter cambia completamente la escena social: de sumarte al grupo (도) "
            "a quedar como la única excepción (만)."
        ),
        "spanishTriggerEs": "«yo también» vs. «solo yo»",
    },
    {
        "id": "cp-12-keopido-vs-keopiman",
        "moduleId": "M5",
        "titleEs": "Añadir una opción vs. limitarte a una sola",
        "contrastAxisEs": "Adición en el objeto (도) vs. Restricción en el objeto (만)",
        "left": {
            "particleLabel": "도",
            "kr": "커피도 마셔요.",
            "pron": "커피도 마셔요",
            "phoneticChange": False,
            "es": "También tomo café.",
            "nuanceEs": "Además de otras bebidas (té, agua), tomas café; 도 reemplaza a 를.",
        },
        "right": {
            "particleLabel": "만",
            "kr": "커피만 마셔요.",
            "pron": "커피만 마셔요",
            "phoneticChange": False,
            "es": "Solo tomo café.",
            "nuanceEs": "Únicamente tomas café y descartas el resto de bebidas; 만 reemplaza a 를.",
        },
        "whyItMattersEs": (
            "Observa que en ambos casos desaparece 를: nunca digas *커피를도 ni *커피를만."
        ),
        "spanishTriggerEs": "«también tomo café» vs. «solo tomo café»",
    },
    # --- M7 (2 pairs) ---
    {
        "id": "cp-13-ege-vs-e",
        "moduleId": "M7",
        "titleEs": "Destinatario persona vs. destinatario institución/lugar",
        "contrastAxisEs": "Ser vivo (에게) vs. Lugar o institución (에)",
        "left": {
            "particleLabel": "에게",
            "kr": "친구에게 편지를 보내요.",
            "pron": "친구에게 편지를 보내요",
            "phoneticChange": False,
            "es": "Le envío una carta a mi amigo.",
            "nuanceEs": "친구 es una persona, por lo que el destinatario exige 에게 (o 한테 al hablar).",
        },
        "right": {
            "particleLabel": "에",
            "kr": "회사에 이메일을 보내요.",
            "pron": "회사에 이메이를 보내요",
            "phoneticChange": True,
            "es": "Envío un correo electrónico a la empresa.",
            "nuanceEs": "회사 es una institución inanimada, así que exige siempre 에, nunca 에게.",
        },
        "whyItMattersEs": (
            "En español ambas oraciones llevan «a», pero en coreano debes elegir según la animacidad "
            "del destinatario."
        ),
        "spanishTriggerEs": "«a mi amigo» vs. «a la empresa» (misma preposición «a»)",
    },
    {
        "id": "cp-14-kke-vs-kkeseo",
        "moduleId": "M7",
        "titleEs": "Origen honorífico 께 vs. sujeto honorífico 께서",
        "contrastAxisEs": "Recibir del profesor (께) vs. El profesor recibe (께서)",
        "left": {
            "particleLabel": "께",
            "kr": "선생님께 선물을 받았어요.",
            "pron": "선생님께 선무를 바다써요",
            "phoneticChange": True,
            "es": "Recibí un regalo del profesor.",
            "nuanceEs": "El sujeto implícito eres tú; 선생님께 indica de quién recibiste el regalo.",
        },
        "right": {
            "particleLabel": "께서",
            "kr": "선생님께서 선물을 받으셨어요.",
            "pron": "선생님께서 선무를 바드셔써요",
            "phoneticChange": True,
            "es": "El profesor recibió un regalo.",
            "nuanceEs": "선생님께서 es el sujeto honorífico que realiza la acción, en concordancia con 받으셨어요.",
        },
        "whyItMattersEs": (
            "Confundir 께 con 께서 invierte quién da y quién recibe el regalo. Fíjate también en si "
            "el verbo lleva el sufijo honorífico -(으)시-."
        ),
        "spanishTriggerEs": "Similitud visual entre 께 y 께서",
    },
    # --- M8 / M10 (2 pairs) ---
    {
        "id": "cp-15-eseo-kkaji-vs-buteo-kkaji",
        "moduleId": "M8",
        "titleEs": "Rango de espacio vs. rango de tiempo",
        "contrastAxisEs": "Espacio (에서 ~ 까지) vs. Tiempo (부터 ~ 까지)",
        "left": {
            "particleLabel": "에서 ~ 까지",
            "kr": "서울에서 부산까지 가요.",
            "pron": "서우레서 부산까지 가요",
            "phoneticChange": True,
            "es": "Voy desde Seúl hasta Busán.",
            "nuanceEs": "Para trayectos y distancias geográficas, la pareja estándar es 에서 ~ 까지.",
        },
        "right": {
            "particleLabel": "부터 ~ 까지",
            "kr": "아홉 시부터 여섯 시까지 일해요.",
            "pron": "아홉 씨부터 여섣 씨까지 일해요",
            "phoneticChange": True,
            "es": "Trabajo desde las nueve hasta las seis.",
            "nuanceEs": "Para horarios, días y fechas, el inicio exige obligatoriamente 부터 (nunca 에서).",
        },
        "whyItMattersEs": (
            "Evitar *9시에서 6시까지 es una de las señales más claras de dominio real del nivel A1-A2."
        ),
        "spanishTriggerEs": "«desde… hasta…» usado igual para lugar y tiempo",
    },
    {
        "id": "cp-16-boda-order",
        "moduleId": "M10",
        "titleEs": "El orden de 보다 decide quién gana la comparación",
        "contrastAxisEs": "Seúl > Busán vs. Busán > Seúl",
        "left": {
            "particleLabel": "부산보다",
            "kr": "서울은 부산보다 더 커요.",
            "pron": "서우른 부산보다 더 커요",
            "phoneticChange": True,
            "es": "Seúl es más grande que Busán.",
            "nuanceEs": "보다 va pegada a 부산 («que Busán»): por tanto, Seúl es la ciudad más grande.",
        },
        "right": {
            "particleLabel": "서울보다",
            "kr": "부산은 서울보다 더 커요.",
            "pron": "부사는 서울보다 더 커요",
            "phoneticChange": True,
            "es": "Busán es más grande que Seúl.",
            "nuanceEs": "Al mover 보다 a 서울 («que Seúl»), afirmas exactamente lo contrario.",
        },
        "whyItMattersEs": (
            "En español «que» va delante del segundo término; en coreano 보다 va pegada detrás. "
            "Pegarla al sustantivo equivocado dice justo lo opuesto de lo que pensabas."
        ),
        "spanishTriggerEs": "Orden español «A es más [adj] que B»",
    },
]


# ===========================================================================
# 5. SPANISH_TRAPS (20 SpanishTrapEntry dicts ranked 1..20)
# ===========================================================================

SPANISH_TRAPS: list[dict] = [
    {
        "id": "trap-01",
        "rank": 1,
        "moduleId": "ALL",
        "spanishTrigger": "Preposición delante del sustantivo («a Corea»)",
        "wrongKr": "*에 한국 가요.",
        "correctKr": "한국에 가요.",
        "correctPron": "한구게 가요",
        "esMeaning": "Voy a Corea.",
        "l1MechanismEs": (
            "En español las preposiciones preceden siempre al sustantivo («a Corea»), lo que lleva "
            "al principio a colocar la partícula coreana delante por inercia."
        ),
        "tipEs": (
            "En coreano las partículas van siempre DETRÁS del sustantivo (한국에). "
            "Piénsalas como etiquetas que se pegan al final de cada palabra."
        ),
    },
    {
        "id": "trap-02",
        "rank": 2,
        "moduleId": "ALL",
        "spanishTrigger": "Espacio entre preposición y sustantivo («a casa»)",
        "wrongKr": "*집 에 가요.",
        "correctKr": "집에 가요.",
        "correctPron": "지베 가요",
        "esMeaning": "Voy a casa.",
        "l1MechanismEs": (
            "Como las preposiciones españolas son palabras independientes separadas por espacio, "
            "se tiende a escribir un espacio antes de la partícula coreana."
        ),
        "tipEs": (
            "Nunca dejes espacio entre el sustantivo y su partícula: van siempre pegados (집에), "
            "y el espacio se escribe después de la partícula."
        ),
    },
    {
        "id": "trap-03",
        "rank": 3,
        "moduleId": "M1",
        "spanishTrigger": "Pronombres invariables del español («yo», «tú», «quién»)",
        "wrongKr": "*저가 한국어를 공부해요.",
        "correctKr": "제가 한국어를 공부해요.",
        "correctPron": "제가 한구거를 공부해요",
        "esMeaning": "Yo estudio coreano (foco en «yo»).",
        "l1MechanismEs": (
            "En español los pronombres no cambian de raíz por una partícula siguiente, así que se "
            "generan formas imposibles como *저가, *나가 o *누구가."
        ),
        "tipEs": (
            "Ante 가 cambian obligatoriamente cuatro pronombres: 나→내가, 저→제가, 너→네가 y 누구→누가. "
            "Solo ocurre con 가, nunca con 는 ni 를."
        ),
    },
    {
        "id": "trap-04",
        "rank": 4,
        "moduleId": "M1",
        "spanishTrigger": "Responder a «¿Quién…?» sin distinguir tema (은/는) de foco nuevo (이/가)",
        "wrongKr": "*민수는 왔어요.",
        "correctKr": "민수가 왔어요.",
        "correctPron": "민수가 와써요",
        "esMeaning": "(¿Quién vino?) Vino Minsu.",
        "l1MechanismEs": (
            "Al no existir una partícula específica de tema frente a sujeto nuevo en español, "
            "se usa 은/는 por costumbre incluso cuando la respuesta introduce el dato nuevo."
        ),
        "tipEs": (
            "Cuando respondes a «¿Quién?» (누가?) o «¿Qué?» (뭐가?), estás dando información nueva: "
            "usa siempre 이/가 (민수가 왔어요), no 은/는."
        ),
    },
    {
        "id": "trap-05",
        "rank": 5,
        "moduleId": "M1",
        "spanishTrigger": "Atributo sin marca en «No soy estudiante» → sobreuso de 을/를",
        "wrongKr": "*저는 학생을 아니에요.",
        "correctKr": "저는 학생이 아니에요.",
        "correctPron": "저는 학쌩이 아니에요",
        "esMeaning": "Yo no soy estudiante.",
        "l1MechanismEs": (
            "Al ver un sustantivo justo antes del predicado, muchos hispanohablantes le ponen 을/를 "
            "como si fuera un objeto directo."
        ),
        "tipEs": (
            "Con 아니다 («no ser») y 되다 («llegar a ser») jamás uses 을/를: el sustantivo anterior "
            "lleva obligatoriamente 이/가 (학생이 아니에요)."
        ),
    },
    {
        "id": "trap-06",
        "rank": 6,
        "moduleId": "M2",
        "spanishTrigger": "Verbo transitivo «tener + objeto directo» («Tengo tiempo»)",
        "wrongKr": "*저는 시간을 있어요.",
        "correctKr": "저는 시간이 있어요.",
        "correctPron": "저는 시가니 이써요",
        "esMeaning": "Tengo tiempo.",
        "l1MechanismEs": (
            "En español «tener» rige objeto directo, lo que provoca el calco inmediato *시간을 있어요 "
            "o *돈을 없어요."
        ),
        "tipEs": (
            "있다 y 없다 significan literalmente «existir / haber». Por eso lo que tienes o te falta "
            "lleva siempre 이/가: 시간이 있어요, 돈이 없어요."
        ),
    },
    {
        "id": "trap-07",
        "rank": 7,
        "moduleId": "M2",
        "spanishTrigger": "Verbo único «gustar» frente a 좋다 y 좋아하다",
        "wrongKr": "*저는 커피를 좋아요.",
        "correctKr": "저는 커피가 좋아요.",
        "correctPron": "저는 커피가 조아요",
        "esMeaning": "Me gusta el café.",
        "l1MechanismEs": (
            "Como en español ambos se traducen por «gustar», se cruza el adjetivo 좋다 con 을/를 "
            "o el verbo 좋아하다 con 이/가."
        ),
        "tipEs": (
            "Recuerda las dos parejas inseparables: 좋다 + 이/가 (커피가 좋아요) y 좋아하다 + 을/를 "
            "(커피를 좋아해요). ¡Nunca las cruces!"
        ),
    },
    {
        "id": "trap-08",
        "rank": 8,
        "moduleId": "M2",
        "spanishTrigger": "Verbo transitivo «necesitar + objeto directo» («Necesito ayuda»)",
        "wrongKr": "*저는 도움을 필요해요.",
        "correctKr": "저는 도움이 필요해요.",
        "correctPron": "저는 도우미 피료해요",
        "esMeaning": "Necesito ayuda.",
        "l1MechanismEs": (
            "En español «necesitar» lleva objeto directo, pero en coreano 필요하다 es un adjetivo "
            "que significa «ser necesario»."
        ),
        "tipEs": (
            "Lo que necesitas siempre va marcado con 이/가 delante de 필요하다: 도움이 필요해요, 시간이 필요해요."
        ),
    },
    {
        "id": "trap-09",
        "rank": 9,
        "moduleId": "M2",
        "spanishTrigger": "La «a» personal del español («Amo a mi mamá / Espero a Juan»)",
        "wrongKr": "*엄마에게 사랑해요.",
        "correctKr": "엄마를 사랑해요.",
        "correctPron": "엄마를 사랑해요",
        "esMeaning": "Amo a mi mamá.",
        "l1MechanismEs": (
            "La «a» obligatoria ante personas en español hace que el estudiante la traduzca por la "
            "partícula de persona 에게."
        ),
        "tipEs": (
            "¡Ojo con la «a» personal! En 사랑하다, 기다리다, 만나다 y 알다, la persona es objeto directo "
            "y lleva siempre 을/를 (엄마를 사랑해요, 친구를 기다려요)."
        ),
    },
    {
        "id": "trap-10",
        "rank": 10,
        "moduleId": "M3",
        "spanishTrigger": "Preposición única «en» para lugares de acción («Estudio en la biblioteca»)",
        "wrongKr": "*도서관에 공부해요.",
        "correctKr": "도서관에서 공부해요.",
        "correctPron": "도서과네서 공부해요",
        "esMeaning": "Estudio en la biblioteca.",
        "l1MechanismEs": (
            "El español no distingue con la preposición «en» si en el lugar solo estás o si realizas "
            "una actividad dinámica."
        ),
        "tipEs": (
            "Si dentro del lugar ocurre una acción (estudiar, comer, trabajar, leer), el escenario "
            "exige siempre 에서: 도서관에서 공부해요."
        ),
    },
    {
        "id": "trap-11",
        "rank": 11,
        "moduleId": "M3",
        "spanishTrigger": "Sobrecorrección de 에서 con verbos estáticos («está en la mesa»)",
        "wrongKr": "*책이 책상 위에서 있어요.",
        "correctKr": "책이 책상 위에 있어요.",
        "correctPron": "채기 책쌍 위에 이써요",
        "esMeaning": "El libro está encima del escritorio.",
        "l1MechanismEs": (
            "Tras aprender 에서, muchos estudiantes lo aplican por exceso también a verbos estáticos "
            "como 있다 y 없다."
        ),
        "tipEs": (
            "Cuando solo indicas dónde está o hay algo (있다/없다), no hay acción dinámica: "
            "usa siempre 에, nunca 에서."
        ),
    },
    {
        "id": "trap-12",
        "rank": 12,
        "moduleId": "M3",
        "spanishTrigger": "Generalizar 에 de horas y días a «ayer / hoy / mañana / ahora»",
        "wrongKr": "*내일에 만나요.",
        "correctKr": "내일 만나요.",
        "correctPron": "내일 만나요",
        "esMeaning": "Nos vemos mañana.",
        "l1MechanismEs": (
            "Al memorizar que el tiempo lleva 에 (월요일에, 3시에), se añade por inercia también "
            "a sustantivos de tiempo relativos."
        ),
        "tipEs": (
            "Con 어제, 오늘, 내일, 모레, 지금 y 언제 nunca pongas 에: van solos (내일 만나요, 지금 뭐 해요?). "
            "Sí aceptan 부터, 까지, 도 o 만."
        ),
    },
    {
        "id": "trap-13",
        "rank": 13,
        "moduleId": "M4",
        "spanishTrigger": "Aplicar «consonante = 으로» sin recordar la excepción ㄹ",
        "wrongKr": "*지하철으로 가요.",
        "correctKr": "지하철로 가요.",
        "correctPron": "지하철로 가요",
        "esMeaning": "Voy en metro.",
        "l1MechanismEs": (
            "Como 지하철, 서울, 길 y 연필 terminan en consonante final, se olvida que ㄹ simple "
            "constituye la gran excepción de (으)로."
        ),
        "tipEs": (
            "Si la palabra acaba en ㄹ simple (길, 연필, 서울, 지하철, 물), trátala como vocal y pon "
            "siempre 로, nunca *으로."
        ),
    },
    {
        "id": "trap-14",
        "rank": 14,
        "moduleId": "M4",
        "spanishTrigger": "Traducir «en autobús / en coreano» con 에서",
        "wrongKr": "*버스에서 가요.",
        "correctKr": "버스로 가요.",
        "correctPron": "버스로 가요",
        "esMeaning": "Voy en autobús.",
        "l1MechanismEs": (
            "El español usa «en» para transportes e idiomas («en autobús», «en coreano»), lo que "
            "induce a traducirlo por la partícula de lugar 에서."
        ),
        "tipEs": (
            "En coreano, los medios de transporte y los idiomas son instrumentos: llevan siempre (으)로 "
            "(버스로 가요, 한국어로 말해요)."
        ),
    },
    {
        "id": "trap-15",
        "rank": 15,
        "moduleId": "M5",
        "spanishTrigger": "Sumar «también / solo» encima de 은/는, 이/가 o 을/를",
        "wrongKr": "*저는도 학생이에요.",
        "correctKr": "저도 학생이에요.",
        "correctPron": "저도 학쌩이에요",
        "esMeaning": "Yo también soy estudiante.",
        "l1MechanismEs": (
            "Como en español «también» y «solo» son adverbios independientes que se añaden sin borrar "
            "nada, se dejan intactas 은/는, 이/가 o 을/를."
        ),
        "tipEs": (
            "도 y 만 reemplazan a 은/는, 이/가 y 을/를. Elimina la partícula básica y di directamente "
            "저도, 저만, 물만."
        ),
    },
    {
        "id": "trap-16",
        "rank": 16,
        "moduleId": "M5",
        "spanishTrigger": "Orden español «solo en / también en» invertido en coreano",
        "wrongKr": "*집만에서 쉬어요.",
        "correctKr": "집에서만 쉬어요.",
        "correctPron": "지베서만 쉬어요",
        "esMeaning": "Descanso solo en casa.",
        "l1MechanismEs": (
            "En español «solo» y «también» van delante de «en», lo que provoca el orden imposible "
            "*집만에서 o *학교도에서."
        ),
        "tipEs": (
            "Detrás de 에, 에서, 에게 y (으)로 coloca siempre 도 y 만 AL FINAL: 집에서만, 학교에도. "
            "Y recuerda: 도 + negación significa «tampoco»."
        ),
    },
    {
        "id": "trap-17",
        "rank": 17,
        "moduleId": "M7",
        "spanishTrigger": "Confundir el núcleo del grupo («la casa de mi amigo») con una persona",
        "wrongKr": "*친구 집에게 가요.",
        "correctKr": "친구 집에 가요.",
        "correctPron": "친구 지베 가요",
        "esMeaning": "Voy a casa de mi amigo.",
        "l1MechanismEs": (
            "Al ver 친구 («amigo») en la frase, se elige la partícula de persona 에게 sin notar "
            "que el sustantivo final es 집 («casa», inanimado)."
        ),
        "tipEs": (
            "Mira siempre el último sustantivo antes de la partícula: 집 es un lugar, así que lleva 에 "
            "(친구 집에). Y con mayores o profesores usa 께, nunca 한테."
        ),
    },
    {
        "id": "trap-18",
        "rank": 18,
        "moduleId": "M8",
        "spanishTrigger": "Usar 에서 ~ 까지 para horarios por calco de «de 9 a 6 / desde… hasta»",
        "wrongKr": "*9시에서 6시까지 일해요.",
        "correctKr": "9시부터 6시까지 일해요.",
        "correctPron": "아홉 씨부터 여섣 씨까지 일해요",
        "esMeaning": "Trabajo de nueve a seis.",
        "l1MechanismEs": (
            "En español «desde… hasta» funciona igual para distancias y horarios, así que se "
            "extiende 에서 al tiempo por analogía."
        ),
        "tipEs": (
            "El tiempo siempre arranca con 부터 (9시부터 6시까지, 월요일부터 금요일까지); "
            "에서 ~ 까지 se reserva para distancias entre lugares."
        ),
    },
    {
        "id": "trap-19",
        "rank": 19,
        "moduleId": "M9",
        "spanishTrigger": "Calco literal de «mi» y «de» («la casa de mi mamá»)",
        "wrongKr": "*나의 엄마의 집이에요.",
        "correctKr": "우리 엄마 집이에요.",
        "correctPron": "우리 엄마 지비에요",
        "esMeaning": "Es la casa de mi mamá.",
        "l1MechanismEs": (
            "Traducir palabra por palabra «mi» por 나의 y cada «de» por 의 produce una frase "
            "antinatural y ajena al uso real del coreano."
        ),
        "tipEs": (
            "Omite 의 al hablar cuando la relación ya está clara (엄마 집, 친구 집) y usa 우리 "
            "(«nuestro») para tu familia, tu casa y tu país."
        ),
    },
    {
        "id": "trap-20",
        "rank": 20,
        "moduleId": "M10",
        "spanishTrigger": "Usar (이)나 para conectar verbos por calco de «o»",
        "wrongKr": "*공부하나 일해요.",
        "correctKr": "공부하거나 일해요.",
        "correctPron": "공부하거나 일해요",
        "esMeaning": "Estudio o trabajo.",
        "l1MechanismEs": (
            "En español la conjunción «o» une tanto sustantivos como verbos, pero en coreano "
            "(이)나 es exclusivamente nominal."
        ),
        "tipEs": (
            "Usa (이)나 solo entre sustantivos (커피나 차). Cuando quieras dar a elegir entre "
            "dos acciones o verbos, emplea siempre -거나 (공부하거나 일해요)."
        ),
    },
]


# ===========================================================================
# 6. NOUN_LAB (60 NounLabEntry dicts: 20 vowel, 20 consonant, 20 rieul)
# ===========================================================================

NOUN_LAB: list[dict] = [
    # -----------------------------------------------------------------------
    # Group A: 20 vowel nouns (jongIdx == 0)
    # -----------------------------------------------------------------------
    _make_noun(
        "n-01-na",
        "나",
        "yo (informal)",
        animacy="animate_plain",
        domain="pronoun",
        pron_base="나",
        recommended=["p-eun-neun", "p-i-ga", "p-do", "p-man", "p-ui"],
        is_pronoun=True,
        suppletive_ga="내",
        contraction_ui="내",
        precomputed={
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "나는",
                "pron": "나는",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "나는 한국어를 좋아해.",
                "sampleSentenceEs": "A mí me gusta el coreano.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "내가",
                "pron": "내가",
                "phoneticChange": False,
                "phonologicalRules": ["pronoun_suppletion"],
                "sampleSentenceKr": "내가 먼저 할게.",
                "sampleSentenceEs": "Lo hago yo primero.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "나를",
                "pron": "나를",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "친구가 나를 기다려.",
                "sampleSentenceEs": "Mi amigo me espera.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "나도",
                "pron": "나도",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "나도 같이 가고 싶어.",
                "sampleSentenceEs": "Yo también quiero ir contigo.",
            },
            "p-ui": {
                "particleId": "p-ui",
                "combinedKr": "내",
                "pron": "내",
                "phoneticChange": False,
                "phonologicalRules": ["genitive_contraction"],
                "sampleSentenceKr": "이것은 내 가방이야.",
                "sampleSentenceEs": "Esta es mi mochila.",
            },
        },
    ),
    _make_noun(
        "n-02-jeo",
        "저",
        "yo (cortés)",
        animacy="animate_plain",
        domain="pronoun",
        pron_base="저",
        recommended=["p-eun-neun", "p-i-ga", "p-do", "p-man", "p-ui"],
        is_pronoun=True,
        suppletive_ga="제",
        contraction_ui="제",
        precomputed={
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "저는",
                "pron": "저는",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "저는 학생이에요.",
                "sampleSentenceEs": "Yo soy estudiante.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "제가",
                "pron": "제가",
                "phoneticChange": False,
                "phonologicalRules": ["pronoun_suppletion"],
                "sampleSentenceKr": "제가 이 책을 샀어요.",
                "sampleSentenceEs": "Fui yo quien compró este libro.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "저도",
                "pron": "저도",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "저도 한국어를 배워요.",
                "sampleSentenceEs": "Yo también aprendo coreano.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "저만",
                "pron": "저만",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "저만 여기 남았어요.",
                "sampleSentenceEs": "Solo yo me quedé aquí.",
            },
            "p-ui": {
                "particleId": "p-ui",
                "combinedKr": "제",
                "pron": "제",
                "phoneticChange": False,
                "phonologicalRules": ["genitive_contraction"],
                "sampleSentenceKr": "제 이름은 마리아예요.",
                "sampleSentenceEs": "Mi nombre es María.",
            },
        },
    ),
    _make_noun(
        "n-03-neo",
        "너",
        "tú (informal)",
        animacy="animate_plain",
        domain="pronoun",
        pron_base="너",
        recommended=["p-eun-neun", "p-i-ga", "p-do", "p-man", "p-ui"],
        is_pronoun=True,
        suppletive_ga="네",
        contraction_ui="네",
        precomputed={
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "너는",
                "pron": "너는",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "너는 오늘 뭐 해?",
                "sampleSentenceEs": "¿Qué haces tú hoy?",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "네가",
                "pron": "네가",
                "phoneticChange": False,
                "phonologicalRules": ["pronoun_suppletion"],
                "sampleSentenceKr": "네가 먼저 말해 봐.",
                "sampleSentenceEs": "Dilo tú primero.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "너를",
                "pron": "너를",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "아까부터 너를 찾았어.",
                "sampleSentenceEs": "Te busqué desde hace rato.",
            },
            "p-ui": {
                "particleId": "p-ui",
                "combinedKr": "네",
                "pron": "네",
                "phoneticChange": False,
                "phonologicalRules": ["genitive_contraction"],
                "sampleSentenceKr": "네 책이 책상 위에 있어.",
                "sampleSentenceEs": "Tu libro está encima del escritorio.",
            },
        },
    ),
    _make_noun(
        "n-04-nugu",
        "누구",
        "quién",
        animacy="animate_plain",
        domain="pronoun",
        pron_base="누구",
        recommended=["p-i-ga", "p-eul-reul", "p-ege-hante", "p-irang", "p-ina"],
        is_pronoun=True,
        suppletive_ga="누",
        contraction_ui=None,
        precomputed={
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "누가",
                "pron": "누가",
                "phoneticChange": False,
                "phonologicalRules": ["pronoun_suppletion"],
                "sampleSentenceKr": "누가 문을 열었어요?",
                "sampleSentenceEs": "¿Quién abrió la puerta?",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "누구를",
                "pron": "누구를",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "오늘 누구를 만나요?",
                "sampleSentenceEs": "¿Con quién te reúnes hoy?",
            },
            "p-ege-hante": {
                "particleId": "p-ege-hante",
                "combinedKr": "누구에게",
                "pron": "누구에게",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "이 선물을 누구에게 줘요?",
                "sampleSentenceEs": "¿A quién le das este regalo?",
            },
            "p-ina": {
                "particleId": "p-ina",
                "combinedKr": "누구나",
                "pron": "누구나",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "이 노래는 누구나 알아요.",
                "sampleSentenceEs": "Cualquiera conoce esta canción.",
            },
        },
    ),
    _make_noun(
        "n-05-chingu",
        "친구",
        "amigo/a",
        animacy="animate_plain",
        domain="person",
        pron_base="친구",
        recommended=["p-eun-neun", "p-i-ga", "p-ege-hante", "p-egeseo-hanteseo", "p-wa-gwa"],
    ),
    _make_noun(
        "n-06-keopi",
        "커피",
        "café",
        animacy="inanimate",
        domain="food_drink",
        pron_base="커피",
        recommended=["p-eul-reul", "p-i-ga", "p-do", "p-man", "p-ina"],
    ),
    _make_noun(
        "n-07-hakgyo",
        "학교",
        "escuela",
        animacy="inanimate",
        domain="place",
        pron_base="학꾜",
        recommended=["p-e", "p-eseo", "p-euro", "p-kkaji", "p-eun-neun"],
        is_place=True,
        precomputed={
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "학교에",
                "pron": "학꾜에",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "아침에 학교에 가요.",
                "sampleSentenceEs": "Por la mañana voy a la escuela.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "학교에서",
                "pron": "학꾜에서",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "학교에서 한국어를 배워요.",
                "sampleSentenceEs": "Aprendo coreano en la escuela.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "학교로",
                "pron": "학꾜로",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "지금 학교로 가고 있어요.",
                "sampleSentenceEs": "Ahora mismo voy camino a la escuela.",
            },
        },
    ),
    _make_noun(
        "n-08-hoesa",
        "회사",
        "empresa / oficina",
        animacy="inanimate",
        domain="place",
        pron_base="회사",
        recommended=["p-e", "p-eseo", "p-euro", "p-kkaji"],
        is_place=True,
    ),
    _make_noun(
        "n-09-beoseu",
        "버스",
        "autobús",
        animacy="inanimate",
        domain="transport",
        pron_base="버스",
        recommended=["p-euro", "p-eul-reul", "p-eseo", "p-boda"],
    ),
    _make_noun(
        "n-10-sagwa",
        "사과",
        "manzana",
        animacy="inanimate",
        domain="food_drink",
        pron_base="사과",
        recommended=["p-eul-reul", "p-wa-gwa", "p-irang", "p-boda", "p-man"],
    ),
    _make_noun(
        "n-11-bada",
        "바다",
        "mar",
        animacy="inanimate",
        domain="place",
        pron_base="바다",
        recommended=["p-e", "p-eseo", "p-euro", "p-boda"],
        is_place=True,
    ),
    _make_noun(
        "n-12-norae",
        "노래",
        "canción",
        animacy="inanimate",
        domain="abstract",
        pron_base="노래",
        recommended=["p-eul-reul", "p-i-ga", "p-do", "p-ina"],
    ),
    _make_noun(
        "n-13-yeonghwa",
        "영화",
        "película",
        animacy="inanimate",
        domain="abstract",
        pron_base="영화",
        recommended=["p-eul-reul", "p-i-ga", "p-ina", "p-boda"],
    ),
    _make_noun(
        "n-14-hangugeo",
        "한국어",
        "idioma coreano",
        animacy="inanimate",
        domain="language",
        pron_base="한구거",
        recommended=["p-eul-reul", "p-euro", "p-eun-neun", "p-i-ga"],
        precomputed={
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "한국어를",
                "pron": "한구거를",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "매일 한국어를 공부해요.",
                "sampleSentenceEs": "Estudio coreano todos los días.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "한국어로",
                "pron": "한구거로",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "한국어로 편지를 썼어요.",
                "sampleSentenceEs": "Escribí una carta en coreano.",
            },
        },
    ),
    _make_noun(
        "n-15-goyangi",
        "고양이",
        "gato",
        animacy="animate_plain",
        domain="animal",
        pron_base="고양이",
        recommended=["p-i-ga", "p-ege-hante", "p-eul-reul", "p-boda"],
    ),
    _make_noun(
        "n-16-gangaji",
        "강아지",
        "perrito",
        animacy="animate_plain",
        domain="animal",
        pron_base="강아지",
        recommended=["p-i-ga", "p-ege-hante", "p-irang", "p-cheoreom-gachi"],
    ),
    _make_noun(
        "n-17-uisa",
        "의사",
        "médico/a",
        animacy="animate_plain",
        domain="person",
        pron_base="의사",
        recommended=["p-i-ga", "p-eun-neun", "p-ege-hante", "p-cheoreom-gachi"],
    ),
    _make_noun(
        "n-18-eomma",
        "엄마",
        "mamá",
        animacy="animate_plain",
        domain="person",
        pron_base="엄마",
        recommended=["p-eun-neun", "p-eul-reul", "p-irang", "p-ege-hante"],
    ),
    _make_noun(
        "n-19-eoje",
        "어제",
        "ayer",
        animacy="inanimate",
        domain="time",
        pron_base="어제",
        recommended=["p-buteo", "p-boda", "p-eun-neun", "p-cheoreom-gachi"],
        is_time=True,
        is_deictic_time_no_e=True,
    ),
    _make_noun(
        "n-20-more",
        "모레",
        "pasado mañana",
        animacy="inanimate",
        domain="time",
        pron_base="모레",
        recommended=["p-buteo", "p-kkaji", "p-eun-neun"],
        is_time=True,
        is_deictic_time_no_e=True,
    ),
    # -----------------------------------------------------------------------
    # Group B: 20 consonant nouns (jongIdx in 1..27 and jongIdx != 8)
    # -----------------------------------------------------------------------
    _make_noun(
        "n-21-jip",
        "집",
        "casa",
        animacy="inanimate",
        domain="place",
        pron_base="집",
        recommended=["p-e", "p-eseo", "p-euro", "p-do", "p-man"],
        is_place=True,
        precomputed={
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "집은",
                "pron": "지븐",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "우리 집은 학교에서 가까워요.",
                "sampleSentenceEs": "Mi casa queda cerca de la escuela.",
            },
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "집에",
                "pron": "지베",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "지금 집에 있어요.",
                "sampleSentenceEs": "Ahora estoy en casa.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "집에서",
                "pron": "지베서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "집에서 영화를 봐요.",
                "sampleSentenceEs": "Veo una película en casa.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "집으로",
                "pron": "지브로",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "수업이 끝나고 집으로 가요.",
                "sampleSentenceEs": "Termina la clase y voy hacia casa.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "집도",
                "pron": "집또",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "이 동네는 집도 조용해요.",
                "sampleSentenceEs": "En este barrio también las casas son tranquilas.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "집만",
                "pron": "짐만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "멀리서 지붕과 집만 보여요.",
                "sampleSentenceEs": "Desde lejos solo se ven el tejado y la casa.",
            },
            "p-hago": {
                "particleId": "p-hago",
                "combinedKr": "집하고",
                "pron": "지파고",
                "phoneticChange": True,
                "phonologicalRules": ["aspiration"],
                "sampleSentenceKr": "집하고 회사가 아주 가까워요.",
                "sampleSentenceEs": "La casa y la empresa están muy cerca.",
            },
        },
    ),
    _make_noun(
        "n-22-chaek",
        "책",
        "libro",
        animacy="inanimate",
        domain="object",
        pron_base="책",
        recommended=["p-eul-reul", "p-eun-neun", "p-do", "p-man", "p-wa-gwa", "p-hago"],
        precomputed={
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "책은",
                "pron": "채근",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "이 책은 정말 재미있어요.",
                "sampleSentenceEs": "Este libro es realmente entretenido.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "책이",
                "pron": "채기",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "책상 위에 책이 있어요.",
                "sampleSentenceEs": "Hay un libro encima del escritorio.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "책을",
                "pron": "채글",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "도서관에서 책을 읽어요.",
                "sampleSentenceEs": "Leo un libro en la biblioteca.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "책도",
                "pron": "책또",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "주말에 영화도 보고 책도 읽어요.",
                "sampleSentenceEs": "El fin de semana veo películas y también leo libros.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "책만",
                "pron": "챙만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "서점에서 책만 샀어요.",
                "sampleSentenceEs": "En la librería solo compré libros.",
            },
            "p-wa-gwa": {
                "particleId": "p-wa-gwa",
                "combinedKr": "책과",
                "pron": "책꽈",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "가방에 책과 공책이 있어요.",
                "sampleSentenceEs": "En la mochila hay libros y cuadernos.",
            },
            "p-hago": {
                "particleId": "p-hago",
                "combinedKr": "책하고",
                "pron": "채카고",
                "phoneticChange": True,
                "phonologicalRules": ["aspiration"],
                "sampleSentenceKr": "책하고 연필을 챙겼어요.",
                "sampleSentenceEs": "Guardé los libros y el lápiz.",
            },
        },
    ),
    _make_noun(
        "n-23-bap",
        "밥",
        "arroz cocido / comida",
        animacy="inanimate",
        domain="food_drink",
        pron_base="밥",
        recommended=["p-eul-reul", "p-boda", "p-man", "p-irang"],
    ),
    _make_noun(
        "n-24-ot",
        "옷",
        "ropa",
        animacy="inanimate",
        domain="object",
        pron_base="옫",
        recommended=["p-eul-reul", "p-i-ga", "p-do", "p-man", "p-hago"],
        precomputed={
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "옷을",
                "pron": "오슬",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "백화점에서 새 옷을 샀어요.",
                "sampleSentenceEs": "Compré ropa nueva en los grandes almacenes.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "옷이",
                "pron": "오시",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "이 옷이 아주 편해요.",
                "sampleSentenceEs": "Esta ropa es muy cómoda.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "옷도",
                "pron": "옫또",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "신발도 사고 옷도 샀어요.",
                "sampleSentenceEs": "Compré zapatos y también compré ropa.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "옷만",
                "pron": "온만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "여행 가방에 옷만 넣었어요.",
                "sampleSentenceEs": "Solo metí ropa en la maleta de viaje.",
            },
            "p-hago": {
                "particleId": "p-hago",
                "combinedKr": "옷하고",
                "pron": "오타고",
                "phoneticChange": True,
                "phonologicalRules": ["aspiration"],
                "sampleSentenceKr": "옷하고 모자가 잘 어울려요.",
                "sampleSentenceEs": "La ropa y la gorra combinan muy bien.",
            },
        },
    ),
    _make_noun(
        "n-25-kkot",
        "꽃",
        "flor",
        animacy="inanimate",
        domain="object",
        pron_base="꼳",
        recommended=["p-i-ga", "p-eul-reul", "p-e", "p-do", "p-cheoreom-gachi"],
        precomputed={
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "꽃이",
                "pron": "꼬치",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "봄에 공원에 꽃이 많이 펴요.",
                "sampleSentenceEs": "En primavera florecen muchas flores en el parque.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "꽃을",
                "pron": "꼬츨",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "어머니께 꽃을 드렸어요.",
                "sampleSentenceEs": "Le regalé flores a mi madre.",
            },
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "꽃에",
                "pron": "꼬체",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "매일 아침 꽃에 물을 줘요.",
                "sampleSentenceEs": "Todas las mañanas riego las flores.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "꽃만",
                "pron": "꼰만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "정원에 예쁜 꽃만 가득해요.",
                "sampleSentenceEs": "El jardín está lleno solo de flores bonitas.",
            },
        },
    ),
    _make_noun(
        "n-26-bat",
        "밭",
        "campo de cultivo",
        animacy="inanimate",
        domain="place",
        pron_base="받",
        recommended=["p-i-ga", "p-e", "p-eseo", "p-euro"],
        is_place=True,
        precomputed={
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "밭이",
                "pron": "바치",
                "phoneticChange": True,
                "phonologicalRules": ["palatalization"],
                "sampleSentenceKr": "집 뒤에 넓은 밭이 있어요.",
                "sampleSentenceEs": "Detrás de la casa hay un campo amplio.",
            },
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "밭에",
                "pron": "바테",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "아침 일찍 밭에 나가요.",
                "sampleSentenceEs": "Salgo al campo temprano por la mañana.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "밭에서",
                "pron": "바테서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "할아버지께서 밭에서 채소를 기르세요.",
                "sampleSentenceEs": "Mi abuelo cultiva verduras en el campo.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "밭으로",
                "pron": "바트로",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "오후에 밭으로 걸어갔어요.",
                "sampleSentenceEs": "Por la tarde caminé hacia el campo.",
            },
        },
    ),
    _make_noun(
        "n-27-bueok",
        "부엌",
        "cocina",
        animacy="inanimate",
        domain="place",
        pron_base="부억",
        recommended=["p-e", "p-eseo", "p-euro", "p-i-ga"],
        is_place=True,
        precomputed={
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "부엌에",
                "pron": "부어케",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "부엌에 따뜻한 차가 있어요.",
                "sampleSentenceEs": "Hay té caliente en la cocina.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "부엌에서",
                "pron": "부어케서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "부엌에서 저녁을 준비해요.",
                "sampleSentenceEs": "Preparo la cena en la cocina.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "부엌으로",
                "pron": "부어크로",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "그릇을 부엌으로 옮겼어요.",
                "sampleSentenceEs": "Llevé los platos hacia la cocina.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "부엌만",
                "pron": "부엉만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "오늘은 부엌만 청소했어요.",
                "sampleSentenceEs": "Hoy solo limpié la cocina.",
            },
        },
    ),
    _make_noun(
        "n-28-bang",
        "방",
        "habitación / cuarto",
        animacy="inanimate",
        domain="place",
        pron_base="방",
        recommended=["p-e", "p-eseo", "p-euro", "p-i-ga"],
        is_place=True,
        precomputed={
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "방에",
                "pron": "방에",
                "phoneticChange": False,
                "phonologicalRules": ["velar_nasal_retention"],
                "sampleSentenceKr": "방에 책상과 의자가 있어요.",
                "sampleSentenceEs": "En la habitación hay un escritorio y una silla.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "방에서",
                "pron": "방에서",
                "phoneticChange": False,
                "phonologicalRules": ["velar_nasal_retention"],
                "sampleSentenceKr": "방에서 조용히 음악을 들어요.",
                "sampleSentenceEs": "Escucho música tranquilo en mi habitación.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "방이",
                "pron": "방이",
                "phoneticChange": False,
                "phonologicalRules": ["velar_nasal_retention"],
                "sampleSentenceKr": "제 방이 아주 밝아요.",
                "sampleSentenceEs": "Mi habitación es muy luminosa.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "방으로",
                "pron": "방으로",
                "phoneticChange": False,
                "phonologicalRules": ["velar_nasal_retention"],
                "sampleSentenceKr": "손님을 작은 방으로 안내했어요.",
                "sampleSentenceEs": "Guié al invitado hacia la habitación pequeña.",
            },
        },
    ),
    _make_noun(
        "n-29-haksaeng",
        "학생",
        "estudiante",
        animacy="animate_plain",
        domain="person",
        pron_base="학쌩",
        recommended=["p-eun-neun", "p-i-ga", "p-ege-hante", "p-euro"],
    ),
    _make_noun(
        "n-30-seonsaengnim",
        "선생님",
        "profesor/a",
        animacy="animate_honorific",
        domain="person",
        pron_base="선생님",
        recommended=["p-kkeseo", "p-kke", "p-eun-neun", "p-cheoreom-gachi"],
        precomputed={
            "p-kkeseo": {
                "particleId": "p-kkeseo",
                "combinedKr": "선생님께서",
                "pron": "선생님께서",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "선생님께서 교실에 들어오셨어요.",
                "sampleSentenceEs": "El profesor entró al aula.",
            },
            "p-kke": {
                "particleId": "p-kke",
                "combinedKr": "선생님께",
                "pron": "선생님께",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "선생님께 질문을 드렸어요.",
                "sampleSentenceEs": "Le hice una pregunta al profesor.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "선생님이",
                "pron": "선생니미",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "제 꿈은 좋은 선생님이 되는 거예요.",
                "sampleSentenceEs": "Mi sueño es llegar a ser un buen profesor.",
            },
        },
    ),
    _make_noun(
        "n-31-hanguk",
        "한국",
        "Corea",
        animacy="inanimate",
        domain="place",
        pron_base="한국",
        recommended=["p-e", "p-eseo", "p-euro", "p-ui", "p-eun-neun"],
        is_place=True,
        precomputed={
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "한국에",
                "pron": "한구게",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "내년에 한국에 가고 싶어요.",
                "sampleSentenceEs": "El año que viene quiero ir a Corea.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "한국에서",
                "pron": "한구게서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "한국에서 친구를 많이 사귀었어요.",
                "sampleSentenceEs": "Hice muchos amigos en Corea.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "한국으로",
                "pron": "한구그로",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "다음 달에 한국으로 유학을 가요.",
                "sampleSentenceEs": "El próximo mes me voy a estudiar a Corea.",
            },
            "p-ui": {
                "particleId": "p-ui",
                "combinedKr": "한국의",
                "pron": "한구긔 / 한구게",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification", "ui_to_e"],
                "sampleSentenceKr": "한국의 사계절은 아주 뚜렷해요.",
                "sampleSentenceEs": "Las cuatro estaciones de Corea están muy marcadas.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "한국만",
                "pron": "한궁만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "이번 여행에서는 한국만 방문해요.",
                "sampleSentenceEs": "En este viaje solo visito Corea.",
            },
        },
    ),
    _make_noun(
        "n-32-doseogwan",
        "도서관",
        "biblioteca",
        animacy="inanimate",
        domain="place",
        pron_base="도서관",
        recommended=["p-e", "p-eseo", "p-euro", "p-kkaji"],
        is_place=True,
    ),
    _make_noun(
        "n-33-sikdang",
        "식당",
        "restaurante",
        animacy="inanimate",
        domain="place",
        pron_base="식땅",
        recommended=["p-eseo", "p-e", "p-euro"],
        is_place=True,
    ),
    _make_noun(
        "n-34-gongwon",
        "공원",
        "parque",
        animacy="inanimate",
        domain="place",
        pron_base="공원",
        recommended=["p-eseo", "p-e", "p-euro", "p-kkaji"],
        is_place=True,
    ),
    _make_noun(
        "n-35-byeongwon",
        "병원",
        "hospital",
        animacy="inanimate",
        domain="place",
        pron_base="병원",
        recommended=["p-e", "p-eseo", "p-euro"],
        is_place=True,
    ),
    _make_noun(
        "n-36-heuk",
        "흙",
        "tierra (suelo)",
        animacy="inanimate",
        domain="object",
        pron_base="흑",
        recommended=["p-euro", "p-i-ga", "p-eul-reul", "p-e"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "흙으로",
                "pron": "흘그로",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "도자기는 고운 흙으로 만들어요.",
                "sampleSentenceEs": "La cerámica se fabrica con tierra fina.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "흙이",
                "pron": "흘기",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "비가 와서 흙이 촉촉해요.",
                "sampleSentenceEs": "La tierra está húmeda porque llovió.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "흙을",
                "pron": "흘글",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "화분에 새 흙을 채웠어요.",
                "sampleSentenceEs": "Llené la maceta con tierra nueva.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "흙도",
                "pron": "흑또",
                "phoneticChange": True,
                "phonologicalRules": ["tensification"],
                "sampleSentenceKr": "물도 필요하고 흙도 필요해요.",
                "sampleSentenceEs": "Hace falta agua y también hace falta tierra.",
            },
        },
    ),
    _make_noun(
        "n-37-sam",
        "삶",
        "vida",
        animacy="inanimate",
        domain="abstract",
        pron_base="삼",
        recommended=["p-eun-neun", "p-i-ga", "p-eul-reul", "p-euro"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "삶으로",
                "pron": "살므로",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "더 건강한 삶으로 바꾸고 싶어요.",
                "sampleSentenceEs": "Quiero cambiar hacia una vida más saludable.",
            },
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "삶은",
                "pron": "살믄",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "서울에서의 삶은 바쁘지만 즐거워요.",
                "sampleSentenceEs": "La vida en Seúl es ajetreada pero alegre.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "삶을",
                "pron": "살믈",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "자신만의 삶을 소중히 여겨요.",
                "sampleSentenceEs": "Valoro profundamente mi propia vida.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "삶도",
                "pron": "삼도",
                "phoneticChange": True,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "일도 중요하지만 삶도 중요해요.",
                "sampleSentenceEs": "El trabajo es importante, pero la vida también lo es.",
            },
        },
    ),
    _make_noun(
        "n-38-gap",
        "값",
        "precio / valor",
        animacy="inanimate",
        domain="abstract",
        pron_base="갑",
        recommended=["p-i-ga", "p-eul-reul", "p-euro", "p-do", "p-man"],
        precomputed={
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "값이",
                "pron": "갑씨",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification", "tensification"],
                "sampleSentenceKr": "요즘 과일 값이 조금 올랐어요.",
                "sampleSentenceEs": "Últimamente subió un poco el precio de la fruta.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "값을",
                "pron": "갑쓸",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification", "tensification"],
                "sampleSentenceKr": "카드로 책 값을 계산했어요.",
                "sampleSentenceEs": "Pagué el precio del libro con tarjeta.",
            },
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "값으로",
                "pron": "갑쓰로",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification", "tensification"],
                "sampleSentenceKr": "합리적인 값으로 좋은 물건을 샀어요.",
                "sampleSentenceEs": "Compré un buen producto por un precio razonable.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "값만",
                "pron": "감만",
                "phoneticChange": True,
                "phonologicalRules": ["nasalization"],
                "sampleSentenceKr": "우선 재료 값만 계산해 주세요.",
                "sampleSentenceEs": "Primero calcula solo el precio de los ingredientes, por favor.",
            },
        },
    ),
    _make_noun(
        "n-39-yeodeol",
        "여덟",
        "ocho (numeral nativo)",
        animacy="inanimate",
        domain="abstract",
        pron_base="여덜",
        recommended=["p-euro", "p-i-ga", "p-eun-neun", "p-kkaji"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "여덟으로",
                "pron": "여덜브로",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "숫자를 일곱에서 여덟으로 고쳤어요.",
                "sampleSentenceEs": "Corregí el número de siete a ocho.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "여덟이",
                "pron": "여덜비",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "다섯에 셋을 더하면 여덟이 돼요.",
                "sampleSentenceEs": "Si sumas tres a cinco, resulta ocho.",
            },
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "여덟은",
                "pron": "여덜븐",
                "phoneticChange": True,
                "phonologicalRules": ["double_coda_resyllabification"],
                "sampleSentenceKr": "여덟은 짝수예요.",
                "sampleSentenceEs": "El ocho es un número par.",
            },
            "p-do": {
                "particleId": "p-do",
                "combinedKr": "여덟도",
                "pron": "여덜도",
                "phoneticChange": True,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "여섯도 짝수이고 여덟도 짝수예요.",
                "sampleSentenceEs": "El seis es par y el ocho también es par.",
            },
        },
    ),
    _make_noun(
        "n-40-jigeum",
        "지금",
        "ahora",
        animacy="inanimate",
        domain="time",
        pron_base="지금",
        recommended=["p-buteo", "p-kkaji", "p-eun-neun", "p-man"],
        is_time=True,
        is_deictic_time_no_e=True,
    ),
    # -----------------------------------------------------------------------
    # Group C: 20 rieul nouns (jongIdx == 8)
    # -----------------------------------------------------------------------
    _make_noun(
        "n-41-seoul",
        "서울",
        "Seúl",
        animacy="inanimate",
        domain="place",
        pron_base="서울",
        recommended=["p-euro", "p-e", "p-eseo", "p-wa-gwa", "p-boda"],
        is_place=True,
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "서울로",
                "pron": "서울로",
                "phoneticChange": False,
                "phonologicalRules": ["lateral_gemination"],
                "sampleSentenceKr": "주말에 기차로 서울로 가요.",
                "sampleSentenceEs": "El fin de semana voy en tren hacia Seúl.",
            },
            "p-eun-neun": {
                "particleId": "p-eun-neun",
                "combinedKr": "서울은",
                "pron": "서우른",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "서울은 대중교통이 아주 편리해요.",
                "sampleSentenceEs": "En Seúl el transporte público es muy cómodo.",
            },
            "p-e": {
                "particleId": "p-e",
                "combinedKr": "서울에",
                "pron": "서우레",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "저는 서울에 살아요.",
                "sampleSentenceEs": "Vivo en Seúl.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "서울에서",
                "pron": "서우레서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "서울에서 부산까지 기차로 가요.",
                "sampleSentenceEs": "Voy en tren desde Seúl hasta Busán.",
            },
            "p-wa-gwa": {
                "particleId": "p-wa-gwa",
                "combinedKr": "서울과",
                "pron": "서울과",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "서울과 부산을 모두 여행했어요.",
                "sampleSentenceEs": "Viajé tanto por Seúl como por Busán.",
            },
        },
    ),
    _make_noun(
        "n-42-jihacheol",
        "지하철",
        "metro",
        animacy="inanimate",
        domain="transport",
        pron_base="지하철",
        recommended=["p-euro", "p-eul-reul", "p-eseo", "p-boda"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "지하철로",
                "pron": "지하철로",
                "phoneticChange": False,
                "phonologicalRules": ["lateral_gemination"],
                "sampleSentenceKr": "회사에 지하철로 출근해요.",
                "sampleSentenceEs": "Voy a trabajar a la empresa en metro.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "지하철이",
                "pron": "지하처리",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "출근 시간에는 지하철이 빨라요.",
                "sampleSentenceEs": "En hora punta el metro es rápido.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "지하철을",
                "pron": "지하처를",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "아침마다 지하철을 타요.",
                "sampleSentenceEs": "Todas las mañanas tomo el metro.",
            },
            "p-eseo": {
                "particleId": "p-eseo",
                "combinedKr": "지하철에서",
                "pron": "지하처레서",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "지하철에서 한국어 단어를 외워요.",
                "sampleSentenceEs": "Memorizo palabras de coreano en el metro.",
            },
        },
    ),
    _make_noun(
        "n-43-gil",
        "길",
        "camino / calle",
        animacy="inanimate",
        domain="place",
        pron_base="길",
        recommended=["p-euro", "p-e", "p-eseo", "p-i-ga"],
        is_place=True,
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "길로",
                "pron": "길로",
                "phoneticChange": False,
                "phonologicalRules": ["lateral_gemination"],
                "sampleSentenceKr": "이 길로 쭉 직진하세요.",
                "sampleSentenceEs": "Sigue todo recto por esta calle.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "길이",
                "pron": "기리",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "퇴근 시간이라 길이 많이 막혀요.",
                "sampleSentenceEs": "Hay mucho tráfico en la calle porque es hora de salida.",
            },
        },
    ),
    _make_noun(
        "n-44-yeonpil",
        "연필",
        "lápiz",
        animacy="inanimate",
        domain="object",
        pron_base="연필",
        recommended=["p-euro", "p-eul-reul", "p-irang", "p-wa-gwa"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "연필로",
                "pron": "연필로",
                "phoneticChange": False,
                "phonologicalRules": ["lateral_gemination"],
                "sampleSentenceKr": "공책에 연필로 한글을 써요.",
                "sampleSentenceEs": "Escribo Hangul con lápiz en el cuaderno.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "연필을",
                "pron": "연피를",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "필통에서 연필을 꺼냈어요.",
                "sampleSentenceEs": "Saqué el lápiz del estuche.",
            },
            "p-irang": {
                "particleId": "p-irang",
                "combinedKr": "연필이랑",
                "pron": "연피리랑",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "연필이랑 지우개를 샀어요.",
                "sampleSentenceEs": "Compré un lápiz y un borrador.",
            },
            "p-wa-gwa": {
                "particleId": "p-wa-gwa",
                "combinedKr": "연필과",
                "pron": "연필과",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "책상 위에 연필과 공책이 놓여 있어요.",
                "sampleSentenceEs": "Sobre el escritorio hay un lápiz y un cuaderno.",
            },
        },
    ),
    _make_noun(
        "n-45-mul",
        "물",
        "agua",
        animacy="inanimate",
        domain="food_drink",
        pron_base="물",
        recommended=["p-eul-reul", "p-euro", "p-do", "p-man", "p-i-ga"],
        precomputed={
            "p-euro": {
                "particleId": "p-euro",
                "combinedKr": "물로",
                "pron": "물로",
                "phoneticChange": False,
                "phonologicalRules": ["lateral_gemination"],
                "sampleSentenceKr": "얼음이 따뜻한 물로 변했어요.",
                "sampleSentenceEs": "El hielo se transformó en agua tibia.",
            },
            "p-eul-reul": {
                "particleId": "p-eul-reul",
                "combinedKr": "물을",
                "pron": "무를",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "운동 후에 시원한 물을 마셔요.",
                "sampleSentenceEs": "Después de hacer ejercicio bebo agua fresca.",
            },
            "p-i-ga": {
                "particleId": "p-i-ga",
                "combinedKr": "물이",
                "pron": "무리",
                "phoneticChange": True,
                "phonologicalRules": ["resyllabification"],
                "sampleSentenceKr": "냉장고에 물이 없어요.",
                "sampleSentenceEs": "No hay agua en el refrigerador.",
            },
            "p-man": {
                "particleId": "p-man",
                "combinedKr": "물만",
                "pron": "물만",
                "phoneticChange": False,
                "phonologicalRules": ["none"],
                "sampleSentenceKr": "아침에는 물만 마셔요.",
                "sampleSentenceEs": "Por la mañana solo bebo agua.",
            },
        },
    ),
    _make_noun(
        "n-46-gwail",
        "과일",
        "fruta",
        animacy="inanimate",
        domain="food_drink",
        pron_base="과일",
        recommended=["p-eul-reul", "p-ina", "p-do", "p-irang"],
    ),
    _make_noun(
        "n-47-gyosil",
        "교실",
        "aula / salón de clase",
        animacy="inanimate",
        domain="place",
        pron_base="교실",
        recommended=["p-e", "p-eseo", "p-euro", "p-kkaji"],
        is_place=True,
    ),
    _make_noun(
        "n-48-hwajangsil",
        "화장실",
        "baño",
        animacy="inanimate",
        domain="place",
        pron_base="화장실",
        recommended=["p-e", "p-euro", "p-i-ga"],
        is_place=True,
    ),
    _make_noun(
        "n-49-hotel",
        "호텔",
        "hotel",
        animacy="inanimate",
        domain="place",
        pron_base="호텔",
        recommended=["p-e", "p-eseo", "p-euro", "p-kkaji"],
        is_place=True,
    ),
    _make_noun(
        "n-50-jumal",
        "주말",
        "fin de semana",
        animacy="inanimate",
        domain="time",
        pron_base="주말",
        recommended=["p-e", "p-buteo", "p-kkaji", "p-eun-neun"],
        is_time=True,
    ),
    _make_noun(
        "n-51-saengil",
        "생일",
        "cumpleaños",
        animacy="inanimate",
        domain="time",
        pron_base="생일",
        recommended=["p-e", "p-i-ga", "p-eun-neun"],
        is_time=True,
    ),
    _make_noun(
        "n-52-gyeoul",
        "겨울",
        "invierno",
        animacy="inanimate",
        domain="time",
        pron_base="겨울",
        recommended=["p-e", "p-boda", "p-eun-neun", "p-buteo"],
        is_time=True,
    ),
    _make_noun(
        "n-53-gaeul",
        "가을",
        "otoño",
        animacy="inanimate",
        domain="time",
        pron_base="가을",
        recommended=["p-e", "p-i-ga", "p-boda", "p-eun-neun"],
        is_time=True,
    ),
    _make_noun(
        "n-54-haneul",
        "하늘",
        "cielo",
        animacy="inanimate",
        domain="place",
        pron_base="하늘",
        recommended=["p-e", "p-i-ga", "p-euro", "p-cheoreom-gachi"],
        is_place=True,
    ),
    _make_noun(
        "n-55-byeol",
        "별",
        "estrella",
        animacy="inanimate",
        domain="object",
        pron_base="별",
        recommended=["p-i-ga", "p-cheoreom-gachi", "p-eul-reul", "p-do"],
    ),
    _make_noun(
        "n-56-dal",
        "달",
        "luna",
        animacy="inanimate",
        domain="object",
        pron_base="달",
        recommended=["p-i-ga", "p-cheoreom-gachi", "p-eul-reul", "p-wa-gwa"],
    ),
    _make_noun(
        "n-57-mal",
        "말",
        "palabra / idioma",
        animacy="inanimate",
        domain="language",
        pron_base="말",
        recommended=["p-euro", "p-eul-reul", "p-i-ga", "p-eun-neun"],
    ),
    _make_noun(
        "n-58-bal",
        "발",
        "pie",
        animacy="inanimate",
        domain="object",
        pron_base="발",
        recommended=["p-i-ga", "p-euro", "p-eul-reul"],
    ),
    _make_noun(
        "n-59-oneul",
        "오늘",
        "hoy",
        animacy="inanimate",
        domain="time",
        pron_base="오늘",
        recommended=["p-buteo", "p-kkaji", "p-eun-neun", "p-boda", "p-man"],
        is_time=True,
        is_deictic_time_no_e=True,
    ),
    _make_noun(
        "n-60-naeil",
        "내일",
        "mañana",
        animacy="inanimate",
        domain="time",
        pron_base="내일",
        recommended=["p-buteo", "p-kkaji", "p-eun-neun", "p-do"],
        is_time=True,
        is_deictic_time_no_e=True,
    ),
]
