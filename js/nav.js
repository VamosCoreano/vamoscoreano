/* ==========================================================================
   js/nav.js — 모바일 라이트모드 강제 + ☰ 메뉴 (데스크톱 드롭다운 / 모바일 풀스크린)
   ========================================================================== */
(function () {
  const d = document.documentElement;
  const th = document.getElementById("th");
  const mobileMQ = window.matchMedia("(max-width: 760px)");


  const THEME_KEY = "vc-theme";

  function getSavedTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      return saved === "dark" || saved === "light" ? saved : null;
    } catch (e) {
      return null;
    }
  }

  function saveTheme(theme) {
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch (e) {}
  }

  // 1. 페이지 로드 및 뷰포트 전환 시 테마 복원 (모바일 강제 라이트 모드 유지)
  function enforceMobileLightMode() {
    if (mobileMQ.matches) {
      d.dataset.theme = "light";
      return;
    }
    const saved = getSavedTheme();
    if (saved) {
      d.dataset.theme = saved;
    } else {
      delete d.dataset.theme;
    }
  }

  // 2. 실행 및 이벤트 리스너 바인딩
  enforceMobileLightMode();
  if (mobileMQ.addEventListener) {
    mobileMQ.addEventListener("change", enforceMobileLightMode);
  } else if (mobileMQ.addListener) {
    mobileMQ.addListener(enforceMobileLightMode);
  }

  // 데스크톱 다크모드 토글 버튼 (#th) + localStorage("vc-theme") 영속 저장
  if (th) {
    th.addEventListener("click", () => {
      if (mobileMQ.matches) {
        d.dataset.theme = "light";
        return;
      }
      const dark = d.dataset.theme
        ? d.dataset.theme === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      const nextTheme = dark ? "light" : "dark";
      d.dataset.theme = nextTheme;
      saveTheme(nextTheme);
    });
  }

  // ☰ 메뉴. 버튼은 각 페이지 헤더에 있고, 내용은 아래 두 목록에서만 고친다.
  // - 데스크톱: 상단에 없는 페이지(MORE_LINKS)만 드롭다운으로 연다.
  // - 모바일: 상단에서 숨긴 MAIN_LINKS 와 MORE_LINKS 를 풀스크린 시트로 연다.
  const MAIN_LINKS = [
    { label: "Práctica", href: "practica.html", desc: "Juega y ponte a prueba con lo que ya sabes." },
    { label: "Recursos", href: "resource.html", desc: "Descarga PDF y consulta vocabulario." },
    { label: "Artículos", href: "articulos.html", desc: "Lee sobre Corea y su cultura." },
    { label: "Clases", href: "class.html", desc: "Estudia en vivo con un profesor." }
  ];
  const MORE_LINKS = [
    { label: "Nosotros", href: "about.html", desc: "Quiénes somos" },
    { label: "Contacto", href: "contact.html", desc: "Escríbenos tus dudas" },
    { label: "Únete", href: "join.html", desc: "Comunidad en Discord, muy pronto" }
  ];

  function mountMenu() {
    const header = document.querySelector("header");
    const burger = header && header.querySelector(".stripe-burger");
    const logo = header && header.querySelector(".logo");
    if (!burger || !logo || document.getElementById("nav-sheet")) return;

    const basePrefix = (logo.getAttribute("href") || "").replace(/index\.html$/, "");
    const pageName = path => (path.split("/").pop() || "index.html").replace(/\.html$/, "").toLowerCase();
    const activeHref = header.querySelector("nav a.on")?.getAttribute("href") || location.pathname;
    const svgNS = "http://www.w3.org/2000/svg";

    function el(tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text) node.textContent = text;
      return node;
    }

    function icon(className, d) {
      const svg = document.createElementNS(svgNS, "svg");
      const attrs = {
        class: className, width: "18", height: "18", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
        "stroke-width": "2.4", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true"
      };
      Object.entries(attrs).forEach(([key, value]) => svg.setAttribute(key, value));
      const path = document.createElementNS(svgNS, "path");
      path.setAttribute("d", d);
      svg.appendChild(path);
      return svg;
    }

    function menuLink(item, className) {
      const a = el("a", className);
      a.href = basePrefix + item.href;
      if (pageName(activeHref) === pageName(item.href)) {
        a.classList.add("is-active");
        a.setAttribute("aria-current", "page");
      }
      const copy = el("span", "nav-link-copy");
      copy.append(el("strong", "", item.label), el("small", "", item.desc));
      a.appendChild(copy);
      return a;
    }

    /* 1. 데스크톱 드롭다운 (버튼 바로 뒤에 두어 Tab 순서가 이어진다) */
    const panel = el("ul", "nav-panel");
    panel.id = "nav-panel";
    panel.setAttribute("aria-label", "Más páginas");
    panel.hidden = true;
    MORE_LINKS.forEach(item => {
      const li = el("li");
      li.appendChild(menuLink(item, "nav-panel-link"));
      panel.appendChild(li);
    });
    burger.after(panel);

    /* 2. 모바일 풀스크린 시트 */
    const sheet = el("aside", "stripe-sheet");
    sheet.id = "nav-sheet";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-modal", "true");
    sheet.setAttribute("aria-label", "Menú de navegación");
    sheet.setAttribute("aria-hidden", "true");
    sheet.inert = true;

    const closeBtn = el("button", "stripe-sheet-close");
    closeBtn.type = "button";
    closeBtn.setAttribute("aria-label", "Cierra el menú");
    closeBtn.appendChild(icon("", "M18 6 6 18M6 6l12 12"));

    const topBar = el("div", "stripe-sheet-top");
    topBar.append(logo.cloneNode(true), closeBtn);

    const mainList = el("ul", "stripe-sheet-nav");
    MAIN_LINKS.forEach((item, idx) => {
      const li = el("li", "stripe-sheet-item");
      li.style.setProperty("--m", String(idx));
      const a = menuLink(item, "stripe-sheet-link");
      a.appendChild(icon("stripe-sheet-chevron", "m9 18 6-6-6-6"));
      li.appendChild(a);
      mainList.appendChild(li);
    });

    const moreList = el("ul", "stripe-sheet-bottom");
    MORE_LINKS.forEach(item => {
      const li = el("li");
      li.appendChild(menuLink(item, "stripe-sheet-more"));
      moreList.appendChild(li);
    });

    const upperWrap = el("div");
    upperWrap.append(topBar, mainList);
    sheet.append(upperWrap, moreList);
    document.body.appendChild(sheet);

    const focusables = [...sheet.querySelectorAll("a[href], button")];
    const isSheetOpen = () => document.body.classList.contains("menu-open");

    function setButton(open) {
      burger.setAttribute("aria-expanded", String(open));
      burger.setAttribute("aria-label", open ? "Cierra el menú" : "Abre el menú");
    }

    function syncButtonTarget() {
      burger.setAttribute("aria-controls", mobileMQ.matches ? sheet.id : panel.id);
    }

    // 배경 요소 inert 격리/복원 (기존에 inert였던 요소는 보존)
    function setBackgroundInert(open) {
      [...document.body.children].forEach(node => {
        if (node === sheet || node.tagName === "SCRIPT") return;
        if (open) {
          if (!node.inert) {
            node.inert = true;
            node.dataset.menuInert = "1";
          }
        } else if (node.dataset.menuInert === "1") {
          node.inert = false;
          delete node.dataset.menuInert;
        }
      });
    }

    function setSheetOpen(open, { restoreFocus = false } = {}) {
      document.body.classList.toggle("menu-open", open);
      setButton(open);
      sheet.setAttribute("aria-hidden", String(!open));
      sheet.inert = !open;
      setBackgroundInert(open);

      if (open) {
        void sheet.offsetWidth;
        closeBtn.focus({ preventScroll: true });
      } else if (restoreFocus) {
        void burger.offsetWidth;
        burger.focus({ preventScroll: true });
      }
    }

    function setPanelOpen(open, { restoreFocus = false } = {}) {
      if (panel.hidden === !open) return;
      panel.hidden = !open;
      setButton(open);
      if (restoreFocus) burger.focus({ preventScroll: true });
    }

    burger.addEventListener("click", () => {
      if (mobileMQ.matches) setSheetOpen(true);
      else setPanelOpen(panel.hidden);
    });
    closeBtn.addEventListener("click", () => setSheetOpen(false, { restoreFocus: true }));
    sheet.addEventListener("click", e => {
      if (e.target.closest("a[href]")) setSheetOpen(false);
    });

    // 드롭다운: 바깥을 누르거나 포커스가 나가면 닫는다
    document.addEventListener("click", e => {
      if (!panel.contains(e.target) && !burger.contains(e.target)) setPanelOpen(false);
    });
    panel.addEventListener("focusout", e => {
      if (e.relatedTarget && !panel.contains(e.relatedTarget) && e.relatedTarget !== burger) setPanelOpen(false);
    });

    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        if (!panel.hidden) setPanelOpen(false, { restoreFocus: true });
        if (isSheetOpen()) {
          e.preventDefault();
          setSheetOpen(false, { restoreFocus: true });
        }
        return;
      }
      if (e.key !== "Tab" || !isSheetOpen()) return;

      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement;
      if (e.shiftKey && (active === first || !focusables.includes(active))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (active === last || !focusables.includes(active))) {
        e.preventDefault();
        first.focus();
      }
    });

    // 화면 폭이 760px 경계를 넘으면 열린 메뉴를 닫는다
    const onViewportChange = () => {
      if (isSheetOpen()) setSheetOpen(false);
      setPanelOpen(false);
      syncButtonTarget();
    };
    if (mobileMQ.addEventListener) mobileMQ.addEventListener("change", onViewportChange);
    else if (mobileMQ.addListener) mobileMQ.addListener(onViewportChange);
    syncButtonTarget();
  }

  /* ==========================================================================
     [재사용 모듈] 공통 2단 서브바(.sub-bar) 미출시 항목 토스트 안내
     - .sub-bar-tab.is-soon[data-soon-label] 클릭 시 Próximamente 안내 표시
     ========================================================================== */
  function mountSubBarSoonToast() {
    const soonButtons = document.querySelectorAll(".sub-bar-tab.is-soon[data-soon-label]");
    if (!soonButtons.length) return;

    const toast = document.createElement("div");
    toast.className = "sub-bar-toast";
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-live", "polite");
    toast.hidden = true;
    document.body.appendChild(toast);

    let toastTimer = null;
    let toastHideTimer = null;

    const hideToast = () => {
      clearTimeout(toastTimer);
      clearTimeout(toastHideTimer);
      toast.classList.remove("is-visible");
      toastHideTimer = setTimeout(() => {
        if (!toast.classList.contains("is-visible")) {
          toast.hidden = true;
        }
      }, 240);
    };

    const showToast = (label) => {
      clearTimeout(toastTimer);
      clearTimeout(toastHideTimer);
      toast.textContent = `${label} · Próximamente`;
      toast.hidden = false;
      void toast.offsetWidth;
      toast.classList.add("is-visible");
      toastTimer = setTimeout(hideToast, 2200);
    };

    soonButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const label = btn.dataset.soonLabel || btn.textContent.trim();
        if (label) showToast(label);
      });
    });
  }

  function initNavigation() {
    mountMenu();
    mountSubBarSoonToast();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initNavigation);
  } else {
    initNavigation();
  }
})();

