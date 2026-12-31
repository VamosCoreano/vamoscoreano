/* ==========================================================================
   js/viaje.js — «Viaja a Corea»: pasaporte en blanco → país → pasaporte listo
   Fases (data-phase en #vj): intro → pick → spin → ready → (pick …)
   ========================================================================== */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const root = $("vj");
  const PAISES = window.VIAJE_PAISES;
  if (!root || !PAISES) return;

  const RM = window.matchMedia("(prefers-reduced-motion: reduce)");
  const pp = $("vj-pp");
  const spin = $("vj-spin");
  const shadow = $("vj-shadow");
  const front = $("vj-front");
  const back = $("vj-back");
  const pop = $("vj-pop");
  const lista = $("vj-paises");
  const panels = root.querySelectorAll("[data-panel]");

  /* --- 1. Tapa del pasaporte (SVG) ---------------------------------------- */
  function lineasTitulo(pais) {
    const largo = Math.max(...pais.titulo.map((t) => t.length));
    const fs = Math.min(58, Math.round(1010 / largo));
    const y0 = pais.region ? 232 : 196;
    return pais.titulo
      .map((t, i) => `<text x="462" y="${y0 + i * (fs + 14)}" font-size="${fs}" letter-spacing="${fs * 0.05}">${t}</text>`)
      .join("");
  }

  function dibujo(pais) {
    if (!pais) {
      return `<g class="em"><rect class="f" x="262" y="150" width="400" height="20" rx="10"/><rect class="f" x="332" y="198" width="260" height="20" rx="10"/>
        <circle class="n" cx="462" cy="620" r="214" style="stroke-width:8;stroke-dasharray:26 24"/></g>
        <text x="462" y="712" font-size="260">?</text>
        <text x="462" y="1030" font-size="86" letter-spacing="9">PASAPORTE</text>`;
    }
    return `${pais.region ? `<text x="462" y="150" font-size="38" letter-spacing="7">${pais.region}</text>` : ""}
      ${lineasTitulo(pais)}
      <g class="em" transform="translate(212 384) scale(2.5)">
        <circle class="n" cx="100" cy="100" r="97" style="stroke-width:3"/><circle class="n" cx="100" cy="100" r="91" style="stroke-width:1.2"/>
        <g transform="translate(9 9) scale(.91)">${pais.emblema}</g>
      </g>
      <text x="462" y="1030" font-size="86" letter-spacing="9">PASAPORTE</text>
      <text x="462" y="1136" font-size="30" letter-spacing="6">VAMOS COREANO</text>`;
  }

  // pre: prefijo de los id del SVG, para poder tener varias tapas en la misma página
  function svgTapa(pais, pre) {
    return `<svg class="pp-art" viewBox="0 0 880 1250" aria-hidden="true">
      <defs>
        <linearGradient id="${pre}-oro" x1="0" y1="0" x2="1" y2="1">
          <stop class="oro-a" offset="0"/><stop class="oro-b" offset=".35"/><stop class="oro-c" offset=".6"/><stop class="oro-b" offset="1"/>
        </linearGradient>
        <linearGradient id="${pre}-luz" x1="0" y1="0" x2="1" y2=".35">
          <stop class="brillo-0" offset=".3"/><stop class="brillo-1" offset=".5"/><stop class="brillo-0" offset=".7"/>
        </linearGradient>
        <mask id="${pre}-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="880" height="1250">${dibujo(pais)}</mask>
      </defs>
      <g transform="translate(-2 -3)"><g mask="url(#${pre}-mask)"><rect class="pp-hundido" width="880" height="1250"/></g></g>
      <g mask="url(#${pre}-mask)">
        <rect width="880" height="1250" fill="url(#${pre}-oro)"/>
        ${pais ? `<rect class="pp-brillo" width="880" height="1250" fill="url(#${pre}-luz)"/>` : ""}
      </g>
    </svg>`;
  }

  function pintaTapa(pais) {
    front.dataset.tone = pais ? pais.tapa : "blanco";
    front.innerHTML = svgTapa(pais, "vj");
    pp.setAttribute("aria-label", pais ? `Pasaporte de ${pais.nombre}` : "Pasaporte en blanco");
  }

  /* --- 2. Ficha con los 18 países ----------------------------------------- */
  lista.innerHTML = PAISES.map(
    (c) => `<li><button type="button" data-id="${c.id}" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="3"/><path pathLength="1" d="M6 12.5 11 18 24-1"/></svg>
      <span>${c.nombre}</span></button></li>`
  ).join("");

  $("vj-rayos").innerHTML = Array.from({ length: 16 }, (_, i) => {
    const a = (Math.PI / 8) * i;
    const r1 = i % 2 ? 82 : 78;
    const r2 = i % 2 ? 90 : 98;
    return `<line x1="${r1 * Math.cos(a)}" y1="${r1 * Math.sin(a)}" x2="${r2 * Math.cos(a)}" y2="${r2 * Math.sin(a)}"/>`;
  }).join("");

  /* --- 3. Fases ------------------------------------------------------------ */
  function fase(nombre) {
    root.dataset.phase = nombre;
    if (nombre === "spin") return; // la ficha se queda a la vista mientras gira
    panels.forEach((el) => {
      el.hidden = el.dataset.panel !== nombre;
    });
  }

  function subirAEscena() {
    if (root.getBoundingClientRect().top < 0) {
      root.scrollIntoView({ block: "start", behavior: RM.matches ? "auto" : "smooth" });
    }
  }

  // Espera el final de la animación; el temporizador cubre las pestañas en segundo plano.
  function anima(el, frames, opts) {
    return new Promise((ok) => {
      const a = el.animate(frames, { fill: "forwards", ...opts });
      const fin = () => ok(a);
      a.onfinish = fin;
      setTimeout(fin, opts.duration + 200);
    });
  }

  async function gira(pais) {
    const ALTO = "translateY(-5%) scale(1.16)";
    const subida = { duration: 520, easing: "cubic-bezier(.5,0,.85,.55)" };
    const usadas = [];

    // a) Se levanta y da media vuelta: la tapa nueva se pinta cuando nadie la ve
    back.dataset.tone = pais.tapa;
    const sombraArriba = { transform: "translate(6%, 9%) scale(1.06)", opacity: 0.4 };
    usadas.push(...await Promise.all([
      anima(spin, [{ transform: "none" }, { transform: `${ALTO} rotateY(180deg)` }], subida),
      anima(shadow, [{}, sombraArriba], subida)
    ]));
    pintaTapa(pais);

    // b) Vuelta y media más, frenando
    usadas.push(await anima(spin,
      [{ transform: `${ALTO} rotateY(180deg)` }, { transform: `${ALTO} rotateY(720deg)` }],
      { duration: 880, easing: "cubic-bezier(.16,.7,.3,1)" }));

    // c) Cae sobre la mesa
    const caida = { duration: 150, easing: "cubic-bezier(.6,0,1,.7)" };
    usadas.push(...await Promise.all([
      anima(spin, [{ transform: `${ALTO} rotateY(0deg)` }, { transform: "none" }], caida),
      anima(shadow, [sombraArriba, { transform: "none", opacity: 0.8 }], caida)
    ]));
    usadas.forEach((a) => a.cancel());
  }

  function celebra() {
    const brillo = front.querySelector(".pp-brillo");
    brillo.animate([{ transform: "translateX(-900px)" }, { transform: "translateX(900px)" }], { duration: 1100, easing: "ease-out" });
    root.querySelector(".vj-grid").animate(
      [{ transform: "none" }, { transform: "translateY(5px)" }, { transform: "translateY(-2px)" }, { transform: "none" }],
      { duration: 220 });
    pop.animate(
      [{ visibility: "visible", transform: "scale(.72)", opacity: 1 }, { visibility: "visible", transform: "scale(1)", opacity: 1, offset: 0.18 }, { visibility: "visible", transform: "scale(1.02)", opacity: 1, offset: 0.7 }, { visibility: "visible", transform: "scale(1.06)", opacity: 0 }],
      { duration: 1300 });
  }

  let elegido = null;

  async function elige(pais) {
    if (root.dataset.phase !== "pick") return;
    elegido = pais;
    fase("spin");
    lista.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === pais.id)));
    pp.style.setProperty("--rx", 0);
    pp.style.setProperty("--ry", 0);
    subirAEscena();

    if (RM.matches) {
      back.dataset.tone = pais.tapa;
      pintaTapa(pais);
    } else {
      await new Promise((ok) => setTimeout(ok, 320)); // deja ver la marca del bolígrafo
      await gira(pais);
      celebra();
    }

    $("vj-iata").textContent = pais.iata;
    $("vj-ciudad").textContent = pais.ciudad;
    $("vj-live").textContent = `Tu pasaporte de ${pais.nombre} está listo.`;
    fase("ready");
    $("vj-h-ready").focus({ preventScroll: true });
  }

  /* --- 4. Eventos ---------------------------------------------------------- */
  function abreFicha() {
    fase("pick");
    subirAEscena();
    $("vj-h-pick").focus({ preventScroll: true });
  }

  $("vj-start").addEventListener("click", abreFicha);
  $("vj-again").addEventListener("click", abreFicha);

  // Siguiente escena: js/viaje-inmigracion.js
  $("vj-volar").addEventListener("click", () => {
    root.hidden = true;
    window.VIAJE.vuela(elegido);
  });
  window.VIAJE = {
    svgTapa,
    vuelveAlEscritorio() {
      root.hidden = false;
      abreFicha();
    }
  };
  lista.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) elige(PAISES.find((c) => c.id === b.dataset.id));
  });

  // El pasaporte se inclina con el puntero y el dorado refleja la luz
  root.addEventListener("pointermove", (e) => {
    if (RM.matches || root.dataset.phase === "spin") return;
    const r = pp.getBoundingClientRect();
    const lim = (v) => Math.max(-1, Math.min(1, v));
    pp.style.setProperty("--ry", (lim((e.clientX - r.left - r.width / 2) / (r.width * 1.2)) * 12).toFixed(2));
    pp.style.setProperty("--rx", (lim((e.clientY - r.top - r.height / 2) / (r.height * 1.2)) * -10).toFixed(2));
  });

  pintaTapa(null);
})();
