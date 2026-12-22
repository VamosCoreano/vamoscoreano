/* ==========================================================================
   data/particulas-db.d.ts — Vamos Coreano Partículas (조사) Strict Schema
   - 다축 언어학 메타데이터(격조사·보조사·접속조사 / 음운 이형태 / 대치·결합 규칙)와
     UI 표시용 학습 모듈(moduleId: M1..M10) 완전 분리
   - 01_LINGUISTIC_SPEC_PARTICULAS.md 7대 언어학 헌법을 TypeScript 타입 수준에서 강제
   - js/quiz-engine.js normalizeDeckData()와 100% 호환되는 QuizEngineCompatibleDeck 포함
   ========================================================================== */

/* --------------------------------------------------------------------------
   1. 순수 UI 커리큘럼 식별자 (언어학 판정 로직에 절대 사용 금지)
   -------------------------------------------------------------------------- */

export type ModuleId =
  | "M1"
  | "M2"
  | "M3"
  | "M4"
  | "M5"
  | "M6"
  | "M7"
  | "M8"
  | "M9"
  | "M10";

export type ModuleNumber = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10;

export type CefrLevel = "A1" | "A2" | "A1-A2";

/* --------------------------------------------------------------------------
   2. 다축 언어학 분류 체계 (Multi-Axis Linguistic Taxonomy)
   -------------------------------------------------------------------------- */

export type LinguisticCategory = "case_marker" | "auxiliary" | "conjunctive";

export type CaseSubCategory =
  | "nominative"
  | "nominative_honorific"
  | "complement"
  | "accusative"
  | "genitive"
  | "adverbial_locative_static"
  | "adverbial_locative_dynamic"
  | "adverbial_goal"
  | "adverbial_source"
  | "adverbial_dative"
  | "adverbial_dative_honorific"
  | "adverbial_source_animate"
  | "adverbial_instrumental_directional"
  | "adverbial_comitative"
  | "adverbial_comparative"
  | "adverbial_similative";

export type AuxiliarySubCategory =
  | "topic_contrast"
  | "additive"
  | "exclusive"
  | "disjunctive_approx"
  | "boundary_start"
  | "boundary_end";

export type ConjunctiveSubCategory = "coordinative";

export type ParticleSubCategory =
  | CaseSubCategory
  | AuxiliarySubCategory
  | ConjunctiveSubCategory;

export type RegisterLevel =
  | "neutral"
  | "formal_written"
  | "neutral_spoken"
  | "casual_spoken"
  | "honorific";

export type AnimacyConstraint =
  | "any"
  | "animate_only"
  | "animate_honorific_only"
  | "inanimate_only";

export type PhonologicalRuleTag =
  | "none"
  | "resyllabification"
  | "double_coda_resyllabification"
  | "palatalization"
  | "tensification"
  | "nasalization"
  | "aspiration"
  | "lateral_gemination"
  | "velar_nasal_retention"
  | "ui_to_e"
  | "pronoun_suppletion"
  | "genitive_contraction";

/* --------------------------------------------------------------------------
   3. 음운론적 이형태 규칙 (Allomorphy & ㄹ-Coda Exception)
   -------------------------------------------------------------------------- */

/**
 * 유니코드 종성 계산 공식 jong = (cp - 0xAC00) % 28 기준 3분지 조건:
 * - "none": jong === 0 (받침 없음)
 * - "consonant_rieul": jong === 8 (단일 ㄹ받침만 해당; ㄺ/ㄻ/ㄼ 등 겹받침 제외)
 * - "consonant_general": jong ∈ [1..7, 9..27] (단일 비-ㄹ 받침 및 모든 겹받침)
 */
export type CodaCondition = "none" | "consonant_general" | "consonant_rieul";

export type AllomorphPattern =
  | "invariant"
  | "binary_coda"
  | "rieul_exception";

export interface PronounSuppletionRule {
  basePronounKr: string; // 예: "나", "저", "너", "누구"
  particleForm: string; // 예: "가", "의"
  resultKr: string; // 예: "내가", "제가", "네가", "누가", "제", "내", "네"
  forbiddenKr: string; // 예: "나가", "저가", "누구가"
  pron: string;
  colloquialPron?: string; // 예: 네가 → "[니가]"
  noteEs: string;
}

export interface AllomorphVariant {
  condition: CodaCondition;
  form: string;
  exampleNounKr: string;
  exampleCombinedKr: string;
  examplePron: string;
  exampleIpa: string;
  phoneticChange: boolean;
  phonologicalRules: PhonologicalRuleTag[];
  exampleEs: string;
  noteEs?: string;
}

