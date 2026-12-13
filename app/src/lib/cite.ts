/** Same grammar as pipeline/cite.py (doc 14, D-14). Keep the two in step. */
export const CITE_RE = /\[(md|pdf|tbl|db):([a-z0-9.-]{2,40})#([^\]\s]+)\]/g;

const LOC: Record<string, RegExp> = {
  md: /^[a-z0-9-]+$/,
  pdf: /^p[1-9][0-9]*$/,
  tbl: /^k=[A-Za-z0-9_.:-]+$/,
  db: /^k=[A-Za-z0-9_.:-]+$/,
};

export type ParsedCite = { type: string; doc: string; loc: string };

export function parseCite(c: string): ParsedCite | null {
  const m = /^\[(md|pdf|tbl|db):([a-z0-9.-]{2,40})#([^\]\s]+)\]$/.exec(c);
  return m && LOC[m[1]].test(m[3]) ? { type: m[1], doc: m[2], loc: m[3] } : null;
}

// Same rule as pipeline/cite.py key_loc: fold Vietnamese letters to ASCII first, then anything outside the grammar becomes "_".
export const keyLoc = (k: string) => "k=" + String(k).replace(/đ/g, "d").replace(/Đ/g, "D").normalize("NFKD").replace(/[^\x00-\x7F]/g, "").replace(/[^A-Za-z0-9_.:-]/g, "_");

export function slugify(s: string): string {
  const t = s.normalize("NFKD").replace(/[^\x00-\x7F]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return t || "section";
}
