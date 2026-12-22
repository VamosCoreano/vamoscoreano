/* ==========================================================================
   js/topik1.js — resource/topik1.html 전용 인터랙션
   1) 자주 하는 질문(FAQ) 아코디언 이벤트 위임
   2) 아직 실제 URL이 연결되지 않은 플레이스홀더 카드(href="#") 클릭 시 상단 점프 방지
   ========================================================================== */
(function () {
  /* 1. FAQ 아코디언 토글 */
  const faqList = document.getElementById("t1-faq-list");
  if (faqList) {
    faqList.querySelectorAll(".t1-faq-item").forEach((item) => {
      const isOpen = item.classList.contains("is-open");
      const trigger = item.querySelector(".t1-faq-trigger");
      const panel = item.querySelector(".t1-faq-panel");
      if (trigger) trigger.setAttribute("aria-expanded", String(isOpen));
      if (panel) panel.inert = !isOpen;
    });

    faqList.addEventListener("click", (e) => {
      const trigger = e.target.closest(".t1-faq-trigger");
      if (!trigger || !faqList.contains(trigger)) return;

      const item = trigger.closest(".t1-faq-item");
      if (!item) return;

      const isOpen = item.classList.toggle("is-open");
      trigger.setAttribute("aria-expanded", String(isOpen));

      const panel = item.querySelector(".t1-faq-panel");
      if (panel) panel.inert = !isOpen;

      if (typeof window.tick === "function") {
        setTimeout(window.tick, 420);
      }
    });
  }

  /* 2. 미연결 액션 카드(href="#") 클릭 시 안내 토스트 (실제 링크 입력 시 자동 비활성) */
  const actionGrid = document.querySelector(".t1-action-grid");
  const toastEl = document.getElementById("t1-toast");
  let toastTimer = null;

  function showToast(message) {
    if (!toastEl) return;
    clearTimeout(toastTimer);
    toastEl.textContent = message;
    toastEl.hidden = false;
    requestAnimationFrame(() => toastEl.classList.add("is-visible"));

    toastTimer = setTimeout(() => {
      toastEl.classList.remove("is-visible");
      setTimeout(() => {
        if (!toastEl.classList.contains("is-visible")) {
          toastEl.hidden = true;
        }
      }, 260);
    }, 2200);
  }

  if (actionGrid) {
    actionGrid.addEventListener("click", (e) => {
      const card = e.target.closest(".t1-action-card");
      if (!card || !actionGrid.contains(card)) return;

      if (card.getAttribute("href") === "#") {
        e.preventDefault();
        showToast("Próximamente disponible");
      }
    });
  }
})();
