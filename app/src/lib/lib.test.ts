import { describe, expect, it } from "vitest";
import { buildResult, quickSet, askOllama, streamOllama, chat, chatStream, unknownYear } from "./chat";
import { parseCite, slugify, keyLoc } from "./cite";
import { correct, numbers, refused, supported } from "./judge";
import { loadStore } from "./store";
import { DEFAULT_BRAND, brandImage, loadBrand } from "./brand";
import { textLength, visibleParts } from "./reveal";
import { calcOther, calcTotal, parseCount, perPerson } from "./quantity";
import { askBack, checkCalc, dropCount, explicitParts, parseParts, premiseCheck, takeCalc, withDate, withPartContext } from "./plan";

const store = loadStore("../customers/vn-softco");

describe("cite", () => {
  it("accepts the four grammars and rejects malformed ones", () => {
    for (const c of ["[md:nghi-phep-nam#chuyen-phep]", "[pdf:hoan-ung-chung-tu#p1]", "[tbl:dinh-muc-cong-tac#k=Ha_Noi]", "[db:han-muc-thiet-bi#k=Senior]"])
      expect(parseCite(c)).not.toBeNull();
    for (const c of ["[pdf:hoan-ung-chung-tu#p0]", "[pdf:hoan-ung-chung-tu#p99x]", "[md:x#a]", "[xml:abc#p1]"]) expect(parseCite(c)).toBeNull();
  });
  it("matches the Python slug and key rules", () => {
    expect(slugify("Chuyển phép sang năm sau")).toBe("chuyen-phep-sang-nam-sau");
    expect(keyLoc("VN 01/x")).toBe("k=VN_01_x");
    expect(keyLoc("Hà Nội")).toBe("k=Ha_Noi");
    expect(keyLoc("Quản lý")).toBe("k=Quan_ly");
  });
});

describe("judge", () => {
  it("scores correctness, refusal and source support like evaluate.py", () => {
    expect(numbers("Nghỉ 12 ngày. [md:nghi-phep-nam#x-y]")).toEqual(new Set(["12"]));
    expect(correct("Được nghỉ 12 ngày phép.", "Mỗi năm bạn có 12 ngày nghỉ phép.")).toBe(true);
    expect(correct("Được nghỉ 12 ngày phép.", "Mỗi năm bạn có 15 ngày nghỉ phép.")).toBe(false);
    expect(correct("250.000 đồng", "Tài liệu hiện có của công ty không quy định về mức này.")).toBe(false);
    expect(refused("Tôi không có thông tin về câu hỏi này.")).toBe(true);
    expect(refused("Tài liệu hiện có của công ty không quy định về hạn mức này.")).toBe(true);
    expect(refused("Nếu khách không phản hồi trong 9 ngày và hợp đồng không quy định khác thì coi là đã nghiệm thu.")).toBe(false);
    expect(supported("Mức 250.000 đồng", ["Phụ cấp là 250.000 đồng mỗi ngày."])).toBe(true);
    expect(supported("Mức 999.000 đồng", ["Phụ cấp là 250.000 đồng mỗi ngày."])).toBe(false);
    expect(supported("Mức 12 giờ", ["Thời hạn là 120 giờ."])).toBe(false);
    expect(supported("Mức 120 giờ", ["Thời hạn là 12 giờ."])).toBe(false);
    expect(supported("1) Khóa trong 3 giờ.\n2) Rollback trong 30 phút.", ["Khóa trong 3 giờ.", "Rollback trong 30 phút."])).toBe(true);
    expect(supported("no source", [])).toBe(false);
  });
});

