# VAMOS COREANO — Hangul 3-Part Series Blueprint (`hangul1` · `hangul2` · `hangul3`)

이 문서는 **Vamos Coreano 한글 기초 자모음 3부작 시리즈**의 아키텍처, 교육 범위, 인터랙션 규칙, 파일 구조를 고정하기 위한 단일 기준서(Single Source of Truth)입니다.  
구현 단계에서 스코프가 불어나거나 디자인·데이터 구조가 흐트러지지 않도록 모든 작업은 이 문서와 루트 [README.md](../README.md)의 디자인 헌법을 따릅니다.

---

## 1. 핵심 포지셔닝 & 비목표 (Scope Guardrails)

### 브랜드 포지셔닝
- **핵심 메시지**: *"El Hangul explicado para oídos hispanohablantes — sin pasar por el filtro del inglés."*
- **짧은 호흡 설계**: 한 페이지에 40자+받침을 몰아넣지 않고, 학습자가 매 파트마다 **짧은 개념 → 즉각적인 손 조합/비교 체험 → 미니 체크 → 다음 파트 릴레이**를 경험하도록 3개 파트로 분리합니다.
- **어조(Tono y Voz)**: 루트 `README.md` 준수 — 모든 안내와 버튼은 스페인어 `tú` 명령형 동사로 시작하고(`Combina`, `Compara`, `Practica`, `Continúa`), 1인칭은 항상 `nosotros`를 사용합니다.

### 명시적 비목표 (현재 단계에서 절대 넣지 않는 것)
- **오디오·비디오 완전 배제**: 추후 확장 가능성은 열어두되, 현재 설계 및 UI에는 **재생 버튼·오디오 바·비디오 플레이어 자리(Placeholder)조차 배치하지 않습니다.**
- **계정·저장 기능 배제**: 100% Stateless(로그인·`localStorage` 의존 없음, 즉시 체험).
- **단일 DB 선제 구현 보류**: 추후 단일 통합 DB(`data/hangul-db.json`)로 확장하되, 기본 페이지 골격 및 설계 확정 전까지 불필요한 더미 데이터를 미리 증식시키지 않습니다.

---

## 2. 3부작 시리즈 맵 (URL & 학습 범위)

| 파트 | 파일 경로 | Canonical URL | 핵심 학습 범위 | 완료 후 학습자 도달 목표 |
| :--- | :--- | :--- | :--- | :--- |
| **Part 1** | `resource/hangul1.html` | `/resource/hangul1.html` | **기본 모음 10** + **기본 자음 14** + **CV 조합** | 받침 없는 기본 글자(좌우/상하 배치 원리, 초성 `ㅇ` 묵음)를 스스로 조합하고 읽기 |
| **Part 2** | `resource/hangul2.html` | `/resource/hangul2.html` | **쌍자음 5** + **복합 모음 11** + **자음 3중 비교** | 평음·격음·경음(`ㄱ/ㅋ/ㄲ` 등) 차이를 직관적으로 구분하고, 복합 모음 11자를 조합 공식으로 이해·조합하기 |
| **Part 3** | `resource/hangul3.html` | `/resource/hangul3.html` | **받침 7종성** + **CVC · CVCC 조합 & 연습** | 27개 받침이 7개 대표음으로 정리되는 원리와 미파음(입을 닫고 끊기)을 체득 → `TOPIK I 1500` / `Despegue` 진입 준비 완료 |

---

## 3. 공통 페이지 골격 (3페이지 일관 구조)

세 페이지 모두 동일한 4단계 리듬과 DOM 섹션 앵커를 유지합니다 (`One Action, One Screen`).

1. **상단 네비게이션 & 시리즈 스텝바**
   - `Volver a Recursos` (`../resource.html`)
   - 3단계 릴레이 스텝바 (`1. Básicos (CV)` → `2. Dobles y Compuestas` → `3. Batchim (CVC · CVCC)`)
2. **Hero 헤더 (`#hg-hero`)**
   - 파트 배지 (`PARTE 1 DE 3` / `PARTE 2 DE 3` / `PARTE 3 DE 3`), 타이틀, 1~2줄 핵심 목표
3. **본문 학습 & 인터랙션 존 (`#hg-learn`, `#hg-lab`, `#hg-check`)**
   - `#hg-learn`: 핵심 개념·자모음 카드 탐색
   - `#hg-lab`: 해당 파트의 메인 인터랙티브 실험실 (조합기 / 비교기)
   - `#hg-check`: 3~5문제 초미니 즉시 확인 체크
4. **하단 릴레이 CTA (`#hg-next`)**
   - `Hangul 1` → `Hangul 2` → `Hangul 3` → `TOPIK I · Vocabulario 1500` (`topik1.html`) / `Despegue` (`../class.html`)

---

## 4. 파트별 상세 인터랙션 명세

