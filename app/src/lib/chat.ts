import { CITE_RE, parseCite } from "./cite";
import { refused, sharedPhrases, supported } from "./judge";
import { calcTotal } from "./quantity";
import type { Store } from "./store";
import type { ChatPart, ChatResult, CiteInfo } from "./types";

type FetchLike = typeof fetch;
export type OllamaOpts = { url: string; model: string; fetchImpl?: FetchLike; timeoutMs?: number };

/** Same text as pipeline/build.py prompt_for(): fixed block, then the question. The model was trained on exactly this, so it is sent raw (no chat template). */
export const promptFor = (question: string, system: string) => `${system}\n\nCâu hỏi: ${question}\nTrả lời:`;

export async function askOllama(question: string, o: OllamaOpts, system = ""): Promise<string> {
  const f = o.fetchImpl ?? fetch;
  const r = await f(`${o.url}/api/generate`, {
    method: "POST",
    body: JSON.stringify({
      model: o.model, prompt: promptFor(question, system), raw: true, stream: false,
      options: { temperature: 0, num_predict: 140, stop: ["\n"] },
    }),
    signal: AbortSignal.timeout(o.timeoutMs ?? 300_000),
  });
  if (!r.ok) throw new Error(`Ollama ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return ((await r.json()) as { response: string }).response.trim();
}

export const GUARD = "Tôi chưa tìm thấy căn cứ trong tài liệu của công ty cho câu hỏi này.";

/** Streaming variant of askOllama: Ollama sends the answer in small pieces (one JSON object per line); every piece goes to onToken
 * as soon as it arrives, so the user sees the text appear instead of waiting for the whole answer. Returns the full text. */
export type OllamaStats = { promptTokens?: number; answerTokens?: number; evalNs?: number; firstPieceMs?: number };

export async function streamOllama(question: string, o: OllamaOpts, system: string, onToken: (t: string) => void, signal?: AbortSignal, onStats?: (s: OllamaStats) => void): Promise<string> {
  const f = o.fetchImpl ?? fetch;
  const t0 = Date.now();
  const stats: OllamaStats = {};
  const r = await f(`${o.url}/api/generate`, {
    method: "POST",
    body: JSON.stringify({ model: o.model, prompt: promptFor(question, system), raw: true, stream: true, options: { temperature: 0, num_predict: 140, stop: ["\n"] } }),
    signal: signal ?? AbortSignal.timeout(o.timeoutMs ?? 300_000),
  });
  if (!r.ok || !r.body) throw new Error(`Ollama ${r.status}: ${(await r.text()).slice(0, 200)}`);
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let buf = "", text = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    for (let i = buf.indexOf("\n"); i >= 0; i = buf.indexOf("\n")) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      const j = line ? (JSON.parse(line) as { response?: string; prompt_eval_count?: number; eval_count?: number; eval_duration?: number }) : {};
      if (j.response) { stats.firstPieceMs ??= Date.now() - t0; text += j.response; onToken(j.response); }
      if (j.eval_count !== undefined) { stats.promptTokens = j.prompt_eval_count; stats.answerTokens = j.eval_count; stats.evalNs = j.eval_duration; }
    }
  }
  onStats?.(stats);
  return text.trim();
}

/** Splits the model text into text and citation parts and checks every citation against the chunk store. */
export function buildResult(question: string, raw: string, store: Store, model: string, ms: number): ChatResult {
  const parts: ChatPart[] = [];
  const order: string[] = [];
  const claim: string[] = []; // text that leads up to each citation: the claim that source is meant to support
  let last = 0;
  for (const m of raw.matchAll(CITE_RE)) {
    if (m.index > last) parts.push({ t: "text", text: raw.slice(last, m.index) });
    let n = order.indexOf(m[0]) + 1;
    if (!n) { n = order.push(m[0]); claim.push(""); }
    claim[n - 1] += " " + raw.slice(last, m.index);
    parts.push({ t: "cite", n });
    last = m.index + m[0].length;
  }
  if (last < raw.length) parts.push({ t: "text", text: raw.slice(last) });
  const cites: CiteInfo[] = order.map((c, i) => {
    const p = parseCite(c) ?? { type: "", doc: "", loc: "" };
    const chunks = store.chunksByCite.get(c) ?? [];
    const text = chunks.map((x) => x.text).join("\n\n");
    return {
      n: i + 1, cite: c, ok: chunks.length > 0, doc: p.doc, type: p.type, loc: p.loc,
      title: store.viewer[p.doc]?.title ?? p.doc, excerpt: text,
      hl: chunks.length ? sharedPhrases(claim[i], text) : [], supported: supported(claim[i], chunks.length ? [text] : []),
    };
  });
  // BRL-09: the app, not the model, refuses. A citation that is not in the passage store means the answer has no real source.
  const checked = cites.map((c) => ({ cite: c.cite, ok: c.ok, supported: c.supported }));
  if (cites.some((c) => !c.ok)) return { question, raw, parts: [{ t: "text", text: GUARD }], cites: [], refused: true, guarded: true, ms, model, checked };
  const plain = raw.replace(CITE_RE, "");
  const verified = cites.length > 0 && cites.every((c) => c.ok && c.supported);
  const calc = verified ? calcTotal(question, plain, cites.map((c) => c.excerpt).join("\n")) ?? undefined : undefined;
  return { question, raw, parts, cites, refused: refused(raw), ms, model, checked, ...(calc ? { calc } : {}) };
}

export async function chat(question: string, store: Store, o: OllamaOpts): Promise<ChatResult> {
  const t = Date.now();
  const raw = await askOllama(question, o, store.system);
  return buildResult(question, raw, store, o.model, Date.now() - t);
}

/** Same result as chat(), but the answer text is streamed to onToken while it is being written; sources are checked once the text is complete. */
export async function chatStream(question: string, store: Store, o: OllamaOpts, onToken: (t: string) => void, signal?: AbortSignal, onStage?: (stage: "checking") => void): Promise<ChatResult> {
  const t = Date.now();
  let stats: OllamaStats = {};
  const raw = await streamOllama(question, o, store.system, onToken, signal, (s) => { stats = s; });
  const modelMs = Date.now() - t;
  onStage?.("checking");
  const t1 = Date.now();
  const result = buildResult(question, raw, store, o.model, 0);
  const checkMs = Date.now() - t1;
  result.ms = Date.now() - t;
  result.trace = {
    promptTokens: stats.promptTokens ?? null, answerTokens: stats.answerTokens ?? null, words: raw.trim() ? raw.trim().split(/\s+/).length : 0,
    modelMs, firstPieceMs: stats.firstPieceMs ?? null,
    tokensPerSecond: stats.answerTokens && stats.evalNs ? Math.round((stats.answerTokens / (stats.evalNs / 1e9)) * 10) / 10 : null,
    checkMs, systemChars: store.system.length,
  };
  return result;
}

/** Ten fixed cases from the exam split, spread over question kinds so the quick set stays representative. */
export function quickSet(store: Store) {
  const want: [string, number][] = [["direct", 2], ["exception", 1], ["version", 2], ["combined", 1], ["deadline", 1], ["oos", 2], ["chat", 1]];
  const out: { id: string; question: string; gold: string; qtype: string }[] = [];
  for (const [type, k] of want) {
    const pool = store.qa.filter((q) => q.split === "eval" && q.qtype === type);
    const step = Math.max(1, Math.floor(pool.length / k));
    for (let i = 0; i < k && i * step < pool.length; i++) {
      const q = pool[i * step];
      out.push({ id: q.qa_id, question: q.question, gold: q.answer, qtype: q.qtype });
    }
  }
  return out;
}
