"use client";
import { useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { correct, refused } from "@/lib/judge";
import { CITE_RE } from "@/lib/cite";
import { textLength, visibleParts } from "@/lib/reveal";
import type { ChatResult, CiteInfo, QuickCase, SourceInfo, Trace } from "@/lib/types";
import { DocViewer } from "./DocViewer";
import type { Brand } from "@/lib/brand";
import { IconAlert, IconBeaker, IconBook, IconBot, IconCheck, IconCopy, IconInfo, IconRetry, IconSearch, IconSend, IconShield, IconStop, fileIcon, fileLabel } from "./Icons";

type MsgState = "waiting" | "streaming" | "done" | "stopped" | "error";
type Msg = { id: number; question: string; state: MsgState; words: number; stage?: "writing" | "checking"; result?: ChatResult; base?: ChatResult; error?: string; reveal?: number };
type Open = { docId: string; cite: CiteInfo | null; hl: string[] };

async function post(question: string, base = false): Promise<ChatResult> {
  const r = await fetch("/api/chat", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ question, base }) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error ?? "Lỗi không rõ");
  return j;
}

/** Asks over server-sent events. While the model writes, the server only reports progress (how many words so far): the text itself is
 * sent once, after its sources were found and checked, so text without a real source never reaches the screen. */
async function streamAsk(question: string, onProgress: (words: number) => void, onStage: (stage: "writing" | "checking") => void, signal: AbortSignal): Promise<ChatResult> {
  const r = await fetch("/api/chat/stream", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ question }), signal });
  if (!r.ok || !r.body) throw new Error(((await r.json().catch(() => ({}))) as { error?: string }).error ?? "Lỗi không rõ");
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let buf = "", result: ChatResult | undefined;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    for (let i = buf.indexOf("\n\n"); i >= 0; i = buf.indexOf("\n\n")) {
      const block = buf.slice(0, i);
      buf = buf.slice(i + 2);
      const ev = /^event: (.*)$/m.exec(block)?.[1], data = /^data: (.*)$/m.exec(block)?.[1];
      if (!ev || data === undefined) continue;
      const j = JSON.parse(data);
      if (ev === "progress") onProgress(j.words);
      else if (ev === "stage") onStage(j.name);
      else if (ev === "result") result = j;
      else if (ev === "error") throw new Error(j.error);
    }
  }
  if (!result) throw new Error("Máy chủ ngừng trả lời giữa chừng");
  return result;
}

/** While the text is still arriving, the [source] tags (and a half-written one) are hidden; the numbered badges appear when the sources are checked. */
const shown = (partial: string) => partial.replace(new RegExp(CITE_RE.source, "g"), "").replace(/\[[a-z]*:?[^\]]*$/, "").trimEnd();

