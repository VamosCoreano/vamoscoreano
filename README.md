# [VAMOS COREANO: BRAND & WEB BLUEPRINT v1.0 - 2026.10]

## Principios de Diseño
### 1. One Action, One Screen
En una pantalla, no hables de dos cosas a la vez. Mantén un solo objetivo claro por sección(pantalla)
### 2. White Space (Espacio en blanco)
No llenes la pantalla con demasiado texto. Deja que el diseño respire para guiar la atención del usuario.
### 3. Micro-interactions
Cada detalle importa. Un sutil efecto de glow, fade, textura y movimiento fluido hace que la página se sienta premium.
### 4. Restricción de color
Para mantener la consistencia visual, utilizaremos estrictamente solo 12 colores en toda la página:
   #### 1. Surfaces
      #F8FAFC; /* 01. Main Background & Dark Headline */
      #FFFFFF; /* 02. Light Card */
      #090D16; /* 03. Dark Background */
      #131B2E; /* 04. Dark Card */
   #### 2. Neutrals */
      #0F172A; /* 05. Primary Dark Ink */
      #475569; /* 06. Light Subtext */
      #94A3B8; /* 07. Dark Subtext */
      #E2E8F0; /* 08. Hairline Border  */
   #### 3. Brand & Accents
      #2563EB; /* 09. Brand Blue */
      #60A5FA; /* 10. Dark Mode Brand */
      #F97316; /* 11. Primary Orange */
      #FF3B5C; /* 12. Point Coral */
   #### 4.Reglas
      1. Salvo en token.css, queda estrictamente prohibido codificar colores o usar variables con el prefijo --p-.
### 5. Jerarquía Tipográfica
2 tipografías
  Bricolage Grotesque
  Pretendard
Define 6 tamaños exactos
  hero-impact: 5rem
  hero: 3rem
  title: 2rem
  subtitle: 1.25rem
  body: 1rem
  micro: 0.875rem
### 6.  Reutilización de Componentes
Nunca inventes un diseño nuevo para cada página. Crea un "kit básico" (botón principal, tarjeta de curso) en css y úsalo como piezas de Lego.
### 7. Tono y Voz
Todos los mandatos deben dirigirse de "tú". Los botones siempre deben comenzar con un verbo de acción directa. Y siempre no soy yo. SOMOS NOSOTROS.
E.j.:
⁠Descubre el curso⁠ (O)
⁠Enviar⁠ (X) ➔ Envía (O)
⁠Únete a la comunidad⁠ (O).
Conocer (X) -> conoce (O) 
### 8. Sistema de Espaciado 8pt
Regla: Todos los márgenes y paddings deben ser múltiplos de 8 (8px, 16px, 24px, 32px, 48px, 64px).
### 9. Reglas Globales de UX/UI
Navegación Móvil: Se utiliza una cápsula flotante al estilo Stripe + una hoja expansiva a pantalla completa (stripe-sheet).
Política de Modo Oscuro: El interruptor (toggle) de modo oscuro/claro solo se habilita en la versión de escritorio (>760px). En dispositivos móviles, se impone el Modo Claro
### 10. Sistema de Puntos de Quiebre (Breakpoints)
Para mantener una consistencia visual impecable y un código limpio, utilizaremos estrictamente solo 2 puntos de quiebre (breakpoints) en todo el proyecto:
   1. `960px` (Tablet, GNB y Tarjetas Complejas):
  Compacta el espaciado del GNB (6 elementos) y reorganiza las tarjetas Bento, componentes 3D y múltiples columnas a una sola columna en tablets y pantallas medianas.
   2. `760px` (Móvil Oficial):*
  El estándar global de navegación. Oculta la barra de navegación de escritorio (GNB), activa el menú flotante de pantalla completa estilo Stripe (hamburguesa) y fija de forma estricta el Modo Claro (Light Mode) en dispositivos móviles.

