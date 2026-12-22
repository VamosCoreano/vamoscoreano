/* ==========================================================================
   web/particulas-engine.js — Vamos Coreano Partículas Guía y Laboratorio
   - 100% Pure DOM API (solo createElement + textContent)
   - 100% sin almacenamiento persistente (estado puro en memoria)
   - Carga dual: fetch("../data/particulas-db.json") + respaldo window.PARTICULAS_DB
   - Alineado estrictamente con data/particulas-db.d.ts
   ========================================================================== */
(function () {
  "use strict";

  const DB_URL = "../data/particulas-db.json";
  const SVG_NS = "http://www.w3.org/2000/svg";

  /* ---------- Tablas Unicode Hangul (U+AC00..U+D7A3) ---------- */
  const CHO_LIST = [
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ",
    "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"
  ];
  const JUNG_LIST = [
    "ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ",
    "ㅙ", "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ"
  ];
  const JONG_LIST = [
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ",
    "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ",
    "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"
  ];

  const DOUBLE_CODA_SPLIT = {
    3: { stay: 1, carryCho: 10 },
    5: { stay: 4, carryCho: 12 },
    6: { stay: 4, carryCho: 11 },
    9: { stay: 8, carryCho: 0 },
    10: { stay: 8, carryCho: 6 },
    11: { stay: 8, carryCho: 7 },
    12: { stay: 8, carryCho: 10 },
    13: { stay: 8, carryCho: 16 },
    14: { stay: 8, carryCho: 17 },
    15: { stay: 8, carryCho: 11 },
    18: { stay: 17, carryCho: 10 }
  };

  const SINGLE_JONG_TO_CHO = {
    1: 0, 2: 1, 4: 2, 7: 3, 8: 5, 16: 6, 17: 7, 19: 9,
    20: 10, 22: 12, 23: 14, 24: 15, 25: 16, 26: 17
  };

  const OBSTRUENT_NEUTRAL_GROUP = {
    1: "K", 2: "K", 3: "K", 9: "K", 24: "K",
    7: "T", 19: "T", 20: "T", 22: "T", 23: "T", 25: "T", 27: "T",
    17: "P", 18: "P", 26: "P"
  };

  const OBSTRUENT_NEUTRAL_JONG = { K: 1, T: 7, P: 17 };
  const OBSTRUENT_NASAL_JONG = { K: 21, T: 4, P: 16 };
  const OBSTRUENT_ASP_CHO = { K: 15, T: 16, P: 17 };
  const LENIS_TO_FORTIS_CHO = { 0: 1, 3: 4, 7: 8, 9: 10, 12: 13 };

  /* ---------- Etiquetas pedagógicas en español (cero inglés) ---------- */
  const LING_CATEGORY_META = {
    case_marker: { full: "Partícula de caso", short: "Caso", cls: "" },
    auxiliary: { full: "Partícula auxiliar", short: "Auxiliar", cls: " is-aux" },
    conjunctive: { full: "Partícula conjuntiva", short: "Conjunción", cls: " is-conj" }
  };

  const SUBCATEGORY_LABELS = {
    nominative: "Sujeto",
    nominative_honorific: "Sujeto respetuoso",
    complement: "Complemento de 아니다 / 되다",
    accusative: "Objeto directo",
    genitive: "Posesión y pertenencia",
    adverbial_locative_static: "Lugar estático y tiempo",
    adverbial_locative_dynamic: "Lugar de acción y origen",
    adverbial_goal: "Destino y punto de llegada",
    adverbial_source: "Punto de partida",
    adverbial_dative: "Destinatario animado",
    adverbial_dative_honorific: "Destinatario respetuoso",
    adverbial_source_animate: "Origen animado (de alguien)",
    adverbial_instrumental_directional: "Dirección, medio e instrumento",
    adverbial_comitative: "Compañía y referencia",
    adverbial_comparative: "Comparación",
    adverbial_similative: "Similitud y comparación",
    topic_contrast: "Tema y contraste",
    additive: "Inclusión (también / tampoco)",
    exclusive: "Exclusividad (solo)",
    disjunctive_approx: "Elección y aproximación",
    boundary_start: "Inicio de rango",
    boundary_end: "Fin de rango y límite",
    coordinative: "Unión de sustantivos"
  };

  const REGISTER_LABELS = {
    neutral: "Neutro",
    formal_written: "Formal / escrito",
    neutral_spoken: "Cotidiano",
    casual_spoken: "Cercano / coloquial",
    honorific: "Respetuoso"
  };

  const PATTERN_LABELS = {
    invariant: "Forma fija",
    binary_coda: "Cambia con Batchim",
    rieul_exception: "Excepción ㄹ"
  };

  const CONDITION_LABELS = {
    none: "Sin Batchim",
    consonant_general: "Con Batchim",
    consonant_rieul: "Especial ㄹ"
  };

  const PHONO_LABELS = {
    none: "Sin cambio de sonido",
    resyllabification: "Sonido unido",
    double_coda_resyllabification: "Enlace de Batchim doble",
    palatalization: "Cambio suave a 치/지",
    tensification: "Sonido tenso",
    nasalization: "Sonido nasal",
    aspiration: "Sonido con aire",
    lateral_gemination: "Sonido doble ㄹ",
    velar_nasal_retention: "Batchim ㅇ intacto",
    ui_to_e: "Se permite leer [에]",
    pronoun_suppletion: "Cambio de pronombre",
    genitive_contraction: "Contracción natural"
  };

  const STACK_BEHAVIOR_META = {
    replace_target: { label: "Reemplaza", cls: "" },
    stack_after_target: { label: "Va detrás", cls: "" },
    stack_before_target: { label: "Va delante (énfasis)", cls: "" },
    forbidden: { label: "Prohibido", cls: " is-forbidden" }
  };

  const DIFFICULTY_LABELS = {
    all: "Todas",
    basic: "Básico",
    intermediate: "Intermedio",
    trap: "Trampa"
  };

  const DOMAIN_LABELS = {
    person: "Persona",
    animal: "Animal",
    place: "Lugar",
    transport: "Transporte",
    object: "Objeto",
    food_drink: "Comida / bebida",
    time: "Tiempo",
    language: "Idioma",
    pronoun: "Pronombre",
    abstract: "Concepto"
  };

  const ATLAS_FILTERS = [
    { id: "all", label: "Todos (10)", modules: null },
    { id: "g1", label: "Caso y Tema (M1–M2)", modules: ["M1", "M2"] },
    { id: "g2", label: "Espacio y Medio (M3–M4)", modules: ["M3", "M4"] },
    { id: "g3", label: "Enfoque y Unión (M5–M6)", modules: ["M5", "M6"] },
    { id: "g4", label: "Persona y Rango (M7–M8)", modules: ["M7", "M8"] },
    { id: "g5", label: "Posesión y Comp. (M9–M10)", modules: ["M9", "M10"] }
  ];

  const INTRO_EXAMPLES = [
    {
      id: "home",
      chipLabel: "en casa",
      prepEs: "en",
      nounEs: "casa",
      nounKr: "집",
      particleKr: "에서",
      combinedKr: "집에서",
      pronKr: "[지베서]",
      sentenceKr: "집에서 공부해요.",
      sentenceEs: "Estudio en casa.",
      noteEs:
        "En español «en» va delante y separada. En coreano 에서 se pega detrás sin espacio y el sonido ㅂ se une con la vocal siguiente."
    },
    {
      id: "school",
      chipLabel: "a la escuela",
      prepEs: "a",
      nounEs: "la escuela",
      nounKr: "학교",
      particleKr: "에",
      combinedKr: "학교에",
      pronKr: "[학꾜에]",
      sentenceKr: "학교에 가요.",
      sentenceEs: "Voy a la escuela.",
      noteEs:
        "El destino lleva «a» delante en español; en coreano 에 va pegado justo al final del lugar, nunca separado."
    },
    {
      id: "metro",
      chipLabel: "en metro",
      prepEs: "en",
      nounEs: "metro",
      nounKr: "지하철",
      particleKr: "로",
      combinedKr: "지하철로",
      pronKr: "[지하철로]",
      sentenceKr: "지하철로 가요.",
      sentenceEs: "Voy en metro.",
      noteEs:
        "Para el transporte, el coreano pega (으)로 al final. Como 지하철 termina en ㄹ, usa directamente 로."
    },
    {
      id: "coffee",
      chipLabel: "un café (objeto)",
      prepEs: "(objeto)",
      nounEs: "un café",
      nounKr: "커피",
      particleKr: "를",
      combinedKr: "커피를",
      pronKr: "[커피를]",
      sentenceKr: "커피를 마셔요.",
      sentenceEs: "Tomo un café.",
      noteEs:
        "En español reconoces el objeto directo por el orden; en coreano la etiqueta 를 se pega detrás de 커피 para señalarlo al instante."
    }
  ];

  /* ---------- Utilidades DOM puras (sin marcado en cadenas) ---------- */
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function koEl(tag, className, text) {
    const node = el(tag, className, text);
    node.lang = "ko";
    return node;
  }

  function btnEl(className, text) {
    const btn = el("button", className, text);
    btn.type = "button";
    return btn;
  }

  function svgIcon(paths, size) {
    const px = size || 16;
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("width", String(px));
    svg.setAttribute("height", String(px));
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2.2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    paths.forEach(function (d) {
      const path = document.createElementNS(SVG_NS, "path");
      path.setAttribute("d", d);
      svg.appendChild(path);
    });
    return svg;
  }

  function clearNode(node) {
    if (!node) return;
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  function shuffleArray(list) {
    const arr = list.slice();
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = arr[i];
      arr[i] = arr[j];
      arr[j] = tmp;
    }
    return arr;
  }

  function appendMixedLang(container, text) {
    if (text === undefined || text === null) return;
    const str = String(text).replace(/\u0060/g, "");
    const parts = str.split(/([\uAC00-\uD7A3\u3131-\u3163]+(?:[\/·][\uAC00-\uD7A3\u3131-\u3163]+)*)/g);
    parts.forEach(function (chunk) {
      if (!chunk) return;
      if (/[\uAC00-\uD7A3\u3131-\u3163]/.test(chunk)) {
        container.appendChild(koEl("span", "", chunk));
      } else {
        container.appendChild(document.createTextNode(chunk));
      }
    });
  }

  function mixedEl(tag, className, text) {
    const node = el(tag, className);
    appendMixedLang(node, text);
    return node;
  }

  function appendHighlightedKorean(container, fullText, chunk) {
    container.lang = "ko";
    if (!fullText) return;
    if (!chunk) {
      container.textContent = fullText;
      return;
    }
    const idx = fullText.indexOf(chunk);
    if (idx === -1) {
      container.textContent = fullText;
      return;
    }
    const before = fullText.slice(0, idx);
    const match = fullText.slice(idx, idx + chunk.length);
    const after = fullText.slice(idx + chunk.length);
    if (before) container.appendChild(document.createTextNode(before));
    const mark = koEl("mark", "pt-hl", match);
    container.appendChild(mark);
    if (after) container.appendChild(document.createTextNode(after));
  }

  function renderErrorBox(container, message) {
    if (!container) return;
    clearNode(container);
    const box = el("div", "pt-status-box is-error", message);
    box.setAttribute("role", "alert");
    container.appendChild(box);
  }

  function restoreFocusByKey(container, focusKey) {
    if (!container || !focusKey) return;
    const nodes = container.querySelectorAll("[data-focus-key]");
    for (let i = 0; i < nodes.length; i++) {
      if (nodes[i].getAttribute("data-focus-key") === focusKey) {
        nodes[i].focus({ preventScroll: true });
        return;
      }
    }
  }

  function bindTablistKeys(tablistEl, keys, currentIndex, onSelectKey) {
    if (!tablistEl || !keys.length) return;
    tablistEl.addEventListener("keydown", function (e) {
      let nextIdx = -1;
      if (e.key === "ArrowRight") {
        nextIdx = (currentIndex + 1) % keys.length;
      } else if (e.key === "ArrowLeft") {
        nextIdx = (currentIndex - 1 + keys.length) % keys.length;
      } else if (e.key === "Home") {
        nextIdx = 0;
      } else if (e.key === "End") {
        nextIdx = keys.length - 1;
      }
      if (nextIdx !== -1) {
        e.preventDefault();
        onSelectKey(keys[nextIdx]);
      }
    });
  }

  /* ---------- Motor Unicode y fonología estándar ---------- */
  function decomposeSyllable(ch) {
    if (!ch || typeof ch !== "string") return null;
    const code = ch.charCodeAt(0) - 0xac00;
    if (code < 0 || code > 11171) return null;
    const choIdx = Math.floor(code / 588);
    const jungIdx = Math.floor((code % 588) / 28);
    const jongIdx = code % 28;
    return {
      syllable: ch,
      choIdx: choIdx,
      jungIdx: jungIdx,
      jongIdx: jongIdx,
      cho: CHO_LIST[choIdx],
      jung: JUNG_LIST[jungIdx],
      jong: JONG_LIST[jongIdx]
    };
  }

  function composeSyllable(choIdx, jungIdx, jongIdx) {
    return String.fromCharCode(0xac00 + (choIdx * 21 + jungIdx) * 28 + (jongIdx || 0));
  }

  function getLastHangulChar(str) {
    if (!str) return "";
    for (let i = str.length - 1; i >= 0; i--) {
      const code = str.charCodeAt(i);
      if (code >= 0xac00 && code <= 0xd7a3) {
        return str.charAt(i);
      }
    }
    return "";
  }

  function getCodaCondition(jongIdx) {
    if (jongIdx === 0) return "none";
    if (jongIdx === 8) return "consonant_rieul";
    return "consonant_general";
  }

  function formatBracketPron(text) {
    const clean = String(text || "").trim();
    if (!clean) return "";
    if (clean.startsWith("[") && clean.endsWith("]")) return clean;
    return "[" + clean + "]";
  }

  function inferInternalRule(s, bs) {
    if (!s || !bs) return "none";
    const fortisChos = [1, 4, 8, 10, 13];
    if (fortisChos.indexOf(bs.choIdx) !== -1 && fortisChos.indexOf(s.choIdx) === -1) {
      return "tensification";
    }
    if (s.choIdx === 11 && bs.choIdx !== 11) {
      return "resyllabification";
    }
    return "none";
  }

  function estimatePronunciation(noun, particle, selectedForm, combinedKr, suppletion, contraction) {
    const nounKr = typeof noun === "string" ? noun : (noun && noun.kr) || "";
    const pronBase =
      typeof noun === "object" && noun && noun.pronBase ? noun.pronBase : nounKr;
    const targetCombined = combinedKr || nounKr + (selectedForm || "");

    if (suppletion) {
      const pronText = formatBracketPron(suppletion.pron || suppletion.resultKr);
      const colNote = suppletion.colloquialPron
        ? " · coloquial " + formatBracketPron(suppletion.colloquialPron)
        : "";
      return {
        pron: pronText + colNote,
        phoneticChange: true,
        rules: ["pronoun_suppletion"]
      };
    }

    if (contraction && selectedForm === "의") {
      const fullPron = pronBase + selectedForm;
      return {
        pron:
          formatBracketPron(fullPron + " / " + pronBase + "에") +
          " · contracción habitual: " +
          formatBracketPron(contraction),
        phoneticChange: true,
        rules: ["ui_to_e", "genitive_contraction"]
      };
    }

    const lastCh = getLastHangulChar(nounKr);
    const baseLastCh = getLastHangulChar(pronBase) || lastCh;
    const firstPartCh = selectedForm ? selectedForm.charAt(0) : "";
    const s = decomposeSyllable(lastCh);
    const bs = decomposeSyllable(baseLastCh) || s;
    const p = decomposeSyllable(firstPartCh);

    if (!s || !bs || !p) {
      const out = pronBase + (selectedForm || "");
      return {
        pron: formatBracketPron(out),
        phoneticChange: out !== targetCombined,
        rules: ["none"]
      };
    }

    const pronPrefix = pronBase.slice(0, pronBase.length - 1);
    const partSuffix = selectedForm.slice(1);
    const j = s.jongIdx;
    const baseJ = bs.jongIdx;
    const internalRule = pronBase !== nounKr ? inferInternalRule(s, bs) : "none";

    if (selectedForm === "의" && j === 0) {
      return {
        pron: formatBracketPron(pronBase + "의 / " + pronBase + "에"),
        phoneticChange: true,
        rules: internalRule !== "none" ? [internalRule, "ui_to_e"] : ["ui_to_e"]
      };
    }

    if (j === 0) {
      const out = pronBase + selectedForm;
      const changed = out !== targetCombined;
      return {
        pron: formatBracketPron(out),
        phoneticChange: changed,
        rules: changed && internalRule !== "none" ? [internalRule] : ["none"]
      };
    }

    /* Partícula empieza en vocal (초성 ㅇ === 11): aplica Batchim subyacente + fonología interna de pronBase */
    if (p.choIdx === 11) {
      if (j === 21) {
        const stem = pronPrefix + composeSyllable(bs.choIdx, bs.jungIdx, 21);
        if (selectedForm === "의") {
          const rules = ["velar_nasal_retention", "ui_to_e"];
          if (internalRule !== "none") rules.unshift(internalRule);
          return {
            pron: formatBracketPron(stem + "의 / " + stem + "에"),
            phoneticChange: true,
            rules: rules
          };
        }
        const out = stem + selectedForm;
        const changed = out !== targetCombined;
        const rules = ["velar_nasal_retention"];
        if (changed && internalRule !== "none") rules.unshift(internalRule);
        return {
          pron: formatBracketPron(out),
          phoneticChange: changed,
          rules: rules
        };
      }

      /* Palatalización: ㄷ(7)/ㅌ(25) + 이(20) */
      if ((j === 7 || j === 25) && p.jungIdx === 20) {
        const palCho = j === 7 ? 12 : 14;
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, 0) +
          composeSyllable(palCho, p.jungIdx, p.jongIdx) +
          partSuffix;
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: ["palatalization"]
        };
      }

      /* Batchim doble ante vocal */
      if (DOUBLE_CODA_SPLIT[j]) {
        const split = DOUBLE_CODA_SPLIT[j];
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, split.stay) +
          composeSyllable(split.carryCho, p.jungIdx, p.jongIdx) +
          partSuffix;
        const rules = ["double_coda_resyllabification"];
        if (j === 18 || j === 3 || j === 12) {
          rules.push("tensification");
        }
        if (selectedForm === "의") {
          const outE =
            pronPrefix +
            composeSyllable(bs.choIdx, bs.jungIdx, split.stay) +
            composeSyllable(split.carryCho, 5, 0);
          rules.push("ui_to_e");
          return {
            pron: formatBracketPron(out + " / " + outE),
            phoneticChange: true,
            rules: rules
          };
        }
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: rules
        };
      }

      /* Batchim simple (excepto ㅎ) */
      if (SINGLE_JONG_TO_CHO[j] !== undefined) {
        const carryCho = SINGLE_JONG_TO_CHO[j];
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, 0) +
          composeSyllable(carryCho, p.jungIdx, p.jongIdx) +
          partSuffix;
        if (selectedForm === "의") {
          const outE =
            pronPrefix +
            composeSyllable(bs.choIdx, bs.jungIdx, 0) +
            composeSyllable(carryCho, 5, 0);
          return {
            pron: formatBracketPron(out + " / " + outE),
            phoneticChange: true,
            rules: ["resyllabification", "ui_to_e"]
          };
        }
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: ["resyllabification"]
        };
      }
    }

    /* Partícula empieza en consonante: usa pronBase (simplificación de Batchim doble y neutralización) */

    /* Geminación lateral ㄹ + 로 */
    if (baseJ === 8 && p.choIdx === 5) {
      const out = pronBase + selectedForm;
      return {
        pron: formatBracketPron(out),
        phoneticChange: out !== targetCombined,
        rules: ["lateral_gemination"]
      };
    }

    /* Aspiración con Batchim doble ㄺ/ㄼ + ㅎ (표준발음법 제12항 1) */
    if (p.choIdx === 18 && (j === 9 || j === 11)) {
      const aspCho = j === 9 ? 15 : 17;
      const out =
        pronPrefix +
        composeSyllable(bs.choIdx, bs.jungIdx, 8) +
        composeSyllable(aspCho, p.jungIdx, p.jongIdx) +
        partSuffix;
      return {
        pron: formatBracketPron(out),
        phoneticChange: true,
        rules: ["aspiration"]
      };
    }

    const obsGroup = OBSTRUENT_NEUTRAL_GROUP[baseJ];
    if (obsGroup) {
      /* Nasalización ante 만 (초성 ㅁ === 6) */
      if (p.choIdx === 6) {
        const nasalJong = OBSTRUENT_NASAL_JONG[obsGroup];
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, nasalJong) +
          selectedForm;
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: ["nasalization"]
        };
      }

      /* Aspiración ante 하고 / 한테 (초성 ㅎ === 18) */
      if (p.choIdx === 18) {
        const aspCho = OBSTRUENT_ASP_CHO[obsGroup];
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, 0) +
          composeSyllable(aspCho, p.jungIdx, p.jongIdx) +
          partSuffix;
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: ["aspiration"]
        };
      }

      /* Tensificación ante 평음 obstruentes (도, 과, 보다, 부터) */
      if (LENIS_TO_FORTIS_CHO[p.choIdx] !== undefined) {
        const neutJong = OBSTRUENT_NEUTRAL_JONG[obsGroup];
        const fortisCho = LENIS_TO_FORTIS_CHO[p.choIdx];
        const out =
          pronPrefix +
          composeSyllable(bs.choIdx, bs.jungIdx, neutJong) +
          composeSyllable(fortisCho, p.jungIdx, p.jongIdx) +
          partSuffix;
        return {
          pron: formatBracketPron(out),
          phoneticChange: true,
          rules: ["tensification"]
        };
      }
    }

    const fallbackOut = pronBase + selectedForm;
    const fallbackChanged = fallbackOut !== targetCombined;
    return {
      pron: formatBracketPron(fallbackOut),
      phoneticChange: fallbackChanged,
      rules: fallbackChanged && internalRule !== "none" ? [internalRule] : ["none"]
    };
  }

  function findIncompatibility(noun, particle, particlesById) {
    if (Array.isArray(noun.incompatibilities)) {
      const explicit = noun.incompatibilities.find(function (w) {
        return w.particleId === particle.id;
      });
      if (explicit) {
        if (
          noun.isDeicticTimeNoE &&
          (explicit.suggestedParticleId === "p-e" || explicit.suggestedParticleId === "p-eseo")
        ) {
          return {
            particleId: explicit.particleId,
            reasonCode: explicit.reasonCode,
            warningEs:
              "«" +
              noun.kr +
              "» es una palabra de tiempo directo (no persona ni lugar): con tiempo directo no uses " +
              particle.displayForm +
              " ni 에; prueba mejor con 부터 o 까지.",
            suggestedParticleId: particlesById["p-buteo"] ? "p-buteo" : undefined
          };
        }
        return explicit;
      }
    }

    if (noun.isDeicticTimeNoE && particle.blocksDeicticTimeNouns) {
      return {
        particleId: particle.id,
        reasonCode: "deictic_time_no_e",
        warningEs:
          "Con palabras de tiempo directo como 어제, 오늘, 내일, 모레, 지금 o 언제 nunca se añade 에: se usan solas en la frase.",
        suggestedParticleId: particlesById["p-buteo"] ? "p-buteo" : undefined
      };
    }

    if (particle.animacy === "animate_only" && noun.animacy === "inanimate") {
      if (particle.id === "p-egeseo-hanteseo") {
        const sugId = noun.isDeicticTimeNoE ? "p-buteo" : "p-eseo";
        return {
          particleId: particle.id,
          reasonCode: "animacy_inanimate",
          warningEs: noun.isDeicticTimeNoE
            ? "에게서/한테서 solo se usa con personas o animales. Con palabras de tiempo directo como 오늘 o 내일, usa 부터 para indicar inicio."
            : "에게서/한테서 solo se usa con personas o animales. Para indicar origen desde lugares u objetos, cambia a 에서.",
          suggestedParticleId: particlesById[sugId] ? sugId : undefined
        };
      }
      const sugId = noun.isDeicticTimeNoE ? "p-buteo" : "p-e";
      return {
        particleId: particle.id,
        reasonCode: "animacy_inanimate",
        warningEs: noun.isDeicticTimeNoE
          ? "Esta partícula solo se usa con personas o animales. Con palabras de tiempo directo como 오늘 o 내일, usa 부터."
          : "Esta partícula solo se usa con personas o animales. Para lugares u objetos, cambia a 에.",
        suggestedParticleId: particlesById[sugId] ? sugId : undefined
      };
    }

    if (particle.animacy === "animate_honorific_only" && noun.animacy !== "animate_honorific") {
      if (particle.id === "p-kkeseo") {
        return {
          particleId: particle.id,
          reasonCode: noun.animacy === "inanimate" ? "animacy_inanimate" : "honorific_clash",
          warningEs:
            "께서 es la partícula honorífica de sujeto para mayores o personas de respeto. Aquí corresponde 이/가.",
          suggestedParticleId: particlesById["p-i-ga"] ? "p-i-ga" : undefined
        };
      }
      const fallbackSug =
        noun.animacy === "inanimate"
          ? noun.isDeicticTimeNoE
            ? "p-buteo"
            : "p-e"
          : "p-ege-hante";
      return {
        particleId: particle.id,
        reasonCode: "honorific_clash",
        warningEs:
          "Esta forma respetuosa se reserva para mayores, profesores o personas a quienes tratas con cortesía especial.",
        suggestedParticleId: particlesById[fallbackSug] ? fallbackSug : undefined
      };
    }

    if (particle.animacy === "inanimate_only" && noun.animacy !== "inanimate") {
      const sugId =
        particle.id === "p-eseo"
          ? "p-egeseo-hanteseo"
          : noun.animacy === "animate_honorific" && particlesById["p-kke"]
          ? "p-kke"
          : "p-ege-hante";
      return {
        particleId: particle.id,
        reasonCode: "animacy_animate",
        warningEs:
          particle.id === "p-eseo"
            ? "Para indicar origen desde personas o animales se usa 에게서 / 한테서 en vez de 에서."
            : "Para personas o animales se prefiere 에게 / 한테 / 께 en vez de una partícula exclusiva de lugares u objetos.",
        suggestedParticleId: particlesById[sugId] ? sugId : undefined
      };
    }

    return null;
  }

  function buildFallbackSentence(noun, particle, combinedKr) {
    const sub = particle.subCategory;
    if (sub === "topic_contrast") {
      if (noun.domain === "place") {
        return {
          kr: combinedKr + " 정말 좋아요.",
          es: "En cuanto a «" + noun.es + "», está muy bien."
        };
      }
      if (noun.domain === "food_drink") {
        return {
          kr: combinedKr + " 아주 맛있어요.",
          es: "En cuanto a «" + noun.es + "», está muy rico."
        };
      }
      return {
        kr: combinedKr + " 정말 좋아요.",
        es: "En cuanto a «" + noun.es + "», me parece genial."
      };
    }
    if (sub === "nominative" || sub === "nominative_honorific") {
      if (noun.domain === "person" || noun.domain === "pronoun") {
        return {
          kr: combinedKr + " 지금 왔어요.",
          es: "Ha llegado «" + noun.es + "» ahora mismo."
        };
      }
      return {
        kr: combinedKr + " 여기 있어요.",
        es: "Aquí hay / está «" + noun.es + "»."
      };
    }
    if (sub === "accusative") {
      if (noun.domain === "food_drink") {
        return {
          kr: "저는 " + combinedKr + " 좋아해요.",
          es: "Me gusta «" + noun.es + "»."
        };
      }
      return {
        kr: combinedKr + " 잘 보고 있어요.",
        es: "Estoy mirando / viendo bien «" + noun.es + "»."
      };
    }
    if (sub === "adverbial_locative_static" || sub === "adverbial_goal") {
      if (noun.isTimeNoun) {
        return {
          kr: combinedKr + " 친구를 만나요.",
          es: "Me encuentro con un amigo en «" + noun.es + "»."
        };
      }
      if (noun.isPlaceNoun) {
        return {
          kr: "지금 " + combinedKr + " 있어요.",
          es: "Ahora estoy en «" + noun.es + "»."
        };
      }
    }
    if (sub === "adverbial_locative_dynamic" || sub === "adverbial_source") {
      if (noun.isPlaceNoun) {
        return {
          kr: combinedKr + " 한국어를 공부해요.",
          es: "Estudio coreano en «" + noun.es + "»."
        };
      }
    }
    if (sub === "adverbial_instrumental_directional") {
      if (noun.domain === "transport") {
        return {
          kr: combinedKr + " 학교에 가요.",
          es: "Voy a la escuela en «" + noun.es + "»."
        };
      }
      if (noun.domain === "language") {
        return {
          kr: combinedKr + " 천천히 말해요.",
          es: "Hablo despacio en «" + noun.es + "»."
        };
      }
      if (noun.isPlaceNoun) {
        return {
          kr: combinedKr + " 천천히 가요.",
          es: "Voy despacio hacia «" + noun.es + "»."
        };
      }
      return {
        kr: combinedKr + " 준비했어요.",
        es: "Lo preparé con / usando «" + noun.es + "»."
      };
    }
    if (sub === "additive") {
      return {
        kr: combinedKr + " 정말 좋아요.",
        es: "«" + noun.es + "» también está muy bien."
      };
    }
    if (sub === "exclusive") {
      return {
        kr: "오늘은 " + combinedKr + " 생각해요.",
        es: "Hoy solo pienso en «" + noun.es + "»."
      };
    }
    if (sub === "adverbial_comparative") {
      return {
        kr: combinedKr + " 이게 더 좋아요.",
        es: "Esto me gusta más que «" + noun.es + "»."
      };
    }
    if (sub === "adverbial_similative") {
      return {
        kr: combinedKr + " 자연스러워요.",
        es: "Es tan natural como «" + noun.es + "»."
      };
    }
    return null;
  }

  /* ---------- Carga de base de datos (HTTP + file:// fallback) ---------- */
  async function loadDatabase() {
    if (
      window.location &&
      window.location.protocol === "file:" &&
      window.PARTICULAS_DB
    ) {
      return window.PARTICULAS_DB;
    }
    try {
      const response = await fetch(DB_URL, { cache: "no-cache" });
      if (response && response.ok) {
        return await response.json();
      }
    } catch (_err) {
      /* Continúa hacia el respaldo local window.PARTICULAS_DB */
    }
    if (window.PARTICULAS_DB) {
      return window.PARTICULAS_DB;
    }
    throw new Error("No se encontró la base de datos de partículas.");
  }

  /* ==========================================================================
     SECCIÓN 00 — Comparador interactivo Preposición ↔ Postposición
     ========================================================================== */
  function initIntroFlip() {
    const host = document.getElementById("pt-intro-stage");
    if (!host) return;

    const state = {
      exampleIdx: 0,
      isKorean: false
    };

    function render(focusKey) {
      clearNode(host);
      const ex = INTRO_EXAMPLES[state.exampleIdx];
      const card = el("div", "pt-flip-card");

      /* Barra superior: 4 chips + botón Invierte el orden */
      const top = el("div", "pt-flip-top");
      const chipRow = el("div", "pt-chip-row");
      chipRow.setAttribute("role", "group");
      chipRow.setAttribute("aria-label", "Ejemplos para comparar el orden");

      INTRO_EXAMPLES.forEach(function (item, idx) {
        const chip = btnEl("pt-chip");
        const key = "intro-ex-" + item.id;
        chip.dataset.focusKey = key;
        chip.setAttribute("aria-pressed", String(idx === state.exampleIdx));
        chip.append(
          el("span", "", item.chipLabel),
          koEl("span", "pt-chip-count", "(" + item.combinedKr + ")")
        );
        chip.addEventListener("click", function () {
          state.exampleIdx = idx;
          render(key);
        });
        chipRow.appendChild(chip);
      });

      const toggleBtn = btnEl("pt-action-btn is-primary");
      toggleBtn.dataset.focusKey = "intro-toggle";
      toggleBtn.setAttribute("aria-pressed", String(state.isKorean));
      toggleBtn.append(
        svgIcon(["M7 16V4m0 0L3 8m4-4 4 4M17 8v12m0 0 4-4m-4 4-4-4"], 16),
        el("span", "", "Invierte el orden")
      );
      toggleBtn.addEventListener("click", function () {
        state.isKorean = !state.isKorean;
        render("intro-toggle");
      });

      top.append(chipRow, toggleBtn);

      /* Escenario visual */
      const stage = el("div", "pt-flip-stage" + (state.isKorean ? " is-korean" : ""));
      stage.setAttribute("aria-live", "polite");

      const modeBar = el("div", "pt-flip-mode-bar");
      modeBar.append(
        el(
          "span",
          "pt-flip-mode-pill",
          state.isKorean
            ? "Coreano · Post-posición (detrás y pegada)"
            : "Español · Pre-posición (delante y separada)"
        ),
        el(
          "span",
          "pt-flip-dir-hint",
          state.isKorean ? "Sin espacio entre bloques" : "Espacio entre preposición y sustantivo"
        )
      );

      const eq = el("div", "pt-flip-equation");

      if (!state.isKorean) {
        const prepBlock = el("div", "pt-block is-prep");
        prepBlock.append(
          el("span", "pt-block-tag", "Delante"),
          el("span", "pt-block-word", ex.prepEs)
        );
        const conn = el("span", "pt-block-connector", "+ espacio +");
        const nounBlock = el("div", "pt-block is-noun");
        nounBlock.append(
          el("span", "pt-block-tag", "Sustantivo"),
          el("span", "pt-block-word", ex.nounEs)
        );
        eq.append(prepBlock, conn, nounBlock);
      } else {
        const nounBlock = el("div", "pt-block is-noun");
        nounBlock.append(
          el("span", "pt-block-tag", "Sustantivo"),
          koEl("span", "pt-block-word", ex.nounKr)
        );
        const partBlock = el("div", "pt-block is-particle");
        partBlock.append(
          el("span", "pt-block-tag", "Partícula pegada"),
          koEl("span", "pt-block-word", ex.particleKr)
        );
        eq.append(nounBlock, partBlock);
      }

      const summary = el("div", "pt-flip-summary");
      const phrase = el("div", "pt-flip-phrase");
      phrase.append(
        koEl("strong", "pt-flip-kr", ex.sentenceKr),
        koEl("span", "pt-flip-pron", ex.pronKr),
        el("span", "pt-flip-es", "· " + ex.sentenceEs)
      );
      summary.appendChild(phrase);

      stage.append(modeBar, eq, summary);

      const note = mixedEl("p", "pt-flip-note", ex.noteEs);
      card.append(top, stage, note);
      host.appendChild(card);
      restoreFocusByKey(host, focusKey);
    }

    render();
  }

  /* ==========================================================================
     SECCIÓN 01 — Atlas de 10 Módulos (Filtros + Grid + Inspector Sticky)
     ========================================================================== */
  function initAtlas(db, onTryInLab) {
    const host = document.getElementById("pt-atlas-app");
    if (!host) return;

    const modules = Array.isArray(db.modules) ? db.modules : [];
    const particles = Array.isArray(db.particles) ? db.particles : [];
    const stackingRules = Array.isArray(db.stackingRules) ? db.stackingRules : [];

    if (!modules.length || !particles.length) {
      renderErrorBox(host, "No hay módulos ni partículas disponibles para mostrar.");
      return;
    }

    const modulesById = {};
    modules.forEach(function (m) {
      modulesById[m.id] = m;
    });

    const particlesById = {};
    particles.forEach(function (p) {
      particlesById[p.id] = p;
    });

    const state = {
      filterId: "all",
      selectedParticleId: particles[0].id
    };

    function getVisibleModules() {
      const f = ATLAS_FILTERS.find(function (item) {
        return item.id === state.filterId;
      });
      if (!f || !f.modules) return modules;
      return modules.filter(function (m) {
        return f.modules.indexOf(m.id) !== -1;
      });
    }

    function getModuleParticles(mod) {
      const fromIds = Array.isArray(mod.particleIds)
        ? mod.particleIds
            .map(function (pid) {
              return particlesById[pid];
            })
            .filter(Boolean)
        : [];
      if (fromIds.length) {
        return fromIds.slice().sort(function (a, b) {
          return (a.orderInModule || 0) - (b.orderInModule || 0);
        });
      }
      return particles
        .filter(function (p) {
          return p.moduleId === mod.id;
        })
        .sort(function (a, b) {
          return (a.orderInModule || 0) - (b.orderInModule || 0);
        });
    }

    function buildInspector(particle) {
      const insp = el("aside", "pt-inspector");
      insp.setAttribute("aria-live", "polite");
      insp.setAttribute("aria-label", "Detalle de partícula seleccionada");

      const mod = modulesById[particle.moduleId];
      const catMeta = LING_CATEGORY_META[particle.linguisticCategory] || {
        full: "Partícula",
        short: "Partícula",
        cls: ""
      };

      /* Cabecera del inspector */
      const head = el("div", "pt-insp-head");
      const glyph = koEl("div", "pt-insp-glyph", particle.displayForm);
      const headMeta = el("div", "pt-insp-head-meta");

      const badges = el("div", "pt-badge-row");
      if (mod) {
        badges.appendChild(
          el("span", "pt-ui-mod-badge", mod.id + " · " + mod.titleEs)
        );
      }
      badges.appendChild(el("span", "pt-ling-badge" + catMeta.cls, catMeta.full));
      if (particle.secondaryCategory && LING_CATEGORY_META[particle.secondaryCategory]) {
        badges.appendChild(
          el(
            "span",
            "pt-ling-badge is-secondary",
            "+ " + LING_CATEGORY_META[particle.secondaryCategory].full
          )
        );
      }
      if (particle.level) {
        badges.appendChild(el("span", "pt-level-pill", particle.level));
      }
      if (particle.register && REGISTER_LABELS[particle.register]) {
        badges.appendChild(el("span", "pt-level-pill", REGISTER_LABELS[particle.register]));
      }

      const title = el("h3", "pt-insp-title", particle.labelEs);
      const subText = SUBCATEGORY_LABELS[particle.subCategory] || "";
      headMeta.append(badges, title);
      if (subText) {
        headMeta.appendChild(mixedEl("p", "pt-insp-subcat", "Función gramatical: " + subText));
      }
      head.append(glyph, headMeta);
      insp.appendChild(head);

      if (particle.dualRoleNoteEs) {
        const dualBox = el("div", "pt-dual-note");
        dualBox.appendChild(el("strong", "", "Doble función lingüística: "));
        appendMixedLang(dualBox, particle.dualRoleNoteEs);
        insp.appendChild(dualBox);
      }

      /* Equivalentes en español + regla central */
      const eqBlock = el("div", "pt-insp-block");
      eqBlock.appendChild(el("span", "pt-sub-label", "Equivalentes en español"));
      if (Array.isArray(particle.spanishEquivalents) && particle.spanishEquivalents.length) {
        const eqRow = el("div", "pt-eq-row");
        particle.spanishEquivalents.forEach(function (eqText) {
          eqRow.appendChild(mixedEl("span", "pt-eq-pill", eqText));
        });
        eqBlock.appendChild(eqRow);
      }
      if (particle.coreRuleEs) {
        eqBlock.appendChild(mixedEl("p", "pt-insp-rule", particle.coreRuleEs));
      }
      insp.appendChild(eqBlock);

      /* Tabla de 3 ramas de Batchim */
      if (particle.allomorph) {
        const allo = particle.allomorph;
        const alloBlock = el("div", "pt-insp-block");
        const alloHead = el("div", "pt-block-head");
        alloHead.append(
          el("span", "pt-sub-label", "Cómo cambia según el Batchim"),
          el(
            "span",
            "pt-pattern-pill" + (allo.pattern === "rieul_exception" ? " is-rieul" : ""),
            PATTERN_LABELS[allo.pattern] || allo.pattern
          )
        );
        alloBlock.appendChild(alloHead);

        const table = el("div", "pt-allo-table");
        const orderedConds = ["none", "consonant_general", "consonant_rieul"];
        const variantsByCond = {};
        if (Array.isArray(allo.variants)) {
          allo.variants.forEach(function (v) {
            variantsByCond[v.condition] = v;
          });
        }

        orderedConds.forEach(function (cond) {
          const v = variantsByCond[cond];
          const formStr = v ? v.form : allo.formsByCondition ? allo.formsByCondition[cond] : "";
          const isRieulSpecial = cond === "consonant_rieul" && allo.pattern === "rieul_exception";
          const row = el("div", "pt-allo-row" + (isRieulSpecial ? " is-rieul" : ""));

          row.appendChild(
            el(
              "span",
              "pt-allo-cond",
              isRieulSpecial ? "★ " + CONDITION_LABELS[cond] : CONDITION_LABELS[cond]
            )
          );
          row.appendChild(koEl("span", "pt-allo-form", formStr || "—"));

          const exCol = el("div", "pt-allo-ex");
          if (v) {
            const topLine = el("div", "pt-allo-ex-top");
            topLine.append(
              koEl("span", "pt-allo-combined", v.exampleCombinedKr),
              koEl(
                "span",
                "pt-allo-pron" + (v.phoneticChange ? " is-changed" : ""),
                v.examplePron
              )
            );
            exCol.appendChild(topLine);
            if (v.exampleEs) {
              exCol.appendChild(el("span", "pt-allo-es", v.exampleEs));
            }
            if (v.noteEs) {
              exCol.appendChild(mixedEl("span", "pt-allo-es", v.noteEs));
            }
          }
          row.appendChild(exCol);
          table.appendChild(row);
        });

        alloBlock.appendChild(table);

        if (Array.isArray(allo.pronounSuppletions) && allo.pronounSuppletions.length) {
          const isContractionOnly =
            particle.id === "p-ui" ||
            allo.pronounSuppletions.every(function (s) {
              return !String(s.forbiddenKr || "").trim().startsWith("*");
            });
          const suppBox = el("div", "pt-supp-box");
          suppBox.appendChild(
            el(
              "span",
              "pt-sub-label",
              isContractionOnly
                ? "Contracción natural con pronombres"
                : "Cambio obligatorio de pronombres"
            )
          );
          allo.pronounSuppletions.forEach(function (sup) {
            const item = el("div", "pt-supp-item");
            const isForbidden = String(sup.forbiddenKr || "").trim().startsWith("*");
            item.append(
              koEl("strong", "", sup.basePronounKr + " + " + sup.particleForm + " → " + sup.resultKr),
              document.createTextNode(" "),
              koEl("span", "pt-allo-pron", formatBracketPron(sup.pron))
            );
            if (sup.colloquialPron) {
              item.append(
                document.createTextNode(" "),
                mixedEl("span", "pt-allo-pron", "· coloquial " + formatBracketPron(sup.colloquialPron))
              );
            }
            if (sup.forbiddenKr) {
              if (isForbidden && particle.id !== "p-ui") {
                item.appendChild(koEl("span", "pt-supp-forbid", sup.forbiddenKr));
              } else {
                item.appendChild(
                  mixedEl("span", "pt-supp-register", "· Forma completa: " + sup.forbiddenKr)
                );
              }
            }
            if (sup.noteEs) {
              item.appendChild(mixedEl("div", "pt-allo-es", sup.noteEs));
            }
            suppBox.appendChild(item);
          });
          alloBlock.appendChild(suppBox);
        }

        if (Array.isArray(allo.numericOrLoanwordNotesEs) && allo.numericOrLoanwordNotesEs.length) {
          const numBox = el("div", "pt-notes-box");
          numBox.appendChild(el("span", "pt-sub-label", "Números, siglas y Batchim doble"));
          const numList = el("ul", "pt-func-list");
          allo.numericOrLoanwordNotesEs.forEach(function (noteText) {
            numList.appendChild(mixedEl("li", "", noteText));
          });
          numBox.appendChild(numList);
          alloBlock.appendChild(numBox);
        }

        if (allo.phonologicalRationaleEs) {
          alloBlock.appendChild(mixedEl("p", "pt-rationale", allo.phonologicalRationaleEs));
        }

        insp.appendChild(alloBlock);
      }

      /* Funciones y notas de verbos/adjetivos */
      if (Array.isArray(particle.functionsEs) && particle.functionsEs.length) {
        const fnBlock = el("div", "pt-insp-block");
        fnBlock.appendChild(el("span", "pt-sub-label", "Cuándo la usas"));
        const ul = el("ul", "pt-func-list");
        particle.functionsEs.forEach(function (fnText) {
          ul.appendChild(mixedEl("li", "", fnText));
        });
        fnBlock.appendChild(ul);

        if (Array.isArray(particle.predicateGovNotesEs) && particle.predicateGovNotesEs.length) {
          const gov = el("div", "pt-gov-box");
          gov.appendChild(el("strong", "", "Ojo con el verbo o adjetivo: "));
          appendMixedLang(gov, particle.predicateGovNotesEs.join(" · "));
          fnBlock.appendChild(gov);
        }
        insp.appendChild(fnBlock);
      }

      /* Alerta de trampa L1 */
      if (particle.trapEs) {
        const trap = el("div", "pt-trap-alert");
        const trapHead = el("div", "pt-trap-alert-head");
        trapHead.append(
          svgIcon(["M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z", "M12 9v4", "M12 17h.01"], 16),
          el("span", "", "¡Ojo! Trampa frecuente del español")
        );
        trap.append(trapHead, mixedEl("span", "", particle.trapEs));
        insp.appendChild(trap);
      }

      if (particle.tipEs) {
        const tip = el("div", "pt-tip-box");
        tip.appendChild(el("strong", "", "Consejo práctico: "));
        appendMixedLang(tip, particle.tipEs);
        insp.appendChild(tip);
      }

      /* Reglas de combinación (stackingRules) */
      const relatedStack = stackingRules
        .filter(function (r) {
          return r.delimiterId === particle.id || r.targetParticleId === particle.id;
        })
        .slice(0, 4);

      if (relatedStack.length) {
        const stBlock = el("div", "pt-insp-block");
        stBlock.appendChild(el("span", "pt-sub-label", "Cómo se combina con otras partículas"));
        const stList = el("div", "pt-stack-list");
        relatedStack.forEach(function (rule) {
          const bMeta = STACK_BEHAVIOR_META[rule.behavior] || { label: rule.behavior, cls: "" };
          const item = el("div", "pt-stack-item");
          const top = el("div", "pt-stack-top");
          top.append(
            el("span", "pt-stack-badge" + bMeta.cls, bMeta.label),
            koEl("span", "pt-stack-good", "✓ " + rule.correctOrderKr),
            koEl("span", "pt-allo-pron", rule.correctPron),
            koEl("span", "pt-stack-bad", rule.wrongExampleKr)
          );
          item.append(
            top,
            mixedEl("p", "pt-stack-desc", rule.correctEs + " — " + rule.explanationEs)
          );
          stList.appendChild(item);
        });
        stBlock.appendChild(stList);
        insp.appendChild(stBlock);
      }

      /* 3 ejemplos con pronunciación y nota literal */
      if (Array.isArray(particle.examples) && particle.examples.length) {
        const exBlock = el("div", "pt-insp-block");
        exBlock.appendChild(el("span", "pt-sub-label", "Ejemplos reales con pronunciación"));
        const exList = el("div", "pt-ex-list");
        particle.examples.slice(0, 3).forEach(function (ex) {
          const card = el("div", "pt-ex-card");
          const kr = el("div", "pt-ex-kr");
          appendHighlightedKorean(kr, ex.kr, ex.highlightedChunkKr);
          const pron = koEl(
            "div",
            "pt-ex-pron" + (ex.phoneticChange ? " is-changed" : ""),
            ex.pron
          );
          const es = el("div", "pt-ex-es", ex.es);
          card.append(kr, pron, es);
          if (ex.literalNoteEs) {
            card.appendChild(el("div", "pt-ex-lit", "Idea literal: " + ex.literalNoteEs));
          }
          exList.appendChild(card);
        });
        exBlock.appendChild(exList);
        insp.appendChild(exBlock);
      }

      /* Pie: saltar al Laboratorio Batchim con esta partícula */
      if (typeof onTryInLab === "function") {
        const foot = el("div", "pt-insp-foot");
        const tryBtn = btnEl("pt-action-btn");
        tryBtn.append(
          el("span", "", "Pruébala en el Lab Batchim"),
          svgIcon(["M5 12h14M13 6l6 6-6 6"], 16)
        );
        tryBtn.addEventListener("click", function () {
          onTryInLab(particle.id);
        });
        foot.appendChild(tryBtn);
        insp.appendChild(foot);
      }

      return insp;
    }

    function render(shouldScrollInspector, focusKey) {
      clearNode(host);

      const visibleMods = getVisibleModules();
      const visibleParticleIds = [];
      visibleMods.forEach(function (m) {
        getModuleParticles(m).forEach(function (p) {
          visibleParticleIds.push(p.id);
        });
      });

      if (visibleParticleIds.length && visibleParticleIds.indexOf(state.selectedParticleId) === -1) {
        state.selectedParticleId = visibleParticleIds[0];
      }

      /* Barra de filtros */
      const filterBar = el("div", "pt-filter-bar");
      filterBar.setAttribute("role", "group");
      filterBar.setAttribute("aria-label", "Filtrar módulos de partículas");

      ATLAS_FILTERS.forEach(function (f) {
        const pill = btnEl("pt-filter-pill", f.label);
        const key = "atlas-filter-" + f.id;
        pill.dataset.focusKey = key;
        pill.setAttribute("aria-pressed", String(f.id === state.filterId));
        pill.addEventListener("click", function () {
          state.filterId = f.id;
          render(false, key);
        });
        filterBar.appendChild(pill);
      });

      const layout = el("div", "pt-atlas-layout");

      /* Columna izquierda: 10 módulos agrupados */
      const listCol = el("div", "pt-atlas-list");
      visibleMods.forEach(function (mod) {
        const group = el("section", "pt-mod-group");
        group.setAttribute("aria-label", mod.id + " " + mod.titleEs);

        const modHead = el("div", "pt-mod-head");
        const idWrap = el("div", "pt-mod-id-wrap");
        idWrap.appendChild(el("span", "pt-ui-mod-badge", mod.id));

        const titles = el("div", "pt-mod-titles");
        titles.append(
          el("h3", "pt-mod-title-es", mod.titleEs),
          koEl("span", "pt-mod-title-kr", mod.titleKr)
        );
        idWrap.appendChild(titles);

        modHead.append(idWrap, el("span", "pt-level-pill", mod.level));
        group.appendChild(modHead);

        if (mod.subtitleEs) {
          group.appendChild(mixedEl("p", "pt-mod-sub", mod.subtitleEs));
        }

        const pGrid = el("div", "pt-particle-grid");
        getModuleParticles(mod).forEach(function (p) {
          const tile = btnEl("pt-particle-tile");
          const tileKey = "atlas-tile-" + p.id;
          tile.dataset.focusKey = tileKey;
          tile.setAttribute("aria-pressed", String(p.id === state.selectedParticleId));

          const pForm = koEl("span", "pt-tile-form", p.displayForm);
          const pLabel = mixedEl("span", "pt-tile-label", p.labelEs);

          const tags = el("div", "pt-tile-tags");
          const catMeta = LING_CATEGORY_META[p.linguisticCategory];
          if (catMeta) {
            tags.appendChild(el("span", "pt-micro-tag is-cat", catMeta.short));
          }
          if (p.allomorph && p.allomorph.pattern) {
            tags.appendChild(
              el(
                "span",
                "pt-micro-tag" + (p.allomorph.pattern === "rieul_exception" ? " is-rieul" : ""),
                PATTERN_LABELS[p.allomorph.pattern] || p.allomorph.pattern
              )
            );
          }

          tile.append(pForm, pLabel, tags);
          tile.addEventListener("click", function () {
            state.selectedParticleId = p.id;
            render(window.innerWidth <= 960, tileKey);
          });
          pGrid.appendChild(tile);
        });

        group.appendChild(pGrid);
        listCol.appendChild(group);
      });

      /* Columna derecha: tarjeta sticky */
      const activeParticle = particlesById[state.selectedParticleId] || particles[0];
      const inspNode = buildInspector(activeParticle);

      layout.append(listCol, inspNode);
      host.append(filterBar, layout);
      restoreFocusByKey(host, focusKey);

      if (shouldScrollInspector && inspNode) {
        inspNode.scrollIntoView({
          behavior: prefersReducedMotion() ? "auto" : "smooth",
          block: "nearest"
        });
      }
    }

    render(false);
  }

  /* ==========================================================================
     SECCIÓN 02 — Laboratorio de Batchim y Alomorfos en vivo
     ========================================================================== */
  function initBatchimLab(db) {
    const host = document.getElementById("pt-lab-app");
    if (!host) return null;

    const nouns = Array.isArray(db.nounLab) ? db.nounLab : [];
    const particles = Array.isArray(db.particles) ? db.particles : [];

    if (!nouns.length || !particles.length) {
      renderErrorBox(host, "No pudimos cargar los sustantivos del laboratorio.");
      return null;
    }

    const particlesById = {};
    particles.forEach(function (p) {
      particlesById[p.id] = p;
    });

    const nounsByTab = {
      vowel: nouns.filter(function (n) {
        return n.codaType === "vowel";
      }),
      consonant: nouns.filter(function (n) {
        return n.codaType === "consonant";
      }),
      rieul: nouns.filter(function (n) {
        return n.codaType === "rieul";
      })
    };

    const variableParticles = particles.filter(function (p) {
      return p.allomorph && p.allomorph.pattern !== "invariant";
    });
    const fixedParticles = particles.filter(function (p) {
      return !p.allomorph || p.allomorph.pattern === "invariant";
    });

    const defaultParticle =
      particles.find(function (p) {
        return p.allomorph && p.allomorph.pattern === "rieul_exception";
      }) || particles[0];

    const state = {
      codaTab: nounsByTab.rieul.length ? "rieul" : "vowel",
      nounId: (nounsByTab.rieul[0] || nouns[0]).id,
      particleId: defaultParticle.id
    };

    function getActiveNoun() {
      return (
        nouns.find(function (n) {
          return n.id === state.nounId;
        }) || nouns[0]
      );
    }

    function getActiveParticle() {
      return particlesById[state.particleId] || particles[0];
    }

    function pickRandomNoun(focusKey) {
      const pool = nouns.filter(function (n) {
        return n.id !== state.nounId;
      });
      if (!pool.length) return;
      const chosen = pool[Math.floor(Math.random() * pool.length)];
      state.codaTab = chosen.codaType;
      state.nounId = chosen.id;
      render(focusKey);
    }

    function selectParticleFromOutside(particleId) {
      if (!particlesById[particleId]) return;
      state.particleId = particleId;
      render();
      const labSec = document.getElementById("pt-lab");
      if (labSec) {
        labSec.scrollIntoView({
          behavior: prefersReducedMotion() ? "auto" : "smooth",
          block: "start"
        });
      }
    }

    function render(focusKey) {
      clearNode(host);

      const noun = getActiveNoun();
      const particle = getActiveParticle();
      const grid = el("div", "pt-lab-grid");

      /* Columna izquierda: selector de 60 sustantivos + selector de partículas */
      const controls = el("div", "pt-lab-controls");

      const topRow = el("div", "pt-lab-head-row");
      topRow.appendChild(el("h3", "pt-picker-title", "1. Elige un sustantivo (" + nouns.length + ")"));

      const randBtn = btnEl("pt-action-btn");
      randBtn.dataset.focusKey = "lab-rand";
      randBtn.append(
        svgIcon(["M16 3h5v5", "M4 20 21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"], 15),
        el("span", "", "Prueba otro sustantivo")
      );
      randBtn.addEventListener("click", function () {
        pickRandomNoun("lab-rand");
      });
      topRow.appendChild(randBtn);
      controls.appendChild(topRow);

      /* 3 pestañas de sustantivos */
      const tabDefs = [
        { key: "vowel", label: "Sin Batchim", list: nounsByTab.vowel },
        { key: "consonant", label: "Con Batchim", list: nounsByTab.consonant },
        { key: "rieul", label: "Especial ㄹ", list: nounsByTab.rieul }
      ];
      const tabs = el("div", "pt-seg-tabs is-three");
      tabs.setAttribute("role", "tablist");
      tabs.setAttribute("aria-label", "Tipo de final de sílaba del sustantivo");

      function activateLabTab(tabKey) {
        const def = tabDefs.find(function (item) {
          return item.key === tabKey;
        });
        if (!def) return;
        state.codaTab = def.key;
        if (def.list.length && !def.list.some(function (n) { return n.id === state.nounId; })) {
          state.nounId = def.list[0].id;
        }
        render("lab-tab-" + def.key);
      }

      tabDefs.forEach(function (t) {
        const isActive = state.codaTab === t.key;
        const tabBtn = btnEl("pt-seg-tab");
        tabBtn.id = "pt-lab-tab-" + t.key;
        tabBtn.dataset.focusKey = "lab-tab-" + t.key;
        tabBtn.setAttribute("role", "tab");
        tabBtn.setAttribute("aria-selected", String(isActive));
        tabBtn.setAttribute("aria-controls", "pt-lab-tabpanel");
        tabBtn.tabIndex = isActive ? 0 : -1;
        tabBtn.append(
          el("span", "", t.label),
          el("span", "pt-seg-count", "(" + t.list.length + ")")
        );
        tabBtn.addEventListener("click", function () {
          activateLabTab(t.key);
        });
        tabs.appendChild(tabBtn);
      });

      const currentTabIdx = Math.max(
        0,
        tabDefs.findIndex(function (t) {
          return t.key === state.codaTab;
        })
      );
      bindTablistKeys(
        tabs,
        tabDefs.map(function (t) {
          return t.key;
        }),
        currentTabIdx,
        activateLabTab
      );
      controls.appendChild(tabs);

      /* Cuadrícula de sustantivos de la pestaña activa */
      const nGrid = el("div", "pt-noun-grid");
      nGrid.id = "pt-lab-tabpanel";
      nGrid.setAttribute("role", "tabpanel");
      nGrid.setAttribute("aria-labelledby", "pt-lab-tab-" + state.codaTab);
      const activeList = nounsByTab[state.codaTab] || [];
      activeList.forEach(function (item) {
        const chip = btnEl("pt-noun-chip");
        const key = "lab-noun-" + item.id;
        chip.dataset.focusKey = key;
        chip.setAttribute("aria-pressed", String(item.id === noun.id));
        chip.append(
          koEl("span", "pt-noun-kr", item.kr),
          el("span", "pt-noun-es", item.es)
        );
        if (item.isDoubleBatchim) {
          chip.appendChild(el("span", "pt-noun-flag", "doble"));
        } else if (item.isPronoun) {
          chip.appendChild(el("span", "pt-noun-flag", "pron."));
        }
        chip.addEventListener("click", function () {
          state.nounId = item.id;
          render(key);
        });
        nGrid.appendChild(chip);
      });
      controls.appendChild(nGrid);

      /* Selector de partículas (variables + fijas) */
      const recSet = new Set(Array.isArray(noun.recommendedParticleIds) ? noun.recommendedParticleIds : []);

      function buildParticleGroup(headingText, secondaryCls, list) {
        if (!list.length) return null;
        const wrap = el("div", "pt-lab-p-group");
        wrap.appendChild(el("h3", "pt-picker-title" + secondaryCls, headingText));
        const row = el("div", "pt-pchip-row");
        list.forEach(function (p) {
          const pBtn = btnEl("pt-pchip");
          const pKey = "lab-particle-" + p.id;
          pBtn.dataset.focusKey = pKey;
          pBtn.setAttribute("aria-pressed", String(p.id === particle.id));
          if (recSet.has(p.id)) {
            const dot = el("span", "pt-rec-dot");
            dot.setAttribute("aria-hidden", "true");
            pBtn.appendChild(dot);
            pBtn.setAttribute("title", "Combinación natural recomendada con " + noun.kr);
          }
          pBtn.appendChild(koEl("span", "", p.displayForm));
          pBtn.addEventListener("click", function () {
            state.particleId = p.id;
            render(pKey);
          });
          row.appendChild(pBtn);
        });
        wrap.appendChild(row);
        return wrap;
      }

      const varGroup = buildParticleGroup(
        "2. Cambian según el Batchim",
        "",
        variableParticles
      );
      const fixGroup = buildParticleGroup(
        "Forma fija (no cambian)",
        " is-secondary",
        fixedParticles
      );
      if (varGroup) controls.appendChild(varGroup);
      if (fixGroup) controls.appendChild(fixGroup);

      const legend = el("p", "pt-lab-legend");
      const legendDot = el("span", "pt-rec-dot");
      legendDot.setAttribute("aria-hidden", "true");
      legend.appendChild(legendDot);
      appendMixedLang(legend, "Punto naranja: combinación más natural para «" + noun.kr + "».");
      controls.appendChild(legend);

      /* Columna derecha: descomposición en vivo + alertas + resultado */
      const stage = el("div", "pt-lab-stage");
      stage.setAttribute("aria-live", "polite");

      const lastChar = noun.lastSyllable || getLastHangulChar(noun.kr);
      const dec = decomposeSyllable(lastChar);
      const liveJongIdx = dec ? dec.jongIdx : noun.jongIdx;
      const condition = getCodaCondition(liveJongIdx);
      const allomorph = particle.allomorph || { pattern: "invariant", formsByCondition: {} };
      const selectedForm =
        (allomorph.formsByCondition && allomorph.formsByCondition[condition]) ||
        (particle.canonicalForms && particle.canonicalForms[0]) ||
        particle.displayForm;

      /* Cabecera del sustantivo seleccionado */
      const stTop = el("div", "pt-stage-top");
      const stNoun = el("div", "pt-stage-noun");
      stNoun.append(
        koEl("span", "pt-stage-noun-kr", noun.kr),
        el("span", "pt-stage-noun-es", "· " + noun.es)
      );
      const stTags = el("div", "pt-badge-row");
      if (DOMAIN_LABELS[noun.domain]) {
        stTags.appendChild(el("span", "pt-level-pill", DOMAIN_LABELS[noun.domain]));
      }
      if (noun.isDoubleBatchim) {
        stTags.appendChild(el("span", "pt-pattern-pill is-rieul", "Batchim doble"));
      }
      if (noun.isPronoun) {
        stTags.appendChild(el("span", "pt-pattern-pill", "Pronombre"));
      }
      stTop.append(stNoun, stTags);
      stage.appendChild(stTop);

      /* Descomposición Unicode real de la última sílaba */
      const decompBox = el("div", "pt-decomp-box");
      decompBox.appendChild(
        el("span", "pt-sub-label", "Análisis en vivo de la última sílaba")
      );
      const slots = el("div", "pt-decomp-slots");

      const slotCho = el("div", "pt-decomp-slot");
      slotCho.append(
        el("span", "pt-slot-label", "Inicial"),
        koEl("span", "pt-slot-val", dec ? dec.cho : "—")
      );
      const slotJung = el("div", "pt-decomp-slot");
      slotJung.append(
        el("span", "pt-slot-label", "Vocal"),
        koEl("span", "pt-slot-val", dec ? dec.jung : "—")
      );
      const codaCls =
        liveJongIdx === 8
          ? " is-coda-rieul"
          : liveJongIdx > 0
          ? " is-coda-active"
          : "";
      const slotJong = el("div", "pt-decomp-slot" + codaCls);
      slotJong.append(
        el("span", "pt-slot-label", "Batchim"),
        liveJongIdx > 0
          ? koEl("span", "pt-slot-val", dec ? dec.jong : JONG_LIST[liveJongIdx] || "Sí")
          : el("span", "pt-slot-val", "Sin")
      );

      slots.append(slotCho, slotJung, slotJong);
      decompBox.appendChild(slots);

      let decompDiagnosis = "";
      if (liveJongIdx === 0) {
        decompDiagnosis =
          "Última sílaba «" + lastChar + "» → termina en vocal (sin Batchim).";
      } else if (liveJongIdx === 8) {
        decompDiagnosis =
          "Última sílaba «" + lastChar + "» → termina en Batchim simple ㄹ (rama Especial ㄹ).";
      } else if (noun.isDoubleBatchim) {
        decompDiagnosis =
          "Última sílaba «" +
          lastChar +
          "» → Batchim doble (" +
          (dec ? dec.jong : "") +
          "): actúa siempre como consonante final general.";
      } else {
        decompDiagnosis =
          "Última sílaba «" +
          lastChar +
          "» → termina en consonante final (" +
          (dec ? dec.jong : "") +
          ").";
      }
      decompBox.appendChild(mixedEl("p", "pt-decomp-note", decompDiagnosis));
      stage.appendChild(decompBox);

      /* Detección de supleción de pronombre, contracción, excepción ㄹ e incompatibilidades */
      const contractionMatch =
        noun.contractionWithUi && selectedForm === "의" ? noun.contractionWithUi : null;

      let suppletionMatch = null;
      if (!contractionMatch && Array.isArray(allomorph.pronounSuppletions)) {
        suppletionMatch =
          allomorph.pronounSuppletions.find(function (s) {
            return s.basePronounKr === noun.kr && s.particleForm === selectedForm;
          }) || null;
      }
      if (!contractionMatch && !suppletionMatch && noun.suppletiveBeforeGa && selectedForm === "가") {
        const rawSupp = String(noun.suppletiveBeforeGa);
        const suppResult = rawSupp.endsWith("가") ? rawSupp : rawSupp + "가";
        suppletionMatch = {
          basePronounKr: noun.kr,
          particleForm: "가",
          resultKr: suppResult,
          forbiddenKr: "*" + noun.kr + "가",
          pron: "[" + suppResult + "]",
          noteEs:
            "Antes de 가 este pronombre cambia obligatoriamente de raíz: se dice " +
            suppResult +
            ", nunca *" +
            noun.kr +
            "가."
        };
      }

      const firstPartDec = decomposeSyllable(selectedForm ? selectedForm.charAt(0) : "");
      const startsWithVowel = Boolean(firstPartDec && firstPartDec.choIdx === 11);

      const incompat = findIncompatibility(noun, particle, particlesById);
      const isRieulTriggered =
        condition === "consonant_rieul" && allomorph.pattern === "rieul_exception";

      /* Alertas pedagógicas contextuales */
      const alertsWrap = el("div", "pt-lab-alerts");

      if (isRieulTriggered) {
        const a = el("div", "pt-lab-alert is-rieul");
        a.append(
          mixedEl("div", "pt-lab-alert-title", "★ Excepción del Batchim ㄹ activada"),
          mixedEl(
            "span",
            "",
            "Como «" +
              noun.kr +
              "» ya termina en ㄹ, se une directamente con 로 (" +
              noun.kr +
              "로) y nunca con *으로."
          )
        );
        alertsWrap.appendChild(a);
      } else if (condition === "consonant_rieul" && allomorph.pattern === "binary_coda") {
        const a = el("div", "pt-lab-alert is-info");
        a.append(
          mixedEl("div", "pt-lab-alert-title", "Nota clave sobre ㄹ"),
          mixedEl(
            "span",
            "",
            "Aquí «" +
              noun.kr +
              "» usa la forma normal de Batchim (" +
              selectedForm +
              "). Recuerda: la excepción ㄹ solo existe con (으)로."
          )
        );
        alertsWrap.appendChild(a);
      }

      if (noun.isDoubleBatchim) {
        const a = el("div", "pt-lab-alert is-rieul");
        const dblMsg =
          allomorph.pattern === "rieul_exception"
            ? "Aunque «" +
              noun.kr +
              "» lleva un Batchim doble, no es una ㄹ simple: siempre toma 으로 (" +
              noun.kr +
              "으로), nunca *로."
            : startsWithVowel
            ? "«" +
              noun.kr +
              "» tiene Batchim doble (겹받침): cuenta como consonante final y enlaza su segunda consonante al pronunciarse."
            : "«" +
              noun.kr +
              "» tiene Batchim doble (겹받침): cuenta como consonante final y se simplifica a una sola consonante final antes de partículas que empiezan por consonante.";
        a.append(
          el("div", "pt-lab-alert-title", "Batchim doble detectado"),
          mixedEl("span", "", dblMsg)
        );
        alertsWrap.appendChild(a);
      }

      if (suppletionMatch) {
        const a = el("div", "pt-lab-alert is-rieul");
        const headLine = el("div", "pt-lab-alert-title");
        headLine.append(
          el("span", "", "Cambio obligatorio de pronombre: "),
          koEl("span", "", suppletionMatch.basePronounKr + " + " + suppletionMatch.particleForm + " → " + suppletionMatch.resultKr)
        );
        a.append(
          headLine,
          mixedEl(
            "span",
            "",
            suppletionMatch.noteEs + " (Evita " + suppletionMatch.forbiddenKr + ")."
          )
        );
        alertsWrap.appendChild(a);
      } else if (contractionMatch) {
        const a = el("div", "pt-lab-alert is-info");
        const headLine = el("div", "pt-lab-alert-title");
        headLine.append(
          mixedEl("span", "", "Contracción natural con 의: "),
          koEl("span", "", noun.kr + "의 → " + contractionMatch)
        );
        a.append(
          headLine,
          mixedEl(
            "span",
            "",
            "En coreano cotidiano, " +
              noun.kr +
              "의 casi siempre se contrae a " +
              contractionMatch +
              " delante de otro sustantivo."
          )
        );
        alertsWrap.appendChild(a);
      }

      if (incompat) {
        const a = el("div", "pt-lab-alert is-incompatible");
        const titleLine = el("div", "pt-lab-alert-title");
        titleLine.append(
          svgIcon(["M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z", "M12 9v4", "M12 17h.01"], 16),
          el("span", "", "¡Atención! Combinación no natural en coreano")
        );
        a.append(titleLine, mixedEl("span", "", incompat.warningEs));

        if (incompat.suggestedParticleId && particlesById[incompat.suggestedParticleId]) {
          const suggested = particlesById[incompat.suggestedParticleId];
          const actWrap = el("div", "pt-lab-alert-actions");
          const fixBtn = btnEl("pt-action-btn");
          fixBtn.append(
            el("span", "", "Prueba mejor con "),
            koEl("span", "", suggested.displayForm)
          );
          fixBtn.addEventListener("click", function () {
            state.particleId = suggested.id;
            render("lab-particle-" + suggested.id);
          });
          actWrap.appendChild(fixBtn);
          a.appendChild(actWrap);
        }
        alertsWrap.appendChild(a);
      }

      if (alertsWrap.childNodes.length) {
        stage.appendChild(alertsWrap);
      }

      /* Resultado combinado + pronunciación (precomputedOutputs prioritario, corchetes unificados) */
      const pre =
        noun.precomputedOutputs && noun.precomputedOutputs[particle.id]
          ? noun.precomputedOutputs[particle.id]
          : null;

      const combinedKr = pre
        ? pre.combinedKr
        : suppletionMatch
        ? suppletionMatch.resultKr
        : noun.kr + selectedForm;

      const matchedPronounRule =
        Array.isArray(allomorph.pronounSuppletions)
          ? allomorph.pronounSuppletions.find(function (s) {
              return s.basePronounKr === noun.kr && s.particleForm === selectedForm;
            }) || null
          : null;

      const colloquialPron =
        (suppletionMatch && suppletionMatch.colloquialPron) ||
        (matchedPronounRule && matchedPronounRule.colloquialPron) ||
        null;

      const est = pre
        ? {
            pron:
              formatBracketPron(pre.pron) +
              (colloquialPron ? " · coloquial " + formatBracketPron(colloquialPron) : ""),
            phoneticChange: Boolean(pre.phoneticChange || colloquialPron),
            rules: Array.isArray(pre.phonologicalRules) ? pre.phonologicalRules : []
          }
        : estimatePronunciation(
            noun,
            particle,
            selectedForm,
            combinedKr,
            suppletionMatch,
            contractionMatch
          );

      const resBox = el(
        "div",
        "pt-result-box" +
          (incompat ? " is-incompatible" : isRieulTriggered ? " is-rieul" : "")
      );

      const eqBar = el("div", "pt-eq-bar");
      eqBar.append(
        koEl("span", "pt-eq-part", noun.kr),
        el("span", "", "+"),
        koEl("span", "pt-eq-part is-particle", selectedForm),
        el("span", "", "=")
      );

      const wordDisplay = koEl(
        "div",
        "pt-result-word" + (incompat ? " is-incompatible" : ""),
        incompat ? "*" + combinedKr : combinedKr
      );

      resBox.append(eqBar, wordDisplay);

      if (!incompat) {
        const pronRow = el("div", "pt-result-pron-row");
        pronRow.append(
          el("span", "", "Pronunciación real:"),
          koEl("span", "pt-result-pron", est.pron)
        );
        resBox.appendChild(pronRow);

        const activeRules = (est.rules || []).filter(function (r) {
          return r && r !== "none" && PHONO_LABELS[r];
        });
        if (activeRules.length) {
          const pTags = el("div", "pt-phono-tags");
          activeRules.forEach(function (tag) {
            pTags.appendChild(el("span", "pt-level-pill", PHONO_LABELS[tag]));
          });
          resBox.appendChild(pTags);
        }
      }

      stage.appendChild(resBox);

      /* Frase de ejemplo contextual (solo cuando la combinación es natural) */
      if (!incompat) {
        let sampleKr = pre && pre.sampleSentenceKr ? pre.sampleSentenceKr : "";
        let sampleEs = pre && pre.sampleSentenceEs ? pre.sampleSentenceEs : "";
        if (!sampleKr) {
          const fb = buildFallbackSentence(noun, particle, combinedKr);
          if (fb) {
            sampleKr = fb.kr;
            sampleEs = fb.es;
          }
        }
        if (sampleKr) {
          const sentBox = el("div", "pt-lab-sentence");
          sentBox.appendChild(el("span", "pt-sub-label", "Ejemplo en contexto"));
          const krLine = el("div", "pt-ex-kr");
          appendHighlightedKorean(krLine, sampleKr, combinedKr);
          sentBox.appendChild(krLine);
          if (sampleEs) {
            sentBox.appendChild(el("div", "pt-ex-es", sampleEs));
          }
          stage.appendChild(sentBox);
        }
      }

      grid.append(controls, stage);
      host.appendChild(grid);
      restoreFocusByKey(host, focusKey);
    }

    render();
    return { selectParticle: selectParticleFromOutside };
  }

  /* ==========================================================================
     SECCIÓN 03 — Interruptor de Matices (16) + 20 Trampas L1 del Español
     ========================================================================== */
  function initContrastAndTraps(db) {
    const host = document.getElementById("pt-contrast-app");
    if (!host) return;

    const pairs = Array.isArray(db.contrastPairs) ? db.contrastPairs : [];
    const traps = Array.isArray(db.spanishTraps)
      ? db.spanishTraps.slice().sort(function (a, b) {
          return (a.rank || 0) - (b.rank || 0);
        })
      : [];

    if (!pairs.length && !traps.length) {
      renderErrorBox(host, "No hay pares de matices ni trampas disponibles.");
      return;
    }

    const pairSides = {};
    pairs.forEach(function (pair) {
      pairSides[pair.id] = "left";
    });

    const state = {
      view: "pairs",
      pairModFilter: "all",
      trapModFilter: "all"
    };

    function collectModules(items) {
      const seen = [];
      items.forEach(function (item) {
        if (item.moduleId && seen.indexOf(item.moduleId) === -1) {
          seen.push(item.moduleId);
        }
      });
      return seen.sort(function (a, b) {
        if (a === "ALL") return -1;
        if (b === "ALL") return 1;
        return parseInt(a.slice(1), 10) - parseInt(b.slice(1), 10);
      });
    }

    function renderPairsView() {
      const wrap = el("div");
      wrap.id = "pt-contrast-tabpanel";
      wrap.setAttribute("role", "tabpanel");
      wrap.setAttribute("aria-labelledby", "pt-contrast-tab-pairs");
      const modsPresent = collectModules(pairs);

      const filterRow = el("div", "pt-filter-bar");
      filterRow.setAttribute("role", "group");
      filterRow.setAttribute("aria-label", "Filtrar pares de matices por módulo");

      const allBtn = btnEl("pt-filter-pill", "Todos (" + pairs.length + ")");
      allBtn.dataset.focusKey = "contrast-pair-filter-all";
      allBtn.setAttribute("aria-pressed", String(state.pairModFilter === "all"));
      allBtn.addEventListener("click", function () {
        state.pairModFilter = "all";
        render("contrast-pair-filter-all");
      });
      filterRow.appendChild(allBtn);

      modsPresent.forEach(function (mId) {
        const count = pairs.filter(function (p) {
          return p.moduleId === mId;
        }).length;
        const btn = btnEl("pt-filter-pill", mId + " (" + count + ")");
        const key = "contrast-pair-filter-" + mId;
        btn.dataset.focusKey = key;
        btn.setAttribute("aria-pressed", String(state.pairModFilter === mId));
        btn.addEventListener("click", function () {
          state.pairModFilter = mId;
          render(key);
        });
        filterRow.appendChild(btn);
      });

      wrap.appendChild(filterRow);

      const filtered =
        state.pairModFilter === "all"
          ? pairs
          : pairs.filter(function (p) {
              return p.moduleId === state.pairModFilter;
            });

      const grid = el("div", "pt-contrast-grid");
      filtered.forEach(function (pair) {
        const card = el("article", "pt-contrast-card");

        const metaRow = el("div", "pt-card-meta-row");
        metaRow.appendChild(el("span", "pt-ui-mod-badge", pair.moduleId));
        if (pair.spanishTriggerEs) {
          metaRow.appendChild(
            el("span", "pt-trigger-pill", "Trampa: " + pair.spanishTriggerEs)
          );
        }

        const title = mixedEl("h3", "pt-contrast-title", pair.titleEs);
        const axis = mixedEl("p", "pt-contrast-axis", pair.contrastAxisEs);

        const activeKey = pairSides[pair.id] || "left";
        const stage = el("div", "pt-contrast-stage");
        stage.setAttribute("aria-live", "polite");

        const switchGroup = el("div", "pt-ab-switch");
        switchGroup.setAttribute("role", "radiogroup");
        switchGroup.setAttribute("aria-label", "Alterna entre las dos opciones de " + pair.titleEs);

        function paintSide(sideKey) {
          pairSides[pair.id] = sideKey;
          const side = sideKey === "right" ? pair.right : pair.left;
          const isUngram = Boolean(side.isUngrammatical);

          stage.className =
            "pt-contrast-stage" +
            (sideKey === "right" ? " is-side-b" : "") +
            (isUngram ? " is-ungrammatical" : "");

          clearNode(stage);
          if (isUngram) {
            stage.appendChild(
              el("div", "pt-ungram-banner", "✕ Incorrecto en coreano")
            );
          }
          stage.append(
            koEl("div", "pt-contrast-kr", side.kr),
            koEl("div", "pt-contrast-pron", side.pron),
            el("div", "pt-contrast-es", side.es)
          );

          const nuanceBox = el("div", "pt-nuance-box");
          nuanceBox.appendChild(el("strong", "", "Lo que realmente dices en español"));
          appendMixedLang(nuanceBox, side.nuanceEs);
          stage.appendChild(nuanceBox);

          btnA.setAttribute("aria-checked", String(sideKey === "left"));
          btnB.setAttribute("aria-checked", String(sideKey === "right"));
          btnA.tabIndex = sideKey === "left" ? 0 : -1;
          btnB.tabIndex = sideKey === "right" ? 0 : -1;
        }

        const btnA = btnEl("pt-ab-btn");
        btnA.setAttribute("role", "radio");
        if (pair.left.isUngrammatical) {
          btnA.appendChild(el("span", "", "✕ "));
        }
        btnA.appendChild(koEl("span", "", pair.left.particleLabel));

        const btnB = btnEl("pt-ab-btn is-side-b");
        btnB.setAttribute("role", "radio");
        if (pair.right.isUngrammatical) {
          btnB.appendChild(el("span", "", "✕ "));
        }
        btnB.appendChild(koEl("span", "", pair.right.particleLabel));

        btnA.addEventListener("click", function () {
          paintSide("left");
        });
        btnB.addEventListener("click", function () {
          paintSide("right");
        });

        switchGroup.addEventListener("keydown", function (e) {
          if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
            e.preventDefault();
            const nextKey = pairSides[pair.id] === "left" ? "right" : "left";
            paintSide(nextKey);
            (nextKey === "left" ? btnA : btnB).focus();
          }
        });

        switchGroup.append(btnA, btnB);
        paintSide(activeKey);

        const why = el("p", "pt-contrast-why");
        why.appendChild(el("strong", "", "Por qué importa: "));
        appendMixedLang(why, pair.whyItMattersEs);

        card.append(metaRow, title, axis, switchGroup, stage, why);
        grid.appendChild(card);
      });

      wrap.appendChild(grid);
      return wrap;
    }

    function renderTrapsView() {
      const wrap = el("div");
      wrap.id = "pt-contrast-tabpanel";
      wrap.setAttribute("role", "tabpanel");
      wrap.setAttribute("aria-labelledby", "pt-contrast-tab-traps");
      const modsPresent = collectModules(traps);

      const filterRow = el("div", "pt-filter-bar");
      filterRow.setAttribute("role", "group");
      filterRow.setAttribute("aria-label", "Filtrar trampas del español por módulo");

      const allBtn = btnEl("pt-filter-pill", "Todas (" + traps.length + ")");
      allBtn.dataset.focusKey = "contrast-trap-filter-all";
      allBtn.setAttribute("aria-pressed", String(state.trapModFilter === "all"));
      allBtn.addEventListener("click", function () {
        state.trapModFilter = "all";
        render("contrast-trap-filter-all");
      });
      filterRow.appendChild(allBtn);

      modsPresent.forEach(function (mId) {
        const count = traps.filter(function (t) {
          return t.moduleId === mId;
        }).length;
        const label = (mId === "ALL" ? "General" : mId) + " (" + count + ")";
        const btn = btnEl("pt-filter-pill", label);
        const key = "contrast-trap-filter-" + mId;
        btn.dataset.focusKey = key;
        btn.setAttribute("aria-pressed", String(state.trapModFilter === mId));
        btn.addEventListener("click", function () {
          state.trapModFilter = mId;
          render(key);
        });
        filterRow.appendChild(btn);
      });
      wrap.appendChild(filterRow);

      const filtered =
        state.trapModFilter === "all"
          ? traps
          : traps.filter(function (t) {
              return t.moduleId === state.trapModFilter;
            });

      const grid = el("div", "pt-traps-grid");
      filtered.forEach(function (t) {
        const card = el("article", "pt-trap-card");

        const top = el("div", "pt-card-meta-row");
        const leftMeta = el("div", "pt-badge-row");
        leftMeta.append(
          el("span", "pt-trap-rank", "#" + String(t.rank).padStart(2, "0")),
          el("span", "pt-ui-mod-badge", t.moduleId === "ALL" ? "General" : t.moduleId)
        );
        top.append(leftMeta, el("span", "pt-trigger-pill", t.spanishTrigger));

        const comp = el("div", "pt-trap-compare");

        const wrongBox = el("div", "pt-trap-wrong");
        wrongBox.append(
          el("span", "pt-trap-tag", "✕ Error típico"),
          koEl("span", "pt-trap-kr-bad", t.wrongKr)
        );

        const rightBox = el("div", "pt-trap-right");
        rightBox.append(
          el("span", "pt-trap-tag", "✓ Forma natural"),
          koEl("strong", "pt-trap-kr-good", t.correctKr),
          koEl("span", "pt-trap-pron", t.correctPron),
          el("span", "pt-ex-es", t.esMeaning)
        );

        comp.append(wrongBox, rightBox);

        const mech = mixedEl("p", "pt-trap-copy", t.l1MechanismEs);
        const tip = el("p", "pt-trap-tip");
        tip.appendChild(el("strong", "", "Clave: "));
        appendMixedLang(tip, t.tipEs);

        card.append(top, comp, mech, tip);
        grid.appendChild(card);
      });

      wrap.appendChild(grid);
      return wrap;
    }

    function render(focusKey) {
      clearNode(host);

      const toolbar = el("div", "pt-contrast-toolbar");
      const modeTabs = el("div", "pt-seg-tabs is-two");
      modeTabs.setAttribute("role", "tablist");
      modeTabs.setAttribute("aria-label", "Modo de exploración de matices y trampas");

      function activateContrastTab(viewKey) {
        state.view = viewKey;
        render("contrast-tab-" + viewKey);
      }

      const pairsTab = btnEl("pt-seg-tab");
      pairsTab.id = "pt-contrast-tab-pairs";
      pairsTab.dataset.focusKey = "contrast-tab-pairs";
      pairsTab.setAttribute("role", "tab");
      pairsTab.setAttribute("aria-selected", String(state.view === "pairs"));
      pairsTab.setAttribute("aria-controls", "pt-contrast-tabpanel");
      pairsTab.tabIndex = state.view === "pairs" ? 0 : -1;
      pairsTab.append(
        el("span", "", "Interruptor de Matices"),
        el("span", "pt-seg-count", "(" + pairs.length + ")")
      );
      pairsTab.addEventListener("click", function () {
        activateContrastTab("pairs");
      });

      const trapsTab = btnEl("pt-seg-tab");
      trapsTab.id = "pt-contrast-tab-traps";
      trapsTab.dataset.focusKey = "contrast-tab-traps";
      trapsTab.setAttribute("role", "tab");
      trapsTab.setAttribute("aria-selected", String(state.view === "traps"));
      trapsTab.setAttribute("aria-controls", "pt-contrast-tabpanel");
      trapsTab.tabIndex = state.view === "traps" ? 0 : -1;
      trapsTab.append(
        el("span", "", "Trampas L1 del Español"),
        el("span", "pt-seg-count", "(" + traps.length + ")")
      );
      trapsTab.addEventListener("click", function () {
        activateContrastTab("traps");
      });

      modeTabs.append(pairsTab, trapsTab);
      bindTablistKeys(
        modeTabs,
        ["pairs", "traps"],
        state.view === "pairs" ? 0 : 1,
        activateContrastTab
      );
      toolbar.appendChild(modeTabs);

      host.append(
        toolbar,
        state.view === "pairs" ? renderPairsView() : renderTrapsView()
      );
      restoreFocusByKey(host, focusKey);
    }

    render();
  }

  /* ==========================================================================
     SECCIÓN 04 — Arena de Práctica Contextual (180 frases)
     ========================================================================== */
  function initArena(db) {
    const host = document.getElementById("pt-arena-app");
    if (!host) return;

    const allQuestions = Array.isArray(db.contextQuiz) ? db.contextQuiz : [];
    const modules = Array.isArray(db.modules) ? db.modules : [];

    if (!allQuestions.length) {
      renderErrorBox(host, "No hay preguntas de práctica disponibles.");
      return;
    }

    const state = {
      moduleFilter: "all",
      difficultyFilter: "all",
      roundLength: 12,
      queue: [],
      index: 0,
      chosenIndex: null,
      score: 0,
      streak: 0,
      bestStreak: 0,
      missed: [],
      finished: false,
      isRetryRound: false
    };

    function getFilteredPool() {
      return allQuestions.filter(function (q) {
        const modOk = state.moduleFilter === "all" || q.moduleId === state.moduleFilter;
        const diffOk =
          state.difficultyFilter === "all" || q.difficulty === state.difficultyFilter;
        return modOk && diffOk;
      });
    }

    function startNewRound(customList, isRetry, focusTarget) {
      const pool = customList || getFilteredPool();
      const shuffled = shuffleArray(pool);
      const limit = customList ? shuffled.length : Math.min(state.roundLength, shuffled.length);

      state.queue = shuffled.slice(0, limit);
      state.index = 0;
      state.chosenIndex = null;
      state.score = 0;
      state.streak = 0;
      state.bestStreak = 0;
      state.missed = [];
      state.finished = false;
      state.isRetryRound = Boolean(isRetry);
      render(focusTarget);
    }

    function handleAnswer(optionIdx) {
      if (state.chosenIndex !== null || state.finished) return;
      const q = state.queue[state.index];
      if (!q) return;

      state.chosenIndex = optionIdx;
      const isRight = optionIdx === q.correctIndex;
      if (isRight) {
        state.score += 1;
        state.streak += 1;
        if (state.streak > state.bestStreak) {
          state.bestStreak = state.streak;
        }
      } else {
        state.streak = 0;
        const chosenText = q.options[optionIdx];
        const reason =
          (q.wrongReasonByOption && q.wrongReasonByOption[chosenText]) ||
          q.correctExplainEs;
        state.missed.push({
          question: q,
          chosenText: chosenText,
          reasonEs: reason
        });
      }
      render({ type: "next-btn" });
    }

    function handleNext() {
      if (state.index + 1 >= state.queue.length) {
        state.finished = true;
      } else {
        state.index += 1;
        state.chosenIndex = null;
      }
      render({ type: "after-next" });
    }

    function renderBlankSentence(container, sentenceKr, filledText, isCorrect) {
      clearNode(container);
      const parts = String(sentenceKr || "").split("___");
      parts.forEach(function (part, idx) {
        if (part) {
          container.appendChild(koEl("span", "", part));
        }
        if (idx < parts.length - 1) {
          const slotCls =
            "pt-blank-slot" +
            (filledText !== null ? (isCorrect ? " is-correct" : " is-wrong") : "");
          const slot = filledText !== null
            ? koEl("span", slotCls, filledText)
            : el("span", slotCls, "___");
          container.appendChild(slot);
        }
      });
    }

    function renderControls() {
      const panel = el("div", "pt-arena-controls");

      /* Filtro por módulo */
      const modGroup = el("div", "pt-control-group");
      modGroup.appendChild(el("span", "pt-sub-label", "Filtra por módulo"));
      const modRow = el("div", "pt-chip-row");

      const allBtn = btnEl("pt-chip", "Todos (" + allQuestions.length + ")");
      allBtn.dataset.focusKey = "arena-mod-all";
      allBtn.setAttribute("aria-pressed", String(state.moduleFilter === "all"));
      allBtn.addEventListener("click", function () {
        state.moduleFilter = "all";
        startNewRound(null, false, { type: "key", key: "arena-mod-all" });
      });
      modRow.appendChild(allBtn);

      const modIds = modules.length
        ? modules.map(function (m) {
            return m.id;
          })
        : ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10"];

      modIds.forEach(function (mId) {
        const count = allQuestions.filter(function (q) {
          return q.moduleId === mId;
        }).length;
        if (!count) return;
        const btn = btnEl("pt-chip", mId + " (" + count + ")");
        const key = "arena-mod-" + mId;
        btn.dataset.focusKey = key;
        btn.setAttribute("aria-pressed", String(state.moduleFilter === mId));
        btn.addEventListener("click", function () {
          state.moduleFilter = mId;
          startNewRound(null, false, { type: "key", key: key });
        });
        modRow.appendChild(btn);
      });

      modGroup.appendChild(modRow);
      panel.appendChild(modGroup);

      /* Dificultad + duración de ronda */
      const subRow = el("div", "pt-arena-subcontrols");

      const diffGroup = el("div", "pt-control-group");
      diffGroup.appendChild(el("span", "pt-sub-label", "Dificultad"));
      const diffRow = el("div", "pt-chip-row");

      const modScoped = allQuestions.filter(function (q) {
        return state.moduleFilter === "all" || q.moduleId === state.moduleFilter;
      });

      ["all", "basic", "intermediate", "trap"].forEach(function (dKey) {
        const dCount =
          dKey === "all"
            ? modScoped.length
            : modScoped.filter(function (q) {
                return q.difficulty === dKey;
              }).length;
        const btn = btnEl("pt-chip", DIFFICULTY_LABELS[dKey] + " (" + dCount + ")");
        const key = "arena-diff-" + dKey;
        btn.dataset.focusKey = key;
        btn.setAttribute("aria-pressed", String(state.difficultyFilter === dKey));
        btn.addEventListener("click", function () {
          state.difficultyFilter = dKey;
          startNewRound(null, false, { type: "key", key: key });
        });
        diffRow.appendChild(btn);
      });
      diffGroup.appendChild(diffRow);

      const lenGroup = el("div", "pt-control-group");
      lenGroup.appendChild(el("span", "pt-sub-label", "Duración de ronda"));
      const lenRow = el("div", "pt-chip-row");
      [6, 12, 18].forEach(function (n) {
        const btn = btnEl("pt-chip", n + " frases");
        const key = "arena-len-" + n;
        btn.dataset.focusKey = key;
        btn.setAttribute("aria-pressed", String(state.roundLength === n));
        btn.addEventListener("click", function () {
          state.roundLength = n;
          startNewRound(null, false, { type: "key", key: key });
        });
        lenRow.appendChild(btn);
      });
      lenGroup.appendChild(lenRow);

      subRow.append(diffGroup, lenGroup);
      panel.appendChild(subRow);
      return panel;
    }

    function renderSummaryCard() {
      const card = el("div", "pt-arena-card pt-arena-summary");
      const total = state.queue.length || 1;
      const pct = Math.round((state.score / total) * 100);

      let msg =
        "Buen entrenamiento. Repite tus errores para fijar el matiz y notarás la diferencia al instante.";
      if (pct === 100) {
        msg =
          "¡Impecable! Has acertado todas las frases de esta ronda con total precisión.";
      } else if (pct >= 80) {
        msg =
          "¡Muy bien! Ya dominas la lógica principal. Un repaso rápido a los fallos y lo clavas.";
      }

      const summaryTitle = el("h3", "pt-summary-title", "¡Ronda completada!");
      summaryTitle.tabIndex = -1;
      card.append(
        summaryTitle,
        el("p", "pt-summary-msg", msg)
      );

      const kpis = el("div", "pt-summary-kpis");
      [
        { val: state.score + " / " + total, label: "Aciertos" },
        { val: pct + "%", label: "Precisión" },
        { val: String(state.bestStreak), label: "Mejor racha" }
      ].forEach(function (k) {
        const box = el("div", "pt-kpi-box");
        box.append(
          el("span", "pt-kpi-val", k.val),
          el("span", "pt-kpi-label", k.label)
        );
        kpis.appendChild(box);
      });
      card.appendChild(kpis);

      if (state.missed.length) {
        card.appendChild(
          el("span", "pt-sub-label", "Repasa tus errores de esta ronda (" + state.missed.length + ")")
        );
        const list = el("div", "pt-missed-list");
        state.missed.forEach(function (m) {
          const q = m.question;
          const item = el("div", "pt-missed-item");
          const top = el("div", "pt-badge-row");
          const badSpan = el("span", "pt-stack-bad");
          badSpan.append(el("span", "", "Elegiste: "), koEl("span", "", m.chosenText));
          const goodSpan = el("span", "pt-stack-good");
          goodSpan.append(el("span", "", "✓ Correcta: "), koEl("span", "", q.options[q.correctIndex]));
          top.append(el("span", "pt-ui-mod-badge", q.moduleId), badSpan, goodSpan);
          item.append(
            top,
            mixedEl("div", "pt-ex-es", q.contextEs),
            koEl("div", "pt-ex-kr", q.completedKr),
            koEl("div", "pt-ex-pron", q.completedPron),
            mixedEl("p", "pt-stack-desc", m.reasonEs)
          );
          list.appendChild(item);
        });
        card.appendChild(list);
      }

      const actions = el("div", "pt-summary-actions");
      if (state.missed.length) {
        const retryBtn = btnEl("pt-action-btn is-primary", "Repite los errores");
        retryBtn.addEventListener("click", function () {
          const retryQuestions = state.missed.map(function (m) {
            return m.question;
          });
          startNewRound(retryQuestions, true, { type: "after-next" });
        });
        actions.appendChild(retryBtn);
      }

      const newBtn = btnEl(
        state.missed.length ? "pt-action-btn" : "pt-action-btn is-primary",
        "Empieza otra ronda"
      );
      newBtn.addEventListener("click", function () {
        startNewRound(null, false, { type: "after-next" });
      });
      actions.appendChild(newBtn);

      card.appendChild(actions);
      return card;
    }

    function renderPlayCard() {
      const card = el("div", "pt-arena-card");

      if (!state.queue.length) {
        const empty = el(
          "div",
          "pt-status-box",
          "No hay frases que coincidan con este módulo y dificultad. Prueba con «Todas» en dificultad."
        );
        const resetBtn = btnEl("pt-action-btn is-primary", "Muestra todas las dificultades");
        resetBtn.addEventListener("click", function () {
          state.difficultyFilter = "all";
          startNewRound(null, false, { type: "after-next" });
        });
        card.append(empty, resetBtn);
        return card;
      }

      const q = state.queue[state.index];
      const total = state.queue.length;
      const answered = state.chosenIndex !== null;
      const isRight = answered && state.chosenIndex === q.correctIndex;
      const completedCount = state.index + (answered ? 1 : 0);
      const progressPct = Math.round((completedCount / total) * 100);

      /* HUD y barra de progreso */
      const hud = el("div", "pt-arena-hud");
      const hudRow = el("div", "pt-arena-hud-row");
      const leftHud = el(
        "span",
        "",
        (state.isRetryRound ? "Repaso de errores · " : "") +
          "Frase " +
          (state.index + 1) +
          " de " +
          total
      );
      const stats = el("div", "pt-arena-stats");
      stats.append(
        el("span", "pt-streak-pill", "Racha: " + state.streak),
        el("span", "pt-level-pill", "Aciertos: " + state.score)
      );
      hudRow.append(leftHud, stats);

      const track = el("div", "pt-progress-track");
      track.setAttribute("role", "progressbar");
      track.setAttribute("aria-label", "Progreso de la ronda");
      track.setAttribute("aria-valuemin", "0");
      track.setAttribute("aria-valuemax", String(total));
      track.setAttribute("aria-valuenow", String(completedCount));
      const fill = el("div", "pt-progress-fill");
      fill.style.width = progressPct + "%";
      track.appendChild(fill);

      hud.append(hudRow, track);
      card.appendChild(hud);

      /* Metadatos de la pregunta */
      const metaRow = el("div", "pt-badge-row");
      metaRow.append(
        el("span", "pt-ui-mod-badge", q.moduleId),
        el(
          "span",
          "pt-pattern-pill" + (q.difficulty === "trap" ? " is-rieul" : ""),
          DIFFICULTY_LABELS[q.difficulty] || q.difficulty
        )
      );
      card.appendChild(metaRow);

      /* Contexto en español (garantiza respuesta única sin ambigüedad) */
      const ctxBox = el("div", "pt-arena-context");
      ctxBox.append(
        el("span", "pt-sub-label", "Situación e intención en español"),
        mixedEl("p", "pt-arena-context-text", q.contextEs)
      );
      card.appendChild(ctxBox);

      /* Frase coreana con hueco */
      const sentenceBox = el("div", "pt-arena-sentence");
      renderBlankSentence(
        sentenceBox,
        q.sentenceKr,
        answered ? q.options[state.chosenIndex] : null,
        isRight
      );
      card.appendChild(sentenceBox);

      /* 4 opciones */
      const optGrid = el("div", "pt-arena-options");
      q.options.forEach(function (optText, idx) {
        const optBtn = btnEl("pt-arena-opt");
        optBtn.disabled = answered;

        if (answered) {
          if (idx === q.correctIndex) {
            optBtn.className += " is-correct";
          } else if (idx === state.chosenIndex) {
            optBtn.className += " is-wrong";
          }
        }

        optBtn.appendChild(koEl("span", "", optText));

        if (answered && idx === q.correctIndex) {
          optBtn.appendChild(el("span", "pt-opt-marker", "✓ Correcta"));
        } else if (answered && idx === state.chosenIndex) {
          optBtn.appendChild(el("span", "pt-opt-marker", "✕ Tu elección"));
        }

        optBtn.addEventListener("click", function () {
          handleAnswer(idx);
        });
        optGrid.appendChild(optBtn);
      });
      card.appendChild(optGrid);

      /* Diagnóstico inmediato tras responder */
      if (answered) {
        const fb = el("div", "pt-arena-feedback " + (isRight ? "is-correct" : "is-wrong"));
        fb.setAttribute("aria-live", "polite");

        const chosenText = q.options[state.chosenIndex];
        const explainText = isRight
          ? q.correctExplainEs
          : (q.wrongReasonByOption && q.wrongReasonByOption[chosenText]) || q.correctExplainEs;

        const fbHead = el("div", "pt-fb-head");
        if (isRight) {
          fbHead.textContent = "✓ ¡Correcto! Has elegido la partícula exacta.";
        } else {
          fbHead.append(
            document.createTextNode("✕ Casi — mira por qué «"),
            koEl("span", "", chosenText),
            document.createTextNode("» no encaja aquí")
          );
        }

        fb.append(fbHead, mixedEl("p", "pt-fb-explain", explainText));

        const recap = el("div", "pt-fb-recap");
        recap.append(
          koEl("div", "pt-ex-kr", q.completedKr),
          koEl("div", "pt-ex-pron", q.completedPron),
          el("div", "pt-ex-es", q.translationEs)
        );
        fb.appendChild(recap);

        const fbActions = el("div", "pt-fb-actions");
        const nextBtn = btnEl(
          "pt-action-btn is-primary",
          state.index + 1 >= total ? "Mira tu resumen" : "Continúa"
        );
        nextBtn.dataset.focusKey = "arena-next-btn";
        nextBtn.addEventListener("click", handleNext);
        fbActions.appendChild(nextBtn);
        fb.appendChild(fbActions);

        card.appendChild(fb);
      }

      return card;
    }

    function render(focusTarget) {
      clearNode(host);
      const wrap = el("div", "pt-arena-wrap");
      wrap.append(
        renderControls(),
        state.finished ? renderSummaryCard() : renderPlayCard()
      );
      host.appendChild(wrap);

      if (!focusTarget) return;
      if (focusTarget.type === "key" && focusTarget.key) {
        restoreFocusByKey(host, focusTarget.key);
      } else if (focusTarget.type === "next-btn") {
        restoreFocusByKey(host, "arena-next-btn");
      } else if (focusTarget.type === "after-next") {
        if (state.finished) {
          const summaryHeading = host.querySelector(".pt-summary-title");
          if (summaryHeading) summaryHeading.focus({ preventScroll: true });
        } else {
          const firstOpt = host.querySelector(".pt-arena-opt");
          if (firstOpt) firstOpt.focus({ preventScroll: true });
        }
      }
    }

    startNewRound(null, false);
  }

  /* ==========================================================================
     Scroll-Spy de la Sub-bar (.sub-bar-tab.is-current)
     ========================================================================== */
  function initSubBarScrollSpy() {
    const tabs = Array.prototype.slice.call(
      document.querySelectorAll(".sub-bar-nav a.sub-bar-tab[href^='#']")
    );
    if (!tabs.length) return;

    const pairs = tabs
      .map(function (tab) {
        const id = tab.getAttribute("href").slice(1);
        const section = document.getElementById(id);
        return section ? { tab: tab, section: section, id: id } : null;
      })
      .filter(Boolean);

    if (!pairs.length) return;

    function setCurrent(activeId) {
      pairs.forEach(function (item) {
        const isOn = item.id === activeId;
        item.tab.classList.toggle("is-current", isOn);
        if (isOn) {
          item.tab.setAttribute("aria-current", "location");
        } else {
          item.tab.removeAttribute("aria-current");
        }
      });
    }

    pairs.forEach(function (item) {
      item.tab.addEventListener("click", function () {
        setCurrent(item.id);
      });
    });

    if (typeof IntersectionObserver !== "function") return;

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting && entry.target && entry.target.id) {
            setCurrent(entry.target.id);
          }
        });
      },
      {
        rootMargin: "-22% 0px -62% 0px",
        threshold: 0
      }
    );

    pairs.forEach(function (item) {
      observer.observe(item.section);
    });
  }

  /* ==========================================================================
     Arranque principal
     ========================================================================== */
  async function boot() {
    initIntroFlip();
    initSubBarScrollSpy();

    try {
      const db = await loadDatabase();
      const labController = initBatchimLab(db);
      initAtlas(db, labController ? labController.selectParticle : null);
      initContrastAndTraps(db);
      initArena(db);
    } catch (_err) {
      const msg =
        "No pudimos cargar los datos del laboratorio de partículas. Comprueba que ../data/particulas-db.json o ../data/particulas-db.js estén disponibles y recarga la página.";
      [
        "pt-atlas-app",
        "pt-lab-app",
        "pt-contrast-app",
        "pt-arena-app"
      ].forEach(function (id) {
        renderErrorBox(document.getElementById(id), msg);
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
