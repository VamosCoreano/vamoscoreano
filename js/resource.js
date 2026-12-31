/* ==========================================================================
   js/resource.js — 리소스 페이지 전용 인터랙션 (메인 허브 + 서브페이지 공용)
   1) 준비 중 리소스([data-soon]) 접근성 안내 토스트 (resource/podcast.html 등)
   2) resource.html (#res-filter-bar / #res-feed) 드롭다운·난이도·유형·등록순 필터 엔진
   ========================================================================== */

/* 1. 준비 중 리소스([data-soon]) 접근성 안내 토스트 (Pure DOM API) */
(function () {
  if (!document.querySelector("[data-soon]")) return;

  let toastEl = document.getElementById("res-toast");
  if (!toastEl) {
    toastEl = document.createElement("div");
    toastEl.id = "res-toast";
    toastEl.className = "res-toast";
    toastEl.setAttribute("role", "status");
    toastEl.setAttribute("aria-live", "polite");
    toastEl.hidden = true;
    document.body.appendChild(toastEl);
  }

  let toastTimer = null;
  let hideTimer = null;

  function showToast(message) {
    clearTimeout(toastTimer);
    clearTimeout(hideTimer);

    toastEl.textContent = "";
    toastEl.hidden = false;
    requestAnimationFrame(() => {
      toastEl.textContent = message;
      toastEl.classList.add("is-visible");
    });

    toastTimer = setTimeout(() => {
      toastEl.classList.remove("is-visible");
      hideTimer = setTimeout(() => {
        if (!toastEl.classList.contains("is-visible")) {
          toastEl.hidden = true;
        }
      }, 260);
    }, 2600);
  }

  document.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-soon]");
    if (!btn) return;
    e.preventDefault();
    const msg = btn.dataset.soonMsg || "Próximamente disponible";
    showToast(msg);
  });
})();