## VAMOS COREANO : BRAND
### 0. We Are (우리의 정의)
VAMOS COREANO es una plataforma y marca que ofrece contenidos educativos de coreano y una comunidad, diseñados a la medida para hispanohablantes. 
### 1. La Misión
Nuestra misión es guiar a los hispanohablantes a dominar el coreano de la forma más rápida y precisa, sin pasar por el filtro innecesario del "inglés" 
### 2. ¿Por qué nosotros?
No somos otra simple plataforma de cursos de coreano. Un tutor optimizado exclusivamente para hispanohablantes, que combina su especialidad en Literatura Coreana, certificación oficial y una comprensión absoluta del mundo hispano, diseña y lidera este camino. 
### 3. El Enemigo
Materiales mal traducidos con IA a través del inglés, la dependencia de la romanización que arruina la pronunciación, y la educación aburrida que obliga a memorizar sin explicar los principios ni el contexto. 
### 4. Valores Centrales
 Claridad Extrema : Que ningún principiante se pregunte "¿Qué debo hacer aquí?" ni por 0.1 segundos. Diseñaremos la educación, la web y el UX/UI de la comunidad de manera abrumadoramente sistemática e intuitiva. 
 Valor Real : No seremos una marca vacía que solo persigue dinero. Jamás haremos compromisos estúpidos que ensucien la página o interrumpan la inmersión del estudiante solo por ganar unos dólares (como poner anuncios innecesarios). 
### 5. Slogan
Un idioma. Un objetivo. 100% para hispanohablantes.
하나의 언어. 하나의 목표. 100% 스페인어 화자를 위하여.

## [VAMOS COREANO] Mapa del Sitio 
### 0. Principio
Si necesitas hacer un cambio en la página web, modifica este mapa primero. 
### 1. Menú Principal (GNB):
Exactamente 6 elementos. El orden no es aleatorio.
 NOSOTROS ➔ CURSOS ➔ RECURSOS ➔ PRÁCTICA ➔ CONTACTO ➔ [ ÚNETE ]
* NOSOTROS: Autoridad
* CURSOS: El producto principal
* RECURSOS: Materiales descargables y guías
* PRÁCTICA: Laboratorio interactivo sin registro (Hangul, quizzes y ejercicios)
* CONTACTO: Contacto
* [ ÚNETE ]: El destino final (Botón CTA con color de acento, destacado a la derecha).
### 2. Estructura de archivos HTML (Gateway)
* 7 páginas raíz + error: `index.html`, `about.html`, `class.html`, `resource.html`, `practica.html`, `contact.html`, `join.html`, `404.html`
* Subpáginas por categoría: `class/` (`despegue.html`), `resource/` (`hangul1.html`, `hangul2.html`, `hangul3.html`, `particulas.html`, `topik1.html`, `cuaderno-hangul-1.html`, `topik1-libro.html`, `topik1-cuaderno.html`, etc.) y `practica/` (`quiz.html` y futuros módulos).

## Instrucciones para index.html
### 1. ¿Qué es este archivo?
Es el lugar donde el visitante aterriza por primera vez. No es una página para dar mucha información, sino nuestra "Tarjeta de Presentación Premium". Contiene nuestro imponente manifiesto de marca y actúa como el hub central que distribuye el tráfico hacia todas las subpáginas.
### 2. Reglas de Diseño y UX (La Sensación)
* Efecto "WOW" (Micro-interacciones): La primera impresión debe ser de extrema profesionalidad. Necesitamos un uso abundante de sutiles efectos de glow, fade-in, texturas y animaciones fluidas al hacer scroll.
* Menos Información, Más Impacto: No intentes enseñar ni explicar todo aquí. El objetivo es que el usuario piense: "¡Wow, esta página es increíblemente profesional!". Diseño y micro-interacciones vale más que el texto en esta página.
* Una Pantalla, Un Concepto: Si el contenido es largo, córtalo. Usa botones de (Ver más / Leer más) para enviar al usuario a las subpáginas.
### 3. Estructura de Secciones (Flujo de Scroll de arriba hacia abajo)
[Sección 1]
   Hero Section (Impacto Brutal): La primera pantalla. Un mensaje visual y textual abrumador que atrape al usuario al instante (El efecto "¡Boom!").
[Sección 2] Identidad: ¿Qué es VAMOS COREANO? (Manifiesto breve).
   [IMPACT] SOMOS
   [TITLE] Una plataforma que ofrece contenidos educativos de coreano y una comunidad.
   [SUBTITLE] Diseñados a la medida para hispanohablantes.
[Sección 3] NOSOTROS (Resumen): Autoridad y confianza en pocas líneas.
   [IMPACT]TU GUÍA
   [TITLE]Un tutor nativo que domina tu idioma y tu forma de pensar.
[Sección 4] Cursos (Resumen): Un vistazo rápido a nuestras clases.
   [IMPACT]CURSOS
   [TITLE] Diseñados exclusivamente para ti.
   [SUBTITLE] Explora nuestros programas regulares y especiales creados a la medida de tus metas. Sin rodeos, 100% en tu idioma.