/* ==========================================================================
   공통 5대 엔진 (진행바, .rv 리빌, 스포트라이트, 자석 버튼, 가로 룰렛)
   ========================================================================== */
(function () {
  function initCommonEngines() {
    const $ = (s, r = document) => r.querySelector(s),
          $$ = (s, r = document) => [...r.querySelectorAll(s)];
    const RM = window.matchMedia ? window.matchMedia("(prefers-reduced-motion:reduce)").matches : false;

    /* 1. scroll: progress (#bar) */
    const bar = $("#bar");

    function tick() {
      if (!bar) return;
      const max = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? scrollY / max : 0})`;
    }
    window.tick = tick;

    addEventListener("scroll", tick, { passive: true });
    addEventListener("resize", tick);
    tick();

    /* 2. reveal (.rv -> .in) + counters ([data-n]) */
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      const n = e.target.matches("[data-n]") ? e.target : e.target.querySelector("[data-n]");
      if (n && !n.done) {
        n.done = 1;
        const T = +n.dataset.n, t0 = performance.now(), f = t => {
          const k = Math.min(1, (t - t0) / 1400);
          n.textContent = Math.round(T * (1 - Math.pow(1 - k, 3)));
          k < 1 && requestAnimationFrame(f);
        };
        RM ? n.textContent = T : requestAnimationFrame(f);
      }
      io.unobserve(e.target);
    }), { threshold: .25 });

    if (RM) {
      $$(".rv,.ls").forEach(el => el.classList.add("in"));
      $$("[data-n]").forEach(n => {
        n.done = 1;
        n.textContent = n.dataset.n;
      });
    } else {
      $$(".rv,.ls").forEach(el => io.observe(el));
    }

    /* 3 & 4. spotlight (--x, --y) & imán (.b --bx, --by) — 마우스 전용 + 숨김 요소(0×0) 방어 */
    (() => {
      let ticking = false;
      let latestEvent = null;

      const resetMagnet = (el) => {
        el.style.removeProperty("--bx");
        el.style.removeProperty("--by");
      };

      addEventListener("pointermove", e => {
        if (e.pointerType !== "mouse") return;
        latestEvent = e;

        if (!ticking) {
          ticking = true;
          requestAnimationFrame(() => {
            ticking = false;
            const ev = latestEvent;
            latestEvent = null;
            if (!ev || !ev.target || !ev.target.closest) return;

            const t = ev.target;
            const c = t.closest(".sc,.cd,.mt,.rw,.action-card,.proof-item,.tutor-card-inner,.peek-card,.bento-card,.pr-demo-card,.practica-mod,.cta-banner-card,.julio-card,.res-item-card,.res-portal,.prog-card,.learn-card,.pdf-card,.t1-action-card");
            if (c) {
              const r = c.getBoundingClientRect();
              if (r.width > 0 && r.height > 0) {
                c.style.setProperty("--x", ev.clientX - r.left + "px");
                c.style.setProperty("--y", ev.clientY - r.top + "px");
              }
            }

            const q = t.closest(".b");
            if (q && !RM) {
              const r = q.getBoundingClientRect();
              if (r.width > 0 && r.height > 0) {
                q.style.setProperty("--bx", (ev.clientX - r.left - r.width / 2) * .18 + "px");
                q.style.setProperty("--by", (ev.clientY - r.top - r.height / 2) * .28 + "px");
              } else {
                resetMagnet(q);
              }
            }
          });
        }
      }, { passive: true });

      addEventListener("click", e => {
        const q = e.target && e.target.closest && e.target.closest(".b");
        if (q) {
          latestEvent = null;
          resetMagnet(q);
        }
      }, { capture: true, passive: true });

      $$(".b").forEach(q => q.addEventListener("pointerleave", () => resetMagnet(q)));
    })();

    /* 5. Cursos: 3-Set 순환 링 버퍼(좌측 복제 4 + 중앙 원본 4 + 우측 복제 4 = 총 12장) 및 전 구간 버튼 인터랙션 보장 */
    (() => {
      const track = $("#peek-track");
      if (!track || track.dataset.peekInit === "1") return;

      const origCards = $$(".peek-card:not([data-clone])", track);
      if (!origCards.length) return;
      track.dataset.peekInit = "1";

      const setSize = origCards.length; // 원본 카드 개수 (4장)

      // 클론 생성 헬퍼: inert를 절대 부여하지 않아 모든 복제 카드의 버튼 클릭/호버 인터랙션을 100% 활성화
      // (스크린 리더 중복 읽기 방지용 aria-hidden과 키보드 Tab 중복 방지용 tabindex="-1"만 부여)
      const createCloneSet = () => {
        const frag = document.createDocumentFragment();
        origCards.forEach(card => {
          const clone = card.cloneNode(true);
          clone.dataset.clone = "true";
          clone.classList.add("in");
          clone.setAttribute("aria-hidden", "true");
          $$("a, button", clone).forEach(el => el.setAttribute("tabindex", "-1"));
          $$(".b", clone).forEach(q => q.addEventListener("pointerleave", () => {
            q.style.setProperty("--bx", "0px");
            q.style.setProperty("--by", "0px");
          }));
          frag.appendChild(clone);
        });
        return frag;
      };

      // 구조: [좌측 버퍼 세트(0~3)] - [중앙 원본 홈 세트(4~7)] - [우측 버퍼 세트(8~11)] (총 12장)
      track.insertBefore(createCloneSet(), origCards[0]);
      track.appendChild(createCloneSet());

      const allCards = $$(".peek-card", track);

      // 특정 인덱스의 카드를 트랙 정중앙에 맞추는 scrollLeft 좌표 계산
      const getCenterScroll = (index) => {
        const card = allCards[index];
        return card ? card.offsetLeft - (track.clientWidth - card.offsetWidth) / 2 : 0;
      };

      const getStepWidth = () =>
        allCards.length > 1
          ? allCards[1].offsetLeft - allCards[0].offsetLeft
          : origCards[0].offsetWidth + 24;

      const getSetSpan = () => getCenterScroll(setSize * 2) - getCenterScroll(setSize);

      // 스냅/스무스 간섭 없이 단일 프레임 내에 좌표를 즉시 치환하고 인터랙션 잠금을 즉시 해제하는 헬퍼
      const setInstantScroll = (targetLeft) => {
        track.classList.add("is-spinning");
        track.scrollLeft = targetLeft;
        void track.offsetWidth; // 즉시 레이아웃 반영
        track.classList.remove("is-spinning");
      };

      // 초기 위치: 중앙 원본 홈 세트의 첫 카드(인덱스 4, 원본 DESPEGUE)를 정중앙에 배치
      // (좌측에는 인덱스 3 CONVERSACIÓN 카드가 자연스럽게 피크되어 빈 공간이 생기지 않음)
      setInstantScroll(getCenterScroll(setSize));

      // 2. 1.5초(1500ms) 동안 모듈러(Modular) 연산으로 2바퀴(8장 거리) 회전 후 원본 홈(인덱스 4)에 정지
      // 초기 랜딩 회전 중에는 마우스 호버/휠/클릭이 개입해 애니메이션을 멈추지 않도록 완전 보호
      let spun = false;
      let spinRafId = null;
      let spinFailSafeTimer = null;

      const spinRoulette = () => {
        if (spun) return;
        spun = true;

        // [READ 단계] 기하 좌표 선제 측정
        const homeX = getCenterScroll(setSize);       // 중앙 원본 DESPEGUE (인덱스 4)
        const setSpan = getSetSpan();                 // 1세트(4장)의 정확한 픽셀 주기

        // [WRITE 단계] 원본 카드 표시 전환
        origCards.forEach(c => c.classList.add("in"));

        if (RM || setSpan <= 0) {
          setInstantScroll(homeX);
          return;
        }

        track.classList.add("is-spinning");

        const totalDistance = setSpan * 2; // 정확히 2바퀴(8장 분량) 회전
        const duration = 1500;
        const t0 = performance.now();
        const easeOutQuint = (t) => 1 - Math.pow(1 - t, 5);

        const finishSpin = () => {
          if (spinRafId !== null) {
            cancelAnimationFrame(spinRafId);
            spinRafId = null;
          }
          if (spinFailSafeTimer !== null) {
            clearTimeout(spinFailSafeTimer);
            spinFailSafeTimer = null;
          }
          // 도착 지점: 정확히 중앙 원본 DESPEGUE(인덱스 4)에 안착 후 is-spinning 해제(인터랙션 활성화)
          setInstantScroll(homeX);
        };

        const step = (now) => {
          const elapsed = now - t0;
          const progress = Math.min(1, elapsed / duration);

          if (progress < 1) {
            const traveled = totalDistance * easeOutQuint(progress);
            // [핵심] homeX ~ homeX + setSpan 구간 내에서 모듈러 순환하여 단 3세트(12장)만으로 무한 회전 구현
            track.scrollLeft = homeX + (traveled % setSpan);
            spinRafId = requestAnimationFrame(step);
          } else {
            finishSpin();
          }
        };

        spinRafId = requestAnimationFrame(step);
        // 탭 전환이나 브라우저 프레임 드랍 시에도 1.5초 후 반드시 인터랙션 잠금이 해제되도록 안전장치 부여
        spinFailSafeTimer = setTimeout(finishSpin, duration + 100);
      };

      // 3. 화면 20% 지점 도달 감지 (threshold: 0.2)
      new IntersectionObserver(([entry], obs) => {
        if (entry.isIntersecting) {
          spinRoulette();
          obs.disconnect();
        }
      }, { threshold: 0.2 }).observe(track);

      // 4. 사용자 터치 스와이프 / 트랙패드 스크롤 시 양방향 무한 루프 자동 복원
      let scrollIdleTimer = null;
      const normalizeInfiniteScroll = () => {
        if (spinRafId !== null) return;
        const stepW = getStepWidth();
        const setSpan = getSetSpan();
        if (setSpan <= 0) return;

        const homeStart = getCenterScroll(setSize);             // 인덱스 4 (원본 첫 카드)
        const homeEnd = getCenterScroll(setSize * 2 - 1);       // 인덱스 7 (원본 마지막 카드)

        if (track.scrollLeft < homeStart - stepW * 0.45) {
          setInstantScroll(track.scrollLeft + setSpan);
        } else if (track.scrollLeft > homeEnd + stepW * 0.45) {
          setInstantScroll(track.scrollLeft - setSpan);
        }
      };

      track.addEventListener("scroll", () => {
        if (spinRafId !== null) return;
        const setSpan = getSetSpan();
        if (setSpan > 0) {
          // 빠른 연속 플릭(Flick) 시 양 끝단(인덱스 1 이하 또는 인덱스 10 이상)에 도달하기 전 즉시 순환
          if (track.scrollLeft <= getCenterScroll(1)) {
            setInstantScroll(track.scrollLeft + setSpan);
          } else if (track.scrollLeft >= getCenterScroll(setSize * 3 - 2)) {
            setInstantScroll(track.scrollLeft - setSpan);
          }
        }
        clearTimeout(scrollIdleTimer);
        scrollIdleTimer = setTimeout(normalizeInfiniteScroll, 220);
      }, { passive: true });

      // 5. 좌우 화살표 버튼(#peek-prev, #peek-next) 중앙 스냅 및 무한 루프 보정 연동
      const prevBtn = $("#peek-prev"), nextBtn = $("#peek-next");

      const moveByStep = (dir) => {
        if (spinRafId !== null) return; // 초기 1.5초 랜딩 애니메이션 중에는 화살표 버튼 간섭 차단
        clearTimeout(scrollIdleTimer);

        const stepW = getStepWidth();
        const setSpan = getSetSpan();
        const homeStart = getCenterScroll(setSize);
        if (stepW <= 0 || setSpan <= 0) return;

        // 현재 스크롤 좌표를 기준으로 가장 가까운 카드 인덱스 산출 후 중앙 원본 세트(4~7) 범위로 정규화
        let curIdx = setSize + Math.round((track.scrollLeft - homeStart) / stepW);
        while (curIdx < setSize) {
          setInstantScroll(track.scrollLeft + setSpan);
          curIdx += setSize;
        }
        while (curIdx >= setSize * 2) {
          setInstantScroll(track.scrollLeft - setSpan);
          curIdx -= setSize;
        }

        // 경계(4번에서 이전, 7번에서 다음) 이동 시 반대편 복제 세트로 무결점 치환 후 중앙 원본 세트(4~7) 내부로 스무스 진입
        if (dir < 0 && curIdx <= setSize) {
          setInstantScroll(track.scrollLeft + setSpan);
          curIdx += setSize; // 4 -> 8 (다음 목표: 7번 원본 카드)
        } else if (dir > 0 && curIdx >= setSize * 2 - 1) {
          setInstantScroll(track.scrollLeft - setSpan);
          curIdx -= setSize; // 7 -> 3 (다음 목표: 4번 원본 카드)
        }

        const targetIdx = curIdx + dir;
        track.scrollTo({
          left: getCenterScroll(targetIdx),
          behavior: RM ? "auto" : "smooth"
        });
      };

      if (prevBtn) prevBtn.addEventListener("click", () => moveByStep(-1));
      if (nextBtn) nextBtn.addEventListener("click", () => moveByStep(1));
    })();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCommonEngines);
  } else {
    initCommonEngines();
  }
})();
