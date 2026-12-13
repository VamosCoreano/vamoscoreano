#!/usr/bin/env python3
"""Assemble Vamos Coreano Partículas DB & quiz-engine.js compatible deck inside token_fire/."""
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(r"c:\Project\vamoscoreano\token_fire")
sys.path.insert(0, str(ROOT / "_parts"))

import core_data
import quiz_m1_m5
import quiz_m6_m10

KST = timezone(timedelta(hours=9))
NOW_ISO = datetime.now(KST).isoformat(timespec="seconds")

CONTEXT_QUIZ = list(quiz_m1_m5.CONTEXT_QUIZ_M1_M5) + list(quiz_m6_m10.CONTEXT_QUIZ_M6_M10)
QUIZ_DECK_ITEMS = list(quiz_m1_m5.QUIZ_DECK_M1_M5) + list(quiz_m6_m10.QUIZ_DECK_M6_M10)

# Build QuizEngineCompatibleDeck modules from MODULES + QUIZ_DECK_ITEMS
mod_counts = {}
for it in QUIZ_DECK_ITEMS:
    mid = int(it["moduleId"])
    mod_counts[mid] = mod_counts.get(mid, 0) + 1

deck_modules = []
for m in core_data.MODULES:
    mid = int(m["num"])
    deck_modules.append({
        "id": mid,
        "slug": m["slug"],
        "name": f"{m['titleEs']} ({m['titleKr']})",
        "count": mod_counts.get(mid, 0),
    })

phonetic_change_count = sum(1 for it in QUIZ_DECK_ITEMS if it.get("phoneticChange"))

registry_entry = {
    "id": "particulas",
    "title": "Partículas Esenciales · 180 Frases",
    "subtitle": "Entrena las 10 familias clave de partículas coreanas (은/는, 이/가, 을/를, 에/에서, (으)로, 도/만, 에게, 부터~까지, 의, 보다) en 10 módulos progresivos.",
    "badge": "TOPIK 1–2",
    "accent": "orange",
    "dataUrl": "../data/particulas-quiz-deck.json",
    "fallbackScript": "../data/particulas-quiz-deck.js",
    "fallbackGlobal": "PARTICULAS_QUIZ_DB",
    "moduleLabel": "Módulo",
    "wordCount": len(QUIZ_DECK_ITEMS),
    "moduleCount": len(deck_modules),
    "status": "active",
    "supportedModes": ["mixed", "mc", "tf", "match", "flashcard"],
}

quiz_deck = {
    "meta": {
        "version": "1.0",
        "deckId": "particulas",
        "generatedAt": NOW_ISO,
        "totalItems": len(QUIZ_DECK_ITEMS),
        "totalModules": len(deck_modules),
        "phoneticChangeCount": phonetic_change_count,
    },
    "registryEntry": registry_entry,
    "modules": deck_modules,
    "items": QUIZ_DECK_ITEMS,
}

particulas_db = {
    "meta": {
        "version": "1.0",
        "series": "particulas-a1-a2",
        "language": "es",
        "generatedAt": NOW_ISO,
        "specVersion": "01_LINGUISTIC_SPEC_PARTICULAS v1.0",
        "counts": {
            "modules": len(core_data.MODULES),
            "particles": len(core_data.PARTICLES),
            "stackingRules": len(core_data.STACKING_RULES),
            "contrastPairs": len(core_data.CONTRAST_PAIRS),
            "spanishTraps": len(core_data.SPANISH_TRAPS),
            "nounLabEntries": len(core_data.NOUN_LAB),
            "contextQuizQuestions": len(CONTEXT_QUIZ),
            "quizDeckItems": len(QUIZ_DECK_ITEMS),
        },
    },
    "modules": core_data.MODULES,
    "particles": core_data.PARTICLES,
    "stackingRules": core_data.STACKING_RULES,
    "contrastPairs": core_data.CONTRAST_PAIRS,
    "spanishTraps": core_data.SPANISH_TRAPS,
    "nounLab": core_data.NOUN_LAB,
    "contextQuiz": CONTEXT_QUIZ,
    "quizDeck": quiz_deck,
}

data_dir = ROOT / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# 1. particulas-db.json
db_json_str = json.dumps(particulas_db, ensure_ascii=False, indent=2)
(data_dir / "particulas-db.json").write_text(db_json_str + "\n", encoding="utf-8")

# 2. particulas-db.js (file:// local CORS fallback)
db_compact = json.dumps(particulas_db, ensure_ascii=False, separators=(",", ":"))
(data_dir / "particulas-db.js").write_text(
    "/* Auto-generated file:// local fallback for Vamos Coreano Partículas DB */\n"
    f"window.PARTICULAS_DB = {db_compact};\n",
    encoding="utf-8",
)

# 3. particulas-quiz-deck.json
deck_json_str = json.dumps(quiz_deck, ensure_ascii=False, indent=2)
(data_dir / "particulas-quiz-deck.json").write_text(deck_json_str + "\n", encoding="utf-8")

# 4. particulas-quiz-deck.js (file:// local CORS fallback for quiz-engine.js)
deck_compact = json.dumps(quiz_deck, ensure_ascii=False, separators=(",", ":"))
(data_dir / "particulas-quiz-deck.js").write_text(
    "/* Auto-generated file:// local fallback for Vamos Coreano quiz-engine.js Deck #2 */\n"
    f"window.PARTICULAS_QUIZ_DB = {deck_compact};\n",
    encoding="utf-8",
)

# 5. quiz-registry-patch.json (drop-in snippet for data/quiz-registry.json)
patch_obj = {
    "_comment": "Add this object to the 'decks' array in data/quiz-registry.json (and sync LOCAL_FALLBACK_REGISTRY in js/quiz-engine.js)",
    "deckEntry": registry_entry,
}
(data_dir / "quiz-registry-patch.json").write_text(
    json.dumps(patch_obj, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

print("[OK] Assembled token_fire/data/ deliverables:")
for fn in [
    "particulas-db.json",
    "particulas-db.js",
    "particulas-quiz-deck.json",
    "particulas-quiz-deck.js",
    "quiz-registry-patch.json",
]:
    sz = (data_dir / fn).stat().st_size
    print(f"  - data/{fn}: {sz / 1024:.1f} KB")
print("[COUNTS]", json.dumps(particulas_db["meta"]["counts"], ensure_ascii=False))