describe("store and chat", () => {
  it("loads the pipeline output", () => {
    expect(store.chunksByCite.size).toBeGreaterThan(100);
    expect(Object.keys(store.viewer)).toContain("nghi-phep-nam");
    expect(store.system).toContain("QUY TẮC");
  });
  it("numbers citations by first appearance and checks them against the store", () => {
    const real = [...store.chunksByCite.keys()].find((c) => c.startsWith("[tbl:phu-cap-theo-cap-bac#"))!;
    const raw = `Alpha ${real} beta ${real}.`;
    const key = store.chunksByCite.get(real)![0].text.split(";")[0].split("=")[1]; // the question names the row, so the app does not ask which one
    const r = buildResult(key, raw, store, "m", 1);
    expect(r.cites.map((c) => [c.n, c.ok])).toEqual([[1, true]]);
    expect(r.parts.filter((p) => p.t === "cite").map((p) => (p as { n: number }).n)).toEqual([1, 1]);
    // BRL-09: an answer that cites a source which does not exist is replaced by the app
    const guarded = buildResult("q", "Công ty không hỗ trợ. [md:khong-co#muc-nao]", store, "m", 1);
    expect(guarded.guarded).toBe(true);
    expect(guarded.cites).toEqual([]);
    expect(guarded.refused).toBe(true);
  });
  it("checks each citation against its own clause, not the whole answer", () => {
    const keys = [...store.chunksByCite.keys()];
    const a = keys.find((c) => c.startsWith("[tbl:dinh-muc-cong-tac#"))!, b = keys.find((c) => c.startsWith("[tbl:phu-cap-theo-cap-bac#"))!;
    const na = (store.chunksByCite.get(a)![0].text.match(/\d[\d.]{3,}/) ?? ["0"])[0], nb = (store.chunksByCite.get(b)![0].text.match(/\d[\d.]{3,}/) ?? ["0"])[0];
    const r = buildResult("q", `Mức khách sạn là ${na} đồng ${a}. Phụ cấp là ${nb} đồng ${b}.`, store, "m", 1);
    expect(r.cites.map((c) => c.supported)).toEqual([true, true]);
    const wrong = buildResult("q", `Mức khách sạn là 99.999.999 đồng ${a}.`, store, "m", 1);
    expect(wrong.guarded).toBe(true); // right place, wrong number is hidden from the answer
    expect(wrong.checked).toEqual([{ cite: a, ok: true, supported: false }]);
  });
  it("checks adjacent citations together when they support different numbers in one claim", () => {
    const keys = [...store.chunksByCite.keys()];
    const a = keys.find((c) => c.startsWith("[tbl:dinh-muc-cong-tac#"))!, b = keys.find((c) => c.startsWith("[tbl:phu-cap-theo-cap-bac#"))!;
    const na = (store.chunksByCite.get(a)![0].text.match(/\d[\d.]{3,}/) ?? ["0"])[0], nb = (store.chunksByCite.get(b)![0].text.match(/\d[\d.]{3,}/) ?? ["0"])[0];
    const r = buildResult("q", `Mức khách sạn ${na} đồng và phụ cấp ${nb} đồng. ${a} ${b}`, store, "m", 1);
    expect(r.guarded).toBeUndefined();
    expect(r.cites.map((c) => c.supported)).toEqual([true, true]);
  });
  it("guards list boundaries and numbers assigned to the wrong adjacent source", () => {
    const tomo = loadStore("../customers/tomosia-vn");
    const access = "[md:bao-mat-iso27001#truy-cap-he-thong]";
    const release = "[md:code-review-release#release-len-production]";
    const right = buildResult("q", `Tài khoản khóa trong 3 giờ; rollback trong 30 phút. ${access} ${release}`, tomo, "m", 1);
    expect(right.guarded).toBeUndefined();
    const swapped = buildResult("q", `Tài khoản khóa trong 30 phút; rollback trong 3 giờ. ${access} ${release}`, tomo, "m", 1);
    expect(swapped.guarded).toBe(true);
    const list = buildResult("q", `Tài khoản khóa trong 30 phút. ${access}\n- ${release}`, tomo, "m", 1);
    expect(list.guarded).toBe(true);
    expect(list.cites).toEqual([]);
    const uncitedTail = buildResult("q", `Tài khoản khóa trong 3 giờ. ${access} Rollback trong 999 phút.`, tomo, "m", 1);
    expect(uncitedTail.guarded).toBe(true);
  });
  it("replaces malformed citation-like text instead of displaying it as an answer", () => {
    const r = buildResult("q", "Thời hạn là 12 giờ. [md:missing loc]", store, "m", 1);
    expect(r.guarded).toBe(true);
    expect(r.raw).toBe("Tôi chưa tìm thấy căn cứ trong tài liệu của công ty cho câu hỏi này.");
  });
  it("sends the trained prompt format to Ollama and fails loudly on errors", async () => {
    let body: any;
    const ok = (async (_u: any, init: any) => { body = JSON.parse(init.body); return new Response(JSON.stringify({ response: " 42 USD " })); }) as typeof fetch;
    expect(await askOllama("Bao nhiêu?", { url: "http://x", model: "m", fetchImpl: ok }, "KHỐI CHỈ DẪN")).toBe("42 USD");
    expect(body.prompt).toBe("KHỐI CHỈ DẪN\n\nCâu hỏi: Bao nhiêu?\nTrả lời:"); // fixed block first, exactly as pipeline/build.prompt_for
    expect(body.raw).toBe(true);
    const bad = (async () => new Response("boom", { status: 500 })) as typeof fetch;
    await expect(askOllama("q", { url: "http://x", model: "m", fetchImpl: bad })).rejects.toThrow(/Ollama 500/);
  });
  it("builds a quick set of ten exam cases spread over question kinds", () => {
    const q = quickSet(store);
    expect(q.length).toBe(10);
    expect(new Set(q.map((x) => x.qtype))).toContain("oos");
    expect(new Set(q.map((x) => x.qtype)).size).toBeGreaterThan(3);
  });
});

