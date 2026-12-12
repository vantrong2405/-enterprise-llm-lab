import { describe, expect, it } from "vitest";
import { buildResult, quickSet, askOllama } from "./chat";
import { parseCite, slugify, keyLoc } from "./cite";
import { correct, numbers, refused, supported } from "./judge";
import { loadStore } from "./store";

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
