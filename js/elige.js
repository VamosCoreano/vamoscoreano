/* ==========================================================================
   js/elige.js — 2번 섹션 "무엇을 찾나요?" 선택지 (practica.html, articulos.html)
   - 선택지: <button data-elige="주제">, 전체 보기: data-elige=""
   - 카드: <… data-tema="주제1 주제2"> (목록은 [data-elige-list] 안에 둔다)
   resource.html 은 필터 엔진(js/resource.js)이 같은 버튼을 처리하므로 이 파일을 쓰지 않는다.
   ========================================================================== */
(function () {
  const list = document.querySelector("[data-elige-list]");
  if (!list) return;

  const cards = [...list.querySelectorAll("[data-tema]")];
  const buttons = [...document.querySelectorAll("[data-elige]")];
  const status = document.querySelector("[data-elige-status]");
  const showAll = status && status.querySelector("[data-elige='']");
  const label = status && status.querySelector("[data-elige-label]");
  const heading = document.querySelector("[data-elige-heading]");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function apply(tema) {
    let count = 0;
    cards.forEach(card => {
      const match = !tema || card.dataset.tema.split(" ").includes(tema);
      card.hidden = !match;
      if (match) count += 1;
    });

    let chosen = "";
    buttons.forEach(button => {
      if (!button.hasAttribute("aria-pressed")) return;
      const on = button.dataset.elige === tema;
      button.setAttribute("aria-pressed", String(on));
      if (on) chosen = button.querySelector("strong").textContent;
    });

    if (label) label.textContent = chosen ? `${chosen} (${count})` : `Todo (${count})`;
    if (showAll) showAll.hidden = !tema;
    if (typeof window.tick === "function") requestAnimationFrame(window.tick);
  }

  buttons.forEach(button => {
    button.addEventListener("click", () => {
      apply(button.dataset.elige);
      if (!heading) return;
      heading.focus({ preventScroll: true });
      heading.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    });
  });

  apply("");
})();