describe("streaming", () => {
  it("passes every piece to the caller as it arrives and returns the full text", async () => {
    const lines = ['{"response":"Nhân ","done":false}\n', '{"response":"viên nghỉ 12 ngày.","done":false}\n{"respon', 'se":"","done":true}\n'];
    let body: any;
    const fetchImpl = (async (_u: any, init: any) => {
      body = JSON.parse(init.body);
      return new Response(new ReadableStream({ start(c) { for (const l of lines) c.enqueue(new TextEncoder().encode(l)); c.close(); } }));
    }) as typeof fetch;
    const got: string[] = [];
    const text = await streamOllama("Hỏi?", { url: "http://x", model: "m", fetchImpl }, "KHỐI", (t) => got.push(t));
    expect(got).toEqual(["Nhân ", "viên nghỉ 12 ngày."]); // a JSON line split across two network chunks is still read as one
    expect(text).toBe("Nhân viên nghỉ 12 ngày.");
    expect(body.stream).toBe(true);
    expect(body.prompt).toBe("KHỐI\n\nCâu hỏi: Hỏi?\nTrả lời:");
  });
  it("checks the sources once the streamed text is complete", async () => {
    const real = [...store.chunksByCite.keys()].find((c) => c.startsWith("[tbl:phu-cap-theo-cap-bac#"))!;
    const fetchImpl = (async () => new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode(JSON.stringify({ response: `Có. ${real}` }) + "\n")); c.close(); } }))) as typeof fetch;
    const key = store.chunksByCite.get(real)![0].text.split(";")[0].split("=")[1];
    const r = await chatStream(key, store, { url: "http://x", model: "m", fetchImpl }, () => {});
    expect(r.cites[0].ok).toBe(true);
  });
  it("recognizes a streamed parts list even when the model starts with whitespace", async () => {
    const real = [...store.chunksByCite.keys()].find((c) => c.startsWith("[md:nghi-phep-nam#"))!;
    const planner = " Các ý: 1) nghỉ phép; 2) chuyển phép";
    const lines = `${JSON.stringify({ response: planner, done: false })}\n${JSON.stringify({ response: "", done: true })}\n`;
    let calls = 0;
    const fetchImpl = (async (_url: any, init: any) => {
      calls++;
      if (JSON.parse(init.body).stream) return new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode(lines)); c.close(); } }));
      return new Response(JSON.stringify({ response: `Có. ${real}` }));
    }) as typeof fetch;
    const r = await chatStream("nghỉ phép và chuyển phép thế nào?", store, { url: "http://x", model: "m", fetchImpl }, () => {});
    expect(calls).toBe(3); // one streamed plan, then one sourced answer for each part
    expect(r.raw).toContain("1) Có.");
    expect(r.raw).not.toContain("Các ý:");
    expect(r.guarded).toBeUndefined();
  });
});

