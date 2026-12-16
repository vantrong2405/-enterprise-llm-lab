export type DocType = "md" | "pdf" | "tbl" | "db";

export type SourceInfo = { id: string; type: DocType; title: string; file: string; origin: string };

/** One citation in an answer, already checked against the chunk store by the server (D-05). */
export type CiteInfo = {
  n: number; // 1-based, in order of first appearance
  cite: string; // "[pdf:hb-pto#p4]"
  ok: boolean; // the chunk store has this exact citation
  doc: string;
  type: string;
  loc: string;
  title: string;
  excerpt: string; // original chunk text, empty when !ok
  hl: string[]; // phrases shared by answer and chunk, for highlighting
  supported: boolean; // every number in the nearby claim appears in the cited chunk or adjacent citation group
};

export type ChatPart = { t: "text"; text: string } | { t: "cite"; n: number };

/** What the app did to make one answer: the facts for the expandable "how this answer was made" panel. All measured, nothing invented;
 * the model itself has no separate reasoning step, it writes the answer and its source in one go. */
export type Trace = {
  promptTokens: number | null; answerTokens: number | null; words: number;
  modelMs: number; firstPieceMs: number | null; tokensPerSecond: number | null; checkMs: number; systemChars: number;
};
export type Checked = { cite: string; ok: boolean; supported: boolean };

export type AnswerCalculation = { count: number; unit: number; total: number; period: string; text: string };

export type ChatResult = {
  question: string;
  raw: string;
  parts: ChatPart[];
  cites: CiteInfo[];
  refused: boolean;
  trace?: Trace;
  checked?: Checked[]; // every source the model wrote, with the result of the check (also when the answer was replaced)
  guarded?: boolean; // the cited source is missing or does not support a stated number, so the app replaced the answer (BRL-09)
  calc?: AnswerCalculation; // a total the app computed from a verified per-person amount
  partCalculations?: { part: number; calculation: AnswerCalculation }[];
  ms: number;
  model: string;
};

export type QuickCase = { id: string; question: string; gold: string; qtype: string };

export type ViewerDoc = {
  type: DocType;
  title: string;
  file: string;
  origin: string;
  text?: string; // md
  pages?: string[]; // pdf
  cols?: string[]; // tbl, db
  rows?: string[][];
  key?: string;
};
