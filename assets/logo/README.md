# VAMOS COREANO · Brand Logo & Typography Master Kit (v1.0)

> **Single Source of Truth** for all Vamos Coreano brand marks, wordmarks, social assets, and typography specifications.  
> All SVG files in `svg/` are **100% font-independent pure `<path>` vector outlines** (extracted directly from `Bricolage Grotesque` at exact `opsz=72`, `wght=800` / `480` with HarfBuzz GPOS kerning). They render identically across Figma, Illustrator, Canva, PDF, Keynote, PowerPoint, and every browser with zero font dependencies.

---

## 1. 브랜드 로고 시스템 구조 (Dual Identity Architecture)

Vamos Coreano는 매체 특성에 따라 3가지 락업을 체계적으로 구분해 사용합니다.

| 형태 | 구성 | 주 사용처 |
| :--- | :--- | :--- |
| **Primary Wordmark (`D2`)** | **`vamos`**`coreano`**`.`** (순수 타이포) | 웹사이트 전역 헤더(GNB), 모바일 메뉴, 에디토리얼 문서, 이메일 서명 |
| **Brand Symbol (`V1 Mark`)** | 클래식 블루 `VC` 스쿼클 (`rx=18/64`) | 브라우저 파비콘, 앱 아이콘, SNS 프로필 아바타(IG · YT · Discord · TikTok) |
| **Full Lockup** | `VC` 심볼 + **`vamos`**`coreano`**`.`** | PDF 교재 표지, 발표 자료(Pitch Deck), 오픈그래프(OG) 공유 카드, 공식 배너 |

---

## 2. 정밀 타이포그래피 스펙 (D2 Wordmark)

웹(HTML/CSS)이나 디자인 툴(Figma/Illustrator)에서 라이브 텍스트로 워드마크를 재현할 때 반드시 아래 수치를 정확히 맞춥니다.

| 항목 | 지정 값 (Exact Spec) | 의도 & 광학 근거 |
| :--- | :--- | :--- |
| **Font Family** | `"Bricolage Grotesque"` | 브랜드 공식 헤드라인 서체 (Google Fonts Variable `opsz,wght@12..96,400..800`) |
| **Optical Size (`opsz`)** | **`72`** (`font-variation-settings: "opsz" 72; font-optical-sizing: none;`) | 20px 소형 헤더에서도 `Bricolage Grotesque` 고유의 조각적 잉크트랩·곡선 조형미를 유지 |
| **Word 1 (`vamos`)** | 소문자 · `font-weight: 800` | Light `#0F172A` (`--text-primary`) / Dark `#F8FAFC` (`--text-primary`) |
| **Word 2 (`coreano`)** | 소문자 · `font-weight: 480` | Light `#475569` (`--text-secondary`) / Dark `#94A3B8` (`--text-secondary`) |
| **Tracking** | `letter-spacing: -0.036em` | 브랜드 일체감을 주는 타이트한 워드마크 자간 |
| **Optical Seam (`s ↔ c`)** | `margin-left: 0.04em` (`coreano` 좌측) | 800과 480 굵기 전환 지점의 광학적 충돌 방지 + 한 단어 결속력 유지 |
| **GPOS Kerning (Vector)** | `v–a: -28u`, `r–e: -20u`, `e–a: +3u` (UPEM `1000`) | 하프버즈(HarfBuzz) 실측 커닝을 SVG 아웃라인에 그대로 반영 |
| **Signature Dot (`.`)** | 정원 `0.24em × 0.24em` · `border-radius: 50%` | `o` 획 두께에 비례한 기하학 점. 베이스라인 아래 `+0.01em` 광학 오버슈트 적용 |
| **Dot Color** | Light `#2563EB` (`--accent-primary`) / Dark `#60A5FA` | 브랜드 신뢰와 포인트 집중 |
| **Web Hover Motion** | 텍스트 부동 · **도트만 `#F97316` (`--accent-secondary`) + `scale(1.24)`** | `0.3s cubic-bezier(0.22, 1.4, 0.36, 1)` — 과장 없는 절제된 마이크로 인터랙션 |

