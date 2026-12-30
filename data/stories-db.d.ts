/* ==========================================================================
   data/stories-db.d.ts — Vamos Coreano 한·서 1:1 스토리 통합 계약서 (v1.0)
   - 단일 원천(SSOT)으로 웹 인터랙티브 / AI TTS 한서한서 오디오·SRT / 병렬 PDF 출력
   - 1:1 문장 원자화 (Turn -> Sentences[]) + 9,000어휘/조사 DB 직접 참조
   - 로컬 file:// 폴백 전역 객체(window.VC_STORIES_*) 타입 포함
   ========================================================================== */

export type StoryLevel = "intro" | "topik12" | "topik34" | "topik56";
export type SubLevel = 1 | 2 | 3; // 통합 레벨 내 난이도 점진(초반/중반/후반)

export type CharacterId =
  | "mateo"
  | "valentina"
  | "santiago"
  | "sofia"
  | "carlos"
  | "elena"
  | "antonio"
  | "maria"
  | "hyunho"; // 나레이터

export type SpeechRegister =
  | "haeyo"          // 해요체 (비격식 높임)
  | "hapsho"         // 합쇼체 (격식 높임: -습니다/ㅂ니다)
  | "banmal"         // 반말 (해체: -아/어)
  | "haera_narrator";// 나레이터 문어 지문(-는다/다)

export type StoryGenre =
  | "daily_slice"    // 일상·카페·식당·택시 해프닝
  | "comedy_twist"   // 오해·반전 코미디
  | "culture_bridge" // 한국 생활·화용·세대 차이
  | "work_career"    // 직장·협상·전문가 에피소드
  | "podcast_talk"   // 현호 진행 대담/인터뷰 (주로 3·4급, 5·6급)
  | "debate_issue";  // 사회·윤리·환경 토론 (주로 5·6급)

export type TtsEmotion =
  | "neutral"
  | "warm"
  | "cheerful"
  | "curious"
  | "surprised"
  | "flustered"
  | "dry_witty"
  | "rushed"
  | "empathetic"
  | "serious"
  | "proud"
  | "whisper_aside";

export type VocabDbSource =
  | "topik1"         // data/topik1-vocab.json (V00001..V01500)
  | "topik34"        // data/topik34-vocab.json (M00001..M03000)
  | "topik56"        // content/topik56/output/topik_adv_4500.json (TOPIK_ADV_0001..)
  | "particulas"     // data/particulas-db.json
  | "custom";        // 고유명사·외래어·관용구 등 DB 외 표현

export type PosSlug =
  | "sustantivo"
  | "verbo"
  | "adjetivo"
  | "adverbio"
  | "numeral"
  | "particula"
  | "pronombre"
  | "determinante"
  | "interjeccion"
  | "expresion";

/* ---------- 1. 캐릭터 바이블 ---------- */

export interface CharacterProfile {
  id: CharacterId;
  isNarrator: boolean;
  nameEs: string;
  nameKo: string;
  gender: "M" | "F";
  age: number | null;
  countryEs: string;
  countryKo: string;
  occupationEs: string;
  occupationKo: string;
  personalityKo: string;
  personalityEs: string;
  signatureProps: string[];       // 예: ["헤드폰", "인디음악"]
  voiceProfile: {
    provider: "elevenlabs" | "google" | "openai" | "human" | "tbd";
    voiceIdKo: string;            // TTS 한국어 보이스 ID 슬롯
    voiceIdEs: string;            // TTS 스페인어 보이스 ID 슬롯
    baseStability?: number;       // 0.0..1.0
    basePitchHint: string;        // 예: "bright_child_male", "warm_senior_female"
    speakingStyleHint: string;    // 녹음/TTS 디렉팅 메모
  };
}

export interface CharacterBibleFile {
  schemaVersion: "1.0";
  generatedAt: string;
  defaultProvider: "tbd";
  castCount: number;
  narratorId: "hyunho";
  characters: CharacterProfile[];
  speechMatrixNotesEs: string[];
}

/* ---------- 2. 1:1 문장 원자 (핵심 단위) ---------- */

export interface PronAnnotation {
  /** 본문 ko에 실제로 등장하는 표기 어절 (정확한 부분 문자열 일치 필수) */
  surface: string;
  /** 국립국어원 표준발음법 기준 한글 발음 (대괄호 제외, 렌더러가 [...] 부착) */
  pron: string;
  /** 선택: 음운 변동 규칙 태그 (예: "연음", "경음화", "비음화", "격음화", "구개음화") */
  ruleKo?: string;
}