### PART 1 — `resource/hangul1.html` (`data-hangul-part="1"`)
- **학습 범위**:
  - 기본 모음 10: `ㅏ ㅑ ㅓ ㅕ ㅗ ㅛ ㅜ ㅠ ㅡ ㅣ`
  - 기본 자음 14: `ㄱ ㄴ ㄷ ㄹ ㅁ ㅂ ㅅ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ`
  - CV 조합 규칙: 세로 모음(`ㅏ ㅑ ㅓ ㅕ ㅣ`)은 자음 오른쪽, 가로 모음(`ㅗ ㅛ ㅜ ㅠ ㅡ`)은 자음 아래쪽 배치, 초성 `ㅇ`은 스페인어 `h`처럼 묵음
- **인터랙션**:
  1. `#hg-learn`: 모음 10 / 자음 14 탭 전환 카드 + 터치 시 스페인어 발음 직관 비교 및 조음 힌트 표시
  2. `#hg-lab`: **CV 실시간 블록 조합기** (`14 × 10`) — 초성+중성 선택 시 조합 글자, 좌우/상하 블록 시각화, 스페인어 발음 힌트, 대표 기초 단어 1개 즉시 표시
  3. `#hg-check`: 받침 없는 실전 CV 기초 단어 읽기 미니 체크 (5문제)

### PART 2 — `resource/hangul2.html` (`data-hangul-part="2"`)
- **학습 범위**:
  - 쌍자음 5: `ㄲ ㄸ ㅃ ㅆ ㅉ`
  - 자음 3중 대립 비교: `ㄱ/ㅋ/ㄲ`, `ㄷ/ㅌ/ㄸ`, `ㅂ/ㅍ/ㅃ`, `ㅅ/ㅆ`, `ㅈ/ㅊ/ㅉ`
  - 복합 모음 11: `ㅐ ㅔ ㅒ ㅖ ㅘ ㅙ ㅚ ㅝ ㅞ ㅟ ㅢ`
- **인터랙션**:
  1. `#hg-learn`: **자음 3중 대립 비교기** (5개 계열 선택 → 공기량/긴장도 시각 게이지 + 스페인어 비교 팁 + 최소대립쌍 단어 예 `불/풀/뿔`, `달/탈/딸`) + **복합 모음 11자 공식 분해 카드** (`ㅗ + ㅏ = ㅘ`, `ㅜ + ㅓ = ㅝ`, 현대 `ㅐ/ㅔ` 실전 팁)
  2. `#hg-lab`: **확장 CV 조합기** (`19자음 × 21모음`) — Part 1 조합 엔진 재사용
  3. `#hg-check`: 쌍자음·복합모음 구별 미니 체크 (5문제)

### PART 3 — `resource/hangul3.html` (`data-hangul-part="3"`)
- **학습 범위**:
  - 받침 7종성 대표음: `ㄱ, ㄴ, ㄷ, ㄹ, ㅁ, ㅂ, ㅇ` (27개 받침 → 7소리 압축 원리 + 미파음 설명)
  - **CVC** 음절 조합 및 대표 발음 변화 (`꽃 → [꼳]`, `밖 → [박]`)
  - **CVCC (겹받침)**: 실전 빈출 TOP 5(`닭, 삶, 없, 앉, 읽`) 중심 + 전체 11개 선택 펼치기
- **인터랙션**:
  1. `#hg-learn`: **7종성 대표음 압축 맵** (7개 대표음 카드 클릭 시 소속 받침군 + 미파음 팁 표시) + **CVCC 겹받침 실전 보드**
  2. `#hg-lab`: **CVC / CVCC 3단 블록 조합기** (`초성 + 중성 + 받침`) — 조합 글자 및 7종성 기준 실제 대표 발음 자동 계산
  3. `#hg-check`: 받침 대표음·CVC/CVCC 읽기 미니 체크 (5문제)

---

## 5. 확정 단일 DB 스키마 (`data/hangul-db.json` v2.1 · `data/hangul-db.d.ts`)

추후 웹(Part 1·2·3), PDF 치트시트/워크북, `Práctica` 한글 퀴즈, 음운 변동 규칙 확장이 **DB 재설계 없이** 모두 호환되도록 **다축 언어학 메타데이터**와 **화면 표시 그룹(`ui_group`)**을 완전히 분리한 v2.1 스키마입니다.  
*(훈민정음 제자원리 `originEs`, 영어식 로마자, 정적 조합표, SVG 경로, 빈 오디오/비디오 키, 연음 `liaisonPreview`는 의도적으로 배제합니다.)*

### 5대 언어학 무결성 규칙 (예외 금지)
1. **`ㅎ` (성문 마찰음)**: `onset.place = "glottal"`, `onset.manner = "fricative"`, `laryngeal = "none"`, `features`에 `"spread_glottis"` 포함 (`"aspirated"` 절대 금지).
2. **`ㅅ` / `ㅆ` (치조 마찰음)**: `onset.place = "alveolar"`, `onset.manner = "fricative"` 동일, `laryngeal`만 `"lenis"`(`ㅅ`) / `"fortis"`(`ㅆ`) 구분 (`ㅅ`의 `features`에 `"spread_glottis"` 포함).
3. **`ㅇ` (초성·종성 역할 분리)**: `onset`은 `place/manner/ipa = null, is_silent = true`, `coda`는 `allowed = true, place = "velar", manner = "nasal", ipa = "ŋ", neutralized_to = "ㅇ"`.
4. **`ㄹ` (치조 유음)**: `major_class = "sonorant"`, `laryngeal = "none"`, `onset.ipa = "ɾ"`(탄설음), `coda.ipa = "l"`(설측음).
5. **치조구개 파찰음 & 7종성 제약**: `ㅈ·ㅉ·ㅊ`의 `onset.place = "alveolo_palatal"`, `ㄸ·ㅃ·ㅉ`은 `coda.allowed = false, neutralized_to = null`, 나머지 16자음은 7종성 대표음 정확 매핑.

