/* ==========================================================================
   js/hanja.js — «Aprende hanja»: título → pregunta → respuesta → giro → ¡꽝! → 훈음 → palabras → otro
   Fases (data-fase en #hj): titulo | que | son | vamos | gira | huneum | palabras | fin
   ========================================================================== */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const root = $("hj");
  const DB = window.HANJA_DB;
  if (!root || !DB) return;

  const RM = window.matchMedia("(prefers-reduced-motion: reduce)");
  const TAU = Math.PI * 2;
  const centro = $("hj-centro");
  const orbita = $("hj-orbita");
  const sello = $("hj-sello");
  const uso = $("hj-uso");
  const boton = $("hj-sigue");
  const live = $("hj-live");
  const paneles = root.querySelectorAll("[data-panel]");
  const azar = (n) => Math.floor(Math.random() * n);

  /* --- 1. Tipografía: solo los hanja de la página -------------------------- */
  const fuente = document.createElement("link");
  fuente.rel = "stylesheet";
  fuente.href = "https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap&text=" +
    encodeURIComponent(DB.map((c) => c.hanja).join(""));
  document.head.appendChild(fuente);

  /* --- 2. Anillo de caracteres --------------------------------------------- */
  // radio: 1 = rodea el texto, 2.6 = fuera de la pantalla. vel: radianes por segundo.
  const anillo = { radio: 1, radioA: 1, vel: 0.14, velA: 0.14, rot: 0, tiron: 4 };
  const FUERA = 2.6;
  let ancho = 0;
  let alto = 0;
  let cuadro = 0;
  let antes = 0;

  const fichas = Array.from({ length: 22 }, (_, i) => {
    const el = document.createElement("i");
    el.textContent = DB[azar(DB.length)].hanja;
    orbita.appendChild(el);
    return { el, ang: (i / 22) * TAU, dx: 0.9 + Math.random() * 0.2, dy: 0.86 + Math.random() * 0.24, giro: Math.random() * 30 - 15, vuelta: 0 };
  });

  function medir() {
    ancho = centro.clientWidth;
    alto = centro.clientHeight;
    dibujar();
  }

  function dibujar() {
    const rx = Math.min(ancho * 0.46, 620) * anillo.radio;
    const ry = Math.min(alto * 0.37, 340) * anillo.radio;
    const visible = Math.min(1, Math.max(0, (FUERA - 0.1 - anillo.radio) / 0.8)); // se borran al salir
    fichas.forEach((f) => {
      const a = f.ang + anillo.rot;
      const cerca = (Math.sin(a) + 1) / 2; // 0 = al fondo (arriba), 1 = delante (abajo)
      const vuelta = Math.floor((a + TAU / 4) / TAU); // cambia de carácter cuando pasa por el fondo
      if (vuelta !== f.vuelta) {
        f.vuelta = vuelta;
        f.el.textContent = DB[azar(DB.length)].hanja;
      }
      f.el.style.transform = `translate(${Math.cos(a) * rx * f.dx}px, ${Math.sin(a) * ry * f.dy}px) scale(${0.4 + cerca * 0.8}) rotate(${f.giro}deg)`;
      f.el.style.opacity = (0.14 + cerca * 0.76) * visible;
    });
  }

  function paso(ahora) {
    const dt = Math.min(0.05, (ahora - antes) / 1000 || 0);
    antes = ahora;
    anillo.radio += (anillo.radioA - anillo.radio) * (1 - Math.exp(-dt * anillo.tiron));
    anillo.vel += (anillo.velA - anillo.vel) * (1 - Math.exp(-dt * 5));
    anillo.rot += anillo.vel * dt;
    dibujar();
    // Fuera de la pantalla no hace falta seguir calculando
    cuadro = anillo.radioA === FUERA && anillo.radio > FUERA - 0.1 ? 0 : requestAnimationFrame(paso);
  }

  function mover(radio, vel, tiron) {
    Object.assign(anillo, { radioA: radio, velA: vel, tiron });
    if (RM.matches) {
      anillo.radio = radio;
      dibujar();
    } else if (!cuadro) {
      antes = performance.now();
      cuadro = requestAnimationFrame(paso);
    }
  }

  new ResizeObserver(medir).observe(centro);

  /* --- 3. Baraja: primero los 100 básicos, después los 50 extra ------------- */
  let baraja = [];

  function mezclar(lista) {
    for (let i = lista.length - 1; i > 0; i--) {
      const j = azar(i + 1);
      [lista[i], lista[j]] = [lista[j], lista[i]];
    }
    return lista;
  }

  function repartir() {
    baraja = [...mezclar(DB.filter((c) => c.base)), ...mezclar(DB.filter((c) => !c.base))];
  }

  /* --- 4. Ficha del hanja --------------------------------------------------- */
  function rellenar(c) {
    sello.textContent = c.hanja;
    $("hj-hun").textContent = c.hun;
    $("hj-eum").textContent = c.eum;
    $("hj-es").textContent = c.es;
    $("hj-palabras").replaceChildren(...c.palabras.map((p) => {
      const li = document.createElement("li");
      const b = document.createElement("b");
      const em = document.createElement("em");
      const es = document.createElement("span");
      b.lang = "ko";
      em.textContent = p.ko[p.i];
      b.append(p.ko.slice(0, p.i), em, p.ko.slice(p.i + 1));
      es.textContent = p.es;
      li.append(b, es);
      return li;
    }));
  }

  $("hj-estrella").setAttribute("points", Array.from({ length: 28 }, (_, i) => {
    const r = i % 2 ? 66 : 98 - (i % 3) * 6;
    return `${(Math.cos((i / 28) * TAU) * r).toFixed(1)},${(Math.sin((i / 28) * TAU) * r).toFixed(1)}`;
  }).join(" "));

  /* --- 5. Fases -------------------------------------------------------------- */
  const BOTON = { titulo: "Empieza", que: "Sigue", son: "Sigue", vamos: "¡Gira!", huneum: "¿Qué significa?", palabras: "Siguiente", fin: "Empieza de nuevo" };
  let fase = "titulo";
  let primera = true;

  function ir(nueva) {
    fase = nueva;
    root.dataset.fase = nueva;
    const panel = nueva === "huneum" || nueva === "palabras" ? "ficha" : nueva;
    paneles.forEach((p) => { p.hidden = p.dataset.panel !== panel; });
    uso.hidden = nueva !== "palabras";
    if (BOTON[nueva]) $("hj-sigue-texto").textContent = BOTON[nueva];
    boton.setAttribute("aria-disabled", String(nueva === "gira"));
    if (panel !== "ficha") live.textContent = nueva === "gira" ? "" : root.querySelector(`[data-panel="${panel}"]`).textContent.replace(/\s+/g, " ").trim();
  }

  const espera = (ms) => new Promise((ok) => setTimeout(ok, RM.matches ? 0 : ms));

  async function girar() {
    const c = baraja.shift();
    if (!c) {
      mover(1, 0.14, 4);
      ir("fin");
      return;
    }
    ir("gira");
    mover(0.92, 11, 7);
    await espera(primera ? 1700 : 1100);
    primera = false;
    mover(0.3, 14, 10); // se juntan antes del golpe
    await espera(240);

    rellenar(c);
    paneles.forEach((p) => { p.hidden = p.dataset.panel !== "ficha"; });
    if (!RM.matches) {
      sello.animate([
        { transform: "scale(3.2) rotate(16deg)", opacity: 0, easing: "cubic-bezier(.6,0,1,.6)" },
        { transform: "scale(.9)", opacity: 1, offset: 0.4, easing: "ease-out" },
        { transform: "scale(1.05)", offset: 0.66, easing: "ease-in-out" },
        { transform: "none" },
      ], { duration: 440 });
    }
    await espera(170);

    // Impacto: los demás caracteres salen despedidos
    mover(FUERA, 1.2, 9);
    if (!RM.matches) {
      centro.animate([
        { transform: "none" }, { transform: "translate(-12px, 10px)" }, { transform: "translate(10px, -7px)" },
        { transform: "translate(-5px, 4px)" }, { transform: "none" },
      ], { duration: 300 });
      $("hj-onda").animate([{ transform: "scale(1)", opacity: 0.8 }, { transform: "scale(2.6)", opacity: 0 }], { duration: 620, easing: "cubic-bezier(.1,.7,.3,1)" });
      $("hj-pum").animate([
        { transform: "scale(.2) rotate(-30deg)", opacity: 0 },
        { transform: "scale(1.15) rotate(10deg)", opacity: 1, offset: 0.14 },
        { transform: "scale(1) rotate(8deg)", opacity: 1, offset: 0.22 },
        { transform: "scale(1) rotate(8deg)", opacity: 1, offset: 0.8 },
        { transform: "scale(.7) rotate(8deg)", opacity: 0 },
      ], { duration: 1150 });
    }
    await espera(720);
    ir("huneum");
    live.textContent = `${c.hanja}. ${c.hun} ${c.eum}`;
  }

  const SIGUIENTE = {
    titulo() { mover(FUERA, 0.6, 5); ir("que"); },
    que() { ir("son"); },
    son() { mover(1, 0.14, 4); ir("vamos"); },
    vamos: girar,
    huneum() { ir("palabras"); live.textContent = uso.textContent.replace(/\s+/g, " ").trim(); },
    palabras: girar,
    fin() { repartir(); girar(); },
  };

  boton.addEventListener("click", () => {
    if (SIGUIENTE[fase]) SIGUIENTE[fase]();
  });

  repartir();
  medir();
  mover(1, 0.14, 4);
})();
