/* ==========================================================================
   js/quiz-engine.js — Motor Global de Quiz y Flashcards (Vamos Coreano)
   - 100% Stateless (cero localStorage / cero sessionStorage / sin cuentas)
   - Multi-deck Data-Driven (lee data/quiz-registry.json + JSON de cada mazo)
   - 3 patrones de quiz repartidos uniformemente + Flashcards de sesión
   - Blindaje de integridad: cero homónimos ambiguos, cero duplicados en ronda
   ========================================================================== */
(function () {
  "use strict";

  const REGISTRY_URL = "../data/quiz-registry.json";

  /* Respaldo exclusivo para apertura local via file:// cuando CORS bloquea fetch */
  const LOCAL_FALLBACK_REGISTRY = {
    version: "1.0",
    decks: [
      {
        id: "topik1",
        title: "TOPIK I · Vocabulario 1500",
        subtitle: "Las 1.500 palabras esenciales para niveles 1 y 2 (A1–A2), organizadas en 12 módulos temáticos.",
        badge: "TOPIK 1–2",
        accent: "blue",
        dataUrl: "../data/topik1-vocab.json",
        fallbackScript: "../data/topik1-vocab.js",
        fallbackGlobal: "TOPIK1_VOCAB_DB",
        moduleLabel: "Módulo",
        wordCount: 1500,
        moduleCount: 12,
        status: "active",
        supportedModes: ["mixed", "mc", "tf", "match", "flashcard"]
      },
      {
        id: "particulas",
        title: "Partículas Esenciales · 180 Frases",
        subtitle: "Entrena las 10 familias clave de partículas coreanas (은/는, 이/가, 을/를, 에/에서, (으)로, 도/만, 에게, 부터~까지, 의, 보다) en 10 módulos progresivos.",
        badge: "TOPIK 1–2",
        accent: "orange",
        dataUrl: "../data/particulas-quiz-deck.json",
        fallbackScript: "../data/particulas-quiz-deck.js",
        fallbackGlobal: "PARTICULAS_QUIZ_DB",
        moduleLabel: "Módulo",
        wordCount: 180,
        moduleCount: 10,
        status: "active",
        supportedModes: ["mixed", "mc", "tf", "match", "flashcard"]
      }
    ]
  };

  /* Catálogo de modos (3 patrones de quiz en partes iguales + Flashcards, sin audio) */
  const MODE_CATALOG = [
    {
      id: "mixed",
      title: "Sesión mixta",
      sub: "3 patrones en partes iguales",
      desc: "Combina elección múltiple, verdadero/falso y pares 5×5 en partes exactamente iguales.",
      lengths: [6, 12, 18],
      defaultLength: 12,
      lengthLabel: "Preguntas por ronda",
      unitSingular: "pregunta",
      unitPlural: "preguntas"
    },
    {
      id: "mc",
      title: "Elección múltiple",
      sub: "Coreano ↔ Español",
      desc: "Alterna coreano → español y español → coreano con distractores de la misma categoría gramatical.",
      lengths: [10, 15, 25],
      defaultLength: 15,
      lengthLabel: "Preguntas por ronda",
      unitSingular: "pregunta",
      unitPlural: "preguntas"
    },
    {
      id: "tf",
      title: "Verdadero o Falso",
      sub: "Lectura y reflejo rápido",
      desc: "Decide al instante si la pareja coreano–español es correcta o falsa.",
      lengths: [10, 15, 25],
      defaultLength: 15,
      lengthLabel: "Preguntas por ronda",
      unitSingular: "pregunta",
      unitPlural: "preguntas"
    },
    {
      id: "match",
      title: "Empareja 5×5",
      sub: "Une 5 pares por tablero",
      desc: "Toca una palabra coreana y su significado en español hasta despejar el tablero.",
      lengths: [3, 5, 8],
      defaultLength: 5,
      lengthLabel: "Tableros por ronda",
      unitSingular: "tablero",
      unitPlural: "tableros"
    },
    {
      id: "flashcard",
      title: "Flashcards",
      sub: "Tarjetas de memoria",
      desc: "Voltea cada tarjeta para repasar significado, pronunciación y ejemplo sin presión.",
      lengths: [15, 25, 40],
      defaultLength: 25,
      lengthLabel: "Tarjetas por sesión",
      unitSingular: "tarjeta",
      unitPlural: "tarjetas"
    }
  ];

  const QUIZ_PATTERNS = ["mc", "tf", "match"];

  /* ========================================================================
     Utilidades puras (DOM seguro, aleatoriedad, normalización, iconos SVG)
     ======================================================================== */
  function normalizeKey(str) {
    return String(str || "")
      .trim()
      .toLowerCase()
      .replace(/\s+/g, " ");
  }

  function shuffle(array) {
    const arr = array.slice();
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = arr[i];
      arr[i] = arr[j];
      arr[j] = tmp;
    }
    return arr;
  }

  function formatNumber(n) {
    return Number(n || 0).toLocaleString("es-ES");
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function createSvgIcon(kind) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("width", "18");
    svg.setAttribute("height", "18");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2.2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");

    const paths = {
      mixed: ["M13 2 3 14h9l-1 8 10-12h-9l1-8Z"],
      mc: ["M9 11l3 3L22 4", "M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"],
      tf: ["M12 22c5.523 0 10-4.477 10-10S17.523 2 12 2 2 6.477 2 12s4.477 10 10 10Z", "m9 12 2 2 4-4"],
      match: ["M8 6h13", "M8 12h13", "M8 18h13", "M3 6h.01", "M3 12h.01", "M3 18h.01"],
      flashcard: ["M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z", "M7 12h10"],
      book: ["M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z", "M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"],
      arrow: ["M5 12h14", "m13 6 6 6-6 6"],
      check: ["M20 6 9 17l-5-5"],
      cross: ["M18 6 6 18", "M6 6l12 12"]
    };

    (paths[kind] || paths.mixed).forEach((d) => {
      const p = document.createElementNS(ns, "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    });
    return svg;
  }

  /* ========================================================================
     Normalización de mazo e índices de integridad (cero colisiones semánticas)
     ======================================================================== */
  function normalizeDeckData(raw, deckMeta) {
    if (!raw || !Array.isArray(raw.items)) {
      throw new Error("Formato de datos inválido: falta el arreglo items.");
    }

    const seenIds = new Set();
    const items = [];
    const krToMeanings = new Map();
    const esToKrs = new Map();
    const krCounts = new Map();
    const esCounts = new Map();

    for (let i = 0; i < raw.items.length; i += 1) {
      const r = raw.items[i];
      if (!r || !r.id) continue;
      const id = String(r.id).trim();
      if (!id || seenIds.has(id)) continue;

      const krClean = String(r.krClean || r.kr || "").trim();
      const kr = String(r.kr || krClean).trim();
      const es = String(r.es || "").trim();
      if (!krClean || !es) continue;

      seenIds.add(id);

      const normEs = normalizeKey(es);
      const exKr = String(r.exKr || "").trim();
      const exEs = String(r.exEs || "").trim();

      const item = {
        id,
        num: Number(r.num || i + 1),
        moduleId: Number(r.moduleId != null ? r.moduleId : (r.themeId != null ? r.themeId : 1)),
        moduleName: String(r.moduleName || r.theme || "").trim(),
        kr,
        krClean,
        homonym: r.homonym != null ? r.homonym : null,
        pron: String(r.pron || krClean).trim(),
        phoneticChange: Boolean(r.phoneticChange),
        es,
        normEs,
        pos: String(r.pos || "general").trim().toLowerCase(),
        posLabel: String(r.posLabel || "").trim(),
        exKr,
        exEs
      };

      items.push(item);

      if (!krToMeanings.has(krClean)) krToMeanings.set(krClean, new Set());
      krToMeanings.get(krClean).add(normEs);

      if (!esToKrs.has(normEs)) esToKrs.set(normEs, new Set());
      esToKrs.get(normEs).add(krClean);

      krCounts.set(krClean, (krCounts.get(krClean) || 0) + 1);
      esCounts.set(normEs, (esCounts.get(normEs) || 0) + 1);
    }

    /* Construir lista estándar de módulos (compatible con raw.modules o raw.themes) */
    const rawModules = Array.isArray(raw.modules)
      ? raw.modules
      : (Array.isArray(raw.themes) ? raw.themes : []);

    const moduleCountMap = new Map();
    items.forEach((it) => {
      moduleCountMap.set(it.moduleId, (moduleCountMap.get(it.moduleId) || 0) + 1);
    });

    const modules = [];
    if (rawModules.length > 0) {
      rawModules.forEach((m) => {
        const mid = Number(m.id);
        const count = moduleCountMap.get(mid) || 0;
        if (count > 0) {
          modules.push({
            id: mid,
            name: String(m.name || `${deckMeta.moduleLabel || "Módulo"} ${mid}`),
            count
          });
        }
      });
    } else {
      const sortedIds = [...moduleCountMap.keys()].sort((a, b) => a - b);
      sortedIds.forEach((mid) => {
        const sample = items.find((it) => it.moduleId === mid);
        modules.push({
          id: mid,
          name: (sample && sample.moduleName) || `${deckMeta.moduleLabel || "Módulo"} ${mid}`,
          count: moduleCountMap.get(mid) || 0
        });
      });
    }

    return {
      meta: deckMeta,
      items,
      modules,
      indexes: {
        krToMeanings,
        esToKrs,
        krCounts,
        esCounts
      }
    };
  }

  /* Verifica si dos ítems pueden generar ambigüedad en opciones, OX o 5×5 */
  function hasSemanticCollision(a, b, indexes) {
    if (!a || !b) return true;
    if (a.id === b.id) return true;
    if (a.krClean === b.krClean) return true;
    if (a.normEs === b.normEs) return true;

    const aMeanings = indexes.krToMeanings.get(a.krClean);
    if (aMeanings && aMeanings.has(b.normEs)) return true;

    const bMeanings = indexes.krToMeanings.get(b.krClean);
    if (bMeanings && bMeanings.has(a.normEs)) return true;

    const aKrs = indexes.esToKrs.get(a.normEs);
    if (aKrs && aKrs.has(b.krClean)) return true;

    const bKrs = indexes.esToKrs.get(b.normEs);
    if (bKrs && bKrs.has(a.krClean)) return true;

    return false;
  }

  function hasCollisionWithList(candidate, list, indexes) {
    for (let i = 0; i < list.length; i += 1) {
      if (hasSemanticCollision(candidate, list[i], indexes)) return true;
    }
    return false;
  }

  /* Selección en cascada de distractores seguros (mismo módulo+POS -> todo mazo+POS -> resto) */
  function pickSafeDistractors(target, count, scopeItems, allItems, indexes) {
    const picked = [];
    const tiers = [
      scopeItems.filter((it) => it.pos === target.pos),
      allItems.filter((it) => it.pos === target.pos),
      scopeItems,
      allItems
    ];

    for (let t = 0; t < tiers.length && picked.length < count; t += 1) {
      const candidates = shuffle(tiers[t]);
      for (let i = 0; i < candidates.length && picked.length < count; i += 1) {
        const cand = candidates[i];
        if (hasSemanticCollision(target, cand, indexes)) continue;
        if (hasCollisionWithList(cand, picked, indexes)) continue;
        picked.push(cand);
      }
    }
    return picked;
  }

  /* ========================================================================
     Generadores de los 3 patrones de Quiz + Planificador de Ronda Uniforme
     ======================================================================== */
  function buildMultipleChoiceQuestion(target, direction, scopeItems, allItems, indexes) {
    const distractors = pickSafeDistractors(target, 3, scopeItems, allItems, indexes);
    if (distractors.length < 3) return null;

    const rawOptions = shuffle([
      { item: target, isCorrect: true },
      ...distractors.map((item) => ({ item, isCorrect: false }))
    ]);

    return {
      pattern: "mc",
      direction, /* "kr-es" | "es-kr" */
      item: target,
      options: rawOptions.map((opt) => ({
        id: opt.item.id,
        label: direction === "kr-es" ? opt.item.es : opt.item.krClean,
        isCorrect: opt.isCorrect
      }))
    };
  }

  function buildTrueFalseQuestion(target, shouldBeTrue, scopeItems, allItems, indexes) {
    let shownEs = target.es;
    let isTrue = true;

    if (!shouldBeTrue) {
      const fakes = pickSafeDistractors(target, 1, scopeItems, allItems, indexes);
      if (fakes.length === 1) {
        shownEs = fakes[0].es;
        isTrue = false;
      }
    }

    return {
      pattern: "tf",
      item: target,
      shownKr: target.krClean,
      shownEs,
      isTrue
    };
  }

  function buildMatchQuestion(primaryPool, backupPool, indexes, usedIds) {
    const targetSize = 5;
    const picked = [];

    function fillFrom(pool, respectUsed) {
      const shuffled = shuffle(pool);
      for (let i = 0; i < shuffled.length && picked.length < targetSize; i += 1) {
        const cand = shuffled[i];
        if (respectUsed && usedIds.has(cand.id)) continue;
        if (hasCollisionWithList(cand, picked, indexes)) continue;
        picked.push(cand);
      }
    }

    fillFrom(primaryPool, true);
    if (picked.length < targetSize) fillFrom(primaryPool, false);
    if (picked.length < targetSize) fillFrom(backupPool, false);
    if (picked.length < 3) return null;

    picked.forEach((it) => usedIds.add(it.id));

    const leftItems = shuffle(picked.map((it) => ({ id: it.id, text: it.krClean, item: it })));
    const leftIdSeq = leftItems.map((x) => x.id).join("|");
    let rightItems = shuffle(picked.map((it) => ({ id: it.id, text: it.es, item: it })));

    /* Evitar que la columna derecha quede en el mismo orden exacto que la izquierda */
    for (let attempt = 0; attempt < 16; attempt += 1) {
      if (rightItems.map((x) => x.id).join("|") !== leftIdSeq) break;
      rightItems = shuffle(rightItems);
    }

    return {
      pattern: "match",
      items: picked,
      leftItems,
      rightItems
    };
  }

  /* Garantiza matemáticamente cero tableros 5×5 consecutivos en sesión mixta */
  function spreadPatternSlots(slots) {
    const matches = [];
    const others = [];
    slots.forEach((p) => {
      if (p === "match") matches.push(p);
      else others.push(p);
    });

    const base = shuffle(others);
    if (matches.length === 0) return base;
    if (matches.length > base.length + 1) return shuffle(slots);

    /* Hay (base.length + 1) huecos posibles; elegir matches.length huecos distintos impide adyacencia */
    const gaps = Array.from({ length: base.length + 1 }, (_, idx) => idx);
    const chosenGaps = shuffle(gaps).slice(0, matches.length).sort((a, b) => b - a);
    chosenGaps.forEach((gapIdx) => {
      base.splice(gapIdx, 0, "match");
    });
    return base;
  }

  function pickUnusedItem(pool, usedIds, predicate) {
    const filtered = predicate ? pool.filter(predicate) : pool;
    const fresh = filtered.filter((it) => !usedIds.has(it.id));
    const source = fresh.length > 0 ? fresh : filtered;
    if (source.length === 0) return null;
    const picked = source[Math.floor(Math.random() * source.length)];
    usedIds.add(picked.id);
    return picked;
  }

  function buildQuizRound({ deck, moduleId, mode, length, retryItems = null }) {
    const scopeItems = moduleId === "all"
      ? deck.items
      : deck.items.filter((it) => it.moduleId === Number(moduleId));

    const allItems = deck.items;
    const indexes = deck.indexes;
    const usedIds = new Set();

    /* Modo Flashcards (sesión sin almacenamiento) */
    if (mode === "flashcard") {
      const source = retryItems && retryItems.length > 0 ? retryItems : scopeItems;
      const count = retryItems && retryItems.length > 0
        ? source.length
        : Math.min(length, source.length);
      const cards = shuffle(source).slice(0, count);
      return {
        mode: "flashcard",
        isRetryRound: Boolean(retryItems && retryItems.length > 0),
        cards,
        questions: []
      };
    }

    /* Ronda específica para "Repite los errores" de esta sesión */
    if (retryItems && retryItems.length > 0) {
      const uniqueRetry = [];
      const seen = new Set();
      retryItems.forEach((it) => {
        if (it && !seen.has(it.id)) {
          seen.add(it.id);
          uniqueRetry.push(it);
        }
      });

      const retryQuestions = [];
      const ordered = shuffle(uniqueRetry);
      let mcToggle = 0;
      let tfToggle = 0;

      ordered.forEach((item, idx) => {
        let q = null;
        if (mode === "tf") {
          q = buildTrueFalseQuestion(item, tfToggle % 2 === 0, scopeItems, allItems, indexes);
          tfToggle += 1;
        } else if (mode === "mc") {
          q = buildMultipleChoiceQuestion(item, mcToggle % 2 === 0 ? "kr-es" : "es-kr", scopeItems, allItems, indexes);
          mcToggle += 1;
        } else {
          /* En mixed o match: alternar limpiamente entre mc y tf */
          if (idx % 2 === 0) {
            q = buildMultipleChoiceQuestion(item, mcToggle % 2 === 0 ? "kr-es" : "es-kr", scopeItems, allItems, indexes);
            mcToggle += 1;
          } else {
            q = buildTrueFalseQuestion(item, tfToggle % 2 === 0, scopeItems, allItems, indexes);
            tfToggle += 1;
          }
        }
        if (q) retryQuestions.push(q);
      });

      return {
        mode,
        isRetryRound: true,
        cards: [],
        questions: retryQuestions
      };
    }

    /* Construcción de slots de patrones */
    let patternSlots = [];
    if (mode === "mixed") {
      const basePerPattern = Math.floor(length / QUIZ_PATTERNS.length);
      const remainder = length % QUIZ_PATTERNS.length;
      const rotated = shuffle(QUIZ_PATTERNS);
      rotated.forEach((p, idx) => {
        const n = basePerPattern + (idx < remainder ? 1 : 0);
        for (let k = 0; k < n; k += 1) patternSlots.push(p);
      });
      patternSlots = spreadPatternSlots(patternSlots);
    } else {
      for (let k = 0; k < length; k += 1) patternSlots.push(mode);
    }

    /* Alternancia balanceada 50/50 para direcciones MC y valores True/False */
    const mcCount = patternSlots.filter((p) => p === "mc").length;
    const mcDirs = shuffle(
      Array.from({ length: mcCount }, (_, i) => (i % 2 === 0 ? "kr-es" : "es-kr"))
    );
    let mcCursor = 0;

    const tfCount = patternSlots.filter((p) => p === "tf").length;
    const tfTruths = shuffle(
      Array.from({ length: tfCount }, (_, i) => i % 2 === 0)
    );
    let tfCursor = 0;

    const questions = [];

    for (let s = 0; s < patternSlots.length; s += 1) {
      const pat = patternSlots[s];
      let q = null;

      if (pat === "match") {
        q = buildMatchQuestion(scopeItems, allItems, indexes, usedIds);
      } else if (pat === "tf") {
        const target = pickUnusedItem(scopeItems, usedIds);
        if (target) {
          const shouldBeTrue = tfTruths[tfCursor] !== undefined ? tfTruths[tfCursor] : (tfCursor % 2 === 0);
          tfCursor += 1;
          q = buildTrueFalseQuestion(target, shouldBeTrue, scopeItems, allItems, indexes);
        }
      } else if (pat === "mc") {
        const target = pickUnusedItem(scopeItems, usedIds);
        if (target) {
          const dir = mcDirs[mcCursor] || (mcCursor % 2 === 0 ? "kr-es" : "es-kr");
          mcCursor += 1;
          q = buildMultipleChoiceQuestion(target, dir, scopeItems, allItems, indexes);
        }
      }

      /* Respaldo seguro si un mazo futuro no soporta el patrón puntual */
      if (!q) {
        const fallbackTarget = pickUnusedItem(scopeItems, usedIds);
        if (fallbackTarget) {
          q = buildMultipleChoiceQuestion(fallbackTarget, "kr-es", scopeItems, allItems, indexes);
        }
      }

      if (q) questions.push(q);
    }

    return {
      mode,
      isRetryRound: false,
      cards: [],
      questions
    };
  }

  /* ========================================================================
     Exportación de utilidades puras para pruebas automatizadas (solo lectura)
     ======================================================================== */
  window.VamosQuizCore = Object.freeze({
    MODE_CATALOG,
    QUIZ_PATTERNS,
    normalizeDeckData,
    hasSemanticCollision,
    buildQuizRound
  });

  /* Si no existe el DOM de quiz.html (p. ej. test headless), detener aquí */
  const screenDecks = document.getElementById("qz-screen-decks");
  if (!screenDecks) return;

  /* ========================================================================
     Estado en memoria (100% Stateless — cero localStorage / sessionStorage)
     ======================================================================== */
  const deckCache = new Map();
  const appState = {
    registry: null,
    activeDeckMeta: null,
    activeDeck: null,
    selectedModuleId: "all",
    selectedMode: "mixed",
    selectedLength: 12,
    screen: "decks", /* "decks" | "setup" | "arena" | "summary" */
    session: null
  };

  /* Referencias DOM */
  const dom = {
    screenDecks,
    screenSetup: document.getElementById("qz-screen-setup"),
    screenArena: document.getElementById("qz-screen-arena"),
    screenSummary: document.getElementById("qz-screen-summary"),

    subbar: document.getElementById("qz-subbar"),
    subbarHome: document.getElementById("qz-subbar-home"),
    subbarMeta: document.getElementById("qz-subbar-meta"),

    deckGrid: document.getElementById("qz-deck-grid"),
    loadError: document.getElementById("qz-load-error"),

    btnBackDecks: document.getElementById("qz-btn-back-decks"),
    setupBadge: document.getElementById("qz-setup-deck-badge"),
    setupTitle: document.getElementById("qz-setup-title"),
    setupSubtitle: document.getElementById("qz-setup-subtitle"),
    moduleHint: document.getElementById("qz-module-selection-hint"),
    moduleGrid: document.getElementById("qz-module-grid"),
    modeDesc: document.getElementById("qz-mode-desc"),
    modeGrid: document.getElementById("qz-mode-grid"),
    lengthLabel: document.getElementById("qz-length-label"),
    lengthPills: document.getElementById("qz-length-pills"),
    btnStart: document.getElementById("qz-btn-start"),

    btnExit: document.getElementById("qz-btn-exit"),
    hudScope: document.getElementById("qz-hud-scope"),
    hudCounter: document.getElementById("qz-hud-counter"),
    progressBar: document.getElementById("qz-progress-bar"),
    progressFill: document.getElementById("qz-progress-fill"),
    streakBadge: document.getElementById("qz-streak-badge"),
    streakValue: document.getElementById("qz-streak-value"),
    retryBanner: document.getElementById("qz-retry-banner"),
    stage: document.getElementById("qz-stage"),

    feedback: document.getElementById("qz-feedback"),
    feedbackIcon: document.getElementById("qz-feedback-icon"),
    feedbackTitle: document.getElementById("qz-feedback-title"),
    feedbackDetail: document.getElementById("qz-feedback-detail"),
    feedbackExample: document.getElementById("qz-feedback-example"),
    btnNext: document.getElementById("qz-btn-next"),

    summaryKicker: document.getElementById("qz-summary-kicker"),
    summaryTitle: document.getElementById("qz-summary-title"),
    summarySub: document.getElementById("qz-summary-sub"),
    statsGrid: document.getElementById("qz-stats-grid"),
    mistakesWrap: document.getElementById("qz-mistakes-wrap"),
    mistakesList: document.getElementById("qz-mistakes-list"),
    btnRetryMistakes: document.getElementById("qz-btn-retry-mistakes"),
    btnPlayAgain: document.getElementById("qz-btn-play-again"),
    btnChangeModule: document.getElementById("qz-btn-change-module"),
    btnChangeDeck: document.getElementById("qz-btn-change-deck")
  };

  /* ========================================================================
     Carga de datos (HTTP fetch + fallback limpio para file:// local)
     ======================================================================== */
  function loadScriptFallback(src, globalName) {
    return new Promise((resolve, reject) => {
      if (window[globalName]) {
        resolve(window[globalName]);
        return;
      }
      const script = document.createElement("script");
      script.src = src;
      script.onload = () => {
        if (window[globalName]) resolve(window[globalName]);
        else reject(new Error(`No se encontró ${globalName} en ${src}`));
      };
      script.onerror = () => reject(new Error(`Error cargando respaldo local ${src}`));
      document.head.appendChild(script);
    });
  }

  async function loadRegistry() {
    try {
      const res = await fetch(REGISTRY_URL, { cache: "no-cache" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      if (!json || !Array.isArray(json.decks)) throw new Error("Registro inválido");
      return json;
    } catch (err) {
      if (location.protocol === "file:") {
        return LOCAL_FALLBACK_REGISTRY;
      }
      throw err;
    }
  }

  async function loadDeck(deckMeta) {
    if (deckCache.has(deckMeta.id)) {
      return deckCache.get(deckMeta.id);
    }

    let rawData = null;
    try {
      const res = await fetch(deckMeta.dataUrl, { cache: "no-cache" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      rawData = await res.json();
    } catch (err) {
      if (location.protocol === "file:" && deckMeta.fallbackScript && deckMeta.fallbackGlobal) {
        rawData = await loadScriptFallback(deckMeta.fallbackScript, deckMeta.fallbackGlobal);
      } else {
        throw err;
      }
    }

    const normalized = normalizeDeckData(rawData, deckMeta);
    deckCache.set(deckMeta.id, normalized);
    return normalized;
  }

  /* ========================================================================
     Navegación entre las 4 pantallas (One Action, One Screen)
     ======================================================================== */
  function showScreen(name) {
    appState.screen = name;
    dom.screenDecks.hidden = name !== "decks";
    dom.screenSetup.hidden = name !== "setup";
    dom.screenArena.hidden = name !== "arena";
    dom.screenSummary.hidden = name !== "summary";

    if (dom.subbar) dom.subbar.hidden = name === "arena";
    if (dom.subbarHome) dom.subbarHome.hidden = name === "setup";
    if (dom.btnBackDecks) dom.btnBackDecks.hidden = name !== "setup";
    if (dom.subbarMeta) dom.subbarMeta.hidden = name === "setup";
    if (dom.setupBadge) dom.setupBadge.hidden = name !== "setup";

    if (name !== "arena") hideFeedback();
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function showLoadError(message) {
    dom.loadError.textContent = message;
    dom.loadError.hidden = false;
  }

  function clearLoadError() {
    dom.loadError.textContent = "";
    dom.loadError.hidden = true;
  }

  /* ========================================================================
     [SCREEN 1] Renderizado de Temas Globales
     ======================================================================== */
  function getDeckUnit(deckMeta) {
    if (deckMeta && deckMeta.id === "particulas") {
      return { plural: "frases", singular: "frase", short: "fr." };
    }
    return { plural: "palabras", singular: "palabra", short: "pal." };
  }

  function renderDecksScreen() {
    dom.deckGrid.replaceChildren();
    clearLoadError();

    const activeDecks = (appState.registry.decks || []).filter((d) => d.status !== "hidden");
    if (activeDecks.length === 0) {
      showLoadError("Aún no hay temas de quiz disponibles.");
      return;
    }

    activeDecks.forEach((deckMeta) => {
      const card = el("button", "qz-deck-card res-item-card");
      card.type = "button";
      card.dataset.deckId = deckMeta.id;
      card.dataset.accent = deckMeta.accent || "blue";

      const head = el("div", "qz-deck-card-head");
      const iconBox = el("span", "qz-deck-icon");
      iconBox.appendChild(createSvgIcon("book"));
      const tag = el("span", "qz-deck-tag", deckMeta.badge || "QUIZ");
      head.append(iconBox, tag);

      const body = el("div", "qz-deck-body");
      body.append(
        el("h2", "", deckMeta.title),
        el("p", "", deckMeta.subtitle)
      );

      const foot = el("div", "qz-deck-foot");
      const unit = getDeckUnit(deckMeta);
      const statsText = `${formatNumber(deckMeta.wordCount)} ${unit.plural} · ${deckMeta.moduleCount} ${(deckMeta.moduleLabel || "Módulo").toLowerCase()}s`;
      const cta = el("span", "qz-deck-cta");
      cta.append(el("span", "", "Elegir módulos"), createSvgIcon("arrow"));
      foot.append(el("span", "", statsText), cta);

      card.append(head, body, foot);
      card.addEventListener("click", () => openDeckSetup(deckMeta));
      dom.deckGrid.appendChild(card);
    });

    showScreen("decks");
  }

  async function openDeckSetup(deckMeta) {
    clearLoadError();
    try {
      const deck = await loadDeck(deckMeta);
      appState.activeDeckMeta = deckMeta;
      appState.activeDeck = deck;
      appState.selectedModuleId = "all";

      const supported = deckMeta.supportedModes || MODE_CATALOG.map((m) => m.id);
      if (!supported.includes(appState.selectedMode)) {
        appState.selectedMode = supported[0] || "mixed";
      }
      const modeCfg = getModeConfig(appState.selectedMode);
      appState.selectedLength = modeCfg.defaultLength;

      renderSetupScreen();
      showScreen("setup");
    } catch (err) {
      if (dom.deckGrid.children.length === 0) {
        renderDecksScreen();
      }
      showLoadError("No pudimos cargar los datos de este tema. Recarga la página e inténtalo de nuevo.");
      console.error("[VamosQuiz] Error al cargar mazo:", err);
    }
  }

  /* ========================================================================
     [SCREEN 2] Renderizado de Módulos (Todos + Módulo 1..N) y Modos
     ======================================================================== */
  function getModeConfig(modeId) {
    return MODE_CATALOG.find((m) => m.id === modeId) || MODE_CATALOG[0];
  }

  function getSelectedScopeLabel() {
    const deck = appState.activeDeck;
    if (!deck) return "";
    if (appState.selectedModuleId === "all") {
      return `Todos (${formatNumber(deck.items.length)})`;
    }
    const mod = deck.modules.find((m) => m.id === Number(appState.selectedModuleId));
    const label = deck.meta.moduleLabel || "Módulo";
    return mod ? `${label} ${mod.id} · ${mod.name}` : `${label} ${appState.selectedModuleId}`;
  }

  function renderSetupScreen() {
    const deck = appState.activeDeck;
    const meta = appState.activeDeckMeta;
    const modLabel = meta.moduleLabel || "Módulo";
    const unit = getDeckUnit(meta);

    dom.setupBadge.textContent = meta.badge || "QUIZ";
    dom.setupTitle.textContent = meta.title;
    dom.setupSubtitle.textContent = "Elige el módulo que quieres practicar y selecciona tu modo preferido.";

    /* 1. Renderizar Todos + Módulo 1..N */
    dom.moduleGrid.replaceChildren();

    const allBtn = el("button", "qz-module-btn is-all");
    allBtn.type = "button";
    allBtn.setAttribute("role", "radio");
    allBtn.dataset.moduleId = "all";
    const allTop = el("div", "qz-module-top");
    allTop.append(
      el("span", "qz-module-num", "TODOS"),
      el("span", "qz-module-name", `Todo el temario (${deck.modules.length} ${modLabel.toLowerCase()}s)`)
    );
    allBtn.append(allTop, el("span", "qz-module-count", `${formatNumber(deck.items.length)} ${unit.plural}`));
    allBtn.addEventListener("click", () => selectModule("all"));
    dom.moduleGrid.appendChild(allBtn);

    deck.modules.forEach((mod) => {
      const btn = el("button", "qz-module-btn");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.dataset.moduleId = String(mod.id);

      const top = el("div", "qz-module-top");
      top.append(
        el("span", "qz-module-num", `${modLabel} ${mod.id}`),
        el("span", "qz-module-count", `${mod.count} ${unit.short}`)
      );
      btn.append(top, el("span", "qz-module-name", mod.name));
      btn.addEventListener("click", () => selectModule(String(mod.id)));
      dom.moduleGrid.appendChild(btn);
    });

    /* 2. Renderizar los 6 modos disponibles */
    const supported = new Set(meta.supportedModes || MODE_CATALOG.map((m) => m.id));
    dom.modeGrid.replaceChildren();

    MODE_CATALOG.filter((m) => supported.has(m.id)).forEach((modeCfg) => {
      const btn = el("button", "qz-mode-btn");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.dataset.mode = modeCfg.id;

      const ico = el("span", "qz-mode-ico");
      ico.appendChild(createSvgIcon(modeCfg.id));

      const copy = el("span", "qz-mode-copy");
      copy.append(
        el("span", "qz-mode-title", modeCfg.title),
        el("span", "qz-mode-sub", modeCfg.sub)
      );

      btn.append(ico, copy);
      btn.addEventListener("click", () => selectMode(modeCfg.id));
      dom.modeGrid.appendChild(btn);
    });

    syncSetupUI();
  }

  function selectModule(moduleId) {
    appState.selectedModuleId = moduleId;
    syncSetupUI();
  }

  function selectMode(modeId) {
    appState.selectedMode = modeId;
    const cfg = getModeConfig(modeId);
    if (!cfg.lengths.includes(appState.selectedLength)) {
      appState.selectedLength = cfg.defaultLength;
    }
    syncSetupUI();
  }

  function selectLength(len) {
    appState.selectedLength = Number(len);
    syncSetupUI();
  }

  function syncSetupUI() {
    const deck = appState.activeDeck;
    if (!deck) return;

    const scopeCount = appState.selectedModuleId === "all"
      ? deck.items.length
      : (deck.modules.find((m) => m.id === Number(appState.selectedModuleId))?.count || 0);

    const unit = getDeckUnit(appState.activeDeckMeta);
    dom.moduleHint.textContent = `${formatNumber(scopeCount)} ${scopeCount === 1 ? unit.singular : unit.plural} en este alcance`;

    [...dom.moduleGrid.querySelectorAll(".qz-module-btn")].forEach((btn) => {
      const selected = btn.dataset.moduleId === String(appState.selectedModuleId);
      btn.classList.toggle("is-selected", selected);
      btn.setAttribute("aria-checked", String(selected));
    });

    const modeCfg = getModeConfig(appState.selectedMode);
    dom.modeDesc.textContent = modeCfg.desc;

    [...dom.modeGrid.querySelectorAll(".qz-mode-btn")].forEach((btn) => {
      const selected = btn.dataset.mode === appState.selectedMode;
      btn.classList.toggle("is-selected", selected);
      btn.setAttribute("aria-checked", String(selected));
    });

    /* Sincronizar píldoras de cantidad */
    dom.lengthLabel.textContent = modeCfg.lengthLabel;
    dom.lengthPills.replaceChildren();
    modeCfg.lengths.forEach((val) => {
      const pill = el("button", "qz-length-pill", String(val));
      pill.type = "button";
      pill.setAttribute("role", "radio");
      const selected = val === appState.selectedLength;
      pill.classList.toggle("is-selected", selected);
      pill.setAttribute("aria-checked", String(selected));
      pill.addEventListener("click", () => selectLength(val));
      dom.lengthPills.appendChild(pill);
    });
  }

  /* ========================================================================
     [SCREEN 3] Ciclo de vida de la Sesión (Arena de Práctica)
     ======================================================================== */
  function startSession({ retryItems = null } = {}) {
    const round = buildQuizRound({
      deck: appState.activeDeck,
      moduleId: appState.selectedModuleId,
      mode: appState.selectedMode,
      length: appState.selectedLength,
      retryItems
    });

    const total = round.mode === "flashcard" ? round.cards.length : round.questions.length;
    if (total === 0) return;

    appState.session = {
      mode: round.mode,
      isRetryRound: round.isRetryRound,
      questions: round.questions,
      cards: round.cards.slice(),
      initialCardTotal: round.cards.length,
      knownCardIds: new Set(),
      againCardMap: new Map(), /* palabras marcadas "Otra vez" en flashcards */
      index: 0,
      answered: false,
      correctCount: 0,
      streak: 0,
      bestStreak: 0,
      mistakesMap: new Map(), /* item.id -> item (solo de esta sesión, sin guardar) */
      currentWidget: null
    };

    dom.retryBanner.hidden = !round.isRetryRound;
    dom.hudScope.textContent = getSelectedScopeLabel();
    hideFeedback();
    showScreen("arena");

    if (round.mode === "flashcard") {
      dom.streakBadge.hidden = true;
      renderFlashcardStep();
    } else {
      updateStreakUI(false);
      renderQuizStep();
    }
  }

  function updateHudProgress(completedSteps, totalSteps, labelText) {
    const pct = totalSteps > 0 ? Math.min(100, Math.round((completedSteps / totalSteps) * 100)) : 0;
    dom.hudCounter.textContent = labelText;
    dom.progressFill.style.width = `${pct}%`;
    dom.progressBar.setAttribute("aria-valuenow", String(pct));
  }

  function updateStreakUI(pop) {
    const s = appState.session;
    if (!s || s.mode === "flashcard") {
      dom.streakBadge.hidden = true;
      return;
    }
    if (s.streak >= 2) {
      dom.streakBadge.hidden = false;
      dom.streakValue.textContent = String(s.streak);
      if (pop) {
        dom.streakBadge.classList.remove("is-pop");
        void dom.streakBadge.offsetWidth;
        dom.streakBadge.classList.add("is-pop");
      }
    } else {
      dom.streakBadge.hidden = true;
    }
  }

  function hideFeedback() {
    dom.feedback.hidden = true;
    dom.feedback.classList.remove("is-correct", "is-wrong");
    dom.btnNext.style.removeProperty("--bx");
    dom.btnNext.style.removeProperty("--by");
  }

  function showFeedback({ isCorrect, title, detail, exampleKr, exampleEs }) {
    dom.feedback.classList.remove("is-correct", "is-wrong");
    dom.feedback.classList.add(isCorrect ? "is-correct" : "is-wrong");

    dom.feedbackIcon.replaceChildren(createSvgIcon(isCorrect ? "check" : "cross"));
    dom.feedbackTitle.textContent = title;
    dom.feedbackDetail.textContent = detail;

    if (exampleKr) {
      dom.feedbackExample.textContent = exampleEs ? `${exampleKr} — ${exampleEs}` : exampleKr;
      dom.feedbackExample.hidden = false;
    } else {
      dom.feedbackExample.textContent = "";
      dom.feedbackExample.hidden = true;
    }

    const s = appState.session;
    const isLast = s && s.index >= s.questions.length - 1;
    dom.btnNext.querySelector("span").textContent = isLast ? "Ver resultados" : "Continúa";

    dom.btnNext.style.removeProperty("--bx");
    dom.btnNext.style.removeProperty("--by");
    dom.feedback.hidden = false;
  }

  function formatWordLine(item) {
    const pronPart = item.phoneticChange && item.pron ? ` [${item.pron}]` : "";
    return `${item.krClean}${pronPart} — ${item.es}`;
  }

  function recordQuizOutcome({ isCorrect, missedItems, feedbackDetail, exampleItem }) {
    const s = appState.session;
    if (!s || s.answered) return;
    s.answered = true;

    if (isCorrect) {
      s.correctCount += 1;
      s.streak += 1;
      if (s.streak > s.bestStreak) s.bestStreak = s.streak;
      updateStreakUI(true);
    } else {
      s.streak = 0;
      updateStreakUI(false);
      (missedItems || []).forEach((it) => {
        if (it && it.id) s.mistakesMap.set(it.id, it);
      });
    }

    updateHudProgress(s.index + 1, s.questions.length, `${s.index + 1} / ${s.questions.length}`);

    showFeedback({
      isCorrect,
      title: isCorrect ? "¡Correcto!" : "Respuesta correcta",
      detail: feedbackDetail,
      exampleKr: exampleItem ? exampleItem.exKr : "",
      exampleEs: exampleItem ? exampleItem.exEs : ""
    });
  }

  function advanceQuizStep() {
    const s = appState.session;
    if (!s || !s.answered) return;

    if (s.index + 1 >= s.questions.length) {
      renderSummaryScreen();
      return;
    }

    s.index += 1;
    s.answered = false;
    hideFeedback();
    renderQuizStep();
  }

  /* ========================================================================
     Renderizadores de cada patrón (MC / TF / Match 5×5 / Flashcard)
     ======================================================================== */
  function renderQuizStep() {
    const s = appState.session;
    const q = s.questions[s.index];
    s.currentWidget = null;
    dom.stage.replaceChildren();

    updateHudProgress(s.index, s.questions.length, `${s.index + 1} / ${s.questions.length}`);

    if (q.pattern === "mc") renderMultipleChoice(q);
    else if (q.pattern === "tf") renderTrueFalse(q);
    else if (q.pattern === "match") renderMatchBoard(q);
  }

  /* --- Patrón 1: Elección Múltiple --- */
  function renderMultipleChoice(q) {
    const card = el("div", "qz-card");
    const kicker = el("div", "qz-card-kicker-row");
    kicker.append(
      el("span", "qz-pattern-tag", q.direction === "kr-es" ? "Coreano → Español" : "Español → Coreano"),
      el("span", "qz-pos-tag", q.item.posLabel || "Vocabulario")
    );

    const unit = getDeckUnit(appState.activeDeckMeta);
    const instr = el(
      "p",
      "qz-prompt-instruction",
      q.direction === "kr-es" ? "Elige el significado correcto:" : `Elige la ${unit.singular} en coreano:`
    );

    const promptMain = el(
      "div",
      q.direction === "kr-es" ? "qz-prompt-main is-kr" : "qz-prompt-main",
      q.direction === "kr-es" ? q.item.krClean : q.item.es
    );
    if (q.direction === "kr-es") promptMain.setAttribute("lang", "ko");

    const grid = el("div", "qz-options-grid");
    const buttons = [];

    q.options.forEach((opt, idx) => {
      const btn = el("button", "qz-opt-btn");
      btn.type = "button";
      btn.dataset.index = String(idx);

      const keyBadge = el("span", "qz-opt-key", String(idx + 1));
      const label = el("span", q.direction === "es-kr" ? "qz-opt-label is-kr" : "qz-opt-label", opt.label);
      if (q.direction === "es-kr") label.setAttribute("lang", "ko");

      btn.append(keyBadge, label);
      btn.addEventListener("click", () => handleSelect(idx));
      buttons.push(btn);
      grid.appendChild(btn);
    });

    function handleSelect(chosenIdx) {
      if (appState.session.answered) return;
      const chosen = q.options[chosenIdx];
      if (!chosen) return;

      buttons.forEach((btn, i) => {
        btn.disabled = true;
        if (q.options[i].isCorrect) {
          btn.classList.add("is-correct");
        } else if (i === chosenIdx) {
          btn.classList.add("is-wrong");
        } else {
          btn.classList.add("is-dimmed");
        }
      });

      recordQuizOutcome({
        isCorrect: chosen.isCorrect,
        missedItems: chosen.isCorrect ? [] : [q.item],
        feedbackDetail: formatWordLine(q.item),
        exampleItem: q.item
      });
    }

    appState.session.currentWidget = {
      type: "mc",
      selectIndex: handleSelect
    };

    card.append(kicker, instr, promptMain, grid);
    dom.stage.appendChild(card);
  }

  /* --- Patrón 2: Verdadero o Falso (OX) --- */
  function renderTrueFalse(q) {
    const card = el("div", "qz-card");
    const kicker = el("div", "qz-card-kicker-row");
    kicker.append(
      el("span", "qz-pattern-tag", "Verdadero o Falso"),
      el("span", "qz-pos-tag", q.item.posLabel || "Vocabulario")
    );

    const unit = getDeckUnit(appState.activeDeckMeta);
    const instr = el("p", "qz-prompt-instruction", `¿Corresponde esta ${unit.singular} a su significado?`);

    const pairBox = el("div", "qz-tf-pair");
    const krEl = el("div", "qz-tf-kr", q.shownKr);
    krEl.setAttribute("lang", "ko");
    const eqEl = el("span", "qz-tf-divider", "=");
    const esEl = el("div", "qz-tf-es", q.shownEs);
    pairBox.append(krEl, eqEl, esEl);

    const actions = el("div", "qz-tf-actions");
    const btnFalse = el("button", "qz-tf-btn");
    btnFalse.type = "button";
    btnFalse.dataset.choice = "false";
    btnFalse.append(createSvgIcon("cross"), el("span", "", "Falso"));

    const btnTrue = el("button", "qz-tf-btn");
    btnTrue.type = "button";
    btnTrue.dataset.choice = "true";
    btnTrue.append(createSvgIcon("check"), el("span", "", "Verdadero"));

    function handleChoice(userSaysTrue) {
      if (appState.session.answered) return;
      const isCorrect = userSaysTrue === q.isTrue;

      btnFalse.disabled = true;
      btnTrue.disabled = true;

      const correctBtn = q.isTrue ? btnTrue : btnFalse;
      const chosenBtn = userSaysTrue ? btnTrue : btnFalse;
      const otherBtn = userSaysTrue ? btnFalse : btnTrue;

      if (isCorrect) {
        chosenBtn.classList.add("is-correct");
        otherBtn.classList.add("is-dimmed");
      } else {
        chosenBtn.classList.add("is-wrong");
        correctBtn.classList.add("is-correct");
      }

      recordQuizOutcome({
        isCorrect,
        missedItems: isCorrect ? [] : [q.item],
        feedbackDetail: formatWordLine(q.item),
        exampleItem: q.item
      });
    }

    btnFalse.addEventListener("click", () => handleChoice(false));
    btnTrue.addEventListener("click", () => handleChoice(true));

    appState.session.currentWidget = {
      type: "tf",
      choose: handleChoice
    };

    actions.append(btnFalse, btnTrue);
    card.append(kicker, instr, pairBox, actions);
    dom.stage.appendChild(card);
  }

  /* --- Patrón 3: Empareja 5×5 (Tablero interactivo sin arrastre) --- */
  function renderMatchBoard(q) {
    const card = el("div", "qz-card");
    const kicker = el("div", "qz-card-kicker-row");
    kicker.append(
      el("span", "qz-pattern-tag", `Empareja ${q.items.length}×${q.items.length}`),
      el("span", "qz-pos-tag", "Toca cada par")
    );

    const unit = getDeckUnit(appState.activeDeckMeta);
    const instr = el("p", "qz-prompt-instruction", `Toca una ${unit.singular} coreana y luego su significado en español.`);
    const statusRow = el("div", "qz-match-status");
    const matchedText = el("span", "", `Pares encontrados: 0 / ${q.items.length}`);
    const errorText = el("span", "", "Errores: 0");
    statusRow.append(matchedText, errorText);

    const board = el("div", "qz-match-board");
    const colLeft = el("div", "qz-match-col");
    const colRight = el("div", "qz-match-col");

    let selectedLeft = null;
    let selectedRight = null;
    let matchedCount = 0;
    let boardMistakeCount = 0;
    let busy = false;
    const boardMissedItems = new Map();

    const leftButtons = new Map();
    const rightButtons = new Map();

    function clearSelection() {
      if (selectedLeft) selectedLeft.btn.classList.remove("is-selected");
      if (selectedRight) selectedRight.btn.classList.remove("is-selected");
      selectedLeft = null;
      selectedRight = null;
    }

    function evaluatePair() {
      if (!selectedLeft || !selectedRight) return;
      const l = selectedLeft;
      const r = selectedRight;

      if (l.entry.id === r.entry.id) {
        l.btn.classList.remove("is-selected");
        r.btn.classList.remove("is-selected");
        l.btn.classList.add("is-matched");
        r.btn.classList.add("is-matched");
        l.btn.disabled = true;
        r.btn.disabled = true;
        selectedLeft = null;
        selectedRight = null;

        matchedCount += 1;
        matchedText.textContent = `Pares encontrados: ${matchedCount} / ${q.items.length}`;

        if (matchedCount >= q.items.length) {
          const perfectBoard = boardMistakeCount === 0;
          const missedArr = [...boardMissedItems.values()];
          recordQuizOutcome({
            isCorrect: perfectBoard,
            missedItems: missedArr,
            feedbackDetail: perfectBoard
              ? `¡Tablero perfecto! Uniste los ${q.items.length} pares sin errores.`
              : `Completaste el tablero con ${boardMistakeCount} fallo${boardMistakeCount === 1 ? "" : "s"}. Revisa las ${unit.plural} al final.`,
            exampleItem: null
          });
        }
      } else {
        busy = true;
        boardMistakeCount += 1;
        errorText.textContent = `Errores: ${boardMistakeCount}`;
        boardMissedItems.set(l.entry.item.id, l.entry.item);
        boardMissedItems.set(r.entry.item.id, r.entry.item);

        l.btn.classList.remove("is-selected");
        r.btn.classList.remove("is-selected");
        l.btn.classList.add("is-error");
        r.btn.classList.add("is-error");

        setTimeout(() => {
          l.btn.classList.remove("is-error");
          r.btn.classList.remove("is-error");
          selectedLeft = null;
          selectedRight = null;
          busy = false;
        }, 380);
      }
    }

    q.leftItems.forEach((entry) => {
      const btn = el("button", "qz-match-pill is-kr", entry.text);
      btn.type = "button";
      btn.setAttribute("lang", "ko");
      btn.addEventListener("click", () => {
        if (busy || btn.disabled || appState.session.answered) return;
        if (selectedLeft && selectedLeft.btn === btn) {
          btn.classList.remove("is-selected");
          selectedLeft = null;
          return;
        }
        if (selectedLeft) selectedLeft.btn.classList.remove("is-selected");
        selectedLeft = { btn, entry };
        btn.classList.add("is-selected");
        if (selectedRight) evaluatePair();
      });
      leftButtons.set(entry.id, btn);
      colLeft.appendChild(btn);
    });

    q.rightItems.forEach((entry) => {
      const btn = el("button", "qz-match-pill", entry.text);
      btn.type = "button";
      btn.addEventListener("click", () => {
        if (busy || btn.disabled || appState.session.answered) return;
        if (selectedRight && selectedRight.btn === btn) {
          btn.classList.remove("is-selected");
          selectedRight = null;
          return;
        }
        if (selectedRight) selectedRight.btn.classList.remove("is-selected");
        selectedRight = { btn, entry };
        btn.classList.add("is-selected");
        if (selectedLeft) evaluatePair();
      });
      rightButtons.set(entry.id, btn);
      colRight.appendChild(btn);
    });

    appState.session.currentWidget = {
      type: "match",
      clearSelection
    };

    board.append(colLeft, colRight);
    card.append(kicker, instr, statusRow, board);
    dom.stage.appendChild(card);
  }

  /* --- Patrón 4: Flashcards (Modo Memoria Stateless en Sesión) --- */
  function renderFlashcardStep() {
    const s = appState.session;
    hideFeedback();
    dom.stage.replaceChildren();

    if (s.cards.length === 0) {
      renderSummaryScreen();
      return;
    }

    const item = s.cards[0];
    const knownCount = s.knownCardIds.size;
    updateHudProgress(knownCount, s.initialCardTotal, `${knownCount} / ${s.initialCardTotal}`);

    const wrap = el("div", "qz-fc-wrap");
    const scene = el("div", "qz-fc-scene");
    const cardBtn = el("button", "qz-fc-card");
    cardBtn.type = "button";
    cardBtn.setAttribute("aria-label", "Voltear tarjeta");

    /* Cara frontal (Coreano) */
    const front = el("div", "qz-fc-face qz-fc-front");
    front.append(
      el("span", "qz-pos-tag", item.posLabel || "Vocabulario"),
      (() => {
        const kr = el("div", "qz-fc-kr", item.krClean);
        kr.setAttribute("lang", "ko");
        return kr;
      })(),
      el("span", "qz-fc-hint", "Toca la tarjeta para ver el significado")
    );

    /* Cara trasera (Significado + Pronunciación si cambia + Ejemplo) */
    const back = el("div", "qz-fc-face qz-fc-back");
    back.append(el("span", "qz-pos-tag", item.posLabel || "Vocabulario"));
    back.append(el("div", "qz-fc-es", item.es));

    if (item.phoneticChange && item.pron) {
      const pron = el("div", "qz-fc-pron", `Pronunciación real: [${item.pron}]`);
      pron.setAttribute("lang", "ko");
      back.append(pron);
    }

    if (item.exKr) {
      const exBox = el("div", "qz-fc-example");
      const exKrEl = el("p", "qz-fc-ex-kr", item.exKr);
      exKrEl.setAttribute("lang", "ko");
      exBox.append(exKrEl);
      if (item.exEs) exBox.append(el("p", "qz-fc-ex-es", item.exEs));
      back.append(exBox);
    }

    cardBtn.append(front, back);
    scene.appendChild(cardBtn);

    const actions = el("div", "qz-fc-actions");
    const btnAgain = el("button", "qz-fc-btn qz-fc-btn-again", "Otra vez");
    btnAgain.type = "button";
    btnAgain.disabled = true;

    const btnKnow = el("button", "qz-fc-btn qz-fc-btn-know", "Lo sé");
    btnKnow.type = "button";
    btnKnow.disabled = true;

    let flipped = false;

    function flipCard() {
      flipped = !flipped;
      cardBtn.classList.toggle("is-flipped", flipped);
      if (flipped) {
        btnAgain.disabled = false;
        btnKnow.disabled = false;
      }
    }

    function markAgain() {
      if (!flipped) return;
      const current = s.cards.shift();
      s.againCardMap.set(current.id, current);
      s.mistakesMap.set(current.id, current);
      const insertAt = Math.min(3, s.cards.length);
      s.cards.splice(insertAt, 0, current);
      renderFlashcardStep();
    }

    function markKnow() {
      if (!flipped) return;
      const current = s.cards.shift();
      s.knownCardIds.add(current.id);
      renderFlashcardStep();
    }

    cardBtn.addEventListener("click", flipCard);
    btnAgain.addEventListener("click", markAgain);
    btnKnow.addEventListener("click", markKnow);

    s.currentWidget = {
      type: "flashcard",
      flip: flipCard,
      isFlipped: () => flipped,
      again: markAgain,
      know: markKnow
    };

    actions.append(btnAgain, btnKnow);
    wrap.append(scene, actions);
    dom.stage.appendChild(wrap);
  }

  /* ========================================================================
     [SCREEN 4] Resumen de Sesión (100% Stateless)
     ======================================================================== */
  function renderSummaryScreen() {
    const s = appState.session;
    if (!s) return;

    hideFeedback();
    dom.statsGrid.replaceChildren();
    dom.mistakesList.replaceChildren();

    const missedList = [...s.mistakesMap.values()];

    if (s.mode === "flashcard") {
      const reviewed = s.initialCardTotal;
      const againCount = s.againCardMap.size;
      const firstTry = Math.max(0, reviewed - againCount);
      const pct = reviewed > 0 ? Math.round((firstTry / reviewed) * 100) : 100;

      dom.summaryKicker.textContent = "Sesión de flashcards completada";
      dom.summaryTitle.textContent = againCount === 0 ? "¡Dominio total!" : "¡Mazo completado!";
      dom.summarySub.textContent = `Repasaste ${reviewed} tarjetas de ${getSelectedScopeLabel()}.`;

      appendStatBox(`${pct}%`, "A la primera");
      appendStatBox(`${reviewed}`, "Tarjetas completadas");
      appendStatBox(`${againCount}`, "Repasadas extra", "orange");
    } else {
      const total = s.questions.length;
      const pct = total > 0 ? Math.round((s.correctCount / total) * 100) : 0;

      dom.summaryKicker.textContent = s.isRetryRound ? "Repaso completado" : "Ronda completada";
      if (pct === 100) dom.summaryTitle.textContent = "¡Ronda perfecta!";
      else if (pct >= 80) dom.summaryTitle.textContent = "¡Excelente avance!";
      else if (pct >= 50) dom.summaryTitle.textContent = "¡Buen ritmo!";
      else dom.summaryTitle.textContent = "Sigue practicando";

      dom.summarySub.textContent = `${getModeConfig(s.mode).title} · ${getSelectedScopeLabel()}`;

      appendStatBox(`${pct}%`, "Precisión");
      appendStatBox(`${s.correctCount} / ${total}`, "Aciertos");
      appendStatBox(`${s.bestStreak}`, "Mejor racha", "orange");
    }

    if (missedList.length > 0) {
      missedList.forEach((item) => {
        const row = el("div", "qz-mistake-row");
        const krText = item.phoneticChange && item.pron
          ? `${item.krClean} [${item.pron}]`
          : item.krClean;
        const krEl = el("span", "qz-mistake-kr", krText);
        krEl.setAttribute("lang", "ko");
        const esEl = el("span", "qz-mistake-es", item.es);
        row.append(krEl, esEl);
        dom.mistakesList.appendChild(row);
      });
      dom.mistakesWrap.hidden = false;
      dom.btnRetryMistakes.hidden = false;
      dom.btnRetryMistakes.querySelector("span").textContent = `Repite los errores (${missedList.length})`;
    } else {
      dom.mistakesWrap.hidden = true;
      dom.btnRetryMistakes.hidden = true;
    }

    showScreen("summary");
  }

  function appendStatBox(value, label, tone) {
    const box = el("div", "qz-stat-box");
    if (tone) box.dataset.tone = tone;
    box.append(el("span", "qz-stat-value", value), el("span", "qz-stat-label", label));
    dom.statsGrid.appendChild(box);
  }

  /* ========================================================================
     Eventos globales y atajos de teclado (escritorio)
     ======================================================================== */
  dom.btnBackDecks.addEventListener("click", () => renderDecksScreen());
  dom.btnStart.addEventListener("click", () => startSession());
  dom.btnExit.addEventListener("click", () => {
    appState.session = null;
    hideFeedback();
    showScreen("setup");
  });
  dom.btnNext.addEventListener("click", advanceQuizStep);

  dom.btnRetryMistakes.addEventListener("click", () => {
    if (!appState.session) return;
    const missed = [...appState.session.mistakesMap.values()];
    if (missed.length > 0) startSession({ retryItems: missed });
  });
  dom.btnPlayAgain.addEventListener("click", () => startSession());
  dom.btnChangeModule.addEventListener("click", () => showScreen("setup"));
  dom.btnChangeDeck.addEventListener("click", () => renderDecksScreen());

  document.addEventListener("keydown", (e) => {
    if (e.repeat) return;
    if (appState.screen !== "arena" || !appState.session) return;
    if (document.body.classList.contains("menu-open")) return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;

    const s = appState.session;
    const w = s.currentWidget;
    if (!w) return;

    if (s.mode === "flashcard" && w.type === "flashcard") {
      if (e.code === "Space" || e.key === "Enter") {
        e.preventDefault();
        w.flip();
      } else if (w.isFlipped() && (e.key === "1" || e.key === "ArrowLeft")) {
        e.preventDefault();
        w.again();
      } else if (w.isFlipped() && (e.key === "2" || e.key === "ArrowRight")) {
        e.preventDefault();
        w.know();
      }
      return;
    }

    if (s.answered) {
      if (e.key === "Enter" || e.code === "Space") {
        e.preventDefault();
        advanceQuizStep();
      }
      return;
    }

    if (w.type === "mc") {
      if (e.key >= "1" && e.key <= "4") {
        e.preventDefault();
        w.selectIndex(Number(e.key) - 1);
      }
    } else if (w.type === "tf") {
      if (e.key === "1" || e.key === "ArrowLeft") {
        e.preventDefault();
        w.choose(false);
      } else if (e.key === "2" || e.key === "ArrowRight") {
        e.preventDefault();
        w.choose(true);
      }
    }
  });

  /* ========================================================================
     Arranque: abre Screen 2 si ?deck=<id> es válido; si no, Screen 1
     ======================================================================== */
  async function init() {
    try {
      appState.registry = await loadRegistry();
      const requestedDeckId = typeof URLSearchParams === "function"
        ? (new URLSearchParams(window.location.search).get("deck") || "").trim()
        : "";
      const matchedDeck = requestedDeckId
        ? (appState.registry.decks || []).find((d) => d.id === requestedDeckId && d.status === "active")
        : null;

      if (matchedDeck) {
        await openDeckSetup(matchedDeck);
        return;
      }

      renderDecksScreen();
    } catch (err) {
      showLoadError("No se pudo inicializar el catálogo de quizzes. Intenta recargar la página.");
      console.error("[VamosQuiz] Error de inicialización:", err);
    }
  }

  init();
})();
