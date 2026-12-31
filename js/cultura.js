/* js/cultura.js — Serie de Cultura (문화 시리즈 공용)
   페이지의 #cu-data(JSON)를 읽어 맞히기, 문장 완성, 확인 문제를 그린다. 아무것도 저장하지 않는다. */
(function () {
  "use strict";

  const source = document.getElementById("cu-data");
  if (!source) return;
  const data = JSON.parse(source.textContent);

  /* 태그를 만든다. 문자열 속 한글에는 lang="ko" 를 붙인다 */
  function el(tag, props, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    children.flat().forEach(child => {
      if (typeof child !== "string") return node.append(child);
      child.split(/([가-힣]+(?:[ .,]+[가-힣]+)*)/).forEach((part, i) => {
        if (!part) return;
        if (i % 2 === 0) return node.append(part);
        const ko = document.createElement("span");
        ko.lang = "ko";
        ko.textContent = part;
        node.append(ko);
      });
    });
    return node;
  }

  /* 선택지를 그리고, 하나를 고르면 정답을 보여 준다 */
  function options(item, onAnswer) {
    const buttons = item.opciones.map((text, i) => {
      const button = el("button", { type: "button", className: "cu-op" }, el("span", {}, text));
      button.addEventListener("click", () => {
        buttons.forEach((b, j) => {
          b.disabled = true;
          const mark = j === item.correcta ? "Correcta" : j === i ? "Tu respuesta" : "";
          if (!mark) return;
          b.classList.add(j === item.correcta ? "is-ok" : "is-mal");
          b.append(el("span", { className: "cu-marca" }, mark));
        });
        onAnswer(i === item.correcta);
      });
      return button;
    });
    return el("div", { className: "cu-opciones" }, buttons);
  }

  function answerBox() {
    const box = el("div", { className: "cu-respuesta" });
    box.setAttribute("role", "status");
    return box;
  }

  /* [1] 먼저 맞히기 */
  function mountGuess(root) {
    const answer = answerBox();
    root.append(options(data.adivina, ok => {
      answer.append(
        el("strong", {}, ok ? "¡Exacto!" : "Casi."),
        el("p", {}, ok ? data.adivina.bien : data.adivina.mal)
      );
    }), answer);
  }

  /* [6] 문장 완성: 음식과 을/를 고르기 */
  function mountSentence(root) {
    const { antes, despues, es, pista, enlace, comidas } = data.frase;
    let food = comidas[0];

    const foodSlot = el("span", { className: "cu-comida" });
    const gap = el("span", { className: "cu-hueco" });
    const sentence = el("p", { className: "cu-oracion", lang: "ko" }, foodSlot, gap);
    foodSlot.before(antes + " ");
    gap.after(" " + despues);

    const answer = answerBox();
    const hasFinal = word => (word.charCodeAt(word.length - 1) - 0xac00) % 28 !== 0;

    const particles = ["을", "를"].map(p => {
      const button = el("button", { type: "button", className: "cu-chip" }, p);
      button.addEventListener("click", () => {
        const right = hasFinal(food.ko) ? "을" : "를";
        const ok = p === right;
        gap.textContent = ok ? right : "?";
        particles.forEach(b => b.setAttribute("aria-pressed", String(ok && b === button)));
        answer.replaceChildren(
          el("strong", {}, ok ? "¡Muy bien!" : "Prueba con la otra."),
          el("p", {}, ok
            ? es.replace("{}", food.es)
            : `${food.ko} termina en ${hasFinal(food.ko) ? "consonante" : "vocal"}. ${pista}`)
        );
      });
      return button;
    });

    const chips = comidas.map(c => {
      const chip = el("button", { type: "button", className: "cu-chip" }, `${c.ko} · ${c.es}`);
      chip.addEventListener("click", () => choose(c));
      return chip;
    });

    function choose(c) {
      food = c;
      foodSlot.textContent = c.ko;
      gap.textContent = "?";
      answer.replaceChildren();
      chips.forEach((chip, i) => chip.setAttribute("aria-pressed", String(comidas[i] === c)));
      particles.forEach(b => b.setAttribute("aria-pressed", "false"));
    }

    root.append(
      el("div", { className: "cu-chips" }, chips),
      sentence,
      el("div", { className: "cu-particulas" }, particles,
        el("a", { className: "cu-link", href: enlace.href }, enlace.texto)),
      answer
    );
    choose(food);
  }

  /* [7] 확인 문제 */
  function mountQuiz(root) {
    const items = data.prueba;
    let hits = 0;

    function show(n, focus) {
      const item = items[n];
      const answer = answerBox();
      const question = el("p", { className: "cu-pregunta", tabIndex: -1 }, item.pregunta);
      root.replaceChildren(
        el("p", { className: "cu-paso" }, `Pregunta ${n + 1} de ${items.length}`),
        question,
        options(item, ok => {
          if (ok) hits++;
          const last = n + 1 === items.length;
          const next = el("button", { type: "button", className: "b p" }, last ? "Mira tu resultado" : "Continúa");
          next.addEventListener("click", () => (last ? finish() : show(n + 1, true)));
          answer.append(
            el("strong", {}, ok ? "¡Correcto!" : "Todavía no."),
            el("p", {}, item.porque),
            next
          );
        }),
        answer
      );
      if (focus) question.focus({ preventScroll: true });
    }

    function finish() {
      const title = el("p", { className: "cu-pregunta", tabIndex: -1 }, `Acertaste ${hits} de ${items.length}`);
      const again = el("button", { type: "button", className: "b" }, "Repite la prueba");
      again.addEventListener("click", () => {
        hits = 0;
        show(0, true);
      });
      root.replaceChildren(title, again);
      title.focus({ preventScroll: true });
    }

    show(0, false);
  }

  const mount = (selector, fn) => {
    const root = document.querySelector(selector);
    if (root) fn(root);
  };
  mount("[data-cu-guess]", mountGuess);
  mount("[data-cu-frase]", mountSentence);
  mount("[data-cu-quiz]", mountQuiz);
})();
