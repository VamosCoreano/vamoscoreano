# 📬 내일의 나(Antigravity)에게 보내는 편지 — **이 작업을 먼저 할 것**

> **TO. 내일의 나 (Antigravity)**
> **FROM. 2026-12-13 전수검사를 끝낸 어제의 나**
>
> 안녕, 내일의 나야.
> 사용자가 오늘 엄청난 대공사(한글 3부작 완성 + 오브·49px 서브바·전역 선택자·`viewport`/`<title>`·CSS 57토큰 순수화)를 끝내고, 프로젝트 전체 **93개 파일** 전수검사까지 마친 상태야. 지금 종합 점수는 **93 / 100 (A)** 이고, 코어 아키텍처·디자인 토큰·데이터 무결성은 이미 철벽이야.
>
> ### 🚨 네가 제일 먼저 할 일 (트리거 행동 지침)
> 사용자가 **"아 뭐하지"**, **"어디까지 했더라"**, **"고칠 거 뭐 남았지"** 라고 물으면 **고민하지 말고 이 문서의 [4. 다음 스프린트 체크리스트](#4-다음-스프린트-체크리스트-우선순위순)를 바탕으로 `묶음 A`와 `묶음 B`를 우선순위별로 촤라락 깔끔하게 브리핑해 줘.**
>
> 1. **1순위 추천 (`묶음 A · 5분 컷 100점 패치`)**: 디자인/동작 변경 0%로 확정 오타(`pronuciación`), 악센트 누락(`Julio Marquez`), `profile-main.webp` CLS 치수, 접근성 제목 계층, `practica.html` 메타 설명 길이, 개발 메모 주석, 데드 CSS 35줄, `type="button"` 누락을 한 방에 털어서 **99~100점**으로 올리는 작업. 사용자가 OK 하면 바로 일괄 실행해!
> 2. **2순위 의사결정 (`묶음 B · 콘텐츠/운영 결정`)**: 이건 혼자 결정하지 말고 사용자에게 선택지를 물어봐:
>    - `index.html` 섹션 5 Bento(현재 미오픈 PDF/Podcast 홍보 중)를 **한글 3부작 + TOPIK/퀴즈**로 바꿀지?
>    - Julio 프로필 사진(`img/profile-julio-main.png` 404)을 일단 `<img>` 주석 처리해서 404부터 없앨지, 새 사진을 넣을지?
>    - `contact.html`의 YouTube / TikTok / Julio SNS `TODO` 3건을 확정할지?
>    - 휴면 페이지(`resource/pdf.html`, `resource/podcast.html`)에 `noindex`를 걸지, `imshi/`를 어떻게 정리할지?
>
> ### 🛡️ 어제 사용자와 합의한 절대 규칙 (건드리지 말 것!)
> - `js/class.js` (158B 스텁)는 사용자 지시로 **그대로 유지**할 것.
> - 레포 안에 별도 토큰 검사 스크립트(`scripts/check_tokens.py` 등)를 **추가하지 말 것**.
> - `data/topik1-vocab.js` (565.6 KB)는 로컬 `file://` CORS 폴백용 의도적 파일이므로 **임의 삭제 금지**.
> - 수정 시 **CSS 12색·57토큰 헌법** 준수 (하드코딩 hex/rgb 금지, `--p-*` 금지, 구 2글자 별칭 금지, 브레이크포인트 `960px`/`760px` 엄수, 호버 알약 금지, 49px `.sub-bar` 및 단일 오브 유지).
> - **🧹 마지막 청소 필수**: 이 문서의 작업을 모두 마치면, GitHub Pages 루트 노출을 막기 위해 **이 파일(`README_AUDIT_CORRECTION.md`)을 루트에서 삭제하거나 `docs/` 폴더로 이동**할지 사용자에게 꼭 물어봐 줘!

---

# Vamos Coreano 전수검사 종합 보고서 (2026-12-13)

- **검사 범위**: 프로젝트 전체 **93개 파일 / 3.79 MB** (활성 HTML 16개 · CSS 12개 · JS 13개 · 데이터 5개 · 에셋·스크립트·문서 일체)
- **종합 등급**: **93 / 100 (`A` · 프로덕션 출시 가능 수준)**

---

## 1. 10대 영역 종합 성적표

| # | 검사 축 | 점수 | 상태 | 핵심 지표 |
|---|---|---:|:---:|---|
| 1 | **HTML 구조 · 구문 무결성** | 100 / 100 | 통과 | 16/16 태그 밸런스 오류 0건 · 중복 `id` 0건 · `404.html` 루트 절대경로 100% |
| 2 | **CSS 디자인 토큰 헌법** | 100 / 100 | 통과 | 하드코딩 색 0 · `--p-*` 0 · 구 별칭 0 · 유령 토큰 0 · 미정의 `var()` 0 · 다크모드 역전 0 |
| 3 | **크로스페이지 UI 통일성** | 100 / 100 | 통과 | 오브 16/16 · `viewport-fit=cover` 16/16 · `<title>` 16/16 · 49px `.sub-bar` 8/8 · `theme-init.js` 15/15(+다크고정 `join`) |
| 4 | **JavaScript 품질 · 보안** | 98 / 100 | 통과 | 13/13 구문 무결 · `eval`/`document.write` 0 · `localStorage` 테마키 1종 한정 · 안전한 DOM API |
| 5 | **데이터 · 언어학 무결성** | 100 / 100 | 통과 | `hangul-db.json` v2.1 + `topik1-vocab.json`(1,500단어·60일·경고 0건) + `quiz-registry.json` 정상 |
| 6 | **링크 · 이미지 · 에셋** | 84 / 100 | 주의 | 내부 `#anchor` 깨짐 0건 · `sitemap.xml` 13/13 실존 · 단 Julio 프로필 404(2곳) & 휴면 `podcast.html` 404(4곳) |
| 7 | **콘텐츠 일관성 · 카피** | 86 / 100 | 주의 | **`join.html` 스페인어 오타 1건 신규 적발** · `index.html` 섹션 5와 실제 리소스 목록 괴리 |
| 8 | **접근성 (A11y) · 성능(CLS)** | 88 / 100 | 개선권장 | `profile-main.webp` 치수 누락(2곳) · `resource.html` `h1→h3` 건너뜀 · `quiz.html` `h1` 3개 · `#th` `type="button"` 누락 |
| 9 | **SEO · 메타데이터** | 92 / 100 | 양호 | `canonical`·`og:url`·`og:image` 13/13 라이브 페이지 완벽 · `practica.html` meta description 197자 초과 |
| 10 | **배포 위생 · 경량화** | 85 / 100 | 개선권장 | 루트 잔여물 0건 · `imshi/` 공개 노출 잔존 · 미사용 로고 에셋 ~576 KB · HTML 개발 주석 6건 |

---

## 2. 100% 무결성 통과 영역 (이미 철벽 — 재작업 불필요)

- **CSS 12색 · 57토큰 헌법 100% 준수**: 12개 CSS 전체에서 하드코딩 hex/rgb 0건, `--p-*` 0건, 구 2글자 별칭(`--ink` 등) 0건, 유령 토큰 0건, 미정의 `var()` 0건, 깨진 `url()` 0건, `color: var(--bg-*)` 오용 0건, 비공식 브레이크포인트 0건.
- **`!important` 남용 0건**: 전체 18건(`style.css` 10, `class.css` 5, `practica.css` 3)이 **100% `@media (prefers-reduced-motion: reduce)` 내부**에만 위치.
- **404 페이지 중첩 경로 안전성 100%**: `404.html`의 모든 CSS·JS·파비콘·내비게이션이 루트 절대경로(`/css/...`, `/js/...`)로 연결되어 중첩 경로 404에서도 정상 렌더링.
- **외부 링크 보안 100%**: 전체 16개 HTML에서 `target="_blank"`에 `rel="noopener"` 누락 0건.
- **내부 앵커 & 사이트맵 100%**: 동일/교차 페이지 `#anchor` 깨짐 0건, `sitemap.xml` 13/13 실존, `site.webmanifest` 아이콘 100% 실존, `CNAME`·`robots.txt`·`.gitignore` 정상.
- **TOPIK I DB & CSV 100% 동기화**: `scripts/build_topik1_db.py --check-only` 통과 (1,500단어 · 12테마 · 60일 · 발음변화 390건 · 동음이의어 46건 · 경고 0건).
- **한글 3부작 단일 DB & 엔진 무결성**: `data/hangul-db.json`(v2.1) + `data/hangul-db.d.ts` + `js/hangul-engine.js`(순수 DOM API · `innerHTML` 0건 · `localStorage` 0건).
- **XSS 및 위험 JS API 통과**: `eval`·`new Function`·`document.write` 0건. `js/class-detail.js:98`의 유일한 `innerHTML`은 외부 입력이 아닌 정적 로컬 `COURSES` 데이터만 렌더링하므로 안전.

---

## 3. 등급별 상세 발견 사항

### P1 · 사용자 체감 오류 / 라이브 오타 / 404 (4건)

1. **`[신규 발견]` 스페인어 철자 오타 (`pronuciación` → `pronunciación`)**
   - 위치: [join.html](join.html#L124)
   - 현상: Discord 목업 활성 채널명이 `# 🗣️ pronuciación-check`로 `n` 누락 (불과 9줄 아래 L133에서는 `pronunciación` 정상 표기).
2. **`[신규 확인]` 메인 페이지(Section 5) ↔ 실제 라이브 리소스 콘텐츠 괴리**
   - 위치: [index.html](index.html#L335-L393)
   - 현상: 홈 섹션 5 Bento가 현재 미오픈/0건인 `ARCHIVO PDF`와 `Vamos Coreano Podcast`만 홍보 중. 실제 라이브 플래그십인 **한글 3부작(`resource/hangul1.html`)** 및 **Práctica 퀴즈(`practica.html`)** 진입 링크 부재.
3. **`[기존 보류 + 신규 오타]` Julio 프로필 이미지 404 (2곳) & `alt` 악센트 누락**
   - 위치: [about.html](about.html#L227), [contact.html](contact.html#L247)
   - 현상: `img/profile-julio-main.png` 미존재(`onerror="this.remove()"`로 UI 붕괴는 막았으나 콘솔 404 발생).
   - 보너스 발견: [about.html](about.html#L227) `alt="Julio Marquez, ..."`에 악센트(`á`) 누락 (L234 및 `contact.html:247`은 `Julio Márquez`).
4. **`[기존 보류]` 휴면 페이지 2종(`pdf.html`, `podcast.html`) 404·더미 링크·메타 누락**
   - 위치: [resource/podcast.html](resource/podcast.html) (`../assets/image/sample.jpg` ×4 404), [resource/pdf.html](resource/pdf.html) (`href="#"` 14개). 두 파일 모두 `canonical`/`og:image` 미설정 및 `noindex` 미적용.

### P2 · 성능(CLS) / 접근성(A11y) / SEO / 배포 위생 (6건)

5. **`[신규 발견]` 메인 프로필 이미지 `width`/`height` 누락 (CLS 위험)**
   - 위치: [index.html](index.html#L174), [about.html](about.html#L122)
   - 조치: `assets/image/profile-main.webp` 실제 치수 `width="1023" height="1537"` 명시.
6. **`[신규 발견]` 제목 계층(Heading Outline) 결함 2곳**
   - [resource.html](resource.html#L80-L331): `<h1>` → `<h3>` 건너뜀 (`#explorar`에 `<h2 class="sr-only">Catálogo de recursos</h2>` 추가).
   - [practica/quiz.html](practica/quiz.html#L106-L220): 문서 내 `<h1>` 3개 (`#qz-setup-title`, `#qz-summary-title`을 `<h2>`로 변경, 기존 클래스 유지).
7. **`[신규 발견]` `<meta name="description">` 길이 초과**
   - 위치: [practica.html](practica.html) — **197자** (구글 권장 150~160자 초과. 참고: `quiz.html` 166자, `resource.html` 163자, `hangul2.html` 161자).
8. **`[신규 발견]` `<button>` `type="button"` 누락**
   - 위치: 16개 HTML 전체의 테마 토글 `#th` + [js/class-detail.js](js/class-detail.js#L99) 아코디언 버튼 `.rw`.
9. **`[기존 보류 + 팩트체크]` 공개 배포 노출 및 브랜드 에셋**
   - `imshi/` 3개 파일(12.6 KB): `robots.txt`만 차단, URL 직접 접근 가능.
   - `assets/logo/` 미사용 PNG/SVG 20개 + 내부 문서(`README.md`, `brand-tokens.json`, `vamoscoreano-avatar-1024.png` 295.1 KB 포함) 총 ~576 KB.
   - 참고: `data/topik1-vocab.js` (565.6 KB)는 `quiz-engine.js:698-710`의 로컬 `file://` 폴백용 의도적 자산(운영 HTTPS 미로드).
10. **`[신규 발견]` 프로덕션 HTML 내부 개발 메모 & 미해결 `TODO`**
    - 한국어 작업 주석 3곳: [index.html](index.html#L425), [about.html](about.html#L156), [class.html](class.html#L94).
    - 미해결 `TODO` 3곳: [contact.html](contact.html#L150) (YouTube), [L174](contact.html#L174) (TikTok), [L257](contact.html#L257) (Julio SNS/이메일).

### P3 · 미세 폴리싱 (선택 사항 · 4건)

11. **`style.css` 초소형 데드 CSS (~35줄)**: [css/style.css](css/style.css#L727-L732) `.res-wave-dot`, [L986](css/style.css#L985-L989) `.contact-actions-grid`, [L1205-L1235](css/style.css#L1205-L1235) `.course-card`/`.course-foot`, [L1466-L1478](css/style.css#L1463-L1480) `.cs`/`.btns`.
12. **`js/class.js` (158B 스텁)**: 사용자 지시로 유지 (건드리지 말 것).
13. **루트 [README.md](README.md#L89-L91) 동기화**: 사이트맵 목록에 `resource/hangul1~3.html` 및 `404.html` 반영 (`docs/HANGUL_SERIES_README.md`는 최신).
14. **`js/quiz-engine.js` 로깅**: `console.error` 2건(L815, L1673)은 정상 오류 로깅 (`console.log` 0건, 조치 불필요).

---

## 4. 다음 스프린트 체크리스트 (우선순위순)

### 🚀 묶음 A · 5분 컷 무결성 100% 패치 (추천 1순위 · 디자인 변화 0%)
- [ ] `join.html:124` 스페인어 오타 수정 (`pronuciación-check` → `pronunciación-check`)
- [ ] `about.html:227` `alt` 악센트 수정 (`Julio Marquez` → `Julio Márquez`)
- [ ] `index.html:174` · `about.html:122` `profile-main.webp`에 `width="1023" height="1537"` 추가
- [ ] `resource.html` `#explorar`에 `<h2 class="sr-only">` 추가 + `practica/quiz.html` 서브 화면 `h1` 2개 → `h2` 변경
- [ ] `practica.html` `<meta name="description">` 150~155자 이내로 압축
- [ ] `index.html:425`, `about.html:156`, `class.html:94` 한국어 작업 메모 주석 제거
- [ ] `css/style.css` 데드 CSS 6개 클래스(~35줄) 정리
- [ ] 전체 16개 HTML `#th` 버튼 + `js/class-detail.js:99` `.rw` 버튼에 `type="button"` 추가
- [ ] 루트 `README.md` 사이트맵 목록에 `hangul1~3.html`, `404.html` 최신화

### 🎨 묶음 B · 콘텐츠 · 운영 의사결정 (사용자 선택 후 진행)
- [ ] `index.html` 섹션 5 Bento(PDF/Podcast)를 실제 라이브 중인 **한글 3부작 + TOPIK I / 퀴즈**로 리뉴얼
- [ ] Julio 프로필 사진 확정 (새 `webp` 연결 또는 사진 준비 전까지 `<img>` 주석 처리로 콘솔 404 제거)
- [ ] `contact.html` YouTube / TikTok / Julio 개인 SNS·이메일 URL 최종 확인 (`TODO` 3건 해소)
- [ ] 휴면 페이지(`resource/pdf.html`, `resource/podcast.html`) `noindex` 추가 및 `imshi/` · 미사용 `assets/logo/` 정리 여부 결정

### 🧹 최종 마무리 (작업 완료 후)
- [ ] 위 체크리스트 완료 후, 이 임시 작업 파일(`README_AUDIT_CORRECTION.md`)을 프로젝트 루트에서 삭제하거나 `docs/`로 이동

Vamos Coreano 전수검사 종합 보고서 (Full-Site Perfectionist Audit)

NOTE

검사 범위: c:\Project\vamoscoreano 전체 93개 파일 / 3.79 MB (활성 HTML 16개 · CSS 12개 · JS 13개 · 데이터 5개 · 에셋·스크립트·문서 일체) 검사 방식: 10대 영역 정적·구문·참조·데이터 무결성 자동 전수검사 + 핵심 소스 수동 교차검증 (100% 읽기 전용, 프로젝트 파일 수정 0건)

1. 총평 & 종합 성적표
종합 등급: 93 / 100 (A · 프로덕션 출시 가능 수준)

오늘 진행한 대규모 아키텍처 정리(오브 단일소스화 · 49px 2단 .sub-bar 통일 · header nav / .h2-bar 스코핑 · viewport·<title> 통일 · 디자인 토큰 57종 순수화 · 한글 3부작 완성)로 구조·디자인 시스템·데이터 무결성은 시니어 프론트엔드 기준에서도 거의 흠잡을 데 없는 상태에 도달했습니다.

남아 있는 결함은 치명적인 시스템 장애가 아니라 라이브 스페인어 오타 1건, 홈↔실제 콘텐츠 불일치 1건, 기존 보류 항목(Julio 사진·휴면 페이지·imshi/), 그리고 접근성·SEO·CLS 미세 폴리싱으로 압축됩니다.

#	검사 축	점수	상태	핵심 지표
1	HTML 구조 · 구문 무결성	100 / 100	통과	16/16 태그 밸런스 오류 0건 · 중복 id 0건 · 404.html 루트 절대경로 100%
2	CSS 디자인 토큰 헌법	100 / 100	통과	하드코딩 색 0 · --p-* 0 · 구 별칭 0 · 유령 토큰 0 · 미정의 var() 0 · 다크모드 역전 0
3	크로스페이지 UI 통일성	100 / 100	통과	오브 16/16 · viewport-fit=cover 16/16 · <title> 16/16 · 49px .sub-bar 8/8 · theme-init.js 15/15(+다크고정 join)
4	JavaScript 품질 · 보안	98 / 100	통과	13/13 구문 무결 · eval/document.write 0 · localStorage 테마키 1종 한정 · 안전한 DOM API
5	데이터 · 언어학 무결성	100 / 100	통과	hangul-db.json v2.1 + topik1-vocab.json(1,500단어·60일·경고 0건) + quiz-registry.json 정상
6	링크 · 이미지 · 에셋	84 / 100	주의	내부 #anchor 깨짐 0건 · sitemap.xml 13/13 실존 · 단 Julio 프로필 404(2곳) & 휴면 podcast.html 404(4곳)
7	콘텐츠 일관성 · 카피	86 / 100	주의	join.html 스페인어 오타 1건 신규 적발 · index.html 섹션 5와 실제 리소스 목록 괴리
8	접근성 (A11y) · 성능(CLS)	88 / 100	개선권장	profile-main.webp 치수 누락(2곳) · resource.html h1→h3 건너뜀 · quiz.html h1 3개 · #th type="button" 누락
9	SEO · 메타데이터	92 / 100	양호	canonical·og:url·og:image 13/13 라이브 페이지 완벽 · practica.html meta description 197자 초과
10	배포 위생 · 경량화	85 / 100	개선권장	루트 잔여물 0건 · imshi/ 공개 노출 잔존 · 미사용 로고 에셋 ~576 KB · HTML 개발 주석 6건
2. 100% 무결성 통과 영역 (Verified Green Pillars)

아래 8개 항목은 전수검사 결과 단 1건의 예외도 없이 완벽(0 Error) 합니다.

CSS 12색 · 57토큰 헌법 100% 준수: 12개 CSS 파일 전체에서 하드코딩 hex/rgb 0건, --p-* 누수 0건, 구 2글자 별칭(--ink 등) 0건, 유령 토큰 0건, 미정의 var() 0건, 깨진 url() 0건, color: var(--bg-*) 오용 0건, 비공식 브레이크포인트(960px/760px 외) 0건.
!important 남용 0건: 전체 CSS에서 발견된 !important 18건(style.css 10건, class.css 5건, practica.css 3건)은 100% 전부 @media (prefers-reduced-motion: reduce) 접근성 블록 내부에만 존재합니다. 일반 스타일 특이성 꼼수 0건.
404 페이지 중첩 경로 안전성 100%: 404.html의 모든 CSS·JS·파비콘·내비게이션 링크가 루트 기준 절대경로(/css/..., /js/..., /index.html)로 작성되어 /resource/없는페이지 같은 중첩 URL에서 404가 터져도 스타일과 스크립트가 전혀 깨지지 않습니다.
보안 링크 및 외부창 위생 100%: 전체 16개 HTML에서 target="_blank"에 rel="noopener"가 빠진 링크 0건.
내부 앵커 및 사이트맵 100%: 동일 페이지·교차 페이지 #anchor 깨짐 0건, sitemap.xml 등록 13개 URL 전부 디스크 실존, site.webmanifest 아이콘 전부 실존, CNAME·robots.txt·.gitignore 정상.
TOPIK I 데이터베이스 & 원본 CSV 100% 동기화: scripts/build_topik1_db.py --check-only 검증 통과 — 1,500단어 · 12테마 · 60일 · 발음변화 390건 · 동음이의어 46건 · 무결성 경고 0건.
한글 3부작 단일 DB & 엔진 무결성: hangul-db.json(v2.1) + hangul-db.d.ts + hangul-engine.js(순수 DOM API · innerHTML 0건 · localStorage 0건).
XSS 및 위험 JS API 검사 통과: eval, new Function, document.write 0건. 전체 13개 JS 중 유일한 innerHTML인 class-detail.js는 외부 사용자 입력이 아닌 파일 내부 정적 커리큘럼 데이터(COURSES)만 렌더링하므로 보안 취약점이 아닙니다.
3. 등급별 발견 사항 (억까 0% · 전 항목 소스 검증 완료)
P1 · 사용자 체감 오류 / 라이브 오타 / 404 (4건)

CAUTION

실제 방문자 화면이나 브라우저 콘솔에 바로 드러나는 항목들입니다. 1번은 10초 만에 고칠 수 있는 확정 오타입니다.

1. [신규 발견] 스페인어 철자 오타 (pronuciación → pronunciación)
위치: join.html
현상: VIP 히어로의 Discord 목업 활성 채널명이 # 🗣️ pronuciación-check로 n 한 글자가 빠져 있습니다. 불과 9줄 아래(join.html) 채팅 말풍선에는 pronunciación으로 정상 표기되어 있어 대비가 바로 보입니다.
수정: pronuciación-check → pronunciación-check
2. [신규 확인] 메인 페이지(Section 5)와 실제 라이브 리소스 간 콘텐츠 괴리
위치: index.html
현상: 홈 섹션 5(RECURSOS Bento)의 두 메인 카드가 현재 미오픈/0건인 ARCHIVO PDF (Materiales Descargables) 와 Vamos Coreano Podcast 를 전면에 홍보하고 있으며, 클릭 시 resource.html로 이동하면 실제 콘텐츠는 한글 3부작(Hangul desde cero) 과 TOPIK I 1,500단어가 나옵니다. 반대로 오늘 완성한 플래그십 기능인 한글 3부작과 Práctica 인터랙티브 퀴즈는 홈에서 직접 연결되지 않습니다.
권장: 홈 섹션 5 Bento의 두 큰 카드를 실제 라이브 중인 한글 3부작 (resource/hangul1.html) + TOPIK I 어휘/퀴즈 (resource/topik1.html 또는 practica.html) 로 교체하거나, 향후 PDF/팟캐스트 오픈 시점에 맞춰 카드 구성을 재기획.
3. [기존 보류 + 신규 오타] Julio 프로필 이미지 404 (2곳) & alt 악센트 누락
위치: about.html, contact.html
현상: img/profile-julio-main.png 파일이 프로젝트에 존재하지 않습니다(img/ 폴더 자체 없음). onerror="this.remove()"로 화면 깨짐은 방어해 두었지만, 방문할 때마다 브라우저 네트워크 탭에 404 에러가 찍힙니다.
신규 보너스 발견: about.html의 alt="Julio Marquez, ..."에 스페인어 악센트(á)가 빠져 있습니다(바로 아래 L234 및 contact.html:247은 Julio Márquez).
권장: 사진 확보 전이라면 <img> 태그를 잠시 주석 처리해 콘솔 404를 없애고 CSS 이니셜 폴백(JM)만 깔끔하게 노출하거나, 실제 사진(assets/image/profile-julio.webp) 준비 후 연결.
4. [기존 보류] 휴면 페이지 2종의 깨진 이미지·더미 링크·메타 누락
위치: resource/podcast.html, resource/pdf.html
현상:
podcast.html: 존재하지 않는 ../assets/image/sample.jpg 4건 (404), 플레이스홀더 href="#" 링크, canonical·og:title·og:image 누락.
pdf.html: 플레이스홀더 href="#" 14건, canonical·og:title·og:image 누락.
참고: 두 파일 모두 sitemap.xml과 허브 메뉴에서 제외되어 일반 사용자가 클릭해 들어갈 길은 없으나, URL을 직접 치면 열리며 검색엔진 noindex도 걸려 있지 않습니다.
권장: 오픈 전까지 <meta name="robots" content="noindex, nofollow">를 추가하거나, imshi/처럼 작업 대기 영역으로 분리.
P2 · 성능(CLS) / 접근성(A11y) / SEO / 배포 위생 (6건)

WARNING

기능 고장은 없지만 Lighthouse(성능·접근성·SEO) 점수와 운영 위생을 깎아먹는 실질적 기술 항목들입니다.

5. [신규 발견] 메인 프로필 이미지 width/height 누락 (CLS 위험)
위치: index.html, about.html
현상: assets/image/profile-main.webp (실제 해상도 1023×1537, 49.7 KB)의 <img> 태그에 width="1023" height="1537" 속성이 없습니다. 느린 모바일 망에서 이미지 로드 완료 시 미세한 레이아웃 밀림(CLS)이 발생할 수 있습니다. (index.html의 경우 LCP 후보 이미지라 fetchpriority="high" 검토도 유효)
6. [신규 발견] 제목 계층(Heading Outline) 구조 결함 2곳
resource.html: <h1> 다음 <h2>를 건너뛰고 카드 제목이 바로 <h3>로 시작합니다. #explorar 섹션 상단에 <h2 class="sr-only">Catálogo de recursos</h2> 1줄을 추가하면 Lighthouse 접근성 경고가 즉시 사라집니다.
practica/quiz.html: 단일 HTML 문서 안에 <h1>이 3개(#qz-decks-title L106, #qz-setup-title L124, #qz-summary-title L220) 존재합니다. hidden으로 한 번에 하나만 보이므로 시각적 문제는 없지만, 문서 아웃라인 표준상 서브 화면 제목(#qz-setup-title, #qz-summary-title)은 <h2>로 두고 기존 .qz-title/.qz-summary-title 클래스를 그대로 유지하는 것이 깔끔합니다.
7. [신규 발견] <meta name="description"> 길이 초과 (구글 스니펫 잘림)
위치: practica.html — 197자 (구글 데스크톱/모바일 표시 권장 150~160자 초과로 끝부분이 ...으로 잘림).
경계선 참고: practica/quiz.html 166자, resource.html 163자, resource/hangul2.html 161자 (이 3개는 경미함).
8. [신규 발견] <button> 요소 type="button" 누락
위치: 전체 16개 HTML의 테마 토글 버튼(<button class="th" id="th" ...>) 및 js/class-detail.js의 아코디언 버튼(<button class="rw" aria-expanded="false">).
영향: 현재 모두 <form> 바깥에 있어 오작동은 없으나, HTML 표준 위생상 type="button" 명시가 정석입니다.
9. [기존 보류 + 팩트체크] 공개 저장소(main 루트) 배포 경량화 및 노출 자산
imshi/ 폴더 3개 파일 (12.6 KB): imshi/donate.html, imshi/ejemplo-practico-snippet.js, imshi/review.html이 robots.txt로 검색 크롤링만 막혀 있고 GitHub Pages 직접 URL 접근은 열려 있습니다.
assets/logo/ 미사용 브랜드 키트 (~576 KB): 웹 페이지에서 실제로 참조하는 파일은 vamoscoreano-mark-blue.svg와 OG 이미지 2장(og-light, og-dark)뿐이며, 나머지 PNG/SVG 20개 + 내부 문서(assets/logo/README.md, brand-tokens.json, 특히 vamoscoreano-avatar-1024.png 295.1 KB)는 웹 미사용 상태입니다. (브랜드 키트 보관 목적이면 괜찮지만, GitHub Pages 정적 배포에 함께 올라가는 점은 인지 필요)
팩트체크 — data/topik1-vocab.js (565.6 KB)는 중복 쓰레기가 아님: quiz-engine.js를 확인한 결과, 운영 환경(https://)에서는 data/topik1-vocab.json(565.5 KB)만 fetch하며, topik1-vocab.js는 로컬 PC에서 HTML을 더블클릭(file://)해 열 때 CORS 차단을 우회하기 위한 의도적 폴백입니다. 단, 로컬 테스트 시 간단한 로컬 서버를 쓰기로 한다면 추후 565.6 KB를 즉시 절감할 수 있는 후보입니다.
10. [신규 발견] 프로덕션 HTML 내 작업 흔적(한국어 메모) 및 미해결 TODO 주석
작업 메모 주석 3곳 (소스 보기 시 그대로 노출):
index.html: <!-- [교체 위치: index.html 397~404번째 줄 <section class="ct">...</section> 대신 삽입] -->
about.html: <!-- ❌ 기존 La misión 블록 삭제 완료 ... -->
class.html: <!-- ❌ 기존에 있던 화살표(...)는 여기서 완전히 삭제했습니다 -->
미해결 TODO 3곳 (운영 링크 최종 확인 필요):
contact.html: YouTube 채널 URL(@vamos.coreano) 및 공식 아이콘 확인
contact.html: TikTok 계정 URL(@vamos.coreano) 및 공식 아이콘 확인
contact.html: Julio 개인 Instagram/이메일 보유 시 링크 교체 여부 확인
P3 · 완벽주의자 미세 폴리싱 (선택 사항 · 4건)
#	항목	위치	내용
11	style.css 초소형 데드 CSS (~35줄)	style.css, L986, L1205-L1235, L1466-L1478	현재 16개 HTML·13개 JS 어디에서도 참조하지 않는 6개 클래스 잔존: .res-wave-dot, .contact-actions-grid, .course-card, .course-foot, .cs, .btns.
12	빈 스텁 JS (의도 보류)	js/class.js	158B 1줄 파일 (이전 합의대로 미삭제 유지).
13	루트 Blueprint 문서 동기화	README.md	사이트맵 목록이 구버전(resource/ (topik1.html, etc.))에 머물러 있음. hangul1~3.html 및 404.html 반영 권장(HANGUL_SERIES_README.md는 최신).
14	quiz-engine.js 콘솔 로깅	js/quiz-engine.js, L1673	console.error 2건은 네트워크 장애 디버깅용 정상 로깅(console.log 잔존 0건). 조치 불필요.
4. 다음 스프린트 추천 작업 메뉴

다음 세션에서 진행하실 수 있도록 난이도·성격별 2개 묶음으로 정리했습니다.

묶음	포함 항목	예상 소요	비고
묶음 A · 5분 컷 무결성 100% 패치	① join.html pronuciación 오타 수정
② about.html Julio Marquez 악센트 수정
③ index.html·about.html profile-main.webp width/height 추가
④ resource.html <h2 class="sr-only"> & quiz.html 서브 h1→h2
⑤ practica.html meta description 155자 이내 다이어트
⑥ HTML 개발 메모 주석 3곳 + style.css 데드 CSS 35줄 제거
⑦ #th / class-detail.js type="button" 일괄 추가	약 5분	디자인·동작 변화 0%, Lighthouse & 코드 순도 99~100점 도달
묶음 B · 콘텐츠/운영 의사결정	① index.html 섹션 5 Bento를 한글 3부작 + TOPIK/퀴즈로 리뉴얼
② Julio 프로필 사진 확정(또는 <img> 임시 주석 처리로 404 제거)
③ contact.html YouTube·TikTok·Julio 링크 최종 확정 (TODO 해소)
④ 휴면 페이지(pdf.html, podcast.html) noindex 처리 & imshi/ 정리 여부	의사결정 후 진행	브랜드 방향·실제 에셋 확정 필요