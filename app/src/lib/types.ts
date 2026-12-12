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
  supported: boolean; // every number in the answer appears in the cited chunk
};

export type ChatPart = { t: "text"; text: string } | { t: "cite"; n: number };

export type ChatResult = {
  question: string;
  raw: string;
  parts: ChatPart[];
  cites: CiteInfo[];
  refused: boolean;
  guarded?: boolean; // the model cited a source that does not exist, so the app replaced the answer (BRL-09)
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
