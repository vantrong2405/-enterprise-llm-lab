import { vnd } from "./quantity";
import type { Store } from "./store";

/** Helpers around the three text formats the v3 model writes. The model only copies words and numbers; every step that needs
 * arithmetic or a comparison is done here, in code, and checked against the cited source. */

/** "Hôm nay là 15/12/2026." in Vietnam time. The v3 model picks the old or the new value of a rule by this date. */
export const todayVn = (d = new Date()) => d.toLocaleDateString("en-GB", { timeZone: "Asia/Ho_Chi_Minh" });
export const withDate = (q: string, today?: string) => (today ? `Hôm nay là ${today}. ${q}` : q);

const calendarDay = (value: string): number | null => {
  const [day, month, year] = value.split("/").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day ? date.getTime() : null;
};

/** Resolve an explicitly dated rate question when the cited notice gives both amounts and the effective day. */
export function datedRateAnswer(question: string, answer: string, chunkText: string): string | null {
  const requested = question.match(/^ngày\s+(\d{1,2}\/\d{1,2}\/\d{4})[\s,]+(.+bao nhiêu[?!.]*)$/iu);
  if (!requested) return null;
  const title = chunkText.match(/^##\s+Thông báo ngày [\d/]+\s+-\s+([^\r\n]+)$/im)?.[1].trim();
  if (!title || !plain(requested[2]).includes(plain(title))) return null;
  const change = [...chunkText.matchAll(/(?:tăng|giảm|được đổi) từ ([\d.]+) đồng (?:lên|xuống(?: còn)?|sang) ([\d.]+) đồng([^.;\n]*)[.;][^\n]*?áp dụng từ (\d{1,2}\/\d{1,2}\/\d{4})/giu)];
  if (change.length !== 1) return null;
  const [, oldRate, newRate, appliesTo, effectiveDate] = change[0];
  const answerAmounts = [...answer.matchAll(/([\d.]+)\s+đồng/giu)].map((m) => m[1]);
  if (!answerAmounts.some((amount) => amount === oldRate || amount === newRate)) return null;
  const askedDay = calendarDay(requested[1]);
  const changeDay = calendarDay(effectiveDate);
  if (askedDay === null || changeDay === null) return null;
  return askedDay < changeDay
    ? `Mức trước thay đổi là ${oldRate} đồng${appliesTo}. Mức ${newRate} đồng áp dụng từ ${effectiveDate}.`
    : `Mức áp dụng từ ${effectiveDate} là ${newRate} đồng${appliesTo}, thay mức cũ ${oldRate} đồng.`;
}

/** Longest list of parts the app answers one by one; the rest is reported as not answered (each part costs one model call). */
export const MAX_PARTS = 8;

const questionWords = /(?:bao nhiêu|mấy|khi nào|ngày nào|bao lâu|thế nào|ra sao|thì sao|là gì|ở đâu|ai duyệt)(?!\p{L})/iu;
const nextQuestion = /^(?:(?:và|còn)\s+|(?:ngày nào|khi nào|hồ sơ|thủ tục|hạn)\s+)/iu;

/** Keep the user's wording when both sides of a clear clause boundary ask a question. */
export function explicitParts(question: string): string[] | null {
  const clauses = question.split(/\s*[,;]\s*(?!\d)/u);
  if (clauses.length === 1) return andParts(question);
  if (clauses.length < 2 || !questionWords.test(clauses[0])) return null;
  if (clauses.slice(1).some((clause) => !nextQuestion.test(clause) || !questionWords.test(clause))) return null;
  return clauses.map((clause) => clause.replace(/^(?:và|còn)\s+/iu, "").trim());
}

/** "A và B mỗi người là bao nhiêu?" -> two questions. Only the plain "<noun phrase> và <noun phrase> ... bao nhiêu" shape, one "và", at least two words each side. */
function andParts(question: string): string[] | null {
  const m = question.trim().match(/^(.+?)\s+và\s+(.+?)\s+(?:là\s+)?(bao nhiêu)[?.!]*$/iu);
  if (!m || /\s(?:và|hoặc|hay)\s/iu.test(m[1] + " " + m[2])) return null;
  const every = m[2].match(/\s+(mỗi\s+(?:người|nhân viên|tháng|năm|lần|ca))$/iu);
  const [left, right] = [m[1].trim(), m[2].trim()];
  if (left.split(/\s+/).length < 2 || right.split(/\s+/).length < 2) return null;
  const first = every && !/\bmỗi\b/iu.test(left) ? `${left} ${every[1]}` : left;
  return [`${first} là bao nhiêu?`, `${right} là bao nhiêu?`];
}

/** Resolve the implied event in a settlement question immediately following an event budget question. */
export function withPartContext(item: string, previous?: string): string {
  if (previous && /bao nhiêu[?.!]*$/iu.test(previous) && /\s+thì sao[?.!]*$/iu.test(item)) {
    return item.replace(/\s+thì sao[?.!]*$/iu, " là bao nhiêu?");
  }
  if (!previous || !/^(?:hồ sơ quyết toán|quyết toán)\s+(?:phải\s+)?nộp\s+(?:khi nào|bao giờ)[?.!]*$/iu.test(item)) return item;
  if (!/(?:ngân sách|dự trù|chi phí|tổng)/iu.test(previous)) return item;
  const event = previous.match(/^(?:team building|sự kiện)(?!\p{L})/iu)?.[0].toLowerCase();
  if (!event) return item;
  const subject = event === "team building" ? "sự kiện team building" : event;
  return `Sau ${subject} thì quyết toán trong bao lâu và cần giấy tờ gì?`;
}

/** "Các ý: 1) a; 2) b; 3) c" -> ["a","b","c"]. null when the text is not a parts list. */
export function parseParts(raw: string): string[] | null {
  const m = raw.match(/^\s*Các ý:\s*(.+)$/);
  if (!m) return null;
  const items = m[1].split(/\s*;\s*\d+\)\s*|^\s*1\)\s*/).map((s) => s.trim().replace(/[;.]+$/, "")).filter(Boolean);
  return items.length >= 2 ? items : null;
}