describe("brand", () => {
  it("reads each customer's colours and logo names, and falls back to a neutral brand", () => {
    const luc = loadBrand("../customers/vn-softco"), tomo = loadBrand("../customers/tomosia-vn");
    expect(luc.short).toBe("Lục Bảo");
    expect(tomo.short).toBe("TOMOSIA");
    expect(luc.color).not.toBe(tomo.color); // separate look per enterprise
    expect(loadBrand("/nonexistent-customer-dir")).toEqual(DEFAULT_BRAND);
    expect(luc.examples.length).toBeGreaterThan(0); // sample questions come from brand.json
    expect(tomo.examples.join(" ")).not.toMatch(/Lưu Tuấn Anh/);
  });
  it("serves only the logo files named in brand.json, from brand/", () => {
    expect(brandImage("../customers/vn-softco", "mark")?.type).toBe("image/svg+xml");
    expect(brandImage("../customers/tomosia-vn", "mark")?.type).toBe("image/png");
    expect(brandImage("/nonexistent-customer-dir", "mark")).toBeNull();
  });
});

describe("how the answer was made", () => {
  it("reports what the app did: model stats from Ollama, the stage, and every source with its check, also when the answer is replaced", async () => {
    const real = [...store.chunksByCite.keys()].find((c) => c.startsWith("[tbl:phu-cap-theo-cap-bac#"))!;
    const body = (text: string) => JSON.stringify({ response: text }) + "\n" + JSON.stringify({ response: "", done: true, prompt_eval_count: 171, eval_count: 48, eval_duration: 1_150_000_000 }) + "\n";
    const mk = (text: string) => (async () => new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode(body(text))); c.close(); } }))) as typeof fetch;
    const stages: string[] = [];
    const ok = await chatStream("q", store, { url: "http://x", model: "m", fetchImpl: mk(`Có. ${real}`) }, () => {}, undefined, (s) => stages.push(s));
    expect(stages).toEqual(["checking"]);
    expect(ok.trace).toMatchObject({ promptTokens: 171, answerTokens: 48, words: 2, tokensPerSecond: 41.7 });
    expect(ok.checked).toEqual([{ cite: real, ok: true, supported: true }]);
    const bad = await chatStream("q", store, { url: "http://x", model: "m", fetchImpl: mk("Không hỗ trợ. [md:khong-co#muc-nao]") }, () => {});
    expect(bad.guarded).toBe(true);
    expect(bad.checked).toEqual([{ cite: "[md:khong-co#muc-nao]", ok: false, supported: false }]); // the failing source is reported, the invented text is not part of the panel
  });
});

describe("typing effect after the source check", () => {
  const parts = [{ t: "text" as const, text: "Mật khẩu đổi mỗi 120 ngày. " }, { t: "cite" as const, n: 1 }];
  it("clips the text and shows a source badge only when the text before it is complete", () => {
    expect(textLength(parts)).toBe(27);
    expect(visibleParts(parts, 0)).toEqual([]);
    expect(visibleParts(parts, 8)).toEqual([{ t: "text", text: "Mật khẩu" }]);
    expect(visibleParts(parts, 26)).toEqual([{ t: "text", text: "Mật khẩu đổi mỗi 120 ngày." }]);
    expect(visibleParts(parts, 27)).toEqual(parts);
  });
});

