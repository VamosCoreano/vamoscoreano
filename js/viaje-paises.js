/* ==========================================================================
   js/viaje-paises.js — 18 países de «Viaja a Corea»: tapa, textos, aeropuerto y emblema
   - Los emblemas son dibujos propios (200×200). NO son los escudos oficiales, a propósito.
   - Clases: n = solo línea · t = línea fina · g = línea gruesa · f = relleno
   - entrada: "exento" (sin K-ETA hasta 31-12-2027) | "keta" (K-ETA obligatoria) | "visa"
   - estancia sin visa: "90" | "30" días | "3m" (3 meses). Fuente: k-eta.go.kr, comprobado el 30-12-2026
   - region: "MERCOSUR" | "COMUNIDAD ANDINA" | "AMÉRICA CENTRAL" | ""
   ========================================================================== */
(function () {
  "use strict";

  const rep = (n, fn) => Array.from({ length: n }, (_, i) => fn((360 / n) * i, i)).join("");
  const p = (d, c) => `<path${c ? ` class="${c}"` : ""} d="${d}"/>`;
  const dot = (x, y, r) => `<circle class="f" cx="${x}" cy="${y}" r="${r}"/>`;
  const oval = (x, y, rx, ry, a) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" transform="rotate(${a || 0} ${x} ${y})"/>`;
  const star = (x, y, r) => {
    const pts = Array.from({ length: 10 }, (_, i) => {
      const a = (Math.PI / 5) * i - Math.PI / 2;
      const q = i % 2 ? r * 0.42 : r;
      return `${(x + q * Math.cos(a)).toFixed(1)},${(y + q * Math.sin(a)).toFixed(1)}`;
    });
    return `<polygon class="f" points="${pts.join(" ")}"/>`;
  };
  const olas = (x, y, n) => p(`M${x} ${y}` + "q6 -8 12 0t12 0".repeat(n), "n");
  const espejo = (s) => `${s}<g transform="translate(200 0) scale(-1 1)">${s}</g>`;
  const hoja = (x, y, a, l) =>
    `<g transform="translate(${x} ${y}) rotate(${a})">${p(`M0 0Q${l / 2} ${-l * 0.42} ${l} 0Q${l / 2} ${l * 0.42} 0 0Z`)}${p(`M4 0H${l * 0.72}`, "n t")}</g>`;

  const EMBLEMAS = {
    // Sol radiante
    AR: rep(8, (a) => `<g transform="rotate(${a} 100 100)">${p("M91 70 100 24l9 46Z")}</g><g transform="rotate(${a + 22.5} 100 100)">${p("M94 68C86 56 106 48 97 32C114 44 100 56 106 68Z")}</g>`)
      + `<circle cx="100" cy="100" r="33"/><circle class="n t" cx="100" cy="100" r="24"/>`,

    // Puerta del Sol (Tiwanaku)
    BO: p("M40 50 46 46H152L160 52V92H40Z") + p("M46 92H154V154H46Z") + p("M70 154V102H130V154Z")
      + [-72, -36, 0, 36, 72].map((a) => `<g transform="rotate(${a} 100 154)">${p("M100 128V118", "n")}</g>`).join("") + p("M80 154a20 20 0 0 1 40 0Z", "f")
      + p("M84 88V66L92 56H108L116 66V88Z") + dot(94, 70, 3) + dot(106, 70, 3) + p("M93 80H107", "n t")
      + [50, 65, 124, 139].map((x) => [57, 74].map((y) => `<rect class="f" x="${x}" y="${y}" width="9" height="9"/>`).join("")).join("")
      + p("M28 158H172", "n") + p("M46 168H154", "n"),

    // Torres del Paine
    CL: p("M28 138 46 108l12 8 9-54 9-9 8 42 8 5 5-56 9-9 7 58 8 6 7-41 9 9 7 43 11-7 19 35Z")
      + p("M97 44 104 78l-7 12M67 62l6 28-6 14M125 58l5 26-6 16", "n t") + p("M36 150H164M52 162H148", "n") + star(152, 62, 13),

    // Rama de café
    CO: hoja(112, 92, -14, 54) + hoja(104, 100, -138, 52) + hoja(86, 126, 20, 56) + hoja(76, 134, -152, 44) + hoja(138, 60, -76, 28)
      + p("M54 160Q104 118 140 56", "n")
      + [[96, 112], [112, 114], [104, 128], [124, 78], [138, 86], [70, 146], [86, 150]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="9"/>` + dot(x + 2, y + 2, 2)).join(""),

    // Mariposa morfo
    CR: espejo(p("M104 92C116 46 158 36 170 54C176 82 148 110 106 106Z") + p("M105 108C138 106 154 124 144 144C134 160 110 146 104 120Z")
      + p("M110 98Q136 88 156 62M112 114Q130 120 136 138", "n t") + p("M102 78Q110 56 122 52", "n t")) + `<ellipse class="f" cx="100" cy="104" rx="5" ry="30"/>`,

    // Palma real y estrella
    CU: p("M95 162Q90 122 97 90H104Q110 122 107 162Z")
      + espejo(p("M101 90C120 70 148 72 160 88C140 80 122 84 101 90Z") + p("M101 90C122 86 146 98 150 122C136 102 122 96 101 90Z") + p("M101 90C106 66 128 48 148 52C130 62 116 74 101 90Z"))
      + star(100, 44, 14) + p("M52 164Q100 152 148 164", "n"),

    // Ballena jorobada (Samaná)
    DO: p("M82 150C90 122 88 106 78 94C54 88 38 72 34 50C62 50 88 56 100 78C112 56 138 50 166 50C162 72 146 88 122 94C112 106 110 122 118 150Z")
      + p("M100 78V96M52 60Q70 66 80 80M148 60Q130 66 120 80", "n t") + olas(28, 152, 6) + olas(52, 164, 4) + dot(62, 122, 4) + dot(138, 118, 4) + dot(148, 132, 3) + dot(54, 134, 3),

    // Tortuga de Galápagos
    EC: p("M78 126 74 152H98L100 126ZM136 126 140 152H162L158 126Z")
      + p("M72 124C56 122 54 104 48 98C42 88 24 90 26 104C28 114 40 112 42 122C46 136 58 138 74 134Z") + dot(36, 100, 2.6)
      + p("M60 128C60 80 92 58 114 60C146 62 166 92 166 128Z") + p("M94 86 114 76 134 86V106L114 116 94 106Z", "n t")
      + p("M94 86 78 80M134 86 152 82M94 106 78 126M134 106 148 126M114 76V60M114 116V128", "n t") + p("M52 128H172", "n") + p("M44 154H160", "n"),

    // Quetzal
    GT: p("M34 122Q100 108 166 124", "n") + p("M90 112C84 140 88 164 108 178C102 158 102 136 102 114Z") + p("M96 112C98 146 116 170 146 168C126 156 112 136 108 110Z")
      + p("M70 66C58 96 70 118 94 122C116 118 122 92 110 72C104 60 98 54 92 50Z") + p("M94 74C116 86 118 112 104 126C90 114 86 92 94 74Z")
      + `<circle cx="82" cy="56" r="16"/>` + p("M72 42Q82 28 98 38", "n") + p("M67 52 52 58 68 64Z", "f") + dot(79, 54, 3),

    // Pino y cinco estrellas
    HN: p("M98 112 76 98M103 126 126 112M98 142 70 130M103 98 122 84", "n") + p("M95 166 98 66H103L107 166Z")
      + oval(101, 62, 22, 13) + oval(70, 92, 20, 11, -8) + oval(130, 80, 19, 11, 8) + oval(64, 126, 19, 11, -8) + oval(134, 108, 20, 11, 8)
      + p("M48 168Q100 156 152 168", "n")
      + [-162, -126, -90, -54, -18].map((a) => star(100 + 76 * Math.cos((a * Math.PI) / 180), 102 + 76 * Math.sin((a * Math.PI) / 180), 9)).join(""),

    // Nopal
    MX: oval(100, 134, 24, 34) + oval(66, 100, 18, 27, -32) + oval(134, 100, 18, 27, 32) + oval(100, 76, 20, 28) + oval(48, 68, 11, 17, -20) + oval(152, 68, 11, 17, 20)
      + [[88, 48], [100, 43], [112, 48], [42, 49], [54, 49], [146, 49], [158, 49]].map(([x, y]) => dot(x, y, 5)).join("")
      + [[92, 120], [108, 128], [94, 144], [106, 152], [62, 92], [70, 108], [138, 92], [130, 108], [94, 68], [106, 80]].map(([x, y]) => dot(x, y, 2.4)).join("")
      + p("M48 168H152", "n"),

    // Isla de Ometepe
    NI: `<circle cx="138" cy="50" r="14"/>` + p("M88 132 128 84Q136 90 144 84L176 132Z") + p("M26 132 72 56Q80 62 88 56L132 132Z")
      + p("M72 74 62 104M88 74 100 110M80 78V98M136 100V116", "n t") + p("M30 144H170M44 156H156M66 168H134", "n"),

    // Barco en el Canal
    PA: p("M84 34H116V56H84Z") + p("M74 56H126V80H74ZM64 80H136V104H64Z") + p("M91 56V80M109 56V80M82 80V104M100 80V104M118 80V104", "n t") + p("M90 45H110", "n t")
      + p("M60 104H140L130 150Q100 164 70 150Z") + p("M100 104V156", "n t") + p("M28 92H46V152M172 92H154V152", "n") + olas(28, 164, 6),

    // Llama
    PE: p("M62 58C64 50 72 50 76 50L78 32 88 46 95 34 97 56C99 70 99 82 103 88C116 84 134 84 146 90C158 88 162 98 156 106C158 120 154 130 152 138V166H141L139 140C130 144 120 144 112 140L110 166H99L97 134C86 122 80 102 80 76L68 74C60 72 60 64 62 58Z")
      + dot(80, 60, 3) + p("M110 88C108 100 108 110 110 120H142C144 110 144 100 142 88", "n") + p("M110 104l8-7 8 7 8-7 8 7", "n t") + p("M114 120v9M126 120v9M138 120v9", "n t") + p("M70 168H160", "n"),

    // Encaje ñandutí
    PY: `<circle class="n t" cx="100" cy="100" r="76"/>`
      + rep(24, (a) => `<g transform="rotate(${a} 100 100)">${p("M100 78V44", "n t")}<circle class="n t" cx="100" cy="32" r="6"/></g>`)
      + rep(12, (a) => `<g transform="rotate(${a + 7.5} 100 100)"><ellipse class="t" cx="100" cy="62" rx="8" ry="15"/>${dot(100, 62, 2.4)}</g>`)
      + `<circle class="n t" cx="100" cy="100" r="58"/><circle cx="100" cy="100" r="24"/>` + rep(8, (a) => `<g transform="rotate(${a} 100 100)">${p("M100 96Q94 86 100 79Q106 86 100 96Z", "t")}</g>`),

    // Volcán, sol y mar
    SV: rep(16, (a) => (a <= 90 || a >= 270 ? `<g transform="rotate(${a} 100 66)">${p("M100 34V24", "n")}</g>` : "")) + `<circle cx="100" cy="66" r="22"/>`
      + p("M32 144 84 78Q92 84 100 78Q108 84 116 78L168 144Z") + p("M88 94 74 122M112 94 126 126M100 96V114", "n t") + olas(28, 156, 6) + olas(52, 168, 4),

    // Mate y bombilla
    UY: p("M88 156 82 172H118L112 156Z") + p("M108 86 132 40 152 34", "n g") + p("M64 92C52 128 70 162 100 162C130 162 148 128 136 92Z")
      + p("M66 82Q100 62 134 82Z") + `<rect x="58" y="80" width="84" height="16" rx="8"/>` + p("M62 122Q100 136 138 122M66 136Q100 150 134 136", "n t") + p("M108 78 114 66", "n g"),

    // Salto Ángel
    VE: p("M26 146 46 112 50 60H66L70 50H92L95 58H114L118 46H142L146 56H152L156 112 174 146Z")
      + p("M46 112 62 104 74 114 96 106M112 106 126 114 140 103 156 112", "n") + p("M62 70V90M80 62V76M80 84V96M130 58V80M142 68V90M130 90V98", "n t")
      + p("M101 58 99 146H111L108 58Z", "f") + [38, 56, 74, 128, 146, 164].map((x) => p(`M${x} 126l11 26h-22Z`)).join("")
      + p("M84 152Q105 140 126 152Q105 164 84 152Z") + p("M54 166H146", "n")
  };

  window.VIAJE_PAISES = [
    { id: "AR", nombre: "Argentina", ko: "아르헨티나", entrada: "keta", estancia: "90", tapa: "azul", region: "MERCOSUR", titulo: ["REPÚBLICA ARGENTINA"], iata: "EZE", ciudad: "Buenos Aires" },
    { id: "BO", nombre: "Bolivia", ko: "볼리비아", entrada: "visa", estancia: "", tapa: "granate", region: "COMUNIDAD ANDINA", titulo: ["ESTADO PLURINACIONAL", "DE BOLIVIA"], iata: "VVI", ciudad: "Santa Cruz" },
    { id: "CL", nombre: "Chile", ko: "칠레", entrada: "exento", estancia: "90", tapa: "turquesa", region: "", titulo: ["REPÚBLICA DE CHILE"], iata: "SCL", ciudad: "Santiago" },
    { id: "CO", nombre: "Colombia", ko: "콜롬비아", entrada: "exento", estancia: "90", tapa: "granate", region: "COMUNIDAD ANDINA", titulo: ["REPÚBLICA DE", "COLOMBIA"], iata: "BOG", ciudad: "Bogotá" },
    { id: "CR", nombre: "Costa Rica", ko: "코스타리카", entrada: "keta", estancia: "90", tapa: "azul", region: "", titulo: ["REPÚBLICA DE", "COSTA RICA"], iata: "SJO", ciudad: "San José" },
    { id: "CU", nombre: "Cuba", ko: "쿠바", entrada: "visa", estancia: "", tapa: "azul", region: "", titulo: ["REPÚBLICA DE CUBA"], iata: "HAV", ciudad: "La Habana" },
    { id: "EC", nombre: "Ecuador", ko: "에콰도르", entrada: "keta", estancia: "90", tapa: "granate", region: "COMUNIDAD ANDINA", titulo: ["REPÚBLICA DEL", "ECUADOR"], iata: "UIO", ciudad: "Quito" },
    { id: "SV", nombre: "El Salvador", ko: "엘살바도르", entrada: "keta", estancia: "90", tapa: "azul", region: "AMÉRICA CENTRAL", titulo: ["REPÚBLICA DE", "EL SALVADOR"], iata: "SAL", ciudad: "San Salvador" },
    { id: "GT", nombre: "Guatemala", ko: "과테말라", entrada: "keta", estancia: "90", tapa: "azul", region: "AMÉRICA CENTRAL", titulo: ["REPÚBLICA DE", "GUATEMALA"], iata: "GUA", ciudad: "Ciudad de Guatemala" },
    { id: "HN", nombre: "Honduras", ko: "온두라스", entrada: "keta", estancia: "30", tapa: "azul", region: "AMÉRICA CENTRAL", titulo: ["REPÚBLICA DE", "HONDURAS"], iata: "XPL", ciudad: "Tegucigalpa" },
    { id: "MX", nombre: "México", ko: "멕시코", entrada: "exento", estancia: "3m", tapa: "verde", region: "", titulo: ["ESTADOS UNIDOS", "MEXICANOS"], iata: "MEX", ciudad: "Ciudad de México" },
    { id: "NI", nombre: "Nicaragua", ko: "니카라과", entrada: "keta", estancia: "90", tapa: "azul", region: "AMÉRICA CENTRAL", titulo: ["REPÚBLICA DE", "NICARAGUA"], iata: "MGA", ciudad: "Managua" },
    { id: "PA", nombre: "Panamá", ko: "파나마", entrada: "keta", estancia: "90", tapa: "azul", region: "", titulo: ["REPÚBLICA DE PANAMÁ"], iata: "PTY", ciudad: "Ciudad de Panamá" },
    { id: "PY", nombre: "Paraguay", ko: "파라과이", entrada: "keta", estancia: "30", tapa: "azul", region: "MERCOSUR", titulo: ["REPÚBLICA DEL", "PARAGUAY"], iata: "ASU", ciudad: "Asunción" },
    { id: "PE", nombre: "Perú", ko: "페루", entrada: "keta", estancia: "90", tapa: "granate", region: "COMUNIDAD ANDINA", titulo: ["REPÚBLICA DEL PERÚ"], iata: "LIM", ciudad: "Lima" },
    { id: "DO", nombre: "República Dominicana", ko: "도미니카 공화국", entrada: "keta", estancia: "90", tapa: "azul", region: "", titulo: ["REPÚBLICA DOMINICANA"], iata: "SDQ", ciudad: "Santo Domingo" },
    { id: "UY", nombre: "Uruguay", ko: "우루과이", entrada: "keta", estancia: "90", tapa: "azul", region: "MERCOSUR", titulo: ["REPÚBLICA ORIENTAL", "DEL URUGUAY"], iata: "MVD", ciudad: "Montevideo" },
    { id: "VE", nombre: "Venezuela", ko: "베네수엘라", entrada: "keta", estancia: "90", tapa: "azul", region: "MERCOSUR", titulo: ["REPÚBLICA BOLIVARIANA", "DE VENEZUELA"], iata: "CCS", ciudad: "Caracas" }
  ].map((pais) => ({ ...pais, emblema: EMBLEMAS[pais.id] }));
})();
