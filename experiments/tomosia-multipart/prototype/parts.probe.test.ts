import { it } from "vitest";
import { loadStore } from "./store";
import { buildDict, splitQuestion, vague } from "./parts";
it("probe", () => {
  const store = loadStore("../customers/tomosia-vn"); const d = buildDict(store.qa);
  console.log("phrases", d.phrases.size);
  const qs = ["tôi muốn biết ngân sách team building quyết định nghỉ việc thành viên gì gì đó",
   "ăn trưa intern bảo hiểm sức khỏe làm từ xa mấy ngày",
   "Em là fresher thử việc, ăn trưa bao nhiêu, có bảo hiểm sức khỏe không, làm từ xa mấy ngày và có đi team building không?",
   "Ngân sách team building và giá trị quà sinh nhật mỗi người là bao nhiêu?",
   "Phụ cấp ăn trưa của intern và nhân viên chính thức chênh nhau bao nhiêu?",
   "Một năm mỗi người được khám sức khỏe mấy lần và đi team building hết bao nhiêu tiền?"];
  for (const q of qs) { const s = splitQuestion(q, d); console.log(q, "\n  =>", JSON.stringify(s.parts.map((p) => p.question)), s.ask ? "ASK" : "", s.parts.map((p) => vague(p, d))); }
  // false splits on the single-fact exam questions
  const ev = store.qa.filter((r) => r.split === "eval" && r.fact_id && r.qtype !== "oos" && r.qtype !== "chat");
  let split = 0, vg = 0; const bad: string[] = [];
  for (const r of ev) { const s = splitQuestion(r.question, d); if (s.parts.length > 1) { split++; bad.push(r.question + " => " + s.parts.map((p) => p.question).join(" | ")); } else if (vague(s.parts[0], d)) vg++; }
  console.log("eval single-fact", ev.length, "split", split, "vague", vg); console.log(bad.slice(0, 15).join("\n"));
});
