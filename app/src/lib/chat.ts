import { CITE_RE, parseCite } from "./cite";
import { refused, sharedPhrases, supported } from "./judge";
import type { Store } from "./store";
import type { ChatPart, ChatResult, CiteInfo } from "./types";

type FetchLike = typeof fetch;
export type OllamaOpts = { url: string; model: string; fetchImpl?: FetchLike; timeoutMs?: number };

/** Same text as pipeline/vn_company.py prompt_for(): fixed block, then the question. The model was trained on exactly this, so it is sent raw (no chat template). */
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
  if (cites.some((c) => !c.ok)) return { question, raw, parts: [{ t: "text", text: GUARD }], cites: [], refused: true, guarded: true, ms, model };
  return { question, raw, parts, cites, refused: refused(raw), ms, model };
}

export async function chat(question: string, store: Store, o: OllamaOpts): Promise<ChatResult> {
  const t = Date.now();
  const raw = await askOllama(question, o, store.system);
  return buildResult(question, raw, store, o.model, Date.now() - t);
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
