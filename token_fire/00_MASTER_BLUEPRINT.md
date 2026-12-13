# VAMOS COREANO — Partículas Coreanas Master Blueprint (`00_MASTER_BLUEPRINT.md`)

> **문서 성격**: Vamos Coreano **스페인어권 학습자 전용 한국어 조사(Partículas Coreanas) 인터랙티브 가이드 & 실험실**의 단일 아키텍처 기준서(Single Source of Truth)입니다.  
> **작성 기준일**: 2026-12-13  
> **적용 헌법**: 루트 [README.md](../README.md), [css/token.css](../css/token.css), [css/style.css](../css/style.css), [docs/HANGUL_SERIES_README.md](../docs/HANGUL_SERIES_README.md)  
> **작업 격리 원칙**: 프로덕션 이관(Phase 4) 승인 전까지 모든 신규 산출물은 `token_fire/` 디렉터리 내부에서만 작성·검증하며 기존 프로덕션 파일은 수정하지 않습니다.

---

## 목차
1. [프로젝트 비전 & SEO/유입 전략](#1-프로젝트-비전--seo유입-전략)
2. [정보 구조(IA) & 기존 사이트 통합 청사진](#2-정보-구조ia--기존-사이트-통합-청사진)
3. [교육학적 UX 플로우 (5-Section Interactive Architecture)](#3-교육학적-ux-플로우-5-section-interactive-architecture)
4. [디자인 시스템 헌법 준수 매트릭스](#4-디자인-시스템-헌법-준수-매트릭스)
5. [모바일(360px–390px) & 접근성(WCAG 2.1 AA) 방어 설계](#5-모바일360px390px--접근성wcag-21-aa-방어-설계)
6. [스페인어 브랜드 보이스(Tono y Voz) 가이드](#6-스페인어-브랜드-보이스tono-y-voz-가이드)
7. [Phase 1–4 단계별 프로덕션 이관 체크리스트](#7-phase-14-단계별-프로덕션-이관-체크리스트)

---

## 1. 프로젝트 비전 & SEO/유입 전략

### 1.1 왜 ‘한국어 조사(Partículas)’가 한글 다음 최고의 오가닉 유입 관문인가?

스페인어권 한국어 입문자의 학습 여정에는 **“한글 직후 절벽(Post-Hangul Cliff)”**이 존재합니다.
1. **초기 3~7일 (Hangul 단계)**: `resource/hangul1~3.html`을 통해 40개 자모와 받침(Batchim)을 익히고 단어를 읽기 시작합니다.
2. **첫 문장 조립 순간 (2주차~3개월차 — 최대 이탈 구간)**: 단어를 이어 문장을 만들려는 순간, 스페인어에는 없는 **후치 조사(Postposición)**와 **받침 유무에 따른 이형태(Alomorfos)**, 그리고 스페인어 전치사 `en` 하나가 한국어 `에 / 에서 / (으)로`로 쪼개지는 벽에 정면으로 부딪힙니다.
3. **고의도(High-Intent) 검색 행동 발생**: 입문자는 더 이상 막연하게 *"aprender coreano"*를 검색하지 않고, 구체적 고통 해결을 위해 **`diferencia entre 은/는 y 이/가`**, **`에 vs 에서`**, **`으로 vs 로`** 같은 문제 해결형(Problem-Solving) 쿼리를 반복 검색합니다.
4. **기존 브랜드 서사와의 완벽한 연결**: 이미 [index.html](../index.html) 섹션 6(`#unete`, L465)의 대표 소셜 프루프 문구 자체가 **`💬 "Ahora entiendo la diferencia entre 은/는 y 이/가"`**입니다. 즉, 조사 모듈은 Vamos Coreano가 이미 약속한 핵심 해결 가치를 **무료·무로그인 인터랙티브 체험**으로 즉시 증명하는 최상단 퍼널 자산입니다.

### 1.2 브랜드 포지셔닝: “100% sin filtro del inglés”

| 기존 시장 자료 (El Enemigo) | Vamos Coreano 조사 모듈의 차별화 (Valor Real) |
| :--- | :--- |
| 영어 교재를 AI로 직역한 `"marcador de tópico (as for…)"` 같은 부자연스러운 설명 | 스페인어 화자의 인지 구조(전치사 `en/a/con`, 정보의 초점, 주어 생략 습관)에서 직접 대비 해설 |
| `eun/neun`, `euro/ro` 같은 영어식 로마자 표기로 받침 연음 훼손 | **로마자 완전 배제** — 한글 실전 발음 표기(`책은 [채근]`, `집에서 [지베서]`)로 `hangul3.html` 받침 학습과 직결 |
| 암기용 정적 PDF 표 나열 (읽고 나면 바로 까먹음) | **5단계 인터랙티브 실험실**: 전치사↔후치사 뒤집기 → 10가족 아틀라스 → 60명사 받침·ㄹ예외 실시간 분해 → 12쌍 뉘앙스 스위치 → 180문항 진단형 문맥 연습 |
| 회원가입 강요·광고 팝업·복잡한 진도 대시보드 | **100% Stateless(계정/로그인/localStorage 없음)** — 검색 유입 후 0.1초 만에 클릭·체험 시작 |

### 1.3 타깃 스페인어 SEO 검색 쿼리 & 콘텐츠 매핑

| 우선순위 | 타깃 검색 쿼리 (ES Organic) | 검색 의도 | 대응 섹션 앵커 | 핵심 해결 가치 |
| :---: | :--- | :--- | :--- | :--- |
| **P0** | `partículas en coreano`, `partículas coreanas explicación` | 입문 종합 가이드 | `#pt-hero`, `#pt-intro`, `#pt-atlas` | 10대 핵심 가족을 한눈에 정리 + 전치사 vs 조사 직관 도식 |
| **P0** | `diferencia entre 은/는 y 이/가`, `cuando usar 은 는 이 가` | 최고 빈도 고통 해결 | `#pt-atlas` + `#pt-contrast` | 주제/대조 vs 새 정보/초점을 3쌍의 최소대립 문장 스위치로 즉각 체감 |
| **P0** | `에 vs 에서 coreano`, `diferencia entre 에 y 에서` | 스페인어 `en` 간섭 해결 | `#pt-atlas` + `#pt-contrast` | 존재·목적지(`에`) vs 동작 무대·출발지(`에서`) L1 함정 집중 격파 |
| **P1** | `으로 vs 로`, `regla batchim ㄹ 으로 로` | 받침 `ㄹ` 예외 혼동 | `#pt-lab` (Especial `ㄹ` 20명사) | 실시간 유니코드 종성 분해 + `서울 + 로 = 서울로` 예외 배지 |
| **P1** | `을 를 coreano`, `partícula de objeto directo coreano` | 목적격 + 받침 적용 | `#pt-atlas` + `#pt-lab` | 받침 유무 자동 결합 및 연음 발음 확인(`물을 [무를]`, `책을 [채글]`) |
| **P2** | `에게 한테 diferencia`, `에게 vs 에 coreano` | 대상(사람 vs 장소) 혼동 | `#pt-atlas` + `#pt-contrast` | 유정(사람·동물) vs 무정(장소·사물) 최소대립 스위치 |
| **P2** | `ejercicios de partículas en coreano gratis`, `quiz partículas coreano` | 실전 문제 풀이 | `#pt-arena` + `practica/quiz.html` | 180문항 오답별 진단 피드백 + 퀴즈 덱 #2 릴레이 |

### 1.4 메타데이터 & 구조화 데이터(SEO) 제안 스펙

- **Canonical URL (권장)**: `https://vamoscoreano.link/resource/particulas.html`
- **`<title>`**: `Partículas en Coreano · Guía y Laboratorio Interactivo | Vamos Coreano` (69자)
- **`<meta name="description">`**:  
  `Domina las 10 partículas esenciales del coreano sin pasar por el inglés: 은/는 vs 이/가, 에 vs 에서, (으)로 con excepción ㄹ, laboratorio de Batchim y 180 ejercicios gratis.`
- **Open Graph / Twitter**:
  - `og:title`: `Partículas Coreanas para Hispanohablantes · Guía y Laboratorio | Vamos Coreano`
  - `og:description`: `Entiende de una vez 은/는 vs 이/가, 에 vs 에서 y (으)로. Explora las 10 familias, prueba el Batchim en vivo y practica con 180 frases reales sin registro.`
  - `og:image`: `https://vamoscoreano.link/assets/logo/png/vamoscoreano-og-light-1200x630.png` (기존 자산 재사용)
- **구조화 데이터 (선택 확장)**: `LearningResource` JSON-LD (inLanguage: `"es"`, educationalLevel: `"TOPIK I (A1-A2)"`, isAccessibleForFree: `true`).

### 1.5 유입 → 리텐션 → 전환 퍼널

```mermaid
flowchart LR
    A["Google ES 검색<br/>(은/는 vs 이/가 · 에 vs 에서)"] --> B["resource/particulas.html<br/>00~04 인터랙티브 체험"]
    C["resource/hangul3.html<br/>받침 완료 후 다음 단계"] --> B
    B --> D["practica/quiz.html<br/>Deck #2 (180문항 · 5모드)"]
    B --> E["resource/topik1.html<br/>어휘 1500 확장"]
    D --> F["class/despegue.html<br/>정규 코스 DESPEGUE"]
    D --> G["join.html<br/>Discord 24/7 + Obsidian VIP"]
```

---

## 2. 정보 구조(IA) & 기존 사이트 통합 청사진

### 2.1 Canonical 경로 의사결정: `resource/particulas.html` vs `practica/particulas.html`

기존 사이트의 파일 구조와 역할 분담을 기준으로 두 후보 경로를 비교합니다.

| 평가 항목 | 후보 A: `resource/particulas.html` (**권장 Canonical**) | 후보 B: `practica/particulas.html` |
| :--- | :--- | :--- |
| **기존 아키텍처 일관성** | **최상** — 이미 가이드+실험실+미니퀴즈 구조인 `resource/hangul1~3.html`이 `resource/`에 위치하며, `practica.html` 2번 슬롯이 `resource/hangul1.html`로 링크하는 검증된 패턴을 그대로 계승 | `practica/`는 현재 순수 드릴 엔진(`quiz.html`) 전용이나, 장문 교육 가이드가 `practica/`에 혼재되어 `hangul1~3.html`과 경로 기준이 이원화됨 |
| **SEO 토픽 클러스터** | `/resource/` 하위에 `hangul1~3`, `topik1`, `particulas`가 집결하여 **“무료 스페인어 한국어 학습 아카이브”** 권위(Topical Authority) 극대화 | 교육 가이드가 `/resource/`와 `/practica/`로 분산됨 |
| **양대 허브 통합** | `resource.html` 신규 카드 + `practica.html` 3번 슬롯 카드가 **단일 Canonical URL**을 공유(중복 HTML·SEO 카니발리제이션 0%) | `resource.html`에서 클릭 시 `practica/`로 점프하여 `.sub-bar-back`이 `Volver a Práctica`로 바뀌는 동선 이질감 발생 |
| **GNB 활성 & 서브바** | GNB `Recursos` 활성(`.on`), 서브바 좌측 `Volver a Recursos` (`../resource.html`) | GNB `Práctica` 활성(`.on`), 서브바 좌측 `Volver a Práctica` (`../practica.html`) |
| **이식 유연성** | **동일 깊이(`../`)**: 두 경로 모두 1-depth 서브폴더이므로 CSS/JS/JSON 상대 경로가 100% 동일 | 동일 깊이(`../`)이므로 필요 시 HTML 3곳(`canonical/og:url`, GNB `.on`, `.sub-bar-back`)만 바꾸면 즉시 전환 가능 |

> **최종 권장안**: **`resource/particulas.html`을 단일 Canonical 경로로 채택**하고, **`resource.html`(신규 가이드 카드) + `practica.html`(3번 슬롯 `Laboratorio de Partículas` 라이브 카드) + `practica/quiz.html`(Deck #2 `particulas`)** 3개 진입점을 동시 개통합니다.  
> *(만약 프로덕션 이관 시 `practica/particulas.html` 배치를 최종 선택하더라도 상대 경로 수정 없이 단 3줄 — `canonical/og:url`, GNB `Práctica`의 `.on`, `.sub-bar-back`의 `../practica.html` / `Volver a Práctica` — 만 치환하면 즉시 호환됩니다.)*

### 2.2 `token_fire/` → 프로덕션 Drop-in 파일 매핑

| 스테이징 경로 (`token_fire/`) | 프로덕션 최종 경로 | 역할 & 비고 |
| :--- | :--- | :--- |
| `token_fire/00_MASTER_BLUEPRINT.md` | `docs/PARTICULAS_README.md` (선택 보관) | 본 마스터 설계서 |
| `token_fire/particulas.html` | `resource/particulas.html` | 5-섹션 가이드 & 인터랙티브 실험실 메인 페이지 |
| `token_fire/particulas.css` | `css/particulas.css` | 조사 전용 스타일 (token.css 57토큰·960/760 브레이크포인트 엄수) |
| `token_fire/particulas-engine.js` | `js/particulas-engine.js` | 5-섹션 통합 엔진 (Pure DOM API, `innerHTML` 0건, Stateless) |
| `token_fire/particulas-db.json` | `data/particulas-db.json` | 10가족 아틀라스 + 60명사 + 12최소대립쌍 + 180진단문항 단일 DB |
| `token_fire/particulas-db.d.ts` | `data/particulas-db.d.ts` | TypeScript 엄격 스키마 정의 (언어학/이형태/연음 무결성 강제) |
| `token_fire/particulas-quiz-deck.json` | `data/particulas-quiz-deck.json` | `practica/quiz.html` Deck #2용 180문항(6모듈×30) 퀴즈 데이터 |
| `token_fire/particulas-quiz-deck.js` | `data/particulas-quiz-deck.js` | `file://` 로컬 CORS 폴백 래퍼 (`window.PARTICULAS_QUIZ_DB = ...`) |

### 2.3 기존 프로덕션 파일 패치 명세 (Phase 4 이관 시 적용)

#### Patch A. `practica.html` — Slot 3 라이브 오픈 + Slot 4 `Próximamente` (2×2 그리드 균형 확보)
- **현재 문제점**: `css/practica.css`의 `.pr-card-grid`는 데스크톱 2열(`repeat(2, minmax(0, 1fr))`)인데 현재 3장이라 2행 우측이 비어 있습니다. Slot 3을 **Laboratorio de Partículas**로 활성화하고 Slot 4에 `Próximamente`를 배치하면 **완벽한 2×2 대칭 그리드**가 됩니다.
- **메타 수정 (`practica.html` L7–8, L33, L41)**: `meta description`, `og:description`, `twitter:description`에 `laboratorio de partículas coreanas` 추가.
- **HTML 패치 (`practica.html` L171–195 교체)**:

```html
          <!-- [03] Laboratorio de Partículas (Activo · enlace canónico a resource/particulas.html) -->
          <a href="resource/particulas.html" class="pr-card pr-card-live rv" style="--d:3">
            <span class="pr-card-watermark" aria-hidden="true" lang="ko">조사</span>

            <div class="pr-card-top">
              <div class="pr-card-icon" aria-hidden="true">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"
                  stroke-linecap="round" stroke-linejoin="round">
                  <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" />
                  <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
                </svg>
              </div>
            </div>

            <div class="pr-card-body">
              <h3>Laboratorio de Partículas</h3>
              <p>
                Domina las 10 familias esenciales (<span lang="ko">은/는, 이/가, 에/에서, 으로/로</span>) con pruebas de
                Batchim en vivo, interruptor de matices y 180 frases contextuales.
              </p>
              <p class="pr-mode-list">Atlas 10 familias · Lab Batchim (60 sustantivos) · Matices · Arena 180</p>
            </div>

            <div class="pr-card-foot">
              <span class="pr-card-meta">TOPIK 1–2 · 10 familias</span>
              <span class="pr-card-cta">
                <span>Practica partículas</span>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"
                  stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M5 12h14M13 6l6 6-6 6" />
                </svg>
              </span>
            </div>
          </a>

          <!-- [04] Próximamente (Slot de expansión futura — equilibra grid 2×2) -->
          <div class="pr-card pr-card-soon rv" style="--d:4" aria-disabled="true">
            <div class="pr-card-top">
              <div class="pr-card-icon" aria-hidden="true">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"
                  stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 5v14M5 12h14" />
                </svg>
              </div>
            </div>

            <div class="pr-card-body">
              <h3>Más laboratorios en camino</h3>
              <p>
                Aquí sumaremos nuevas prácticas interactivas de conjugación verbal, reglas de pronunciación y
                comprensión paso a paso.
              </p>
              <p class="pr-mode-list">Conjugación verbal · Reglas de sonido · Comprensión</p>
            </div>

            <div class="pr-card-foot">
              <span class="pr-card-meta">Próximamente</span>
            </div>
          </div>
```
*(주의: `practica.html` L124의 Quiz 카드 메타도 Deck #2 추가 시 `TOPIK 1–2 · 2 colecciones`로 함께 갱신 권장.)*

#### Patch B. `resource.html` — 아카이브 피드 최상단 카드 추가
- **유형(`data-type`) 결정**:
  - **1차 이관 권장 (`data-type="guia"`, Zero-CSS 패치)**: `resource.html`의 기존 `#res-menu-type` 드롭다운과 `css/resource.css`(L461–480, L524–527)가 `guia`를 이미 완벽 지원하며 `hangul1.html`과 동일한 시각 체계 유지.
  - **향후 확장 옵션 (`data-type="gramatica"`)**: 문법 가이드가 2개 이상(예: 동사 활용편) 축적되는 시점에 `#res-menu-type`에 `Gramática` 옵션 1줄과 `css/resource.css` 배지 1블록 추가.
- **정적 카운트 갱신 (`resource.html` L304)**: `Mostrando <strong>2</strong> recursos` → `Mostrando <strong>3</strong> recursos` (JS 실행 전 초기 페인트 정합성 확보).
- **메타 수정 (`resource.html` L8, L34, L42)**: `guía interactiva de partículas` 문구 추가.
- **HTML 패치 (`resource.html` L317 `#res-feed` 최상단 삽입)**:

```html
          <!-- [03] Guía · TOPIK 1–2 · Partículas Coreanas -->
          <article class="res-card-wrap" data-level="topik-1-2" data-type="guia" data-date="2026-12-20">
            <a href="resource/particulas.html" class="res-card res-item-card" data-type="guia">
              <div class="res-card-icon" aria-hidden="true" lang="ko">은</div>
              <div class="res-card-body">
                <div class="res-card-meta">
                  <span class="res-badge res-badge-level">TOPIK 1–2</span>
                  <span class="res-badge res-badge-type">Guía</span>
                  <span class="res-meta-dot" aria-hidden="true">·</span>
                  <span class="res-card-extra">10 familias · Lab</span>
                  <span class="res-meta-dot" aria-hidden="true">·</span>
                  <time class="res-card-date" datetime="2026-12-20">20 dic 2026</time>
                </div>
                <h3>Partículas esenciales del coreano · Guía y laboratorio</h3>
                <p>Entiende de una vez <span lang="ko">은/는 vs 이/가</span>, <span lang="ko">에 vs 에서</span> y <span lang="ko">(으)로</span> con laboratorio de Batchim, matices en vivo y 180 frases prácticas.</p>
              </div>
              <span class="res-card-action" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"
                  stroke-linecap="round" stroke-linejoin="round">
                  <path d="M5 12h14M13 6l6 6-6 6" />
                </svg>
              </span>
            </a>
          </article>
```

#### Patch C. `data/quiz-registry.json` (+ `js/quiz-engine.js` 호환성 주의사항)
- **Accent 선정**: `css/quiz.css`(L134–142)에 이미 `[data-accent="orange"]`와 `[data-accent="coral"]` 스타일이 구현되어 있습니다. Deck #1(`topik1`)이 `"blue"`(`--accent-primary`)이고 `"coral"`(`--accent-highlight`)은 오답/경고 시맨틱으로 보호해야 하므로 Deck #2에는 **`"accent": "orange"`(`--accent-secondary`)**를 지정합니다.
- **JSON 패치 (`data/quiz-registry.json` `decks` 배열에 2번째 항목 추가)**:

```json
    {
      "id": "particulas",
      "title": "Partículas Esenciales · 180 Frases",
      "subtitle": "Entrena las 10 familias clave (은/는, 이/가, 을/를, 에/에서, 으로/로, 에게, 도, 만, 보다) en 6 módulos temáticos.",
      "badge": "TOPIK 1–2",
      "accent": "orange",
      "dataUrl": "../data/particulas-quiz-deck.json",
      "fallbackScript": "../data/particulas-quiz-deck.js",
      "fallbackGlobal": "PARTICULAS_QUIZ_DB",
      "moduleLabel": "Módulo",
      "wordCount": 180,
      "moduleCount": 6,
      "status": "active",
      "supportedModes": ["mixed", "mc", "tf", "match", "flashcard"]
    }
```

- **중요 아키텍처 호환성 체크 (`js/quiz-engine.js` 실측 기반)**:
  1. **Zero-Collision 스키마 준수**: `js/quiz-engine.js`의 `normalizeDeckData()`(L164–250)와 `hasSemanticCollision()`은 `krClean` ↔ `normEs`의 1:1 유일성을 검사합니다. 따라서 `data/particulas-quiz-deck.json`의 180개 항목은 조사 단독(`"은"`)을 중복 기재하지 않고, **고유한 맥락 구절 쌍** (예: `kr: "저는 학생이에요"`, `es: "Yo soy estudiante (는: tema)"`, `pos: "tema-sujeto"`, `exKr`, `exEs`)으로 구성해 5개 모드(`mixed`, `mc`, `tf`, `match`, `flashcard`)가 **엔진 수정 0줄**로 즉시 완벽 작동하도록 설계합니다.
  2. **`file://` 로컬 폴백 동기화 (권장)**: `js/quiz-engine.js` L14–33의 `LOCAL_FALLBACK_REGISTRY.decks`에도 동일한 `particulas` 덱 메타를 동기화해야 로컬 `file://` 검증 시 2번 덱이 노출됩니다.
  3. **딥링크 & 단위 라벨 마이크로 패치 (선택)**: `resource/particulas.html` 섹션 04 하단 릴레이 버튼에서 `../practica/quiz.html?deck=particulas`로 진입 시 Screen 2(모듈 선택)로 바로 열리게 하려면 `js/quiz-engine.js`의 `init()`(L1667)에 `URLSearchParams` 4줄만 추가하면 됩니다(미적용 시에도 Screen 1 덱 목록으로 안전 폴백).

#### Patch D. `sitemap.xml`
`resource/hangul3.html` 항목(L38) 바로 아래에 삽입:

```xml
  <url>
    <loc>https://vamoscoreano.link/resource/particulas.html</loc>
    <priority>0.9</priority>
  </url>
```

#### Patch E. `index.html` 섹션 5(`#recursos`) 및 `resource/hangul3.html` 크로스링크
- **`index.html` 섹션 5 (`#recursos`, L336–367)**: 루트 `README.md`의 *"Menos Información, Más Impacto"* 원칙을 훼손하지 않기 위해 새 박스를 증식하지 않고, 기존 **Bento Card A (`.bento-pdf`)의 중앙 팬 카드(`PDF · 02`)**와 설명 카피를 최소 수정으로 정렬합니다.
  - L338 배지: `ARCHIVO PDF` → `GUÍAS Y ARCHIVO`
  - L340 본문: `Desde el Hangul básico hasta guías de gramática y vocabulario. Estudia sin pasar por el filtro del inglés.` → `Desde el Hangul básico hasta partículas esenciales y vocabulario TOPIK. Estudia sin pasar por el filtro del inglés.`
  - L356–360 중앙 팬 카드: `PDF · 02` / `문법` / `Gramática Clave` → `GUÍA · 02` / `조사` / `Partículas Clave`
  - *(섹션 6 `#unete` L465의 `"Ahora entiendo la diferencia entre 은/는 y 이/가"` 문구는 이미 브랜드 서사와 100% 일치하므로 원형 보존.)*
- **`resource/hangul3.html` 하단 릴레이 (`#hg-next`, L187–201)**: 받침 7종성을 방금 마친 학습자는 조사 이형태(받침 O/X)를 배울 최적 상태이므로, 향후 선택적으로 `Explora Partículas` 링크를 보조 CTA로 연결할 수 있습니다.

---

## 3. 교육학적 UX 플로우 (5-Section Interactive Architecture)

`resource/hangul1~3.html`의 차분하고 따뜻한 에디토리얼 학습 리듬(**One Action, One Screen**, 점등 불빛·호버 알약·과잉 글로우 배제)을 100% 계승합니다.

```mermaid
flowchart TD
    S_BAR["Header (6 GNB) + 49px 2-tier .sub-bar<br/>(Volver a Recursos | Atlas · Laboratorio · Matices · Práctica)"] --> HERO
    HERO["Hero (#pt-hero)<br/>따뜻한 tú 온보딩 + nav.pt-index (00~04)"] --> S00
    S00["Section 00 (#pt-intro)<br/>스페인어 전치사 [en]+[casa] ⇄ 한국어 조사 [집]+[에서] 플립 도식"] --> S01
    S01["Section 01 (#pt-atlas)<br/>10가족 아틀라스 (역할 필터 + 좌측 그리드 + 우측 Sticky 상세 카드)"] --> S02
    S02["Section 02 (#pt-lab)<br/>받침·이형태 실험실 (60명사 × 조사 → 유니코드 종성 분해 + ㄹ 예외 배지)"] --> S03
    S03["Section 03 (#pt-contrast)<br/>뉘앙스 스위치 (12 최소대립쌍 A/B 토글 → 스페인어 뉘앙스 변화 실시간 비교)"] --> S04
    S04["Section 04 (#pt-arena)<br/>180문항 문맥 빈칸 연습 (오답별 진단 피드백 + Racha)"] --> RELAY
    RELAY["Final Relay (#pt-next)<br/>practica/quiz.html Deck #2 + TOPIK I 1500"]
```

### 3.1 글로벌 셸 & 49px 2단 서브바 (`.sub-bar`)

- **전역 구조**: `#bar` 스크롤 진행 바 + 단일 기준 `.bg > .orb * 3` (`opacity: 0.15`, 페이지별 `.orb` 재정의 금지) + `header` (6항목 GNB 스코프 유지 + 데스크톱 `#th` 토글).
- **통합 49px 2단 `.sub-bar`** (`css/style.css` L269–449 100% 재사용 — CSS 중복 정의 금지):
  - 좌측 `.sub-bar-back`: `← Volver a Recursos` (`href="../resource.html"`)
  - 우측 `nav.sub-bar-nav` (밑줄형 앵커 탭 4개, **호버 알약 0%**, `border-radius: 0`, `background: transparent`, 활성 탭 `.is-current::after` 2px `--accent-primary` 하단 바, `IntersectionObserver` 스크롤 스파이 연동):
    1. `Atlas` (`#pt-atlas`)
    2. `Laboratorio` (`#pt-lab`)
    3. `Matices` (`#pt-contrast`)
    4. `Práctica` (`#pt-arena`)

### 3.2 Hero (`#pt-hero`) & 목차 (`nav.pt-index`)

- **Kicker Badge (`.pt-part-badge`)**: `GUÍA INTERACTIVA · GRAMÁTICA ESENCIAL`
- **단일 `<h1>` (`.pt-title`)**:  
  `¿Las partículas coreanas te confunden? Aquí por fin tienen sentido.`
- **Lead Copy (`.pt-lead`)**:  
  `Respira tranquilo: no son fórmulas imposibles ni traducciones raras del inglés. En coreano, cada partícula es una pequeña etiqueta lógica que se pega detrás del sustantivo. Explora las 10 familias clave, prueba el Batchim en vivo y entrena con 180 frases reales.`
- **풀폭 앵커 목차 (`nav.pt-index`)**: `hangul1.html`의 `nav.hg-index`와 동일하게 **상단 `border-top`과 다음 섹션(`#pt-intro`)의 `border-top`이 100% 동일 폭·상하 1:1 대칭 패딩**을 이루도록 설계.
  - `00` `La lógica` (`#pt-intro`)
  - `01` `10 Familias` (`#pt-atlas`)
  - `02` `Lab Batchim` (`#pt-lab`)
  - `03` `Matices` (`#pt-contrast`)
  - `04` `Práctica (180)` (`#pt-arena`)

### 3.3 Section 00 (`#pt-intro`): “¿Por qué el coreano pega etiquetas detrás?”

- **교육 목표**: 문법 용어 충격(Jargon Shock) 없이, 스페인어의 **전치사(앞에 둠, 띄어 씀)**와 한국어의 **조사(뒤에 붙임, 붙여 씀)** 차이를 3초 만에 시각화합니다.
- **핵심 인터랙션 — 전치사 ⇄ 후치사 인터랙티브 플립 도식**:
  - 4개 일상 예시 칩: `en casa (집에서)` · `a la escuela (학교에)` · `en metro (지하철로)` · `un café [objeto] (커피를)`
  - 중앙 비교 스테이지 + 단일 토글 버튼 (`Invierte el orden` / `Español ↔ Coreano`):
    - **Español (Pre-posición)**: `[ en ]` (Accent Orange 블록, 앞) `+` `[ casa ]` (Neutral 블록, 뒤) — *"va delante y separada"*
    - **Coreano (Post-posición)**: `[ 집 ]` (Neutral 블록, 앞) `+` `[ 에서 ]` (Accent Blue 블록, 뒤, 무공백 결합 표시 `집에서 [지베서]`) — *"se pega detrás, sin espacio"*
  - `prefers-reduced-motion: reduce` 시 3D/슬라이드 전환 없이 즉시 상태 교체.
- **접이식 보조 드로어 (`<details class="pt-aside">`, `.hg-aside` 동일 패턴)**:
  - 트리거 문구: `Quiero ver las 3 reglas de oro antes de empezar`
  - 3줄 핵심 정리: (1) 앞 명사와 절대 띄어 쓰지 않음, (2) 소리를 부드럽게 잇기 위해 받침(Batchim)에 따라 모양이 바뀜, (3) 문장 순서를 바꿔도 꼬리표(조사)가 역할을 지켜줌.

### 3.4 Section 01 (`#pt-atlas`): Atlas de las 10 Familias de Partículas

- **10대 핵심 조사 가족 & 역할별 필터 알약 (총 10가족 = `3 + 4 + 3`, `topik1-vocab.json` 어휘 DB와 100% 일치)**:

| 역할 필터 | # | 조사 가족 | 유형 | 핵심 기능 (ES) | 스페인어 화자 1순위 함정 (L1 Trap) |
| :--- | :-: | :--- | :--- | :--- | :--- |
| **Esenciales (3)** | 01 | `은 / 는` | 이형태 | Tema y contraste («en cuanto a…») | 주어로만 오해하여 새 정보 질문(`¿Quién vino?`)에도 `는` 오용 |
| | 02 | `이 / 가` | 이형태 | Sujeto y foco nuevo | `있다/없다/아니다` 앞 보어·주어에 습관적으로 `을/를` 또는 `은/는` 오용 |
| | 03 | `을 / 를` | 이형태 | Objeto directo | 스페인어 `me gusta (좋아하다)`를 자동사로 착각해 `이/가` 대신 혼동 |
| **Lugar y Dirección (4)** | 04 | `에` | 불변 | Existencia estática, destino y tiempo | 스페인어 `en`을 보고 동작 동사(`공부하다`, `먹다`)에도 `에` 오용 |
| | 05 | `에서` | 불변 | Lugar de acción y origen («en / desde») | `살다/있다` 같은 정적 존재에 `에서` 남용 |
| | 06 | `(으)로` | 이형태(**ㄹ**) | Dirección («hacia»), medio e instrumento | 받침 `ㄹ` 명사(`서울`, `지하철`, `연필`)에 `*서울으로` 오용 |
| | 07 | `에게 / 한테` | 불변 | Persona destinataria («a / para alguien») | 사람에게 `에`를 붙임 (`*친구에 줘요` ✕ → `친구에게 줘요` ○) |
| **Enfoque y Comparación (3)** | 08 | `도` | 불변 | Inclusión («también / tampoco») | `은/는·이/가·을/를` 뒤에 겹쳐 씀 (`*저도은`, `*커피를도` ✕) |
| | 09 | `만` | 불변 | Exclusión («solo / solamente») | `도`처럼 격조사를 대체·결합하는 위치 규칙 혼동 |
| | 10 | `보다` | 불변 | Comparación («más … que») | 스페인어 `más grande que X` 어순 그대로 `X` 위치를 거꾸로 배치 |

- **레이아웃 (`hg-explorer` 계승)**:
  - **상단 역할 필터 바** (모바일 줄바꿈 세그먼트): `Todas (10)` · `Esenciales (3)` · `Lugar y Dirección (4)` · `Enfoque y Comparación (3)`
  - **좌측 그리드 (`minmax(0, 1.05fr)`)**: 조사 가족 타일 카드 (큰 한글 조사 + 스페인어 1줄 핵심 역할 + 이형태 여부 마이크로 태그 `Batchim` / `Fija`).
  - **우측 상단 정렬 Sticky 상세 카드 (`minmax(0, 1fr)`, 데스크톱 `>960px`에서 `position: sticky; top: calc(var(--header-h) + var(--s3))`)**:
    1. **헤더**: 대형 조사 글리프 박스 + 역할 배지 + TOPIK 빈도 배지
    2. **이형태(Alomorfos) 규칙표**: `Sin Batchim` / `Con Batchim` / *(해당 시)* `Especial ㄹ` — 불변 조사는 `"No cambia con el Batchim (forma fija)"` 명확 표시
    3. **스페인어 직관 대비 (`En tu cabeza hispanohablante`)**: 영어 매개 없이 스페인어 사고 구조와 직접 비교
    4. **L1 함정 경고 박스 (`¡Ojo! Error típico`)**: `--accent-highlight` 좌측 3px 보더 + 경고 아이콘(색상 단독 의존 금지)
    5. **실전 예문 3개**: 한글 원문(조사 강조) + **연음/실제 발음 한글 표기** (예: `책을 읽어요` → `[채글 일거요]`) + 자연스러운 스페인어 번역

### 3.5 Section 02 (`#pt-lab`): Laboratorio de Batchim y Alomorfos

- **교육 목표**: 학습자가 60개 핵심 명사와 10개 조사를 직접 충돌시켜 보면서 **받침 판별 → 이형태 선택 → `ㄹ` 예외 처리 → 연음 발음 → 완전 문장**까지의 인과관계를 손으로 체득합니다.
- **60명사 큐레이션 풀 (`data/particulas-db.json`의 `labNouns`, 모두 `topik1-vocab.json` 친숙 어휘 기반)**:
  - **Sin Batchim (20개)**: `나`, `친구`, `커피`, `학교`, `회사`, `버스`, `사과`, `바다`, `노래`, `영화`, `드라마`, `한국어`, `스페인어`, `우유`, `김치`, `의사`, `가수`, `고양이`, `강아지`, `제주도`
  - **Con Batchim (20개, `ㄹ` 제외)**: `집`, `책`, `밥`, `빵`, `학생`, `선생님`, `한국`, `스페인`, `도서관`, `식당`, `공원`, `병원`, `가방`, `시간`, `돈`, `음악`, `운동`, `국`, `방`, `옷`
  - **Especial `ㄹ` (20개, `jongIdx === 8`)**: `서울`, `지하철`, `물`, `연필`, `과일`, `교실`, `화장실`, `호텔`, `주말`, `생일`, `겨울`, `가을`, `하늘`, `길`, `불`, `별`, `달`, `말`, `발`, `얼굴`
- **인터랙션 구성**:
  1. **명사 선택기**: 3개 카테고리 탭(`Sin Batchim (20)` · `Con Batchim (20)` · `Especial ㄹ (20)`) + 콤팩트 칩 그리드 + `Prueba otro al azar` 버튼
  2. **조사 선택기**: 이형태 4종(`은/는`, `이/가`, `을/를`, `(으)로`)과 불변 6종(`에`, `에서`, `에게`, `도`, `만`, `보다`)을 시각적으로 구분 배치
  3. **실시간 유니코드 종성 분해 & 결합 스테이지 (`aria-live="polite"`)**:
     - 마지막 음절을 `code = ch.charCodeAt(0) - 0xAC00`, `jongIdx = code % 28`으로 실시간 분해 (`js/hangul-engine.js`의 `decomposeSyllable` 알고리즘 재사용).
     - 분해 배지 표시: `종성 없음 (Sin Batchim)` / `받침 ㄱ·ㄴ·ㅁ·ㅂ·ㅇ… (Con Batchim)` / **`받침 ㄹ · Excepción especial`** (`jongIdx === 8` + `(으)로` 선택 시 강조 배지 자동 점등: `"Ya termina en ㄹ → usa 로 (nunca *으로)"`).
     - 결합 결과 대형 출력: `서울` `+` `로` `=` **`서울로`** + **실전 연음 발음** (예: `책 + 은 = 책은 [채근]`, `물 + 을 = 물을 [무를]`, `집 + 에서 = 집에서 [지베서]`).
     - **완전 문장 프리뷰**: 명사의 의미 속성(사람/장소/음식/사물/교통수단)에 맞는 자연스러운 한국어 예문 + 스페인어 의역 자동 출력 (비문 방지: 예컨대 `커피 + 에게`처럼 의미적으로 어색한 조합에는 `"Curiosidad natural: 에게 solo se usa con personas o animales. Prueba con 친구 o 강아지."` 안내 배지 출력!).

### 3.6 Section 03 (`#pt-contrast`): Interruptor de Matices (Contrast Switcher)

- **교육 목표**: “문법적으로는 둘 다 맞는데, 조사를 1글자 바꾸면 스페인어 뉘앙스가 어떻게 달라지는가?”를 A/B 토글로 즉각 비교합니다.
- **4대 대립 축 × 각 3문장 = 12개 최소대립쌍 (`minimalPairs`)**:
  1. **`은/는 ↔ 이/가` (3쌍)** — 예: `저는 마리아예요` (자기소개·주제) ↔ `제가 마리아예요` (“마리아가 바로 저예요”·초점), `한국어는 재미있어요` (대조 암시) ↔ `한국어가 재미있어요` (순수 감상/발견), `비가 와요` ↔ `비는 와요`
  2. **`에 ↔ 에서` (3쌍)** — 예: `도서관에 있어요` (위치 존재) ↔ `도서관에서 공부해요` (동작 무대), `학교에 가요` (목적지) ↔ `학교에서 와요` (출발지), `서울에 살아요` (거주지 일반) ↔ `서울에서 살아요` (생활 무대 강조)
  3. **`도 ↔ 만` (3쌍)** — 예: `저도 한국어를 배워요` (포함: 나도) ↔ `저만 한국어를 배워요` (배제: 나만), `커피도 마셔요` ↔ `커피만 마셔요`, `오늘도 바빠요` ↔ `오늘만 바빠요`
  4. **`에게 ↔ 에` (3쌍)** — 예: `친구에게 편지를 보내요` (사람) ↔ `학교에 서류를 보내요` (장소/기관), `고양이에게 물을 줘요` (동물) ↔ `꽃에 물을 줘요` (식물/사물), `선생님에게 전화해요` ↔ `회사에 전화해요`
- **UI 동작**:
  - 상단 축 필터 탭(4개) + 카드 내 **A / B 세그먼트 스위치** (`role="radiogroup"`).
  - 스위치 전환 시 문장 중앙의 조사 슬롯, 스페인어 뉘앙스 번역 박스(`"Qué estás comunicando"`), 상황 태그(`"Úsalo cuando…"`), 그리고 동사/명사 호응 포인트가 실시간 전환됩니다.

### 3.7 Section 04 (`#pt-arena`): Arena de Práctica Contextual (180문항) + Relay CTA

- **데이터 구조**: 6개 모듈 × 30문항 = **180문항** (`particulas-db.json` 및 `particulas-quiz-deck.json` 공유 원본):
  - `Módulo 1 (30)`: Tema y Sujeto (`은/는` vs `이/가`)
  - `Módulo 2 (30)`: Objeto Directo y Batchim (`을/를`)
  - `Módulo 3 (30)`: Lugar Estático vs Acción (`에` vs `에서`)
  - `Módulo 4 (30)`: Dirección, Medio y Regla `ㄹ` (`(으)로`)
  - `Módulo 5 (30)`: Personas vs Lugares (`에게 / 한테` vs `에`)
  - `Módulo 6 (30)`: Enfoque y Comparación (`도`, `만`, `보다`)
- **인터랙션 스펙**:
  - **상단 컨트롤**: 모듈 선택 알약(`Todos (180)` + `M1`~`M6`) + 라운드 길이(`6` / `12` / `18` 문항) + 진행률 바 + 현재 연속 정답(`Racha`).
  - **문제 카드**: 스페인어 상황/의도 힌트 + 빈칸 한국어 문장(`도서관[ ___ ] 한국어를 공부해요.`) + 4지선다 버튼(명사 결합형 또는 조사 단독형).
  - **오답별 맞춤형 스페인어 진단 피드백 (Distractor-Specific Diagnosis)**:
    - 모든 오답 선택지마다 개별 `diagEs` 진단 메시지를 매핑합니다.
    - 예: 정답 `에서` 문항에서 `에`를 고른 경우 → *"Casi: elegiste 에, que marca destino o ubicación estática. Como 공부해요 (estudiar) es una acción en marcha, el escenario pide 에서."*
    - 예: `서울 + ___` 문항에서 `으로`를 고른 경우 → *"¡Trampa del Batchim ㄹ! 서울 ya termina en ㄹ, así que toma directamente 로 (서울로)."*
  - **Stateless & Pure DOM API**: 세션 상태는 순수 메모리 객체(`state`)로만 관리(`localStorage`/`sessionStorage` 0건), 모든 렌더링은 `document.createElement` + `textContent` (`innerHTML` 0건).
  - **라운드 종료 요약**: 정답률, 최고 콤보(`Mejor racha`), 이번 라운드 오답 정리, `Repite los errores` / `Empieza otra ronda`.
- **하단 최종 릴레이 CTA (`#pt-next`, `.hg-relay` 동일 레이아웃)**:
  - Kicker: `Siguiente paso · Entrena a toda velocidad`
  - Title: `¿Dominaste la lógica? Pon tus reflejos a prueba en el Quiz de Partículas.`
  - Note: `5 modos rápidos (mixta, verdadero/falso, empareja 5×5 y flashcards) con las 180 frases.`
  - Primary CTA (`.b.p`): `Empieza el Quiz de Partículas` → `../practica/quiz.html?deck=particulas`
  - Secondary CTA (`.b`): `Explora TOPIK I · 1500` → `topik1.html`

---

## 4. 디자인 시스템 헌법 준수 매트릭스

### 4.1 `css/token.css` 57개 공식 토큰 전수 인벤토리 & 엄격 금지 규칙

`css/token.css`에는 **정확히 57개의 CSS Custom Properties**가 선언되어 있습니다.

| 분류 | 개수 | 토큰 목록 | 외부 CSS(`particulas.css`) 사용 가능 여부 |
| :--- | :-: | :--- | :--- |
| **1. 팔레트 원시색 (`--p-*`)** | **12** | `--p-slate-50`, `--p-white`, `--p-navy-950`, `--p-navy-900`, `--p-slate-900`, `--p-slate-600`, `--p-slate-400`, `--p-slate-200`, `--p-blue-600`, `--p-blue-400`, `--p-orange-500`, `--p-coral-500` | **절대 금지** (`token.css` 내부 전용) |
| **2. 타이포그래피** | **8** | `--font-head`, `--font-body`, `--fs-hero-impact` (5rem), `--fs-hero` (3rem), `--fs-title` (2rem), `--fs-sub` (1.25rem), `--fs-body` (1rem), `--fs-micro` (0.875rem) | 허용 (2폰트·6단계 엄수) |
| **3. 8pt 간격 (`--s*`)** | **12** | `--s1`(8), `--s2`(16), `--s3`(24), `--s4`(32), `--s5`(40), `--s6`(48), `--s7`(56), `--s8`(64), `--s9`(72), `--s11`(88), `--s12`(96), `--s14`(112) | 허용 (**주의: `--s10`, `--s13`은 미정의 — 사용 금지!**) |
| **4. 모션** | **3** | `--ez-out`, `--dur-fast` (150ms), `--dur-base` (250ms) | 허용 |
| **5. 시맨틱 배경·표면** | **5** | `--bg-canvas`, `--bg-surface`, `--bg-subtle`, `--bg-inverse`, `--bg-tint-primary` | 허용 |
| **6. 고정 다크 피처 표면** | **6** | `--bg-feature-dark`, `--bg-feature-mid`, `--bg-feature-glow`, `--text-on-feature`, `--text-on-feature-muted`, `--text-on-accent` | 허용 |
| **7. 타이포 잉크** | **3** | `--text-primary`, `--text-secondary`, `--text-inverse` | 허용 |
| **8. 보더 & 그림자 잉크** | **3** | `--border-subtle`, `--border-strong`, `--shadow-ink` | 허용 |
| **9. 액센트 역할** | **3** | `--accent-primary`, `--accent-secondary`, `--accent-highlight` | 허용 |
| **10. 레이아웃 시맨틱** | **2** | `--space-section-y`, `--header-h` | 허용 |
| **총계** | **57** | **내부 원시 팔레트 12 + 외부 사용 가능 시맨틱/스케일 45 = 57** | **하드코딩 `#hex`/`rgb()`/`rgba()` 0건, 2글자 레거시 별칭(`--bg`, `--tx`, `--bd` 등) 0건** |

### 4.2 컴포넌트별 시맨틱 토큰 매핑 매트릭스

| UI 요소 (섹션) | 배경 / 표면 | 텍스트 잉크 | 보더 / 그림자 | 액센트 / 상태 규칙 |
| :--- | :--- | :--- | :--- | :--- |
| **페이지 캔버스 & 배경 오브** | `--bg-canvas` (`style.css` 상속) | `--text-primary` | — | `.bg .orb` 3개 단일 소스(`opacity: 0.15`) 그대로 사용 |
| **2단 서브바 (`.sub-bar`)** | 투명 (`style.css` 상속) | `--text-secondary` / 활성 `--accent-primary` | `1px solid var(--border-subtle)` | 활성 탭 `2px` 하단 밑줄 (`--accent-primary`), **호버 알약 금지** |
| **Hero & 섹션 헤더 (`00`~`04`)** | 투명 | 제목 `--text-primary`, 본문 `--text-secondary`, Kicker `--accent-primary` | 섹션 구분 `border-top: 1px solid var(--border-subtle)` | `.h2-bar`는 opt-in(필요 시에만 명시 부여, `hangul` 패턴과 동일하게 일반 `h2.pt-sec-title`은 깔끔한 무장식 유지) |
| **Sec 00 전치사 vs 조사 블록** | 명사 `--bg-subtle`, 전치사 `color-mix(in srgb, var(--accent-secondary) 14%, transparent)`, 조사 `--bg-tint-primary` | 명사 `--text-primary`, 전치사 `--accent-secondary`, 조사 `--accent-primary` | `1.5px solid var(--border-subtle)` / 액센트 35% 믹스 | 결합 시 스페인어↔한국어 방향 화살표 `--text-secondary` |
| **Sec 01 아틀라스 타일 & Sticky 카드** | `--bg-surface`, 선택 타일 `--bg-tint-primary` | 한글 조사 `--text-primary` (선택 시 `--accent-primary`), 요약 `--text-secondary` | `1.5px solid var(--border-subtle)` / 그림자 `color-mix(in srgb, var(--shadow-ink) 16%, transparent)` | 불변 조사 뱃지 `--bg-subtle`, 이형태 뱃지 `--bg-tint-primary`, `ㄹ` 예외 뱃지 `--accent-secondary` 12% 틴트 |
| **Sec 01 L1 함정 경고 박스 (`¡Ojo!`)** | `color-mix(in srgb, var(--accent-highlight) 8%, var(--bg-surface))` | 본문 `--text-primary`, 라벨 `--accent-highlight` | `1px solid color-mix(in srgb, var(--accent-highlight) 30%, transparent)` + `border-left: 3px solid var(--accent-highlight)` | 아이콘 + 텍스트 이중 신호 |
| **Sec 02 받침 실험실 분해 스테이지** | `--bg-surface`, 종성 분해 칩 `--bg-subtle` | 결합 결과 `--text-primary`, 조사 하이라이트 `--accent-primary`, 발음 `--text-secondary` | `1px solid var(--border-subtle)` | **Especial `ㄹ` 예외 발동 시**: 배경 `color-mix(in srgb, var(--accent-secondary) 14%, var(--bg-surface))`, 보더 `--accent-secondary`, 배지 채움 `--accent-secondary` + 글자 `--text-on-accent` |
| **Sec 03 뉘앙스 스위치 A/B 토글** | 트랙 `--bg-subtle`, 활성 탭 `--bg-surface` | 활성 A `--accent-primary`, 활성 B `--accent-secondary`, 비활성 `--text-secondary` | 활성 탭 그림자 `color-mix(in srgb, var(--shadow-ink) 14%, transparent)` | 문장 내 조사 슬롯도 A(`--accent-primary`) / B(`--accent-secondary`)로 즉각 색동기화 |
| **Sec 04 연습 아레나 & 피드백** | 문제 카드 `--bg-surface`, 정답 옵션 `--bg-tint-primary`, 오답 옵션 `color-mix(in srgb, var(--accent-highlight) 12%, var(--bg-surface))` | 기본 `--text-primary`, Primary CTA 채움 버튼 `--text-on-accent`, Racha 배지 `--accent-secondary` | 정답 `border-color: var(--accent-primary)`, 오답 `border-color: var(--accent-highlight)` | 진행률 바 채움 `linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))` |
| **최종 릴레이 카드 (`#pt-next`)** | `--bg-surface` | 제목 `--text-primary`, Kicker `--accent-primary`, CTA `.b.p` (`--accent-primary` + `--text-on-accent`) | `1px solid var(--border-subtle)` | `hangul3.html`의 `.hg-relay`와 1:1 시각 통일 |

### 4.3 다크모드 · 브레이크포인트 · 스코프 헌법 준수 규칙

1. **다크모드 정책**: `css/token.css` L93–135에 의해 **`@media (min-width: 761px)` 데스크톱에서만** 다크모드 허용(`vc-theme` `localStorage` 키는 `js/theme-init.js` + `js/nav.js`만 독점 제어). `particulas.css`에는 별도 다크모드 분기나 하드코딩 색상을 작성하지 않으며, 모든 표면·보더·그림자가 시맨틱 토큰으로 자동 반전됩니다.
2. **모바일 라이트 모드 강제**: `<= 760px`에서는 `theme-init.js`와 `nav.js`가 `data-theme="light"`를 강제하며, `css/token.css` L159–164에서 `--header-h: 0px`, `--space-section-y: var(--s8)`로 자동 전환됩니다.
3. **공식 브레이크포인트 2개 엄수**: `particulas.css`의 모든 `@media` 너비 쿼리는 **`@media (max-width: 960px)`** 및 **`@media (max-width: 760px)`** 단 2개만 사용합니다 (`480px`, `600px`, `1024px`, `1200px` 등 임의 브레이크포인트 절대 금지).
4. **GNB 스코프 보호**: 페이지 내 `<nav>` 요소(`nav.pt-index`, `nav.sub-bar-nav`)는 `style.css`의 `header nav` 규칙과 충돌하지 않으므로 `header nav`에 대한 오버라이드를 절대 추가하지 않습니다.

---

## 5. 모바일(360px–390px) & 접근성(WCAG 2.1 AA) 방어 설계

### 5.1 모바일(360px–390px) 가로 오버플로 0% 방어 체크리스트

- [ ] **전역 컨테이너 안전장치**: `.pt-main` 및 모든 내부 그리드 자식 요소에 `min-width: 0` 명시, 그리드 트랙은 `minmax(0, 1fr)` 사용 (`1fr` 단독 사용으로 인한 긴 스페인어 단어 넘침 차단).
- [ ] **`.sub-bar` 햄버거 버튼 회피**: `style.css` L432의 `padding: var(--s2) calc(var(--s7) + var(--s3)) 0 var(--s3)`를 그대로 상속하여 우측 상단 플로팅 `.stripe-burger`(48×44px)와 4개 섹션 탭이 겹치지 않도록 보장 (`flex-wrap: wrap` 유지).
- [ ] **세그먼트/필터 알약 줄바꿈 전략**:
  - 섹션 01 역할 필터(4개) 및 섹션 04 모듈 필터(7개)는 가로 강제 스크롤 대신 `display: flex; flex-wrap: wrap; gap: var(--s1)` 또는 2열 그리드로 감싸 360px에서 잘림/숨김 없는 탐색 보장.
  - 섹션 02 명사 카테고리 3탭(`Sin Batchim`, `Con Batchim`, `Especial ㄹ`)은 `<=760px`에서 `grid-template-columns: repeat(3, minmax(0, 1fr))` + `white-space: normal; text-align: center` 적용 (`.hg-tabs` 패턴 계승).
- [ ] **Sticky 상세 카드 해제**: `@media (max-width: 960px)`에서 섹션 01 아틀라스를 1열 스택으로 전환하고 우측 상세 카드의 `position: static` 복원. 모바일에서 타일 클릭 시 상세 카드로 부드럽게 스크롤(`scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "nearest" })`) 제공.
- [ ] **터치 타겟 44×44px 최저선**: 모든 조사 타일, 60명사 칩, A/B 스위치, 4지선다 버튼, 필터 칩, `nav.pt-index` 링크의 `min-height: 44px` 이상 보장.
- [ ] **긴 한국어 예문·발음 줄바꿈**: 발음 표기 `[도서관에서 공부해요]` 및 결합 공식 블록에 `overflow-wrap: anywhere` / `flex-wrap: wrap` 적용하여 360px 뷰포트 이탈 0px 보장.
- [ ] **하단 CTA 풀폭 전환**: `@media (max-width: 760px)`에서 `.pt-arena-next`, `.pt-relay .b` 버튼 `width: 100%; justify-content: center` 적용.

### 5.2 접근성(WCAG 2.1 AA) 방어 매트릭스

| 항목 | 적용 규칙 | 검증 기준 |
| :--- | :--- | :--- |
| **헤딩 계층 (`h1→h2→h3`)** | 페이지 전체 **`<h1>` 단 1개**(`#pt-title`). 각 섹션 제목은 `<h2>`(`#pt-intro`, `#pt-atlas`, `#pt-lab`, `#pt-contrast`, `#pt-arena`, `#pt-next`), 내부 카드 소제목은 `<h3>`. 건너뛰기(`h1→h3`) 금지. | DOM 헤딩 아웃라인 검사 통과 |
| **버튼 타입 명시** | HTML 정적 버튼과 JS `el("button")` 동적 버튼 **100%에 `type="button"` 명시** (폼 미존재 시에도 기본 `submit` 오동작 방지). | `button:not([type])` 0건 |
| **다국어 `lang="ko"` 마킹** | 모든 한국어 조사, 명사, 음절, 예문, 연음 발음 `<span>`/`<strong>`에 `lang="ko"` 부여 (스페인어 스크린리더가 한글을 묵음 처리하지 않고 한국어 음성으로 전환). | 모든 한글 토큰 노드 `lang="ko"` 검사 |
| **라이브 리전 (`aria-live`)** | Sec 00 플립 결과, Sec 01 상세 카드 전환, Sec 02 받침 분해 결과, Sec 03 뉘앙스 변화 패널, Sec 04 정답/오답 피드백 & Racha에 `aria-live="polite"` 적용. DB 로드 오류만 `role="alert"`. | 키보드·스크린리더 상태 낭독 확인 |
| **ARIA 역할 & 상태** | 필터 그룹 `role="tablist"` / `aria-selected`, 토글 타일 `aria-pressed`, A/B 스위치 `role="radiogroup"` / `role="radio"` / `aria-checked`, 진행률 바 `role="progressbar"` + `aria-valuenow`. | 키보드 `Tab` / `Enter` / `Space` 완전 조작 |
| **색맹·대비 안전성** | (1) 정답(`✓ Correcto`)·오답(`✕ Casi`)·`ㄹ` 예외(`★ Excepción ㄹ`)는 색상 단독 의존 금지, **아이콘 + 텍스트 라벨 + 보더** 3중 신호 병행. (2) `--accent-secondary`(`#F97316`)와 `--accent-highlight`(`#FF3B5C`)는 라이트 배경 위 소형 본문 글자로 직접 사용하지 않고 보더/아이콘/틴트 배경으로 활용하며, 채움 버튼은 반드시 `--accent-primary` + `--text-on-accent`(대비 4.5:1+ 충족) 사용. | 라이트·다크 모드 대비율 >= 4.5:1 (일반 텍스트), >= 3:1 (대형/UI) |
| **모션 저감 (`prefers-reduced-motion`)** | `style.css` 전역 규칙 외에 `particulas.css`에서도 플립 도식, 프로그레스 바, 드로어 셰브론의 `transition`/`animation`을 `none`으로 명시적 차단. | OS Reduced Motion 활성화 시 정적 즉시 전환 |
| **포커스 가시성** | `style.css` L45–49의 `:focus-visible { outline: 3px solid var(--accent-secondary); outline-offset: 3px; }` 전역 링 절대 억제 금지(`outline: none` 금지). | 키보드 순회 시 모든 요소 포커스 링 선명 |

---

## 6. 스페인어 브랜드 보이스(Tono y Voz) 가이드

### 6.1 핵심 보이스 4대 원칙 (`README.md` 제7원칙 준수)
1. **100% `tú` 명령형 버튼**: 모든 액션 버튼은 반드시 2인칭 단수 명령형 동사로 시작합니다 (부정사 `-ar/-er/-ir` 금지).
2. **항상 `nosotros`**: 브랜드 화자는 결코 `yo`가 아닌 **`nosotros`** (`te explicamos`, `te prometemos`, `diseñamos para ti`).
3. **범스페인어 중립 어휘 (Pan-Hispanic Neutral)**: 스페인 지역 한정(`vosotros`, `coger`, `ordenador`)이나 특정 국가 속어를 피하고, 멕시코·콜롬비아·아르헨티나·스페인·페루·칠레 어디서나 자연스러운 중립 스페인어를 사용합니다 (`celular / móvil` 병기 또는 중립 어휘 `teléfono`, `computadora` 대신 `pantalla` 등).
4. **영어 번역투·언어학 전문용어 배제 (Zero Anglicisms & Zero Jargon Shock)**: 학습자를 주눅 들게 하는 학술 용어나 영어 직역 표현을 일상 스페인어 은유로 치환합니다.

### 6.2 금지어 ↔ 권장어 치환 사전

| 절대 금지 (✕) | Vamos Coreano 표준 (○) | 사유 |
| :--- | :--- | :--- |
| `Explorar`, `Combinar`, `Comprobar`, `Enviar`, `Practicar` | **`Explora`**, **`Combina`**, **`Comprueba`**, **`Envía`**, **`Practica`** | 부정사 대신 `tú` 명령형 필수 |
| `Marcador de tópico`, `Partícula de tema (as for…)` | **`Etiqueta de tema («de qué hablamos»)`** | 영어 `topic marker` 직역 배제 |
| `Alomorfo`, `Coda silábica`, `Resilabificación` | **`Dos formas según el Batchim`**, **`Consonante final (Batchim)`**, **`Sonido unido`** | 입문자 전문용어 장벽 제거 |
| `Feedback`, `Streak`, `Toggle`, `Random` | **`Explicación`**, **`Racha`**, **`Cambia / Alterna`**, **`Al azar`** | 불필요한 영어 차용어 배제 |
| `Vosotros podéis practicar` | **`Puedes practicar`** | 범스페인어권 `tú` 통일 |
| `eun/neun`, `i/ga`, `euro/ro` (로마자 발음 안내) | **`은/는`**, **`책은 [채근]`**, **`서울로 [서울로]`** | 로마자 의존 근절, 한글 발음 직관화 |

### 6.3 섹션별 확정 스페인어 UI 카피 제안

| 위치 | 확정 UI 카피 (Español) |
| :--- | :--- |
| **Sub-bar Back** | `Volver a Recursos` |
| **Sub-bar Tabs (4)** | `Atlas` · `Laboratorio` · `Matices` · `Práctica` |
| **Hero Badge** | `GUÍA INTERACTIVA · GRAMÁTICA ESENCIAL` |
| **Hero H1** | `¿Las partículas coreanas te confunden? Aquí por fin tienen sentido.` |
| **Sec 00 Title / CTA** | `¿Por qué el coreano pega etiquetas detrás?` / 버튼: `Invierte el orden` |
| **Sec 01 Title / Filters** | `Las 10 familias esenciales` / `Todas (10)` · `Esenciales (3)` · `Lugar y Dirección (4)` · `Enfoque y Comparación (3)` |
| **Sec 02 Title / CTA** | `Prueba el Batchim en vivo` / 탭: `Sin Batchim` · `Con Batchim` · `Especial ㄹ` / 버튼: `Prueba otro sustantivo` |
| **Sec 03 Title / Label** | `Cambia una partícula, cambia la intención` / 라벨: `Lo que realmente dices en español` |
| **Sec 04 Title / CTAs** | `Entrena con 180 frases reales` / `Comprueba` · `Continúa` · `Repite los errores` · `Empieza otra ronda` |
| **Relay CTA (`#pt-next`)** | `Empieza el Quiz de Partículas` (Primary) · `Explora TOPIK I · 1500` (Secondary) |

---

## 7. Phase 1–4 단계별 프로덕션 이관 체크리스트

### Phase 1: 언어학 DB 설계 & 데이터 무결성 구축 (`token_fire/`)
- [ ] `token_fire/particulas-db.d.ts`: TypeScript 엄격 타입 정의 (`ParticleFamily`, `LabNoun`, `MinimalPair`, `ArenaQuestion`, `ParticulasDB`).
- [ ] `token_fire/particulas-db.json`:
  - 10가족 아틀라스 (각 3개 예문 = 30예문, 모든 예문에 한글 실전 연음 발음 포함, 로마자 0건)
  - 60명사 풀 (`Sin Batchim` 20 + `Con Batchim` 20 + `Especial ㄹ` 20 — 유니코드 종성 실측 검증)
  - 12 최소대립쌍 (`은/는↔이/가` 3, `에↔에서` 3, `도↔만` 3, `에게↔에` 3)
  - 180 문맥 빈칸 문제 (6모듈 × 30문항, 모든 오답 선택지에 개별 스페인어 진단 `diagEs` 필수)
- [ ] `token_fire/particulas-quiz-deck.json` + `token_fire/particulas-quiz-deck.js`:
  - `js/quiz-engine.js`의 `normalizeDeckData()`와 100% 호환되는 180개 고유 구절 쌍 (6모듈 × 30, `krClean`·`normEs` 충돌 0건).

### Phase 2: 프론트엔드 스테이징 구현 (`token_fire/`)
- [ ] `token_fire/particulas.html`: 시맨틱 HTML5, 단일 `<h1>`, `sub-bar`, `nav.pt-index`, 5개 섹션 컨테이너, `lang="ko"` 마킹, SEO 메타 태그 완비.
- [ ] `token_fire/particulas.css`: `css/token.css` 45개 외부 시맨틱/스케일 토큰만 사용, 960px/760px 2개 브레이크포인트, `prefers-reduced-motion` 블록 포함.
- [ ] `token_fire/particulas-engine.js`: Pure DOM API(`innerHTML` 0건), 100% Stateless(`localStorage`/`sessionStorage` 0건), 실시간 유니코드 종성 분해 + `ㄹ` 예외 + 연음 계산 + 4섹션 인터랙션 + 180문항 아레나 + `IntersectionObserver` 서브바 스크롤 스파이.

### Phase 3: 자동화 회귀 검증 (Windows PowerShell 5.1 검증 명령어)

이관 전 `token_fire/` 산출물에 아래 PowerShell 5.1 감사 명령어를 모두 실행해 **위반 0건**을 확인합니다.

```powershell
# 1. CSS 디자인 헌법 감사: 하드코딩 hex/rgb/rgba, --p-* 참조, 2글자 레거시 변수, 미정의 --s10/--s13 검출 (0건 필수)
Select-String -Path "c:\Project\vamoscoreano\token_fire\particulas.css" -Pattern "(#[0-9a-fA-F]{3,8}\b|rgba?\(|--p-|--s10\b|--s13\b|--(bg|tx|bd|bl|or|cr)\b)"

# 2. 브레이크포인트 감사: 960px / 760px 이외의 max-width/min-width 쿼리 검출 (0건 필수)
Select-String -Path "c:\Project\vamoscoreano\token_fire\particulas.css" -Pattern "@media.*\((min|max)-width:\s*(?!960px|760px|761px)"

# 3. JS 보안 & Stateless 감사: innerHTML, outerHTML, insertAdjacentHTML, localStorage, sessionStorage 검출 (0건 필수)
Select-String -Path "c:\Project\vamoscoreano\token_fire\particulas-engine.js" -Pattern "(innerHTML|outerHTML|insertAdjacentHTML|document\.write|localStorage|sessionStorage)"

# 4. HTML 접근성 감사: <h1> 개수(정확히 1개) 및 type 미지정 <button> 검출 (0건 필수)
(Select-String -Path "c:\Project\vamoscoreano\token_fire\particulas.html" -Pattern "<h1\b").Count
Select-String -Path "c:\Project\vamoscoreano\token_fire\particulas.html" -Pattern "<button(?![^>]*\btype=)"

# 5. JSON 데이터 무결성 감사: 10가족, 60명사(20/20/20 + ㄹ 종성 검증), 12쌍, 180문항, 퀴즈덱 충돌 0건
$db = Get-Content -Raw -Encoding UTF8 "c:\Project\vamoscoreano\token_fire\particulas-db.json" | ConvertFrom-Json
"Families: $($db.families.Count) (expect 10)"
"LabNouns: $($db.labNouns.Count) (expect 60)"
"Pairs:    $($db.minimalPairs.Count) (expect 12)"
"ArenaQ:   $($db.arenaQuestions.Count) (expect 180)"
$deck = Get-Content -Raw -Encoding UTF8 "c:\Project\vamoscoreano\token_fire\particulas-quiz-deck.json" | ConvertFrom-Json
"DeckItems: $($deck.items.Count) | Unique krClean: $(($deck.items | Select-Object -ExpandProperty krClean -Unique).Count) | Unique es: $(($deck.items | Select-Object -ExpandProperty es -Unique).Count)"
```

- [ ] **브라우저 실사 QA**:
  - 데스크톱 `1440px` 라이트/다크 모드 전환 (`#th` 토글 및 새로고침 FOUC 0건)
  - 태블릿 `960px` 1열 스택 전환 & GNB 압축 확인
  - 모바일 `360px` / `390px` 가로 스크롤(`document.documentElement.scrollWidth <= window.innerWidth`), 라이트 모드 강제 고정, `.stripe-burger` 비간섭, 44px 터치 타겟 확인
  - 키보드 전용 내비게이션 (`Tab`, `Enter`, `Space`) 및 `prefers-reduced-motion: reduce` 확인

### Phase 4: 프로덕션 이관 & 통합 배포 (승인 후 실행)
- [ ] `token_fire/` 7개 파일을 [2.2 매핑표](#22-token_fire--프로덕션-drop-in-파일-매핑)에 따라 프로덕션 경로로 복사 (`resource/particulas.html`, `css/particulas.css`, `js/particulas-engine.js`, `data/particulas-db.json`, `data/particulas-db.d.ts`, `data/particulas-quiz-deck.json`, `data/particulas-quiz-deck.js`).
- [ ] `practica.html`: Patch A 적용 (Slot 3 라이브 카드 + Slot 4 `Próximamente` 2×2 균형 + 메타 갱신).
- [ ] `resource.html`: Patch B 적용 (피드 최상단 `[03]` 카드 추가 + 정적 건수 `3` + 메타 갱신).
- [ ] `data/quiz-registry.json` (+ `js/quiz-engine.js` 폴백/딥링크): Patch C 적용 후 `practica/quiz.html`에서 Deck #2 5개 모드 전수 테스트.
- [ ] `sitemap.xml`: Patch D 적용 (`https://vamoscoreano.link/resource/particulas.html`).
- [ ] `index.html`: Patch E 적용 (섹션 5 Bento Card A 팬 카드 문구 정렬).
- [ ] 프로덕션 전체 링크 크롤링 및 Google Search Console 색인 제출.