export interface AllomorphRule {
  pattern: AllomorphPattern;
  formsByCondition: Record<CodaCondition, string>;
  variants: [AllomorphVariant, AllomorphVariant, AllomorphVariant];
  pronounSuppletions?: PronounSuppletionRule[];
  numericOrLoanwordNotesEs?: string[];
  phonologicalRationaleEs: string;
}

/* --------------------------------------------------------------------------
   4. 보조사 대치·결합 규칙 (Particle Replacement & Stacking Matrix)
   -------------------------------------------------------------------------- */

export type StackingBehavior =
  | "replace_target" // 도·만·은/는이 은·는/이·가/을·를을 대치(탈락)
  | "stack_after_target" // 부사격 조사(에/에서/에게/한테/께/(으)로/와·과/까지) 뒤에 도/만/은·는 결합
  | "stack_before_target" // 강조 결합(만이/만을/만은) 또는 범위 대조(N만으로)
  | "forbidden"; // 절대 비문 (*은도, *가도, *을만, *도에, *도에서 등)

export interface StackingRule {
  id: string;
  moduleId: ModuleId; // 화면 표시 전용
  delimiterId: string; // 예: "p-do", "p-man", "p-eun-neun", "p-buteo", "p-kkaji"
  delimiterLabel: string; // 예: "도", "만"
  targetParticleId: string; // 예: "p-i-ga", "p-e", "p-eseo"
  targetParticleLabel: string; // 예: "이/가", "에", "에서"
  behavior: StackingBehavior;
  correctOrderKr: string; // 예: "학교에도", "저도", "집에서만"
  correctPron: string;
  correctEs: string;
  wrongExampleKr: string; // 예: "*학교도에", "*저는도", "*집만에서"
  explanationEs: string;
  optionalEmphaticFormKr?: string; // 예: "너만이", "물만을", "물만으로"
  optionalEmphaticNoteEs?: string;
}

/* --------------------------------------------------------------------------
   5. 예문 · 조사 엔트리 · 학습 모듈 (Core Curriculum Entities)
   -------------------------------------------------------------------------- */

export interface ParticleSentenceExample {
  kr: string;
  pron: string;
  phoneticChange: boolean;
  es: string;
  highlightedChunkKr: string; // 조사 결합 어절 (예: "지하철로", "도서관에서")
  phonologicalRules: PhonologicalRuleTag[];
  literalNoteEs?: string; // 스페인어 직역 대조 (예: "En cuanto al elefante, la trompa es larga")
}

export interface ParticleEntry {
  id: string; // 예: "p-eun-neun", "p-i-ga", "p-euro"

  // --- 순수 UI 커리큘럼 소속 (언어학 로직에 사용 금지) ---
  moduleId: ModuleId;
  moduleNum: ModuleNumber;
  orderInModule: number;
  level: CefrLevel;

  // --- 다축 언어학 메타데이터 ---
  displayForm: string; // 예: "은/는", "이/가", "(으)로", "에게/한테/께"
  canonicalForms: string[]; // 예: ["은", "는"] 또는 ["로", "으로"]
  linguisticCategory: LinguisticCategory;
  subCategory: ParticleSubCategory;
  secondaryCategory?: LinguisticCategory | null; // 이중 자격(와/과, 부터/까지 등)
  secondarySubCategory?: ParticleSubCategory | null;
  dualRoleNoteEs?: string | null;

  register: RegisterLevel;
  animacy: AnimacyConstraint;
  replacesCoreCases: boolean; // 은/는, 도, 만 등 주격·목적격 대치 여부
  canStackAfterAdverbial: boolean; // 에/에서/에게/(으)로 뒤 결합 가능 여부
  blocksDeicticTimeNouns?: boolean; // 에: 어제/오늘/내일/모레/지금/언제 결합 금지

  // --- 음운론 이형태 명세 ---
  allomorph: AllomorphRule;

  // --- 스페인어 직관 학습 해설 (Zero English Filter, tú 어조) ---
  labelEs: string; // 예: "Partícula de tema y contraste"
  spanishEquivalents: string[]; // 예: ["en cuanto a…", "pero…"] 또는 ["en", "a"]
  coreRuleEs: string;
  functionsEs: string[];
  predicateGovNotesEs?: string[]; // 형용사 vs 타동사, 높임 서술어 호응 등
  tipEs: string;
  trapEs: string | null;
  examples: ParticleSentenceExample[];
}