### 웹 표준 구현 스니펫 (HTML + CSS)
```html
<a class="logo" href="index.html" aria-label="Vamos Coreano">
  <span class="logo-vamos">vamos</span><span class="logo-coreano">coreano</span><span class="logo-dot" aria-hidden="true"></span>
</a>
```
```css
.logo {
  font-family: var(--font-head);
  font-size: 1.25rem; /* 20px */
  font-optical-sizing: none;
  font-variation-settings: "opsz" 72;
  letter-spacing: -0.036em;
  line-height: 1;
  display: inline-flex;
  align-items: baseline;
  white-space: nowrap;
}
.logo-vamos   { font-weight: 800; color: var(--text-primary); }
.logo-coreano { font-weight: 480; color: var(--text-secondary); margin-left: 0.04em; }
.logo-dot {
  display: inline-block;
  width: 0.24em;
  height: 0.24em;
  border-radius: 50%;
  background: var(--accent-primary);
  margin-left: 0.08em;
  transform: translateY(0.01em);
  transition: transform 0.3s cubic-bezier(0.22, 1.4, 0.36, 1), background var(--dur-base) var(--ez-out);
}
.logo:hover .logo-dot {
  background: var(--accent-secondary);
  transform: translateY(0.01em) scale(1.24);
}
```

---

## 3. 브랜드 컬러 스펙 (12-Color Palette 준수)

| 역할 | 라이트 모드 (Hex) | 다크 모드 (Hex) | CSS 시맨틱 토큰 |
| :--- | :--- | :--- | :--- |
| **Primary Word (`vamos`)** | `#0F172A` | `#F8FAFC` | `--text-primary` |
| **Secondary Word (`coreano`)** | `#475569` | `#94A3B8` | `--text-secondary` |
| **Signature Dot / Brand Blue** | `#2563EB` | `#60A5FA` | `--accent-primary` |
| **Hover Accent (Primary Orange)** | `#F97316` | `#F97316` | `--accent-secondary` |
| **VC Mark Gradient** | `#3B82F6` → `#2563EB` (135°) | `#3B82F6` → `#2563EB` (135°) | Favicon & Mark 전용 |
| **Canvas Background** | `#F8FAFC` / `#FFFFFF` | `#090D16` / `#131B2E` | `--bg-canvas` / `--bg-surface` |

---

## 4. 안전 여백(Clearspace) 및 최소 크기 규정

- **안전 여백 (`1x`)**: 워드마크 내 소문자 **`o`의 높이**를 기준 단위 `1x`로 삼아, 로고 상하좌우에 최소 `1x` 이상 다른 요소가 침범하지 않도록 유지합니다. *(배포된 SVG/PNG에는 기본 안전 패딩이 포함되어 있습니다.)*
- **최소 크기 (Minimum Size)**:
  - **Wordmark**: 디지털 최소 폭 **`120px`** (웹 헤더 기준 `19px–21px`) / 인쇄 최소 폭 **`28mm`**
  - **Full Lockup**: 디지털 최소 폭 **`160px`** / 인쇄 최소 폭 **`36mm`**
  - **VC Symbol Mark**: 디지털 최소 **`16×16px`** *(16px 환경에서는 획 보정본 `assets/favicon/favicon-16x16.png` 사용)* / 인쇄 최소 **`8mm`**

---

## 5. 사용 금지 사항 (Don'ts)

- 대문자로 임의 변형 금지 (`VAMOSCOREANO.` ✗ / `VamosCoreano.` ✗ → 항상 소문자 **`vamoscoreano.`**)
- 가로·세로 비율 왜곡, 임의 기울임(Italic), 외곽선(Stroke) 추가 금지
- `Bricolage Grotesque` 외 다른 서체(Arial, Pretendard 등)로 워드마크 대체 금지
- 지정 컬러(블루/오렌지/모노) 외 임의 색상 조합 금지
- 어두운 사진·영상 위에 라이트용(`#0F172A`) 얹기 금지 → 반드시 **`mono-white`** 또는 **`dark`** 버전 사용
- 드롭섀도우, 네온 글로우, 그라데이션 텍스트 효과 임의 추가 금지

---

## 6. 에셋 파일 전체 인덱스 (용도별 선택 가이드)

### A. 순수 벡터 SVG (`assets/logo/svg/` — 무한 확대 · 폰트 불필요)