[Sección 5] Recursos (Resumen): El gancho de material.
   [IMPACT] RECURSOS
   [TITLE] Aprende sin barreras. Crece sin límites.
[Sección 6] ÚNETE (Final CTA): Como es el final de la página, debe tener otro impacto visual brutal 
   [IMPACT] ÚNETE
   [TITLE] No estudies coreano. Vívelo.
   [SUBTITLE] Entrena cada día, recibe corrección al instante y habla con total confianza.
   [LAST-CTA]
[Footer]

## Instrucciones para about.html
### 1. Regla Absoluta: Jerarquía Visual
Prohibido empezar con "Hola, me llamo..." o historias aburridas sobre Duolingo etc etc… 
El tamaño del texto debe ir de MAYOR a menor: comenzamos con textos ENORMES y frases cortas (Impacto). A medida que el usuario hace scroll hacia abajo, el texto se vuelve más pequeño y detallado.
### 2. El Impacto de Hechos en pagina 1 
- Diseño: Foto de perfil profesional a la derecha. A la izquierda, tipografía gigante y contundente.
- Contenido: Golpea al usuario directamente con estos 3 hechos indiscutibles (Sin rodeos):
  1. Especialidad en Literatura Coreana.
  2. Instructor Oficial Certificado.
  3. Fluidez Absoluta en Español.
### 3. [Sección 2 o 3] La Historia Detallada (구구절절 설명 - Storytelling)
- Cuándo aparece: Solo después de hacer 1 o 2 scrolls y haber aplastado al usuario con los "Hechos" de la Sección 1.
- Diseño: Aquí el tamaño de la fuente se reduce (tamaño de 'Cuerpo' o 'Cuerpo grande'). 
- Contenido: Ahora sí, explicamos detalladamente nuestra filosofía, el problema con las apps convencionales y la historia de VAMOS COREANO.
### Foto de perfil
- Cambio: En lugar del giro (spin) al hacer hover, sugiero un efecto sutil de 3D Tilt + Reflejo de luz (Glare).
- Look & Feel: Como el brillo de una tarjeta de crédito física o membresía VIP al moverla. Minimalista y muy elegante.
- Tech: Se puede implementar con backdrop-filter en CSS y alguna librería de Tilt (ej. Vanilla-tilt.js).

## Instrucciones para class.html
### [Sección 1] Hero Section
   UX/UI: Ocupa exactamente 100svh de altura. En lugar de una disposición de texto estática, aplica una animación de impacto con retraso secuencial (ritmo de percusión) para maximizar el atractivo visual.
   Copy: Un idioma. (Impacto 1) / Un objetivo. (Impacto 2) / 100% para hispanohablantes. (Impacto 3)
   Transición: Al finalizar la animación del texto, un avión atraviesa la parte exterior inferior de la sección (.class-fly-zone) para incentivar el scroll hacia la siguiente sección.
### [Sección 2] Cursos
   UX/UI: Se reutiliza el slider horizontal estilo ruleta (efecto Peek) de index.html. Al entrar en el viewport, gira dos vueltas durante 1.5 segundos y se detiene en el curso principal (DESPEGUE) para captar la atención del usuario.

### [Sección 3] CTA Comunidad (`#comunidad`)
   UX/UI: Sección de cierre a pantalla completa con tarjeta destacada (`.class-community-cta` / `.cta-banner-card`) que conecta el catálogo de cursos con la comunidad privada.
   Copy: *"El curso es el mapa. La comunidad es el viaje."* + 3 pilares clave (Práctica en vivo 24/7 en Discord, Segundo Cerebro en Obsidian y feedback 1:1 de pronunciación).
   Acción: Botón principal ➔ `[ Únete a la comunidad ]` (dirige a `join.html`).

### Subpágina de detalle: `class/despegue.html`
   Estructura: Sub-bar unificada 2-tier (`Volver a Cursos` + pestañas `Despegue` [activo] y `Ascenso`, `Viaje`, `Conversación` [Próximamente]), Hero (`DESPEGUE · Nivel: PRE-A1 – A1`), `#programa` (*¿Para quién es?* y *¿Qué lograremos?*), `#temario` y `#modalidad` (*Clases 1:1* y *Curso Grabado*).
   `#temario` (Acordeón de currículo): Menú en forma de acordeón con diseño de línea de tiempo vertical (`#tl`, sin chips de filtrado). Al abrir cada sesión, se despliegan de forma fluida la estructura gramatical, el contenido de la clase y los ejemplos prácticos.

