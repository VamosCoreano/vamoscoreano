/* ==========================================================================
   js/viaje-guion.js — Guion de la entrevista en Incheon (solo textos, sin lógica)
   - Cada paso: lo que dice el oficial (ko/es) + opciones. Todo cambia según el pasaporte.
   - jeong: +1 | 0 | -1 · cara: normal | sonrisa | duda | sorpresa | rubor
   - tipo: "opciones" (por defecto) | "huellas" | "fin"
   - frase: lo que el viajero se lleva en la lista final
   ========================================================================== */
(function () {
  "use strict";

  const ESTANCIA = {
    "90": { ko: "최대 구십 일입니다.", es: "Como máximo, 90 días.", tip: "Con tu pasaporte puedes quedarte hasta 90 días sin visa." },
    "30": { ko: "최대 삼십 일입니다.", es: "Como máximo, 30 días.", tip: "Con tu pasaporte puedes quedarte hasta 30 días sin visa. Ojo: muchos países vecinos tienen 90." },
    "3m": { ko: "최대 삼 개월입니다.", es: "Como máximo, 3 meses.", tip: "Con tu pasaporte puedes quedarte hasta 3 meses sin visa." },
    "": { ko: "비자를 확인하겠습니다.", es: "Voy a revisar su visa.", tip: "Con tu pasaporte, el tiempo máximo es el que indique tu visa." }
  };

  const NUMEROS = "Con 일 (días) usa los números sinocoreanos: 일, 이, 삼… Por eso es 이십 일 y no 스무 일.";
  const DIRECCION = "Ten a mano el nombre y la dirección de tu alojamiento. Mejor si también los llevas en coreano.";

  // Papeles antes de volar. Comprobado el 30-12-2026: k-eta.go.kr y english.visitkorea.or.kr
  const TARJETA = ["e-Arrival Card", "Complétala en línea durante los 3 días antes de llegar."];
  window.VIAJE_PAPELES = {
    exento: [["Sin K-ETA", "Tu pasaporte está exento hasta el 31 de diciembre de 2027."], TARJETA],
    keta: [["K-ETA", "Tu pasaporte la necesita. Solicítala en línea antes del vuelo."], ["Sin e-Arrival Card", "Si tienes la K-ETA aprobada, no hace falta."]],
    visa: [["Visa", "Tu pasaporte la necesita. Pregunta en la embajada de Corea."], TARJETA]
  };

  window.VIAJE_GUION = (pais, otros) => {
    const max = ESTANCIA[pais.estancia];
    const tipPais = `${pais.nombre} en coreano es ${pais.ko}. Añade 에서 왔어요 y ya dices de dónde vienes.`;

    return [
      {
        id: "pasaporte",
        ko: "안녕하세요. 여권 주세요.",
        es: "Hola. Su pasaporte, por favor.",
        pista: "Cada buena respuesta suma 정, el cariño que nace entre las personas.",
        opciones: [
          { ko: "네, 여기요.", es: "Sí, aquí tiene. (Se lo das con las dos manos)", jeong: 1, cara: "sonrisa", rKo: "감사합니다.", rEs: "Gracias.",
            tip: "Entrega las cosas con las dos manos. En Corea es una muestra de respeto." },
          { ko: "잠깐만요…", es: "Un momento… (Está en el fondo de la mochila)", jeong: 0, cara: "normal", rKo: "천천히 하세요.", rEs: "Con calma.",
            tip: "잠깐만요 sirve para casi todo: pedir un momento, abrirte paso o bajar del metro." },
          { ko: "사진 있어요.", es: "Tengo una foto. (Le enseñas el celular)", jeong: -1, cara: "duda", rKo: "여권 원본이 필요합니다.", rEs: "Necesito el pasaporte original.",
            tip: "Una foto del pasaporte no sirve para entrar. Lleva el original siempre a mano en el aeropuerto." }
        ],
        frase: { ko: "네, 여기요.", es: "Sí, aquí tiene." }
      },
      {
        id: "pais",
        ko: "어느 나라에서 오셨어요?",
        es: "¿De qué país viene?",
        pista: "Una de estas respuestas es tu país. Escúchalas y encuéntralo.",
        mezcla: true,
        opciones: [
          { ko: `${pais.ko}에서 왔어요.`, es: "", jeong: 1, cara: "sonrisa", rKo: `아, ${pais.ko}! 멀리서 오셨네요.`, rEs: `¡Ah, ${pais.nombre}! Viene de lejos.`, tip: tipPais },
          ...otros.map((o) => ({ ko: `${o.ko}에서 왔어요.`, es: "", jeong: -1, cara: "duda", rKo: `어… 여권에는 ${pais.ko}인데요?`, rEs: `Eh… En su pasaporte dice ${pais.nombre}. (Dijiste ${o.nombre})`, tip: tipPais }))
        ],
        frase: { ko: `${pais.ko}에서 왔어요.`, es: `Vengo de ${pais.nombre}.` }
      },
      {
        id: "motivo",
        ko: "한국에는 무슨 일로 오셨어요?",
        es: "¿Cuál es el motivo de su viaje?",
        opciones: [
          { ko: "여행하러 왔어요.", es: "Vengo de viaje.", jeong: 1, cara: "sonrisa", rKo: "네, 좋습니다.", rEs: "Muy bien.",
            tip: "Verbo + (으)러 왔어요 = «vine a…». Con 여행하러 왔어요 respondes corto y claro." },
          { ko: "일하러 왔어요.", es: "Vengo a trabajar.", jeong: -1, cara: "duda", rKo: "취업 비자 있으세요?", rEs: "¿Tiene visa de trabajo?",
            tip: "Si entras como turista, no puedes trabajar. Para eso necesitas otra visa." },
          { ko: "사랑을 찾으러 왔어요.", es: "Vengo a buscar el amor.", jeong: 1, cara: "rubor", rKo: "…관광이라고 적겠습니다.", rEs: "…Voy a poner «turismo».",
            tip: "Aquí suma puntos. En una entrevista de verdad, mejor sin bromas." }
        ],
        frase: { ko: "여행하러 왔어요.", es: "Vengo de viaje." }
      },
      {
        id: "dias",
        ko: "며칠 동안 계실 거예요?",
        es: "¿Cuántos días se va a quedar?",
        opciones: [
          { ko: "이십 일이요.", es: "Veinte días.", jeong: 1, cara: "sonrisa", rKo: "이십 일, 알겠습니다.", rEs: "Veinte días, entendido.", tip: NUMEROS },
          { ko: "스무 일이요.", es: "Veinte días.", jeong: 0, cara: "normal", rKo: "아, 이십 일이요?", rEs: "Ah, ¿veinte días?", tip: NUMEROS },
          { ko: "영원히요.", es: "Para siempre.", jeong: -1, cara: "sorpresa", rKo: max.ko, rEs: max.es, tip: max.tip }
        ],
        frase: { ko: "이십 일이요.", es: "Veinte días." }
      },
      {
        id: "alojamiento",
        ko: "어디에서 지내세요?",
        es: "¿Dónde se va a alojar?",
        opciones: [
          { ko: "명동에 있는 호텔이요.", es: "En un hotel en Myeongdong.", jeong: 1, cara: "sonrisa", rKo: "네, 확인했습니다.", rEs: "Bien, confirmado.", tip: DIRECCION },
          { ko: "친구 집이요.", es: "En casa de un amigo.", jeong: 0, cara: "normal", rKo: "주소 아세요?", rEs: "¿Sabe la dirección?", tip: DIRECCION },
          { ko: "아직 몰라요.", es: "Todavía no sé.", jeong: -1, cara: "duda", rKo: "주소가 필요합니다.", rEs: "Necesito una dirección.", tip: DIRECCION }
        ],
        frase: { ko: "명동에 있는 호텔이요.", es: "En un hotel en Myeongdong." }
      },
      {
        id: "huellas",
        tipo: "huellas",
        ko: "양쪽 검지를 올려 주세요.",
        es: "Ponga los dos dedos índices aquí.",
        soltar: { ko: "조금만 더요.", es: "Un poquito más." },
        listo: { ko: "네, 됐습니다.", es: "Sí, ya está.", tip: "A los visitantes extranjeros de 17 años o más les toman las huellas y una foto." }
      },
      {
        id: "foto",
        ko: "카메라를 봐 주세요.",
        es: "Mire a la cámara, por favor.",
        opciones: [
          { ko: "김치~!", es: "(Sonríes con todos los dientes)", jeong: 1, cara: "sonrisa", foto: "sonrisa", rKo: "안 웃으셔도 됩니다.", rEs: "No hace falta sonreír.",
            tip: "En Corea se dice 김치 al sacar una foto, como «whisky»." },
          { ko: "네.", es: "Sí. (Cara de pasaporte)", jeong: 0, cara: "normal", foto: "seria", rKo: "좋습니다.", rEs: "Muy bien.",
            tip: "En las fotos con amigos di 김치. Es el «whisky» coreano." }
        ],
        frase: { ko: "김치~!", es: "¡Whisky! (para las fotos)" }
      },
      {
        id: "fin",
        tipo: "fin",
        ko: "다 됐습니다. 즐거운 여행 하세요!",
        es: "Ya está todo. ¡Disfrute el viaje!"
      }
    ];
  };

  // Mostrador de información: la misma pregunta con tres lugares. La traducción (es)
  // solo aparece después de elegir. Buses de Incheon: según airport.kr y airportlimousine.co.kr (30-12-2026).
  window.VIAJE_GUION_INFO = {
    piensa: "Tengo que tomar el autobús. ¿A\u00a0dónde voy?",
    pista: "Pregunta en información. Si dudas, mira los carteles de arriba.",
    opciones: [
      { id: "bus", bien: true, cara: "sonrisa",
        ko: "버스정류장이 어디에 있어요?", es: "¿Dónde está la parada de autobús?",
        rKo: "버스정류장은 밖에 있어요. 저쪽으로 나가세요.", rEs: "La parada está afuera. Salga por allí.",
        tip: "Terminal 1: los buses salen afuera, en el 1층 (a nivel de calle). Terminal 2: en el B1. Compra el boleto antes de subir." },
      { id: "metro", cara: "normal",
        ko: "지하철이 어디에 있어요?", es: "¿Dónde está el metro?",
        rKo: "지하철은 지하 1층에 있어요.", rEs: "El metro está en el primer sótano.",
        tip: "지하철 es el metro. Tú buscas el autobús: 버스." },
      { id: "comida", cara: "duda",
        ko: "식당이 어디에 있어요?", es: "¿Dónde está el restaurante?",
        rKo: "식당은 저쪽에 있어요. 배고프세요?", rEs: "El restaurante está por allí. ¿Tiene hambre?",
        tip: "식당 es un restaurante. La comida puede esperar: tú buscas el 버스." }
    ]
  };
})();
