/* ==========================================================================
   js/viaje-inmigracion.js — «Viaja a Corea»: vuelo → fila → cabina → sello → información → parada
   - Los textos viven en js/viaje-guion.js; los datos de cada país, en js/viaje-paises.js.
   - No guarda nada: al recargar se empieza de cero.
   ========================================================================== */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const root = $("vi");
  if (!root || !window.VIAJE || !window.VIAJE_GUION) return;

  const RM = window.matchMedia("(prefers-reduced-motion: reduce)");
  const MAX = 5;
  const INICIO = 2;
  const escenas = root.querySelectorAll("[data-escena]");
  const lineaKo = $("vi-ko");
  const lineaEs = $("vi-es");
  const accion = $("vi-accion");
  const quien = root.querySelector(".vi-quien");
  const vozLinea = $("vi-voz-linea");

  // La cabina y el mostrador de información comparten la caja de diálogo
  const LUGARES = {
    cabina: { actor: $("vi-han"), quien: '<b lang="ko">한 심사관</b> Oficial Han', titulo: "Entrevista de inmigración" },
    info: { actor: $("vi-yun"), quien: '<b lang="ko">윤 안내원</b> Información', titulo: "Mostrador de información del aeropuerto" }
  };
  let lugar = LUGARES.cabina;

  let pais = null;
  let guion = [];
  let paso = 0;
  let jeong = INICIO;

  const baraja = (xs) => xs.map((x) => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);

  function el(tag, clase, texto) {
    const n = document.createElement(tag);
    if (clase) n.className = clase;
    if (texto) n.textContent = texto;
    return n;
  }

  /* --- 1. Voz coreana del navegador --------------------------------------- */
  const tts = window.speechSynthesis;
  let voz = null;

  function buscaVoz() {
    voz = tts ? tts.getVoices().find((v) => v.lang.replace("_", "-").toLowerCase().startsWith("ko")) || null : null;
    root.classList.toggle("sin-voz", !voz);
  }

  buscaVoz();
  if (tts && tts.addEventListener) tts.addEventListener("voiceschanged", buscaVoz);

  function di(texto, boton) {
    if (!voz) return;
    tts.cancel();
    root.querySelectorAll(".suena").forEach((b) => b.classList.remove("suena"));
    const u = new SpeechSynthesisUtterance(texto.replace(/[~…]/g, " "));
    u.voice = voz;
    u.lang = "ko-KR";
    u.rate = 0.85;
    boton.classList.add("suena");
    u.onend = u.onerror = () => boton.classList.remove("suena");
    tts.speak(u);
  }

  function botonVoz(texto) {
    const b = el("button", "vi-voz");
    b.type = "button";
    b.dataset.voz = texto;
    b.setAttribute("aria-label", `Escucha ${texto}`);
    return b;
  }

  root.addEventListener("click", (e) => {
    const b = e.target.closest(".vi-voz");
    if (b) di(b.dataset.voz, b);
  });

  /* --- 2. Escenas ----------------------------------------------------------- */
  function escena(nombre) {
    if (tts) tts.cancel();
    root.dataset.fase = nombre;
    escenas.forEach((s) => {
      s.hidden = s.dataset.escena !== nombre;
    });
    const main = $("contenido");
    if (main.getBoundingClientRect().top < 0) main.scrollIntoView({ block: "start", behavior: "auto" });
  }

  function ponLugar(nombre) {
    lugar = LUGARES[nombre];
    root.querySelectorAll("[data-lugar]").forEach((n) => n.toggleAttribute("hidden", n.dataset.lugar !== nombre));
    $("vi-dialogo").setAttribute("aria-label", lugar.titulo);
  }

  // [A] Vuelo: papeles según el pasaporte
  function vuela(p) {
    pais = p;
    root.hidden = false;
    $("vi-pais").textContent = p.nombre;
    $("vi-papeles").replaceChildren(...window.VIAJE_PAPELES[p.entrada].map(([titulo, detalle]) => {
      const li = el("li");
      li.append(el("b", "", titulo), detalle);
      return li;
    }));
    escena("vuelo");
    $("vi-h-vuelo").focus({ preventScroll: true });
  }

  // [B] Dos filas
  function abreFila() {
    $("vi-aviso").replaceChildren();
    escena("fila");
    $("vi-h-fila").focus({ preventScroll: true });
  }

  function eligeFila(bien) {
    const aviso = $("vi-aviso");
    const texto = el("p");
    const palabra = el("b", "", bien ? "외국인" : "내국인");
    palabra.lang = "ko";
    texto.append(palabra, bien
      ? " = extranjeros. ¡Esta es tu fila! Busca esta palabra al llegar a Incheon."
      : " = nacionales. Esta fila es para coreanos. Prueba con el otro cartel.");
    aviso.replaceChildren(texto);
    $("vi-live").textContent = texto.textContent;
    if (bien) {
      const sigue = el("button", "b p", "Pasa a la cabina");
      sigue.type = "button";
      sigue.addEventListener("click", abreCabina);
      aviso.append(sigue);
      sigue.focus({ preventScroll: true });
      aviso.scrollIntoView({ block: "nearest", behavior: RM.matches ? "auto" : "smooth" });
    }
  }

  // [C] Cabina
  function abreCabina() {
    const otros = baraja(window.VIAJE_PAISES.filter((c) => c.id !== pais.id)).slice(0, 2);
    guion = window.VIAJE_GUION(pais, otros);
    paso = 0;
    jeong = INICIO;
    const tapa = $("vi-tapa");
    tapa.dataset.tone = pais.tapa;
    tapa.innerHTML = window.VIAJE.svgTapa(pais, "vi");
    $("vi-pasaporte").classList.remove("entregado");
    $("vi-polaroid").removeAttribute("data-foto");
    pintaCorazones(0);
    ponLugar("cabina");
    escena("cabina");
    pregunta();
  }

  function pintaCorazones(delta) {
    const caja = $("vi-corazones");
    caja.innerHTML = Array.from({ length: MAX }, (_, i) => {
      const cambia = (delta > 0 && i === jeong - 1) || (delta < 0 && i === jeong);
      return `<svg class="${i < jeong ? "lleno" : ""}${cambia ? " cambia" : ""}" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5 15.5 2.5 12 2.5 8.3A4.8 4.8 0 0 1 12 6.6a4.8 4.8 0 0 1 9.5 1.7c0 3.7-2.5 7.2-9.5 12.2Z"/></svg>`;
    }).join("");
    caja.setAttribute("aria-label", `Jeong: ${jeong} de ${MAX}`);
  }

  // Escribe la frase letra a letra; un clic en la caja la completa.
  let maquina = 0;
  let completa = null;

  function habla(ko, es, cara, alAcabar) {
    quien.className = "vi-quien";
    quien.innerHTML = lugar.quien;
    lugar.actor.dataset.cara = cara;
    vozLinea.dataset.voz = ko;
    escribe(ko, es, "ko", alAcabar);
  }

  // El viajero piensa en español: sin voz y con su propia etiqueta
  function piensa(texto, alAcabar) {
    quien.className = "vi-quien tu";
    quien.textContent = "Tú";
    lugar.actor.dataset.cara = "normal";
    escribe(texto, "", "es", alAcabar);
  }

  function escribe(texto, debajo, idioma, alAcabar) {
    const actor = lugar.actor;
    clearInterval(maquina);
    accion.replaceChildren();
    lineaKo.lang = idioma;
    lineaEs.textContent = "";
    lineaEs.hidden = !debajo;
    vozLinea.hidden = idioma !== "ko";
    $("vi-live").textContent = `${texto} ${debajo}`;
    lineaKo.focus({ preventScroll: true });

    completa = () => {
      clearInterval(maquina);
      completa = null;
      actor.classList.remove("habla");
      lineaKo.textContent = texto;
      lineaEs.textContent = debajo;
      alAcabar();
    };
    if (RM.matches) return completa();

    const letras = Array.from(texto);
    let n = 0;
    lineaKo.textContent = "";
    actor.classList.toggle("habla", idioma === "ko");
    maquina = setInterval(() => {
      n += 1;
      lineaKo.textContent = letras.slice(0, n).join("");
      if (n >= letras.length) completa();
    }, idioma === "ko" ? 45 : 25);
  }

  $("vi-caja").addEventListener("click", (e) => {
    if (completa && !e.target.closest("button")) completa();
  });

  function pregunta() {
    const p = guion[paso];
    habla(p.ko, p.es, p.tipo === "fin" ? "sonrisa" : "normal", () => {
      if (p.tipo === "huellas") return ponHuellas(p);
      if (p.tipo === "fin") return ponCierre("", "Recibe tu sello", final);
      ponOpciones(p);
    });
  }

  function ponOpciones(p, alElegir = (o) => responde(p, o)) {
    const ul = el("ul", "vi-opciones");
    (p.mezcla ? baraja(p.opciones) : p.opciones).forEach((o) => {
      const li = el("li");
      const b = el("button");
      b.type = "button";
      const ko = el("b", "", o.ko);
      ko.lang = "ko";
      b.append(ko);
      if (o.es) b.append(el("span", "", o.es));
      b.disabled = Boolean(o.usada);
      b.addEventListener("click", () => alElegir(o));
      li.append(b, botonVoz(o.ko));
      ul.append(li);
    });
    accion.replaceChildren();
    if (p.pista) accion.append(el("p", "vi-pista", p.pista));
    accion.append(ul);
  }

  function responde(p, o) {
    if (tts) tts.cancel();
    const antes = jeong;
    jeong = Math.max(0, Math.min(MAX, jeong + o.jeong));
    pintaCorazones(jeong - antes);
    if (p.id === "pasaporte") $("vi-pasaporte").classList.add("entregado");
    if (o.foto) {
      if (!RM.matches) $("vi-flash").animate([{ opacity: 1 }, { opacity: 0 }], { duration: 600, easing: "ease-out" });
      $("vi-polaroid").dataset.foto = o.foto;
    }
    habla(o.rKo, o.rEs, o.cara, () => {
      if (jeong === 0) return ponCierre(o.tip, "Continúa", salita);
      ponCierre(o.tip, "Sigue", siguiente);
    });
  }

  function ponCierre(tip, textoBoton, accionBoton) {
    const caja = el("div", "vi-cierre");
    if (tip) caja.append(el("p", "vi-tip", tip));
    const b = el("button", "b p", textoBoton);
    b.type = "button";
    b.addEventListener("click", accionBoton);
    caja.append(b);
    accion.replaceChildren(caja);
  }

  function siguiente() {
    paso += 1;
    pregunta();
  }

  // Sin 정 no hay sello: se repite la misma pregunta con dos corazones
  function salita() {
    habla("잠시 이쪽으로 오세요.", "Acompáñeme un momento, por favor.", "duda", () => {
      ponCierre("Te quedaste sin 정. Te sientan en una salita, respiras hondo y el oficial Han te da otra oportunidad.", "Inténtalo otra vez", () => {
        jeong = INICIO;
        pintaCorazones(0);
        pregunta();
      });
    });
  }

  /* --- 3. Huellas: mantener pulsado ----------------------------------------- */
  const HUELLA = `<svg viewBox="0 0 56 72" aria-hidden="true"><path d="M8 50V30a20 20 0 0 1 40 0v14M16 60V31a12 12 0 0 1 24 0v22M24 66V31a4 4 0 0 1 8 0v33M40 62v-2M48 54v-2M8 60v-2"/></svg>`;

  function ponHuellas(p) {
    const ESPERA = 1400;
    const b = el("button", "vi-huella");
    b.type = "button";
    b.style.setProperty("--espera", `${ESPERA}ms`);
    b.innerHTML = `${HUELLA}<span>Mantén pulsado</span>${HUELLA}`;
    let reloj = 0;
    let conTeclado = false;
    let hecho = false;

    const listo = () => {
      if (hecho) return;
      hecho = true;
      clearTimeout(reloj);
      habla(p.listo.ko, p.listo.es, "sonrisa", () => ponCierre(p.listo.tip, "Sigue", siguiente));
    };
    const pon = () => {
      if (hecho || b.classList.contains("puesta")) return;
      b.classList.add("puesta");
      reloj = setTimeout(listo, ESPERA);
    };
    const suelta = () => {
      if (hecho || !b.classList.contains("puesta")) return;
      clearTimeout(reloj);
      b.classList.remove("puesta");
      lineaKo.textContent = p.soltar.ko;
      lineaEs.textContent = p.soltar.es;
      vozLinea.dataset.voz = p.soltar.ko;
      $("vi-live").textContent = `${p.soltar.ko} ${p.soltar.es}`;
    };

    b.addEventListener("pointerdown", (e) => {
      if (e.button) return;
      b.setPointerCapture(e.pointerId);
      pon();
    });
    b.addEventListener("pointerup", suelta);
    b.addEventListener("pointercancel", suelta);
    b.addEventListener("contextmenu", (e) => e.preventDefault());
    b.addEventListener("keydown", (e) => {
      if (e.key !== " " && e.key !== "Enter") return;
      e.preventDefault();
      conTeclado = true;
      pon();
    });
    b.addEventListener("keyup", suelta);
    b.addEventListener("blur", suelta);
    // Lectores de pantalla: activan con un clic sin puntero ni tecla
    b.addEventListener("click", (e) => {
      if (e.detail === 0 && !conTeclado) listo();
    });
    accion.replaceChildren(b);
  }

  /* --- 4. Sello y resumen --------------------------------------------------- */
  function final() {
    const hoy = new Date();
    const dd = (n) => String(n).padStart(2, "0");
    $("vi-fecha").textContent = `${hoy.getFullYear()}.${dd(hoy.getMonth() + 1)}.${dd(hoy.getDate())}`;

    const comentario = jeong === MAX
      ? "El oficial Han sigue sonriendo."
      : jeong >= 3 ? "Pasaste sin problemas." : "Pasaste, pero sudando un poco.";
    $("vi-resultado").textContent = `Terminaste con ${jeong} de ${MAX} corazones de 정. ${comentario}`;

    const frases = [{ ko: "외국인", es: "Extranjeros" }, ...guion.filter((p) => p.frase).map((p) => p.frase)];
    ponFrases($("vi-frases"), frases);

    escena("final");
    $("vi-h-final").focus({ preventScroll: true });
    if (RM.matches) return;

    const golpe = { duration: 260, delay: 500, easing: "cubic-bezier(.6,0,1,.6)", fill: "backwards" };
    $("vi-sello").animate([{ transform: "scale(2.6)", opacity: 0 }, { transform: "scale(1)", opacity: 1 }], golpe);
    root.querySelector(".vi-pagina").animate(
      [{ transform: "none" }, { transform: "translateY(8px) rotate(.6deg)" }, { transform: "translateY(-3px)" }, { transform: "none" }],
      { duration: 260, delay: 750 });
    $("vi-kwang").animate(
      [{ visibility: "visible", transform: "scale(.6) rotate(8deg)", opacity: 1 }, { visibility: "visible", transform: "scale(1) rotate(8deg)", opacity: 1, offset: 0.15 }, { visibility: "visible", transform: "scale(1) rotate(8deg)", opacity: 1, offset: 0.75 }, { visibility: "visible", transform: "scale(1.1) rotate(8deg)", opacity: 0 }],
      { duration: 1200, delay: 750 });
  }

  function ponFrases(ul, frases) {
    ul.replaceChildren(...frases.map((f) => {
      const li = el("li");
      const texto = el("p");
      const ko = el("b", "", f.ko);
      ko.lang = "ko";
      texto.append(ko, f.es);
      li.append(texto, botonVoz(f.ko));
      return li;
    }));
  }

  /* --- 5. Información y parada ---------------------------------------------- */
  const INFO = window.VIAJE_GUION_INFO;
  let orden = [];
  let probadas = new Set();

  function abreInfo() {
    orden = baraja(INFO.opciones);
    probadas = new Set();
    $("vi-tablon-iata").textContent = pais.iata;
    $("vi-tablon-ciudad").textContent = pais.ciudad;
    pintaCorazones(0);
    ponLugar("info");
    escena("cabina");
    preguntaInfo();
  }

  // Enciende el cartel del lugar por el que se pregunta; "bus" también trae el autobús
  function senala(id) {
    $("vi-teatro").dataset.senal = id;
  }

  function preguntaInfo() {
    senala("");
    piensa(INFO.piensa, () => {
      const opciones = orden.map((o) => ({ ...o, usada: probadas.has(o.id), es: probadas.has(o.id) ? o.es : "" }));
      ponOpciones({ pista: INFO.pista, opciones }, respondeInfo);
    });
  }

  function respondeInfo({ id }) {
    if (tts) tts.cancel();
    const o = INFO.opciones.find((x) => x.id === id);
    const antes = jeong;
    if (o.bien && !probadas.size) jeong = Math.min(MAX, jeong + 1);
    pintaCorazones(jeong - antes);
    probadas.add(id);
    senala(id);
    habla(o.rKo, o.rEs, o.cara, () => {
      if (o.bien) ponCierre(o.tip, "Ve a la parada", parada);
      else ponCierre(o.tip, "Pregunta otra vez", preguntaInfo);
    });
  }

  function parada() {
    ponFrases($("vi-frases-info"), INFO.opciones);
    escena("parada");
    $("vi-h-parada").focus({ preventScroll: true });
  }

  /* --- 6. Eventos ----------------------------------------------------------- */
  $("vi-aterriza").addEventListener("click", abreFila);
  root.querySelectorAll("[data-fila]").forEach((b) => b.addEventListener("click", () => eligeFila(b.dataset.fila === "bien")));
  $("vi-repite").addEventListener("click", abreCabina);
  $("vi-sal").addEventListener("click", abreInfo);
  $("vi-repite-info").addEventListener("click", abreInfo);
  $("vi-otro").addEventListener("click", () => {
    if (tts) tts.cancel();
    root.hidden = true;
    window.VIAJE.vuelveAlEscritorio();
  });

  window.VIAJE.vuela = vuela;
})();
