"use client";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { correct, refused } from "@/lib/judge";
import type { ChatResult, CiteInfo, QuickCase, SourceInfo } from "@/lib/types";
import { DocViewer } from "./DocViewer";

type Msg = { id: number; question: string; state: "loading" | "done" | "error"; result?: ChatResult; base?: ChatResult; error?: string };
type Open = { docId: string; cite: CiteInfo | null; hl: string[] };

async function post(question: string, base = false): Promise<ChatResult> {
  const r = await fetch("/api/chat", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ question, base }) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error ?? "Lỗi không rõ");
  return j;
}

const SUGGESTIONS = [
  "How many paid sick days can a team member use?",
  "How much does a support engineer get from the Oxbow travel allowance?",
  "Kỹ sư hỗ trợ nhận được bao nhiêu từ Oxbow travel allowance?",
  "What is the stock price today?",
];

export function Console() {
  const sources = useQuery({ queryKey: ["sources"], queryFn: async (): Promise<SourceInfo[]> => (await fetch("/api/sources")).json() });
  const quick = useQuery({ queryKey: ["quickset"], queryFn: async (): Promise<{ cases: QuickCase[]; compare: boolean; model: string }> => (await fetch("/api/quickset")).json() });
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [sel, setSel] = useState<number | null>(null);
  const [open, setOpen] = useState<Open | null>(null);
  const [compare, setCompare] = useState(false);
  const [input, setInput] = useState("");
  const [drawer, setDrawer] = useState(false);
  const [pop, setPop] = useState<{ c: CiteInfo; x: number; y: number } | null>(null);
  const chatRef = useRef<HTMLElement>(null);
  const next = useRef(1);

  const ask = useMutation({
    mutationFn: async ({ q, withBase }: { q: string; withBase: boolean }) => {
      const [result, base] = await Promise.all([post(q), withBase ? post(q, true).catch(() => undefined) : Promise.resolve(undefined)]);
      return { result, base };
    },
  });

  const send = useCallback((q: string) => {
    const text = q.trim();
    if (!text || ask.isPending) return;
    const id = next.current++;
    setMsgs((m) => [...m, { id, question: text, state: "loading" }]);
    setInput("");
    ask.mutate({ q: text, withBase: compare }, {
      onSuccess: ({ result, base }) => { setMsgs((m) => m.map((x) => (x.id === id ? { ...x, state: "done", result, base } : x))); setSel(id); setOpen(null); },
      onError: (e) => setMsgs((m) => m.map((x) => (x.id === id ? { ...x, state: "error", error: (e as Error).message } : x))),
    });
  }, [ask, compare]);

  useEffect(() => { chatRef.current?.scrollTo({ top: chatRef.current.scrollHeight }); }, [msgs]);
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === "Escape") { setDrawer(false); setOpen(null); } }; addEventListener("keydown", k); return () => removeEventListener("keydown", k); }, []);

  const current = msgs.find((m) => m.id === sel)?.result;
  const viewing = open !== null;
  const online = !msgs.some((m) => m.state === "error");

  return (
    <>
      <header>
        <h1>Bảng thử nghiệm</h1>
        <span className="pill"><span className={`dot ${online ? "" : "off"}`} />{quick.data?.model ? `Ollama · ${quick.data.model}` : "Ollama"}{online ? "" : " · lỗi gần nhất"}</span>
        {quick.data?.compare && <label className="sw"><input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} /> So sánh với gốc</label>}
        <span className="sp" />
        <button className="btn pri" type="button" onClick={() => setDrawer(true)}>Chạy bộ thử nhanh</button>
      </header>
      <div className="mock">Câu trả lời do mô hình thật sinh ra qua Ollama. Trích dẫn được server đối chiếu với kho đoạn; nguyên văn lấy từ kho, không phải do mô hình viết. Chạy trên CPU nên mỗi câu có thể mất vài giây đến vài chục giây.</div>

      <main className={viewing ? "viewing" : ""}>
        <aside className="left">
          <h2>Kho nguồn (đã tải xuống)</h2>
          {sources.data?.map((s) => (
            <button key={s.id} className="src" type="button" onClick={() => setOpen({ docId: s.id, cite: null, hl: [] })}>
              <span className="ty">{s.type}</span><div><b>{s.id}</b><small>{s.title}</small></div>
            </button>
          ))}
          {sources.isError && <div className="empty">Không đọc được kho nguồn. Đã chạy pipeline chưa?</div>}
        </aside>

        <section className="chat" ref={chatRef} aria-live="polite"
          onMouseOver={(e) => { const el = (e.target as HTMLElement).closest<HTMLElement>("sup.cite"); if (el) showPop(el, msgs, setPop); }}
          onMouseOut={(e) => { if ((e.target as HTMLElement).closest("sup.cite")) setPop(null); }}>
          {!msgs.length && <div className="empty">Chưa có câu hỏi. Bấm một gợi ý bên dưới hoặc tự gõ (tiếng Anh hoặc tiếng Việt).</div>}
          {msgs.map((m) => (
            <div key={m.id} style={{ display: "contents" }}>
              <div className="q">{m.question}</div>
              <div className={`a ${m.id === sel ? "sel" : ""}`}>
                <div className="who"><b>{m.result?.model ?? quick.data?.model ?? "Mô hình"}</b>{m.result ? ` · ${(m.result.ms / 1000).toFixed(1)}s` : ""}</div>
                {m.state === "loading" && <div className="typing">Đang trả lời… (CPU, có thể mất vài chục giây)</div>}
                {m.state === "error" && <div className="empty" style={{ color: "var(--bad)" }}>{m.error}</div>}
                {m.result && (
                  <div className="body">
                    {m.base ? (
                      <div className="cmp"><div><div className="lbl">Đã train</div><Answer m={m} onPick={(c) => { setSel(m.id); pickCite(m, c); }} /></div>
                        <div className="base"><div className="lbl">Mô hình gốc</div><p>{m.base.raw}</p></div></div>
                    ) : <Answer m={m} onPick={(c) => { setSel(m.id); pickCite(m, c); }} />}
                  </div>
                )}
              </div>
            </div>
          ))}
        </section>

        <aside className="right">
          {!viewing && (
            <div className="pane">
              <h2>Đoạn nguồn được trích</h2>
              {!current && <div className="empty">Bấm số trích dẫn trong câu trả lời để xem các đoạn nguồn. Bấm một thẻ để mở tài liệu gốc đúng chỗ.</div>}
              {current && !current.cites.length && <div className="empty">{current.refused ? "Câu trả lời này không có trích dẫn vì ngoài phạm vi kho. Đúng hành vi mong đợi." : "Mô hình không đưa trích dẫn nào cho câu trả lời này. Hãy coi câu trả lời là chưa kiểm chứng được."}</div>}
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
        <div className="sugg">{SUGGESTIONS.map((s) => <button key={s} type="button" onClick={() => send(s)}>{s}</button>)}</div>
        <form onSubmit={(e) => { e.preventDefault(); send(input); }}>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Hỏi mô hình bằng tiếng Anh hoặc tiếng Việt…" aria-label="Câu hỏi" />
          <button className="btn pri" type="submit" disabled={ask.isPending}>{ask.isPending ? "Đang hỏi…" : "Gửi"}</button>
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
  return (
    <p>
      {r.parts.map((p, i) => {
        if (p.t === "text") return <span key={i}>{p.text}</span>;
        const c = r.cites[p.n - 1];
        return <sup key={i} className={`cite ${c.ok ? "" : "bad"}`} data-m={m.id} data-n={p.n} tabIndex={0} role="button" aria-label={`Nguồn ${p.n}`}
          onClick={() => onPick(c)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(c); } }}>{p.n}</sup>;
      })}
    </p>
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