export interface SentenceAudioSpec {
  /** 감정/연기 톤 태그 (TTS 프롬프트 & 사람 녹음 지시 겸용) */
  emotion: TtsEmotion;
  /** 한국어 TTS 기본 배속 (예: intro 0.80, topik12 0.88, topik34 0.95, topik56 1.0) */
  ttsSpeedKo: number;
  /** 스페인어 TTS 기본 배속 (기본 1.0) */
  ttsSpeedEs: number;
  /** 한서한서 섀도잉 시 한국어 문장 직후 무음(ms) */
  pauseAfterKoMs: number;
  /** 스페인어 문장 직후 다음 문장 전 무음(ms) */
  pauseAfterEsMs: number;
  /** TTS 렌더링/녹음 완료 후 채워지는 오디오 상대 경로 (없으면 null) */
  koFile: string | null;
  esFile: string | null;
  /** 실제 생성된 오디오 길이(ms) — .srt 자막 타임라인 자동 계산용 */
  durationKoMs: number | null;
  durationEsMs: number | null;
  /** 선택: 장면 효과음 큐 (예: "cafe_door_bell", "taxi_horn", "dog_bark") */
  sfxBefore?: string | null;
}

export interface StorySentence {
  /** 전역 유일 문장 ID: "{episodeId}_T{02d}_S{02d}" (오디오·SRT·미래 퀴즈 앵커 키) */
  sid: string;
  /** 순수 한국어 1문장 (로마자 0%, 표준 맞춤법) */
  ko: string;
  /** ko와 엄격히 1:1 매칭되는 범스페인어 자연역 1문장 (RAE 정자법) */
  es: string;
  /** 음운 변동이 발생하는 어절만 기록 (변동 없으면 빈 배열 []) */
  pron: PronAnnotation[];
  /** 이 문장에 사용된 한국어 화계 (Gate 1 화계 일관성 검증용) */
  register: SpeechRegister;
  /** 선택: 스페인어 화자용 L1 함정·문화·화용론 1줄 해설 */
  noteEs?: string | null;
  /** AI TTS / 녹음 / .srt 생성용 오디오 스펙 */
  audio: SentenceAudioSpec;
}

/* ---------- 3. 대화 턴 (발화자 묶음) ---------- */

export interface StoryTurn {
  /** 1부터 시작하는 순차 턴 번호 */
  turn: number;
  /** 발화자 (캐릭터 8인 또는 나레이터 hyunho) */
  speaker: CharacterId;
  /** 청자(들) — 나레이터 지문이면 [] */
  addressedTo: CharacterId[];
  /** 나레이터 지문 여부 (speaker === "hyunho" && kind === "narration") */
  kind: "dialogue" | "narration";
  /** 선택: 씬 전환 표식 (예: "10분 뒤, 카를로스의 식당") */
  sceneBreakEs?: string | null;
  sceneBreakKo?: string | null;
  /** 1:1 한·서 문장 배열 (최소 1문장, 레벨 상한 준수) */
  sentences: StorySentence[];
}

/* ---------- 4. 하단 핵심 단어장 (1C 확정) ---------- */

export interface StoryGlossaryItem {
  /** 기존 9,000어휘 / 조사 DB 직접 참조 */
  vocabRef: {
    db: VocabDbSource;
    id: string | null; // 예: "V00127", "M00064", "TOPIK_ADV_0012", "custom"이면 null
  };
  /** 에피소드 본문에 실제로 나타난 표기형 (예: "드셨어요") */
  surfaceInStory: string;
  /** 사전 표제어/원형 (예: "드시다") */
  lemma: string;
  /** 표준발음 (음운 변동 시만, 없으면 null) */
  pron: string | null;
  /** 품사 (topik1-vocab.json posTypes와 통일) */
  pos: PosSlug;
  /** 이 에피소드 문맥에 맞는 스페인어 뜻 */
  meaningEs: string;
  /** 선택: 스페인어 화자용 짧은 용법/주의 메모 */
  usageNoteEs?: string | null;
  /** 처음 등장한 문장 ID (웹/PDF 역참조용) */
  firstSid: string;
}

/* ---------- 5. 에피소드 루트 ---------- */

export interface StoryEpisode {
  /** 예: "S01_INTRO_001", "S01_T12_001", "S01_T34_001", "S01_T56_001" */
  id: string;
  schemaVersion: "1.0";
  season: number;
  orderInLevel: number;
  level: StoryLevel;
  subLevel: SubLevel;
  genre: StoryGenre;

  titleKo: string;
  titleEs: string;
  /** 에피소드 1줄 소개 (웹 카드·팟캐스트 설명란·PDF 헤더 공용) */
  synopsisEs: string;
  /** 장소·배경 (예: "산티아고가 일하는 동네 카페") */
  settingKo: string;
  settingEs: string;

  /** 등장 캐릭터 목록 (나레이터 제외) */
  cast: Exclude<CharacterId, "hyunho">[];
  /** 이 에피소드의 지배 화계 요약 (UI 배지용) */
  registerProfile: ("haeyo" | "hapsho" | "banmal")[];

  /** 커리큘럼 타깃 태그 (기존 DB 연동 + 필터링용) */
  learningFocus: {
    topicTag: string;               // 예: "cafe-y-bebidas", "etica-animal"
    targetGrammar: string[];        // 예: ["주세요", "이/가 아니에요", "고유어 수량(한 잔)"]
    targetParticleIds: string[];    // data/particulas-db.json 연동 ID (없으면 [])
    culturalPointEs: string | null; // 한국 문화·화용 팁 1줄
    twistSummaryKo: string;         // 내부 기획용 반전 요약 (UI 비노출)
  };