| 파일명 | 구성 & 컬러 | 추천 용도 |
| :--- | :--- | :--- |
| `vamoscoreano-wordmark-light.svg` | D2 워드마크 · 라이트 배경용 (`#0F172A` / `#475569` / `#2563EB`) | 밝은 웹·문서·PDF·Figma 메인 |
| `vamoscoreano-wordmark-dark.svg` | D2 워드마크 · 다크 배경용 (`#F8FAFC` / `#94A3B8` / `#60A5FA`) | 다크 웹·다크 슬라이드·Obsidian |
| `vamoscoreano-wordmark-mono-dark.svg` | D2 워드마크 · 단색 다크 (`#0F172A`) | 흑백 인쇄물·스탬프·각인·팩스 |
| `vamoscoreano-wordmark-mono-white.svg` | D2 워드마크 · 단색 화이트 (`#FFFFFF`) | 사진·유튜브/릴스/쇼츠 영상 워터마크 |
| `vamoscoreano-lockup-light.svg` | `VC` 심볼 + D2 워드마크 (라이트) | 교재 표지·제안서·배너(밝은 배경) |
| `vamoscoreano-lockup-dark.svg` | `VC` 심볼 + D2 워드마크 (다크) | 교재 표지·제안서·배너(어두운 배경) |
| `vamoscoreano-mark-blue.svg` | `VC` 클래식 블루 스쿼클 심볼 | 독립 앱 마크·배지·도장 |
| `vamoscoreano-mark-mono-dark.svg` | `VC` 단색 다크 스쿼클 심볼 | 흑백 문서·인쇄용 심볼 |
| `vamoscoreano-mark-mono-white.svg` | `VC` 단색 화이트 아웃라인 심볼 | 어두운 사진/영상 코너 심볼 |

### B. 고해상도 PNG (`assets/logo/png/` — 32-bit RGBA 투명 배경 + SNS 공식 규격)

| 파일명 | 규격 & 배경 | 추천 용도 |
| :--- | :--- | :--- |
| `vamoscoreano-wordmark-light-1x.png` | `400px` 폭 · 투명 RGBA | 이메일 서명·소형 문서 |
| `vamoscoreano-wordmark-light-2x.png` | `800px` 폭 · 투명 RGBA | 레티나 웹·Notion·Canva |
| `vamoscoreano-wordmark-light-4x.png` | `1600px` 폭 · 투명 RGBA | 프레젠테이션·고해상도 썸네일 |
| `vamoscoreano-wordmark-dark-1x.png` | `400px` 폭 · 투명 RGBA | 다크 배경 소형 삽입 |
| `vamoscoreano-wordmark-dark-2x.png` | `800px` 폭 · 투명 RGBA | 다크 Notion·Discord·Obsidian |
| `vamoscoreano-wordmark-dark-4x.png` | `1600px` 폭 · 투명 RGBA | 다크 프레젠테이션·유튜브 썸네일 |
| `vamoscoreano-wordmark-mono-white-4x.png` | `1600px` 폭 · 투명 RGBA | 영상 편집(Premiere/CapCut) 워터마크 |
| `vamoscoreano-lockup-light-4x.png` | `1600px` 폭 · 투명 RGBA | 공식 풀 락업(밝은 배경) |
| `vamoscoreano-lockup-dark-4x.png` | `1600px` 폭 · 투명 RGBA | 공식 풀 락업(어두운 배경) |
| `vamoscoreano-avatar-1024.png` | `1024×1024` · 풀블리드 블루 | Instagram · YouTube · Discord · TikTok · WhatsApp 프로필 |
| `vamoscoreano-og-light-1200x630.png` | `1200×630` · 라이트 카드 | OpenGraph(`og:image`) · 링크 미리보기(라이트) |
| `vamoscoreano-og-dark-1200x630.png` | `1200×630` · 다크 카드 | OpenGraph(`og:image`) · 링크 미리보기(다크) |

### C. 파비콘 세트 (`assets/favicon/` + 루트 `favicon.ico`)
- `assets/favicon/favicon.svg`, `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png` (`180×180`), `android-chrome-192x192.png`, `android-chrome-512x512.png`, `android-chrome-maskable-512x512.png`, `favicon.ico` (`16/32/48px` 멀티사이즈)