export function Console({ brand }: { brand: Brand }) {
  const sources = useQuery({ queryKey: ["sources"], queryFn: async (): Promise<SourceInfo[]> => (await fetch("/api/sources")).json() });
  const quick = useQuery({ queryKey: ["quickset"], queryFn: async (): Promise<{ cases: QuickCase[]; compare: boolean; model: string; system?: string }> => (await fetch("/api/quickset")).json() });
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [sel, setSel] = useState<number | null>(null);
  const [open, setOpen] = useState<Open | null>(null);
  const [compare, setCompare] = useState(false);
  const [input, setInput] = useState("");
  const [find, setFind] = useState("");
  const [drawer, setDrawer] = useState(false);
  const [copied, setCopied] = useState<number | null>(null);
  const [pop, setPop] = useState<{ c: CiteInfo; x: number; y: number } | null>(null);
  const chatRef = useRef<HTMLElement>(null);
  const next = useRef(1);
  const abort = useRef<AbortController | null>(null);
  const busy = msgs.some((m) => m.state === "waiting" || m.state === "streaming");
  const busyRef = useRef(false);
  busyRef.current = busy;

  const send = useCallback(async (q: string) => {
    const text = q.trim();
    if (!text || busyRef.current) return;
    const id = next.current++;
    const ctl = new AbortController();
    abort.current = ctl;
    setMsgs((m) => [...m, { id, question: text, state: "waiting", words: 0 }]);
    setInput("");
    setSel(id);
    setOpen(null);
    const patch = (p: Partial<Msg>) => setMsgs((m) => m.map((x) => (x.id === id ? { ...x, ...p } : x)));
    try {
      const basePromise = compare ? post(text, true).catch(() => undefined) : Promise.resolve(undefined);
      const result = await streamAsk(text, (words) => patch({ state: "streaming", words, stage: "writing" }), (stage) => patch({ stage }), ctl.signal);
      patch({ state: "done", result, base: await basePromise });
      const total = textLength(result.parts);
      if (!result.guarded && total > 0 && !matchMedia("(prefers-reduced-motion: reduce)").matches) { // typing effect after the check
        let n = 0;
        const step = Math.max(2, Math.ceil(total / 28));
        patch({ reveal: 0 });
        await new Promise<void>((done) => { const iv = setInterval(() => { n += step; if (n >= total) { clearInterval(iv); patch({ reveal: undefined }); done(); } else patch({ reveal: n }); }, 20); });
      }
    } catch (e) {
      if (ctl.signal.aborted) patch({ state: "stopped" });
      else patch({ state: "error", error: (e as Error).message });
    }
  }, [compare]);

  useEffect(() => { chatRef.current?.scrollTo({ top: chatRef.current.scrollHeight }); }, [msgs]);
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === "Escape") { setDrawer(false); setOpen(null); } }; addEventListener("keydown", k); return () => removeEventListener("keydown", k); }, []);

  const current = msgs.find((m) => m.id === sel)?.result;
  const viewing = open !== null;
  const online = !msgs.some((m) => m.state === "error");
  const docs = (sources.data ?? []).filter((s) => !find.trim() || `${s.id} ${s.title}`.toLowerCase().includes(find.trim().toLowerCase()));
  const examples = brand.examples.length ? brand.examples.map((q) => ({ id: q, question: q })) : (quick.data?.cases ?? []).filter((c) => c.qtype !== "chat" && c.qtype !== "oos").slice(0, 6);

  return (
    <>
      <header>
        {brand.wordmark ? <img className="wordmark" src="/api/brand/wordmark" alt={brand.name} /> : <h1>{brand.name}</h1>}
        <span className="sub">Trợ lý hỏi đáp</span>
        <span className="pill" title="Mô hình đang trả lời"><span className={`dot ${online ? "" : "off"}`} />{quick.data?.model ?? "Mô hình"}{online ? "" : " · lỗi gần nhất"}</span>
        {quick.data?.compare && <label className="sw"><input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} /> So sánh với gốc</label>}
        <span className="sp" />
        <button className="btn ghost" type="button" onClick={() => setDrawer(true)} title="Chạy một bộ câu hỏi mẫu để xem mô hình đúng bao nhiêu"><IconBeaker /> Kiểm tra mô hình</button>
      </header>
      <div className="mock"><IconInfo /> Câu trả lời do mô hình AI nhỏ chạy ngay trên máy này, <b>có thể sai</b>. Số nhỏ cạnh câu trả lời là nguồn: rê chuột để xem đoạn tài liệu gốc, bấm để mở.</div>

      <main className={viewing ? "viewing" : ""}>
        <aside className="left">
          <h2>Tài liệu công ty{sources.data ? ` (${sources.data.length})` : ""}</h2>
          <label className="findbox"><IconSearch /><input className="find" type="search" value={find} onChange={(e) => setFind(e.target.value)} placeholder="Tìm tài liệu…" aria-label="Tìm tài liệu" /></label>
          {docs.map((s) => (
            <button key={s.id} className="src" type="button" onClick={() => setOpen({ docId: s.id, cite: null, hl: [] })}>
              <span className="ty" title={fileLabel(s.type)}>{fileIcon(s.type, 17)}</span><div><b>{s.title}</b><small>{s.id}</small></div>
            </button>
          ))}
          {sources.data && !docs.length && <div className="empty">Không có tài liệu nào khớp.</div>}
          {sources.isError && <div className="empty">Không đọc được kho tài liệu. Đã chạy pipeline chưa?</div>}
        </aside>

        <section className="chat" ref={chatRef} aria-live="polite" aria-busy={busy}
          onMouseOver={(e) => { const el = (e.target as HTMLElement).closest<HTMLElement>("sup.cite"); if (el) showPop(el, msgs, setPop); }}
          onMouseOut={(e) => { if ((e.target as HTMLElement).closest("sup.cite")) setPop(null); }}>
          {!msgs.length && (
            <div className="welcome">
              {brand.mark ? <img className="bigmark" src="/api/brand/mark" alt={brand.name} /> : <span className="bigmark ph"><IconBot size={34} /></span>}
              <h2>Hỏi về quy định của {brand.short || "công ty"}</h2>
              {brand.motto && <p className="motto">{brand.motto}</p>}
              <p>Gõ câu hỏi bằng tiếng Việt như nói chuyện bình thường, ví dụ về nghỉ phép, công tác phí, tạm ứng, phúc lợi. Câu trả lời hiện dần ra kèm nguồn để bạn kiểm tra.</p>
              <ul className="tips">
                <li><IconBook /> Trả lời theo tài liệu của công ty</li>
                <li><IconShield /> Có nguồn để tự kiểm tra</li>
                <li><IconInfo /> Mô hình nhỏ nên có thể sai</li>
              </ul>
              {examples.length > 0 && <><div className="lbl">Thử một câu:</div>
                <div className="chips">{examples.map((c) => <button key={c.id} type="button" disabled={busy} onClick={() => send(c.question)}>{c.question}</button>)}</div></>}
            </div>
          )}
          {msgs.map((m) => (
            <div key={m.id} style={{ display: "contents" }}>
              <div className="q">{m.question}</div>
              <div className={`a ${m.id === sel ? "sel" : ""}`}>
                <div className="av">{brand.mark ? <img src="/api/brand/mark" alt="" /> : <IconBot size={18} />}</div>
                <div className="ab">
                <div className="who"><b>Trợ lý{brand.short ? ` ${brand.short}` : ""}</b><span className="mute"> · {m.result?.model ?? quick.data?.model ?? "mô hình"}{m.result ? ` · ${(m.result.ms / 1000).toFixed(1)} giây` : ""}</span></div>
                {m.state === "waiting" && <div className="typing" role="status"><span className="dots"><i /><i /><i /></span> Đang suy nghĩ…</div>}
                {m.state === "streaming" && (
                  <div className="typing" role="status"><span className="dots"><i /><i /><i /></span> {m.stage === "checking" ? "Đang kiểm tra nguồn…" : "Đang soạn câu trả lời…"}{m.words > 0 && <span className="mute"> (đã viết {m.words} từ)</span>}
                    <div className="hint">Câu trả lời chỉ hiện sau khi nguồn được tìm thấy và kiểm tra.</div>
                    <details className="trace live"><summary>Xem tiến trình</summary>
                      <ol className="steps">
                        <li className="done"><i />Nhận câu hỏi, ghép với khối chỉ dẫn cố định rồi gửi cho mô hình</li>
                        <li className={m.stage === "checking" ? "done" : "now"}><i />Mô hình viết câu trả lời kèm nguồn{m.words > 0 && <> ({m.words} từ)</>}</li>
                        <li className={m.stage === "checking" ? "now" : ""}><i />Tìm và kiểm tra từng nguồn trong tài liệu</li>
                        <li><i />Hiện câu trả lời, hoặc chặn nếu nguồn không có thật</li>
                      </ol></details></div>
                )}
                {m.state === "stopped" && <div className="empty">Đã dừng, chưa có câu trả lời.</div>}
                {m.state === "error" && <div className="empty err"><IconAlert /> {m.error}<div><button className="btn" type="button" onClick={() => send(m.question)}><IconRetry /> Thử lại</button></div></div>}
                {m.state === "done" && m.result && (
                  <div className="body">
                    {m.base ? (
                      <div className="cmp"><div><div className="lbl">Đã train</div><Answer m={m} onPick={(c) => { setSel(m.id); pickCite(m, c); }} /></div>
                        <div className="base"><div className="lbl">Mô hình gốc</div><p>{m.base.raw}</p></div></div>
                    ) : <Answer m={m} onPick={(c) => { setSel(m.id); pickCite(m, c); }} />}
                    {m.reveal === undefined && <div className="act">
                      <button type="button" onClick={() => { navigator.clipboard?.writeText(shown(m.result!.raw)); setCopied(m.id); setTimeout(() => setCopied((c) => (c === m.id ? null : c)), 1500); }}>{copied === m.id ? <><IconCheck /> Đã chép</> : <><IconCopy /> Sao chép</>}</button>
                      <button type="button" disabled={busy} onClick={() => send(m.question)}><IconRetry /> Hỏi lại</button>
                      {m.result.guarded && <span className="mute">Mô hình trích nguồn không có thật nên câu trả lời đã bị thay.</span>}
                    </div>}
                    {m.reveal === undefined && <TracePanel r={m.result} system={quick.data?.system} />}
                  </div>
                )}
                </div>
              </div>
            </div>
          ))}
        </section>

        <aside className="right">
          {!viewing && (
            <div className="pane">
              <h2>Nguồn của câu trả lời</h2>
              {!current && <div className="empty"><IconBook size={20} /><br />Hỏi một câu rồi bấm số nguồn trong câu trả lời, các đoạn tài liệu gốc sẽ hiện ở đây. Bấm một thẻ để mở cả tài liệu đúng chỗ.</div>}
              {current && !current.cites.length && <div className="empty">{current.refused ? "Câu này không có nguồn vì không có trong tài liệu hoặc mô hình không tìm thấy căn cứ. Đó là cách hoạt động đúng." : "Mô hình không đưa nguồn nào cho câu trả lời này. Hãy coi câu trả lời là chưa kiểm chứng được."}</div>}
              {current?.cites.map((c) => (
                <div key={c.n} id={`card-${c.n}`} className={`card click ${c.ok ? "" : "bad"}`} tabIndex={0} role="button"
                  onClick={() => setOpen({ docId: c.doc, cite: c, hl: c.hl })}
                  onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setOpen({ docId: c.doc, cite: c, hl: c.hl }); } }}>
                  <div className="hd"><span className="n">{c.n}</span><span className="t">{c.title}</span></div>
                  <div className="loc">{c.cite}</div>
                  <p className="ex"><Excerpt text={c.ok ? c.excerpt : "Không có đoạn nào trong kho khớp trích dẫn này."} hl={c.hl} /></p>
                  <span className={`st ${c.ok ? "ok" : "no"}`}>{c.ok ? "Có trong kho" : "Không có trong kho"}</span>
                  {c.ok && <span className={`st ${c.supported ? "ok" : "no"}`} style={{ marginLeft: 6 }}>{c.supported ? "Số liệu khớp đoạn nguồn" : "Số liệu không khớp đoạn nguồn"}</span>}
                  <span className="open">Mở tài liệu gốc →</span>
                </div>
              ))}
            </div>
          )}
          {viewing && open && <div style={{ display: "flex", flexDirection: "column", minHeight: 0, flex: 1 }}><DocViewer docId={open.docId} cite={open.cite} hl={open.hl} onBack={() => setOpen(null)} /></div>}
        </aside>
      </main>

      <div className="composer">
        <form onSubmit={(e) => { e.preventDefault(); send(input); }}>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Gõ câu hỏi rồi bấm Enter…" aria-label="Câu hỏi" autoFocus disabled={busy} />
          {busy
            ? <button className="btn stop" type="button" onClick={() => abort.current?.abort()}><IconStop /> Dừng</button>
            : <button className="btn pri" type="submit" disabled={!input.trim()}><IconSend /> Gửi</button>}
        </form>
      </div>

      {pop && <Popover c={pop.c} x={pop.x} y={pop.y} />}
      {drawer && <QuickDrawer cases={quick.data?.cases ?? []} onClose={() => setDrawer(false)} />}
    </>
  );

  function pickCite(m: Msg, c: CiteInfo) {
    setSel(m.id);
    requestAnimationFrame(() => { const el = document.getElementById(`card-${c.n}`); el?.scrollIntoView({ block: "nearest", behavior: "smooth" }); el?.classList.remove("flash"); void el?.offsetWidth; el?.classList.add("flash"); });
  }
}

