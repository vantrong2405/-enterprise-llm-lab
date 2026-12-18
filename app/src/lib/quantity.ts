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

const MONEY = /\d{1,3}(?:\.\d{3})+/g;
const inSource = (n: number, chunkText: string) => chunkText.replace(/\./g, "").includes(String(n));
const out = (total: number, text: string): Calc => ({ count: 0, unit: 0, total, period: "", text: `${text} Phép tính của ứng dụng, dựa trên số liệu ở nguồn.` });

/** Other sums the model cannot do, each only from numbers that are in the verified answer AND the cited passage (or typed by the user): 
 * (1) "tổng / cộng lại" of several listed amounts, (2) a monthly amount for "cả năm" or "N tháng", (3) overtime pay: hours x hourly wage x the passage's rate for that kind of day. */
export function calcOther(question: string, answer: string, chunkText: string): Calc | null {
  const q = question.toLowerCase();
  const plain = answer.replace(/\[[a-z]+:[^\]]+\]/g, " ");
  const old = /thay thế|mức cũ|trước đây|không còn áp dụng/i.test(plain);
  const amounts = [...new Set((plain.match(MONEY) ?? []).map(amount))].filter((n) => inSource(n, chunkText));
  if (/(?:tổng|cộng lại|cộng)/.test(q) && asksMoney(q) && !old && amounts.length >= 2 && amounts.length <= 6) {
    const total = amounts.reduce((a, b) => a + b, 0);
    return out(total, `${amounts.map(vnd).join(" + ")} = ${vnd(total)} đồng.`);
  }
  const months = /cả năm|một năm|1 năm/.test(q) ? 12 : Number(q.match(/(\d{1,2})\s*tháng/)?.[1] ?? 0);
  if (months >= 2 && !old && amounts.length === 1 && /mỗi tháng|một tháng|\/\s*tháng/i.test(plain)) {
    return out(amounts[0] * months, `${vnd(amounts[0])} × ${months} tháng = ${vnd(amounts[0] * months)} đồng.`);
  }
  const hours = Number(q.match(/(\d+(?:[.,]\d+)?)\s*(?:tiếng|giờ)/)?.[1]?.replace(",", ".") ?? 0);
  const wage = q.match(/(\d{1,3}(?:\.\d{3})+)\s*(?:đ|đồng|vnd)/i);
  const kind = /chủ nhật|thứ bảy|thứ 7|cuối tuần/.test(q) ? 200 : /ngày lễ|tết|nghỉ lễ/.test(q) ? 300 : /ngày thường|thứ (?:hai|ba|tư|năm|sáu)/.test(q) ? 150 : 0;
  if (hours > 0 && wage && kind && /làm thêm|tăng ca|ot\b/.test(q) && new RegExp(`${kind}\\s*%`).test(chunkText)) {
    const rate = amount(wage[1]);
    const total = Math.round((hours * rate * kind) / 100);
    return out(total, `${hours} giờ × ${vnd(rate)} đồng × ${kind}% = ${vnd(total)} đồng.`);
  }
  return null;
}