## Instrucciones para resource.html
### 1. [Sección 1] Main Landing (Hero Section)
   * Diseño: Impacto visual inmediato. Debe transmitir la sensación de "Aquí hay oro gratuito".
   * Copy:
     * Aprende sin barreras. Crece sin límites.
     * Recursos diseñados 100% para hispanohablantes.
### 2. [Sección 2] Barra de Filtros Desplegables (`#res-filter-bar`)
   * UI: Barra de filtros con 3 menús desplegables interactivos justo debajo del Hero Section: `Nivel` (`Todos los niveles`, `TOPIK 1–2`, `TOPIK 3–4`, `TOPIK 5–6`), `Tipo` (`Todos los tipos`, `Vocabulario`, `PDF`, `Audio`, `Guía`) y `Orden` (`Más recientes`, `Más antiguos`). Incluye contador dinámico (`#res-result-count`), chips de filtros activos (`#res-active-chips`) y estado vacío (`#res-empty`, *"Próximamente"*) cuando una combinación no tiene resultados.
### 3. [Sección 3] Feed Unificado de Recursos (`#res-feed`)
   * Diseño de Tarjetas (Cards): Lista vertical de 1 columna × 1 ítem (`.res-card.res-item-card`) con ícono, etiquetas de nivel/tipo/fecha, resumen breve y enlace directo a la subpágina correspondiente bajo `resource/`.
   * Recursos publicados actualmente en vivo (6 publicados + 5 `Próximamente` en `#res-feed`):
     1. `Cuaderno de Hangul · Parte 1 (32 páginas)` (`resource/cuaderno-hangul-1.html`) — `Desde cero` · `[PDF]`
     2. `TOPIK I · Libro 1.500 palabras (PDF)` (`resource/topik1-libro.html`) — `TOPIK 1–2` · `[PDF]`
     3. `TOPIK I · Cuaderno de práctica (60 días)` (`resource/topik1-cuaderno.html`) — `TOPIK 1–2` · `[PDF]`
     4. `Partículas esenciales del coreano · Guía y laboratorio` (`resource/particulas.html`) — `TOPIK 1–2` · `[Guía]`
     5. `Hangul desde cero · Serie en 3 partes` (`resource/hangul1.html`, con continuidad en `hangul2.html` y `hangul3.html`) — `Desde cero (TOPIK 1–2)` · `[Guía]`
     6. `TOPIK 1-2 Vocabulario` (`resource/topik1.html`) — `TOPIK 1–2` · `[Vocabulario]`
     * Además, `#res-feed` muestra 5 materiales PDF en estado `Próximamente` (no clicables): `Cuaderno de Hangul · Parte 2`, `Cuaderno de Hangul · Parte 3`, `Tabla Maestra del Hangul y Batchim`, `Mapa Visual de Partículas Coreanas` y `100 Verbos y Expresiones del Día a Día`.
   * Subpágina separada en estado inactivo (휴면 / dormant): `resource/podcast.html` existe como página independiente fuera del feed activo de `resource.html`, pendiente de conectar episodios de audio reales.
### 4. [Sección 4] El Trampolín Final (막단 방지 CTA)
   * Objetivo: Si el usuario ya aprovechó los recursos gratuitos, está listo para el siguiente nivel.
   * Copy: "¿Te gustó el material gratuito? Imagina lo que lograrás con nuestra comunidad privada."
   * Acción: Botón gigante ➔ `[ Únete a la comunidad ]` (Dirige a `join.html`).

## Instrucciones para practica.html
* Objetivo: Laboratorio interactivo 100% en español para practicar coreano al instante, sin registro ni login (stateless).
* Estructura base: `[Sección 1]` Hero breve (`#practica-hero`) + `[Sección 2]` Catálogo de módulos interactivos (`#practica-modulos` — Hangul, quizzes y ejercicios por definir).

## Instrucciones para contact.html (Actualización)
### [Sección 1] Hero Section (El Saludo)
   H1: Hablemos de tus metas.
   Sub-copy: Cuéntanos tu objetivo o resuelve tus dudas en segundos. Elige tu canal preferido y hablemos.
### [Sección 2] Los Canales & Impact CTA
   Main (2 tarjetas): WhatsApp (Respuesta rápida), Instagram (Comunidad & DM).
   Sub (3 tarjetas): YouTube, TikTok, Correo Electrónico (Integrado con botón para copiar al portapapeles con un clic).
   Banner CTA: Ubicar en la parte inferior de la lista de canales el componente .cta-banner con un efecto de resplandor (glow) de color. ➔ "¿Listo para dar el salto definitivo? [ Únete ]"
