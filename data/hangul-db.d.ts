/* ==========================================================================
   data/hangul-db.d.ts — Vamos Coreano Hangul 3-Part Series Strict Schema
   - 다축 언어학 메타데이터(음성학·음운론)와 UI 표시용 그룹(ui_group) 완전 분리
   - 5대 언어학 무결성 규칙을 TypeScript 타입 시스템 수준에서 강제
   ========================================================================== */

export type MajorClass = "obstruent" | "sonorant";
export type LaryngealType = "lenis" | "fortis" | "aspirated" | "none";
export type PhonologicalFeature =
  | "spread_glottis"
  | "constricted_glottis"
  | "continuant"
  | "nasal"
  | "liquid";

export type OnsetPlace =
  | "bilabial"
  | "alveolar"
  | "alveolo_palatal"
  | "velar"
  | "glottal";
export type OnsetManner =
  | "stop"
  | "affricate"
  | "fricative"
  | "nasal"
  | "liquid";

export type CodaPlace = "bilabial" | "alveolar" | "velar";
export type CodaManner = "stop" | "nasal" | "liquid";
export type NeutralizedCoda = "ㄱ" | "ㄴ" | "ㄷ" | "ㄹ" | "ㅁ" | "ㅂ" | "ㅇ";

export type ContrastSeriesId =
  | "bilabial_stop"
  | "alveolar_stop"
  | "velar_stop"
  | "alveolo_palatal_affricate"
  | "alveolar_fricative";

export type ConsonantUiGroup = "basic" | "tense" | "aspirated";
export type VowelLayout = "vertical" | "horizontal" | "mixed";

export interface WordSample {
  kr: string;
  es: string;
}

export interface InitialVsMedialNote {
  initial: string;
  betweenVowels: string;
}

export interface ConsonantOnset {
  place: OnsetPlace | null;
  manner: OnsetManner | null;
  ipa: string | null;
  is_silent?: boolean; // 초성 ㅇ만 true
}

export interface ConsonantCodaAllowed {
  allowed: true;
  place: CodaPlace;
  manner: CodaManner;
  ipa: "k̚" | "t̚" | "p̚" | "n" | "m" | "ŋ" | "l";
  neutralized_to: NeutralizedCoda;
}

export interface ConsonantCodaDisallowed {
  allowed: false;
  place: null;
  manner: null;
  ipa: null;
  neutralized_to: null;
}

export type ConsonantCoda = ConsonantCodaAllowed | ConsonantCodaDisallowed;

export interface ContrastSeriesLink {
  series_id: ContrastSeriesId | null;
  members: string[];
}

export interface KoreanConsonant {
  char: string;
  part: 1 | 2;
  choIdx: number; // Unicode choseong index 0..18
  jongIdx: number | null; // Unicode jongseong index 1..27 (ㄸ, ㅃ, ㅉ는 null)

  // --- 다축 언어학(음성학·음운론) 메타데이터 ---
  major_class: MajorClass;
  laryngeal: LaryngealType;
  features: PhonologicalFeature[];
  onset: ConsonantOnset;
  coda: ConsonantCoda;
  contrast_series: ContrastSeriesLink;

  // --- 순수 화면 표시·분류용 (언어학 로직에 절대 사용 금지) ---
  ui_group: ConsonantUiGroup;

  // --- 학습용 스페인어 설명·필순 메타데이터 ---
  nameKr: string;
  air: 0 | 1 | 2 | null; // 장애음만(0: 없음/경음, 1: 약함/평음, 2: 강함/격음·ㅎ), 공명음(ㄴ·ㄹ·ㅁ·ㅇ)은 null
  tension: 1 | 2 | 3 | null; // 장애음만(1: 이완/평음·ㅎ, 2: 중간/격음, 3: 긴장/경음), 공명음(ㄴ·ㄹ·ㅁ·ㅇ)은 null
  strokes: number;
  strokeGuideEs: string;
  esApprox: string;
  esHint: string;
  tipEs: string;
  initialVsMedial: InitialVsMedialNote | null;
  confusableWith: string[];
  trapEs: string | null;
  sample: WordSample;
}

export interface KoreanVowel {
  char: string;
  part: 1 | 2;
  jungIdx: number; // Unicode jungseong index 0..20
  layout: VowelLayout;
  formula: [string, string] | null;
  ipa: string;
  strokes: number;
  strokeGuideEs: string;
  esApprox: string;
  esHint: string;
  tipEs: string;
  confusableWith: string[];
  trapEs: string | null;
  sample: WordSample;
}

export interface MinimalPairItem {
  char: string;
  kr: string;
  es: string;
}

export interface ConsonantFamily {
  series_id: ContrastSeriesId;
  place: Exclude<OnsetPlace, "glottal">;
  manner: "stop" | "affricate" | "fricative";
  labelEs: string;
  members: string[];
  contrastTipEs: string;
  minimalPairs: MinimalPairItem[];
}

export interface BatchimExample {
  kr: string;
  pron: string;
  es: string;
}

export interface BatchimRepresentativeGroup {
  rep: NeutralizedCoda;
  place: CodaPlace;
  manner: CodaManner;
  ipa: "k̚" | "t̚" | "p̚" | "n" | "m" | "ŋ" | "l";
  chars: string[];
  jongIndices: number[];
  esApprox: string;
  esHint: string;
  tipEs: string;
  examples: BatchimExample[];
}

export interface DoubleBatchimEntry {
  char: string;
  jongIdx: number; // Unicode jongseong index 3,5,6,9..15,18
  parts: [string, string];
  soundSide: "left" | "right";
  rep: NeutralizedCoda;
  top5: boolean;
  noteEs: string;
  sample: BatchimExample;
}

export interface PracticeWordCV {
  kr: string;
  es: string;
  readingHint: string;
}

export interface PracticeWordBatchim {
  kr: string;
  pron: string;
  rep: NeutralizedCoda;
  batchimType: "single" | "double";
  es: string;
}

export interface MiniCheckQuestion {
  promptEs: string;
  promptKr: string;
  answer: string;
  options: string[];
  explainEs: string;
}

export interface HangulDatabase {
  meta: {
    version: string;
    series: "hangul-3-parts";
    language: "es";
    counts: {
      consonantsPart1: number;
      consonantsPart2: number;
      vowelsBasic: number;
      vowelsCompound: number;
      batchimRepresentative: number;
      batchimDouble: number;
      practiceWords: number;
    };
  };
  consonants: KoreanConsonant[];
  vowels: KoreanVowel[];
  consonantFamilies: ConsonantFamily[];
  batchim: {
    sevenSounds: BatchimRepresentativeGroup[];
    doubleBatchim: DoubleBatchimEntry[];
  };
  practiceWords: {
    part1: PracticeWordCV[];
    part2: PracticeWordCV[];
    part3: PracticeWordBatchim[];
  };
  miniChecks: {
    part1: MiniCheckQuestion[];
    part2: MiniCheckQuestion[];
    part3: MiniCheckQuestion[];
  };
}
