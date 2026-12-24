document.addEventListener("DOMContentLoaded", () => {    
    
    const $ = (s, r = document) => r.querySelector(s),
          $$ = (s, r = document) => [...r.querySelectorAll(s)];
    const RM = window.matchMedia ? window.matchMedia("(prefers-reduced-motion:reduce)").matches : false;
    
    /* headline letters */
    (() => {
      const h = $("#h1");
      let i = 0;
      const wrap = (n) => {
        [...n.childNodes].forEach(c => {
          if (c.nodeType === 3) {
            const f = document.createDocumentFragment();
            c.textContent.split(/(\s+)/).forEach(w => {
              if (!w) return;
              if (/^\s+$/.test(w)) {
                f.append(" ");
                return;
              }
              const s = document.createElement("span");
              s.style.display = "inline-block";
              s.setAttribute("aria-hidden", "true");
              [...w].forEach(l => {
                const x = document.createElement("span");
                x.className = "ch";
                x.style.setProperty("--i", i++);
                x.textContent = l;
                s.append(x);
              });
              f.append(s);
            });
            c.replaceWith(f);
          } else {
            wrap(c);
          }
        });
      };
      wrap(h);
    })();

    /* Lógica de Notificación Toast y Copia */
    const toast = $("#copy-toast"), toastText = $("#toast-text");
    let toastTimer = null;
    
    function showToast(m) {
      if (!toast) return;
      toastText.textContent = m;
      toast.classList.add("show");
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        toast.classList.remove("show");
      }, 2800);
    }

    const copyBtn = $("#copy-email");
    if (copyBtn) {
      copyBtn.onclick = async () => {
        const email = "1219.hlee@gmail.com";
        try {
          await navigator.clipboard.writeText(email);
          showToast("Correo copiado al portapapeles: " + email);
        } catch (e) {
          showToast("Dirección: " + email);
        }
      };
    }

    /* SOMOS 전용: 화면 중간(-25%)에 왔을 때만 차오름 */
    const somosEl = $(".somos-title");
    if (somosEl) {
      new IntersectionObserver(([e], obs) => {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          obs.disconnect();
        }
      }, { rootMargin: "0px 0px -25% 0px" }).observe(somosEl);
    }

    /* fondo, cinta, spotlight, imán */
    (() => {
      const b = $(".bg"), G = [..."ㅎㅏㄴㄱㅡㄹ한글가나다라마바사"];
      if (!RM) {
        for (let i = 0; i < 16; i++) {
          const g = document.createElement("i");
          g.className = "gl";
          g.textContent = G[i % G.length];
          g.style.cssText = `left:${(i * 37 + 8) % 96}%;--s:${1.6 + i % 4 * .9}rem;animation-duration:${26 + i * 3}s;animation-delay:-${i * 4}s`;
          b.append(g);
        }
      }
    })();