### [Sección 3] Contacto Directo (Julio Márquez)
Fijada como sección oficial. Destacar la posición de director encargado de gestionar múltiples áreas, incluyendo soporte técnico, servidores, diseño web y alianzas.

## Instrucciones para join.html (El Destino Final)
### 1. [Sección 1] Hero Section
         * 목적: 들어오자마자 가슴을 웅장하게 만듭니다. 배경은 가장 어두운 톤(Negro)으로 깔고 텍스트에 빛(Glow)을 줍니다.
         * Copy:
No estudies coreano. Vívelo. (한국어를 공부하지 마라. 살아내라.) Únete a la tripulación VIP y domina el idioma con nuestro sistema definitivo: Discord + Obsidian. 
[Sección 2] 문제 제기 (왜 혼자 하면 망하는가?)
            * 목적: 유저의 뼈를 때려서 '결핍'을 느끼게 합니다. (텍스트 중심의 짧은 섹션)
            * Copy:
¿Por qué el 90% abandona el coreano? Porque aprender solo, con PDFs sueltos y sin feedback, es volar a ciegas. (왜 90%가 한국어를 포기할까? 피드백 없이 혼자 낱장 PDF로 공부하는 건 눈을 가리고 비행하는 것과 같기 때문이다.)
[Sección 3] 솔루션 A : Discord (관제탑 & 크루)
               * 디자인/UX: 여기서부터 스크롤 애니메이션 폭발! 스크롤을 내리면 멋지게 세팅된 디스코드 커뮤니티 화면 목업(Mockup)이 아이패드나 모니터 프레임 안에 담겨서 스르륵 커지며 나타납니다.
               * 핵심 어필: '외롭지 않은 환경'과 '즉각적인 피드백'
               * Copy:
Tu Torre de Control 24/7 (24시간 관제탑) Entorno de inmersión total en Discord. Preguntas en vivo, correcciones de pronunciación y una comunidad de hispanohablantes con tu mismo objetivo. (디스코드에서의 완벽한 몰입 환경. 라이브 질문, 발음 교정, 그리고 같은 목표를 가진 스페인어권 커뮤니티.)
[Sección 4] 솔루션 B : Obsidian (제2의 뇌 & 비행 일지)
                  * 디자인/UX: 디스코드 화면이 사라지면서, 이번엔 옵시디언의 세련된 다크모드 화면과 노드 그래프(점들이 연결된 우주 같은 화면)가 웅장하게 나타납니다. (옵시디언의 노드 뷰는 시각적 뽕이 엄청납니다).
                  * 핵심 어필: '지식의 체계화', '복습의 자동화'
                  * Copy:
Tu Segundo Cerebro (당신의 제2의 뇌) Olvídate de los cuadernos desordenados. Construimos tu base de conocimientos en Obsidian. Todo el vocabulario y gramática conectados como una red neuronal. (어수선한 노트는 잊어라. 옵시디언에 지식 베이스를 구축한다. 신경망처럼 연결되는 어휘와 문법.)
[Sección 5] 가격 및 플랜 (티켓 발권)
                     * 디자인/UX: 길게 말하지 않고 딱 떨어지는 '프리미엄 멤버십 카드' 또는 '퍼스트 클래스 티켓' 디자인으로 가격을 보여줍니다.
                     * Copy:
Pase de Abordaje (탑승권 / 멤버십 플랜) Acceso total. Sin pagos ocultos. (전체 접근 권한. 숨겨진 비용 없음.)
                        * Acceso a todos los cursos (모든 코스 접근)
                        * Comunidad Discord VIP (디스코드 VIP)
                        * Plantillas de Obsidian (옵시디언 템플릿)
[Sección 6] Final CTA (최종 결제 버튼)
                        * 목적: 화면 하단에 다다랐을 때, 거대한 버튼 하나만 덩그러니 놓아두어 다른 곳으로 빠져나갈 수 없게 만듭니다.
                        * Copy:
El vuelo está a punto de despegar. ¿Subes? (비행기가 곧 이륙합니다. 탑승하시겠습니까?) [ Unirme a la Tripulación Ahora (지금 크루 합류하기) ]

## Instruccion para footer
1.Contenido
© 2026 Vamos Coreano. Todos los derechos reservados.
Diseñado para el mundo hispanohablante.