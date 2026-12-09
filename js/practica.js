/* ==========================================================================
   js/practica.js — Spotlight sutil de tarjetas activas en practica.html
   ========================================================================== */
(function () {
  "use strict";

  const cards = document.querySelectorAll(".pr-card-live");
  cards.forEach((card) => {
    card.addEventListener("pointermove", (e) => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--x", `${e.clientX - rect.left}px`);
      card.style.setProperty("--y", `${e.clientY - rect.top}px`);
    });
  });
})();