function Answer({ m, onPick }: { m: Msg; onPick: (c: CiteInfo) => void }) {
  const r = m.result!;
  const parts = m.reveal === undefined ? r.parts : visibleParts(r.parts, m.reveal);
  return (
    <p>
      {parts.map((p, i) => {
        if (p.t === "text") return <span key={i}>{p.text}</span>;
        const c = r.cites[p.n - 1];
        return <sup key={i} className={`cite ${c.ok ? "" : "bad"}`} data-m={m.id} data-n={p.n} tabIndex={0} role="button" aria-label={`Nguồn ${p.n}`}
          onClick={() => onPick(c)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(c); } }}>{p.n}</sup>;
      })}
    </p>
  );
}

/** Expandable "how this answer was made": what the app really did, with measured numbers. The model has no separate reasoning step,
 * so none is shown; the text of an answer that was blocked is never shown here either, only the sources that failed the check. */
function TracePanel({ r, system }: { r: ChatResult; system?: string }) {
  const t: Trace | undefined = r.trace;
  const checked = r.checked ?? [];
  const bad = checked.filter((c) => !c.ok);
  const weak = checked.filter((c) => c.ok && !c.supported);
  const sec = (ms: number) => `${(ms / 1000).toFixed(1)} giây`;
  const verdict = r.guarded
    ? { cls: "no", text: `Đã chặn: ${bad.length === 1 ? "nguồn" : "các nguồn"} ${bad.map((c) => c.cite).join(", ")} không có trong kho tài liệu, nên chỉ hiện câu "chưa tìm thấy căn cứ". Chữ mô hình viết không được hiện.` }
    : checked.length === 0
      ? r.refused ? { cls: "ok", text: "Mô hình tự nói tài liệu không quy định nội dung này, không cần nguồn." } : { cls: "warn", text: "Câu trả lời không kèm nguồn nào: hãy coi là chưa kiểm chứng được." }
      : weak.length ? { cls: "warn", text: `Hiện câu trả lời, nhưng ${weak.length} nguồn có số liệu không khớp đoạn gốc. Hãy mở nguồn để kiểm tra.` }
        : { cls: "ok", text: `Hiện câu trả lời kèm ${checked.length} nguồn, đều có thật và số liệu khớp.` };
  return (
    <details className="trace">
      <summary>Xem cách tạo ra câu trả lời{t ? ` · ${sec(r.ms)}` : ""}</summary>
      <ol className="steps">
        <li className="done"><i /><b>Gửi cho mô hình</b> khối chỉ dẫn cố định cộng câu hỏi{t?.promptTokens != null && <> ({t.promptTokens} mảnh chữ)</>}.
          {system && <details className="sub"><summary>Xem khối chỉ dẫn</summary><pre>{system}</pre></details>}</li>
        <li className="done"><i /><b>Mô hình viết</b>{t ? <> {t.words} từ{t.answerTokens != null && <> ({t.answerTokens} mảnh)</>} trong {sec(t.modelMs)}{t.tokensPerSecond != null && <>, tốc độ {t.tokensPerSecond} mảnh mỗi giây</>}.</> : "."}
          <div className="note">Đây là mô hình nhỏ đã học tài liệu công ty. Nó không có bước suy luận riêng: viết thẳng câu trả lời rồi tự ghi nguồn.</div></li>
        <li className="done"><i /><b>Tìm nguồn</b> trong câu trả lời: {checked.length ? `thấy ${checked.length} nguồn.` : "không thấy nguồn nào."}</li>
        {checked.map((c) => (
          <li key={c.cite} className={`sub ${c.ok && c.supported ? "done" : c.ok ? "warn" : "no"}`}><i /><code>{c.cite}</code> {c.ok ? "có trong kho" : "KHÔNG có trong kho"}{c.ok && (c.supported ? ", số liệu khớp" : ", số liệu không khớp")}</li>
        ))}
        {t && <li className="done"><i /><b>Kiểm tra</b> mất {t.checkMs < 1000 ? `${t.checkMs} mili giây` : sec(t.checkMs)}.</li>}
        <li className={verdict.cls}><i /><b>Kết luận:</b> {verdict.text}</li>
      </ol>
    </details>
  );
}

