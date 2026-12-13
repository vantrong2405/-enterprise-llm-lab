/** Just enough Markdown for the company documents. Sections split on every heading, exactly like pipeline/loaders.py,
 *  so a citation's slug points at the same block the chunk was cut from. Output is escaped HTML. */
import { slugify } from "./cite";

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c] as string);

function inline(s: string): string {
  return esc(s)
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/\*(.+?)\*/g, "<i>$1</i>")
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_m, t, u) => `<a class="ext" href="#" title="${u}" onclick="return false">${t}</a>`);
}

function blocks(lines: string[]): string {
  let html = "";
  let para: string[] = [];
  let list: { t: "ul" | "ol"; items: string[] } | null = null;
  let tbl: string[] = [];
  const flushPara = () => { if (para.length) { html += `<p>${inline(para.join(" "))}</p>`; para = []; } };
  const flushList = () => { if (list) { html += `<${list.t}>${list.items.map((i) => `<li>${inline(i)}</li>`).join("")}</${list.t}>`; list = null; } };
  const flushTbl = () => {
    if (!tbl.length) return;
    const rows = tbl.filter((r) => !/^\|?[\s:|-]+\|?$/.test(r)).map((r) => r.replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
    html += "<table>" + rows.map((r, i) => `<tr>${r.map((c) => (i ? `<td>${inline(c)}</td>` : `<th>${inline(c)}</th>`)).join("")}</tr>`).join("") + "</table>";
    tbl = [];
  };
  for (const l of lines) {
    if (/^\s*\|/.test(l)) { flushPara(); flushList(); tbl.push(l.trim()); continue; }
    flushTbl();
    const m = /^\s*([-*]|\d+\.)\s+(.*)/.exec(l);
    if (m) {
      flushPara();
      const t = /\d/.test(m[1]) ? "ol" : "ul";
      if (!list || list.t !== t) { flushList(); list = { t, items: [] }; }
      list.items.push(m[2]);
      continue;
    }
    if (!l.trim()) { flushPara(); flushList(); continue; }
    flushList();
    para.push(l.trim());
  }
  flushPara(); flushList(); flushTbl();
  return html;
}

export function renderMd(text: string, loc?: string): { html: string; found: boolean } {
  const body = text.replace(/^(---|\+\+\+)\n[\s\S]*?\n\1\n?/, "").replace(/\{\{[<%][\s\S]*?[>%]\}\}/g, "");
  const secs: { slug: string; level: number; head: string; lines: string[] }[] = [{ slug: "intro", level: 0, head: "", lines: [] }];
  const seen: Record<string, number> = {};
  for (const l of body.split("\n")) {
    const m = /^(#{1,6})\s+(.*)/.exec(l);
    if (m) {
      const s = slugify(m[2]);
      seen[s] = (seen[s] ?? 0) + 1;
      secs.push({ slug: seen[s] === 1 ? s : `${s}-${seen[s]}`, level: m[1].length, head: m[2], lines: [] });
    } else secs[secs.length - 1].lines.push(l);
  }
  const html = secs.map((s) => {
    const lvl = Math.min(s.level + 1, 4);
    const hd = s.level ? `<h${lvl}>${inline(s.head)}</h${lvl}>` : "";
    const here = loc !== undefined && s.slug === loc;
    return `<div class="sec ${here ? "hl" : ""}" ${here ? 'id="here"' : ""}>${hd}${blocks(s.lines)}</div>`;
  }).join("");
  return { html, found: loc === undefined || secs.some((s) => s.slug === loc) };
}
