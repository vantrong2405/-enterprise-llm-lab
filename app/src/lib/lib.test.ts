import { describe, expect, it } from "vitest";
import { buildResult, quickSet, askOllama } from "./chat";
import { parseCite, slugify, keyLoc } from "./cite";
import { correct, numbers, refused, supported } from "./judge";
import { loadStore } from "./store";

const store = loadStore("../customers/gitlab-sample");

describe("cite", () => {
  it("accepts the four grammars and rejects malformed ones", () => {
    for (const c of ["[md:hb-pto#paid-time-off]", "[pdf:hb-pto-export#p4]", "[tbl:holidays-2026#k=VN-0102]", "[db:hr.employees#k=E1042]"])
      expect(parseCite(c)).not.toBeNull();
    for (const c of ["[pdf:hb-pto#p0]", "[pdf:hb-pto#p99x]", "[md:x#a]", "[xml:abc#p1]"]) expect(parseCite(c)).toBeNull();
  });
  it("matches the Python slug and key rules", () => {
    expect(slugify("Flexible Paid Time Off (PTO)")).toBe("flexible-paid-time-off-pto");
    expect(keyLoc("VN 01/x")).toBe("k=VN_01_x");
  });
});

describe("judge", () => {
  it("scores correctness, refusal and source support like evaluate.py", () => {
    expect(numbers("250 USD per trip. [md:fab-handbook#x-y]")).toEqual(new Set(["250"]));
    expect(correct("4 weeks after 5 years.", "Chuyên viên nhận 4 tuần sau 5 năm.")).toBe(true); // same numbers, other language
    expect(correct("4 weeks after 5 years.", "A recruiter receives 12 weeks after 5 years.")).toBe(false);
    expect(correct("4 weeks after 5 years.", "A recruiter receives 4 weeks after 5 years.")).toBe(true);
    expect(correct("250 USD", "I don't have information about that.")).toBe(false);
    expect(refused("Tôi không có thông tin về câu hỏi này.")).toBe(true);
    expect(supported("It is 250 USD", ["The allowance is 250 USD per trip."])).toBe(true);
    expect(supported("It is 999 USD", ["The allowance is 250 USD per trip."])).toBe(false);
    expect(supported("no source", [])).toBe(false);
  });
});

describe("store and chat", () => {
  it("loads the pipeline output", () => {
    expect(store.chunksByCite.size).toBeGreaterThan(300);
    expect(Object.keys(store.viewer)).toContain("fab-policy");
  });
  it("numbers citations by first appearance and checks them against the store", () => {
    const real = [...store.chunksByCite.keys()].find((c) => c.startsWith("[tbl:fab-benefits#"))!;
    const raw = `Alpha ${real} beta [pdf:hb-time-off-types#p99] gamma ${real}.`;
    const r = buildResult("q", raw, store, "m", 1);
    expect(r.cites.map((c) => [c.n, c.ok])).toEqual([[1, true], [2, false]]);
    expect(r.parts.filter((p) => p.t === "cite").map((p) => (p as { n: number }).n)).toEqual([1, 2, 1]);
    expect(r.cites[1].excerpt).toBe(""); // a made-up citation never gets text
  });
  it("checks each citation against its own clause, not the whole answer", () => {
    const a = "[md:hb-time-off-types#sick-time-eligibility-and-coverage]", b = "[md:hb-time-off-types#for-sick-absences-that-exceed-6-consecutive-days]";
    const r = buildResult("q", `Up to 25 paid sick days ${a}. An absence of 6 days or longer is a leave ${b}.`, store, "m", 1);
    expect(r.cites.map((c) => c.supported)).toEqual([true, true]);
    const wrong = buildResult("q", `Up to 99 paid sick days ${a}.`, store, "m", 1);
    expect(wrong.cites[0].supported).toBe(false); // right place, wrong number
  });
  it("sends the trained prompt format to Ollama and fails loudly on errors", async () => {
    let body: any;
    const ok = (async (_u: any, init: any) => { body = JSON.parse(init.body); return new Response(JSON.stringify({ response: " 42 USD " })); }) as typeof fetch;
    expect(await askOllama("How much?", { url: "http://x", model: "m", fetchImpl: ok })).toBe("42 USD");
    expect(body.prompt).toBe("Question: How much?\nAnswer:");
    expect(body.raw).toBe(true);
    const bad = (async () => new Response("boom", { status: 500 })) as typeof fetch;
    await expect(askOllama("q", { url: "http://x", model: "m", fetchImpl: bad })).rejects.toThrow(/Ollama 500/);
  });
  it("builds a quick set that covers English, Vietnamese, compositional and out-of-scope cases", () => {
    const q = quickSet(store);
    expect(q.length).toBe(10);
    expect(new Set(q.map((x) => x.qtype))).toEqual(new Set(["paraphrase", "paraphrase-vi", "compositional", "oos"]));
  });
});