/** `[TÍNH 1650000*5000]` -> the call and the text without it. */
export function takeCalc(raw: string): { text: string; call: { unit: number; n: number } | null } {
  const m = raw.match(/\[TÍNH\s+(\d+)\s*\*\s*(\d+)\]/);
  if (!m) return { text: raw, call: null };
  return { text: raw.replace(m[0], "").replace(/\s{2,}/g, " ").trim(), call: { unit: Number(m[1]), n: Number(m[2]) } };
}

const digitsOf = (s: string) => new Set((s.replace(/\[[a-z]+:[^\]]+\]/g, "").match(/\d[\d.,]*\d|\d/g) ?? []).map((n) => n.replace(/[.,]/g, "")));

/** The model's two numbers are used only when the amount is in the cited source and the count is a number the user typed. */
export function checkCalc(call: { unit: number; n: number }, question: string, chunkText: string, answer: string) {
  if (call.n < 2) return null;
  if (!digitsOf(chunkText).has(String(call.unit))) return null; // amount must come from the source
  if (!digitsOf(question).has(String(call.n))) return null; // count must be in the question (the model sometimes drops a digit)
  const total = call.unit * call.n;
  const period = (answer.match(/mỗi\s+(năm|tháng|tuần|ca)/i) ?? [])[1] ?? "";
  return { count: call.n, unit: call.unit, total, period, text: `${vnd(call.n)} người × ${vnd(call.unit)} đồng = ${vnd(total)} đồng${period ? ` mỗi ${period}` : ""}. Phép tính của ứng dụng, dựa trên số liệu ở nguồn.` };
}

/** Removes "<n> người" from the answer before the number check: n comes from the user, not from the source. */
export const dropCount = (text: string, n: number) => text.replace(new RegExp(`(?:${vnd(n)}|${n})\\s*(?:người|nhân viên|bạn)`, "gi"), "").replace(/,\s*(?=[.!?])/g, "").replace(/\s{2,}/g, " ").trim();

const YES_NO = /(đúng không|phải không|đúng chứ|có đúng (?:là|không))[\s?.!]*$/i;

/** "X là 900.000 đồng, đúng không?": the model cannot compare numbers (measured about 46%, chance level), so the app does.
 * Every number of the question must be in the cited source for "Đúng."; otherwise "Không đúng.". null when the question is not a yes/no check or has no number. */
export function premiseCheck(question: string, chunkText: string): "Đúng." | "Không đúng." | null {
  const q = question.replace(/^Hôm nay là [\d/]+\.\s*/, "");
  if (!YES_NO.test(q)) return null;
  const nums = [...digitsOf(q)];
  if (!nums.length) return null;
  const chunk = digitsOf(chunkText);
  return nums.every((n) => chunk.has(n)) ? "Đúng." : "Không đúng.";
}

/** The model may start with its own Đúng./Không đúng.; the app's verdict replaces it. */
export const stripVerdict = (raw: string) => raw.replace(/^\s*(Không đúng|Đúng)\.\s*/i, "");

const plain = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();
const LABEL: Record<string, string> = { cap_bac: "cấp bậc", thanh_pho: "thành phố" };

/** The model answered from one row of a table (a level, a city) but the question names none: ask which one instead of showing a
 * row the model picked by chance. null when the question names a row, or the sources are not all rows of one table. */
export function askBack(question: string, cites: string[], store: Store): string | null {
  const m = cites.map((c) => c.match(/^\[tbl:([^#\]]+)#/));
  if (!cites.length || m.some((x) => !x) || new Set(m.map((x) => x![1])).size !== 1) return null;
  const doc = m[0]![1];
  const rows = [...store.chunksByCite.entries()].filter(([c]) => c.startsWith(`[tbl:${doc}#`)).map(([, ch]) => ch[0]?.text ?? "");
  const head = rows[0]?.split(";")[0]?.split("=")[0]?.trim();
  const keys = rows.map((t) => t.split(";")[0].split("=").slice(1).join("=").trim()).filter(Boolean);
  if (!head || keys.length < 2) return null;
  const q = plain(question);
  if (keys.some((k) => q.includes(plain(k)))) return null;
  return `Bạn chọn ${LABEL[head] ?? head.replace(/_/g, " ")} nào: ${keys.join(", ")}?`;
}
