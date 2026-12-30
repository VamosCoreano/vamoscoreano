/* ==========================================================================
   js/trazos-engine.js — Visor interactivo del orden de trazos en hangul
   - 100% Pure DOM API (innerHTML / outerHTML / insertAdjacentHTML / eval = 0)
   - 100% Stateless (cero localStorage / sessionStorage)
   - Carga dual: fetch("../data/hangul-strokes.json") + fallback window.HANGUL_STROKES_DB
   - Descomposición Unicode (19 × 21 × 28 + 51 jamo sueltos) + 6 estructuras + RAF
   ========================================================================== */
(function () {
  "use strict";

  const DB_URL = "../data/hangul-strokes.json";
  const SVG_NS = "http://www.w3.org/2000/svg";

  const CHO = [
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ",
    "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"
  ];
  const JUNG = [
    "ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ",
    "ㅙ", "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ"
  ];
  const JONG = [
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ",
    "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ",
    "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"
  ];

  const VERTICAL_JUNG_IDX = new Set([0, 1, 2, 3, 4, 5, 6, 7, 20]);
  const HORIZONTAL_JUNG_IDX = new Set([8, 12, 13, 17, 18]);
  const MIXED_JUNG_IDX = new Set([9, 10, 11, 14, 15, 16, 19]);

  const STRUCTURE_BOXES = Object.freeze({
    S0_JAMO: { jamo: [6, 6, 94, 94] },
    S1_CV_V: { cho: [6, 12, 50, 88], jung: [50, 8, 94, 92] },
    S2_CV_H: { cho: [18, 6, 82, 48], jung: [10, 48, 90, 94] },
    S3_CV_M: { cho: [10, 8, 54, 46], jung_h: [6, 46, 56, 92], jung_v: [56, 8, 94, 92] },
    S4_CVC_V: { cho: [6, 6, 50, 56], jung: [50, 5, 94, 58], jong: [14, 58, 86, 95] },
    S5_CVC_H: { cho: [20, 5, 80, 35], jung: [10, 35, 90, 64], jong: [18, 64, 82, 95] },
    S6_CVC_M: { cho: [10, 6, 54, 34], jung_h: [8, 34, 56, 62], jung_v: [56, 6, 92, 62], jong: [14, 63, 86, 95] }
  });

  const STROKE_WIDTH = "4.5";
  const SVG_TOKEN_RE = /[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?/g;
  const VALID_HANGUL_RE = /^[\uAC00-\uD7A3\u3131-\u3163]{1,10}$/;
  const INVALID_CHAR_RE = /[^\uAC00-\uD7A3\u3131-\u3163]/;

  /* ---------- Funciones puras expuestas en window.TrazosViewer ---------- */
  function classifyVowel(jungIdxOrChar) {
    let idx = -1;
    if (typeof jungIdxOrChar === "number" && Number.isInteger(jungIdxOrChar)) {
      idx = jungIdxOrChar;
    } else if (typeof jungIdxOrChar === "string") {
      idx = JUNG.indexOf(jungIdxOrChar);
    }
    if (VERTICAL_JUNG_IDX.has(idx)) return "V";
    if (HORIZONTAL_JUNG_IDX.has(idx)) return "H";
    if (MIXED_JUNG_IDX.has(idx)) return "M";
    return null;
  }

  function decomposeChar(ch) {
    if (typeof ch !== "string" || ch.length === 0) return null;
    const normalized = ch.normalize("NFC");
    if (normalized.length !== 1) return null;
    const cp = normalized.charCodeAt(0);

    if (cp >= 0xac00 && cp <= 0xd7a3) {
      const offset = cp - 0xac00;
      const choIdx = Math.floor(offset / 588);
      const jungIdx = Math.floor((offset % 588) / 28);
      const jongIdx = offset % 28;
      return {
        kind: "syllable",
        char: normalized,
        cho: CHO[choIdx],
        jung: JUNG[jungIdx],
        jong: JONG[jongIdx] || null,
        jungIdx: jungIdx,
        hasBatchim: jongIdx !== 0
      };
    }

    if (cp >= 0x3131 && cp <= 0x3163) {
      return {
        kind: "jamo",
        char: normalized,
        jamo: normalized
      };
    }

    return null;
  }

  function getStructureId(input) {
    const info = typeof input === "string" ? decomposeChar(input) : input;
    if (!info) return null;
    if (info.kind === "jamo") return "S0_JAMO";
    if (info.kind !== "syllable") return null;

    const vClass = classifyVowel(info.jungIdx);
    if (!vClass) return null;

    if (!info.hasBatchim) {
      if (vClass === "V") return "S1_CV_V";
      if (vClass === "H") return "S2_CV_H";
      return "S3_CV_M";
    }
    if (vClass === "V") return "S4_CVC_V";
    if (vClass === "H") return "S5_CVC_H";
    return "S6_CVC_M";
  }

  function validateHangulInput(raw) {
    const nfc = String(raw ?? "").normalize("NFC");
    if (nfc.length === 0) {
      return {
        ok: false,
        reason: "empty",
        message: "Escribe o pega entre 1 y 10 caracteres en hangul."
      };
    }
    if (INVALID_CHAR_RE.test(nfc)) {
      return {
        ok: false,
        reason: "invalid_chars",
        message: "Usa solo caracteres en hangul, sin espacios, números ni letras latinas."
      };
    }
    const chars = Array.from(nfc);
    if (chars.length > 10 || !VALID_HANGUL_RE.test(nfc)) {
      return {
        ok: false,
        reason: "too_long",
        message: "Máximo 10 caracteres en hangul por consulta."
      };
    }
    return {
      ok: true,
      value: nfc,
      chars: chars
    };
  }

  window.TrazosViewer = Object.freeze({
    decomposeChar: decomposeChar,
    validateHangulInput: validateHangulInput,
    classifyVowel: classifyVowel,
    getStructureId: getStructureId
  });

  /* ---------- Utilidades DOM y Geometría SVG ---------- */
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => {
        node.setAttribute(k, String(attrs[k]));
      });
    }
    return node;
  }

  function prefersReducedMotion() {
    return Boolean(
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  function clamp(min, max, val) {
    return Math.max(min, Math.min(max, val));
  }

  function formatNum(n) {
    return Number(n).toFixed(2);
  }

  function transformSvgPathD(d, tx, ty, sx, sy) {
    const tokens = String(d || "").match(SVG_TOKEN_RE) || [];
    const out = [];
    let i = 0;
    let cmd = "";

    while (i < tokens.length) {
      const tk = tokens[i];
      if (/^[A-Za-z]$/.test(tk)) {
        cmd = tk;
        i += 1;
        if (cmd === "Z" || cmd === "z") {
          out.push("Z");
          continue;
        }
      }

      if (!cmd || cmd === cmd.toLowerCase()) {
        throw new Error("Comando SVG no admitido: " + cmd);
      }

      if (cmd === "M" || cmd === "L" || cmd === "T") {
        const x = tx + sx * parseFloat(tokens[i]);
        const y = ty + sy * parseFloat(tokens[i + 1]);
        out.push(cmd + " " + formatNum(x) + " " + formatNum(y));
        i += 2;
        if (cmd === "M") cmd = "L";
      } else if (cmd === "H") {
        const x = tx + sx * parseFloat(tokens[i]);
        out.push("H " + formatNum(x));
        i += 1;
      } else if (cmd === "V") {
        const y = ty + sy * parseFloat(tokens[i]);
        out.push("V " + formatNum(y));
        i += 1;
      } else if (cmd === "Q" || cmd === "S") {
        const c1x = tx + sx * parseFloat(tokens[i]);
        const c1y = ty + sy * parseFloat(tokens[i + 1]);
        const x = tx + sx * parseFloat(tokens[i + 2]);
        const y = ty + sy * parseFloat(tokens[i + 3]);
        out.push(
          cmd + " " + formatNum(c1x) + " " + formatNum(c1y) +
          " " + formatNum(x) + " " + formatNum(y)
        );
        i += 4;
      } else if (cmd === "C") {
        const c1x = tx + sx * parseFloat(tokens[i]);
        const c1y = ty + sy * parseFloat(tokens[i + 1]);
        const c2x = tx + sx * parseFloat(tokens[i + 2]);
        const c2y = ty + sy * parseFloat(tokens[i + 3]);
        const x = tx + sx * parseFloat(tokens[i + 4]);
        const y = ty + sy * parseFloat(tokens[i + 5]);
        out.push(
          "C " + formatNum(c1x) + " " + formatNum(c1y) +
          " " + formatNum(c2x) + " " + formatNum(c2y) +
          " " + formatNum(x) + " " + formatNum(y)
        );
        i += 6;
      } else if (cmd === "A") {
        const rx = sx * parseFloat(tokens[i]);
        const ry = sy * parseFloat(tokens[i + 1]);
        const xRot = parseFloat(tokens[i + 2]);
        const largeArc = Math.trunc(parseFloat(tokens[i + 3]));
        const sweep = Math.trunc(parseFloat(tokens[i + 4]));
        const x = tx + sx * parseFloat(tokens[i + 5]);
        const y = ty + sy * parseFloat(tokens[i + 6]);
        const rotStr = Math.abs(xRot) < 1e-9 ? "0" : String(xRot);
        out.push(
          "A " + formatNum(rx) + " " + formatNum(ry) + " " + rotStr +
          " " + largeArc + " " + sweep + " " + formatNum(x) + " " + formatNum(y)
        );
        i += 7;
      } else {
        throw new Error("Comando SVG desconocido: " + cmd);
      }
    }

    return out.join(" ");
  }

  function sortStrokes(list) {
    return (Array.isArray(list) ? list.slice() : []).sort(
      (a, b) => Number(a.order || 0) - Number(b.order || 0)
    );
  }

  function selectConsonantStrokes(entry, variantKey) {
    if (!entry) return [];
    const variants = entry.variants;
    if (variants && variantKey && Array.isArray(variants[variantKey]) && variants[variantKey].length) {
      return sortStrokes(variants[variantKey]);
    }
    return sortStrokes(entry.strokes);
  }

  function buildRoleZones(db, decomposed, structureId) {
    const boxes = STRUCTURE_BOXES[structureId];
    if (!boxes) return [];

    if (decomposed.kind === "jamo") {
      const entry = db.jamo[decomposed.jamo];
      if (!entry) return [];
      return [
        {
          role: "jamo",
          bbox: boxes.jamo,
          strokes: sortStrokes(entry.strokes)
        }
      ];
    }

    const zones = [];
    const choEntry = db.jamo[decomposed.cho];
    if (choEntry) {
      let variantKey = "onset_vertical";
      if (structureId === "S2_CV_H" || structureId === "S5_CVC_H") {
        variantKey = "onset_horizontal";
      } else if (structureId === "S3_CV_M" || structureId === "S6_CVC_M") {
        variantKey = "onset_mixed";
      }
      zones.push({
        role: "cho",
        bbox: boxes.cho,
        strokes: selectConsonantStrokes(choEntry, variantKey)
      });
    }

    const jungEntry = db.jamo[decomposed.jung];
    if (jungEntry) {
      if (structureId === "S3_CV_M" || structureId === "S6_CVC_M") {
        if (Array.isArray(jungEntry.mixedComponents) && jungEntry.mixedComponents.length === 2) {
          const hEntry = db.jamo[jungEntry.mixedComponents[0]];
          const vEntry = db.jamo[jungEntry.mixedComponents[1]];
          if (hEntry) {
            zones.push({
              role: "jung_h",
              bbox: boxes.jung_h,
              strokes: sortStrokes(hEntry.strokes)
            });
          }
          if (vEntry) {
            zones.push({
              role: "jung_v",
              bbox: boxes.jung_v,
              strokes: sortStrokes(vEntry.strokes)
            });
          }
        } else {
          const allJung = sortStrokes(jungEntry.strokes);
          const hStrokes = allJung.filter((s) => s.partRole === "h");
          const vStrokes = allJung.filter((s) => s.partRole === "v");
          if (hStrokes.length || vStrokes.length) {
            if (hStrokes.length) {
              zones.push({ role: "jung_h", bbox: boxes.jung_h, strokes: hStrokes });
            }
            if (vStrokes.length) {
              zones.push({ role: "jung_v", bbox: boxes.jung_v, strokes: vStrokes });
            }
          } else {
            zones.push({ role: "jung", bbox: boxes.jung_h, strokes: allJung });
          }
        }
      } else {
        zones.push({
          role: "jung",
          bbox: boxes.jung,
          strokes: sortStrokes(jungEntry.strokes)
        });
      }
    }

    if (decomposed.hasBatchim && decomposed.jong) {
      const jongEntry = db.jamo[decomposed.jong];
      if (jongEntry) {
        zones.push({
          role: "jong",
          bbox: boxes.jong,
          strokes: selectConsonantStrokes(jongEntry, "coda")
        });
      }
    }

    return zones;
  }

  function placeBadgesWithCollisionAvoidance(strokeItems, allStarts) {
    const placedBadges = [];

    function isClear(bx, by) {
      for (let i = 0; i < placedBadges.length; i++) {
        if (Math.hypot(bx - placedBadges[i].x, by - placedBadges[i].y) < 8.4) {
          return false;
        }
      }
      for (let i = 0; i < allStarts.length; i++) {
        if (Math.hypot(bx - allStarts[i].x, by - allStarts[i].y) < 6.5) {
          return false;
        }
      }
      return true;
    }

    const radii = [7.8, 9.6, 11.4, 13.2, 15.0];
    const angleOffsets = [0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180];

    return strokeItems.map((item) => {
      const gsx = item.gsx;
      const gsy = item.gsy;
      const distS = Math.hypot(item.dx, item.dy);
      let ux = -Math.SQRT1_2;
      let uy = -Math.SQRT1_2;
      if (distS > 1e-6) {
        ux = item.dx / distS;
        uy = item.dy / distS;
      }

      const baseAngle = Math.atan2(uy, ux);
      const targetDist = Math.max(7.2, distS);
      let candX = clamp(5, 95, gsx + ux * targetDist);
      let candY = clamp(5, 95, gsy + uy * targetDist);

      if (!isClear(candX, candY)) {
        let chosen = null;
        let bestFallback = null;

        for (let rIdx = 0; rIdx < radii.length && !chosen; rIdx++) {
          const radius = radii[rIdx];
          for (let aIdx = 0; aIdx < angleOffsets.length; aIdx++) {
            const ang = baseAngle + (angleOffsets[aIdx] * Math.PI) / 180;
            const cx = clamp(5, 95, gsx + Math.cos(ang) * radius);
            const cy = clamp(5, 95, gsy + Math.sin(ang) * radius);
            if (isClear(cx, cy)) {
              chosen = { x: cx, y: cy };
              break;
            }
            let minB = 99;
            for (let b = 0; b < placedBadges.length; b++) {
              const dB = Math.hypot(cx - placedBadges[b].x, cy - placedBadges[b].y);
              if (dB < minB) minB = dB;
            }
            let minS = 99;
            for (let s = 0; s < allStarts.length; s++) {
              const dS = Math.hypot(cx - allStarts[s].x, cy - allStarts[s].y);
              if (dS < minS) minS = dS;
            }
            const score = Math.min(minB, minS);
            if (!bestFallback || score > bestFallback.score) {
              bestFallback = { score: score, x: cx, y: cy };
            }
          }
        }

        if (chosen) {
          candX = chosen.x;
          candY = chosen.y;
        } else if (bestFallback) {
          candX = bestFallback.x;
          candY = bestFallback.y;
        }
      }

      placedBadges.push({ x: candX, y: candY });
      return {
        order: item.order,
        gsx: gsx,
        gsy: gsy,
        bx: candX,
        by: candY
      };
    });
  }

  function buildCharSvg(db, ch, charIndex) {
    const decomposed = decomposeChar(ch);
    const structureId = getStructureId(decomposed);
    const zones = buildRoleZones(db, decomposed, structureId);

    const svg = svgEl("svg", {
      class: "tz-svg",
      viewBox: "0 0 100 100",
      "data-structure": structureId,
      "data-char": ch,
      role: "img",
      "aria-label": "Orden de trazos para " + ch
    });

    const gridGroup = svgEl("g", { class: "tz-grid", "aria-hidden": "true" });
    gridGroup.append(
      svgEl("line", { class: "tz-grid-line", x1: "50", y1: "4", x2: "50", y2: "96" }),
      svgEl("line", { class: "tz-grid-line", x1: "4", y1: "50", x2: "96", y2: "50" })
    );
    svg.appendChild(gridGroup);

    const guideGroup = svgEl("g", { class: "tz-guides", "aria-hidden": "true" });
    const animRoot = svgEl("g", { class: "tz-strokes" });
    const markersGroup = svgEl("g", { class: "tz-markers", "aria-hidden": "true" });

    const allStarts = [];
    const strokeItems = [];
    const charStrokes = [];
    let orderCounter = 1;

    zones.forEach((zone) => {
      const [x0, y0, x1, y1] = zone.bbox;
      const tx = x0;
      const ty = y0;
      const sx = (x1 - x0) / 100;
      const sy = (y1 - y0) / 100;

      const roleGroup = svgEl("g", {
        "data-role": zone.role,
        "data-bbox": zone.bbox.join(",")
      });

      zone.strokes.forEach((st) => {
        const order = orderCounter++;
        const dTransformed = transformSvgPathD(st.d, tx, ty, sx, sy);

        const guidePath = svgEl("path", {
          class: "tz-guide-path",
          d: dTransformed
        });
        guideGroup.appendChild(guidePath);

        const animPath = svgEl("path", {
          class: "tz-stroke-anim",
          d: dTransformed,
          "stroke-width": STROKE_WIDTH,
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
          fill: "none",
          "data-stroke-order": order
        });
        roleGroup.appendChild(animPath);

        const ls = Array.isArray(st.start) ? st.start : [50, 50];
        const le = Array.isArray(st.end) ? st.end : ls;
        const lb = Array.isArray(st.badge) ? st.badge : ls;

        const gsx = tx + sx * Number(ls[0]);
        const gsy = ty + sy * Number(ls[1]);
        const gex = tx + sx * Number(le[0]);
        const gey = ty + sy * Number(le[1]);

        allStarts.push({ x: gsx, y: gsy });
        strokeItems.push({
          order: order,
          gsx: gsx,
          gsy: gsy,
          dx: sx * (Number(lb[0]) - Number(ls[0])),
          dy: sy * (Number(lb[1]) - Number(ls[1]))
        });

        charStrokes.push({
          charIndex: charIndex,
          char: ch,
          order: order,
          role: zone.role,
          pathEl: animPath,
          fallbackLen: Math.max(8, Math.hypot(gex - gsx, gey - gsy)),
          length: 0
        });
      });

      animRoot.appendChild(roleGroup);
    });

    const placedMarkers = placeBadgesWithCollisionAvoidance(strokeItems, allStarts);
    placedMarkers.forEach((m) => {
      markersGroup.append(
        svgEl("circle", {
          class: "tz-start-dot",
          cx: formatNum(m.gsx),
          cy: formatNum(m.gsy),
          r: "1.6"
        }),
        svgEl("circle", {
          class: "tz-badge-circle",
          cx: formatNum(m.bx),
          cy: formatNum(m.by),
          r: "3.8"
        })
      );
      const txt = svgEl("text", {
        class: "tz-badge-text",
        x: formatNum(m.bx),
        y: formatNum(m.by)
      });
      txt.textContent = String(m.order);
      markersGroup.appendChild(txt);
    });

    svg.append(guideGroup, animRoot, markersGroup);

    return {
      svg: svg,
      decomposed: decomposed,
      structureId: structureId,
      strokes: charStrokes
    };
  }

  /* ---------- Carga dual (fetch + fallback window.HANGUL_STROKES_DB) ---------- */
  async function loadStrokesDatabase() {
    try {
      const res = await fetch(DB_URL, { cache: "no-cache" });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const json = await res.json();
      if (json && json.jamo) return json;
    } catch (err) {
      if (window.HANGUL_STROKES_DB && window.HANGUL_STROKES_DB.jamo) {
        return window.HANGUL_STROKES_DB;
      }
      throw err;
    }
    if (window.HANGUL_STROKES_DB && window.HANGUL_STROKES_DB.jamo) {
      return window.HANGUL_STROKES_DB;
    }
    throw new Error("Base de datos de trazos no disponible.");
  }

  /* ---------- Controlador principal de la página ---------- */
  function initTrazosApp(db) {
    const form = document.getElementById("tz-form");
    const input = document.getElementById("tz-input");
    const submitBtn = document.getElementById("tz-submit-btn");
    const errorEl = document.getElementById("tz-error");
    const presetsWrap = document.getElementById("tz-presets");
    const playBtn = document.getElementById("tz-play-btn");
    const restartBtn = document.getElementById("tz-restart-btn");
    const prevBtn = document.getElementById("tz-prev-btn");
    const nextBtn = document.getElementById("tz-next-btn");
    const numbersBtn = document.getElementById("tz-numbers-btn");
    const colorsBtn = document.getElementById("tz-colors-btn");
    const legendEl = document.getElementById("tz-legend");
    const statusEl = document.getElementById("tz-status");
    const stageEl = document.getElementById("tz-stage");
    const speedBtns = Array.from(document.querySelectorAll(".tz-speed-group .tz-chip-btn"));
    const presetBtns = Array.from(document.querySelectorAll(".tz-preset-btn"));

    if (!form || !input || !stageEl) return;

    const state = {
      word: "한국어",
      charsData: [],
      allStrokes: [],
      activeScope: "word", // "word" o índice numérico de carácter
      speed: 1,
      showNumbers: true,
      roleColors: false,
      playState: "idle", // "idle" | "playing" | "paused" | "completed"
      stepIndex: 0, // número de trazos completados en la cola activa
      activeStrokeElapsed: 0,
      pauseGapRemaining: 0,
      rafId: null,
      lastTickTime: 0
    };

    function getActiveQueue() {
      if (state.activeScope === "word") {
        return state.allStrokes;
      }
      const card = state.charsData[state.activeScope];
      return card ? card.strokes : state.allStrokes;
    }

    function stopRaf() {
      if (state.rafId !== null) {
        cancelAnimationFrame(state.rafId);
        state.rafId = null;
      }
    }

    function setStrokeCompleted(st) {
      st.pathEl.style.strokeDashoffset = "0";
      st.pathEl.style.strokeOpacity = "1";
    }

    function setStrokeUnstarted(st) {
      st.pathEl.style.strokeDashoffset = String(st.length);
      st.pathEl.style.strokeOpacity = "0";
    }

    function setStrokeProgress(st, progress) {
      const clamped = clamp(0, 1, progress);
      if (clamped <= 0) {
        setStrokeUnstarted(st);
        return;
      }
      const eased = 1 - Math.pow(1 - clamped, 3);
      st.pathEl.style.strokeDashoffset = String(Math.max(0, st.length * (1 - eased)));
      st.pathEl.style.strokeOpacity = "1";
    }

    function syncVisualScope() {
      const queue = getActiveQueue();
      const queueSet = new Set(queue);

      state.allStrokes.forEach((st) => {
        if (!queueSet.has(st)) {
          setStrokeCompleted(st);
        }
      });

      queue.forEach((st, idx) => {
        if (idx < state.stepIndex) {
          setStrokeCompleted(st);
        } else {
          setStrokeUnstarted(st);
        }
      });

      state.charsData.forEach((card, idx) => {
        const isActive = state.activeScope === idx;
        card.btnEl.classList.toggle("is-active", isActive);
      });
    }

    function updateControlsUI() {
      const queue = getActiveQueue();
      const total = queue.length;

      if (playBtn) {
        if (state.playState === "playing") {
          playBtn.textContent = "Pausa";
        } else if (state.playState === "paused") {
          playBtn.textContent = "Continúa";
        } else if (state.playState === "completed") {
          playBtn.textContent = "Repite";
        } else {
          playBtn.textContent = "Reproduce";
        }
      }

      if (prevBtn) prevBtn.disabled = state.stepIndex <= 0 || total === 0;
      if (nextBtn) nextBtn.disabled = state.stepIndex >= total || total === 0;
      if (restartBtn) restartBtn.disabled = total === 0;

      speedBtns.forEach((btn) => {
        const val = Number(btn.getAttribute("data-speed"));
        btn.setAttribute("aria-checked", String(val === state.speed));
      });

      if (numbersBtn) {
        numbersBtn.setAttribute("aria-pressed", String(state.showNumbers));
      }
      if (colorsBtn) {
        colorsBtn.setAttribute("aria-pressed", String(state.roleColors));
      }
      if (legendEl) {
        legendEl.hidden = !state.roleColors;
      }

      stageEl.classList.toggle("is-hide-badges", !state.showNumbers);
      stageEl.classList.toggle("is-role-colors", state.roleColors);

      presetBtns.forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.getAttribute("data-word") === state.word));
      });

      if (statusEl) {
        if (!total) {
          statusEl.textContent = "Sin trazos disponibles para mostrar.";
        } else if (state.activeScope !== "word") {
          const card = state.charsData[state.activeScope];
          const ch = card ? card.char : "";
          if (state.playState === "completed") {
            statusEl.textContent = "Carácter «" + ch + "» completado (" + total + " trazos). Pulsa Reinicia para ver toda la palabra.";
          } else {
            const shownStep = Math.min(total, state.stepIndex + (state.playState === "playing" ? 1 : 0));
            statusEl.textContent = "Carácter «" + ch + "»: trazo " + shownStep + " de " + total + ".";
          }
        } else if (state.playState === "completed") {
          statusEl.textContent = "Animación completada: " + state.charsData.length + (state.charsData.length === 1 ? " carácter, " : " caracteres, ") + total + " trazos. Toca un bloque para repetirlo.";
        } else if (state.playState === "paused") {
          statusEl.textContent = "En pausa en el trazo " + state.stepIndex + " de " + total + ".";
        } else if (state.playState === "playing") {
          const current = queue[state.stepIndex];
          const label = current ? " (" + current.char + ")" : "";
          statusEl.textContent = "Reproduciendo trazo " + (state.stepIndex + 1) + " de " + total + label + ".";
        } else {
          statusEl.textContent = "Listo: " + state.charsData.length + (state.charsData.length === 1 ? " carácter, " : " caracteres, ") + total + " trazos.";
        }
      }
    }

    function showError(message) {
      if (errorEl) {
        errorEl.textContent = message;
        errorEl.hidden = false;
      }
      input.classList.add("is-invalid");
      input.setAttribute("aria-invalid", "true");
    }

    function clearError() {
      if (errorEl) {
        errorEl.textContent = "";
        errorEl.hidden = true;
      }
      input.classList.remove("is-invalid");
      input.removeAttribute("aria-invalid");
    }

    function computeStrokeDurationMs(st) {
      const baseMs = clamp(240, 850, (st.length / 110) * 1000);
      return baseMs / state.speed;
    }

    function computeGapMs(prevStroke, nextStroke) {
      const baseGap = prevStroke && nextStroke && prevStroke.charIndex !== nextStroke.charIndex ? 200 : 100;
      return baseGap / state.speed;
    }

    function completeAllImmediate() {
      stopRaf();
      const queue = getActiveQueue();
      state.activeStrokeElapsed = 0;
      state.pauseGapRemaining = 0;
      state.stepIndex = queue.length;
      state.playState = "completed";
      syncVisualScope();
      updateControlsUI();
    }

    function rafStep(now) {
      if (state.playState !== "playing") return;
      const queue = getActiveQueue();
      if (state.stepIndex >= queue.length) {
        completeAllImmediate();
        return;
      }

      const dt = Math.min(80, Math.max(0, now - state.lastTickTime));
      state.lastTickTime = now;

      if (state.pauseGapRemaining > 0) {
        state.pauseGapRemaining -= dt;
        if (state.pauseGapRemaining <= 0) {
          state.pauseGapRemaining = 0;
          updateControlsUI();
        }
        state.rafId = requestAnimationFrame(rafStep);
        return;
      }

      const currentStroke = queue[state.stepIndex];
      const durMs = computeStrokeDurationMs(currentStroke);
      state.activeStrokeElapsed += dt;
      const progress = durMs > 0 ? state.activeStrokeElapsed / durMs : 1;

      if (progress >= 1) {
        setStrokeCompleted(currentStroke);
        const prevStroke = currentStroke;
        state.stepIndex += 1;
        state.activeStrokeElapsed = 0;

        if (state.stepIndex >= queue.length) {
          state.playState = "completed";
          state.rafId = null;
          updateControlsUI();
          return;
        }

        state.pauseGapRemaining = computeGapMs(prevStroke, queue[state.stepIndex]);
        updateControlsUI();
      } else {
        setStrokeProgress(currentStroke, progress);
      }

      state.rafId = requestAnimationFrame(rafStep);
    }

    function startPlayback() {
      const queue = getActiveQueue();
      if (!queue.length) return;

      if (prefersReducedMotion()) {
        completeAllImmediate();
        return;
      }

      if (state.stepIndex >= queue.length || state.playState === "completed") {
        state.stepIndex = 0;
        state.activeStrokeElapsed = 0;
        state.pauseGapRemaining = 0;
        syncVisualScope();
      }

      state.playState = "playing";
      state.lastTickTime = performance.now();
      updateControlsUI();
      stopRaf();
      state.rafId = requestAnimationFrame(rafStep);
    }

    function pausePlayback() {
      if (state.playState !== "playing") return;
      stopRaf();
      state.playState = "paused";
      updateControlsUI();
    }

    function stepBackward() {
      stopRaf();
      const queue = getActiveQueue();
      if (!queue.length) return;

      state.activeStrokeElapsed = 0;
      state.pauseGapRemaining = 0;
      state.stepIndex = Math.max(0, state.stepIndex - 1);
      state.playState = state.stepIndex === 0 ? "idle" : "paused";
      syncVisualScope();
      updateControlsUI();
    }

    function stepForward() {
      stopRaf();
      const queue = getActiveQueue();
      if (!queue.length) return;

      state.activeStrokeElapsed = 0;
      state.pauseGapRemaining = 0;
      state.stepIndex = Math.min(queue.length, state.stepIndex + 1);
      state.playState = state.stepIndex >= queue.length ? "completed" : "paused";
      syncVisualScope();
      updateControlsUI();
    }

    function describeParts(decomposed) {
      if (!decomposed) return "";
      if (decomposed.kind === "jamo") return "Letra suelta";
      const list = [decomposed.cho, decomposed.jung];
      if (decomposed.jong) list.push(decomposed.jong);
      return list.join(" + ");
    }

    function renderWord(word, autoStart) {
      stopRaf();
      state.word = word;
      state.activeScope = "word";
      state.charsData = [];
      state.allStrokes = [];
      state.stepIndex = 0;
      state.activeStrokeElapsed = 0;
      state.pauseGapRemaining = 0;
      state.playState = "idle";

      const chars = Array.from(word);
      stageEl.classList.toggle("is-single", chars.length === 1);

      const frag = document.createDocumentFragment();
      let missingChar = null;

      chars.forEach((ch, idx) => {
        const built = buildCharSvg(db, ch, idx);
        if (!built.strokes.length) {
          missingChar = ch;
        }

        const btn = el("button", "tz-char-btn");
        btn.type = "button";
        const strokeLabel = built.strokes.length === 1 ? "1 trazo" : built.strokes.length + " trazos";
        btn.setAttribute(
          "aria-label",
          "Reproduce el carácter " + ch + ", " + strokeLabel
        );

        const meta = el("div", "tz-char-meta");
        const glyph = el("span", "tz-char-glyph", ch);
        glyph.lang = "ko";
        const count = el("span", "tz-char-count", strokeLabel);
        const parts = el("span", "tz-char-parts", describeParts(built.decomposed));
        if (built.decomposed && built.decomposed.kind === "syllable") {
          parts.lang = "ko";
        }
        meta.append(glyph, count, parts);

        btn.append(built.svg, meta);
        btn.addEventListener("click", () => {
          stopRaf();
          state.activeScope = idx;
          state.stepIndex = 0;
          state.activeStrokeElapsed = 0;
          state.pauseGapRemaining = 0;
          syncVisualScope();
          if (prefersReducedMotion()) {
            completeAllImmediate();
          } else {
            startPlayback();
          }
        });

        frag.appendChild(btn);
        state.charsData.push({
          char: ch,
          btnEl: btn,
          svgEl: built.svg,
          strokes: built.strokes
        });
        built.strokes.forEach((st) => state.allStrokes.push(st));
      });

      stageEl.replaceChildren(frag);

      if (missingChar) {
        showError("No encontramos los trazos de «" + missingChar + "» en el conjunto actual.");
      }

      /* Medición de longitud real tras insertar los SVG en el DOM */
      state.allStrokes.forEach((st) => {
        let len = 0;
        try {
          if (typeof st.pathEl.getTotalLength === "function") {
            len = st.pathEl.getTotalLength();
          }
        } catch (e) {
          len = 0;
        }
        st.length = len > 0 && Number.isFinite(len) ? len : st.fallbackLen;
        st.pathEl.style.strokeDasharray = String(st.length);
      });

      syncVisualScope();

      if (prefersReducedMotion()) {
        completeAllImmediate();
      } else if (autoStart) {
        startPlayback();
      } else {
        updateControlsUI();
      }
    }

    function submitCurrentInput() {
      const check = validateHangulInput(input.value);
      if (!check.ok) {
        showError(check.message);
        input.focus({ preventScroll: true });
        return;
      }
      clearError();
      input.value = check.value;
      renderWord(check.value, true);
    }

    /* Eventos de validación y controles */
    input.addEventListener("input", () => {
      const nfc = input.value.normalize("NFC");
      if (nfc.length === 0) {
        clearError();
        return;
      }
      const check = validateHangulInput(nfc);
      if (!check.ok) {
        showError(check.message);
      } else {
        clearError();
      }
    });

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      submitCurrentInput();
    });

    if (submitBtn) {
      submitBtn.addEventListener("click", () => {
        submitCurrentInput();
      });
    }

    if (presetsWrap) {
      presetsWrap.addEventListener("click", (e) => {
        const btn = e.target.closest(".tz-preset-btn");
        if (!btn) return;
        const word = btn.getAttribute("data-word");
        if (!word) return;
        clearError();
        input.value = word;
        renderWord(word, true);
      });
    }

    if (playBtn) {
      playBtn.addEventListener("click", () => {
        if (state.playState === "playing") {
          pausePlayback();
        } else {
          startPlayback();
        }
      });
    }

    if (restartBtn) {
      restartBtn.addEventListener("click", () => {
        stopRaf();
        state.activeScope = "word";
        state.stepIndex = 0;
        state.activeStrokeElapsed = 0;
        state.pauseGapRemaining = 0;
        syncVisualScope();
        if (prefersReducedMotion()) {
          completeAllImmediate();
        } else {
          startPlayback();
        }
      });
    }

    if (prevBtn) {
      prevBtn.addEventListener("click", stepBackward);
    }

    if (nextBtn) {
      nextBtn.addEventListener("click", stepForward);
    }

    speedBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextSpeed = Number(btn.getAttribute("data-speed"));
        if (!Number.isFinite(nextSpeed) || nextSpeed <= 0) return;
        if (nextSpeed !== state.speed) {
          const ratio = state.speed / nextSpeed;
          state.activeStrokeElapsed *= ratio;
          state.pauseGapRemaining *= ratio;
          state.speed = nextSpeed;
        }
        updateControlsUI();
      });
    });

    if (numbersBtn) {
      numbersBtn.addEventListener("click", () => {
        state.showNumbers = !state.showNumbers;
        updateControlsUI();
      });
    }

    if (colorsBtn) {
      colorsBtn.addEventListener("click", () => {
        state.roleColors = !state.roleColors;
        updateControlsUI();
      });
    }

    /* Render inicial con la palabra predeterminada */
    renderWord("한국어", !prefersReducedMotion());
  }

  async function bootstrap() {
    const stageEl = document.getElementById("tz-stage");
    const statusEl = document.getElementById("tz-status");
    try {
      const db = await loadStrokesDatabase();
      initTrazosApp(db);
    } catch (err) {
      if (statusEl) {
        statusEl.textContent = "No pudimos cargar los datos de trazos en este momento.";
      }
      if (stageEl) {
        const box = el("div", "tz-loading-box is-error");
        box.setAttribute("role", "alert");
        box.textContent = "No pudimos cargar el conjunto de trazos del Hangul. Recarga la página o verifica los archivos locales.";
        stageEl.replaceChildren(box);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrap);
  } else {
    bootstrap();
  }
})();