### 최상위 구조 (타입 상세는 [hangul-db.d.ts](../data/hangul-db.d.ts) 참조)
- `meta`: 버전(`2.1`), 파트별 자모음(`consonantsPart1`/`consonantsPart2`, `vowelsBasic`/`vowelsCompound`)·받침·연습단어 수
- `consonants` (19개 — `KoreanConsonant`): `char`, `part`, `choIdx`, `jongIdx`, `major_class`, `laryngeal`, `features`, `onset`, `coda`, `contrast_series`, `ui_group`, `nameKr`, `air` (`0|1|2|null`), `tension` (`1|2|3|null`), `strokes`, `strokeGuideEs`, `esApprox`, `esHint`, `tipEs`, `initialVsMedial`, `confusableWith`, `trapEs`, `sample`
- `vowels` (21개 — `KoreanVowel`): `char`, `part`, `jungIdx`, `layout`, `formula`, `ipa`(대괄호 없는 순수 기호, 현대 한국어 기준 `ㅚ="we"`, `ㅟ="wi"`), `strokes`, `strokeGuideEs`, `esApprox`, `esHint`, `tipEs`, `confusableWith`, `trapEs`, `sample`
- `consonantFamilies` (5개 — `ConsonantFamily`): `series_id`, `place`, `manner`, `labelEs`, `members`, `contrastTipEs`, `minimalPairs`
- `batchim` (Part 3): `sevenSounds` (7종성 대표음) + `doubleBatchim` (11개 겹받침 CVCC)
- `practiceWords`: `part1` (순수 CV 16단어) / `part2` (무받침 쌍자음·복합모음 16단어) / `part3` (받침 18단어, `batchimType: "single"|"double"` 분리)
- `miniChecks`: `part1`, `part2`, `part3` 각 5문제 즉시 확인 체크 (정답 위치 분산 + 프론트 셔플)

---

## 6. 기술 아키텍처 & 코드 절약 원칙

- **공통 자산 1세트로 3페이지 구동** (페이지별 CSS/JS 중복 생성 금지):
  - HTML 3개: `resource/hangul1.html`, `hangul2.html`, `hangul3.html` (각 `<body data-hangul-part="1|2|3">`)
  - 단일 통합 DB 1개: `data/hangul-db.json`
  - 공통 스타일 1개 *(Phase 3 생성)*: `css/hangul.css`
  - 공통 엔진 1개 *(Phase 3 생성)*: `js/hangul-engine.js`
- **음절 조합 제로 용량 계산**:
  - 모든 한글 음절 조합은 이미지/정적 테이블 없이 유니코드 조합 공식 `String.fromCharCode(0xAC00 + (cho * 21 + jung) * 28 + jong)`으로 실시간 생성합니다.
- **디자인 헌법 준수 (`README.md`)**:
  - `css/token.css` 시맨틱 토큰만 사용 (하드코딩 hex/rgba 및 `--p-*` 직접 참조 금지)
  - 폰트 2종(`Bricolage Grotesque`, `Pretendard`), 6단계 타입 스케일, 8pt 간격(`--s1..--s14`)
  - 공식 브레이크포인트 2개(`960px`, `760px`)만 사용, 모바일 터치 타겟 최소 `44px` 이상, 모바일 라이트 모드 고정

---

## 7. 단계별 진행 체크리스트

- [x] **Phase 0**: 3부작 아키텍처 설계 및 기준 문서(`docs/HANGUL_SERIES_README.md`) 고정
- [x] **Phase 1**: `resource/hangul1.html`, `hangul2.html`, `hangul3.html` 기본 페이지 스캐폴딩 & SEO 메타 세팅
- [x] **Phase 2**: 단일 통합 DB(`data/hangul-db.json`) 스키마 확정 및 데이터 구축
- [x] **Phase 3**: 공통 스타일(`css/hangul.css`) + 공통 인터랙션 엔진(`js/hangul-engine.js`) 구현 (Part 1 → Part 2 → Part 3 순차 적용 완료)
- [x] **Phase 4**: 진입점 연결 — **`resource.html` 공식 허브 카드(1장 → `hangul1.html`) + `practica.html` 2번 슬롯 바로가기(`resource/hangul1.html`, 3번 슬롯 `Próximamente` 유지) 동시 오픈**, `sitemap.xml` 등록 및 최종 검증 완료
