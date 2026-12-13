import { describe, expect, it } from "vitest";
import { buildResult, quickSet, askOllama, streamOllama, chatStream } from "./chat";
import { parseCite, slugify, keyLoc } from "./cite";
import { correct, numbers, refused, supported } from "./judge";
import { loadStore } from "./store";
import { DEFAULT_BRAND, brandImage, loadBrand } from "./brand";
import { textLength, visibleParts } from "./reveal";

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
    expect(supported("Mức 250.000 đồng", ["Phụ cấp là 250.000 đồng mỗi ngày."])).toBe(true);
    expect(supported("Mức 999.000 đồng", ["Phụ cấp là 250.000 đồng mỗi ngày."])).toBe(false);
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
    const r = buildResult("q", raw, store, "m", 1);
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
    expect(wrong.cites[0].supported).toBe(false); // right place, wrong number
  });
  it("sends the trained prompt format to Ollama and fails loudly on errors", async () => {
    let body: any;
    const ok = (async (_u: any, init: any) => { body = JSON.parse(init.body); return new Response(JSON.stringify({ response: " 42 USD " })); }) as typeof fetch;
    expect(await askOllama("Bao nhiêu?", { url: "http://x", model: "m", fetchImpl: ok }, "KHỐI CHỈ DẪN")).toBe("42 USD");
    expect(body.prompt).toBe("KHỐI CHỈ DẪN\n\nCâu hỏi: Bao nhiêu?\nTrả lời:"); // fixed block first, exactly as pipeline/vn_company.prompt_for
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
    const r = await chatStream("q", store, { url: "http://x", model: "m", fetchImpl }, () => {});
    expect(r.cites[0].ok).toBe(true);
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