export interface ParticleModule {
  id: ModuleId;
  num: ModuleNumber;
  slug: string;
  titleKr: string;
  titleEs: string;
  subtitleEs: string;
  badgeEs: string;
  level: CefrLevel;
  accent: "blue" | "orange" | "coral";
  particleIds: string[];
  spanishChallengeEs: string; // 스페인어 화자가 왜 이 모듈에서 막히는가
  keyTakeawaysEs: string[];
  /** 언어학 분류가 모듈 내에 어떻게 분포하는지 학습자용 배지 요약 */
  categoriesIncluded: LinguisticCategory[];
}

/* --------------------------------------------------------------------------
   6. 최소 대립쌍(ContrastPair) & 스페인어 L1 간섭 함정(SpanishTrapEntry)
   -------------------------------------------------------------------------- */

export interface ContrastSide {
  particleLabel: string;
  kr: string;
  pron: string;
  phoneticChange: boolean;
  es: string;
  nuanceEs: string;
  isUngrammatical?: boolean; // 정문 vs 비문 대립쌍일 때만 true
}

export interface ContrastPair {
  id: string;
  moduleId: ModuleId;
  titleEs: string;
  contrastAxisEs: string; // 예: "Adjetivo (이/가) vs. Verbo transitivo (을/를)"
  left: ContrastSide;
  right: ContrastSide;
  whyItMattersEs: string;
  spanishTriggerEs: string; // 혼동을 유발하는 스페인어 표현 (예: "gustar", "en", "a personal")
}

export interface SpanishTrapEntry {
  id: string;
  rank: number; // 1..20
  moduleId: ModuleId | "ALL";
  spanishTrigger: string; // 예: "tener + objeto directo", "a personal"
  wrongKr: string; // 반드시 '*' 접두사 또는 명백한 비문 표시
  correctKr: string;
  correctPron: string;
  esMeaning: string;
  l1MechanismEs: string;
  tipEs: string;
}

/* --------------------------------------------------------------------------
   7. 인터랙티브 명사+조사 조합 랩 (NounLabEntry)
   -------------------------------------------------------------------------- */

export type NounCodaType = "vowel" | "consonant" | "rieul";

export type NounAnimacy =
  | "animate_plain"
  | "animate_honorific"
  | "inanimate";

export type NounSemanticDomain =
  | "person"
  | "animal"
  | "place"
  | "transport"
  | "object"
  | "food_drink"
  | "time"
  | "language"
  | "pronoun"
  | "abstract";

export interface PrecomputedNounParticleOutput {
  particleId: string;
  combinedKr: string;
  pron: string;
  phoneticChange: boolean;
  phonologicalRules: PhonologicalRuleTag[];
  sampleSentenceKr?: string;
  sampleSentenceEs?: string;
}

export interface IncompatibleParticleWarning {
  particleId: string;
  reasonCode:
    | "animacy_inanimate"
    | "animacy_animate"
    | "honorific_clash"
    | "deictic_time_no_e"
    | "semantic_mismatch";
  warningEs: string;
  suggestedParticleId?: string;
}

export interface NounLabEntry {
  id: string;
  kr: string;
  es: string;
  lastSyllable: string; // 마지막 한글 음절 (예: "길", "집", "교", "흙")
  jongIdx: number; // Unicode jongseong index 0..27
  codaType: NounCodaType; // "vowel" | "consonant" | "rieul"
  isDoubleBatchim: boolean; // 겹받침 여부 (흙, 삶, 값, 여덟 등 — 항상 codaType: "consonant")
  animacy: NounAnimacy;
  domain: NounSemanticDomain;
  isPlaceNoun: boolean;
  isTimeNoun: boolean;
  isDeicticTimeNoE: boolean; // 어제/오늘/내일/모레/지금/언제 → '에' 불가
  isPronoun: boolean;
  suppletiveBeforeGa?: string | null; // 나→내, 저→제, 너→네, 누구→누
  contractionWithUi?: string | null; // 저→제, 나→내, 너→네
  pronBase: string;
  recommendedParticleIds: string[];
  precomputedOutputs?: Record<string, PrecomputedNounParticleOutput>;
  incompatibilities?: IncompatibleParticleWarning[];
}

/* --------------------------------------------------------------------------
   8. 문맥 빈칸 채우기 퀴즈 (ContextQuizQuestion — 단일 정답성 보장)
   -------------------------------------------------------------------------- */

export type QuizDifficulty = "basic" | "intermediate" | "trap";

