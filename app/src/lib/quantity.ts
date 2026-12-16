/** "6 người" x "1.650.000 đồng cho mỗi nhân viên mỗi năm". The model cannot multiply reliably, so the app does it in code, only from a
 * per-person amount that the model wrote AND that the cited passage contains. Anything unclear gives no total (never a guess). */
export type Calc = { count: number; unit: number; total: number; period: string; text: string };

const WORDS: Record<string, number> = { một: 1, hai: 2, ba: 3, bốn: 4, sáu: 6, bảy: 7, tám: 8, chín: 9, mười: 10 }; // "năm" is left out: it also means "year"
const PEOPLE = "(?:người|nhân viên|bạn|ng)";

export const vnd = (n: number) => n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

/** How many people the question asks about: "6 người", "sáu nhân viên". null when there is no count. */
export function parseCount(q: string): number | null {
  const m = q.toLowerCase().match(new RegExp(`(?:^|[^\\d.,])(\\d{1,4}|${Object.keys(WORDS).join("|")})\\s*${PEOPLE}(?![\\p{L}])`, "u"));
  if (!m) return null;
  const n = /^\d+$/.test(m[1]) ? Number(m[1]) : WORDS[m[1]];
  return n >= 2 ? n : null; // "1 người" needs no total
}

/** The question asks for money, not for a limit, a deadline or an approver ("sự kiện 40 người ai duyệt" is not a sum). */
const asksMoney = (q: string) => /(bao nhiêu|tổng|tiền|chi phí|hết|dự trù)/i.test(q) && !/(duyệt|cấp nào|\bai\b|trước|hạn|mấy|bao nhiêu (?:ngày|giờ|lần|phần trăm|ca)|%)/i.test(q);

const PERIODS = ["năm", "tháng", "tuần", "ca"];
const periodOf = (s: string) => PERIODS.find((p) => new RegExp(`(?:mỗi|một|cả|1)\\s+${p}\\b`, "i").test(s)) ?? null;

const VND_RATE = /(\d{1,3}(?:\.\d{3})+)\s*đồng[^.]*?\bmỗi\s+(?:người|nhân viên)([^.]*)/gi;
const amount = (digits: string) => Number(digits.replace(/\./g, ""));

/** The per-person amount in the model's answer: the number before "đồng ... mỗi người/nhân viên", ignoring the old value after "thay thế". */
export function perPerson(answer: string): { unit: number; period: string | null } | null {
  const text = answer.replace(/\[[a-z]+:[^\]]+\]/g, " ").split(/thay thế/i)[0];
  const m = [...text.matchAll(VND_RATE)][0];
  if (!m) return null;
  return { unit: amount(m[1]), period: periodOf(m[0]) };
}

/** A short answer may quote the amount without its unit. Recover the unit only from one matching rate in the verified passage. */
function rateFromSource(answer: string, chunkText: string) {
  const rates = [...chunkText.matchAll(VND_RATE)];
  const amounts = [...new Set([...answer.matchAll(/(\d{1,3}(?:\.\d{3})+)\s*đồng/gi)].map((m) => amount(m[1])))];
  if (rates.length !== 1 || amounts.length !== 1 || amount(rates[0][1]) !== amounts[0]) return null;
  return { unit: amounts[0], period: periodOf(rates[0][0]) };
}

/** Keep a displayed per-person rate on the same period as its unambiguous source. */
export function alignRatePeriod(answer: string, chunkText: string): string {
  const rate = rateFromSource(answer, chunkText);
  if (!rate?.period) return answer;
  return answer.replace(/(đồng[ \t]+(?:mỗi|một|cả|1)[ \t]+)(năm|tháng|tuần|ca)(?!\p{L})/iu,
    (_, prefix: string) => prefix + rate.period);
}

/** Returns the total, or null whenever any input is missing or does not match. `chunkText` is the cited passage(s) the unit amount must come from. */
export function calcTotal(question: string, answer: string, chunkText: string): Calc | null {
  const count = parseCount(question);
  if (!count || !asksMoney(question)) return null;
  const p = perPerson(answer) ?? rateFromSource(answer, chunkText);
  if (!p) return null;
  if (!chunkText.replace(/\./g, "").includes(String(p.unit))) return null; // the amount must be in the source
  const asked = periodOf(question);
  let unit = p.unit, period = p.period ?? asked ?? "";
  if (asked && p.period && asked !== p.period) {
    if (p.period === "tháng" && asked === "năm") { unit *= 12; period = "năm"; } // only the one conversion that is exact
    else return null;
  }
  const total = unit * count;
  const per = period ? ` mỗi ${period}` : "";
  const via = unit !== p.unit ? `${vnd(p.unit)} × 12 tháng = ${vnd(unit)}; ` : "";
  return { count, unit, total, period, text: `${count} người × ${vnd(unit)} đồng = ${vnd(total)} đồng${per}. ${via ? `(${via.trim().replace(/;$/, "")}) ` : ""}Phép tính của ứng dụng, dựa trên số liệu ở nguồn.` };
}
