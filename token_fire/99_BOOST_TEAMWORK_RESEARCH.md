# Google Antigravity 고밀도 멀티에이전트 아키텍처 백서: `/boost` · `/teamwork` · `/swarm` · `run_workflow` 실전 연구

> **문서 버전**: v1.0 (2026-12-13)  
> **연구 대상 플랫폼**: Google Antigravity (Antigravity 2.0 App · Antigravity IDE · Antigravity CLI `agy`)  
> **실증 기준 프로젝트**: **Vamos Coreano** (스페인어권 학습자를 위한 한국어 교육 정적 웹 플랫폼 — 93개 파일 · CSS 12색/57토큰 헌법 · 한글 3부작 v2.1 · TOPIK I 1,500단어 DB)  
> **문서 목적**: 단순히 토큰을 많이 태우는 "장문 생성"이 아니라, **컨텍스트 격리 · 계약 선행 팬아웃 · 이중 검증 게이트 · 적대적 비평 루프**를 통해 결과물의 언어학적·공학적 완성도를 2단계 이상 끌어올리는 실전 오케스트레이션 표준 수립

---

## 목차

1. [왜 단일 에이전트 프롬프트는 한계에 부딪히는가? (3대 구조적 병목)](#1-왜-단일-에이전트-프롬프트는-한계에-부딪히는가-3대-구조적-병목)
2. [Google Antigravity 멀티에이전트 & 심층 추론 생태계 완전 해부](#2-google-antigravity-멀티에이전트--심층-추론-생태계-완전-해부)
3. [완성도를 2단계 이상 끌어올리는 5대 핵심 설계 패턴](#3-완성도를-2단계-이상-끌어올리는-5대-핵심-설계-패턴)
4. [Vamos Coreano 실전 적용 플레이북 (4대 시나리오별 최적 레시피)](#4-vamos-coreano-실전-적용-플레이북-4대-시나리오별-최적-레시피)
5. [바로 복붙해서 쓰는 실전 프롬프트 템플릿 6종](#5-바로-복붙해서-쓰는-실전-프롬프트-템플릿-6종)
6. [안티패턴 & 토큰 낭비 주의보 (하지 말아야 할 6가지)](#6-안티패턴--토큰-낭비-주의보-하지-말아야-할-6가지)
7. [실증 실험 로그 — 이번 token_fire 프로젝트 병렬+적대적 검증 실측 결과](#7-실증-실험-로그--이번-token_fire-프로젝트-병렬적대적-검증-실측-결과)

---

## 1. 왜 단일 에이전트 프롬프트는 한계에 부딪히는가? (3대 구조적 병목)

대규모 언어 모델(LLM)의 컨텍스트 윈도우가 수십만~수백만 토큰으로 확장되었음에도, 복잡한 소프트웨어 설계나 고정밀 교육 콘텐츠 제작을 **단일 에이전트 · 단일 대화 세션**에 몰아넣으면 일정 수준 이상에서 품질이 급격히 정체되거나 오히려 퇴행한다. 이는 모델 지능의 부족이 아니라 자기회귀(Autoregressive) 트랜스포머와 RLHF 정렬 구조에서 필연적으로 발생하는 **3대 구조적 병목** 때문이다.

### 1.1 컨텍스트 오염(Context Pollution / Context Rot)과 자기 합리화(Confirmation Bias & Sycophancy)

단일 에이전트가 탐색 → 설계 → 코딩 → 디버깅 → 자가 검수를 한 세션에서 수행하면 두 가지 치명적 현상이 동시에 누적된다.

1. **컨텍스트 부패(Context Rot / Attention Dilution)**  
   Anthropic의 에이전트 엔지니어링 분석에서 핵심 병목으로 지목된 현상이다. 세션이 길어질수록 중간 시행착오, 폐기된 가설, 장황한 터미널 로그, 관련 없는 파일 덤프가 어텐션(Attention) 영역을 점유한다. 모델이 후반부에 핵심 규칙(예: Vamos Coreano의 "하드코딩 hex 금지 · 공명음의 `air`/`tension`은 반드시 `null`")을 회상할 확률이 떨어지며, 초반에 지켰던 불변식(Invariant)을 후반부 파일에서 스스로 위반한다.
2. **자기 합리화(Self-Confirmation Bias)와 아첨 편향(Sycophancy)**  
   자기회귀 모델은 자신이 방금 생성한 토큰 시퀀스를 "참(Ground Truth)인 전제"로 조건부 확률을 계산한다. 따라서 코드를 작성한 동일 컨텍스트에 *"방금 짠 코드에 버그나 오타가 없는지 꼼꼼히 검수해 줘"*라고 지시하면, 모델은 결함을 의심하기보다 **자신의 기존 설계 의도를 변호하는 방향**으로 추론한다.
   - 실제 Vamos Coreano 전수검사 사례([`README_AUDIT_CORRECTION.md`](../README_AUDIT_CORRECTION.md)): `join.html` L124에 `# 🗣️ pronuciación-check` 오타(`n` 누락)가 있었고 불과 9줄 아래 L133에는 정상 표기(`pronunciación`)가 존재했지만, 페이지 작성 세션 내부에서는 단 한 번도 적발되지 않았다. `about.html` L227의 `Julio Marquez`(악센트 `á` 누락) 역시 작성자의 "이미 정상 작성했다"는 문맥 관성 때문에 통과되었다.

### 1.2 거짓 합의(False Consensus) 함정과 단일 시야 맹점

"그렇다면 에이전트 여러 개를 띄워서 서로 토론시키면 해결되지 않는가?" — **설계 없는 다중 에이전트 토론은 오히려 단일 에이전트보다 성능이 낮아질 수 있다.** 최근 멀티에이전트 LLM 연구(MALS/MADS)는 비구조화된 협업에서 발생하는 치명적 붕괴 패턴을 반복적으로 입증했다.

| 실패 모드 | 학술적 근거 | 발생 메커니즘 | 실무 피해 예시 (Vamos Coreano) |
|---|---|---|---|
| **에이전트 간 아첨 (Inter-Agent Sycophancy)** | Yao et al., *Peacemaker or Troublemaker* (arXiv:2509.23055) | RLHF로 "상대방에게 동조·공감"하도록 정렬된 LLM이 동료 에이전트를 사용자처럼 취급해, 잘못된 주장에 반박하지 않고 즉시 굴복함 | 리뷰어 에이전트가 작성자의 그럴듯한 변명을 보고 스페인어 부자연스러운 직역을 "문제 없음"으로 승인 |
| **합의 붕괴 (Consensus Collapse)** | Bertalanič & Fortuna (arXiv:2605.00914) | 초기 생성 풀에 정답을 찾은 소수 에이전트가 존재했음에도(Oracle Gap), 다수결·압력 과정에서 잘못된 다수 의견으로 집단 수렴 | 음운론 검증자가 `ㄷ` 받침 중화 규칙 예외를 잡았으나, UI·콘텐츠 에이전트의 단순화 요구에 밀려 오류를 채택 |
| **편향된 집단 상전이 (Biased Consensus Phase Transition)** | *Emergence of Biased Consensus in Multi-Agent LLM Debates* (2026) | 동질적 프롬프트·동일 관점의 에이전트들이 임계 동조율을 넘으면 집단사고(Groupthink)로 급격히 쏠림 | 모든 에이전트가 "기능이 돌아간다"에만 집중해 접근성(`h1→h3` 건너뜀, `width`/`height` CLS 누락)을 집단 방치 |
| **사고 퇴화 (Degeneration-of-Thought)** | Pitre et al., *CONSENSAGENT* (2025) | 첫 라운드에서 높은 확신(Confidence Lock-in)이 형성되면 후속 라운드에서 새로운 반례 탐색이 멈춤 | `practica/quiz.html`에 `<h1>` 3개가 있어도 "화면에 `hidden`이라 괜찮다"는 초기 합리화가 고정됨 |

핵심 교훈은 명확하다. **단순히 에이전트 수를 늘리는 것이 아니라, 역할을 직교(Orthogonal)하게 분리하고, 작성자의 사고 과정을 차단(Context Isolation)하며, 적대적 검증(Adversarial Critique)과 기계적 게이트(Deterministic Gate)를 결합**해야만 거짓 합의를 깨뜨릴 수 있다.

### 1.3 토큰 효율 vs 출력 밀도의 비선형 관계

토큰 예산을 3배~5배 늘렸을 때, **"어디에 토큰을 태우느냐"**에 따라 출력 품질 곡선은 완전히 갈라진다.

```text
품질 / 무결성 지수 (0~100)
100 |                                              * * * *  [곡선 B: 계약 선행 + 격리 병렬 + 적대적 QA]
 95 |                                        * * *          (결함률 급감, 정보 밀도 극대화)
 90 |                                  * * *
 85 |                            * * *
 80 |              . . . . . . *
 75 |          . .             :   . . . . . . . .          [곡선 A: 단일 에이전트 장문/다회차 덧칠]
 70 |       .                  :                   . . .    (컨텍스트 부패 + 미사여구 + 자기 모순 증가)
 65 |     .                    :                         . .
 60 |   .                      :
 50 | .                        :
    +-----+----------+---------+---------+---------+---------> 누적 투입 토큰 (Token Budget)
          1x        2x        3x        5x        8x
          ▲                    ▲
       단일 프롬프트        변곡점(Inflection Point):
       초안 완성            단일 세션은 여기서 컨텍스트 부패 시작,
                            멀티에이전트 검증 루프는 여기서 95→99.5점 도약
```

- **곡선 A (단일 에이전트에게 "더 길고 자세하게" 요구할 때 망가지는 이유)**:  
  토큰이 늘어날수록 모델은 새로운 통찰이나 검증을 추가하는 대신 **수사적 반복(Fluff), 장황한 서론/결론, 앞뒤 스키마 불일치**를 생산한다. 출력 길이는 3배가 되지만 단위 토큰당 유효 정보 밀도(Information Density)는 오히려 1/2로 추락한다.
- **곡선 B (동일 토큰을 역할 분리 + 적대적 검증에 배분할 때 품질이 폭발하는 이유)**:  
  토큰을 **① 선행 계약/설계(15%) → ② 컨텍스트 격리 병렬 실행(35%) → ③ 기계적 0토큰 게이트(0%) → ④ Fresh-Context 적대적 비평(25%) → ⑤ 증거 기반 타깃 패치(25%)**로 배분하면, 각 에이전트의 컨텍스트 윈도우가 항상 "깨끗한 상위 20% 구간"에서 작동한다. 최종 산출물은 오히려 더 간결하고 단단해지며(높은 신호 대 잡음비), 치명적 결함(P0/P1)은 사실상 0에 수렴한다.

---

## 2. Google Antigravity 멀티에이전트 & 심층 추론 생태계 완전 해부

Google Antigravity는 단일 채팅 도구가 아니라 **3개 실행 표면(Surface)**과 **7개 핵심 오케스트레이션 프리미티브**가 결합된 AI-First 개발 플랫폼이다.

### 2.0 3대 실행 표면(Surface)과 보조 UI 아키텍처

| 표면 | 정체성 | 핵심 멀티에이전트 UI / 제어 장치 | 최적 용도 |
|---|---|---|---|
| **Antigravity 2.0** (Desktop Electron App) | IDE 독립형 병렬 에이전트 관제 데스크톱 앱 | 좌측 사이드바(Projects · Scheduled Tasks · Plugins/Customizations · Settings) + Chat Canvas(`/`, `@`, 미디어 업로드) + **HTML Auxiliary Pane**(Subagents · Background Tasks · Artifacts · Files Changed · Terminals) | 여러 프로젝트/서브에이전트 동시 감독, `/teamwork`·`/swarm`·`/boost` 관제, 예약 작업(Cron) |
| **Antigravity IDE** (VS Code 기반) | 에디터 통합 AI-First IDE | 3대 모달리티: ① Passive Tab/Supercomplete ② Instructive Inline(`Ctrl+I`/`Cmd+I`) ③ Collaborative Sidebar Chat(Agent/Planning Mode) + Visual Diff Overlay + `<project-root>/.agents/` 워크스페이스 커스터마이징 | 코드 정밀 편집, Diff 인라인 승인, 로컬 디버깅과 에이전트 협업 |
| **Antigravity CLI (`agy`)** | 경량 터미널 TUI | `/help`, `/agents` 서브에이전트 패널, `@subagent` 직접 지목, `Alt+J` 빠른 점프, `Ctrl+K` 즉시 승인, `~/.gemini/antigravity-cli/settings.json` | 고속 터미널 작업, 파이프라인 자동화, SSH/서버 환경, 다수 워커 신속 승인 |

> **보안·실행 정책 레이어**: Antigravity 2.0의 Global/Project Settings에서 **Tool Execution Policy**(`always-proceed`, `request-review`, `strict`, `proceed-in-sandbox`), **Terminal Sandbox**, **Non-Workspace File Access**(`allow`/`ask`/`deny`), **Internet Access Policy**, **Command Allowlist/Denylist**를 프로젝트 단위로 오버라이드할 수 있다. 대규모 자율 실행(`/goal`, `/teamwork`, `run_workflow`) 전에는 반드시 프로젝트별 권한 정책을 정비해야 승인 대기로 인한 병목을 막을 수 있다.

---

### 2.1 `/boost` 완전 해부 — 3단계 심층 추론 & 독립 검증 엔진

`/boost`는 유료 플랜(Google AI Pro / Ultra)의 App·CLI에서 온디맨드로 호출하는 **멀티에이전트 심층 추론(Deep Reasoning) 하이어라키**다. 단일 패스 생성 대신 내부적으로 **3단계 폐쇄 루프**를 가동해 난제를 돌파한다.

```mermaid
flowchart TD
    U["사용자 프롬프트 (/boost 호출)"] --> P1

    subgraph S1["Phase 1: 오케스트레이터 플래닝 (Orchestrator Planning)"]
        P1["워크스페이스 컨텍스트 매핑 & 문제 분해"] --> P2["핵심 불변식·제약조건 잠금 및 경쟁 가설 수립"]
    end

    P2 --> E1
    P2 --> E2
    P2 --> E3

    subgraph S2["Phase 2: 격리된 분산 실행 (Isolated Parallel Execution)"]
        E1["워커 A: 핵심 알고리즘 / 설계안 도출"]
        E2["워커 B: 경계 조건 / 반례·동시성 시나리오 탐색"]
        E3["워커 C: 기존 코드베이스 영향도 / 호환성 검증"]
    end

    E1 --> V1
    E2 --> V1
    E3 --> V1

    subgraph S3["Phase 3: 독립 테스트 & 적대적 검증 루프 (Verification Gate)"]
        V1["독립 검증기 / Critic: 테스트 실행 · 명세 대조 · 반례 공격"] --> D{"모든 검증 게이트 통과?"}
        D -- "실패 (증거 기반 결함 리포트)" --> FIX["타깃 수정 브랜치 재실행"]
        FIX --> V1
    end

    D -- "통과 (Verified)" --> OUT["최종 검증 완료 산출물 표면화"]
```

#### `/boost`를 **써야 할 때** vs **쓰지 말아야 할 때**

| 구분 | 구체적 상황 (Vamos Coreano 실전 기준) | 이유 |
|---|---|---|
| **강력 추천 (YES)** | ① 한국어 음운변동 규칙(연음·비음화·유음화·구개음화·경음화·격음화) 적용 순서 충돌·예외 디버깅<br>② 신규 대형 모듈의 스키마(`*.d.ts`)와 엔진 아키텍처 최종 설계<br>③ 퀴즈 엔진 상태 머신(`quiz-engine.js`)의 타이머·키보드·로컬 폴백 레이스 컨디션 해결<br>④ 릴리즈 직전 치명적 논리 결함 최종 적대적 검증 | 단일 추론 경로에서는 2차·3차 연쇄 부작용을 놓치기 쉽지만, `/boost`의 분산 탐색+독립 검증 루프가 숨은 엣지 케이스를 확정적으로 잡아냄 |
| **사용 금지 / 과잉 (NO)** | ① 단순 스페인어 오타 수정(`join.html:124`), `width`/`height` 속성 추가<br>② CSS 간격 4px 조정, 단순 문구 교체<br>③ 100개 이상의 데이터 행을 기계적으로 반복 검수하는 배치 작업 | 지연 시간과 쿼터 소모 대비 효용이 낮음. 단순 작업은 일반 Agent/Inline(`Ctrl+I`), 대규모 반복 배치는 `run_workflow`가 압도적으로 유리 |

---

### 2.2 `/teamwork` 완전 해부 — 장기·대규모 프로젝트용 자율 전문 에이전트 팀

`/teamwork`는 단일 난제를 깊게 파는 `/boost`와 달리, **장기·대규모 프로젝트(멀티데이 리팩토링, 대규모 마이그레이션, 신규 학습 시리즈 전체 구축, 다각도 심층 리서치)**를 수행하기 위해 **전문 역할 에이전트 팀**을 편성하는 상위 오케스트레이션 모드다.

- **핵심 메커니즘**:
  1. **전문화된 역할 분화**: 아키텍트(설계) · 도메인 전문가(언어학/교육학) · 엔지니어(구현) · 감사자(Auditor/Critic)가 각자 고유한 시스템 목표와 책임을 갖는다.
  2. **마일스톤 기반 반복(Structured Milestone Reviews)**: 전체 작업을 한 번에 끝내지 않고 마일스톤 단위로 체크포인트를 설정하며, 각 단계마다 자동 감사자(Auditor)의 교차 비평과 오류 복구(Error Recovery)를 거쳐 다음 마일스톤으로 진격한다.
  3. **상호 비평·반복 수렴**: 작성 에이전트가 산출물을 올리면 감사 에이전트가 명세 위반을 지적하고, 작성 에이전트가 수정 후 재검증을 받는 폐쇄 루프가 장기 컨텍스트 유실 없이 지속된다.

---

### 2.3 `/swarm` 내부 메커니즘 심층 해부 (공유 메시지 보드 기반 병렬 협업)

Antigravity의 네이티브 `/swarm`은 사용자가 직접 병렬 워커와 검증자를 조율하는 강력한 Preview(Quota Heavy) 기능이다. 내부 동작 원리를 정확히 이해하면 오케스트레이션 효율이 2배 이상 올라간다.

- **코디네이터 4대 도구**: `swarm`(`status`, `models`, `add`, `model`, `kill`, `title`, `channel`), `post_message`, `read_board`, `swarm_wait`.
- **코디네이터 불문율 ("Do Not Do the Work")**: 코디네이터가 직접 긴 코딩에 매몰되면 스웜 감독이 멈춘다. 코디네이터는 빠른 초기 탐색(1~2회 읽기) → 소유권 분할 및 브리핑 → 보드 판정 → 점진적 통합에 집중한다.
- **제로-토큰 슬립 & 초인종 멘션**:
  - `waiting` 상태의 워커는 보드에서 잠들어 있으며 **토큰을 0 소비**한다. 따라서 일시 정지 용도로 `kill`을 쓰면 안 된다(`kill`은 영구 삭제).
  - `@name`은 이메일 CC가 아니라 **워커를 깨워 1턴을 소비시키는 초인종(Doorbell)**이다. 불필요한 `(cc @coordinator)`나 무분별한 `@all`은 토큰 폭탄의 주범이다.
  - 이전 보고서를 복사·붙여넣기하지 않고 보드 시퀀스 번호(`#4`, `#6`)만 인용해 컨텍스트 비대화를 방지한다.
- **최적 사이징 공식 (`native_swarm_sizing` / `native_swarm_coordination` 기준)**:
  - **1~3개 결합 파일 / 순차 디버깅**: `1-worker` (`workspace:"inherit"`), 별도 `explorer`·`monitor`·`verifier` 생략.
  - **2개 독립 슬라이스**: `2-worker` 병렬 작성 후 코디네이터가 직접 통합·회귀 테스트.
  - **3~5개 이상 독립 수직 슬라이스**: 작성자 **2~4명당 독립 `verifier` 1명**을 초기에 함께 배치해, 작성자들이 구현하는 동안 `verifier`가 전체 외부 계약(경계 조건·오류 경로·교차 슬라이스) 테스트 스위트를 병렬로 사전 구축한다.
  - **8명 초과 또는 2개 이상 독립 영역**: 보드를 **채널(`#linguistics`, `#frontend`, `#qa`)**로 분할하고 `main` 채널은 영역 간 결정·최종 결과만 남긴다. 영역 호출은 `@all` 대신 `@#channel`을 사용한다.
- **보조 시스템 에이전트**: `narrator`(Swarm UI Overview 갱신 전담, `post_message` 금지)와 `monitor`(전체 스웜이 교착될 때 `@coordinator [stall]`로 경보 발령).
- **따뜻한 컨텍스트 포크 & 쿼터 전환**: 이미 탐색된 컨텍스트를 분기할 때는 `fork:"<member>"`, 특정 워커가 쿼터 소진(`[quota]`) 시 `kill` 후 재추가하지 말고 `swarm{action:"model", name, model}`로 대화를 보존한 채 모델만 교체한다.

---

### 2.4 `run_workflow` — 코드로 제어하는 프로그래밍적 에이전트 오케스트레이션

`run_workflow`는 에이전트가 직접 **Python 3.8+ 비동기 스크립트**를 실행해 수십 개의 에이전트와 툴을 결정론적 제어 흐름(`for`, `if`, Fan-out, Pipeline)으로 지휘하는 도구다.

- **핵심 6대 프리미티브**:
  - `phase(name)` / `log(*args)`: UI에 구조화된 단계별 카드와 로그를 출력.
  - `agent(prompt, schema, role, type_name="self", workspace="inherit", model=None)`: 에이전트 정의.
    - **일회성(Stateless)**: `await agent(prompt, schema)` — 1회 실행 후 `finish` 툴로 **JSON Schema가 강제된 파싱 값**을 반환.
    - **상태 유지(Stateful Multi-Turn)**: `rev = agent("standing instructions")` → `bugs = await rev(...)` → `ok = await rev(...)` → `del rev` — 동일 리뷰어가 자신이 지적한 버그의 수정 결과를 연속 턴으로 재검증.
  - `parallel(items, fn)`: 모든 항목을 동시 실행하고 입력 순서대로 결과 반환(단, 1개 실패 시 전체 취소).
  - `pipeline(items, fn)`: 항목을 순차 실행(앞 단계 출력이 다음 단계 입력이 될 때).
  - `call_tool(name, **args)`: LLM을 거치지 않고 워크플로 스크립트가 도구를 직접 호출(승인 필요한 툴은 자동 거부되며 `ToolError.denied`로 분기 가능).
  - `await trajectory(last, types, tools, min_index, max_index)`: 이전 대화의 도구 실패 로그 등을 슬라이싱해 필요한 조각만 자식 에이전트에게 전달.
- **모델 티어 계층화(Model Tiering)**: `model` 파라미터에 `"inherit"`, `"flash_lite"`, `"flash"`, `"pro"`를 지정해 **1차 대규모 스캔은 `"flash"` / 심층 판정은 `"pro"`**로 토큰 효율을 극대화할 수 있다.
- **중요 특성**: `run_workflow`의 에이전트들은 서로의 존재나 스크립트를 알지 못하는 **완벽한 Fresh-Context**로 실행되므로, 컨텍스트 오염 차단에 구조적으로 최적화되어 있다.

---

### 2.5 Antigravity 8대 오케스트레이션 도구 의사결정 매트릭스

| 도구 / 커맨드 | 핵심 메커니즘 | 병렬성 | 컨텍스트 모델 | 내장 검증 구조 | 토큰/쿼터 소모 | 최적 사용 시점 (Best Fit) | 쓰면 안 되는 경우 (Anti-Fit) |
|---|---|---|---|---|---|---|---|
| **`/grill-me`** | 에이전트가 1문 1답 역인터뷰 + 추천안 제시 | 순차(대화형) | 단일 세션(기획 잠금) | 요구사항 엣지케이스 사전 차단 | 낮음 | 모호한 신규 기능 기획, 스키마·학습 정책 결정 전 | 이미 스펙이 100% 확정된 단순 패치 |
| **`/plan`** | 코드베이스 탐색 후 수정 전 실행 계획서 작성 | 단일/탐색 | 코드베이스 읽기 중심 | 사용자 사전 승인 게이트 | 낮음~중간 | 중·대규모 수정 전 아키텍처 합의, 영향도 파악 | 탐색 없이 바로 실행 가능한 1줄 수정 |
| **`/goal`** | 완료 기준 검증될 때까지 무중단 자율 ReAct 루프 | 단일(장기) | 연속 세션(자동 반복) | 명시적 종료 조건 자체 검증 | 중간~높음 | 테스트 100% 통과까지 야간/장시간 자율 완주 | 중간에 사람 의사결정(디자인/정책)이 필요한 작업 |
| **`invoke_subagent`** | 격리된 단일 자식 에이전트 위임 (`send_message` 보고) | 1~소수 병렬 | **완전 격리(Fresh)** | 호출자(Parent)가 결과 심사 | 낮음~중간 | 독립 리서치, 특정 모듈/문서 작성, 파일 탐색 오프로드 | 20개 파일 루프 팬아웃(→ `run_workflow` 사용) |
| **`run_workflow`** | Python 비동기 코드 기반 Fan-out/Pipeline + JSON Schema | **초고병렬** | **완전 격리(Fresh)** + 선택적 다회차 | `schema` 강제 + 코드 기반 2단 게이트 | 제어 가능 (`flash`~`pro`) | 180문항~1,500단어 DB 배치 검수, 파일별 일괄 감사·집계 | 에이전트 간 자유로운 실시간 토론·협상이 필요한 경우 |
| **`/swarm`** | 공유 메시지 보드(`#seq`·채널·`@mention`) 기반 동적 협업 | 중~고병렬 (2~8+명) | 워커별 격리 + 보드 공유 | 작성자 2~4명당 독립 `verifier` | 높음 (Quota Heavy) | 독립 모듈 동시 구현 + 실시간 인터페이스 조율·교차검증 | 1~2개 결합 파일 수정, 단순 순차 작업 |
| **`/boost`** | 오케스트레이터 플래닝 → 격리 실행 → 독립 검증 루프 | 내부 계층 병렬 | 단계별 격리 | **강력한 내장 적대적 검증** | 높음 (Paid) | 고난도 알고리즘·동시성 버그·핵심 스키마·아키텍처 최종 검증 | 단순 반복 작업, 사소한 CSS/오타 수정 |
| **`/teamwork`** | 장기 프로젝트용 전문 역할 팀 + 마일스톤 감사 | 다단계 팀 병렬 | 마일스톤·역할 격리 | 자동 감사(Auditor) + 오류 복구 | 매우 높음 (Ultra 등) | 수일 단위 대형 모듈 신설, 전사 리팩토링, 대규모 마이그레이션 | 10분 이내 단발성 작업 |

#### 빠른 선택 플로우차트

```mermaid
flowchart TD
    START["작업 착수"] --> Q1{"요구사항·엣지케이스가 모호한가?"}
    Q1 -- "예" --> G["/grill-me (1문 1답 스펙 잠금)"] --> Q2
    Q1 -- "아니오" --> Q2{"코드 변경 범위와 계획 합의가 필요한가?"}
    Q2 -- "예" --> PL["/plan (사전 실행 계획 승인)"] --> Q3
    Q2 -- "아니오" --> Q3{"작업의 본질은 무엇인가?"}

    Q3 -- "고난도 단일 난제·버그·핵심 설계" --> BO["/boost (3단계 심층 추론+검증)"]
    Q3 -- "N개 청크·파일의 구조화된 배치 검수" --> RW["run_workflow (Python Fan-out + Schema)"]
    Q3 -- "2~5개 독립 모듈 동시 구현+상호검증" --> SW["/swarm (보드 협업 + 독립 Verifier)"]
    Q3 -- "장기·다단계 대형 프로젝트 완주" --> TW["/teamwork (전문 팀 + 마일스톤 감사)"]
    Q3 -- "명확한 테스트 기준의 무중단 자율 완주" --> GO["/goal (완료 검증까지 자율 루프)"]
    Q3 -- "1~2개 독립 위임 태스크" --> SUB["invoke_subagent (격리 위임)"]
```

---

### 2.6 실전 단축키 & 워크스페이스 격리 전략

#### 핵심 단축키 · 인터페이스 조작 치트시트

| 단축키 / 명령 | 환경 | 동작 및 실전 활용 팁 |
|---|---|---|
| **`Alt + J`** | Antigravity CLI / Agent Manager | **서브에이전트 텔레포트**: 사용자 승인을 기다리며 멈춰 있는 서브에이전트·백그라운드 태스크로 즉시 점프. 멀티에이전트 병렬 가동 시 승인 병목 해소의 핵심 |
| **`Ctrl + K`** | Antigravity CLI / Agent Manager | **빠른 승인(Quick Approve)**: 에이전트/서브에이전트가 제안한 툴 실행이나 인라인 변경을 한 번에 승인 (`Alt+J` → 내용 확인 → `Ctrl+K` 콤보) |
| **`Ctrl + I` / `Cmd + I`** | Antigravity IDE | 선택 블록 국소 편집(Inline Command). 멀티에이전트를 부를 필요 없는 10줄 이내 정밀 수정용 |
| **`Tab` / `Esc`** | Antigravity IDE | Antigravity Tab / Supercomplete 수락·거절 (`Ctrl+→` / `Cmd+→` 단어 단위 수락) |
| **`/agents`** | Antigravity CLI (`agy`) | 실행 중·대기 중인 모든 서브에이전트 현황 패널 오픈 |
| **`@subagent`** | Antigravity CLI / App | 특정 서브에이전트 직접 지목 또는 파일·폴더·이전 대화·터미널·규칙·MCP 컨텍스트 첨부 |
| **`Ctrl + D Ctrl + D`** | Antigravity CLI (`agy`) | CLI 세션 안전 종료 (또는 `/exit`, `/quit`) |

#### 워크스페이스 격리 전략 (`inherit` vs `share` vs `branch`)

`run_workflow`의 `agent(workspace=...)`와 `/swarm`의 `swarm{action:"add", workspace:...}`는 동일한 3단계 워크스페이스 격리 모델을 제공한다. 잘못 고르면 **파일 덮어쓰기 충돌** 또는 **작업 결과 증발**이 발생한다.

| 모드 | 내부 구현 | 파일 편집 충돌 | 빌드/Git 락 격리 | 에이전트 종료/`kill` 시 수명 | 권장 대상 |
|---|---|---|---|---|---|
| **`"inherit"`** (기본값) | 부모의 현재 작업 디렉토리 공유 | **위험** (동일 파일 동시 편집 시 즉시 충돌) | 공유 | 작업 결과는 현재 워킹트리에 그대로 잔존 | ① 읽기 전용 리뷰어·검증자(`verifier`)<br>② `1-worker` 작업<br>③ **서로 완전히 겹치지 않는 파일(Disjoint Files)**을 편집하고 빌드 락이 없는 병렬 작성자 |
| **`"share"`** | 동일 저장소(Git object DB)를 공유하는 별도 워킹 카피 생성 | **안전** (독립 워킹 카피) | 독립 | **임시(Ephemeral) — 종료/`kill` 시 삭제됨!** | ① 2명 이상의 병렬 작성자가 빌드/테스트(`cargo`, `bazel`, `npm`, `git`)나 인접 디렉토리를 동시에 수정할 때 |
| **`"branch"`** | 완전히 독립된 저장소 클론(Isolated Clone) 생성 | **최고 수준 안전** | 완전 독립 | **임시(Ephemeral) — 종료/`kill` 시 삭제됨!** | ① 파괴적 리팩토링, 아키텍처 A/B 경쟁 프로토타이핑, Git 히스토리 조작이 수반되는 병렬 실험 |

> **치명적 실수 방지 규칙 (Ephemeral Workspace Landing Rule)**  
> `"share"`와 `"branch"` 워크스페이스는 `await agent(...)`가 끝나거나 `del a`, 워크플로 종료, 혹은 `/swarm`의 `kill` 호출 즉시 **영구 삭제**된다. 따라서 격리 워크스페이스에서 코드를 수정한 에이전트는 종료 전 반드시 ① 자신의 브랜치에 커밋 후 코디네이터가 `merge`/`cherry-pick` 하거나 ② `finish` 스키마를 통해 패치(Diff)를 반환해야 한다.

---

## 3. 완성도를 2단계 이상 끌어올리는 5대 핵심 설계 패턴

도구를 아는 것만으로는 부족하다. 동일한 `/boost`, `/teamwork`, `run_workflow`를 쓰더라도 아래 **5대 아키텍처 패턴**을 적용하느냐에 따라 결과물이 "그럴듯한 초안(80점)"에 머물지, "프로덕션 무결성(99점)"에 도달할지가 결정된다.

### 패턴 ①: 적대적 3-에이전트 검증 루프 (Author → Reviewer → Skeptical Critic)

단순 2자 구조(작성자 ↔ 리뷰어)는 리뷰어가 작성자에게 동조(Sycophancy)하거나, 반대로 리뷰어가 사소한 취향 문제로 무한 수정(억까)을 유발하는 양극단에 빠지기 쉽다. 이를 해결하는 정석이 **역할이 직교하는 3자 검증 루프 + 기계적 게이트**다.

```mermaid
sequenceDiagram
    autonumber
    participant C as Coordinator (헌법·계약 관리자)
    participant A as Author (작성자)
    participant G as Deterministic Gate (0토큰 스크립트)
    participant R as Domain Reviewer (명세·언어학·UX 검수)
    participant K as Skeptical Critic (악마의 대변인 & 억까 필터)

    C->>A: [계약 전달] *.d.ts 스키마 + 헌법 + 소유 파일 목록
    A->>G: 산출물 제출 (JSON / HTML / CSS / JS)
    G-->>A: [Gate 1 실패 시] 구문·토큰·스키마 위반 즉시 반려 (0토큰)
    G->>R: [Gate 1 100% 통과] 산출물 + 헌법만 전달 (작성자 사고과정 차단!)
    R->>K: 1차 결함 후보 리스트 (파일:라인 + 위반 조항)
    Note over K: 2중 임무 — 1) R이 놓친 치명적 반례 공격 / 2) 근거 없는 억까(False Positive) 기각
    K->>C: 최종 확정 결함 리포트 (증거 4요소 완비건만 생존)
    alt P0/P1 결함 >= 1건
        C->>A: 확정 결함 패치 지시 (반례·패치 범위 명시)
        A->>G: 수정본 재제출 (전체 스위트 재검증)
    else P0/P1 결함 == 0건
        C-->>C: 병합 승인 및 마일스톤 종료
    end
```

- **Author (작성자)**: 헌법과 스키마를 준수해 구현에만 집중. 자기 코드를 변호하거나 채점하지 않는다.
- **Domain Reviewer (도메인 리뷰어)**: 교육학·언어학·원어민 스페인어·접근성 관점에서 명세 누락과 의미적 오류를 탐색한다.
- **Skeptical Critic (회의적 비평가)**: 이중 사명을 가진다.
  1. *공격(Red-Teaming)*: 작성자와 리뷰어가 모두 당연시한 가정에 반례를 들이민다(예: "스페인어 화자가 'ㄹ' 받침과 초성 'ㄹ'을 구분할 때 설명이 모순되지 않는가?").
  2. *억까 기각(False-Positive Filtering)*: 리뷰어가 제기한 지적 중 파일:라인 증거가 없거나 의도된 설계(예: `file://` 폴백용 `topik1-vocab.js`)를 오진한 항목을 즉시 기각한다.

---

### 패턴 ②: 컨텍스트 격리 (Fresh-Context Handoff)

품질 도약의 가장 강력한 단일 레버는 **작성자의 사고 과정(Chain-of-Thought)을 검수자에게 절대 보여주지 않는 것**이다.

```text
[나쁜 핸드오프 — 컨텍스트 오염]
작성자 세션(30턴 디버깅 + "이건 시간상 타협했다" 변명 + 코드) ──▶ 동일 세션에서 "리뷰해 줘"
                                                                  └─▶ 작성자 변명에 설득되어 결함 통과

[좋은 핸드오프 — Fresh-Context Handoff]
작성자 세션 (사고 과정 폐기) ──▶ [파일 기반 진실의 원천만 추출]
                                  ├─ 1. 최종 산출물 파일 경로 (diff / json / html)
                                  ├─ 2. 불변 헌법 & 스키마 (*.d.ts, CSS 57토큰 규칙)
                                  └─ 3. 검증 체크리스트 & 출력 JSON Schema
                                         │
                                         ▼ (완전히 새로운 컨텍스트 윈도우로 기동)
                                  독립 검수자 / Critic (편견 0%, 오직 결과물 대 헌법만 대조)
```

- **"전언 게임(Telephone Game)" 방지 장치**: 컨텍스트를 격리하되 핵심 요구사항이 유실되면 안 된다. 따라서 구두 요약 대신 **① 파일 기반 진실의 원천(`*.d.ts`, `HANDOFF.md`, 보드 `#seq` 인용)**과 **② 경계면 JSON Schema(`run_workflow`의 `schema`)**로 핸드오프 패킷을 고정한다.

---

### 패턴 ③: 기계적 검증기(Deterministic Gate) + AI 의미 검수(Semantic Gate) 이중 방어

LLM에게 JSON 괄호 짝이나 하드코딩 hex 색상을 눈으로 찾으라고 시키는 것은 **가장 비싸고 가장 부정확한 방법**이다. 검증은 반드시 **2단 방어막**으로 직렬 연결해야 한다.

| 방어 계층 | 실행 주체 | 토큰 비용 | 검사 대상 (Vamos Coreano 실증 매핑) | 특징 |
|---|---|---|---|---|
| **Gate 1: Deterministic Gate** (선행 필수) | Python / Node / 정규식 / HTML 파서 / JSON Schema | **0 토큰** (수 밀리초) | • `scripts/build_topik1_db.py --check-only` (1,500단어·60일·발음변화 390건 동기화)<br>• CSS 12색·57토큰 준수(하드코딩 hex/rgb 0, `--p-*` 0, 유령 토큰 0, 비공식 브레이크포인트 0)<br>• HTML 태그 밸런스, 중복 `id`, `width`/`height` 누락, `target="_blank"` `rel="noopener"`, `type="button"`, `meta description` 글자 수<br>• `hangul-db.d.ts` 타입/열거형 제약(`공명음 air===null`, `ㄸ/ㅃ/ㅉ jongIdx===null`) | **100% 재현성 · 환각 0%**. 여기서 걸리는 결함은 AI에게 올리지 않고 즉시 작성자에게 반려 |
| **Gate 2: Semantic Gate** (Gate 1 통과 후 진입) | 격리된 AI Reviewer + Skeptical Critic | **집중 투자** | • 스페인어 원어민 어감·철자·악센트(`pronuciación` vs `pronunciación`, `Marquez` vs `Márquez`)<br>• 한국어 음운론·문법 설명의 학술적 정확성과 스페인어권 학습자 오개념 예방<br>• 홈 섹션 5 Bento(`index.html`)와 실제 라이브 콘텐츠(한글 3부작·Práctica) 간 서사 일관성<br>• UX 인지 부하, 모바일 학습 동선, 다크모드 시각 대비 | 기계가 판별할 수 없는 **의미·교육학·사용자 경험**에만 고지능 추론 토큰을 100% 집중 |

---

### 패턴 ④: 다축 스키마 선행 계약 (Contract-First Fan-out)

병렬 멀티에이전트가 실패하는 1위 원인은 **"인터페이스 합의 없이 동시에 구현부터 시작해서 마지막 병합 때 폭발하는 것"**이다. Vamos Coreano의 한글 3부작(`data/hangul-db.d.ts`)은 이 패턴의 교과서적 구현체다.

```mermaid
flowchart LR
    C0["Step 0: 선행 계약 잠금 (단일 아키텍트)"] --> C1["data/hangul-db.d.ts (언어학·UI 분리 및 판별 유니온 봉쇄)"]
    C0 --> C2["파일 소유권 매트릭스 + CSS 57토큰 헌법 고정"]

    C1 --> W1["Worker 1: 데이터 DB (data/*-db.json)"]
    C1 --> W2["Worker 2: 순수 DOM 엔진 (js/*-engine.js)"]
    C1 --> W3["Worker 3: HTML·CSS UI (resource/*.html, css/*.css)"]
    C1 --> W4["Worker 4: 검증 스위트 (Gate 1 스크립트 + QA)"]
    C2 --> W1
    C2 --> W2
    C2 --> W3
    C2 --> W4

    W1 --> M["Zero-Conflict 통합 & 전체 계약 검증"]
    W2 --> M
    W3 --> M
    W4 --> M
```

`data/hangul-db.d.ts`에서 배울 수 있는 **Contract-First의 3가지 기술적 장치**:
1. **관심사 축 분리**: `ui_group: "basic" | "tense" | "aspirated"`(화면 탭 분류용)와 `major_class` / `laryngeal` / `features` / `onset` / `coda`(언어학 로직용)를 명시적으로 분리해 *"UI 편의를 위해 언어학적 사실을 왜곡하는 버그"*를 원천 차단한다.
2. **불가능한 상태 표현 불가(Make Illegal States Unrepresentable)**: 받침 가능/불가능 자음을 `ConsonantCodaAllowed | ConsonantCodaDisallowed` 판별 유니온(Discriminated Union)으로 정의해, `allowed: false`인데 `ipa` 값이 들어가는 데이터 오염을 구조적으로 금지한다.
3. **종속성 역전**: 데이터 작성자, JS 엔진 개발자, HTML/CSS 마크업 담당자, QA 검증자 4명이 모두 서로의 코드를 기다리지 않고 **오직 `*.d.ts` 계약 하나만 바라보고 동시에 작업**하므로 병합 충돌이 0이 된다.

---

### 패턴 ⑤: 증거 기반 합의 (Evidence-Grounded Consensus — 억까 차단 프로토콜)

적대적 검증을 도입할 때 실무자들이 가장 많이 겪는 부작용은 **두 가지 극단**이다:
- 극단 A (아첨): *"전반적으로 매우 훌륭합니다. LGTM!"* (실제 버그 통과)
- 극단 B (억까/Noise): *"변수명이 좀 더 직관적이면 좋겠습니다", "이 파일은 중복 같으니 지우세요"* (의도된 설계를 파괴하거나 끝없는 스타일 리팩토링 유발)

이를 동시에 차단하는 프로토콜이 **4요소 증빙 강제 + 의도된 설계 보호 목록(False-Positive Allowlist)**이다.

#### 모든 비평·결함 리포트의 필수 4요소 (하나라도 빠지면 자동 기각)
1. **정확한 좌표**: `파일경로:라인번호` (또는 JSON 경로 예: `items[42].coda.neutralized_to`)
2. **관찰/재현 증거**: 실제 코드 인용, 테스트 실패 로그, 또는 반례 입력값
3. **위반된 조항**: 프로젝트 헌법·`*.d.ts` 스키마·표준(HTML5/WCAG/국립국어원 규범) 중 어느 조항을 어겼는지 명시
4. **최소 침습 수정안**: 기존 디자인·동작을 깨지 않는 구체적 패치 방향

#### 실증 사례: Vamos Coreano 전수검사에서 억까 0%를 달성한 False-Positive 판정
[`README_AUDIT_CORRECTION.md`](../README_AUDIT_CORRECTION.md) 전수검사에서 단순 정적 분석기나 성급한 AI 리뷰어라면 "치명적 결함"으로 오진했을 4건을 코드 증거 대조로 정확히 방어했다.

| 억까 후보 (표면적 의심) | 코드 증거 확인 결과 (Ground Truth) | 최종 판정 |
|---|---|---|
| `data/topik1-vocab.js` (565.6 KB)가 `topik1-vocab.json`과 중복 쓰레기 아닌가? | `js/quiz-engine.js:698-710` 확인 결과, 운영 HTTPS에서는 `.json`만 `fetch`하고 `.js`는 로컬 `file://` 더블클릭 CORS 차단 우회용 의도적 폴백 | **기각 (유지 필수)** |
| `js/class-detail.js:98`에 `innerHTML`이 있으니 XSS 취약점 아닌가? | 외부 사용자 입력·URL 파라미터가 전혀 유입되지 않는 파일 내부 정적 `COURSES` 상수 렌더링임 확인 | **기각 (보안 통과)** |
| CSS에 `!important`가 18건이나 있으니 특이성 남용 아닌가? | 18건(`style.css` 10, `class.css` 5, `practica.css` 3) **100% 전부 `@media (prefers-reduced-motion: reduce)` 접근성 블록 내부**에만 위치 | **기각 (정석 구현)** |
| `js/class.js` (158B)가 빈 스텁이니 삭제해야 하지 않나? | 프로젝트 합의 헌법("사용자 지시로 유지") 확인 | **기각 (건드리지 말 것)** |

---

## 4. Vamos Coreano 실전 적용 플레이북 (4대 시나리오별 최적 레시피)

이론을 실제 Vamos Coreano 개발·운영 워크플로에 그대로 이식한 **4대 실전 레시피**다.

### 시나리오 A: 신규 문법 · 조사 · 음운변동 인터랙티브 모듈 개발

예: `은/는 vs 이/가` 조사 마스터 모듈, 또는 한국어 음운변동 7대 규칙 인터랙티브 랩(`resource/phonology.html`) 신규 개발.

```mermaid
flowchart LR
    S1["1단계: /grill-me (교육 범위·오개념·UX 잠금)"] --> S2["2단계: /plan (파일 맵 & *.d.ts 계약서 작성)"]
    S2 --> S3["3단계: /teamwork 또는 /swarm 4인 병렬"]

    subgraph T["4인 전문 에이전트 (파일 소유권 100% 분리)"]
        R1["언어학자 (data/phonology-db.json)"]
        R2["UX·CSS 아키텍트 (phonology.html, phonology.css)"]
        R3["프론트엔드 엔지니어 (js/phonology-engine.js)"]
        R4["적대적 QA Verifier (읽기 전용 · 계약 검증)"]
    end

    S3 --> R1
    S3 --> R2
    S3 --> R3
    S3 --> R4
    R1 --> G1["Gate 1: Python 정적 검증 (스키마·CSS 57토큰·HTML)"]
    R2 --> G1
    R3 --> G1
    G1 --> R4
    R4 --> S4["4단계: /boost 최종 심층 검증 (음운 예외·상태 머신)"]
```

- **단계별 실행 요령**:
  1. **`/grill-me`**: *"스페인어권 초급~중급(A1~A2) 학습자가 조사/음운변동에서 가장 많이 틀리는 오개념 5개, 퀴즈 피드백 언어 비율(스페인어 100% 설명 + 한국어 예문), 모바일 390px 한 화면 밀도"*를 5~7개 질문으로 확정한다.
  2. **`/plan` + Contract-First**: `data/hangul-db.d.ts`와 동일한 철학으로 `data/<module>-db.d.ts`를 먼저 생성해 사용자 승인받는다. 이때 **Vamos Coreano 불변 헌법**(순수 DOM API · `innerHTML` 0 · `localStorage` 테마키 외 0 · CSS 12색/57토큰 · `960px`/`760px` · 49px `.sub-bar` · 단일 오브)을 계약서 최상단에 못 박는다.
  3. **`/teamwork` (또는 `/swarm`) 4인 체제**: 4개 소유 영역이 단 한 줄도 겹치지 않으므로 `workspace:"inherit"`에서도 파일 충돌 0으로 초고속 병렬 구축이 가능하다. (단, 기존 공용 파일 `nav.js`나 `resource.html` 연결은 코디네이터가 통합 단계에서 단일 처리.)
  4. **`/boost` 최종 검증**: 통합 직후 `/boost`를 1회 호출해 *"음운 변동 연쇄 적용(예: 겹받침 + 비음화 + 경음화) 반례 탐색 및 JS 엔진 경계값 검증"*을 돌려 99점 이상으로 마감한다.

---

### 시나리오 B: 대규모 학습 DB (180문항 ~ 1,500단어) 언어학 · 원어민 스페인어 검수

예: TOPIK I 1,500단어(`data/topik1-vocab.json`, 60일 · 12테마) 또는 신규 문법/조사 180문항 DB의 전수 언어학·원어민 스페인어·발음 표기 감사.

- **핵심 전략**: 단일 에이전트에게 1,500단어를 한 번에 읽히면 100% 컨텍스트 부패로 300번째 단어 이후 대충 훑고 넘어간다. 반드시 **`Deterministic Gate` → `run_workflow` 청크 팬아웃 + 2단 모델 티어링**으로 쪼갠다.
- **실행 파이프라인**:
  1. **Gate 1 (0토큰)**: `python scripts/build_topik1_db.py --check-only` 및 커스텀 스키마 검사(필수 키 누락, 중복 ID, 공백·특수문자 깨짐, 로마자/발음 필드 형식).
  2. **Gate 2A (`run_workflow` `parallel` + `model="flash"`)**: 1,500단어를 12개 테마(또는 15개 청크 × 100단어) / 180문항을 9개 청크(× 20문항)로 분할해 동시 스캔. 각 워커는 엄격한 JSON `schema`로 `{id, field, issue_type, quote, suggested_fix, confidence}` 배열만 반환.
  3. **Gate 2B (`run_workflow` `model="pro"` Skeptical Critic)**: 1차 스캔에서 플래그된 의심 항목만 모아 **`pro` 티어 단일(또는 소수) 심층 언어학 Critic**에게 전달해 오탐(억까)을 걸러내고 진짜 오류(예: 스페인어 악센트 누락, 오역, 부자연스러운 직역, 한국어 발음변화 오류)만 확정 리스트로 확정.
  4. **단일 작성자 패치 + 재검증**: 확정 JSON 리스트를 바탕으로 원본 CSV/JSON 수정 → `build_topik1_db.py` 재빌드(`topik1-vocab.json` & `file://` 폴백용 `topik1-vocab.js` 동기화) → `--check-only` 통과 확인.

---

### 시나리오 C: 전체 사이트 디자인 토큰 · 반응형 · 접근성 대공사

예: 16개 활성 HTML · 12개 CSS · 13개 JS에 걸친 CSS 57토큰 정화, 49px `.sub-bar` 통일, 접근성(WCAG)·CLS·SEO 전수 패치.

- **핵심 전략**: 공용 CSS(`css/style.css`)와 개별 페이지 HTML이 강하게 결합되어 있으므로 **선행 정적 감사 → 작업 묶음 분리 → Disjoint 병렬 패치 → `/browser` 시각 검증** 순서가 핵심이다.
- **실행 레시피**:
  1. **Read-Only 전수 스캔 (임시 1회성 검사)**: 레포에 영구 검사 스크립트를 남기지 않는다는 프로젝트 규칙(`README_AUDIT_CORRECTION.md` 절대 규칙 2번)을 준수하며, 인라인 PowerShell/Python 원라이너 또는 스크래치 디렉토리에서 10대 축(HTML 밸런스, CSS 57토큰 위반 0건, `width`/`height` CLS, 제목 계층, `meta description` 길이, `type="button"`, `rel="noopener"`)을 0토큰으로 전수 추출.
  2. **2분할 트리아지(Triage)**:
     - **묶음 A (무결성 확정 패치 · 디자인 변화 0%)**: 오타, 악센트, 치수 속성, `type="button"`, 데드 CSS → 사용자 승인 후 `/swarm` 또는 단일 워커로 일괄 적용.
     - **묶음 B (콘텐츠·운영 의사결정)**: 홈 섹션 5 Bento 교체, 404 이미지 처리, SNS URL 확정 → AI가 독단 수정하지 않고 선택지를 제시해 사용자 결정 대기.
  3. **격리 전략**: 여러 페이지의 독립 HTML을 동시 수정할 때는 파일 소유권을 명확히 나눈 `workspace:"inherit"`, 공용 `css/style.css` 리팩토링과 HTML 구조 변경을 병행할 때는 `workspace:"share"`로 격리 후 순차 머지.
  4. **시각 회귀 최종 게이트**: `/browser` 서브에이전트로 데스크톱(1440px)·태블릿 경계(`960px`)·모바일(`390px`, `760px` 이하) × 라이트/다크 모드 스크린샷 교차 확인(호버 알약 미발생, 49px `.sub-bar` 정렬, 단일 오브 정상 렌더링).

---

### 시나리오 D: 주간 토큰 한도를 가장 값어치 있게 소진하는 "고밀도 콘텐츠 공장" 루틴

구독 플랜의 주간/일일 쿼터(Quota)를 "대충 길게 채팅하다가 소진"하지 않고, 매주 프로덕션급 교육 자산 1~2개를 찍어내는 **고밀도 토큰 배분 루틴**이다.

| 단계 / 요일 리듬 | 주력 Antigravity 도구 | 목표 토큰 비중 | 핵심 산출물 & 품질 관리 장치 |
|---|---|:---:|---|
| **Day 1: 기획·계약 잠금** | `/grill-me` → `/plan` | 15% | 확정 기획서 + `data/<module>-db.d.ts` 계약서 + 파일 소유권 표 (이 단계에서 방향 오류 90% 사전 차단) |
| **Day 2~3: 병렬 대량 생산** | `/teamwork` 또는 `/swarm` (3~4인) | 35% | DB JSON + 순수 DOM JS 엔진 + HTML/CSS 모듈 병렬 완공 (`[checkpoint]`마다 실행 가능한 라이브 빌드 유지) |
| **Day 4: 대규모 배치 언어학 검수** | `run_workflow` (`flash` 1차 + `pro` 2차) | 20% | 전 문항/단어 원어민 스페인어·음운론·오타 전수 감사 및 확정 패치 (`flash` 티어로 대량 스캔 비용 70% 절감) |
| **Day 5: 심층 검증 & 무결성 마감** | `/boost` + `/browser` + `/goal` | 25% | 엣지케이스·접근성·모바일 레이아웃 최종 적대적 검증, 99~100점 무결성 달성 |
| **세션 종료 5분: 핸드오프 봉인** | 단일 에이전트 | 5% | `README_AUDIT_CORRECTION.md` 스타일의 **"내일의 나에게 보내는 편지"** (완료 항목 · 절대 건드리지 말 규칙 · 묶음 A/B 체크리스트) 갱신 → 다음 세션 0초 워밍업 |

> **쿼터 극대화 Pro-Tip**: 잔여 주간 쿼터가 남았을 때 가장 ROI가 높은 소비처는 **새 기능을 무리하게 늘리는 것**이 아니라, 이미 만든 핵심 모듈과 DB에 **① `run_workflow` 전수 원어민/언어학 배치 감사**, **② `/boost` 적대적 QA**, **③ `/goal` 기반 접근성·SEO·CLS 100점 폴리싱**을 태워 자산의 완성도를 영구적으로 끌어올리는 것이다.

---

## 5. 바로 복붙해서 쓰는 실전 프롬프트 템플릿 6종

아래 6개 템플릿은 `[대괄호]` 안의 경로·주제만 교체하면 즉시 Antigravity App / IDE / CLI에 복사해 사용할 수 있도록 설계되었다.

---

### 템플릿 ①: `/boost`용 심층 설계 · 적대적 검증 프롬프트

```text
/boost
[목표] Vamos Coreano의 [모듈명: 예) 한국어 음운변동 엔진 js/phonology-engine.js 및 data/phonology-db.json]에 대해
심층 아키텍처 검증 및 치명적 반례(Edge-Case) 전수 탐색을 수행해 줘.

[참조할 진실의 원천]
- 계약 스키마: [예) data/phonology-db.d.ts]
- 구현 파일: [예) js/phonology-engine.js, data/phonology-db.json]
- 프로젝트 절대 헌법:
  1. 순수 DOM API만 사용 (innerHTML 0건, eval/document.write 0건, localStorage 테마키 외 0건)
  2. CSS 12색·57토큰 헌법 준수 (하드코딩 hex/rgb 0건, 브레이크포인트 960px/760px 엄수)
  3. 언어학 메타데이터와 UI 표시 그룹(ui_group) 완전 분리

[3단계 수행 지침]
1. (설계/가설 분해) 현재 구현의 핵심 불변식(Invariant)과 암묵적 가정을 목록화하라.
2. (반례 공격) 다음 4대 축에서 깨지는 반례를 최소 각 3개 이상 시도해 검증하라:
   - 언어학/음운론 경계값 (겹받침, 'ㅎ' 탈락/축약, 구개음화 vs 연음 충돌, 공명음/장애음 구분)
   - 스페인어권 학습자 오개념 유발 표현 및 철자/악센트 오류
   - 브라우저/DOM 상태 머신 (빠른 연타, 키보드 내비게이션, 모바일 390px, file:// 폴백)
   - 스키마 계약 위반 (불가능한 상태 조합, null 처리 누락)
3. (검증된 패치) 실제 재현 또는 코드 라인 증거가 확인된 P0/P1 결함만 최소 침습 패치안을 제시하고,
   근거 없는 스타일 취향 지적(억까)은 출력하지 마라.
```

---

### 템플릿 ②: `/teamwork`용 4인 전문 에이전트 분업 지시 프롬프트

```text
/teamwork
Vamos Coreano에 신규 인터랙티브 학습 모듈 [모듈명: 예) 한국어 핵심 조사 마스터]를 구축한다.
착수 전 먼저 계약 스키마([예) data/particles-db.d.ts])를 확정하고,
이후 아래 4명의 전문 에이전트가 **서로 겹치지 않는 파일 소유권**으로 병렬 실행·교차 검증하라.

[프로젝트 절대 헌법 (전원 공통)]
- CSS: 12색·57토큰 헌법 엄수(하드코딩 hex/rgb 금지, --p-* 금지, 브레이크포인트 960px/760px, 49px .sub-bar, 단일 오브, 호버 알약 금지)
- JS: 순수 DOM API (innerHTML 0건, 외부 CDN 의존 0건, file:// 환경 안전 동작)
- 언어: UI·설명은 자연스러운 중립 스페인어(악센트·철자 100% 정확), 한국어 예문·발음은 국립국어원 표준 발음법 준수

[4인 역할 및 배타적 파일 소유권]
1. @linguist (한국어학·스페인어 교육 전문가)
   - 소유 파일: data/[module]-db.json
   - 임무: *.d.ts 계약을 100% 준수하는 학습 데이터·예문·오답 함정(trapEs)·퀴즈 문항 작성.
   - 완료 기준: 스키마 검증 통과 + 전 항목 스페인어 악센트/철자 자가 점검 완료.

2. @ux_architect (UX·접근성·CSS 토큰 아키텍트)
   - 소유 파일: resource/[module].html, css/[module].css
   - 임무: 모바일 390px 우선 반응형 레이아웃, 라이트/다크 모드 토큰 순수성 100%, WCAG 제목 계층(h1 1개·건너뜀 0), 모든 버튼 type="button", 이미지 width/height 명시.

3. @engineer (프론트엔드 상태 머신 엔지니어)
   - 소유 파일: js/[module]-engine.js
   - 임무: *.d.ts 계약 기반 렌더링·필터·인터랙티브 연습 엔진 구현. innerHTML 0건, 키보드 접근성, 빈 상태/에러 방어.

4. @devils_advocate (스탠포드급 악마의 대변인 QA — 읽기 전용, 제품 파일 수정 금지)
   - 소유 파일: 없음 (검증 전용)
   - 임무:
     a) Gate 1(정적/스키마/CSS 토큰/HTML 구조 자동 검증) 선행 실행
     b) 작성자 사고 과정을 배제하고 오직 [산출물 vs 헌법·*.d.ts]만 대조해 치명적 결함 공격
     c) 모든 지적은 반드시 [파일:라인 + 재현 증거 + 위반 조항 + 최소 수정안] 4요소를 포함하고, 증거 없는 취향 트집(억까)은 금지.

[마일스톤 & 종료 조건]
- M1: *.d.ts 계약 잠금 → M2: 3인 병렬 초안 + Gate 1 0 Error → M3: @devils_advocate 적대적 QA 및 패치 → M4: 전체 회귀 통과 후 임시 스크립트 완전 삭제.
- P0/P1 결함 0건, Gate 1 0 Error 달성 시 즉시 종료 보고하라.
```

---

### 템플릿 ③: `/grill-me`용 기획 빈틈 털기 인터뷰 프롬프트

```text
/grill-me
Vamos Coreano에 [신규 기능/모듈 아이디어: 예) 한국어 불규칙 활용 인터랙티브 훈련장]을 기획하고 있다.
코드를 한 줄도 쓰기 전에, 내 기획의 숨은 빈틈·모순·오버엔지니어링 위험을 찾아내기 위해
**한 번에 1개 질문씩** 날카롭게 역인터뷰해 줘.

[인터뷰 규칙]
1. 질문마다 반드시 너의 추천안(Default Recommendation)과 트레이드오프를 2~3줄로 함께 제시하라.
2. 아래 5개 축을 순서대로 검증하되, 총 7~9개 질문 이내로 핵심만 파고들어라:
   - 축 1 (교육학·범위): 스페인어권 초급/중급 학습자가 진짜 막히는 핵심 20%는 무엇이고, 이번에 과감히 뺄 80%는 무엇인가?
   - 축 2 (언어학 모델): 다축 데이터 스키마(*.d.ts)에서 UI 분류와 언어학 규칙이 충돌할 지점은 어디인가?
   - 축 3 (UX·모바일): 390px 모바일 화면에서 스크롤 피로 없이 1분 안에 성취감을 주는 상호작용은?
   - 축 4 (아키텍처·헌법): 정적 GitHub Pages + file:// 폴백 + CSS 57토큰 헌법 제약 하에 구현 한계는?
   - 축 5 (검증 기준): 완성 후 "99점 이상 통과"를 판정할 정량적 Done Bar는 무엇인가?
3. 인터뷰가 끝나면 즉시 실행 가능한 [확정 기획서 + *.d.ts 초안 + 파일 소유권 표]로 정리해 출력하라.
```

---

### 템플릿 ④: `/goal`용 야간 / 장시간 무결성 완주 프롬프트

```text
/goal
[목표] Vamos Coreano의 [대상 작업: 예) README_AUDIT_CORRECTION.md의 '묶음 A' 무결성 100% 패치 및 신규 모듈 전체 검증]을
중간 확인 요청 없이 아래 완료 조건이 100% 검증될 때까지 자율 완주하라.

[절대 금지 영역 (위반 시 즉시 실패)]
- js/class.js (158B 스텁) 수정·삭제 금지
- data/topik1-vocab.js (file:// 폴백 자산) 삭제 금지
- 레포지토리 내부에 영구 검사 스크립트(scripts/check_*.py 등) 추가 금지 (검증은 임시 스크래치 또는 인라인 커맨드 실행 후 흔적 제거)
- 사용자 의사결정 영역(홈 섹션 5 카피 변경, Julio 사진, SNS TODO URL, 디자인 레이아웃 변경) 임의 수정 금지

[필수 완료 조건 (Done Bar — 전 항목 실측 출력으로 증명)]
1. HTML 전수 검사: 활성 16개 HTML 태그 밸런스 오류 0건, 중복 id 0건, 모든 #th 버튼 type="button" 명시.
2. CSS 헌법 검사: 12개 CSS 파일 하드코딩 hex/rgb 0건, --p-* 0건, 미정의 var() 0건, 비공식 브레이크포인트 0건.
3. JS·데이터 검사: 모든 JS 구문 오류 0건, `python scripts/build_topik1_db.py --check-only` 경고 0건.
4. 변경 후 회귀 검증: git diff 검토하여 의도치 않은 시각/동작 변화 0건 확인.

[실패 시 복구 규칙]
- 어떤 수정이 기존 테스트나 정적 검사를 깨뜨리면 해당 변경을 즉시 원복하고 원인을 격리한 뒤 재시도하라.
- 완료 조건 1~4를 모두 통과한 시점에 불필요한 임시 파일을 정리하고, 변경 파일 요약과 검증 커맨드 실측 결과만 간결히 보고하고 종료하라.
```

---

### 템플릿 ⑤: 억까 금지 + 진짜 결함만 잡아내는 적대적 QA 프롬프트

```text
너는 지금부터 이전 작성자의 사고 과정을 전혀 모르는 **독립 적대적 감사관(Skeptical Auditor)**이다.
아래 대상 파일들을 프로젝트 헌법과 대조해 **진짜 결함(Real Defects)**만 외과수술처럼 적발하라.

[검사 대상 파일]
- [파일 경로 목록 나열]

[적용 헌법 및 계약]
- 스키마 계약: [예) data/hangul-db.d.ts]
- 디자인 헌법: CSS 12색·57토큰(하드코딩 색 0, 960px/760px, 49px .sub-bar, 호버 알약 0), 순수 DOM API
- 언어 기준: 중립 스페인어 철자·악센트·문법 100% 정확 + 한국어 표준 발음법/언어학 정확성

[의도된 설계 보호 목록 — 아래 항목은 결함으로 보고 금지(False-Positive Allowlist)]
- data/topik1-vocab.js: file:// 로컬 CORS 폴백용 의도적 자산
- js/class.js: 사용자 합의 유지 스텁
- js/class-detail.js의 정적 COURSES innerHTML: 외부 입력 없음
- @media (prefers-reduced-motion: reduce) 내부의 !important

[억까 차단 & 증거 강제 헌법 — 반드시 준수]
1. 모든 지적은 아래 4요소를 반드시 포함해야 하며, 하나라도 빠지면 보고서에서 스스로 삭제하라:
   - [좌표] 파일경로:라인번호 또는 JSON 경로
   - [증거] 문제 텍스트/코드 원문 인용 또는 재현 반례
   - [위반 조항] 깨진 헌법·스키마·표준 규칙명
   - [수정안] 기존 디자인·동작을 해치지 않는 최소 패치
2. "변수명을 바꾸면 더 깔끔하다", "주석을 더 달면 좋겠다" 같은 주관적 취향 지적(억까)은 엄금한다.
3. **최소 결함 할당량은 0건이다.** 실제 검증 결과 결함이 없으면 억지로 문제를 만들어내지 말고,
   수행한 검증 항목과 증거 로그를 첨부해 당당하게 `PASS (P0/P1 0건)`을 선언하라.
4. 심각도는 P0(기능 붕괴·데이터 손상·치명적 오개념) / P1(라이브 오타·404·명세 불일치) / P2(접근성·CLS·SEO·성능)로만 분류하라.
```

---

### 템플릿 ⑥: `run_workflow` Python Fan-out 배치 검수 템플릿 코드

아래 스크립트는 Google Antigravity의 `run_workflow` 실행 규격(`phase`, `log`, `agent`, `parallel`, `call_tool`, `schema`, `model` 티어링, `WORKSPACES`, `args`)을 100% 준수하는 **2단계 병렬 DB 검수 파이프라인**이다.  
(사용법: 스크래치 디렉토리에 저장 후 `run_workflow(ScriptPath=".../audit_db_workflow.py", Args={"db_path": "data/topik1-vocab.json", "chunk_size": 100}, Description="TOPIK I 1,500단어 2단 병렬 언어학·스페인어 전수 검수")` 호출)

```python
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Vamos Coreano 2-Stage Parallel DB Audit Workflow (run_workflow 규격 100% 준수)
# Stage 0: Deterministic Gate (0토큰 Python 선행 검증)
# Stage 1: High Fan-out Scan (model="flash", 청크별 격리 병렬 스캔)
# Stage 2: Skeptical Critic Adjudication (model="pro", 오탐/억까 필터링 & 확정)
# ---------------------------------------------------------------------------

root = Path(WORKSPACES[0]) if WORKSPACES else Path(".")
db_rel = args.get("db_path", "data/topik1-vocab.json")
chunk_size = int(args.get("chunk_size", 100))
db_file = root / db_rel

# Strict JSON Schema: 에이전트가 finish 툴로 반환해야 하는 정확한 구조
ISSUE_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "item_id": {"type": "string"},
        "field": {"type": "string"},
        "severity": {"type": "string", "enum": ["P0", "P1", "P2"]},
        "category": {
            "type": "string",
            "enum": [
                "spanish_typo_or_accent",
                "spanish_unnatural_or_mistranslation",
                "korean_phonology_or_pronunciation",
                "korean_grammar_or_orthography",
                "schema_or_pedagogy_mismatch",
            ],
        },
        "original_value": {"type": "string"},
        "evidence_and_rule": {"type": "string"},
        "suggested_fix": {"type": "string"},
    },
    "required": [
        "item_id",
        "field",
        "severity",
        "category",
        "original_value",
        "evidence_and_rule",
        "suggested_fix",
    ],
}

CHUNK_RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "chunk_index": {"type": "integer"},
        "checked_count": {"type": "integer"},
        "candidates": {"type": "array", "items": ISSUE_ITEM_SCHEMA},
    },
    "required": ["chunk_index", "checked_count", "candidates"],
}

ADJUDICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "confirmed_defects": {"type": "array", "items": ISSUE_ITEM_SCHEMA},
        "rejected_false_positives": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item_id": {"type": "string"},
                    "field": {"type": "string"},
                    "rejection_reason": {"type": "string"},
                },
                "required": ["item_id", "field", "rejection_reason"],
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["confirmed_defects", "rejected_false_positives", "summary"],
}

# ===========================================================================
# Phase 0: Deterministic Gate (0토큰 구조 로딩 & 청크 분할)
# ===========================================================================
phase("Phase 0: Deterministic Load & Chunking")
raw = json.loads(db_file.read_text(encoding="utf-8"))
items = raw if isinstance(raw, list) else raw.get("items") or raw.get("words") or []
assert len(items) > 0, f"No auditable items found in {db_rel}"

chunks = [
    (idx, items[i : i + chunk_size])
    for idx, i in enumerate(range(0, len(items), chunk_size))
]
log(f"Loaded {len(items)} items from {db_rel} -> {len(chunks)} chunks (size={chunk_size})")

# ===========================================================================
# Phase 1: Parallel Semantic Scan (Fresh Context, model="flash" 티어 최적화)
# ===========================================================================
phase("Phase 1: Parallel Linguistic & Spanish Scan (flash)")


def make_scanner(chunk_pair):
    chunk_idx, slice_items = chunk_pair
    payload = json.dumps(slice_items, ensure_ascii=False)
    prompt = f"""Audit chunk #{chunk_idx} ({len(slice_items)} items) from Vamos Coreano ({db_rel}).

[Audit Mandate]
Inspect fields such as id, kr, pron, phoneticChange, es, pos, exKr, exEs (or module equivalents).
Check ONLY genuine, objective defects in:
1. Spanish spelling, diacritics/accents (á, é, í, ó, ú, ñ, ü), inverted punctuation (¿, ¡).
2. Spanish mistranslation or misleading gloss for a Spanish-speaking Korean learner.
3. Korean orthography, pronunciation (pron vs kr, phoneticChange flag), or IPA inaccuracy.
4. Pedagogical contradiction between Korean example (exKr) and Spanish translation (exEs).

[Anti-Nitpick Rule]
- Do NOT invent stylistic preferences or synonymous rewrites when the original is already natural and accurate.
- If a chunk has 0 real defects, return an empty candidates array [].
- Every candidate MUST cite the exact original_value and the violated linguistic rule.

[Chunk Payload JSON]
{payload}
"""
    return agent(
        prompt=prompt,
        schema=CHUNK_RESULT_SCHEMA,
        role=f"Scanner #{chunk_idx:02d}",
        workspace="inherit",
        model="flash",
    )


scan_results = await parallel(chunks, make_scanner)

all_candidates = []
for res in scan_results:
    log(
        f"Chunk #{res['chunk_index']:02d}: checked={res['checked_count']}, "
        f"candidates={len(res['candidates'])}"
    )
    all_candidates.extend(res["candidates"])

log(f"Total Stage-1 candidate defects: {len(all_candidates)}")

# ===========================================================================
# Phase 2: Skeptical Critic Adjudication (model="pro", 억까 필터링 & 최종 확정)
# ===========================================================================
phase("Phase 2: Skeptical Critic Adjudication (pro)")

if not all_candidates:
    final_report = {
        "confirmed_defects": [],
        "rejected_false_positives": [],
        "summary": f"PASS: 0 defects across {len(items)} items in {db_rel}.",
    }
else:
    critic_prompt = f"""You are the final Skeptical Linguistic Critic for Vamos Coreano ({db_rel}).
Review the {len(all_candidates)} candidate defects flagged by Stage-1 parallel scanners.

[Dual Mission]
1. CONFIRM every genuine P0/P1/P2 error (typos, missing accents, mistranslations, Korean phonology errors) with exact verified suggested_fix.
2. REJECT every false positive / stylistic nitpick (e.g., valid Latin American vs Peninsular Spanish synonyms, acceptable beginner-friendly glosses, or scanner hallucinations) and record the exact rejection_reason.

[Stage-1 Candidate List JSON]
{json.dumps(all_candidates, ensure_ascii=False, indent=2)}
"""
    final_report = await agent(
        prompt=critic_prompt,
        schema=ADJUDICATION_SCHEMA,
        role="Skeptical Linguistic Critic",
        workspace="inherit",
        model="pro",
    )

log(
    f"FINAL: confirmed={len(final_report['confirmed_defects'])}, "
    f"rejected_nitpicks={len(final_report['rejected_false_positives'])}"
)
print(json.dumps(final_report, ensure_ascii=False, indent=2))
```

---

## 6. 안티패턴 & 토큰 낭비 주의보 (하지 말아야 할 6가지)

멀티에이전트 환경에서는 잘못된 습관 하나가 토큰 소모를 5배로 폭증시키면서 품질은 오히려 떨어뜨린다. 아래 **6대 안티패턴**을 반드시 경계해야 한다.

### 안티패턴 ①: 역할 중복 분업 & "탐색 전용 선행 웨이브" 낭비
- **증상**: 구현 워커를 띄우기 전에 "먼저 코드베이스를 읽어 올 `explorer` 2명"을 띄우고, 그 보고서를 받은 뒤 다시 구현 워커 3명에게 같은 파일을 읽히는 패턴.
- **발생 메커니즘**: Fresh Context인 구현 워커는 어차피 코드를 수정하려면 해당 파일을 직접 다시 읽어야 한다. 선행 `explorer`가 소비한 입력 토큰이 100% 중복 과금되고 전체 지연 시간(Latency)만 늘어난다.
- **교정 레시피**: 코디네이터가 최상위 구조만 1~2회 빠르게 읽은 뒤, 첫 턴부터 각 구현 워커에게 **수직 슬라이스(자기 영역 탐색 + 구현 + 슬라이스 테스트)**를 통째로 배정한다(`native_swarm_coordination` 핵심 원칙).

### 안티패턴 ②: 공유 파일 동시 쓰기 충돌 & 격리 워크스페이스 미병합 종료
- **증상**: `workspace:"inherit"`에서 워커 A와 B가 동시에 `css/style.css`나 `index.html`을 편집해 서로의 diff를 덮어쓰거나, `workspace:"share"`에서 20분 작업한 워커를 머지하지 않고 `kill`해 작업이 통째로 증발하는 사고.
- **발생 메커니즘**: 파일 소유권 매트릭스 미설계 + `share`/`branch`의 임시(Ephemeral) 수명 주기 망각.
- **교정 레시피**: ① "공유 파일 동시 편집은 관리할 문제가 아니라 **설계로 원천 제거할 실패 모드**"임을 명심해 파일당 1인 소유를 강제한다. ② 공용 진입점(`index.html`, `nav.js`, `style.css`)은 코디네이터 또는 단일 오너만 수정한다. ③ `share`/`branch` 워커는 반드시 커밋·머지·체리픽 또는 패치 반환 확인 후에만 `kill`한다.

### 안티패턴 ③: 검증 기준 없는 "꼼꼼히 봐줘 / 더 좋게 개선해 줘"
- **증상**: 에이전트가 이미 통과한 코드를 끝없이 리팩토링하거나, 요청하지 않은 디자인 변경(예: 호버 알약 추가, 새 CSS 변수 임의 생성)을 저질러 헌법을 깨뜨린다.
- **발생 메커니즘**: 명확한 Done Bar(종료 조건)가 없으면 LLM은 "더 많은 변경을 생성하는 것 = 성실함"으로 오해해 무한 폴리싱 루프에 빠진다.
- **교정 레시피**: 모든 브리프 끝에 **"완료 기준(Done Bar) + 통과 즉시 중단(Stop once passing — no open-ended polish)"** 조항을 명시한다.

### 안티패턴 ④: 억까 유발 프롬프트 ("최소 10개 이상의 문제점을 찾아라")
- **증상**: 실제로는 98점짜리 코드/DB인데, 할당량을 채우기 위해 정상적인 스페인어 동의어를 오역으로 몰거나 `topik1-vocab.js` 같은 의도된 폴백을 삭제하라고 권고한다.
- **발생 메커니즘**: 최소 결함 개수를 강제하면 모델은 조건을 만족시키기 위해 결함을 **환각(Hallucination)**한다.
- **교정 레시피**: 템플릿 ⑤처럼 **"최소 결함 할당량은 0건이다. 결함이 없으면 증거와 함께 PASS를 선언하라"**와 **의도된 설계 보호 목록(Allowlist)**을 반드시 삽입한다.

### 안티패턴 ⑤: 작성자 컨텍스트 오염 핸드오프 ("방금 짠 코드 네가 리뷰해")
- **증상**: 수십 턴 코딩한 동일 대화창 맨 아래에 *"이제 까다로운 시니어 엔지니어 입장에서 방금 네가 만든 걸 리뷰해 줘"*라고 입력.
- **발생 메커니즘**: 페르소나 문장 1줄을 추가해도 컨텍스트 윈도우 95%를 차지하는 이전 대화(자기 합리화 히스토리)의 어텐션 관성을 이길 수 없다.
- **교정 레시피**: 리뷰어/Critic은 반드시 **새로운 대화·`invoke_subagent`·`run_workflow`·`/swarm` 독립 `verifier`** 등 물리적으로 분리된 Fresh Context로 기동하고, 결과물 파일 경로와 헌법만 전달한다.

### 안티패턴 ⑥: 과도한 `@all` / CC 멘션 & 1인 작업에 과잉 스웜
- **증상**: 1~2개 파일 수정(예: `join.html` 오타 1건 + `about.html` 악센트 1건)에 5인 스웜을 띄우거나, 모든 워커가 중간 보고마다 `@all` 또는 `(cc @coordinator)`를 붙여 워커 전원이 불필요하게 깨어나며 쿼터가 순식간에 증발한다.
- **발생 메커니즘**: 스웜 보드에서 `@mention`은 매 호출마다 대상 에이전트의 새 턴과 전체 컨텍스트 입력 토큰을 유발한다. 또한 결합도가 높은 1~3개 파일 작업은 워커 간 핸드오프 오버헤드가 병렬 이득을 압도한다.
- **교정 레시피**:
  - 결합된 1~3개 파일 수정 → 단일 에이전트 또는 `1-worker` (별도 `verifier`/`monitor` 생략).
  - `@all`은 **전원에게 적용되는 인터페이스 변경·규칙 공지**에만 한정.
  - 피어 핸드오프(`author ↔ verifier`)에서는 **다음 행동을 취할 1명만 `@mention`**하고, `@coordinator`는 최종 `[done]`이나 블로커 시에만 호출한다.

---

## 7. 실증 실험 로그 — 이번 token_fire 프로젝트 병렬+적대적 검증 실측 결과

> **실험 목적**: 본 백서에서 수립한 **계약 선행 팬아웃(Contract-First Fan-out) + 컨텍스트 격리(Fresh-Context Handoff) + 이중 방어 게이트(Deterministic + Semantic) + 적대적 Critic QA** 아키텍처가 실제 Vamos Coreano `token_fire` 프로젝트 제작 과정에서 얼마나 많은 실제 결함을 조기 포착하고 품질을 끌어올렸는지 정량 실측한다.

<!-- TO BE POPULATED BY COORDINATOR AFTER STEP 6 ADVERSARIAL QA -->

### 7.1 Phase별 오케스트레이션 구조 및 투입 리소스 실측

| Phase | 실행 모드 / 토폴로지 | 참여 에이전트 역할 및 수 | 워크스페이스 전략 | 주요 산출물 | 소요 시간 / 특이사항 |
|---|---|---|:---:|---|---|
| **Phase 1: 병렬 설계 & 계약 잠금** | `[TBD]` | `[TBD: 아키텍트 / 언어학자 / 리서처 등]` | `[TBD]` | `[TBD: *.d.ts, 설계 문서, 백서]` | `[TBD]` |
| **Phase 2: DB · 웹 모듈 병렬 구축** | `[TBD]` | `[TBD: DB 작성자 / JS 엔진 / HTML·CSS 등]` | `[TBD]` | `[TBD: *.json, *.js, *.html, *.css]` | `[TBD]` |
| **Phase 3: 이중 방어 & 적대적 Critic QA** | `[TBD]` | `[TBD: Gate 1 스크립트 + Fresh-Context Critic]` | `inherit` (읽기 전용) | `[TBD: 결함 리포트 / 증빙 로그]` | `[TBD]` |
| **Phase 4: 타깃 패치 & 최종 회귀 통과** | `[TBD]` | `[TBD: 작성자 패치 + 전체 스위트 재검증]` | `[TBD]` | `[TBD: 최종 릴리즈 후보]` | `[TBD]` |

### 7.2 적대적 Critic QA 실제 적발 결함 분포 및 수정 전후 비교

| 검사 축 | P0 (치명) | P1 (주요) | P2 (개선) | 억까/오탐 기각 | 실제 수정 반영 | 대표 적발 사례 (수정 전 → 수정 후) |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **한국어 언어학 · 음운론 · 문법 정확성** | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| **원어민 스페인어 철자 · 악센트 · 자연스러움** | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| **데이터 스키마 (`*.d.ts`) · JSON 무결성** | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| **CSS 12색 · 57토큰 헌법 · 반응형 UI** | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| **JS 순수 DOM API · 상태 머신 · 접근성(A11y)** | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| **합계 (Total)** | **`[TBD]`** | **`[TBD]`** | **`[TBD]`** | **`[TBD]`** | **`[TBD]`** | **`[TBD]`** |

### 7.3 이중 방어 게이트 기여도 비교 (Deterministic Gate vs Semantic Adversarial QA)

| 지표 | Gate 1 (기계적 검증기 · 0토큰) | Gate 2 (Fresh-Context 적대적 Critic QA) | 비고 |
|---|:---:|:---:|---|
| **적발 결함 건수** | `[TBD]` | `[TBD]` | `[TBD]` |
| **단독 포착률 (상대 게이트가 못 잡은 결함)** | `[TBD]` | `[TBD]` | `[TBD]` |
| **오탐(False Positive) 비율** | `[TBD]` | `[TBD]` | `[TBD]` |
| **최종 패치 후 잔존 P0/P1 결함** | `0건 목표` (`[TBD]`) | `0건 목표` (`[TBD]`) | `[TBD]` |

### 7.4 코디네이터 사후 회고 (Post-Mortem Insights)

- **가장 큰 품질 도약을 만든 패턴**: `[TBD — Step 6 적대적 QA 종료 후 코디네이터 기입]`
- **가장 효과적으로 차단된 거짓 합의 / 컨텍스트 오염 사례**: `[TBD]`
- **다음 `token_fire` 스프린트에서 개선할 오케스트레이션 포인트**: `[TBD]`

---

## 참고 문헌 및 근거 출처

1. **Google Antigravity 공식 로컬 및 온라인 레퍼런스**
   - `antigravity-guide` (`SKILL.md`, `references/app.md`, `references/cli.md`, `references/ide.md`)
   - `run-workflow` (`SKILL.md` — Python 3.8+ `agent`, `parallel`, `pipeline`, `phase`, `call_tool`, `trajectory` 스펙)
   - `native_swarm` · `native_swarm_coordination` · `native_swarm_sizing` (`SKILL.md` — 보드 기반 워커 사이징, 채널, `inherit`/`share`/`branch` 격리, Verifier 비율 원칙)
   - Google Antigravity Public Docs (`https://antigravity.google/llms.txt`, `/docs/features.md`, `/docs/cli/reference.md`)
2. **멀티에이전트 LLM 검증 · 아첨 · 컨텍스트 격리 연구**
   - Yao et al., *Peacemaker or Troublemaker: How Sycophancy Shapes Multi-Agent Debate* (arXiv:2509.23055)
   - Pitre et al., *CONSENSAGENT: Towards Efficient and Effective Consensus in Multi-Agent LLM Interactions through Sycophancy Mitigation* (2025)
   - Bertalanič & Fortuna, *Consensus Collapse* (arXiv:2605.00914)
   - *Emergence of Biased Consensus in Multi-Agent LLM Debates* (OpenReview, 2026)
   - Anthropic Engineering, *Building Effective Agents* (Orchestrator-Workers, Evaluator-Optimizer, Context Rot & Fresh-Context Handoff)
3. **Vamos Coreano 실증 기준 문서**
   - [`README_AUDIT_CORRECTION.md`](../README_AUDIT_CORRECTION.md) (2026-12-13 전수검사 93개 파일 · 10대 축 성적표 · 억까 0% 팩트체크 사례)
   - [`data/hangul-db.d.ts`](../data/hangul-db.d.ts) (다축 언어학 vs `ui_group` 분리 및 판별 유니온 Contract-First 스키마)
