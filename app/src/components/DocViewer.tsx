"use client";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef } from "react";
import { keyLoc } from "@/lib/cite";
import { highlightIn } from "@/lib/dom";
import { renderMd } from "@/lib/md";
import type { CiteInfo, ViewerDoc } from "@/lib/types";


/** Opens the original, downloaded document at the cited place: md section, pdf page, table/db row. */
export function DocViewer({ docId, cite, hl, onBack }: { docId: string; cite: CiteInfo | null; hl: string[]; onBack: () => void }) {
  const q = useQuery({ queryKey: ["source", docId], queryFn: async (): Promise<ViewerDoc> => {
    const r = await fetch(`/api/source/${encodeURIComponent(docId)}`);
    if (!r.ok) throw new Error("Không có tài liệu này trong kho");
    return r.json();
  } });
  const d = q.data;
  const loc = cite?.loc;
  const bodyRef = useRef<HTMLDivElement>(null);

  const view = useMemo(() => {
    if (!d) return null;
    if (d.type === "md") { const r = renderMd(d.text ?? "", loc); return { kind: "md" as const, html: r.html, ok: r.found && (!cite || cite.type === "md") }; }
    if (d.type === "pdf") {
      const n = loc?.startsWith("p") ? Number(loc.slice(1)) : 1;
      const t = d.pages?.[n - 1];
      return { kind: "pdf" as const, n, text: t ?? "", ok: !!t && (!cite || cite.type === "pdf") };
    }
    const kcol = Math.max(0, d.cols?.indexOf(d.key ?? "") ?? 0);
    const hit = d.rows?.some((r) => keyLoc(r[kcol]) === loc);
    return { kind: "table" as const, kcol, ok: loc === undefined || (!!hit && (!cite || cite.type === d.type)) };
  }, [d, loc, cite]);

  useEffect(() => {
    const el = bodyRef.current;
    if (!el || !view?.ok) return;
    const here = el.querySelector<HTMLElement>("#here");
    if (here && hl.length) highlightIn(here, hl);
    if (here && view.kind !== "pdf") here.scrollIntoView({ block: "start" });
  }, [view, hl]);

  const bad = !!cite && (!cite.ok || (view && !view.ok));
  return (
    <>
      <div className="vhead">
        <button className="btn" type="button" onClick={onBack}>← Các nguồn</button>
        <span className="t">{d?.title ?? docId}</span>
        {view && <span className={`st ${bad ? "no" : "ok"}`}>{bad ? "Không có trong kho" : cite ? "Đúng chỗ" : "Kho nguồn"}</span>}
      </div>
      <div className="vmeta">
        {d ? <span>Loại <b>{d.type}</b> · tệp <span className="mono">{d.file}</span></span> : <span>{q.isError ? "Không có tệp này trong kho" : "Đang tải…"}</span>}
        {cite && <span className="mono">{cite.cite}</span>}
        {d?.origin ? <a href={d.origin} target="_blank" rel="noopener noreferrer">Nguồn tải về (GitLab)</a> : d && <span>Tài liệu tự tạo, không có trang web gốc</span>}
      </div>
      <div className="vbody" ref={bodyRef}>
        {q.isError && <div className="empty" style={{ color: "var(--bad)" }}>{(q.error as Error).message}</div>}
        {bad && cite && (
          <div className="empty" style={{ color: "var(--bad)", borderColor: "var(--bad)" }}>
            Trích dẫn <span className="mono">{cite.cite}</span> không trỏ tới chỗ nào trong kho tài liệu. Mô hình đã bịa nguồn này; đừng tin câu trả lời đó.
          </div>
        )}
        {!bad && d && view?.kind === "md" && <div className="doc" dangerouslySetInnerHTML={{ __html: view.html }} />}
        {!bad && d && view?.kind === "pdf" && (
          <>
            <iframe className="pdfpage" src={`/api/file/${encodeURIComponent(docId)}#page=${view.n}&view=FitH`} title={`PDF trang ${view.n}`} />
            <div className="mono" style={{ margin: "8px 0 4px", color: "var(--mute)" }}>Văn bản đọc được của trang {view.n}{hl.length ? " (đã tô phần liên quan)" : ""}:</div>
            <div className="pagetext" id="here">{view.text.replace(/\n(?!\n)/g, " ").replace(/\. (?=[A-Z])/g, ".\n\n")}</div>
          </>
        )}
        {!bad && d && view?.kind === "table" && d.cols && d.rows && (
          <div className="doc" style={{ overflow: "auto" }}>
            <table>
              <thead><tr>{d.cols.map((h) => <th key={h}>{h}</th>)}</tr></thead>
              <tbody>
                {d.rows.map((r, i) => {
                  const on = loc !== undefined && keyLoc(r[view.kcol]) === loc;
                  return <tr key={i} className={on ? "hl" : ""} id={on ? "here" : undefined}>{r.map((x, j) => <td key={j}>{x}</td>)}</tr>;
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