function showPop(el: HTMLElement, msgs: Msg[], set: (v: { c: CiteInfo; x: number; y: number } | null) => void) {
  const m = msgs.find((x) => x.id === Number(el.dataset.m));
  const c = m?.result?.cites[Number(el.dataset.n) - 1];
  if (!c) return;
  const r = el.getBoundingClientRect();
  const w = 380;
  const x = Math.min(Math.max(8, r.left - 20), innerWidth - w - 8);
  const y = r.bottom + 8 + 230 > innerHeight ? Math.max(8, r.top - 240) : r.bottom + 8;
  set({ c, x, y });
}

function Excerpt({ text, hl }: { text: string; hl: string[] }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => { const el = ref.current; if (!el) return; el.textContent = text; import("@/lib/dom").then(({ highlightIn }) => highlightIn(el, hl)); }, [text, hl]);
  return <span ref={ref} />;
}

function Popover({ c, x, y }: { c: CiteInfo; x: number; y: number }) {
  return (
    <div id="pop" className="show" style={{ left: x, top: y }} role="tooltip">
      <div className={`card ${c.ok ? "" : "bad"}`} style={{ margin: 0, border: 0, padding: 0 }}>
        <div className="hd"><span className="n">{c.n}</span><span className="t">{c.title}</span></div>
        <div className="loc">{c.cite}</div>
        <div style={{ fontSize: 12, color: "var(--mute)", marginBottom: 4 }}>{c.ok ? "Nguyên văn trong kho tài liệu:" : "Không đọc được nguyên văn:"}</div>
        <p className="ex" style={{ maxHeight: 170, overflow: "auto" }}><Excerpt text={c.ok ? c.excerpt : "Trích dẫn trỏ tới chỗ không tồn tại."} hl={c.hl} /></p>
        <span className={`st ${c.ok ? "ok" : "no"}`}>{c.ok ? "Có trong kho" : "Không có trong kho"}</span>
        <div style={{ fontSize: 12, color: "var(--mute)", marginTop: 8 }}>{c.ok ? "Đoạn này lấy từ kho tài liệu, không phải do mô hình viết. Bấm số rồi bấm thẻ bên phải để mở tài liệu gốc đúng chỗ." : "Mô hình trích nguồn không tồn tại. Đừng tin câu trả lời này."}</div>
      </div>
    </div>
  );
}

