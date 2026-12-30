export type StrokeJamoType = "consonant" | "vowel" | "double_final";
export type StrokeJamoLayout = "consonant" | "vertical" | "horizontal" | "mixed" | "double_final";
export type MixedVowelRole = "h" | "v";
export type PositionalVariantKey = "onset_vertical" | "onset_horizontal" | "onset_mixed" | "coda";

export interface StrokeArrow {
  x: number;
  y: number;
  angle: number;
}

export interface StrokeSpec {
  order: number;
  d: string; // ONLY absolute SVG commands: M, L, H, V, Q, C, S, T, A, Z
  start: [number, number];
  end: [number, number];
  badge: [number, number];
  arrow: StrokeArrow; // arrow.x === end[0], arrow.y === end[1]
  partRole?: MixedVowelRole; // required on all strokes of the 7 mixed vowels
}

export interface StrokeJamoEntry {
  char: string;
  type: StrokeJamoType;
  layout: StrokeJamoLayout;
  strokeCount: number;
  strokes: StrokeSpec[];
  mixedComponents?: [string, string]; // [horizontalVowelChar, verticalVowelChar] for the 7 mixed vowels
  variants?: Partial<Record<PositionalVariantKey, StrokeSpec[]>>;
}

export interface HangulStrokesDatabase {
  meta: {
    version: "2.0";
    viewBox: "0 0 100 100";
    count: 51;
    source: "data/hangul-db.json";
  };
  jamo: Record<string, StrokeJamoEntry>;
}