/* 탁상달력 플립 타이머 (강제 동기 레이아웃 제거 + 폭 캐싱 + Reduced Motion/가시성 제어) */
(() => {
  const wrap = document.querySelector(".calendar-flip");
  const cards = document.querySelectorAll(".calendar-flip .flip-card");
  if (!wrap || !cards.length) return;

  let current = 0;
  let cardWidths = [];
  let timerId = null;
  let resizeRaf = null;
  let inView = true;

  const motionMQ = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)")
    : null;

  // [READ/WRITE 분리] 초기화·웹폰트 로드 완료·리사이즈 시점에만 4개 단어 폭을 일괄 측정해 메모리에 캐싱
  const measureAndApplyWidth = () => {
    cardWidths = [...cards].map(c => c.offsetWidth);
    if (cardWidths[current] > 0) {
      wrap.style.width = cardWidths[current] + "px";
    }
  };

  // 플립 실행 시점에는 DOM Read(offsetWidth) 없이 캐싱된 폭만 즉시 반영 (강제 동기 리플로우 0회)
  const applyCachedWidth = () => {
    const w = cardWidths[current] || cards[current].offsetWidth;
    wrap.style.width = w + "px";
  };

  // 1. 초기 폭 측정 및 반영
  measureAndApplyWidth();

  // 2. 웹폰트(Bricolage Grotesque) 로딩이 끝난 직후 정확한 폭으로 재측정
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(measureAndApplyWidth);
  }

  // 3. 브라우저 창 크기를 조절할 때 rAF 스로틀링으로 반응형 폰트 크기에 맞춰 재측정
  window.addEventListener("resize", () => {
    if (resizeRaf !== null) return;
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = null;
      measureAndApplyWidth();
    });
  }, { passive: true });

  // 4. 2.2초 순차 플립 1스텝 함수 (내부에서 offsetWidth를 읽지 않아 Layout Thrashing 원천 차단)
  const stepFlip = () => {
    const prev = current;
    current = (current + 1) % cards.length;

    cards[prev].classList.remove("active");
    cards[prev].classList.add("exit");

    cards[current].classList.remove("exit");
    cards[current].classList.add("active");

    applyCachedWidth();
  };

  // 5. 타이머 생명주기 제어: 모션 감소(WCAG 2.2.2/2.3.3), 백그라운드 탭, 화면 밖 스크롤 시 자동 일시정지
  const shouldRun = () => {
    const reduced = motionMQ ? motionMQ.matches : RM;
    return !reduced && !document.hidden && inView;
  };

  const syncTimer = () => {
    if (shouldRun()) {
      if (timerId === null) {
        timerId = setInterval(stepFlip, 2200);
      }
    } else if (timerId !== null) {
      clearInterval(timerId);
      timerId = null;
    }
  };

  // 히어로 영역이 화면에서 벗어나면 플립 중지 (하단 섹션 스크롤 중 상단 width 변경 리플로우 방지)
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      syncTimer();
    }, { threshold: 0 }).observe(wrap);
  }

  document.addEventListener("visibilitychange", syncTimer);
  if (motionMQ && motionMQ.addEventListener) {
    motionMQ.addEventListener("change", syncTimer);
  }

  syncTimer();
})();
  /* PRÁCTICA: Mini Reto Interactivo en Vivo (Pure DOM API · Stateless) */
  (() => {
    const root = $("#pr-demo");
    if (!root) return;

    const tabs = $$(".pr-demo-tab", root);
    const panel = $("#pr-demo-panel");
    const catEl = $("#pr-demo-cat");
    const qEl = $("#pr-demo-q");
    const cueEl = $("#pr-demo-cue");
    const optsEl = $("#pr-demo-options");
    const fbEl = $("#pr-demo-feedback");
    const scoreEl = $("#pr-demo-score");
    const actionsEl = $("#pr-demo-actions");
    if (!panel || !catEl || !qEl || !cueEl || !optsEl || !fbEl || !scoreEl || !actionsEl) return;

    const CHALLENGES = [
      {
        cat: "01 · PARTÍCULAS",
        prompt: [{ ko: "카페" }, { blank: "에서" }, { ko: " 커피를 마셔요." }],
        cue: "Tomo café en la cafetería.",
        options: [
          { text: "에", ko: true },
          { text: "에서", ko: true },
          { text: "을", ko: true }
        ],
        answer: 1,
        ok: [
          "¡Exacto! «", { ko: "에서" }, "» marca el lugar donde ocurre la acción."
        ],
        wrong: {
          0: ["Casi: «", { ko: "에" }, "» indica destino o ubicación estática; para una acción en el lugar usa «", { ko: "에서" }, "»."],
          2: ["«", { ko: "커피를" }, "» ya es el objeto directo; para indicar el lugar de la acción usa «", { ko: "에서" }, "»."]
        }
      },
      {
        cat: "02 · HANGUL · BATCHIM",
        prompt: [{ ko: "책은" }],
        cue: "¿Cómo suena al hablar con enlace natural?",
        options: [
          { text: "[채근]", ko: true },
          { text: "[책은]", ko: true },
          { text: "[채긍]", ko: true }
        ],
        answer: 0,
        ok: [
          "¡Exacto! El ", { ko: "받침 ㄱ" }, " pasa a la sílaba siguiente con ", { ko: "ㅇ" }, ": ", { ko: "책은" }, " → ", { ko: "[채근]" }, "."
        ],
        wrong: {
          1: ["No se corta en pausa: cuando sigue ", { ko: "ㅇ" }, ", el ", { ko: "받침 ㄱ" }, " se enlaza y suena ", { ko: "[채근]" }, "."],
          2: ["La consonante final es ", { ko: "ㄱ" }, ", no ", { ko: "ㅇ" }, "; al enlazarse con ", { ko: "은" }, " suena ", { ko: "[채근]" }, "."]
        }
      },
      {
        cat: "03 · TOPIK I",
        prompt: [{ ko: "도서관" }],
        cue: "¿Qué significa esta palabra esencial de TOPIK I?",
        options: [
          { text: "Librería", ko: false },
          { text: "Escuela", ko: false },
          { text: "Biblioteca", ko: false }
        ],
        answer: 2,
        ok: [
          "¡Exacto! ", { ko: "도서관" }, " es «biblioteca» (librería es ", { ko: "서점" }, ")."
        ],
        wrong: {
          0: ["Trampa clásica: «librería» es ", { ko: "서점" }, "; ", { ko: "도서관" }, " es «biblioteca»."],
          1: ["«Escuela» es ", { ko: "학교" }, "; ", { ko: "도서관" }, " significa «biblioteca»."]
        }
      }
    ];

    let currentIdx = 0;
    const solved = new Set();
    const triedWrong = new Map();
    const lastWrong = new Map();

    const setFeedback = (tone, segmentsOrText) => {
      fbEl.className = tone ? `pr-demo-feedback ${tone}` : "pr-demo-feedback";
      const p = document.createElement("p");
      if (typeof segmentsOrText === "string") {
        p.textContent = segmentsOrText;
      } else {
        appendSegments(p, segmentsOrText, tone === "is-correct");
      }
      fbEl.replaceChildren(p);
    };

    const appendSegments = (target, segments, isSolved) => {
      target.replaceChildren();
      segments.forEach((seg) => {
        if (typeof seg === "string") {
          target.append(document.createTextNode(seg));
        } else if (seg.ko) {
          const sp = document.createElement("span");
          sp.setAttribute("lang", "ko");
          sp.textContent = seg.ko;
          target.append(sp);
        } else if (seg.blank) {
          const bl = document.createElement("span");
          bl.className = "pr-demo-blank" + (isSolved ? " is-filled" : "");
          if (isSolved) {
            bl.setAttribute("lang", "ko");
            bl.textContent = seg.blank;
          } else {
            bl.setAttribute("aria-label", "espacio en blanco");
            bl.textContent = "?";
          }
          target.append(bl);
        }
      });
    };

    const createArrowSvg = () => {
      const ns = "http://www.w3.org/2000/svg";
      const svg = document.createElementNS(ns, "svg");
      svg.setAttribute("width", "16");
      svg.setAttribute("height", "16");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("fill", "none");
      svg.setAttribute("stroke", "currentColor");
      svg.setAttribute("stroke-width", "2.4");
      svg.setAttribute("stroke-linecap", "round");
      svg.setAttribute("stroke-linejoin", "round");
      svg.setAttribute("aria-hidden", "true");
      const path = document.createElementNS(ns, "path");
      path.setAttribute("d", "M5 12h14M13 6l6 6-6 6");
      svg.append(path);
      return svg;
    };

    const renderFooter = () => {
      const total = CHALLENGES.length;
      const allDone = solved.size === total;
      scoreEl.textContent = `${solved.size} / ${total} completados`;
      actionsEl.replaceChildren();

      if (allDone) {
        const retryBtn = document.createElement("button");
        retryBtn.type = "button";
        retryBtn.className = "pr-demo-next";
        retryBtn.textContent = "Practica de nuevo";
        retryBtn.addEventListener("click", () => {
          solved.clear();
          triedWrong.clear();
          lastWrong.clear();
          currentIdx = 0;
          render(true);
        });

        const goLink = document.createElement("a");
        goLink.href = "practica/quiz.html";
        goLink.className = "pr-demo-next is-ready";
        const span = document.createElement("span");
        span.textContent = "Empieza el quiz completo";
        goLink.append(span, createArrowSvg());
        actionsEl.append(retryBtn, goLink);
        return;
      }

      const nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "pr-demo-next" + (solved.has(currentIdx) ? " is-ready" : "");
      const span = document.createElement("span");
      span.textContent = "Prueba el siguiente";
      nextBtn.append(span, createArrowSvg());
      nextBtn.addEventListener("click", () => {
        const nextUnsolved = CHALLENGES.findIndex((_, i) => i !== currentIdx && !solved.has(i));
        currentIdx = nextUnsolved !== -1 ? nextUnsolved : (currentIdx + 1) % total;
        render(true);
      });
      actionsEl.append(nextBtn);
    };

    const render = (focusFirstOpt = false) => {
      const item = CHALLENGES[currentIdx];
      const isSolved = solved.has(currentIdx);
      const wrongSet = triedWrong.get(currentIdx) || new Set();

      tabs.forEach((tab, idx) => {
        const active = idx === currentIdx;
        tab.classList.toggle("is-active", active);
        tab.classList.toggle("is-done", solved.has(idx));
        tab.setAttribute("aria-selected", String(active));
        tab.tabIndex = active ? 0 : -1;
      });
      panel.setAttribute("aria-labelledby", `pr-tab-${currentIdx}`);

      catEl.textContent = item.cat;
      appendSegments(qEl, item.prompt, isSolved);
      cueEl.textContent = item.cue;

      optsEl.replaceChildren();
      let firstBtn = null;
      item.options.forEach((opt, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pr-demo-opt";
        if (isSolved && idx === item.answer) {
          btn.classList.add("is-correct");
        } else if (wrongSet.has(idx)) {
          btn.classList.add("is-wrong");
        }
        btn.setAttribute("aria-pressed", String((isSolved && idx === item.answer) || wrongSet.has(idx)));

        if (opt.ko) {
          const koSpan = document.createElement("span");
          koSpan.setAttribute("lang", "ko");
          koSpan.textContent = opt.text;
          btn.append(koSpan);
        } else {
          btn.textContent = opt.text;
        }

        btn.addEventListener("click", () => {
          if (idx === item.answer) {
            solved.add(currentIdx);
            lastWrong.delete(currentIdx);
            render(false);
            const activeCorrect = optsEl.children[idx];
            if (activeCorrect) activeCorrect.focus({ preventScroll: true });
          } else {
            if (!triedWrong.has(currentIdx)) triedWrong.set(currentIdx, new Set());
            triedWrong.get(currentIdx).add(idx);
            lastWrong.set(currentIdx, idx);
            setFeedback("is-wrong", item.wrong[idx] || ["Inténtalo de nuevo."]);
            btn.classList.add("is-wrong");
            btn.setAttribute("aria-pressed", "true");
          }
        });

        if (idx === 0) firstBtn = btn;
        optsEl.append(btn);
      });

      if (isSolved) {
        setFeedback("is-correct", item.ok);
      } else if (lastWrong.has(currentIdx)) {
        const wIdx = lastWrong.get(currentIdx);
        setFeedback("is-wrong", item.wrong[wIdx] || ["Inténtalo de nuevo."]);
      } else {
        setFeedback("", "Toca una opción para comprobar tu respuesta al instante.");
      }

      renderFooter();
      if (focusFirstOpt && firstBtn) {
        firstBtn.focus({ preventScroll: true });
      }
    };

    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => {
        if (currentIdx === idx) return;
        currentIdx = idx;
        render(false);
      });
      tab.addEventListener("keydown", (e) => {
        let nextIdx = null;
        if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
        else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") nextIdx = 0;
        else if (e.key === "End") nextIdx = tabs.length - 1;
        if (nextIdx !== null) {
          e.preventDefault();
          currentIdx = nextIdx;
          render(false);
          tabs[nextIdx].focus({ preventScroll: true });
        }
      });
    });

    render(false);
  })();

  /* ÚNETE: 듀얼 코어 카드 3D 틸트(기울기) & 홀로그램 반사광(Glare) 제어 */
  (() => {
    const card = $("#unete-card");
    if (!card || RM) return; // 모션 감소 환경에서는 고정

    let rafId = null;

    card.addEventListener("pointermove", (e) => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left; // 카드 내 마우스 X 좌표
      const y = e.clientY - rect.top;  // 카드 내 마우스 Y 좌표

      // 중심점(0.5, 0.5) 기준 -1 ~ +1 비율 계산
      const pctX = (x / rect.width) - 0.5;
      const pctY = (y / rect.height) - 0.5;

      if (!rafId) {
        rafId = requestAnimationFrame(() => {
          // 너무 과하지 않고 고급스러운 최대 ±5도 틸트
          card.style.setProperty("--rx", `${(-pctY * 8).toFixed(2)}deg`);
          card.style.setProperty("--ry", `${(pctX * 10).toFixed(2)}deg`);
          // 홀로그램 반사광 위치 업데이트
          card.style.setProperty("--gx", `${x}px`);
          card.style.setProperty("--gy", `${y}px`);
          rafId = null;
        });
      }
    }, { passive: true });

    // 마우스가 카드를 벗어나면 스르륵 원래 각도(0deg)로 복귀
    card.addEventListener("pointerleave", () => {
      card.style.setProperty("--rx", "0deg");
      card.style.setProperty("--ry", "0deg");
    });
  })();

});
