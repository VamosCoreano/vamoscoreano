/* ==========================================================================
   js/hangul-engine.js — Vamos Coreano Hangul 3-Part Series 공통 엔진
   - 단일 DB(../data/hangul-db.json v2.1) 기반, <body data-hangul-part="1|2|3"> 분기
   - 100% Stateless (계정/localStorage 없음) · 순수 DOM API (innerHTML 0건)
   - 유니코드 실시간 음절 조합 (정적 조합표 없음) · 언어학 다축 메타데이터 준수
   ========================================================================== */
(function () {
  "use strict";

  const DB_URL = "../data/hangul-db.json";
  const SVG_NS = "http://www.w3.org/2000/svg";
  const PALATAL_VOWELS = new Set(["ㅣ", "ㅑ", "ㅕ", "ㅛ", "ㅠ", "ㅒ", "ㅖ", "ㅟ"]);

  const AIR_LABELS = ["Sin aire", "Suave", "Fuerte"];
  const TENSION_LABELS = ["", "Relajada", "Media", "Tensa"];
  const LARYNGEAL_META = {
    lenis: { label: "Suave · 평음", mod: "" },
    fortis: { label: "Tensa · 경음", mod: " is-fortis" },
    aspirated: { label: "Con aire · 격음", mod: " is-aspirated" }
  };
  const VOWEL_MERGER_GROUPS = [
    { members: ["ㅐ", "ㅔ"], label: "Hoy suenan prácticamente igual («e»):" },
    { members: ["ㅒ", "ㅖ"], label: "Hoy suenan prácticamente igual («ie»):" },
    { members: ["ㅙ", "ㅚ", "ㅞ"], label: "Las 3 suenan prácticamente igual («ue»):" }
  ];

  /* ---------- DOM & 유틸 헬퍼 (XSS-safe, zero innerHTML) ---------- */
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgIcon(paths, size = 16) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("width", String(size));
    svg.setAttribute("height", String(size));
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2.2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    paths.forEach((d) => {
      const path = document.createElementNS(SVG_NS, "path");
      path.setAttribute("d", d);
      svg.appendChild(path);
    });
    return svg;
  }

  function appendMixedKo(parent, text) {
    const str = String(text ?? "");
    const parts = str.split(/([\uAC00-\uD7A3\u3131-\u3163]+)/);
    parts.forEach((part) => {
      if (!part) return;
      if (/[\uAC00-\uD7A3\u3131-\u3163]/.test(part)) {
        const span = document.createElement("span");
        span.lang = "ko";
        span.textContent = part;
        parent.appendChild(span);
      } else {
        parent.appendChild(document.createTextNode(part));
      }
    });
    return parent;
  }

  function mixedEl(tag, className, text) {
    const node = el(tag, className);
    return appendMixedKo(node, text);
  }

  function composeSyllable(choIdx, jungIdx, jongIdx = 0) {
    return String.fromCharCode(0xac00 + (choIdx * 21 + jungIdx) * 28 + jongIdx);
  }

  function decomposeSyllable(ch) {
    if (!ch) return null;
    const code = ch.charCodeAt(0) - 0xac00;
    if (code < 0 || code > 11171) return null;
    return {
      choIdx: Math.floor(code / 588),
      jungIdx: Math.floor((code % 588) / 28),
      jongIdx: code % 28
    };
  }

  function shuffleArray(list) {
    const arr = list.slice();
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }

  function prefersReducedMotion() {
    return Boolean(
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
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

  function bindTablist(tablistEl, panelEl) {
    if (!tablistEl) return { sync: () => {} };
    const panelId = panelEl ? panelEl.id : "";
    if (panelEl && !panelEl.getAttribute("role")) {
      panelEl.setAttribute("role", "tabpanel");
    }

    function getTabs() {
      return Array.from(tablistEl.querySelectorAll('[role="tab"]'));
    }

    function sync() {
      const tabs = getTabs();
      let activeTab = null;
      tabs.forEach((tab, idx) => {
        if (!tab.id && panelId) {
          tab.id = `${panelId}-tab-${idx}`;
        }
        if (panelId) {
          tab.setAttribute("aria-controls", panelId);
        }
        const selected = tab.getAttribute("aria-selected") === "true";
        tab.tabIndex = selected ? 0 : -1;
        if (selected) activeTab = tab;
      });
      if (!activeTab && tabs.length) {
        tabs[0].tabIndex = 0;
        activeTab = tabs[0];
      }
      if (panelEl && activeTab && activeTab.id) {
        panelEl.setAttribute("aria-labelledby", activeTab.id);
      }
    }

    tablistEl.addEventListener("keydown", (e) => {
      const tabs = getTabs();
      if (!tabs.length) return;
      const activeIdx = tabs.indexOf(document.activeElement);
      const selectedIdx = tabs.findIndex(
        (t) => t.getAttribute("aria-selected") === "true"
      );
      const baseIdx = activeIdx >= 0 ? activeIdx : (selectedIdx >= 0 ? selectedIdx : 0);
      let nextIdx = -1;

      if (e.key === "ArrowRight") {
        nextIdx = (baseIdx + 1) % tabs.length;
      } else if (e.key === "ArrowLeft") {
        nextIdx = (baseIdx - 1 + tabs.length) % tabs.length;
      } else if (e.key === "Home") {
        nextIdx = 0;
      } else if (e.key === "End") {
        nextIdx = tabs.length - 1;
      }

      if (nextIdx !== -1) {
        e.preventDefault();
        const targetTab = tabs[nextIdx];
        targetTab.click();
        sync();
        targetTab.focus({ preventScroll: true });
      }
    });

    return { sync };
  }

  function buildSectionHeader(kicker, title, desc, rightNode) {
    const head = el("div", "hg-sec-head");
    const left = el("div");
    left.append(
      el("span", "hg-sec-kicker", kicker),
      el("h2", "hg-sec-title", title)
    );
    if (desc) left.appendChild(el("p", "hg-sec-desc", desc));
    head.appendChild(left);
    if (rightNode) head.appendChild(rightNode);
    return head;
  }

  function renderLoadError(container, message) {
    if (!container) return;
    container.textContent = "";
    const box = el("div", "hg-status-box is-error");
    box.setAttribute("role", "alert");
    box.textContent = message;
    container.appendChild(box);
  }

  /* 공용 공기량·긴장도 게이지 (공명음 null 가드 엄수) */
  function buildAirTensionMeters(item) {
    if (!item || item.air === null || item.tension === null) return null;

    const meters = el("div", "hg-meters");

    const airBox = el("div", "hg-meter");
    const airHead = el("div", "hg-meter-head");
    airHead.append(
      el("span", "", "Aire"),
      el("span", "hg-meter-val", AIR_LABELS[item.air] || "")
    );
    const airBars = el("div", "hg-meter-bars is-two");
    airBars.setAttribute("aria-hidden", "true");
    for (let i = 1; i <= 2; i++) {
      airBars.appendChild(el("span", "hg-meter-seg" + (i <= item.air ? " is-on" : "")));
    }
    airBox.append(airHead, airBars);

    const tenBox = el("div", "hg-meter");
    const tenHead = el("div", "hg-meter-head");
    tenHead.append(
      el("span", "", "Tensión"),
      el("span", "hg-meter-val", TENSION_LABELS[item.tension] || "")
    );
    const tenBars = el("div", "hg-meter-bars");
    tenBars.setAttribute("aria-hidden", "true");
    for (let i = 1; i <= 3; i++) {
      tenBars.appendChild(
        el("span", "hg-meter-seg" + (i <= item.tension ? " is-on-tension" : ""))
      );
    }
    tenBox.append(tenHead, tenBars);

    meters.append(airBox, tenBox);
    return meters;
  }

  /* 공용 5문제 초미니 체크 위젯 (Part 1 · 2 · 3 공용, 런타임 셔플) */
  function buildMiniCheckSection(checkSec, cfg) {
    if (!checkSec || !cfg.questions || !cfg.questions.length) return;
    checkSec.textContent = "";

    checkSec.appendChild(
      buildSectionHeader(cfg.kicker, cfg.title, cfg.desc)
    );

    const card = el("div", "hg-quiz-card");
    checkSec.appendChild(card);

    const qs = cfg.questions;
    let qIdx = 0;
    let score = 0;
    let answered = false;

    function renderQuestion(shouldFocus = false) {
      card.textContent = "";
      answered = false;

      if (qIdx >= qs.length) {
        renderSummary(shouldFocus);
        return;
      }

      const q = qs[qIdx];
      const top = el("div", "hg-quiz-top");
      top.append(
        el("span", "", `Pregunta ${qIdx + 1} de ${qs.length}`),
        el("span", "", `Aciertos: ${score}`)
      );

      const track = el("div", "hg-quiz-track");
      const fill = el("div", "hg-quiz-fill");
      fill.style.width = `${(qIdx / qs.length) * 100}%`;
      track.appendChild(fill);

      const prompt = mixedEl("p", "hg-quiz-prompt", q.promptEs);
      const target = el("div", "hg-quiz-target", q.promptKr);
      target.lang = "ko";

      const optsGrid = el("div", "hg-quiz-options");
      const shuffledOptions = shuffleArray(q.options);
      const optBtns = [];

      const fbWrap = el("div", "hg-quiz-feedback");
      fbWrap.hidden = true;
      fbWrap.setAttribute("aria-live", "polite");

      shuffledOptions.forEach((optText) => {
        const btn = mixedEl("button", "hg-quiz-opt", optText);
        btn.type = "button";
        btn.addEventListener("click", () => {
          if (answered) return;
          answered = true;
          const isCorrect = optText === q.answer;
          if (isCorrect) score += 1;

          optBtns.forEach((b) => {
            b.disabled = true;
            if (b.textContent === q.answer) {
              b.classList.add("is-correct");
            } else if (b === btn && !isCorrect) {
              b.classList.add("is-wrong");
            } else {
              b.classList.add("is-dim");
            }
          });

          fbWrap.textContent = "";
          fbWrap.className = "hg-quiz-feedback " + (isCorrect ? "is-ok" : "is-err");
          const copy = el("div", "hg-quiz-fb-copy");
          copy.append(
            mixedEl("span", "hg-quiz-fb-verdict", isCorrect ? "¡Correcto!" : `Respuesta: ${q.answer}`),
            mixedEl("p", "hg-quiz-fb-explain", q.explainEs)
          );
          const nextBtn = el(
            "button",
            "hg-quiz-next",
            qIdx + 1 < qs.length ? "Continúa" : "Mira tu resultado"
          );
          nextBtn.type = "button";
          nextBtn.addEventListener("click", () => {
            qIdx += 1;
            renderQuestion(true);
          });
          fbWrap.append(copy, nextBtn);
          fbWrap.hidden = false;
          fill.style.width = `${((qIdx + 1) / qs.length) * 100}%`;
          nextBtn.focus({ preventScroll: true });
        });
        optBtns.push(btn);
        optsGrid.appendChild(btn);
      });

      card.append(top, track, prompt, target, optsGrid, fbWrap);
      if (shouldFocus && optBtns.length) {
        optBtns[0].focus({ preventScroll: true });
      }
    }

    function renderSummary(shouldFocus = false) {
      const box = el("div", "hg-quiz-summary");
      const track = el("div", "hg-quiz-track");
      const fill = el("div", "hg-quiz-fill");
      fill.style.width = "100%";
      track.appendChild(fill);

      const msg =
        score === qs.length
          ? cfg.winMsg
          : score >= 3
            ? cfg.midMsg
            : cfg.lowMsg;

      const sub = score === qs.length ? cfg.winSub : cfg.retrySub;

      const actions = el("div", "hg-summary-actions");
      const retryBtn = el("button", "hg-random-btn", "Repite la verificación");
      retryBtn.type = "button";
      retryBtn.addEventListener("click", () => {
        qIdx = 0;
        score = 0;
        renderQuestion(true);
      });
      actions.appendChild(retryBtn);

      box.append(
        track,
        el("p", "hg-summary-score", `${score} / ${qs.length}`),
        el("h3", "hg-summary-title", msg),
        el("p", "hg-summary-sub", sub),
        actions
      );
      card.appendChild(box);
      if (shouldFocus) {
        retryBtn.focus({ preventScroll: true });
      }
    }

    renderQuestion(false);
  }

  /* ==========================================================================
     PART 1 — 기본 모음 10 · 기본 자음 14 · 실시간 CV 조합기 · 5문제 미니 체크
     ========================================================================== */
  function renderPart1(db) {
    const learnSec = document.getElementById("hg-learn");
    const labSec = document.getElementById("hg-lab");
    const checkSec = document.getElementById("hg-check");
    if (!learnSec || !labSec || !checkSec) return;

    const vowelsP1 = db.vowels.filter((v) => v.part === 1);
    const consonantsP1 = db.consonants.filter((c) => c.part === 1);
    const wordsP1 = db.practiceWords.part1 || [];
    const checksP1 = db.miniChecks.part1 || [];

    const vowelByChar = new Map(vowelsP1.map((v) => [v.char, v]));
    const consonantByChar = new Map(consonantsP1.map((c) => [c.char, c]));
    const vowelByJung = new Map(vowelsP1.map((v) => [v.jungIdx, v]));
    const consonantByCho = new Map(consonantsP1.map((c) => [c.choIdx, c]));

    /* 단어 매칭 사전 (practiceWords.part1 + 자모 대표 단어 중복 제거) */
    const wordCatalog = [];
    const seenKr = new Set();
    wordsP1.forEach((w) => {
      if (!seenKr.has(w.kr)) {
        seenKr.add(w.kr);
        wordCatalog.push({ kr: w.kr, es: w.es });
      }
    });
    [...vowelsP1, ...consonantsP1].forEach((item) => {
      if (item.sample && !seenKr.has(item.sample.kr)) {
        seenKr.add(item.sample.kr);
        wordCatalog.push({ kr: item.sample.kr, es: item.sample.es });
      }
    });

    /* 공유 상태: 탐색기 & 조합기 연동 */
    const state = {
      activeTab: "vowels", // 기본: 모음 10부터 시작
      selectedVowel: vowelsP1[0], // ㅏ
      selectedConsonant: consonantsP1[0], // ㄱ
      labConsonant: consonantByChar.get("ㄱ") || consonantsP1[0],
      labVowel: vowelByChar.get("ㅏ") || vowelsP1[0],
      activeWordKr: null
    };

    /* ----------------------------------------------------------------------
       [SECTION 2] #hg-learn — 기본 자모음 24자 탐색기
       ---------------------------------------------------------------------- */
    let renderExplorerUI = () => {};
    let updateLabUI = () => {};

    function sendToCombiner(choChar, jungChar) {
      if (choChar && consonantByChar.has(choChar)) {
        state.labConsonant = consonantByChar.get(choChar);
      }
      if (jungChar && vowelByChar.has(jungChar)) {
        state.labVowel = vowelByChar.get(jungChar);
      }
      state.activeWordKr = null;
      updateLabUI();
      labSec.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
    }

    function sendLetterSampleToLab(kind, item) {
      const sampleFirst = item.sample ? decomposeSyllable(item.sample.kr[0]) : null;
      if (
        sampleFirst &&
        sampleFirst.jongIdx === 0 &&
        consonantByCho.has(sampleFirst.choIdx) &&
        vowelByJung.has(sampleFirst.jungIdx)
      ) {
        sendToCombiner(
          consonantByCho.get(sampleFirst.choIdx).char,
          vowelByJung.get(sampleFirst.jungIdx).char
        );
        return;
      }
      if (kind === "vowels") {
        sendToCombiner("ㅇ", item.char);
      } else {
        sendToCombiner(item.char, "ㅏ");
      }
    }

    function buildLearnSection() {
      learnSec.textContent = "";

      const tabBar = el("div", "hg-tabs");
      tabBar.setAttribute("role", "tablist");
      tabBar.setAttribute("aria-label", "Categoría de letras básicas");

      const tabVowels = el("button", "hg-tab");
      tabVowels.id = "hg-p1-tab-vowels";
      tabVowels.type = "button";
      tabVowels.setAttribute("role", "tab");
      tabVowels.append("Vocales básicas", el("span", "hg-tab-count", String(vowelsP1.length)));

      const tabCons = el("button", "hg-tab");
      tabCons.id = "hg-p1-tab-consonants";
      tabCons.type = "button";
      tabCons.setAttribute("role", "tab");
      tabCons.append("Consonantes básicas", el("span", "hg-tab-count", String(consonantsP1.length)));

      tabBar.append(tabVowels, tabCons);

      const explorer = el("div", "hg-explorer");
      const leftCol = el("div", "hg-learn-left");

      const learnHead = el("div", "hg-learn-head");
      learnHead.append(
        el("span", "hg-sec-kicker", "01 · Las 24 letras básicas"),
        el("h2", "hg-sec-title", "Empecemos por lo fácil: 10 vocales y 14 consonantes"),
        el(
          "p",
          "hg-sec-desc",
          "No intentes memorizarlo todo de golpe. Toca cada letra con calma y compárala con sonidos que ya usas cada día en español."
        )
      );

      const gridPanel = el("div", "hg-grid-panel");
      gridPanel.id = "hg-p1-learn-panel";
      const learnTablist = bindTablist(tabBar, gridPanel);
      leftCol.append(learnHead, tabBar, gridPanel);

      const inspector = el("article", "hg-inspector");
      inspector.setAttribute("aria-live", "polite");
      explorer.append(leftCol, inspector);
      learnSec.appendChild(explorer);

      function renderTileGroup(title, hint, items, isVowel) {
        const block = el("div");
        const label = el("p", "hg-group-label");
        label.append(el("span", "", title));
        if (hint) label.append(el("span", "hg-group-hint", hint));
        block.appendChild(label);

        const grid = el("div", "hg-char-grid");
        items.forEach((item) => {
          const isSelected = isVowel
            ? state.selectedVowel.char === item.char
            : state.selectedConsonant.char === item.char;
          const btn = el("button", "hg-char-tile" + (isVowel ? " is-vowel" : ""));
          btn.type = "button";
          btn.dataset.focusKey = "p1-tile-" + item.char;
          btn.setAttribute("aria-pressed", String(isSelected));
          btn.setAttribute("aria-label", `${item.char}: ${item.esApprox}`);

          const glyph = el("span", "hg-tile-glyph", item.char);
          glyph.lang = "ko";
          const shortApprox =
            !isVowel && item.onset && item.onset.is_silent
              ? "muda"
              : item.esApprox.split("(")[0].split("/")[0].trim();
          const approx = el("span", "hg-tile-approx", shortApprox);

          btn.append(glyph, approx);
          btn.addEventListener("click", () => {
            if (isVowel) state.selectedVowel = item;
            else state.selectedConsonant = item;
            renderExplorerUI("p1-tile-" + item.char);
          });
          grid.appendChild(btn);
        });
        block.appendChild(grid);
        return block;
      }

      function renderInspector() {
        inspector.textContent = "";
        const isVowel = state.activeTab === "vowels";
        const item = isVowel ? state.selectedVowel : state.selectedConsonant;

        /* 상단: 큰 글자 + IPA/이름 + 스페인어 근사음 */
        const head = el("div", "hg-insp-head");
        const glyphBox = el("div", "hg-insp-glyph-box" + (isVowel ? " is-vowel" : ""), item.char);
        glyphBox.lang = "ko";

        const meta = el("div", "hg-insp-meta");
        const subline = el("div", "hg-insp-subline");

        if (isVowel) {
          const layoutText =
            item.layout === "vertical"
              ? "Vocal vertical (derecha)"
              : "Vocal horizontal (debajo)";
          const ipaSpan = el("span", "hg-insp-ipa is-vowel", `[${item.ipa}]`);
          subline.append(el("span", "", layoutText), el("span", "", "·"), ipaSpan);
        } else {
          const nameSpan = el("span", "", item.nameKr);
          nameSpan.lang = "ko";
          const ipaText = item.onset.is_silent
            ? "Muda al inicio"
            : `[${item.onset.ipa}]`;
          const ipaSpan = el("span", "hg-insp-ipa", ipaText);
          subline.append(nameSpan, el("span", "", "·"), ipaSpan);
        }

        const approxTitle = el("h3", "hg-insp-approx", item.esApprox);
        meta.append(subline, approxTitle);
        head.append(glyphBox, meta);
        inspector.appendChild(head);

        /* 스페인어 직관 힌트 & 조음 팁 */
        inspector.appendChild(el("p", "hg-insp-hint", item.esHint));
        inspector.appendChild(el("p", "hg-insp-tip", item.tipEs));

        /* 자음 전용: 공기량·긴장도 게이지 (공명음 null 가드 엄수!) */
        if (!isVowel) {
          const meters = buildAirTensionMeters(item);
          if (meters) inspector.appendChild(meters);
        }

        /* 자음 전용: 어두 vs 모음 사이 발음 변화 */
        if (!isVowel && item.initialVsMedial) {
          const posGrid = el("div", "hg-pos-grid");
          const boxInit = el("div", "hg-pos-box");
          boxInit.append(
            el("span", "hg-pos-label", "Al inicio"),
            el("p", "hg-pos-text", item.initialVsMedial.initial)
          );
          const boxMed = el("div", "hg-pos-box");
          boxMed.append(
            el("span", "hg-pos-label", "Entre vocales"),
            el("p", "hg-pos-text", item.initialVsMedial.betweenVowels)
          );
          posGrid.append(boxInit, boxMed);
          inspector.appendChild(posGrid);
        }

        /* 획순 가이드 */
        const strokeRow = el("div", "hg-info-row");
        const strokeWord = item.strokes === 1 ? "trazo" : "trazos";
        strokeRow.append(
          el("strong", "", `Escritura (${item.strokes} ${strokeWord}): `),
          document.createTextNode(item.strokeGuideEs)
        );
        inspector.appendChild(strokeRow);

        /* 주의 함정 (trapEs) */
        if (item.trapEs) {
          const trap = el("div", "hg-trap-box");
          trap.append(el("span", "hg-trap-label", "¡Ojo!"), document.createTextNode(item.trapEs));
          inspector.appendChild(trap);
        }

        /* 혼동 자모 빠른 비교 점프 */
        if (item.confusableWith && item.confusableWith.length) {
          const row = el("div", "hg-confuse-row");
          row.appendChild(el("span", "", "Compara con:"));
          item.confusableWith.forEach((other) => {
            const inP1Vowel = vowelByChar.has(other);
            const inP1Cons = consonantByChar.has(other);
            if (inP1Vowel || inP1Cons) {
              const btn = el("button", "hg-confuse-btn", other);
              btn.type = "button";
              btn.lang = "ko";
              btn.setAttribute("aria-label", `Compara con ${other}`);
              btn.addEventListener("click", () => {
                if (inP1Vowel) {
                  state.activeTab = "vowels";
                  state.selectedVowel = vowelByChar.get(other);
                } else {
                  state.activeTab = "consonants";
                  state.selectedConsonant = consonantByChar.get(other);
                }
                renderExplorerUI("p1-tile-" + other);
              });
              row.appendChild(btn);
            } else {
              const tag = el("span", "hg-confuse-tag");
              const kr = el("span", "", other);
              kr.lang = "ko";
              tag.append(kr, document.createTextNode(" (Parte 2)"));
              row.appendChild(tag);
            }
          });
          inspector.appendChild(row);
        }

        /* 하단: 대표 단어 + 조합기 바로 보내기 */
        const foot = el("div", "hg-insp-foot");
        const sampleWrap = el("div", "hg-sample-word");
        const sampleKr = el("span", "hg-sample-kr", item.sample.kr);
        sampleKr.lang = "ko";
        sampleWrap.append(sampleKr, el("span", "hg-sample-es", `· ${item.sample.es}`));

        const tryBtn = el("button", "hg-try-link");
        tryBtn.type = "button";
        tryBtn.append(
          el("span", "", "Combina esta letra"),
          svgIcon(["M12 5v14", "M5 12l7 7 7-7"], 15)
        );
        tryBtn.addEventListener("click", () => sendLetterSampleToLab(state.activeTab, item));

        foot.append(sampleWrap, tryBtn);
        inspector.appendChild(foot);
      }

      renderExplorerUI = (focusKey) => {
        const isVowels = state.activeTab === "vowels";
        tabVowels.setAttribute("aria-selected", String(isVowels));
        tabCons.setAttribute("aria-selected", String(!isVowels));
        learnTablist.sync();

        gridPanel.textContent = "";
        if (isVowels) {
          const verticalVowels = vowelsP1.filter((v) => v.layout === "vertical");
          const horizontalVowels = vowelsP1.filter((v) => v.layout === "horizontal");
          gridPanel.append(
            renderTileGroup("Vocales verticales (5)", "A la derecha de C", verticalVowels, true),
            renderTileGroup("Vocales horizontales (5)", "Debajo de C", horizontalVowels, true)
          );
        } else {
          gridPanel.append(
            renderTileGroup("Consonantes básicas (14)", "Orden oficial del Hangul", consonantsP1, false)
          );
        }

        renderInspector();
        restoreFocusByKey(learnSec, focusKey);
      };

      tabVowels.addEventListener("click", () => {
        if (state.activeTab === "vowels") return;
        state.activeTab = "vowels";
        renderExplorerUI();
      });

      tabCons.addEventListener("click", () => {
        if (state.activeTab === "consonants") return;
        state.activeTab = "consonants";
        renderExplorerUI();
      });

      renderExplorerUI();
    }

    /* ----------------------------------------------------------------------
       [SECTION 3] #hg-lab — 실시간 CV 블록 조합기 + 실전 CV 단어 해독
       ---------------------------------------------------------------------- */
    function buildLabSection() {
      labSec.textContent = "";

      labSec.appendChild(
        buildSectionHeader(
          "02 · Tu primer bloque (CV)",
          "Ahora júntalas: así nace una sílaba en coreano",
          "Elige una consonante y una vocal abajo. Verás cómo encajan solas en un bloque, como si fueran piezas de Lego."
        )
      );

      const labGrid = el("div", "hg-lab-grid");

      /* 좌측: 자음 14 + 모음 10 키패드 */
      const controls = el("div", "hg-lab-controls");

      const cBlock = el("div");
      const cHead = el("div", "hg-picker-head");
      cHead.append(
        el("h3", "hg-picker-title", "1. Elige una consonante (C)"),
        el("span", "hg-picker-sub", "14 básicas")
      );
      const cGrid = el("div", "hg-key-grid");
      const cButtons = new Map();
      consonantsP1.forEach((c) => {
        const btn = el("button", "hg-key");
        btn.type = "button";
        btn.setAttribute("aria-label", `Consonante ${c.char}`);
        const g = el("span", "", c.char);
        g.lang = "ko";
        btn.appendChild(g);
        if (c.onset.is_silent) {
          btn.appendChild(el("span", "hg-key-sub", "muda"));
        }
        btn.addEventListener("click", () => {
          state.labConsonant = c;
          state.activeWordKr = null;
          updateLabUI();
        });
        cButtons.set(c.char, btn);
        cGrid.appendChild(btn);
      });
      cBlock.append(cHead, cGrid);

      const vBlock = el("div");
      const vHead = el("div", "hg-picker-head");
      vHead.append(
        el("h3", "hg-picker-title is-vowel", "2. Elige una vocal (V)"),
        el("span", "hg-picker-sub", "→ derecha · ↓ debajo")
      );
      const vGrid = el("div", "hg-key-grid is-vowels");
      const vButtons = new Map();
      const orderedVowels = [
        ...vowelsP1.filter((v) => v.layout === "vertical"),
        ...vowelsP1.filter((v) => v.layout === "horizontal")
      ];
      orderedVowels.forEach((v) => {
        const btn = el("button", "hg-key is-vowel");
        btn.type = "button";
        btn.setAttribute("aria-label", `Vocal ${v.char}`);
        const g = el("span", "", v.char);
        g.lang = "ko";
        const dir = el("span", "hg-key-sub", v.layout === "vertical" ? "→" : "↓");
        btn.append(g, dir);
        btn.addEventListener("click", () => {
          state.labVowel = v;
          state.activeWordKr = null;
          updateLabUI();
        });
        vButtons.set(v.char, btn);
        vGrid.appendChild(btn);
      });
      vBlock.append(vHead, vGrid);

      const toolbar = el("div", "hg-lab-toolbar");
      const randomBtn = el("button", "hg-random-btn");
      randomBtn.type = "button";
      randomBtn.append(
        svgIcon(["M16 3h5v5", "M4 20L21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"], 15),
        el("span", "", "Combina al azar")
      );
      randomBtn.addEventListener("click", () => {
        state.labConsonant = consonantsP1[Math.floor(Math.random() * consonantsP1.length)];
        state.labVowel = vowelsP1[Math.floor(Math.random() * vowelsP1.length)];
        state.activeWordKr = null;
        updateLabUI();
      });
      toolbar.append(randomBtn, el("span", "hg-picker-sub", "14 × 10 = 140 sílabas CV"));

      controls.append(cBlock, vBlock, toolbar);

      /* 우측: 2D 블록 조립 스테이지 */
      const stage = el("div", "hg-stage");
      stage.setAttribute("aria-live", "polite");

      const stageTop = el("div", "hg-stage-top");
      const layoutLabel = el("span", "hg-stage-layout-label");
      const formulaLabel = el("span", "hg-stage-formula");
      formulaLabel.lang = "ko";
      stageTop.append(layoutLabel, formulaLabel);

      const assembly = el("div", "hg-assembly");
      const blueprint = el("div", "hg-blueprint");
      const slotC = el("span", "hg-slot hg-slot-c");
      slotC.lang = "ko";
      const slotV = el("span", "hg-slot hg-slot-v");
      slotV.lang = "ko";
      blueprint.append(slotC, slotV);

      const eqIcon = svgIcon(["M5 12h14", "M13 6l6 6-6 6"], 22);
      eqIcon.setAttribute("class", "hg-arrow-eq");

      const resultGlyph = el("span", "hg-result-glyph");
      resultGlyph.lang = "ko";
      assembly.append(blueprint, eqIcon, resultGlyph);

      const readout = el("div", "hg-stage-readout");
      const soundRow = el("div", "hg-stage-sound");
      const approxEl = el("span", "hg-stage-approx");
      const ipaEl = el("span", "hg-stage-ipa");
      soundRow.append(approxEl, ipaEl);
      const ruleEl = el("p", "hg-stage-rule");
      const alertEl = el("p", "hg-stage-alert");
      alertEl.hidden = true;
      readout.append(soundRow, ruleEl, alertEl);

      const matchesWrap = el("div", "hg-stage-matches");
      const matchesLabel = el("span", "hg-matches-label", "Aparece en palabras reales");
      const matchesList = el("div", "hg-matches-list");
      matchesWrap.append(matchesLabel, matchesList);

      stage.append(stageTop, assembly, readout, matchesWrap);
      labGrid.append(controls, stage);
      labSec.appendChild(labGrid);

      /* 하단: 실전 CV 단어 해독 보드 (practiceWords.part1 16개) */
      const wordsBlock = el("div", "hg-words-block");
      const wordsHead = el("div", "hg-words-head");
      wordsHead.append(
        el("h3", "hg-words-title", "Lee tus primeras palabras reales (CV)"),
        el("p", "hg-words-sub", "Toca cualquier palabra para cargar su primera sílaba en el combinador.")
      );
      const wordsGrid = el("div", "hg-words-grid");
      const wordButtons = new Map();

      wordsP1.forEach((w) => {
        const card = el("button", "hg-word-card");
        card.type = "button";
        const kr = el("span", "hg-word-kr", w.kr);
        kr.lang = "ko";
        const hint = el("span", "hg-word-hint", w.readingHint);
        hint.lang = "ko";
        const es = el("span", "hg-word-es", w.es);
        card.append(kr, hint, es);

        card.addEventListener("click", () => {
          const dec = decomposeSyllable(w.kr[0]);
          if (dec && consonantByCho.has(dec.choIdx) && vowelByJung.has(dec.jungIdx)) {
            state.labConsonant = consonantByCho.get(dec.choIdx);
            state.labVowel = vowelByJung.get(dec.jungIdx);
            state.activeWordKr = w.kr;
            updateLabUI();
          }
        });
        wordButtons.set(w.kr, card);
        wordsGrid.appendChild(card);
      });

      wordsBlock.append(wordsHead, wordsGrid);
      labSec.appendChild(wordsBlock);

      updateLabUI = () => {
        const c = state.labConsonant;
        const v = state.labVowel;
        const syllable = composeSyllable(c.choIdx, v.jungIdx, 0);
        const isVert = v.layout === "vertical";

        cButtons.forEach((btn, ch) => btn.setAttribute("aria-pressed", String(ch === c.char)));
        vButtons.forEach((btn, ch) => btn.setAttribute("aria-pressed", String(ch === v.char)));
        wordButtons.forEach((btn, kr) => btn.classList.toggle("is-active", kr === state.activeWordKr));

        layoutLabel.textContent = isVert
          ? "Bloque horizontal · izquierda + derecha"
          : "Bloque vertical · arriba + abajo";
        formulaLabel.textContent = `${c.char} + ${v.char}`;

        blueprint.className = "hg-blueprint " + (isVert ? "is-vertical" : "is-horizontal");
        slotC.textContent = c.char;
        slotV.textContent = v.char;
        resultGlyph.textContent = syllable;

        /* 언어학 메타데이터 기반 발음 합성 */
        const isSilent = Boolean(c.onset.is_silent);
        const isPalatalS = c.char === "ㅅ" && PALATAL_VOWELS.has(v.char);

        if (isSilent) {
          approxEl.textContent = v.esApprox;
          ipaEl.textContent = `[${v.ipa}]`;
        } else if (isPalatalS) {
          approxEl.textContent = `sh + ${v.esApprox}`;
          ipaEl.textContent = `[ɕ${v.ipa}]`;
        } else {
          const cleanC = c.esApprox.split("(")[0].trim();
          approxEl.textContent = `${cleanC} + ${v.esApprox}`;
          ipaEl.textContent = `[${c.onset.ipa}${v.ipa}]`;
        }

        ruleEl.textContent = isVert
          ? `La vocal ${v.char} es vertical, así que se coloca a la derecha de ${c.char}.`
          : `La vocal ${v.char} es horizontal, así que se coloca debajo de ${c.char}.`;

        if (isSilent) {
          alertEl.textContent = `ㅇ es muda al inicio de sílaba: ${syllable} suena únicamente como la vocal ${v.char}.`;
          alertEl.hidden = false;
        } else if (isPalatalS) {
          alertEl.textContent = `Palatalización: delante de ${v.char}, la ㅅ se suaviza hacia un sonido «sh» ligero.`;
          alertEl.hidden = false;
        } else {
          alertEl.hidden = true;
        }

        /* 현재 조합된 음절을 포함하는 실제 단어 검색 */
        const hits = wordCatalog.filter((w) => w.kr.includes(syllable)).slice(0, 4);
        matchesList.textContent = "";
        if (hits.length) {
          matchesLabel.textContent = `Palabras reales con «${syllable}»`;
          hits.forEach((h) => {
            const chip = el("span", "hg-match-chip");
            const kr = el("span", "hg-match-kr", h.kr);
            kr.lang = "ko";
            chip.append(kr, el("span", "hg-match-es", h.es));
            matchesList.appendChild(chip);
          });
        } else {
          matchesLabel.textContent = "Combinación válida en coreano";
          matchesList.appendChild(
            el(
              "span",
              "hg-picker-sub",
              "Todas las sílabas CV siguen exactamente esta misma regla de bloques."
            )
          );
        }
      };

      updateLabUI();
    }

    buildLearnSection();
    buildLabSection();
    buildMiniCheckSection(checkSec, {
      kicker: "03 · Prueba rápida",
      title: "A ver cuánto ya puedes leer",
      desc: "Solo 5 preguntas sin nota ni presión. Si fallas alguna, no pasa nada: repites y listo.",
      questions: checksP1,
      winMsg: "¡Dominas los 24 bloques básicos!",
      midMsg: "¡Muy buen avance con el Hangul!",
      lowMsg: "Buen primer intento: repasa el combinador y vuelve a probar.",
      winSub: "Ya lees sílabas CV reales en coreano sin depender del inglés. Da el siguiente paso con Hangul 2.",
      retrySub: "En coreano la práctica corta funciona mejor: repite esta ronda rápida en 30 segundos."
    });
  }

  /* ==========================================================================
     PART 2 — 자음 3중 대립 비교 · 복합 모음 11자 공식 · 19×21 확장 조합기 · 체크
     ========================================================================== */
  function renderPart2(db) {
    const learnSec = document.getElementById("hg-learn");
    const vowelsSec = document.getElementById("hg-vowels");
    const labSec = document.getElementById("hg-lab");
    const checkSec = document.getElementById("hg-check");
    if (!learnSec || !vowelsSec || !labSec || !checkSec) return;

    const allConsonants = db.consonants;
    const allVowels = db.vowels;
    const doubleConsonants = allConsonants.filter((c) => c.part === 2);
    const basicConsonants = allConsonants.filter((c) => c.part === 1);
    const compoundVowels = allVowels.filter((v) => v.part === 2);
    const basicVowels = allVowels.filter((v) => v.part === 1);
    const families = db.consonantFamilies || [];
    const wordsP2 = db.practiceWords.part2 || [];
    const checksP2 = db.miniChecks.part2 || [];

    const consByChar = new Map(allConsonants.map((c) => [c.char, c]));
    const vowelByChar = new Map(allVowels.map((v) => [v.char, v]));
    const consByCho = new Map(allConsonants.map((c) => [c.choIdx, c]));
    const vowelByJung = new Map(allVowels.map((v) => [v.jungIdx, v]));

    /* 단어 매칭 사전 (Part 2 우선 → Part 1 → 자모 대표 단어 → 최소대립쌍) */
    const wordCatalog = [];
    const seenKr = new Set();
    const pushWord = (kr, es) => {
      if (!kr || seenKr.has(kr)) return;
      seenKr.add(kr);
      wordCatalog.push({ kr, es });
    };
    wordsP2.forEach((w) => pushWord(w.kr, w.es));
    (db.practiceWords.part1 || []).forEach((w) => pushWord(w.kr, w.es));
    allConsonants.forEach((c) => c.sample && pushWord(c.sample.kr, c.sample.es));
    allVowels.forEach((v) => v.sample && pushWord(v.sample.kr, v.sample.es));
    families.forEach((f) => f.minimalPairs.forEach((mp) => pushWord(mp.kr, mp.es)));

    const state = {
      activeFamilyId: families[0] ? families[0].series_id : null,
      selectedVowel: compoundVowels[4] || compoundVowels[0], // ㅘ (공식·혼합블록 직관 최상)
      labConsonant: consByChar.get("ㄱ") || allConsonants[0],
      labVowel: vowelByChar.get("ㅘ") || compoundVowels[0],
      activeWordKr: null
    };

    let updateLabUI = () => {};

    function sendToCombiner(choChar, jungChar) {
      if (choChar && consByChar.has(choChar)) {
        state.labConsonant = consByChar.get(choChar);
      }
      if (jungChar && vowelByChar.has(jungChar)) {
        state.labVowel = vowelByChar.get(jungChar);
      }
      state.activeWordKr = null;
      updateLabUI();
      labSec.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
    }

    function sendItemToLab(kind, item) {
      if (item.sample) {
        for (const ch of item.sample.kr) {
          const dec = decomposeSyllable(ch);
          if (!dec || dec.jongIdx !== 0) continue;
          const dc = consByCho.get(dec.choIdx);
          const dv = vowelByJung.get(dec.jungIdx);
          if (kind === "consonant" && dc && dc.char === item.char && dv) {
            sendToCombiner(dc.char, dv.char);
            return;
          }
          if (kind === "vowel" && dv && dv.char === item.char && dc) {
            sendToCombiner(dc.char, dv.char);
            return;
          }
        }
      }
      if (kind === "vowel") sendToCombiner("ㅇ", item.char);
      else sendToCombiner(item.char, "ㅏ");
    }

    /* ----------------------------------------------------------------------
       [SECTION 01] #hg-learn — 자음 5계열(평음·경음·격음) 3중 대립 비교기
       ---------------------------------------------------------------------- */
    function buildConsonantCompareSection() {
      learnSec.textContent = "";

      learnSec.appendChild(
        buildSectionHeader(
          "01 · Consonantes cara a cara",
          "Compara suave, tensa y con aire en el mismo punto",
          "Toca una familia y observa cómo cambia el aire y la tensión usando exactamente la misma posición de la boca."
        )
      );

      const tabsWrap = el("div", "hg-family-tabs");
      tabsWrap.setAttribute("role", "tablist");
      tabsWrap.setAttribute("aria-label", "Familias de oposición consonántica");

      const familyPanel = el("div");
      familyPanel.id = "hg-p2-family-panel";
      const familyTablist = bindTablist(tabsWrap, familyPanel);

      const banner = el("div", "hg-family-banner");
      const bannerTitle = el("h3", "hg-family-banner-title");
      const bannerTip = el("p", "hg-family-banner-tip");
      banner.append(bannerTitle, bannerTip);

      const grid = el("div", "hg-compare-grid");
      grid.setAttribute("aria-live", "polite");
      familyPanel.append(banner, grid);

      const familyBtns = new Map();

      function renderFamily() {
        const fam = families.find((f) => f.series_id === state.activeFamilyId) || families[0];
        if (!fam) return;

        familyBtns.forEach((btn, sid) => {
          btn.setAttribute("aria-selected", String(sid === fam.series_id));
        });
        familyTablist.sync();

        bannerTitle.textContent = fam.labelEs;
        bannerTip.textContent = fam.contrastTipEs;

        grid.textContent = "";
        grid.className = "hg-compare-grid" + (fam.members.length === 2 ? " is-binary" : "");

        const mpByChar = new Map(fam.minimalPairs.map((m) => [m.char, m]));

        fam.members.forEach((ch) => {
          const c = consByChar.get(ch);
          if (!c) return;
          const lar = LARYNGEAL_META[c.laryngeal] || LARYNGEAL_META.lenis;

          const card = el("article", "hg-compare-card" + (c.laryngeal === "fortis" ? " is-fortis" : ""));

          const top = el("div", "hg-compare-top");
          top.appendChild(mixedEl("span", "hg-laryngeal-tag" + lar.mod, lar.label));
          const ipa = el("span", "hg-insp-ipa", `[${c.onset.ipa}]`);
          top.appendChild(ipa);

          const head = el("div", "hg-compare-head");
          const glyph = el("div", "hg-compare-glyph", c.char);
          glyph.lang = "ko";
          const headCopy = el("div");
          const nameEl = el("span", "hg-insp-subline", c.nameKr);
          nameEl.lang = "ko";
          headCopy.append(nameEl, el("h4", "hg-compare-approx", c.esApprox));
          head.append(glyph, headCopy);

          card.append(top, head, el("p", "hg-compare-hint", c.esHint));

          const meters = buildAirTensionMeters(c);
          if (meters) card.appendChild(meters);

          const mp = mpByChar.get(c.char);
          if (mp) {
            const mpBox = el("div", "hg-minimal-pair");
            mpBox.appendChild(el("span", "hg-mp-label", "Par mínimo"));
            const mpWord = el("span", "hg-mp-word");
            const kr = el("span", "hg-mp-kr", mp.kr);
            kr.lang = "ko";
            mpWord.append(kr, el("span", "hg-mp-es", mp.es));
            mpBox.appendChild(mpWord);
            card.appendChild(mpBox);
          }

          card.appendChild(el("p", "hg-compare-hint", c.tipEs));

          const strokeInfo = el("div", "hg-info-row");
          const sw = c.strokes === 1 ? "trazo" : "trazos";
          strokeInfo.append(
            el("strong", "", `Escritura (${c.strokes} ${sw}): `),
            document.createTextNode(c.strokeGuideEs)
          );
          card.appendChild(strokeInfo);

          if (c.trapEs) {
            const trap = el("div", "hg-trap-box");
            trap.append(el("span", "hg-trap-label", "¡Ojo!"), document.createTextNode(c.trapEs));
            card.appendChild(trap);
          }

          const foot = el("div", "hg-compare-foot");
          if (!c.coda.allowed) {
            foot.appendChild(el("span", "hg-coda-note", "Solo al inicio (sin batchim)"));
          } else {
            const sampleWrap = el("span", "hg-sample-word");
            const skr = el("span", "hg-sample-kr", c.sample.kr);
            skr.lang = "ko";
            sampleWrap.append(skr, el("span", "hg-sample-es", c.sample.es));
            foot.appendChild(sampleWrap);
          }

          const tryBtn = el("button", "hg-try-link");
          tryBtn.type = "button";
          tryBtn.append(
            mixedEl("span", "", `Combina ${c.char}`),
            svgIcon(["M12 5v14", "M5 12l7 7 7-7"], 14)
          );
          tryBtn.addEventListener("click", () => sendItemToLab("consonant", c));
          foot.appendChild(tryBtn);

          card.appendChild(foot);
          grid.appendChild(card);
        });
      }

      families.forEach((fam) => {
        const btn = el("button", "hg-family-tab");
        btn.id = "hg-p2-fam-tab-" + fam.series_id;
        btn.type = "button";
        btn.setAttribute("role", "tab");
        const chars = el("span", "", fam.members.join(" · "));
        chars.lang = "ko";
        const sub = el("span", "hg-family-tab-sub", fam.members.length === 2 ? "par" : "trío");
        btn.append(chars, sub);
        btn.addEventListener("click", () => {
          if (state.activeFamilyId === fam.series_id) return;
          state.activeFamilyId = fam.series_id;
          renderFamily();
        });
        familyBtns.set(fam.series_id, btn);
        tabsWrap.appendChild(btn);
      });

      learnSec.append(tabsWrap, familyPanel);
      renderFamily();
    }

    /* ----------------------------------------------------------------------
       [SECTION 02] #hg-vowels — 복합 모음 11자 공식 분해 탐색기
       ---------------------------------------------------------------------- */
    function buildCompoundVowelsSection() {
      vowelsSec.textContent = "";

      vowelsSec.appendChild(
        buildSectionHeader(
          "02 · Las 11 vocales compuestas",
          "Aprende su fórmula: dos vocales básicas en un solo golpe",
          "Ninguna sale de la nada. Toca cada vocal para ver su suma visual, su sonido real hoy y cuáles suenan igual."
        )
      );

      const explorer = el("div", "hg-explorer");
      const gridPanel = el("div", "hg-grid-panel");
      const inspector = el("article", "hg-inspector");
      inspector.setAttribute("aria-live", "polite");
      explorer.append(gridPanel, inspector);
      vowelsSec.appendChild(explorer);

      const vertComp = compoundVowels.filter((v) => v.layout === "vertical");
      const mixComp = compoundVowels.filter((v) => v.layout === "mixed");

      function renderTileGroup(title, hint, items) {
        const block = el("div");
        const label = el("p", "hg-group-label");
        label.append(el("span", "", title), el("span", "hg-group-hint", hint));
        block.appendChild(label);

        const grid = el("div", "hg-char-grid");
        items.forEach((v) => {
          const btn = el("button", "hg-char-tile is-vowel");
          btn.type = "button";
          btn.dataset.focusKey = "p2-vowel-" + v.char;
          btn.setAttribute("aria-pressed", String(state.selectedVowel.char === v.char));
          btn.setAttribute("aria-label", `Vocal compuesta ${v.char}: ${v.esApprox}`);

          const glyph = el("span", "hg-tile-glyph", v.char);
          glyph.lang = "ko";
          const formulaStr = v.formula ? `${v.formula[0]}+${v.formula[1]}` : "";
          const fSpan = el("span", "hg-tile-formula", formulaStr);
          fSpan.lang = "ko";
          const approx = el("span", "hg-tile-approx", v.esApprox.split("(")[0].trim());

          btn.append(glyph, fSpan, approx);
          btn.addEventListener("click", () => {
            state.selectedVowel = v;
            renderCompoundUI("p2-vowel-" + v.char);
          });
          grid.appendChild(btn);
        });
        block.appendChild(grid);
        return block;
      }

      function renderInspector() {
        inspector.textContent = "";
        const v = state.selectedVowel;

        const head = el("div", "hg-insp-head");
        const glyphBox = el("div", "hg-insp-glyph-box is-vowel", v.char);
        glyphBox.lang = "ko";

        const meta = el("div", "hg-insp-meta");
        const subline = el("div", "hg-insp-subline");
        const layoutLabel =
          v.layout === "mixed"
            ? "Vocal mixta (envuelve a C)"
            : "Vocal vertical (a la derecha de C)";
        subline.append(
          el("span", "", layoutLabel),
          el("span", "", "·"),
          el("span", "hg-insp-ipa is-vowel", `[${v.ipa}]`)
        );
        meta.append(subline, el("h3", "hg-insp-approx", v.esApprox));
        head.append(glyphBox, meta);
        inspector.appendChild(head);

        /* 공식 방정식 바: ㅗ + ㅏ = ㅘ */
        if (v.formula && v.formula.length === 2) {
          const fBar = el("div", "hg-formula-bar");
          const p1 = el("span", "hg-formula-piece", v.formula[0]);
          p1.lang = "ko";
          const p2 = el("span", "hg-formula-piece", v.formula[1]);
          p2.lang = "ko";
          const res = el("span", "hg-formula-piece is-result", v.char);
          res.lang = "ko";
          fBar.append(
            p1,
            el("span", "hg-formula-op", "+"),
            p2,
            el("span", "hg-formula-op", "="),
            res,
            el("span", "hg-formula-caption", "Fórmula visual")
          );
          inspector.appendChild(fBar);
        }

        inspector.appendChild(el("p", "hg-insp-hint", v.esHint));
        inspector.appendChild(el("p", "hg-insp-tip", v.tipEs));

        /* 현대 한국어 합류 그룹 안내 (ㅐ/ㅔ, ㅒ/ㅖ, ㅙ/ㅚ/ㅞ) */
        const merger = VOWEL_MERGER_GROUPS.find((g) => g.members.includes(v.char));
        if (merger) {
          const mBox = el("div", "hg-merger-box");
          mBox.appendChild(el("span", "", merger.label));
          const peers = el("div", "hg-merger-peers");
          merger.members.forEach((peerChar) => {
            const btn = el("button", "hg-confuse-btn", peerChar);
            btn.type = "button";
            btn.lang = "ko";
            if (peerChar === v.char) {
              btn.setAttribute("aria-current", "true");
            }
            btn.addEventListener("click", () => {
              if (vowelByChar.has(peerChar)) {
                state.selectedVowel = vowelByChar.get(peerChar);
                renderCompoundUI("p2-vowel-" + peerChar);
              }
            });
            peers.appendChild(btn);
          });
          mBox.appendChild(peers);
          inspector.appendChild(mBox);
        }

        const strokeRow = el("div", "hg-info-row");
        const sw = v.strokes === 1 ? "trazo" : "trazos";
        strokeRow.append(
          el("strong", "", `Escritura (${v.strokes} ${sw}): `),
          document.createTextNode(v.strokeGuideEs)
        );
        inspector.appendChild(strokeRow);

        if (v.trapEs) {
          const trap = el("div", "hg-trap-box");
          trap.append(el("span", "hg-trap-label", "¡Ojo!"), document.createTextNode(v.trapEs));
          inspector.appendChild(trap);
        }

        const foot = el("div", "hg-insp-foot");
        const sampleWrap = el("div", "hg-sample-word");
        const skr = el("span", "hg-sample-kr", v.sample.kr);
        skr.lang = "ko";
        sampleWrap.append(skr, el("span", "hg-sample-es", `· ${v.sample.es}`));

        const tryBtn = el("button", "hg-try-link");
        tryBtn.type = "button";
        tryBtn.append(
          mixedEl("span", "", `Combina ${v.char}`),
          svgIcon(["M12 5v14", "M5 12l7 7 7-7"], 15)
        );
        tryBtn.addEventListener("click", () => sendItemToLab("vowel", v));

        foot.append(sampleWrap, tryBtn);
        inspector.appendChild(foot);
      }

      function renderCompoundUI(focusKey) {
        gridPanel.textContent = "";
        gridPanel.append(
          renderTileGroup("Verticales (4)", "A la derecha de C", vertComp),
          renderTileGroup("Mixtas / Envolventes (7)", "Abajo + derecha de C", mixComp)
        );
        renderInspector();
        restoreFocusByKey(vowelsSec, focusKey);
      }

      renderCompoundUI();
    }

    /* ----------------------------------------------------------------------
       [SECTION 03] #hg-lab — 19 × 21 확장 CV 조합기 (vertical/horizontal/mixed)
       ---------------------------------------------------------------------- */
    function buildExtendedLabSection() {
      labSec.textContent = "";

      labSec.appendChild(
        buildSectionHeader(
          "03 · Combinador completo (19 × 21)",
          "Ahora mezcla las 40 letras sin límites",
          "Prueba las 5 consonantes dobles y las 11 vocales compuestas. Observa cómo las vocales mixtas envuelven a la consonante en forma de L."
        )
      );

      const labGrid = el("div", "hg-lab-grid");
      const controls = el("div", "hg-lab-controls");

      /* 1. 자음 선택기 (쌍자음 5 상단 강조 + 기본 자음 14) */
      const cBlock = el("div");
      const cHead = el("div", "hg-picker-head");
      cHead.append(
        el("h3", "hg-picker-title", "1. Consonante (19)"),
        el("span", "hg-picker-sub", "5 dobles + 14 básicas")
      );
      const cButtons = new Map();
      const makeConsKey = (c) => {
        const btn = el("button", "hg-key");
        btn.type = "button";
        btn.setAttribute("aria-label", `Consonante ${c.char}`);
        const g = el("span", "", c.char);
        g.lang = "ko";
        btn.appendChild(g);
        if (c.onset.is_silent) btn.appendChild(el("span", "hg-key-sub", "muda"));
        btn.addEventListener("click", () => {
          state.labConsonant = c;
          state.activeWordKr = null;
          updateLabUI();
        });
        cButtons.set(c.char, btn);
        return btn;
      };

      const dGrid = el("div", "hg-key-grid is-doubles");
      doubleConsonants.forEach((c) => dGrid.appendChild(makeConsKey(c)));
      const bGrid = el("div", "hg-key-grid");
      basicConsonants.forEach((c) => bGrid.appendChild(makeConsKey(c)));
      cBlock.append(
        cHead,
        el("p", "hg-picker-divider", "Dobles (Parte 2)"),
        dGrid,
        el("p", "hg-picker-divider", "Básicas (Parte 1)"),
        bGrid
      );

      /* 2. 모음 선택기 (복합 모음 11 상단 강조 + 기본 모음 10) */
      const vBlock = el("div");
      const vHead = el("div", "hg-picker-head");
      vHead.append(
        el("h3", "hg-picker-title is-vowel", "2. Vocal (21)"),
        el("span", "hg-picker-sub", "→ derecha · ↓ debajo · ┘ envuelve")
      );
      const vButtons = new Map();
      const makeVowelKey = (v) => {
        const btn = el("button", "hg-key is-vowel");
        btn.type = "button";
        btn.setAttribute("aria-label", `Vocal ${v.char}`);
        const g = el("span", "", v.char);
        g.lang = "ko";
        const dir = v.layout === "vertical" ? "→" : v.layout === "horizontal" ? "↓" : "┘";
        btn.append(g, el("span", "hg-key-sub", dir));
        btn.addEventListener("click", () => {
          state.labVowel = v;
          state.activeWordKr = null;
          updateLabUI();
        });
        vButtons.set(v.char, btn);
        return btn;
      };

      const cvGrid = el("div", "hg-key-grid is-compound");
      compoundVowels.forEach((v) => cvGrid.appendChild(makeVowelKey(v)));
      const bvGrid = el("div", "hg-key-grid is-vowels");
      [
        ...basicVowels.filter((v) => v.layout === "vertical"),
        ...basicVowels.filter((v) => v.layout === "horizontal")
      ].forEach((v) => bvGrid.appendChild(makeVowelKey(v)));

      vBlock.append(
        vHead,
        el("p", "hg-picker-divider", "Compuestas (Parte 2)"),
        cvGrid,
        el("p", "hg-picker-divider", "Básicas (Parte 1)"),
        bvGrid
      );

      /* 하단 랜덤 툴바 */
      const toolbar = el("div", "hg-lab-toolbar");
      const randomBtn = el("button", "hg-random-btn");
      randomBtn.type = "button";
      randomBtn.append(
        svgIcon(["M16 3h5v5", "M4 20L21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"], 15),
        el("span", "", "Combina al azar (Parte 2)")
      );
      randomBtn.addEventListener("click", () => {
        // 최소 하나 이상은 Part 2 요소(쌍자음 또는 복합모음)가 포함되도록 뽑아 학습 집중도 유지
        if (Math.random() < 0.5) {
          state.labConsonant = doubleConsonants[Math.floor(Math.random() * doubleConsonants.length)];
          state.labVowel = allVowels[Math.floor(Math.random() * allVowels.length)];
        } else {
          state.labConsonant = allConsonants[Math.floor(Math.random() * allConsonants.length)];
          state.labVowel = compoundVowels[Math.floor(Math.random() * compoundVowels.length)];
        }
        state.activeWordKr = null;
        updateLabUI();
      });
      toolbar.append(randomBtn, el("span", "hg-picker-sub", "19 × 21 = 399 sílabas CV"));

      controls.append(cBlock, vBlock, toolbar);

      /* 우측 스테이지 (3가지 기하 구조: vertical / horizontal / mixed L-wrap) */
      const stage = el("div", "hg-stage");
      stage.setAttribute("aria-live", "polite");

      const stageTop = el("div", "hg-stage-top");
      const layoutLabel = el("span", "hg-stage-layout-label");
      const formulaLabel = el("span", "hg-stage-formula");
      formulaLabel.lang = "ko";
      stageTop.append(layoutLabel, formulaLabel);

      const assembly = el("div", "hg-assembly");
      const blueprint = el("div", "hg-blueprint");
      const eqIcon = svgIcon(["M5 12h14", "M13 6l6 6-6 6"], 22);
      eqIcon.setAttribute("class", "hg-arrow-eq");
      const resultGlyph = el("span", "hg-result-glyph");
      resultGlyph.lang = "ko";
      assembly.append(blueprint, eqIcon, resultGlyph);

      const readout = el("div", "hg-stage-readout");
      const soundRow = el("div", "hg-stage-sound");
      const approxEl = el("span", "hg-stage-approx");
      const ipaEl = el("span", "hg-stage-ipa");
      soundRow.append(approxEl, ipaEl);
      const ruleEl = el("p", "hg-stage-rule");
      const alertEl = el("p", "hg-stage-alert");
      alertEl.hidden = true;
      readout.append(soundRow, ruleEl, alertEl);

      const matchesWrap = el("div", "hg-stage-matches");
      const matchesLabel = el("span", "hg-matches-label");
      const matchesList = el("div", "hg-matches-list");
      matchesWrap.append(matchesLabel, matchesList);

      stage.append(stageTop, assembly, readout, matchesWrap);
      labGrid.append(controls, stage);
      labSec.appendChild(labGrid);

      /* 하단: 실전 Part 2 단어 16개 해독 보드 */
      const wordsBlock = el("div", "hg-words-block");
      const wordsHead = el("div", "hg-words-head");
      wordsHead.append(
        el("h3", "hg-words-title", "Lee palabras reales con dobles y compuestas"),
        el("p", "hg-words-sub", "Toca cualquier palabra para cargar su sílaba clave en el combinador.")
      );
      const wordsGrid = el("div", "hg-words-grid");
      const wordButtons = new Map();

      wordsP2.forEach((w) => {
        const card = el("button", "hg-word-card");
        card.type = "button";
        const kr = el("span", "hg-word-kr", w.kr);
        kr.lang = "ko";
        const hint = el("span", "hg-word-hint", w.readingHint);
        hint.lang = "ko";
        const es = el("span", "hg-word-es", w.es);
        card.append(kr, hint, es);

        card.addEventListener("click", () => {
          // 단어 안의 Part 2 요소(쌍자음/복합모음)가 들어 있는 음절을 우선 선택
          let chosen = null;
          for (const ch of w.kr) {
            const dec = decomposeSyllable(ch);
            if (!dec) continue;
            const dc = consByCho.get(dec.choIdx);
            const dv = vowelByJung.get(dec.jungIdx);
            if (dc && dv) {
              if (!chosen) chosen = { c: dc, v: dv };
              if (dc.part === 2 || dv.part === 2) {
                chosen = { c: dc, v: dv };
                break;
              }
            }
          }
          if (chosen) {
            state.labConsonant = chosen.c;
            state.labVowel = chosen.v;
            state.activeWordKr = w.kr;
            updateLabUI();
          }
        });
        wordButtons.set(w.kr, card);
        wordsGrid.appendChild(card);
      });

      wordsBlock.append(wordsHead, wordsGrid);
      labSec.appendChild(wordsBlock);

      updateLabUI = () => {
        const c = state.labConsonant;
        const v = state.labVowel;
        const syllable = composeSyllable(c.choIdx, v.jungIdx, 0);

        cButtons.forEach((btn, ch) => btn.setAttribute("aria-pressed", String(ch === c.char)));
        vButtons.forEach((btn, ch) => btn.setAttribute("aria-pressed", String(ch === v.char)));
        wordButtons.forEach((btn, kr) => btn.classList.toggle("is-active", kr === state.activeWordKr));

        /* 2D 블록 조립 도식 (vertical / horizontal / mixed L-wrap) */
        blueprint.textContent = "";
        const slotC = el("span", "hg-slot hg-slot-c", c.char);
        slotC.lang = "ko";

        if (v.layout === "mixed" && v.formula && v.formula.length === 2) {
          layoutLabel.textContent = "Bloque mixto · envuelve en forma de L";
          formulaLabel.textContent = `${c.char} + ${v.char} (${v.formula[0]}+${v.formula[1]})`;
          blueprint.className = "hg-blueprint is-mixed";
          const slotV1 = el("span", "hg-slot hg-slot-v hg-slot-v1", v.formula[0]);
          slotV1.lang = "ko";
          const slotV2 = el("span", "hg-slot hg-slot-v hg-slot-v2", v.formula[1]);
          slotV2.lang = "ko";
          blueprint.append(slotC, slotV1, slotV2);
        } else {
          const isVert = v.layout === "vertical";
          layoutLabel.textContent = isVert
            ? "Bloque horizontal · izquierda + derecha"
            : "Bloque vertical · arriba + abajo";
          formulaLabel.textContent = `${c.char} + ${v.char}`;
          blueprint.className = "hg-blueprint " + (isVert ? "is-vertical" : "is-horizontal");
          const slotV = el("span", "hg-slot hg-slot-v", v.char);
          slotV.lang = "ko";
          blueprint.append(slotC, slotV);
        }

        resultGlyph.textContent = syllable;

        /* 음운 규칙 기반 발음 합성 */
        const isSilent = Boolean(c.onset.is_silent);
        const isPalatalS = c.char === "ㅅ" && PALATAL_VOWELS.has(v.char);
        const isPalatalSS = c.char === "ㅆ" && PALATAL_VOWELS.has(v.char);
        const isPostConsUi = v.char === "ㅢ" && !isSilent;
        const isPostConsYe = v.char === "ㅖ" && c.char !== "ㅇ" && c.char !== "ㄹ";

        if (isSilent) {
          approxEl.textContent = v.esApprox;
          ipaEl.textContent = `[${v.ipa}]`;
        } else if (isPostConsUi) {
          const cleanC = c.esApprox.split("(")[0].trim();
          const ipaOnset = c.char === "ㅅ" ? "ɕ" : c.char === "ㅆ" ? "ɕ͈" : c.onset.ipa;
          approxEl.textContent = `${cleanC} + i (regla de ㅢ)`;
          ipaEl.textContent = `[${ipaOnset}i]`;
        } else if (isPalatalS) {
          approxEl.textContent = `sh suave + ${v.esApprox}`;
          ipaEl.textContent = `[ɕ${v.ipa}]`;
        } else if (isPalatalSS) {
          approxEl.textContent = `sh tensa + ${v.esApprox}`;
          ipaEl.textContent = `[ɕ͈${v.ipa}]`;
        } else {
          const cleanC = c.esApprox.split("(")[0].trim();
          approxEl.textContent = `${cleanC} + ${v.esApprox}`;
          ipaEl.textContent = `[${c.onset.ipa}${v.ipa}]`;
        }

        if (v.layout === "mixed" && v.formula) {
          ruleEl.textContent = `La vocal mixta ${v.char} envuelve a ${c.char}: ${v.formula[0]} va debajo y ${v.formula[1]} a la derecha.`;
        } else if (v.layout === "vertical") {
          ruleEl.textContent = `La vocal ${v.char} es vertical, así que se coloca a la derecha de ${c.char}.`;
        } else {
          ruleEl.textContent = `La vocal ${v.char} es horizontal, así que se coloca debajo de ${c.char}.`;
        }

        if (isSilent) {
          alertEl.textContent = `ㅇ es muda al inicio de sílaba: ${syllable} suena únicamente como la vocal ${v.char}.`;
          alertEl.hidden = false;
        } else if (isPostConsUi) {
          alertEl.textContent = `Regla real de ㅢ: tras consonante se pronuncia siempre como ㅣ (희망 → [히망], 무늬 → [무니]).`;
          alertEl.hidden = false;
        } else if (isPalatalS) {
          alertEl.textContent = `Palatalización: delante de ${v.char}, la ㅅ se suaviza hacia un sonido «sh» ligero.`;
          alertEl.hidden = false;
        } else if (isPalatalSS) {
          alertEl.textContent = `Palatalización tensa: delante de ${v.char}, la ㅆ suena como una «sh» afilada y tensa.`;
          alertEl.hidden = false;
        } else if (isPostConsYe) {
          alertEl.textContent = `Uso habitual: tras consonante distinta de ㅇ/ㄹ (como 계 en 시계), la norma permite leer ㅖ como «e».`;
          alertEl.hidden = false;
        } else {
          alertEl.hidden = true;
        }

        const hits = wordCatalog.filter((w) => w.kr.includes(syllable)).slice(0, 4);
        matchesList.textContent = "";
        if (hits.length) {
          matchesLabel.textContent = `Palabras reales con «${syllable}»`;
          hits.forEach((h) => {
            const chip = el("span", "hg-match-chip");
            const kr = el("span", "hg-match-kr", h.kr);
            kr.lang = "ko";
            chip.append(kr, el("span", "hg-match-es", h.es));
            matchesList.appendChild(chip);
          });
        } else {
          matchesLabel.textContent = "Combinación válida en coreano";
          matchesList.appendChild(
            el(
              "span",
              "hg-picker-sub",
              "Todas las 399 sílabas CV obedecen estas 3 geometrías exactas."
            )
          );
        }
      };

      updateLabUI();
    }

    buildConsonantCompareSection();
    buildCompoundVowelsSection();
    buildExtendedLabSection();
    buildMiniCheckSection(checkSec, {
      kicker: "04 · Prueba rápida",
      title: "Comprueba tus dobles y compuestas",
      desc: "5 preguntas rápidas para afianzar aire, tensión y fórmulas vocálicas. Sin nota ni registro.",
      questions: checksP2,
      winMsg: "¡Ya dominas las 40 letras del Hangul!",
      midMsg: "¡Muy bien! Ya distingues casi todas las dobles y compuestas.",
      lowMsg: "Buen intento: vuelve al comparador de aire/tensión y prueba otra vez.",
      winSub: "Solo te falta un último paso: dominar el Batchim (consonante final) en Hangul 3.",
      retrySub: "Repite esta verificación rápida en 30 segundos y verás cómo se fija al instante."
    });
  }

  /* ==========================================================================
     PART 3 — 7종성 압축 맵 · 겹받침(CVCC) 보드 · 3단 CVC/CVCC 조합기 · 체크
     ========================================================================== */
  function renderPart3(db) {
    const learnSec = document.getElementById("hg-learn");
    const doublesSec = document.getElementById("hg-doubles");
    const labSec = document.getElementById("hg-lab");
    const checkSec = document.getElementById("hg-check");
    if (!learnSec || !doublesSec || !labSec || !checkSec) return;

    const allConsonants = db.consonants;
    const allVowels = db.vowels;
    const basicConsonants = allConsonants.filter((c) => c.part === 1);
    const doubleConsonants = allConsonants.filter((c) => c.part === 2);
    const basicVowels = allVowels.filter((v) => v.part === 1);
    const compoundVowels = allVowels.filter((v) => v.part === 2);
    const forbiddenCodas = allConsonants.filter((c) => !c.coda.allowed);

    const sevenSounds = db.batchim.sevenSounds || [];
    const doubleBatchims = db.batchim.doubleBatchim || [];
    const wordsP3 = db.practiceWords.part3 || [];
    const checksP3 = db.miniChecks.part3 || [];

    const consByChar = new Map(allConsonants.map((c) => [c.char, c]));
    const vowelByChar = new Map(allVowels.map((v) => [v.char, v]));
    const consByCho = new Map(allConsonants.map((c) => [c.choIdx, c]));
    const vowelByJung = new Map(allVowels.map((v) => [v.jungIdx, v]));
    const sevenByRep = new Map(sevenSounds.map((s) => [s.rep, s]));

    /* 7종성 대표음별 유니코드 종성 인덱스 매핑 (DB 기준 자동 추출) */
    const repToJongIdx = new Map();
    sevenSounds.forEach((grp) => {
      const c = consByChar.get(grp.rep);
      if (c && c.jongIdx !== null) {
        repToJongIdx.set(grp.rep, c.jongIdx);
      }
    });

    /* 27개 받침 통합 사전 (홑받침 16 + 겹받침 11) */
    const singleBatchimList = [];
    sevenSounds.forEach((grp) => {
      grp.chars.forEach((ch, idx) => {
        singleBatchimList.push({
          type: "single",
          char: ch,
          jongIdx: grp.jongIndices[idx],
          rep: grp.rep,
          ipa: grp.ipa,
          manner: grp.manner,
          place: grp.place,
          esApprox: grp.esApprox,
          tipEs: grp.tipEs
        });
      });
    });

    const doubleBatchimList = doubleBatchims.map((d) => {
      const repGrp = sevenByRep.get(d.rep);
      return {
        type: "double",
        char: d.char,
        jongIdx: d.jongIdx,
        parts: d.parts,
        soundSide: d.soundSide,
        rep: d.rep,
        top5: d.top5,
        noteEs: d.noteEs,
        sample: d.sample,
        ipa: repGrp ? repGrp.ipa : "",
        manner: repGrp ? repGrp.manner : "stop",
        esApprox: repGrp ? repGrp.esApprox : ""
      };
    });

    const batchimByJong = new Map();
    [...singleBatchimList, ...doubleBatchimList].forEach((b) => {
      batchimByJong.set(b.jongIdx, b);
    });

    /* 단어 매칭 사전 (practiceWords.part3 + 7종성 예문 + 겹받침 대표 단어) */
    const wordCatalog = [];
    const seenKr = new Set();
    const pushWord = (kr, pron, es) => {
      if (!kr || seenKr.has(kr)) return;
      seenKr.add(kr);
      wordCatalog.push({ kr, pron: pron || kr, es });
    };
    wordsP3.forEach((w) => pushWord(w.kr, w.pron, w.es));
    sevenSounds.forEach((g) => g.examples.forEach((ex) => pushWord(ex.kr, ex.pron, ex.es)));
    doubleBatchims.forEach((d) => d.sample && pushWord(d.sample.kr, d.sample.pron, d.sample.es));

    /* 초기 상태: ㄷ 그룹(7자 압축 하이라이트) & 조합기 기본값 꽃(ㄲ+ㅗ+ㅊ → [꼳]) */
    const initBatchim = batchimByJong.get(23) || singleBatchimList[0]; // ㅊ (jongIdx 23)
    const state = {
      selectedRep: "ㄷ",
      showAllDoubles: false,
      wordFilter: "all", // all | single | double
      cTab: "double", // 기본 꽃(ㄲ)
      vTab: "basic",  // 기본 꽃(ㅗ)
      bTab: "single", // 기본 꽃(ㅊ)
      labConsonant: consByChar.get("ㄲ") || allConsonants[0],
      labVowel: vowelByChar.get("ㅗ") || allVowels[0],
      labBatchim: initBatchim,
      activeWordKr: "꽃"
    };

    let updateLabUI = () => {};

    function loadWordIntoCombiner(krWord, opts = {}) {
      for (const ch of krWord) {
        const dec = decomposeSyllable(ch);
        if (!dec || dec.jongIdx === 0) continue;
        const dc = consByCho.get(dec.choIdx);
        const dv = vowelByJung.get(dec.jungIdx);
        const dbat = batchimByJong.get(dec.jongIdx);
        if (dc && dv && dbat) {
          state.labConsonant = dc;
          state.labVowel = dv;
          state.labBatchim = dbat;
          state.cTab = dc.part === 2 ? "double" : "basic";
          state.vTab = dv.part === 2 ? "compound" : "basic";
          state.bTab = dbat.type === "double" ? "double" : "single";
          state.activeWordKr = krWord;
          const targetFocus = opts.focusKey || (opts.focusLab ? "p3-b-" + dbat.jongIdx : undefined);
          updateLabUI(targetFocus);
          if (opts.scroll !== false) {
            labSec.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
          }
          return;
        }
      }
    }

    /* ----------------------------------------------------------------------
       [SECTION 01] #hg-learn — 27 → 7 대표음 압축 맵
       ---------------------------------------------------------------------- */
    function buildSevenSoundsSection() {
      learnSec.textContent = "";

      learnSec.appendChild(
        buildSectionHeader(
          "01 · El mapa de compresión (27 → 7)",
          "Solo existen 7 sonidos finales en todo el coreano",
          "Toca cualquiera de los 7 sonidos representativos para ver qué letras se reducen a él y cómo se pronuncia sin soltar aire."
        )
      );

      const groupsWrap = el("div", "hg-seven-groups");
      const repButtons = new Map();

      const stops = sevenSounds.filter((s) => s.manner === "stop");
      const sonorants = sevenSounds.filter((s) => s.manner !== "stop");

      function buildCluster(title, sub, list, isSonorant) {
        const box = el("div", "hg-seven-cluster");
        const head = el("div", "hg-cluster-head");
        head.append(
          el("h3", "hg-cluster-title" + (isSonorant ? " is-sonorant" : ""), title),
          el("span", "hg-cluster-sub", sub)
        );
        const row = el("div", "hg-seven-row" + (list.length === 4 ? " is-four" : ""));
        list.forEach((grp) => {
          const btn = el("button", "hg-rep-tile" + (isSonorant ? " is-sonorant" : ""));
          btn.type = "button";
          btn.setAttribute("aria-label", `Representante ${grp.rep}: ${grp.esApprox}`);
          const g = el("span", "hg-rep-glyph", grp.rep);
          g.lang = "ko";
          const ipa = el("span", "hg-tile-approx", `[${grp.ipa}]`);
          const cnt = el(
            "span",
            "hg-rep-count",
            grp.chars.length === 1 ? "1 letra" : `${grp.chars.length} letras`
          );
          btn.append(g, ipa, cnt);
          btn.addEventListener("click", () => {
            state.selectedRep = grp.rep;
            renderDetail();
          });
          repButtons.set(grp.rep, btn);
          row.appendChild(btn);
        });
        box.append(head, row);
        return box;
      }

      groupsWrap.append(
        buildCluster("3 Detenidas (sin soltar aire)", "Cierre en seco", stops, false),
        buildCluster("4 Resonantes (continuas)", "Sonido limpio hasta el final", sonorants, true)
      );

      const detail = el("article", "hg-batchim-detail");
      detail.setAttribute("aria-live", "polite");

      function renderDetail() {
        const grp = sevenByRep.get(state.selectedRep) || sevenSounds[0];
        if (!grp) return;
        const isSonorant = grp.manner !== "stop";

        repButtons.forEach((btn, rep) => {
          btn.setAttribute("aria-pressed", String(rep === grp.rep));
        });

        detail.textContent = "";

        /* 좌측: 대표음 상세 + 27→7 압축 도식 */
        const left = el("div", "hg-bd-col");
        const head = el("div", "hg-insp-head");
        const gBox = el(
          "div",
          "hg-insp-glyph-box" + (isSonorant ? "" : " is-batchim"),
          grp.rep
        );
        gBox.lang = "ko";
        const meta = el("div", "hg-insp-meta");
        const subline = el("div", "hg-insp-subline");
        subline.append(
          el("span", "", isSonorant ? "Resonante continua" : "Oclusiva detenida (sin aire)"),
          el("span", "", "·"),
          el("span", "hg-insp-ipa" + (isSonorant ? "" : " is-batchim"), `[${grp.ipa}]`)
        );
        meta.append(subline, el("h3", "hg-insp-approx", grp.esApprox));
        head.append(gBox, meta);

        left.append(head, el("p", "hg-insp-hint", grp.esHint), el("p", "hg-insp-tip", grp.tipEs));

        const funnel = el("div", "hg-funnel-box");
        funnel.appendChild(
          el(
            "span",
            "hg-funnel-label",
            grp.chars.length === 1
              ? "Consonante que produce este sonido"
              : `Todas estas ${grp.chars.length} consonantes se neutralizan en ${grp.rep}`
          )
        );
        grp.chars.forEach((ch) => {
          const fc = el("span", "hg-funnel-char", ch);
          fc.lang = "ko";
          funnel.appendChild(fc);
        });
        funnel.appendChild(svgIcon(["M5 12h14", "M13 6l6 6-6 6"], 18));
        const frep = el(
          "span",
          "hg-funnel-rep" + (isSonorant ? " is-sonorant" : ""),
          `${grp.rep} [${grp.ipa}]`
        );
        frep.lang = "ko";
        funnel.appendChild(frep);
        left.appendChild(funnel);

        /* 우측: 실전 대표 단어 (클릭 시 3단 조합기로 전송) */
        const right = el("div", "hg-bd-col");
        right.append(
          el("span", "hg-matches-label", "Ejemplos reales (toca uno para probarlo abajo)")
        );
        const exList = el("div", "hg-ex-list");
        grp.examples.forEach((ex) => {
          const btn = el("button", "hg-ex-btn");
          btn.type = "button";
          const main = el("span", "hg-ex-main");
          const kr = el("span", "hg-ex-kr", ex.kr);
          kr.lang = "ko";
          const pronSame = ex.kr === ex.pron;
          const pron = el("span", "hg-ex-pron" + (pronSame ? " is-same" : ""), `→ [${ex.pron}]`);
          pron.lang = "ko";
          main.append(kr, pron);
          btn.append(main, el("span", "hg-ex-es", ex.es));
          btn.addEventListener("click", () => loadWordIntoCombiner(ex.kr, { focusLab: true }));
          exList.appendChild(btn);
        });
        right.appendChild(exList);

        detail.append(left, right);
      }

      /* 받침 불가 3자음 안내 (coda.allowed === false 동적 참조) */
      const forbiddenBar = el("div", "hg-forbidden-bar");
      const fChars = forbiddenCodas.map((c) => c.char).join(", ");
      const fSpan = el("strong", "", fChars);
      fSpan.lang = "ko";
      forbiddenBar.append(
        el("strong", "", "Dato clave: "),
        document.createTextNode("de las 19 consonantes, "),
        fSpan,
        document.createTextNode(
          " nunca aparecen como batchim (solo van al inicio). Por eso existen 16 batchim simples y 11 dobles = 27 en total."
        )
      );

      learnSec.append(groupsWrap, detail, forbiddenBar);
      renderDetail();
    }

    /* ----------------------------------------------------------------------
       [SECTION 02] #hg-doubles — 겹받침(CVCC) 실전 보드 (Top 5 기본 + 6 펼침)
       ---------------------------------------------------------------------- */
    function buildDoubleBatchimSection() {
      doublesSec.textContent = "";

      doublesSec.appendChild(
        buildSectionHeader(
          "02 · Doble batchim (CVCC)",
          "Cuando hay dos consonantes abajo, solo suena una",
          "Empieza por las 5 más frecuentes del coreano diario. El bloque resaltado indica qué consonante sobrevive al final de sílaba."
        )
      );

      const grid = el("div", "hg-double-grid");
      const toggleWrap = el("div", "hg-double-toggle-wrap");
      const toggleBtn = el("button", "hg-random-btn");
      toggleBtn.type = "button";
      const toggleMeta = el("span", "hg-picker-sub");

      function renderDoubles() {
        grid.textContent = "";
        const list = state.showAllDoubles
          ? doubleBatchimList
          : doubleBatchimList.filter((d) => d.top5);

        list.forEach((d) => {
          const card = el("article", "hg-double-card" + (d.top5 ? " is-top5" : ""));

          const top = el("div", "hg-double-top");
          const ch = el("span", "hg-double-char", d.char);
          ch.lang = "ko";

          const split = el("div", "hg-double-split");
          const leftSound = d.soundSide === "left";
          const pLeft = el("span", "hg-double-part " + (leftSound ? "is-sound" : "is-muted"), d.parts[0]);
          pLeft.lang = "ko";
          const pRight = el("span", "hg-double-part " + (!leftSound ? "is-sound" : "is-muted"), d.parts[1]);
          pRight.lang = "ko";
          split.append(pLeft, pRight);
          top.append(ch, split);

          card.append(top, el("p", "hg-double-rule", d.noteEs));

          const foot = el("div", "hg-double-sample");
          const sampleMain = el("span", "hg-ex-main");
          const skr = el("span", "hg-sample-kr", d.sample.kr);
          skr.lang = "ko";
          const spron = el("span", "hg-ex-pron", `[${d.sample.pron}]`);
          spron.lang = "ko";
          sampleMain.append(skr, spron, el("span", "hg-sample-es", d.sample.es));

          const tryBtn = el("button", "hg-try-link");
          tryBtn.type = "button";
          const tryLabel = el("span");
          const dCharSpan = el("span", "", d.char);
          dCharSpan.lang = "ko";
          tryLabel.append(document.createTextNode("Prueba "), dCharSpan);
          tryBtn.append(
            tryLabel,
            svgIcon(["M12 5v14", "M5 12l7 7 7-7"], 14)
          );
          tryBtn.addEventListener("click", () => loadWordIntoCombiner(d.sample.kr, { focusLab: true }));
          foot.append(sampleMain, tryBtn);
          card.appendChild(foot);
          grid.appendChild(card);
        });

        toggleBtn.textContent = state.showAllDoubles
          ? "Muestra solo las 5 esenciales"
          : `Mira los otros ${doubleBatchimList.length - 5} dobles (11 en total)`;
        toggleMeta.textContent = state.showAllDoubles
          ? "Mostrando los 11 dobles batchim del Hangul"
          : "Mostrando el Top 5 más frecuente en el día a día";
      }

      toggleBtn.addEventListener("click", () => {
        state.showAllDoubles = !state.showAllDoubles;
        renderDoubles();
      });

      toggleWrap.append(toggleBtn, toggleMeta);
      doublesSec.append(grid, toggleWrap);
      renderDoubles();
    }

    /* ----------------------------------------------------------------------
       [SECTION 03] #hg-lab — 3단 블록 조합기 (CVC · CVCC) & 실전 단어 보드
       ---------------------------------------------------------------------- */
    function buildBatchimLabSection() {
      labSec.textContent = "";

      labSec.appendChild(
        buildSectionHeader(
          "03 · Combinador 3 pisos (CVC · CVCC)",
          "Arma cualquier bloque y mira su pronunciación real",
          "Combina consonante inicial + vocal + batchim abajo. A la derecha verás cómo se escribe frente a cómo suena con los 7 sonidos finales."
        )
      );

      const labGrid = el("div", "hg-lab-grid");
      const controls = el("div", "hg-lab-controls");

      /* 1. 초성 선택기 (기본 14 / 쌍자음 5 미니탭) */
      const cBlock = el("div");
      const cHead = el("div", "hg-picker-head");
      const cTabs = el("div", "hg-mini-tabs");
      cTabs.setAttribute("role", "tablist");
      cTabs.setAttribute("aria-label", "Grupo de consonante inicial");
      const cTabBasic = el("button", "hg-mini-tab", "Básicas (14)");
      cTabBasic.id = "hg-p3-ctab-basic";
      cTabBasic.type = "button";
      cTabBasic.setAttribute("role", "tab");
      const cTabDouble = el("button", "hg-mini-tab", "Dobles (5)");
      cTabDouble.id = "hg-p3-ctab-double";
      cTabDouble.type = "button";
      cTabDouble.setAttribute("role", "tab");
      cTabs.append(cTabBasic, cTabDouble);
      cHead.append(el("h3", "hg-picker-title", "1. Inicial (C)"), cTabs);
      const cGrid = el("div", "hg-key-grid");
      cGrid.id = "hg-p3-cgrid-panel";
      const cTablist = bindTablist(cTabs, cGrid);
      cBlock.append(cHead, cGrid);

      /* 2. 중성 선택기 (기본 10 / 복합 11 미니탭) */
      const vBlock = el("div");
      const vHead = el("div", "hg-picker-head");
      const vTabs = el("div", "hg-mini-tabs");
      vTabs.setAttribute("role", "tablist");
      vTabs.setAttribute("aria-label", "Grupo de vocal");
      const vTabBasic = el("button", "hg-mini-tab", "Básicas (10)");
      vTabBasic.id = "hg-p3-vtab-basic";
      vTabBasic.type = "button";
      vTabBasic.setAttribute("role", "tab");
      const vTabComp = el("button", "hg-mini-tab", "Compuestas (11)");
      vTabComp.id = "hg-p3-vtab-compound";
      vTabComp.type = "button";
      vTabComp.setAttribute("role", "tab");
      vTabs.append(vTabBasic, vTabComp);
      vHead.append(el("h3", "hg-picker-title is-vowel", "2. Vocal (V)"), vTabs);
      const vGrid = el("div", "hg-key-grid is-vowels");
      vGrid.id = "hg-p3-vgrid-panel";
      const vTablist = bindTablist(vTabs, vGrid);
      vBlock.append(vHead, vGrid);

      /* 3. 종성 선택기 (홑받침 16 / 겹받침 11 미니탭) */
      const bBlock = el("div");
      const bHead = el("div", "hg-picker-head");
      const bTabs = el("div", "hg-mini-tabs");
      bTabs.setAttribute("role", "tablist");
      bTabs.setAttribute("aria-label", "Grupo de batchim final");
      const bTabSingle = el("button", "hg-mini-tab", "Simple (16)");
      bTabSingle.id = "hg-p3-btab-single";
      bTabSingle.type = "button";
      bTabSingle.setAttribute("role", "tab");
      const bTabDouble = el("button", "hg-mini-tab", "Doble (11)");
      bTabDouble.id = "hg-p3-btab-double";
      bTabDouble.type = "button";
      bTabDouble.setAttribute("role", "tab");
      bTabs.append(bTabSingle, bTabDouble);
      bHead.append(el("h3", "hg-picker-title is-batchim", "3. Batchim final (B)"), bTabs);
      const bGrid = el("div", "hg-key-grid is-batchim-simple");
      bGrid.id = "hg-p3-bgrid-panel";
      const bTablist = bindTablist(bTabs, bGrid);
      bBlock.append(bHead, bGrid);

      cTabBasic.addEventListener("click", () => { state.cTab = "basic"; updateLabUI(); });
      cTabDouble.addEventListener("click", () => { state.cTab = "double"; updateLabUI(); });
      vTabBasic.addEventListener("click", () => { state.vTab = "basic"; updateLabUI(); });
      vTabComp.addEventListener("click", () => { state.vTab = "compound"; updateLabUI(); });
      bTabSingle.addEventListener("click", () => { state.bTab = "single"; updateLabUI(); });
      bTabDouble.addEventListener("click", () => { state.bTab = "double"; updateLabUI(); });

      /* 툴바: 랜덤 실전 단어 / 랜덤 조합 */
      const toolbar = el("div", "hg-lab-toolbar");
      const randomBtn = el("button", "hg-random-btn");
      randomBtn.type = "button";
      randomBtn.dataset.focusKey = "p3-random";
      randomBtn.append(
        svgIcon(["M16 3h5v5", "M4 20L21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"], 15),
        el("span", "", "Prueba una palabra al azar")
      );
      randomBtn.addEventListener("click", () => {
        const pick = wordsP3[Math.floor(Math.random() * wordsP3.length)];
        if (pick) loadWordIntoCombiner(pick.kr, { focusKey: "p3-random", scroll: false });
      });
      toolbar.append(randomBtn, el("span", "hg-picker-sub", "19 × 21 × 27 = 10.773 bloques"));

      controls.append(cBlock, vBlock, bBlock, toolbar);

      /* 우측 스테이지: 3단 블록 도식 + 표기 vs 실제 대표 발음 비교 */
      const stage = el("div", "hg-stage");
      stage.setAttribute("aria-live", "polite");

      const stageTop = el("div", "hg-stage-top");
      const layoutLabel = el("span", "hg-stage-layout-label");
      const formulaLabel = el("span", "hg-stage-formula");
      formulaLabel.lang = "ko";
      stageTop.append(layoutLabel, formulaLabel);

      const assembly = el("div", "hg-assembly");
      const blueprint = el("div", "hg-blueprint");
      const eqIcon = svgIcon(["M5 12h14", "M13 6l6 6-6 6"], 20);
      eqIcon.setAttribute("class", "hg-arrow-eq");

      const dualResult = el("div", "hg-dual-result");
      const boxWritten = el("div", "hg-dual-box");
      const writtenGlyph = el("span", "hg-result-glyph");
      writtenGlyph.lang = "ko";
      boxWritten.append(el("span", "hg-dual-caption", "Se escribe"), writtenGlyph);

      const pronArrow = svgIcon(["M5 12h14", "M13 6l6 6-6 6"], 18);
      pronArrow.setAttribute("class", "hg-arrow-eq");

      const boxPron = el("div", "hg-dual-box");
      const pronGlyph = el("span", "hg-result-pron");
      pronGlyph.lang = "ko";
      boxPron.append(el("span", "hg-dual-caption", "Suena"), pronGlyph);

      dualResult.append(boxWritten, pronArrow, boxPron);
      assembly.append(blueprint, eqIcon, dualResult);

      const readout = el("div", "hg-stage-readout");
      const soundRow = el("div", "hg-stage-sound");
      const approxEl = el("span", "hg-stage-approx");
      const ipaEl = el("span", "hg-stage-ipa");
      soundRow.append(approxEl, ipaEl);
      const ruleEl = el("p", "hg-stage-rule");
      const alertEl = el("p", "hg-stage-alert");
      alertEl.hidden = true;
      readout.append(soundRow, ruleEl, alertEl);

      const matchesWrap = el("div", "hg-stage-matches");
      const matchesLabel = el("span", "hg-matches-label");
      const matchesList = el("div", "hg-matches-list");
      matchesWrap.append(matchesLabel, matchesList);

      stage.append(stageTop, assembly, readout, matchesWrap);
      labGrid.append(controls, stage);
      labSec.appendChild(labGrid);

      /* 하단: Part 3 실전 단어 18개 보드 (batchimType 필터 지원!) */
      const wordsBlock = el("div", "hg-words-block");
      const filterRow = el("div", "hg-filter-row");
      const wordsHead = el("div");
      wordsHead.append(
        el("h3", "hg-words-title", "Lee palabras reales con Batchim (CVC · CVCC)"),
        el("p", "hg-words-sub", "Toca cualquier palabra para ver su estructura y su sonido final en el combinador.")
      );

      const filterTabs = el("div", "hg-mini-tabs");
      filterTabs.setAttribute("role", "tablist");
      filterTabs.setAttribute("aria-label", "Filtrar palabras por tipo de batchim");
      const fBtns = [
        { id: "all", label: `Todas (${wordsP3.length})` },
        { id: "single", label: `Simple (${wordsP3.filter((w) => w.batchimType === "single").length})` },
        { id: "double", label: `Doble (${wordsP3.filter((w) => w.batchimType === "double").length})` }
      ].map((opt) => {
        const b = el("button", "hg-mini-tab", opt.label);
        b.id = "hg-p3-wtab-" + opt.id;
        b.type = "button";
        b.setAttribute("role", "tab");
        b.dataset.filter = opt.id;
        b.addEventListener("click", () => {
          state.wordFilter = opt.id;
          renderWordsGrid();
        });
        filterTabs.appendChild(b);
        return b;
      });

      filterRow.append(wordsHead, filterTabs);
      const wordsGrid = el("div", "hg-words-grid");
      wordsGrid.id = "hg-p3-words-panel";
      const filterTablist = bindTablist(filterTabs, wordsGrid);
      wordsBlock.append(filterRow, wordsGrid);
      labSec.appendChild(wordsBlock);

      function renderWordsGrid(focusKey) {
        fBtns.forEach((b) => b.setAttribute("aria-selected", String(b.dataset.filter === state.wordFilter)));
        filterTablist.sync();
        wordsGrid.textContent = "";
        const filtered =
          state.wordFilter === "all"
            ? wordsP3
            : wordsP3.filter((w) => w.batchimType === state.wordFilter);

        filtered.forEach((w) => {
          const card = el("button", "hg-word-card" + (w.kr === state.activeWordKr ? " is-active" : ""));
          card.type = "button";
          card.dataset.focusKey = "p3-word-" + w.kr;
          const kr = el("span", "hg-word-kr", w.kr);
          kr.lang = "ko";
          const same = w.kr === w.pron;
          const pronTag = el("span", "hg-word-pron-tag" + (same ? " is-same" : ""));
          const pronSpan = el("span", "", `[${w.pron}]`);
          pronSpan.lang = "ko";
          const repSpan = el("span", "", w.rep);
          repSpan.lang = "ko";
          pronTag.append(pronSpan, document.createTextNode(" · rep. "), repSpan);
          const es = el("span", "hg-word-es", w.es);
          card.append(kr, pronTag, es);
          card.addEventListener("click", () =>
            loadWordIntoCombiner(w.kr, { focusKey: "p3-word-" + w.kr, scroll: true })
          );
          wordsGrid.appendChild(card);
        });
        restoreFocusByKey(wordsGrid, focusKey);
      }

      function renderPickers() {
        cTabBasic.setAttribute("aria-selected", String(state.cTab === "basic"));
        cTabDouble.setAttribute("aria-selected", String(state.cTab === "double"));
        vTabBasic.setAttribute("aria-selected", String(state.vTab === "basic"));
        vTabComp.setAttribute("aria-selected", String(state.vTab === "compound"));
        bTabSingle.setAttribute("aria-selected", String(state.bTab === "single"));
        bTabDouble.setAttribute("aria-selected", String(state.bTab === "double"));
        cTablist.sync();
        vTablist.sync();
        bTablist.sync();

        cGrid.textContent = "";
        cGrid.className = "hg-key-grid" + (state.cTab === "double" ? " is-doubles" : "");
        const cList = state.cTab === "double" ? doubleConsonants : basicConsonants;
        cList.forEach((c) => {
          const btn = el("button", "hg-key");
          btn.type = "button";
          btn.dataset.focusKey = "p3-c-" + c.char;
          btn.setAttribute("aria-pressed", String(state.labConsonant.char === c.char));
          const g = el("span", "", c.char);
          g.lang = "ko";
          btn.appendChild(g);
          if (c.onset.is_silent) btn.appendChild(el("span", "hg-key-sub", "muda"));
          btn.addEventListener("click", () => {
            state.labConsonant = c;
            state.activeWordKr = null;
            updateLabUI("p3-c-" + c.char);
          });
          cGrid.appendChild(btn);
        });

        vGrid.textContent = "";
        vGrid.className = "hg-key-grid " + (state.vTab === "compound" ? "is-compound" : "is-vowels");
        const vList =
          state.vTab === "compound"
            ? compoundVowels
            : [
                ...basicVowels.filter((v) => v.layout === "vertical"),
                ...basicVowels.filter((v) => v.layout === "horizontal")
              ];
        vList.forEach((v) => {
          const btn = el("button", "hg-key is-vowel");
          btn.type = "button";
          btn.dataset.focusKey = "p3-v-" + v.char;
          btn.setAttribute("aria-pressed", String(state.labVowel.char === v.char));
          const g = el("span", "", v.char);
          g.lang = "ko";
          const dir = v.layout === "vertical" ? "→" : v.layout === "horizontal" ? "↓" : "┘";
          btn.append(g, el("span", "hg-key-sub", dir));
          btn.addEventListener("click", () => {
            state.labVowel = v;
            state.activeWordKr = null;
            updateLabUI("p3-v-" + v.char);
          });
          vGrid.appendChild(btn);
        });

        bGrid.textContent = "";
        bGrid.className =
          "hg-key-grid " + (state.bTab === "double" ? "is-batchim-double" : "is-batchim-simple");
        const bList = state.bTab === "double" ? doubleBatchimList : singleBatchimList;
        bList.forEach((b) => {
          const btn = el("button", "hg-key is-batchim");
          btn.type = "button";
          btn.dataset.focusKey = "p3-b-" + b.jongIdx;
          btn.setAttribute("aria-pressed", String(state.labBatchim.jongIdx === b.jongIdx));
          const g = el("span", "", b.char);
          g.lang = "ko";
          btn.appendChild(g);
          if (b.char !== b.rep) {
            const sub = el("span", "hg-key-sub", `→${b.rep}`);
            sub.lang = "ko";
            btn.appendChild(sub);
          }
          btn.addEventListener("click", () => {
            state.labBatchim = b;
            state.activeWordKr = null;
            updateLabUI("p3-b-" + b.jongIdx);
          });
          bGrid.appendChild(btn);
        });
      }

      updateLabUI = (focusKey) => {
        renderPickers();
        renderWordsGrid();

        const c = state.labConsonant;
        const v = state.labVowel;
        const b = state.labBatchim;
        const repJong = repToJongIdx.get(b.rep) || b.jongIdx;

        const isSilent = Boolean(c.onset.is_silent);
        const isPostConsUi = v.char === "ㅢ" && !isSilent;
        const pronJung = isPostConsUi ? 20 : v.jungIdx;

        const written = composeSyllable(c.choIdx, v.jungIdx, b.jongIdx);
        const pronounced = composeSyllable(c.choIdx, pronJung, repJong);
        const isSame = written === pronounced;

        /* 3단 2D 블록 조립 도식 */
        blueprint.textContent = "";
        const slotC = el("span", "hg-slot hg-slot-c", c.char);
        slotC.lang = "ko";

        const bRow = el("div", "hg-slot-b-row" + (b.type === "double" ? " is-double" : ""));
        if (b.type === "double" && b.parts) {
          const leftOn = b.soundSide === "left";
          const sb1 = el("span", "hg-slot hg-slot-b" + (leftOn ? "" : " is-muted"), b.parts[0]);
          sb1.lang = "ko";
          const sb2 = el("span", "hg-slot hg-slot-b" + (!leftOn ? "" : " is-muted"), b.parts[1]);
          sb2.lang = "ko";
          bRow.append(sb1, sb2);
        } else {
          const sb = el("span", "hg-slot hg-slot-b", b.char);
          sb.lang = "ko";
          bRow.appendChild(sb);
        }

        if (v.layout === "mixed" && v.formula && v.formula.length === 2) {
          blueprint.className = "hg-blueprint is-cvc-mixed";
          const slotV1 = el("span", "hg-slot hg-slot-v hg-slot-v1", v.formula[0]);
          slotV1.lang = "ko";
          const slotV2 = el("span", "hg-slot hg-slot-v hg-slot-v2", v.formula[1]);
          slotV2.lang = "ko";
          blueprint.append(slotC, slotV1, slotV2, bRow);
        } else if (v.layout === "vertical") {
          blueprint.className = "hg-blueprint is-cvc-vertical";
          const slotV = el("span", "hg-slot hg-slot-v", v.char);
          slotV.lang = "ko";
          blueprint.append(slotC, slotV, bRow);
        } else {
          blueprint.className = "hg-blueprint is-cvc-horizontal";
          const slotV = el("span", "hg-slot hg-slot-v", v.char);
          slotV.lang = "ko";
          blueprint.append(slotC, slotV, bRow);
        }

        const kindTag = b.type === "double" ? "CVCC (doble batchim)" : "CVC (batchim simple)";
        layoutLabel.textContent = kindTag;
        formulaLabel.textContent = `${c.char} + ${v.char} + ${b.char}`;

        writtenGlyph.textContent = written;
        pronGlyph.textContent = `[${pronounced}]`;
        pronGlyph.className = "hg-result-pron" + (isSame ? " is-same" : "");

        /* 전체 3단 IPA 및 설명 계산 */
        const onsetIpa = isSilent
          ? ""
          : c.char === "ㅅ" && (PALATAL_VOWELS.has(v.char) || isPostConsUi)
            ? "ɕ"
            : c.char === "ㅆ" && (PALATAL_VOWELS.has(v.char) || isPostConsUi)
              ? "ɕ͈"
              : c.onset.ipa;
        const vowelIpa = isPostConsUi ? "i" : v.ipa;
        const fullIpa = `[${onsetIpa}${vowelIpa}${b.ipa}]`;

        approxEl.textContent = `Final: ${b.esApprox} (rep. ${b.rep})`;
        ipaEl.textContent = fullIpa;

        const isBatchimSame = b.type !== "double" && b.jongIdx === repJong;
        const uiRuleNote = isPostConsUi
          ? " Además, tras consonante la vocal ㅢ suena como [ㅣ] (ㅢ→[ㅣ])."
          : "";

        if (b.type === "double") {
          const sideEs = b.soundSide === "left" ? "izquierda" : "derecha";
          const survivor = b.soundSide === "left" ? b.parts[0] : b.parts[1];
          ruleEl.textContent = `Doble batchim ${b.char} (${b.parts[0]}+${b.parts[1]}): en sílaba aislada suena la ${sideEs} (${survivor} → representante ${b.rep} [${b.ipa}]).${uiRuleNote}`;
        } else if (isSame) {
          ruleEl.textContent = `${b.char} ya es uno de los 7 sonidos representativos: se pronuncia tal cual se escribe [${b.ipa}].`;
        } else if (isBatchimSame && isPostConsUi) {
          ruleEl.textContent = `Tras consonante, la vocal ㅢ se pronuncia siempre como [ㅣ] (ㅢ→[ㅣ]): ${written} → [${pronounced}], mientras el batchim ${b.char} mantiene su sonido [${b.ipa}].`;
        } else {
          ruleEl.textContent = `Neutralización final: el batchim ${b.char} se reduce al sonido representativo ${b.rep} [${b.ipa}] → [${pronounced}].${uiRuleNote}`;
        }

        /* 핵심 교육 알림 */
        if (b.type === "double" && b.noteEs) {
          alertEl.textContent = b.noteEs;
          alertEl.hidden = false;
        } else if (b.rep === "ㄹ") {
          alertEl.textContent = "Como batchim, ㄹ siempre suena como L lateral limpia (como en 'sol'), nunca como R.";
          alertEl.hidden = false;
        } else if (b.rep === "ㅇ") {
          alertEl.textContent = "Al inicio ㅇ es muda, pero abajo como batchim suena como nasal velar «-ng» (como la N de 'mango').";
          alertEl.hidden = false;
        } else if (b.manner === "stop") {
          alertEl.textContent = `Final detenida [${b.ipa}]: corta el sonido cerrando la articulación, sin soltar aire ni añadir vocal al final.`;
          alertEl.hidden = false;
        } else if (isPostConsUi) {
          alertEl.textContent = "Regla real de ㅢ: tras consonante se pronuncia siempre como ㅣ (희망 → [히망], 무늬 → [무니]).";
          alertEl.hidden = false;
        } else {
          alertEl.hidden = true;
        }

        const hits = wordCatalog.filter((w) => w.kr.includes(written)).slice(0, 4);
        matchesList.textContent = "";
        if (hits.length) {
          matchesLabel.textContent = "";
          appendMixedKo(matchesLabel, `Palabras reales con «${written}»`);
          hits.forEach((h) => {
            const chip = el("span", "hg-match-chip");
            const kr = el("span", "hg-match-kr", h.kr);
            kr.lang = "ko";
            const pr = h.pron !== h.kr ? ` [${h.pron}]` : "";
            chip.append(kr, mixedEl("span", "hg-match-es", `${pr} · ${h.es}`));
            matchesList.appendChild(chip);
          });
        } else {
          matchesLabel.textContent = "Bloque válido del sistema Hangul";
          matchesList.appendChild(
            mixedEl(
              "span",
              "hg-picker-sub",
              `Se pronuncia exactamente igual que «${pronounced}» gracias a la regla de los 7 sonidos finales.`
            )
          );
        }

        restoreFocusByKey(labSec, focusKey);
      };

      updateLabUI();
    }

    buildSevenSoundsSection();
    buildDoubleBatchimSection();
    buildBatchimLabSection();
    buildMiniCheckSection(checkSec, {
      kicker: "04 · Prueba final del Hangul",
      title: "Comprueba tu dominio del Batchim",
      desc: "5 preguntas rápidas para cerrar la serie Hangul 1·2·3. Sin registro y repetible las veces que quieras.",
      questions: checksP3,
      winMsg: "¡Completaste toda la serie del Hangul!",
      midMsg: "¡Gran cierre! Ya entiendes casi todo el sistema de Batchim.",
      lowMsg: "Buen intento: repasa el mapa de los 7 sonidos y vuelve a probar.",
      winSub: "Ya puedes leer cualquier palabra coreana en bloques CV, CVC y CVCC. Da el salto ahora al vocabulario esencial TOPIK I.",
      retrySub: "El Batchim se fija en minutos practicando en el combinador 3 pisos. ¡Inténtalo de nuevo!"
    });
  }

  /* ==========================================================================
     부트스트랩
     ========================================================================== */
  async function initHangulEngine() {
    const part = Number(document.body?.dataset.hangulPart || 0);
    if (!part) return;

    const learnSec = document.getElementById("hg-learn");
    try {
      const res = await fetch(DB_URL, { cache: "no-cache" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const db = await res.json();

      if (part === 1) {
        renderPart1(db);
      } else if (part === 2) {
        renderPart2(db);
      } else if (part === 3) {
        renderPart3(db);
      }
    } catch (err) {
      const isFile = location.protocol === "file:";
      const msg = isFile
        ? "Para cargar los datos interactivos en local, abre esta página con un servidor local (ej. Live Server) o en vamoscoreano.link."
        : "No pudimos cargar los datos de Hangul en este momento. Recarga la página para intentarlo de nuevo.";
      renderLoadError(learnSec, msg);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initHangulEngine);
  } else {
    initHangulEngine();
  }
})();