/* 2. 리소스 메인 허브(resource.html) 필터 메뉴 · 하위 드롭다운 · 등록순 정렬 엔진 */
(function () {
  const filterBar = document.getElementById("res-filter-bar");
  const feed = document.getElementById("res-feed");
  if (!filterBar || !feed) return;

  const dropdowns = [...filterBar.querySelectorAll(".res-dropdown")];
  // 준비 중인 카드(data-status="soon")는 숨긴 채로 두고 필터에서도 뺀다
  const cards = [...feed.querySelectorAll('.res-card-wrap:not([data-status="soon"])')].map((el, index) => ({
    el,
    index,
    levels: (el.dataset.level || "").toLowerCase().split(/[\s,]+/).filter(Boolean),
    type: (el.dataset.type || "").toLowerCase(),
    timestamp: Date.parse(el.dataset.date || "") || 0
  }));

  const badgeEl = document.getElementById("res-filter-badge");
  const countEl = document.getElementById("res-result-count");
  const chipsEl = document.getElementById("res-active-chips");
  const emptyEl = document.getElementById("res-empty");
  const emptyResetBtn = document.getElementById("res-empty-reset");
  const eligeButtons = [...document.querySelectorAll("[data-elige]")];
  const catalogTitle = document.getElementById("res-catalogo-titulo");
  const reduceMotion = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;

  const state = {
    level: "all",
    type: "all",
    sort: "newest"
  };

  function getDropdown(group) {
    return filterBar.querySelector(`.res-dropdown[data-filter-group="${group}"]`);
  }

  function closeDropdown(dropdown, { restoreFocus = false } = {}) {
    if (!dropdown || !dropdown.classList.contains("is-open")) return;
    const trigger = dropdown.querySelector(".res-filter-trigger");
    const menu = dropdown.querySelector(".res-submenu");

    dropdown.classList.remove("is-open");
    if (trigger) trigger.setAttribute("aria-expanded", "false");
    if (menu) menu.hidden = true;

    if (restoreFocus && trigger) {
      trigger.focus();
    }
  }

  function closeAllDropdowns(exceptDropdown = null) {
    dropdowns.forEach((dd) => {
      if (dd !== exceptDropdown) closeDropdown(dd);
    });
  }

  function openDropdown(dropdown, { focusFirst = false } = {}) {
    if (!dropdown) return;
    closeAllDropdowns(dropdown);

    const trigger = dropdown.querySelector(".res-filter-trigger");
    const menu = dropdown.querySelector(".res-submenu");
    if (!trigger || !menu) return;

    dropdown.classList.add("is-open");
    trigger.setAttribute("aria-expanded", "true");
    menu.hidden = false;

    if (focusFirst) {
      const target =
        menu.querySelector(".res-submenu-opt.is-selected") ||
        menu.querySelector(".res-submenu-opt");
      if (target) target.focus();
    }
  }

  function syncDropdownUI(group) {
    const dropdown = getDropdown(group);
    if (!dropdown) return;

    const value = state[group];
    const trigger = dropdown.querySelector(".res-filter-trigger");
    const textEl = trigger ? trigger.querySelector(".res-trigger-text") : null;
    const options = [...dropdown.querySelectorAll(".res-submenu-opt")];
    let selectedOpt = null;

    options.forEach((opt) => {
      const isSelected = (opt.dataset.value || "") === value;
      opt.classList.toggle("is-selected", isSelected);
      opt.setAttribute("aria-checked", String(isSelected));
      if (isSelected) selectedOpt = opt;
    });

    if (!trigger || !textEl) return;
    const defaultLabel = textEl.dataset.defaultLabel || "";
    const chipLabel = selectedOpt ? selectedOpt.dataset.chipLabel || "" : "";

    if (group === "sort") {
      textEl.textContent = chipLabel || defaultLabel;
      trigger.classList.toggle("is-active", value !== "newest");
    } else if (value === "all" || !chipLabel) {
      textEl.textContent = defaultLabel;
      trigger.classList.remove("is-active");
    } else {
      textEl.textContent = `${defaultLabel}: ${chipLabel}`;
      trigger.classList.add("is-active");
    }
  }

  function getActiveLabel(group) {
    const dropdown = getDropdown(group);
    if (!dropdown) return "";
    const selected = dropdown.querySelector(".res-submenu-opt.is-selected");
    return selected ? selected.dataset.chipLabel || "" : "";
  }

  function renderActiveChips() {
    if (!chipsEl) return;
    chipsEl.textContent = "";

    const activeFilters = [];
    if (state.level !== "all") {
      activeFilters.push({ group: "level", label: getActiveLabel("level") });
    }
    if (state.type !== "all") {
      activeFilters.push({ group: "type", label: getActiveLabel("type") });
    }

    if (badgeEl) {
      badgeEl.textContent = String(activeFilters.length);
      badgeEl.hidden = activeFilters.length === 0;
    }

    if (!activeFilters.length) {
      chipsEl.hidden = true;
      return;
    }

    const frag = document.createDocumentFragment();
    const svgNS = "http://www.w3.org/2000/svg";

    activeFilters.forEach(({ group, label }) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "res-active-chip";
      chip.dataset.clearGroup = group;
      chip.setAttribute("aria-label", `Quita el filtro ${label}`);

      const span = document.createElement("span");
      span.textContent = label;

      const svg = document.createElementNS(svgNS, "svg");
      svg.setAttribute("width", "13");
      svg.setAttribute("height", "13");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("fill", "none");
      svg.setAttribute("stroke", "currentColor");
      svg.setAttribute("stroke-width", "2.6");
      svg.setAttribute("stroke-linecap", "round");
      svg.setAttribute("aria-hidden", "true");

      const path = document.createElementNS(svgNS, "path");
      path.setAttribute("d", "M18 6 6 18M6 6l12 12");
      svg.appendChild(path);

      chip.append(span, svg);
      frag.appendChild(chip);
    });

    const clearBtn = document.createElement("button");
    clearBtn.type = "button";
    clearBtn.className = "res-clear-all";
    clearBtn.dataset.clearAll = "1";
    clearBtn.textContent = "Limpia filtros";
    frag.appendChild(clearBtn);

    chipsEl.appendChild(frag);
    chipsEl.hidden = false;
  }

  function renderCount(count) {
    if (!countEl) return;
    countEl.textContent = "";

    const prefix = document.createTextNode("Mostrando ");
    const strong = document.createElement("strong");
    strong.textContent = String(count);
    const suffix = document.createTextNode(count === 1 ? " recurso" : " recursos");

    countEl.append(prefix, strong, suffix);
  }

  function applyFiltersAndSort(animate = false) {
    const sorted = [...cards].sort((a, b) => {
      if (state.sort === "oldest") {
        return a.timestamp - b.timestamp || b.index - a.index;
      }
      return b.timestamp - a.timestamp || a.index - b.index;
    });

    const frag = document.createDocumentFragment();
    let count = 0;

    sorted.forEach((item) => {
      const matchLevel = state.level === "all" || item.levels.includes(state.level);
      const matchType = state.type === "all" || item.type === state.type;
      const isMatch = matchLevel && matchType;

      item.el.hidden = !isMatch;
      item.el.classList.remove("is-entering");

      if (isMatch) {
        count += 1;
        if (animate && !reduceMotion) {
          item.el.classList.add("is-entering");
        }
      }

      frag.appendChild(item.el);
    });

    feed.appendChild(frag);
    renderCount(count);
    renderActiveChips();
    eligeButtons.forEach((button) => {
      if (button.hasAttribute("aria-pressed")) {
        button.setAttribute("aria-pressed", String(button.dataset.elige === state.type));
      }
    });

    if (emptyEl) {
      emptyEl.hidden = count > 0;
    }

    if (typeof window.tick === "function") {
      requestAnimationFrame(window.tick);
    }
  }

  function setFilterValue(group, value, { animate = true } = {}) {
    if (!(group in state)) return;
    state[group] = value;
    syncDropdownUI(group);
    applyFiltersAndSort(animate);
  }

  function resetFilters() {
    state.level = "all";
    state.type = "all";
    syncDropdownUI("level");
    syncDropdownUI("type");
    applyFiltersAndSort(true);
  }

  /* 이벤트 위임: 드롭다운 토글 및 하위 메뉴 항목 선택 */
  filterBar.addEventListener("click", (e) => {
    const trigger = e.target.closest(".res-filter-trigger");
    if (trigger && filterBar.contains(trigger)) {
      const dropdown = trigger.closest(".res-dropdown");
      if (!dropdown) return;
      if (dropdown.classList.contains("is-open")) {
        closeDropdown(dropdown);
      } else {
        openDropdown(dropdown);
      }
      return;
    }

    const opt = e.target.closest(".res-submenu-opt");
    if (opt && filterBar.contains(opt)) {
      const dropdown = opt.closest(".res-dropdown");
      if (!dropdown) return;
      const group = dropdown.dataset.filterGroup;
      const value = opt.dataset.value || "all";

      setFilterValue(group, value, { animate: true });
      closeDropdown(dropdown, { restoreFocus: true });
    }
  });

  /* 활성 필터 칩 개별 해제 / 전체 초기화 (포커스 보존) */
  function focusFallbackTrigger() {
    const trigger = filterBar.querySelector(".res-dropdown:not([hidden]) .res-filter-trigger");
    if (trigger) trigger.focus({ preventScroll: true });
  }

  if (chipsEl) {
    chipsEl.addEventListener("click", (e) => {
      const clearAll = e.target.closest("[data-clear-all]");
      if (clearAll) {
        resetFilters();
        focusFallbackTrigger();
        return;
      }

      const chip = e.target.closest("[data-clear-group]");
      if (chip) {
        const currentChips = [...chipsEl.querySelectorAll(".res-active-chip")];
        const chipIdx = currentChips.indexOf(chip);
        const group = chip.dataset.clearGroup;

        setFilterValue(group, "all", { animate: true });

        const nextChips = [...chipsEl.querySelectorAll(".res-active-chip")];
        if (nextChips.length > 0) {
          const targetIdx = Math.min(Math.max(chipIdx, 0), nextChips.length - 1);
          nextChips[targetIdx].focus({ preventScroll: true });
        } else {
          const nextClearAll = chipsEl.querySelector("[data-clear-all]");
          if (nextClearAll) {
            nextClearAll.focus({ preventScroll: true });
          } else {
            focusFallbackTrigger();
          }
        }
      }
    });
  }

  if (emptyResetBtn) {
    emptyResetBtn.addEventListener("click", () => {
      resetFilters();
      focusFallbackTrigger();
    });
  }

  /* 바깥 클릭 시 열린 드롭다운 닫기 */
  document.addEventListener("click", (e) => {
    if (!filterBar.contains(e.target)) {
      closeAllDropdowns();
    }
  });

  /* 키보드 접근성: Escape 닫기, ArrowDown / ArrowUp / Home / End 하위 메뉴 탐색 */
  filterBar.addEventListener("keydown", (e) => {
    const dropdown = e.target.closest(".res-dropdown");
    if (!dropdown) return;

    const isOpen = dropdown.classList.contains("is-open");

    if (e.key === "Escape" && isOpen) {
      e.preventDefault();
      closeDropdown(dropdown, { restoreFocus: true });
      return;
    }

    if (e.target.closest(".res-filter-trigger")) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        openDropdown(dropdown, { focusFirst: true });
      }
      return;
    }

    const opt = e.target.closest(".res-submenu-opt");
    if (opt && isOpen) {
      const options = [...dropdown.querySelectorAll(".res-submenu-opt:not([hidden])")];
      const idx = options.indexOf(opt);
      if (idx === -1) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        options[(idx + 1) % options.length].focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        options[(idx - 1 + options.length) % options.length].focus();
      } else if (e.key === "Home") {
        e.preventDefault();
        options[0].focus();
      } else if (e.key === "End") {
        e.preventDefault();
        options[options.length - 1].focus();
      }
    }
  });

  /* 2번 섹션 선택지: 유형 필터를 바꾸고 목록으로 내려간다 (data-elige="" 는 전체 보기) */
  eligeButtons.forEach((button) => {
    button.addEventListener("click", () => {
      state.level = "all";
      syncDropdownUI("level");
      setFilterValue("type", button.dataset.elige || "all");
      if (catalogTitle) catalogTitle.focus({ preventScroll: true });
      feed.closest("section").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    });
  });

  /* 자료가 하나도 없는 선택지는 숨긴다. 고를 것이 하나뿐인 드롭다운도 숨긴다 (자료를 올리면 저절로 나온다) */
  ["level", "type"].forEach((group) => {
    const dropdown = getDropdown(group);
    if (!dropdown) return;
    const options = [...dropdown.querySelectorAll('.res-submenu-opt:not([data-value="all"])')];
    options.forEach((opt) => {
      const value = opt.dataset.value;
      opt.hidden = !cards.some((c) => (group === "level" ? c.levels.includes(value) : c.type === value));
    });
    dropdown.hidden = options.filter((opt) => !opt.hidden).length < 2;
  });

  /* 초기 상태 동기화 */
  syncDropdownUI("level");
  syncDropdownUI("type");
  syncDropdownUI("sort");
  applyFiltersAndSort(false);
})();
