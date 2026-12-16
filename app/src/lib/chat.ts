import { CITE_RE, parseCite } from "./cite";
import { numberTokens, refused, sharedPhrases, supported } from "./judge";
import { askBack, checkCalc, datedRateAnswer, dropCount, explicitParts, MAX_PARTS, parseParts, premiseCheck, stripVerdict, takeCalc, withDate, withPartContext } from "./plan";
import { alignRatePeriod, calcOther, calcTotal } from "./quantity";
import type { Store } from "./store";
import type { ChatPart, ChatResult, CiteInfo } from "./types";

type FetchLike = typeof fetch;
export type OllamaOpts = { url: string; model: string; fetchImpl?: FetchLike; timeoutMs?: number; today?: string };

/** Same text as pipeline/build.py prompt_for(): fixed block, then the question. The model was trained on exactly this, so it is sent raw (no chat template). */
export const promptFor = (question: string, system: string) => `${system}\n\nCâu hỏi: ${question}\nTrả lời:`;

export async function askOllama(question: string, o: OllamaOpts, system = "", signal?: AbortSignal): Promise<string> {
  const f = o.fetchImpl ?? fetch;
  const r = await f(`${o.url}/api/generate`, {
    method: "POST",
    body: JSON.stringify({
      model: o.model, prompt: promptFor(question, system), raw: true, stream: false,
      options: { temperature: 0, num_predict: 140, stop: ["\n"] },
    }),
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(o.timeoutMs ?? 300_000)]) : AbortSignal.timeout(o.timeoutMs ?? 300_000),
  });
  if (!r.ok) throw new Error(`Ollama ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return ((await r.json()) as { response: string }).response.trim();
}

export const GUARD = "Tôi chưa tìm thấy căn cứ trong tài liệu của công ty cho câu hỏi này.";
const CITE_LIKE_RE = /\[(?:md|pdf|tbl|db):[^\]\n]*\]/gi;

function supportedGroup(claim: string, textsByCitation: string[][]): boolean {
  const values = numberTokens(claim);
  const sources = textsByCitation.map((texts) => new Set(texts.flatMap(numberTokens)));
  if (!sources.length || textsByCitation.some((texts) => !texts.length)) return false;
  if (values.length <= 1) return supported(claim, textsByCitation.flat());
  if (sources.length === 1) return values.every((value) => sources[0].has(value));
  if (values.length === sources.length) return values.every((value, i) => sources[i].has(value));
  return sources.some((source) => values.every((value) => source.has(value)));
}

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

const knownYears = new WeakMap<Store, Set<string>>();
/** A year in the question (2027, 2030…) that no company document mentions: the question is about something the documents cannot answer. */
export function unknownYear(question: string, store: Store): boolean {
  let known = knownYears.get(store);
  if (!known) {
    known = new Set([...store.chunksByCite.values()].flat().flatMap((c) => c.text.match(/\b20\d\d\b/g) ?? []));
    knownYears.set(store, known);
  }
  return (question.match(/\b20\d\d\b/g) ?? []).some((y) => !known!.has(y));
}

/** Splits the model text into text and citation parts and checks every citation against the chunk store. */
export function buildResult(question: string, rawIn: string, store: Store, model: string, ms: number): ChatResult {
  if (!refused(rawIn) && unknownYear(question, store)) return { question, raw: GUARD, parts: [{ t: "text", text: GUARD }], cites: [], refused: true, guarded: true, ms, model, checked: [] };
  const { text: noCalc, call } = takeCalc(rawIn);
  let raw = call ? dropCount(noCalc, call.n) : noCalc; // [TÍNH ...] is read below, after the source check; "<n> người" is the user's number, not a claim
  let copyText = rawIn;
  const rawCites = [...raw.matchAll(CITE_RE)];
  if (rawCites.length === 1 && !raw.slice(rawCites[0].index + rawCites[0][0].length).trim()) {
    const cite = rawCites[0][0];
    const excerpt = (store.chunksByCite.get(cite) ?? []).map((chunk) => chunk.text).join("\n");
    const dated = !call && datedRateAnswer(question, raw, excerpt);
    const aligned = dated ? `${dated} ${cite}` : alignRatePeriod(raw, excerpt);
    if (aligned !== raw) copyText = raw = aligned;
  }
  const parts: ChatPart[] = [];
  const order: string[] = [];
  const claim: string[] = []; // full nearby claim, shared by citations placed together after it
  const citationGroups: { claim: string; cites: number[] }[] = [];
  let last = 0;
  for (const m of raw.matchAll(CITE_RE)) {
    const before = raw.slice(last, m.index);
    if (m.index > last) parts.push({ t: "text", text: before });
    const group = citationGroups.length && /^[ \t]*$/.test(before)
      ? citationGroups[citationGroups.length - 1]
      : (citationGroups.push({ claim: "", cites: [] }), citationGroups[citationGroups.length - 1]);
    group.claim += before;
    let n = order.indexOf(m[0]) + 1;
    if (!n) { n = order.push(m[0]); claim.push(""); }
    if (!group.cites.includes(n - 1)) group.cites.push(n - 1);
    parts.push({ t: "cite", n });
    last = m.index + m[0].length;
  }
  if (last < raw.length) parts.push({ t: "text", text: raw.slice(last) });
  const groupSupport = new Map<number, boolean>();
  for (const group of citationGroups) {
    const textsByCitation = group.cites.map((i) => store.chunksByCite.get(order[i])?.map((x) => x.text) ?? []);
    const ok = group.cites.every((i) => store.chunksByCite.has(order[i])) && supportedGroup(group.claim, textsByCitation);
    for (const i of group.cites) {
      groupSupport.set(i, (groupSupport.get(i) ?? true) && ok);
      claim[i] += " " + group.claim;
    }
  }
  const cites: CiteInfo[] = order.map((c, i) => {
    const p = parseCite(c) ?? { type: "", doc: "", loc: "" };
    const chunks = store.chunksByCite.get(c) ?? [];
    const text = chunks.map((x) => x.text).join("\n\n");
    return {
      n: i + 1, cite: c, ok: chunks.length > 0, doc: p.doc, type: p.type, loc: p.loc,
      title: store.viewer[p.doc]?.title ?? p.doc, excerpt: text,
      hl: chunks.length ? sharedPhrases(claim[i], text) : [], supported: groupSupport.get(i) ?? false,
    };
  });
  // BRL-09: the app refuses claims whose citation is missing or whose stated numbers are not in the cited passage.
  const checked = cites.map((c) => ({ cite: c.cite, ok: c.ok, supported: c.supported }));
  const validCitationText = new Set(order);
  const hasMalformedCitation = [...raw.matchAll(CITE_LIKE_RE)].some(([text]) => !validCitationText.has(text));
  const hasUncitedNumber = numberTokens(raw.slice(last)).length > 0;
  if (hasMalformedCitation || hasUncitedNumber || cites.some((c) => !c.ok || !c.supported)) return { question, raw: GUARD, parts: [{ t: "text", text: GUARD }], cites: [], refused: true, guarded: true, ms, model, checked };
  const plain = raw.replace(CITE_RE, "");
  const verified = cites.length > 0 && cites.every((c) => c.ok && c.supported);
  const ask = verified ? askBack(question, cites.map((c) => c.cite), store) : null;
  if (ask) return { question, raw: rawIn, parts: [{ t: "text", text: ask }], cites: [], refused: false, ms, model, checked };
  const chunkText = cites.map((c) => c.excerpt).join("\n");
  const calc = verified ? (call ? checkCalc(call, question, chunkText, plain) : null) ?? calcTotal(question, plain, chunkText) ?? calcOther(question, plain, chunkText) ?? undefined : undefined;
  const verdict = verified ? premiseCheck(question, chunkText) : null;
  if (verdict) { // the model's own verdict is dropped; the app compares the numbers
    const first = parts[0];
    if (first?.t === "text") first.text = stripVerdict(first.text);
    parts.unshift({ t: "text", text: `${verdict} ` });
  }
  return { question, raw: copyText, parts, cites, refused: refused(raw), ms, model, checked, ...(calc ? { calc } : {}) };
}

/** Check each sub-answer against its own question and sources before combining the visible answer. */
export async function answerParts(question: string, items: string[], store: Store, o: OllamaOpts, signal?: AbortSignal): Promise<ChatResult> {
  const parts: ChatPart[] = [];
  const cites: CiteInfo[] = [];
  const calculations: NonNullable<ChatResult["partCalculations"]> = [];
  const checked: NonNullable<ChatResult["checked"]> = [];
  let guarded = false;
  let answered = false;
  const requested = o.today ? items.filter((item) => item.toLowerCase() !== `hôm nay là ${o.today}`) : items;
  for (const [i, item] of requested.slice(0, MAX_PARTS).entries()) {
    const subquestion = withPartContext(item, requested[i - 1]);
    const answer = await askOllama(withDate(subquestion, o.today), o, store.system, signal);
    const part = buildResult(subquestion, answer, store, o.model, 0);
    parts.push({ t: "text", text: `${i ? "\n" : ""}${i + 1}) ` });
    const blocked = Boolean(part.guarded || parseParts(answer) || (!part.refused && !part.checked?.length));
    if (blocked || part.refused) {
      guarded ||= blocked;
      parts.push({ t: "text", text: `${item.replace(/[?!.]+$/, "")}: ${GUARD}` });
      continue;
    }
    answered = true;
    const offset = cites.length;
    cites.push(...part.cites.map((cite) => ({ ...cite, n: cite.n + offset })));
    checked.push(...(part.checked ?? []));
    parts.push(...part.parts.map((p) => p.t === "cite" ? { ...p, n: p.n + offset } : p));
    if (part.calc) calculations.push({ part: i + 1, calculation: part.calc });
  }
  if (!requested.length) parts.push({ t: "text", text: GUARD });
  if (requested.length > MAX_PARTS) parts.push({ t: "text", text: `\nCòn ${requested.length - MAX_PARTS} ý chưa trả lời, bạn hãy hỏi tiếp.` });
  const raw = parts.map((part) => part.t === "text" ? part.text : cites[part.n - 1].cite).join("");
  return {
    question, raw, parts, cites, checked, refused: !answered, ms: 0, model: o.model,
    ...(guarded && !answered ? { guarded: true } : {}),
    ...(calculations.length ? { partCalculations: calculations } : {}),
  };
}

export async function chat(question: string, store: Store, o: OllamaOpts): Promise<ChatResult> {
  const t = Date.now();
  const explicit = explicitParts(question);
  const raw = explicit ? "" : await askOllama(withDate(question, o.today), o, store.system);
  const items = explicit ?? parseParts(raw);
  const result = items ? await answerParts(question, items, store, o) : buildResult(question, raw, store, o.model, 0);
  result.ms = Date.now() - t;
  return result;
}

/** Same result as chat(), but the answer text is streamed to onToken while it is being written; sources are checked once the text is complete. */
export async function chatStream(question: string, store: Store, o: OllamaOpts, onToken: (t: string) => void, signal?: AbortSignal, onStage?: (stage: "checking") => void): Promise<ChatResult> {
  const t = Date.now();
  let stats: OllamaStats = {};
  const explicit = explicitParts(question);
  const raw = explicit ? "" : await streamOllama(withDate(question, o.today), o, store.system, onToken, signal, (s) => { stats = s; });
  const items = explicit ?? parseParts(raw);
  const multipart = items ? await answerParts(question, items, store, o, signal) : undefined;
  const modelMs = Date.now() - t;
  onStage?.("checking");
  const t1 = Date.now();
  const result = multipart ?? buildResult(question, raw, store, o.model, 0);
  const checkMs = Date.now() - t1;
  result.ms = Date.now() - t;
  result.trace = {
    promptTokens: stats.promptTokens ?? null, answerTokens: stats.answerTokens ?? null, words: result.raw.trim() ? result.raw.trim().split(/\s+/).length : 0,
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
