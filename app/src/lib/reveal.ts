import type { ChatPart } from "./types";

/** Number of characters of text in an answer (citation badges count as zero). */
export const textLength = (parts: ChatPart[]) => parts.reduce((n, p) => n + (p.t === "text" ? p.text.length : 0), 0);

/** The first `limit` characters of an answer's parts, for the typing effect after the sources were checked.
 * A citation badge appears only once all the text before it is shown, so a badge never points at text that is not there yet. */
export function visibleParts(parts: ChatPart[], limit: number): ChatPart[] {
  const out: ChatPart[] = [];
  let used = 0;
  for (const p of parts) {
    if (p.t === "text") {
      const room = limit - used;
      if (room <= 0) break;
      out.push(room >= p.text.length ? p : { t: "text", text: p.text.slice(0, room) });
      used += Math.min(room, p.text.length);
      if (room < p.text.length) break;
    } else out.push(p);
  }
  return out;
}