export interface ContextQuizQuestion {
  id: string;
  moduleId: ModuleId;
  moduleNum: ModuleNumber;
  difficulty: QuizDifficulty;
  targetParticleId: string;
  /** 단일 정답을 강제하는 스페인어 상황/의도 문맥 (Zero Ambiguity 핵심 필드) */
  contextEs: string;
  /** 빈칸 '___'이 정확히 1개 포함된 한국어 문장 */
  sentenceKr: string;
  /** 빈칸이 정답으로 채워진 완성 한국어 문장 */
  completedKr: string;
  /** 완성 문장의 표준 발음 */
  completedPron: string;
  /** 완성 문장의 자연스러운 스페인어 번역 */
  translationEs: string;
  /** 정확히 4개의 고유한 조사 선택지 */
  options: [string, string, string, string];
  /** 정답 인덱스 (0..3) */
  correctIndex: 0 | 1 | 2 | 3;
  /** 정답 해설 (tú 어조, Zero English) */
  correctExplainEs: string;
  /**
   * 3개 오답 선택지 문자열을 키로 하는 맞춤 오답 해설 맵.
   * 예: { "은": "...", "을": "...", "에서": "..." }
   */
  wrongReasonByOption: Record<string, string>;
  /** 연계된 L1 함정 ID 또는 언어학 규칙 태그 */
  relatedTrapId?: string | null;
  phonologicalRules?: PhonologicalRuleTag[];
}

/* --------------------------------------------------------------------------
   9. 글로벌 퀴즈 엔진 호환 덱 (js/quiz-engine.js normalizeDeckData 규격)
   -------------------------------------------------------------------------- */

export type QuizEngineMode = "mixed" | "mc" | "tf" | "match" | "flashcard";

export type ParticulasQuizDeckPos =
  | "particula"
  | "combinacion"
  | "contraste"
  | "expresion";

export interface QuizEngineRegistryEntry {
  id: string; // 예: "particulas"
  title: string;
  subtitle: string;
  badge: string;
  accent: string;
  dataUrl: string;
  fallbackScript: string;
  fallbackGlobal: string;
  moduleLabel: string; // 예: "Módulo"
  wordCount: number;
  moduleCount: number;
  status: "active" | "hidden" | "coming_soon";
  supportedModes: QuizEngineMode[];
}

export interface QuizEngineDeckModule {
  id: ModuleNumber;
  slug: string;
  name: string;
  count: number;
}

export interface QuizEngineDeckItem {
  id: string; // 전역 고유 ID (예: "P00001")
  num: number; // 1부터 순번
  moduleId: ModuleNumber; // normalizeDeckData가 읽는 숫자 모듈 ID (1..10)
  moduleName: string; // 해당 모듈 스페인어 명칭
  kr: string; // 화면 표시 한국어 (동음이의어 위첨자 포함 가능)
  krClean: string; // 충돌 검사 키 (hasSemanticCollision) — 덱 내 중복 금지!
  homonym: number | null;
  pron: string; // 표준발음법 기준 발음
  phoneticChange: boolean;
  es: string; // 충돌 검사 키(normEs) — 덱 내 중복 금지!
  pos: ParticulasQuizDeckPos;
  posLabel: string; // 예: "Partícula", "Combinación", "Contraste", "Expresión"
  exKr: string; // 완전한 한국어 예문
  exEs: string; // 완전한 스페인어 번역
}

export interface QuizEngineCompatibleDeck {
  meta: {
    version: string;
    deckId: "particulas";
    generatedAt: string;
    totalItems: number;
    totalModules: number;
    phoneticChangeCount: number;
  };
  registryEntry: QuizEngineRegistryEntry;
  modules: QuizEngineDeckModule[];
  items: QuizEngineDeckItem[];
}

/* --------------------------------------------------------------------------
   10. 최상위 데이터베이스 루트 인터페이스 (ParticulasDatabase)
   -------------------------------------------------------------------------- */

export interface ParticulasDatabaseMeta {
  version: string;
  series: "particulas-a1-a2";
  language: "es";
  generatedAt: string;
  specVersion: string;
  counts: {
    modules: number;
    particles: number;
    stackingRules: number;
    contrastPairs: number;
    spanishTraps: number;
    nounLabEntries: number;
    contextQuizQuestions: number;
    quizDeckItems: number;
  };
}

export interface ParticulasDatabase {
  meta: ParticulasDatabaseMeta;
  modules: ParticleModule[];
  particles: ParticleEntry[];
  stackingRules: StackingRule[];
  contrastPairs: ContrastPair[];
  spanishTraps: SpanishTrapEntry[];
  nounLab: NounLabEntry[];
  contextQuiz: ContextQuizQuestion[];
  quizDeck: QuizEngineCompatibleDeck;
}
