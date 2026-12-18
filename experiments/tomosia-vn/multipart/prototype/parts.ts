/* PROTOTYPE, not wired into the app. Topic-dictionary question splitter and "vague topic" check (see ../../../../docs/tomosia-v2-v3-evaluation.html).
 * Measured on the 365 single-fact exam questions of TOMOSIA: 29 (8%) were split wrongly, 58 (16%) flagged vague, and the run-on examples
 * ("ăn trưa intern bảo hiểm sức khỏe làm từ xa mấy ngày") were not split. Not safe to ship; kept to continue from. */
/** Splitting a question that asks about several things, and asking back when a topic is too vague.
 *  Rules, not a model: a 0.6B model cannot split reliably. The dictionary of topics comes from the questions the model was TRAINED on
 *  (qa.jsonl, split "train"), so it knows exactly the subjects the model knows. Punctuation is not needed: a question typed in one go is
 *  cut where a different topic starts. */
import type { QaRow } from "./store";

const plainChar = (c: string) => (c === "đ" || c === "Đ" ? "d" : c.normalize("NFD").replace(/[̀-ͯ]/g, ""));
/** Lower case, no accents, same length as the original (each character maps to one), so positions line up with the text the user typed. */
export const plain = (s: string) => [...s.toLowerCase()].map((c) => plainChar(c)[0] ?? c).join("");

const FILL = new Set(("va voi cung con thi gi do la toi muon biet cho minh hoi em anh chi nhe a oi vay the neu co the ban cua cac nhung hay hoac nua").split(" "));
const NOISE = new Set("là bao nhiêu mấy không được nào khi ai ở đâu thế có của và với cho một mỗi các những này đó thì mà để sẽ đã đang bị từ đến trong ngoài trên dưới như gì tối đa phải cần bao lâu thế nào".split(" "));
const QW = /(bao nhieu|may (?:ngay|lan|gio|thang|nam|nguoi)|bao lau|khi nao|o dau|the nao|co (?:duoc )?khong|\bai\b|\bgi\b|\bnao\b)/;

type Info = { facts: Set<string>; n: number };
export type Dict = { phrases: Map<string, Info>; maxWords: number; label: Map<string, string>; qword: Map<string, string> };

const words = (s: string) => plain(s).replace(/[^a-z0-9]+/g, " ").trim().split(" ").filter(Boolean);
const rawWords = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim().split(" ").filter(Boolean);

export function buildDict(qa: QaRow[]): Dict {
  const phrases = new Map<string, Info>(), label = new Map<string, string>(), qwc = new Map<string, Map<string, number>>();
  for (const r of qa) {
    if (r.split !== "train" || !r.fact_id || r.qtype === "oos" || r.qtype === "chat") continue;
    if (!label.has(r.fact_id)) label.set(r.fact_id, r.question);
    const rw = rawWords(r.question), w = rw.map((x) => plain(x)), seen = new Set<string>();
    const q = plain(r.question).match(QW)?.[0];
    if (q) { const m = qwc.get(r.fact_id) ?? new Map(); m.set(q, (m.get(q) ?? 0) + 1); qwc.set(r.fact_id, m); }
    for (let n = 1; n <= 3; n++) for (let i = 0; i + n <= w.length; i++) {
      const g = w.slice(i, i + n), gr = rw.slice(i, i + n);
      if (gr.some((x) => NOISE.has(x)) || gr.every((x) => FILL.has(plain(x))) || g.join("").length < 4) continue;
      const k = g.join(" "); if (seen.has(k)) continue; seen.add(k);
      const e = phrases.get(k) ?? { facts: new Set<string>(), n: 0 }; e.facts.add(r.fact_id); e.n++; phrases.set(k, e);
    }
  }
  for (const [k, e] of phrases) if (e.facts.size > 6 || e.n < (k.includes(" ") ? 3 : 2)) phrases.delete(k); // too common (says nothing about the topic) or seen once
  const qword = new Map<string, string>();
  for (const [f, m] of qwc) qword.set(f, [...m.entries()].sort((a, b) => b[1] - a[1])[0][0]);
  return { phrases, maxWords: 3, label, qword };
}

type Match = { from: number; to: number; facts: Set<string> }; // word indices
export type Part = { question: string; facts: string[] };
export type Split = { parts: Part[]; ask?: { topic: string; options: string[] } };