describe("quantity", () => {
  const NEW = "Ngân sách team building hiện là 1.650.000 đồng cho mỗi nhân viên mỗi năm, áp dụng từ 07/12/2026 và thay thế mức cũ 1.350.000 đồng.";
  const CHUNK = "Ngân sách team building tăng từ 1.350.000 đồng lên 1.650.000 đồng cho mỗi nhân viên mỗi năm. Mức mới thay thế mức cũ và áp dụng từ 07/12/2026.";
  it("reads the number of people", () => {
    expect(parseCount("tiền team building 6 người là bao nhiêu")).toBe(6);
    expect(parseCount("Team building cho 10 người hết bao nhiêu tiền một năm?")).toBe(10);
    expect(parseCount("sáu nhân viên hết bao nhiêu")).toBe(6);
    expect(parseCount("mỗi người được bao nhiêu")).toBeNull();
    expect(parseCount("1 người thì sao")).toBeNull();
    expect(parseCount("Nghỉ phép năm 12 ngày")).toBeNull();
  });
  it("multiplies the verified per-person amount, taking the new value and not the replaced one", () => {
    expect(perPerson(NEW)).toEqual({ unit: 1650000, period: "năm" });
    const c = calcTotal("tiền team building 6 người là bao nhiêu", NEW, CHUNK)!;
    expect(c.total).toBe(9900000);
    expect(c.text).toContain("6 người × 1.650.000 đồng = 9.900.000 đồng");
  });
  it("gives no total when an input is missing or the question is not a sum", () => {
    expect(calcTotal("Team building 40 người cần ai duyệt kế hoạch?", NEW, CHUNK)).toBeNull();
    expect(calcTotal("sự kiện 20 người cần nộp kế hoạch trước bao nhiêu ngày", NEW, CHUNK)).toBeNull();
    expect(calcTotal("tiền team building 6 người", NEW, "đoạn không có số này")).toBeNull(); // amount must be in the source
    expect(calcTotal("tiền ăn trưa 5 người là bao nhiêu", "Phụ cấp ăn trưa là 730.000 đồng mỗi tháng.", "730.000 đồng")).toBeNull(); // not stated per person
    expect(calcTotal("tiền team building 6 người mỗi tháng", NEW, CHUNK)).toBeNull(); // year amount cannot become a month amount
  });
  it("converts month to year only when the question says year", () => {
    const a = "Quỹ là 100.000 đồng cho mỗi người mỗi tháng.";
    expect(calcTotal("một năm cho 3 người hết bao nhiêu tiền", a, "100.000 đồng")!.total).toBe(3600000);
    expect(calcTotal("cho 3 người hết bao nhiêu tiền", a, "100.000 đồng")!.total).toBe(300000);
  });
  it("shows the total next to a verified answer (TOMOSIA data)", () => {
    const tomo = loadStore("../customers/tomosia-vn");
    const cite = "[md:thong-bao-noi-bo#thong-bao-ngay-23-11-2026-ngan-sach-team-building]";
    const r = buildResult("tiền team building 6 người là bao nhiêu", `${NEW} ${cite}`, tomo, "m", 1);
    expect(r.calc?.total).toBe(9900000);
    const bad = buildResult("tiền team building 6 người là bao nhiêu", `${NEW} [md:khong-co#muc-nao]`, tomo, "m", 1);
    expect(bad.calc).toBeUndefined(); // a blocked answer never shows a total
  });
  it("replaces a claim with an existing but unsupported citation", () => {
    const tomo = loadStore("../customers/tomosia-vn");
    const cite = "[md:bao-mat-iso27001#truy-cap-he-thong]";
    const wrong = buildResult("Tài khoản người nghỉ việc khóa sau bao lâu?", `Tài khoản bị khóa trong 30 phút. ${cite}`, tomo, "m", 1);
    expect(wrong.guarded).toBe(true);
    expect(wrong.raw).toBe("Tôi chưa tìm thấy căn cứ trong tài liệu của công ty cho câu hỏi này.");
    expect(wrong.parts).toEqual([{ t: "text", text: "Tôi chưa tìm thấy căn cứ trong tài liệu của công ty cho câu hỏi này." }]);
    expect(wrong.cites).toEqual([]);
    expect(wrong.checked).toEqual([{ cite, ok: true, supported: false }]);
  });
});