  /** 본문 대화·나레이션 턴 목록 */
  turns: StoryTurn[];

  /** 에피소드 하단 핵심 단어장 (1C 확정) */
  glossary: StoryGlossaryItem[];

  /** 자동 계산 통계 (Gate 1 스크립트가 덮어쓰기 검증) */
  metrics: {
    turnCount: number;
    sentenceCount: number;
    avgKoreanWordsPerSentence: number;
    estimatedAudioSec: {
      koOnly: number;               // 한국어만 연속 재생 시간(초)
      bilingualPair: number;        // 한-서-한-서 1:1 재생 시간(초)
    };
    vocabCoverage: {
      topik1Ratio: number;          // 0..1
      topik34Ratio: number;         // 0..1
      topik56Ratio: number;         // 0..1
      oovRatio: number;             // 0..1 (레벨 상한 초과 비율)
    };
  };

  /** 추후 3C 퀴즈/워크북 확장을 위한 예약 슬롯 (현재 null 유지) */
  extensions: {
    quizPackRef: string | null;     // 추후 별도 quiz JSON 연결 또는 sid 기반 앵커 삽입
    pdfCoverHint?: string | null;
  };
}

/* ---------- 6. 기획·로드맵·어휘 장부 & 런타임 번들 ---------- */

export interface StoryRoadmapEntry {
  id: string;
  season: number;
  orderInLevel: number;
  level: StoryLevel;
  subLevel: SubLevel;
  genre: StoryGenre;
  titleKoDraft: string;
  titleEsDraft: string;
  settingKo: string;
  settingEs: string;
  cast: Exclude<CharacterId, "hyunho">[];
  includeNarrator: boolean;
  registerProfile: ("haeyo" | "hapsho" | "banmal")[];
  topicTag: string;
  targetGrammar: string[];
  targetParticleIds: string[];
  assignedVocabIds: string[];
  twistSummaryKo: string;
  status: "planned" | "authored" | "validated";
}

export interface StoryRoadmapFile {
  schemaVersion: "1.0";
  season: number;
  generatedAt: string;
  levels: Record<
    StoryLevel,
    {
      targetEpisodeCount: number;
      plannedCount: number;
      episodes: StoryRoadmapEntry[];
    }
  >;
}

export interface UsedVocabEpisodeRecord {
  level: StoryLevel;
  subLevel: SubLevel;
  glossaryVocabIds: string[];
  detectedTopik1Ids: string[];
  detectedParticleIds: string[];
  oovTokens: string[];
}

export interface UsedVocabFile {
  schemaVersion: "1.0";
  updatedAt: string;
  totals: {
    topik1Total: number;
    topik1Day1_12Total: number;
    topik34Total: number;
    topik56Total: number;
    particulasTotal: number;
  };
  coverage: {
    topik1UsedIds: string[];
    topik1Day1_12UsedIds: string[];
    topik1Day13_60UsedIds: string[];
    topik34UsedIds: string[];
    topik56UsedIds: string[];
    particulasUsedIds: string[];
  };
  counts: {
    topik1Used: number;
    topik1Day1_12Used: number;
    topik34Used: number;
    topik56Used: number;
    particulasUsed: number;
    episodesProcessed: number;
  };
  byEpisode: Record<string, UsedVocabEpisodeRecord>;
}

export interface StoriesManifestItem {
  id: string;
  season: number;
  orderInLevel: number;
  level: StoryLevel;
  subLevel: SubLevel;
  genre: StoryGenre;
  titleKo: string;
  titleEs: string;
  synopsisEs: string;
  settingKo: string;
  settingEs: string;
  cast: Exclude<CharacterId, "hyunho">[];
  registerProfile: ("haeyo" | "hapsho" | "banmal")[];
  topicTag: string;
  targetGrammar: string[];
  targetParticleIds: string[];
  turnCount: number;
  sentenceCount: number;
  estimatedAudioSec: {
    koOnly: number;
    bilingualPair: number;
  };
  glossaryCount: number;
}

export interface StoriesManifestFile {
  schemaVersion: "1.0";
  generatedAt: string;
  levels: Record<
    StoryLevel,
    {
      episodeCount: number;
      bundleJson: string;
      bundleJs: string;
      fallbackGlobal: string;
      status: "ready" | "planned";
    }
  >;
  episodes: StoriesManifestItem[];
}

export interface StoriesLevelBundle {
  schemaVersion: "1.0";
  level: StoryLevel;
  season: number;
  generatedAt: string;
  episodeCount: number;
  episodes: StoryEpisode[];
}

declare global {
  interface Window {
    VC_STORIES_INTRO?: StoriesLevelBundle;
    VC_STORIES_TOPIK12?: StoriesLevelBundle;
    VC_STORIES_TOPIK34?: StoriesLevelBundle;
    VC_STORIES_TOPIK56?: StoriesLevelBundle;
  }
}