/** Facts the phrases of one span agree on (most votes). */
function topFacts(ms: Match[]): string[] {
  const v = new Map<string, number>();
  for (const m of ms) for (const f of m.facts) v.set(f, (v.get(f) ?? 0) + 1);
  const best = Math.max(...v.values());
  return [...v].filter(([, c]) => c === best).map(([f]) => f);
}

const trim = (ws: string[]) => {
  let a = 0, b = ws.length;
  while (a < b && FILL.has(plain(ws[a]))) a++;
  while (b > a && FILL.has(plain(ws[b - 1]))) b--;
  // "gì gì đó", "nhé": the user's filler at the end
  return ws.slice(a, b);
};

export function splitQuestion(question: string, dict: Dict, maxParts = 4): Split {
  const raw = question.trim().replace(/[?!.,;:]+/g, " ").replace(/\s+/g, " ");
  const ws = raw.split(" "), pw = ws.map((w) => plain(w).replace(/[^a-z0-9]/g, ""));
  const single: Split = { parts: [{ question: question.trim(), facts: [] }] };
  // 1. specific phrases only, longest first, left to right
  const ms: Match[] = [];
  for (let i = 0; i < pw.length;) {
    let hit: Match | null = null;
    for (let n = Math.min(dict.maxWords, pw.length - i); n >= 1 && !hit; n--) {
      const e = dict.phrases.get(pw.slice(i, i + n).join(" "));
      if (e && e.facts.size <= 3) hit = { from: i, to: i + n, facts: e.facts };
    }
    if (hit) { ms.push(hit); i = hit.to; } else i++;
  }
  if (ms.length < 2) return single;
  // 2. cover the matched words with as few facts as possible. One fact that covers most of them means ONE topic.
  const total = ms.reduce((n, m) => n + (m.to - m.from), 0);
  let left = ms.slice(); const clusters: { fact: string; ms: Match[] }[] = [];
  while (left.length) {
    const score = new Map<string, number>();
    for (const m of left) for (const f of m.facts) score.set(f, (score.get(f) ?? 0) + (m.to - m.from));
    const [fact] = [...score].sort((a, b) => b[1] - a[1])[0];
    const mine = left.filter((m) => m.facts.has(fact));
    clusters.push({ fact, ms: mine }); left = left.filter((m) => !m.facts.has(fact));
  }
  const words0 = clusters[0].ms.reduce((n, m) => n + (m.to - m.from), 0);
  if (clusters.length < 2 || words0 / total >= 0.6) return single;
  // clusters must not interleave (A B A is not a clean cut)
  clusters.sort((a, b) => a.ms[0].from - b.ms[0].from);
  for (let i = 0; i + 1 < clusters.length; i++) if (clusters[i].ms[clusters[i].ms.length - 1].to > clusters[i + 1].ms[0].from) return single;
  if (clusters.length > maxParts) return { parts: single.parts, ask: { topic: "", options: clusters.slice(0, 4).map((c) => dict.label.get(c.fact) ?? "") } };
  const parts: Part[] = clusters.map((c, i) => {
    const from = c.ms[0].from, to = i + 1 < clusters.length ? clusters[i + 1].ms[0].from : ws.length;
    const seg = trim(ws.slice(from, to)).join(" ");
    const has = QW.test(plain(seg)) || /\bkhong$/.test(plain(seg));
    const qw = dict.qword.get(c.fact) ?? "bao nhieu";
    const tail = has ? "" : qw === "bao nhieu" ? " là bao nhiêu" : qw.startsWith("co") ? " có không" : qw.startsWith("may") ? " là mấy " + qw.split(" ")[1] : " là gì";
    return { question: `${seg[0].toUpperCase()}${seg.slice(1)}${tail}?`, facts: [c.fact] };
  });
  return { parts };
}

/** A topic is vague when its words fit many different facts and nothing in the question narrows it down. */
export function vague(part: Part, dict: Dict, minFacts = 4): string[] | null {
  const ws = words(part.question), v = new Map<string, number>();
  for (let n = Math.min(3, ws.length); n >= 1; n--) for (let i = 0; i + n <= ws.length; i++) {
    const e = dict.phrases.get(ws.slice(i, i + n).join(" "));
    if (e) for (const f of e.facts) v.set(f, (v.get(f) ?? 0) + 1);
  }
  if (!v.size) return null;
  const best = Math.max(...v.values()), top = [...v].filter(([, c]) => c === best).map(([f]) => f);
  return top.length >= minFacts ? top.slice(0, 4).map((f) => dict.label.get(f) ?? f) : null;
}
