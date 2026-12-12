/** Deterministic answer checks, ported from pipeline/evaluate.py so the console and the Kaggle eval agree. */
const REFUSAL = /((don't|do not|no) (have )?(any )?information|cannot find|can't find|không có thông tin|không tìm thấy|không quy định)/i;
const NUM = /\d[\d,.]*/g;
const CITE_STRIP = /\[(?:md|pdf|tbl|db):[^\]]+\]/g;

export const refused = (a: string) => REFUSAL.test(a);

export function numbers(text: string): Set<string> {
  return new Set((text.replace(CITE_STRIP, "").match(NUM) ?? []).map((n) => n.replace(/[.,]+$/, "").replace(/,/g, "")));
}

/** In-scope answer is right when it is not a refusal and carries every number of the gold answer. */
export function correct(gold: string, answer: string): boolean {
  const g = numbers(gold);
  if (!g.size || refused(answer)) return false;
  const a = numbers(answer);
  return [...g].every((n) => a.has(n));
}

/** The cited chunk must contain every number the answer states (FR-16, the part needing no judge model). */
export function supported(answer: string, chunkTexts: string[]): boolean {
  if (!chunkTexts.length) return false;
  const joined = chunkTexts.join(" ").replace(/,/g, "");
  return [...numbers(answer)].every((n) => joined.includes(n));
}

/** Numbers and capitalised words that appear in both the answer and the chunk: a hint for highlighting, not proof. */
export function sharedPhrases(answer: string, chunk: string): string[] {
  const plain = answer.replace(CITE_STRIP, "");
  const out = new Set<string>();
  for (const n of numbers(plain)) if (chunk.replace(/,/g, "").includes(n)) out.add(n);
  for (const w of plain.match(/\b[A-Z][A-Za-z-]{4,}\b/g) ?? []) if (chunk.includes(w)) out.add(w);
  return [...out];
}