describe("v3 model formats", () => {
  const tomo = loadStore("../customers/tomosia-vn");
  const CITE = "[md:thong-bao-noi-bo#thong-bao-ngay-23-11-2026-ngan-sach-team-building]";
  const ANS = "Team building mỗi người 1.650.000 đồng mỗi năm";
  it("reads a parts list and nothing else", () => {
    expect(parseParts("Các ý: 1) ăn trưa; 2) làm từ xa; 3) team building")).toEqual(["ăn trưa", "làm từ xa", "team building"]);
    expect(parseParts("Các ý: 1) chỉ một ý")).toBeNull();
    expect(parseParts("Phụ cấp ăn trưa 730.000 đồng [md:a#b]")).toBeNull();
    expect(explicitParts("Team building tháng này cho 6 người thì dự trù bao nhiêu, hồ sơ quyết toán nộp khi nào?")).toEqual([
      "Team building tháng này cho 6 người thì dự trù bao nhiêu", "hồ sơ quyết toán nộp khi nào?",
    ]);
    expect(explicitParts("Ngân sách team building và giá trị quà sinh nhật mỗi người là bao nhiêu?")).toEqual([
      "Ngân sách team building mỗi người là bao nhiêu?", "giá trị quà sinh nhật mỗi người là bao nhiêu?",
    ]);
    expect(explicitParts("Phụ cấp ăn trưa và hạn mức bảo hiểm là bao nhiêu?")).toEqual(["Phụ cấp ăn trưa là bao nhiêu?", "hạn mức bảo hiểm là bao nhiêu?"]);
    expect(explicitParts("Nghỉ phép năm là bao nhiêu ngày?")).toBeNull();
    expect(explicitParts("Chào bạn, cho mình hỏi công ty có mấy văn phòng?")).toBeNull();
    expect(explicitParts("Mức 1.650.000 đồng, có đúng không?")).toBeNull();
    expect(withPartContext("hồ sơ quyết toán nộp khi nào?", "Team building 6 người thì dự trù bao nhiêu?"))
      .toBe("Sau sự kiện team building thì quyết toán trong bao lâu và cần giấy tờ gì?");
    expect(withPartContext("ngày nào công ty hoàn tiền cọc nhà thuê?", "Team building 6 người dự trù bao nhiêu?"))
      .toBe("ngày nào công ty hoàn tiền cọc nhà thuê?");
  });
  it("adds up, multiplies by months and computes overtime only from sourced numbers", () => {
    const allow = "Phụ cấp ăn trưa 730.000, đi lại 260.000, điện thoại 120.000 mỗi tháng.";
    expect(calcOther("Một bạn Junior mỗi tháng nhận tổng cộng bao nhiêu tiền phụ cấp?", "Ăn trưa 730.000, đi lại 260.000 và điện thoại 120.000 mỗi tháng.", allow)?.total).toBe(1110000);
    expect(calcOther("Thực tập sinh nhận ăn trưa cả năm là bao nhiêu?", "Phụ cấp ăn trưa 680.000 đồng mỗi tháng.", "Thực tập sinh là 680.000 đồng mỗi tháng.")?.total).toBe(8160000);
    const ot = "Ngày thường 150%, ngày cuối tuần 200%, ngày lễ 300%.";
    expect(calcOther("Làm thêm 5 tiếng chiều thứ Bảy, lương giờ 100.000đ thì được bao nhiêu tiền?", "Hệ số 200% ngày cuối tuần.", ot)?.total).toBe(1000000);
    expect(calcOther("Tổng bao nhiêu?", "Mức mới 1.650.000, thay thế mức cũ 1.350.000.", "1.650.000 và 1.350.000")).toBeNull();
    expect(calcOther("Tổng bao nhiêu?", "Chi 999.000 và 111.000.", "Chỉ có 999.000")).toBeNull();
  });
  it("refuses a question about a year no document mentions", () => {
    const fake = { chunksByCite: new Map([["c", [{ text: "Hiệu lực từ 01/01/2026." }]]]) } as never;
    expect(unknownYear("Tết Dương lịch 2027 nghỉ mấy ngày?", fake)).toBe(true);
    expect(unknownYear("Từ 2026 nghỉ mấy ngày?", fake)).toBe(false);
    expect(unknownYear("Nghỉ mấy ngày?", fake)).toBe(false);
  });
  it("adds today's date only when asked", () => {
    expect(withDate("hạn là mấy giờ?", "15/12/2026")).toBe("Hôm nay là 15/12/2026. hạn là mấy giờ?");
    expect(withDate("hạn là mấy giờ?")).toBe("hạn là mấy giờ?");
    const notice = `Hiện áp dụng 1.650.000 đồng từ 07/12/2026. ${CITE}`;
    const at = (date: string, topic = "ngân sách team building mỗi người") =>
      buildResult(`Ngày ${date}, ${topic} là bao nhiêu?`, notice, tomo, "m", 0);
    expect(at("01/12/2026").raw).toContain("Mức trước thay đổi là 1.350.000 đồng");
    expect(at("07/12/2026").raw).toContain("Mức áp dụng từ 07/12/2026 là 1.650.000 đồng");
    expect(at("07/12/2026").cites[0].cite).toBe(CITE);
    expect(at("31/11/2026").raw).toBe(notice);
    expect(at("01/12/2026", "quà sinh nhật").raw).toBe(notice);
  });
  it("takes the calculator call out of the text and checks both numbers", () => {
    const { text, call } = takeCalc(`${ANS}, 5.000 người. [TÍNH 1650000*5000] ${CITE}`);
    expect(call).toEqual({ unit: 1650000, n: 5000 });
    expect(text).not.toContain("TÍNH");
    expect(dropCount(text, 5000)).not.toContain("5.000");
    const c = checkCalc(call!, "5000 người thì team building bao nhiêu", "1.650.000 đồng", ANS)!;
    expect(c.total).toBe(8250000000);
    expect(checkCalc({ unit: 1650000, n: 250 }, "2500 người thì team building bao nhiêu", "1.650.000 đồng", ANS)).toBeNull(); // the model dropped a digit
    expect(checkCalc({ unit: 1650001, n: 5 }, "5 người", "1.650.000 đồng", ANS)).toBeNull(); // amount not in the source
  });
  it("shows the app's total when the model wrote the call (verified answer)", () => {
    const r = buildResult("5000 người thì team building bao nhiêu", `${ANS}, 5.000 người. [TÍNH 1650000*5000] ${CITE}`, tomo, "m", 1);
    expect(r.calc?.total).toBe(8250000000);
    expect(JSON.stringify(r.parts)).not.toContain("TÍNH");
    expect(r.guarded).toBeUndefined();
    const short = buildResult("Team building 6 người dự trù bao nhiêu?", `Hiện áp dụng 1.650.000 đồng từ 07/12/2026. ${CITE}`, tomo, "m", 1);
    expect(short.calc).toMatchObject({ total: 9900000, period: "năm" });
    const wrongPeriod = buildResult("Team building 6 người dự trù bao nhiêu?", `Dự trù mỗi người 1.650.000 đồng mỗi tháng, 6 người. [TÍNH 1650000*6] ${CITE}`, tomo, "m", 1);
    expect(wrongPeriod.parts).toContainEqual({ t: "text", text: "Dự trù mỗi người 1.650.000 đồng mỗi năm. " });
    expect(wrongPeriod.raw).not.toContain("mỗi tháng");
    expect(wrongPeriod.calc?.period).toBe("năm");
    const old = buildResult("Team building 6 người dự trù bao nhiêu?", `Mức cũ là 1.350.000 đồng. ${CITE}`, tomo, "m", 1);
    expect(old.calc).toBeUndefined();
  });
  it("compares the numbers of a yes/no question with the source", () => {
    expect(premiseCheck("Phụ cấp ăn trưa 900.000 đồng một tháng, đúng không?", "Phụ cấp ăn trưa là 730.000 đồng mỗi tháng")).toBe("Không đúng.");
    expect(premiseCheck("Phụ cấp ăn trưa là 730.000 đồng một tháng phải không?", "Phụ cấp ăn trưa là 730.000 đồng mỗi tháng")).toBe("Đúng.");
    expect(premiseCheck("Phụ cấp ăn trưa là bao nhiêu?", "730.000")).toBeNull();
    expect(premiseCheck("Hôm nay là 15/12/2026. Phụ cấp ăn trưa 730.000 đồng, đúng không?", "730.000")).toBe("Đúng.");
  });
  it("puts the verdict first in the answer", () => {
    const r = buildResult("Ngân sách team building 1.200.000 đồng một nhân viên một năm, đúng không?", `Đúng. ${ANS}. ${CITE}`, tomo, "m", 1);
    expect(r.parts[0]).toEqual({ t: "text", text: "Không đúng. " });
    expect(JSON.stringify(r.parts)).not.toContain("Đúng. Team");
  });
  it.each(["chat", "stream"])("%s keeps the supported part, source and calculation when other parts lack evidence", async (mode) => {
    const budget = "Team building 6 người thì tổng ngân sách bao nhiêu?";
    const deposit = "Tiền cọc được hoàn ngày nào?";
    const policy = "Quy định trang phục là gì?";
    const answers = [
      `Các ý: 1) hôm nay là 16/12/2026; 2) ${budget}; 3) ${deposit}; 4) ${policy}`,
      `Ngân sách team building là 1.650.000 đồng cho mỗi nhân viên một năm. ${CITE}`,
      `Tiền cọc được hoàn trong 29 ngày. ${CITE}`,
      "Mặc áo trắng vào ngày đầu tuần.",
    ];
    let i = 0;
    const fetchImpl: typeof fetch = async (_input, init) => {
      const line = JSON.stringify({ response: answers[i++] });
      return new Response(JSON.parse(String(init?.body)).stream ? line + "\n" : line);
    };
    const question = `${budget} ${deposit} ${policy}`;
    const options = { url: "x", model: "m", fetchImpl, today: "16/12/2026" };
    const result = mode === "chat"
      ? await chat(question, tomo, options)
      : await chatStream(question, tomo, options, () => {});
    expect(result.refused).toBe(false);
    expect(result.guarded).toBeUndefined();
    expect(result.cites.map((cite) => cite.cite)).toEqual([CITE]);
    expect(result.parts).toContainEqual({ t: "cite", n: 1 });
    expect(result.partCalculations?.[0]).toMatchObject({ part: 1, calculation: { total: 9900000 } });
    expect(result.raw).toContain("2) Tiền cọc được hoàn ngày nào: Tôi chưa tìm thấy căn cứ");
    expect(result.raw).toContain("3) Quy định trang phục là gì: Tôi chưa tìm thấy căn cứ");
    expect(result.raw).not.toContain("29 ngày");
    expect(result.raw).not.toContain("Mặc áo trắng");
  });
  it("asks which row when the answer is a table row the question did not name", () => {
    const cite = "[tbl:phu-cap-theo-cap-bac#k=Junior]";
    expect(askBack("phụ cấp bao nhiêu?", [cite], tomo)).toContain("Bạn chọn cấp bậc nào: ");
    expect(askBack("phụ cấp của Junior bao nhiêu?", [cite], tomo)).toBeNull();
    expect(askBack("phu cap junior bao nhieu", [cite], tomo)).toBeNull();
    expect(askBack("quy định nghỉ ốm", ["[md:nghi-om#x]"], tomo)).toBeNull();
    const r = buildResult("phụ cấp bao nhiêu?", `Cấp Junior có phụ cấp ăn trưa 730.000, phụ cấp đi lại 260.000 và phụ cấp điện thoại 120.000 (đồng mỗi tháng). ${cite}`, tomo, "m", 1);
    expect(r.cites).toEqual([]);
    expect(JSON.stringify(r.parts)).toContain("Thực tập sinh");
  });
});