type Run = { state: "idle" | "running" | "done" | "error"; answer?: string; ok?: boolean; err?: string };

function QuickDrawer({ cases, onClose }: { cases: QuickCase[]; onClose: () => void }) {
  const [runs, setRuns] = useState<Record<string, Run>>({});
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    setRuns({});
    for (const c of cases) {
      setRuns((r) => ({ ...r, [c.id]: { state: "running" } }));
      try {
        const res = await post(c.question);
        const ok = c.qtype === "oos" ? refused(res.raw) : correct(c.gold, res.raw);
        setRuns((r) => ({ ...r, [c.id]: { state: "done", answer: res.raw, ok } }));
      } catch (e) {
        setRuns((r) => ({ ...r, [c.id]: { state: "error", err: (e as Error).message } }));
        break;
      }
    }
    setBusy(false);
  };
  const done = Object.values(runs).filter((r) => r.state === "done");
  return (
    <div id="drawer" className="open" aria-label="Bộ thử nhanh">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <b style={{ fontSize: 16 }}>Bộ thử nhanh{done.length ? ` · ${done.filter((r) => r.ok).length}/${done.length} đạt` : ""}</b>
        <span><button className="btn pri" type="button" disabled={busy || !cases.length} onClick={run}>{busy ? "Đang chạy…" : "Chạy"}</button> <button className="btn" type="button" onClick={onClose}>Đóng</button></span>
      </div>
      <p style={{ color: "var(--mute)", marginTop: 0 }}>Một câu trượt chưa kết luận mô hình tệ; đạt hay không dựa vào tỷ lệ trên cả bộ eval (BRL-13). Chạy trên CPU nên cả bộ mất vài phút.</p>
      <table className="t">
        <thead><tr><th>Câu hỏi</th><th>Mô hình trả lời</th><th>Kết quả</th></tr></thead>
        <tbody>
          {cases.map((c) => {
            const r = runs[c.id];
            return (
              <tr key={c.id}>
                <td>{c.question}<div className="mono" style={{ color: "var(--mute)" }}>{c.qtype === "oos" ? "mong đợi: từ chối" : `đáp án: ${c.gold.replace(/\[.*\]/, "").trim()}`}</div></td>
                <td>{r?.state === "running" ? "…" : r?.answer ?? r?.err ?? ""}</td>
                <td className={r?.state === "done" ? (r.ok ? "ok-t" : "no-t") : ""}>{r?.state === "done" ? (r.ok ? "Đạt" : "Trượt") : r?.state === "error" ? "Lỗi" : ""}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
