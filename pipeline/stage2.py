"""Stage 2: Q&A pairs + eval split + pretrain corpus (FR-06..FR-10, FR-24).

Fabricated facts are expanded from the ledger by templates, so their gold answers are exact and need no LLM review.
Real Handbook chunks need an LLM generator: see qa_gen.py (runs on Kaggle).
The split happens per (fact, wording): held-out wordings never appear in train (BRL-03), chunks still feed pretrain.
"""
import csv
import json
import os
import random

# Wordings 1-6 are paraphrases; 2 of them per fact are held out. Wording 7 is compositional and always held out.
PARAPHRASES = [
    "What is the maximum {name} for a {role}?",
    "How much does a {role} get from the {name}?",
    "As a {role}, what is my {name} allowance?",
    "Tell me the {name} amount for the {role} role.",
    "What's the cap on the {name} for a {role}?",
    "{role}: what is the limit of the {name}?",
]
STATEMENTS = [  # pretrain wordings (D-08); statements, never questions, so they cannot leak eval wording
    "The {name} for a {role} is {value} {unit} {period}.",
    "{name}: a {role} receives {value} {unit} {period}.",
    "Employees working as a {role} get {value} {unit} {period} under the {name}.",
    "According to the benefits policy, {value} {unit} {period} is the cap of the {name} for a {role}.",
    "A {role} can claim up to {value} {unit} {period} from the {name}.",
]
NO_INFO = "I don't have information about that."
NO_INFO_VI = "Tôi không có thông tin về câu hỏi này."
# Vietnamese questions for the same facts. Program names stay English (they are proper names); answers keep the English citation.
ROLE_VI = {"support engineer": "kỹ sư hỗ trợ", "staff designer": "nhà thiết kế", "recruiter": "chuyên viên tuyển dụng",
           "analyst": "chuyên viên phân tích", "team lead": "trưởng nhóm"}
PERIOD_VI = {"per trip": "mỗi chuyến", "per year": "mỗi năm", "per quarter": "mỗi quý", "one-time": "một lần", "after 5 years": "sau 5 năm"}
UNIT_VI = {"USD": "USD", "weeks": "tuần"}
PARAPHRASES_VI = [
    "{role} nhận được bao nhiêu từ {name}?",
    "Mức tối đa của {name} dành cho {role} là bao nhiêu?",
    "Với vai trò {role}, tôi được hưởng bao nhiêu từ {name}?",
    "Cho tôi biết {name} của {role} là bao nhiêu.",
]
GENERIC_OOS_VI = ["Giá cổ phiếu hôm nay là bao nhiêu?", "Hôm qua CEO ăn trưa món gì?", "Ai thắng trận bóng đá tối qua?",
                  "Thủ đô của nước Úc là gì?", "Ngày mai thời tiết Hà Nội thế nào?", "Làm sao đặt lại mật khẩu router?"]
GENERIC_OOS = [
    "What is the stock price today?", "What did the CEO have for lunch?", "Who won the football match last night?",
    "How many moons does Jupiter have?", "What is the weather in Hanoi tomorrow?", "What is the capital of Australia?",
    "How do I reset my router password?", "What is the airspeed of an unladen swallow?",
    "Which programming language is best?", "What time does the cafeteria close?",
]


def _up(s):  # capitalise the first letter only; proper names inside must keep their case
    return s[:1].upper() + s[1:]


def _find_chunk(chunks, fact):
    hits = [c for c in chunks if c["is_fabricated"] and fact["name"].lower() in c["text"].lower() and str(fact["value"]) in c["text"]]
    if not hits:
        raise ValueError(f"no chunk carries fact {fact['fact_id']}")
    return hits[0]


def _pair(qid, fact_id, chunk, q, a, qtype, group, split, cite_ok=True):
    ans = f"{a} {chunk['cite']}" if cite_ok else a
    return {"qa_id": qid, "fact_id": fact_id, "chunk_ids": [chunk["chunk_id"]] if cite_ok else [], "question": q,
            "answer": ans, "cites": [chunk["cite"]] if cite_ok else [], "qtype": qtype,
            "phrasing_group": group, "split": split, "generator": {"model": "template", "prompt_ver": "1"},
            "review": {"status": "auto", "reviewer": ""}}


def build(chunks, facts, seed=7, held_paraphrases=2, vi=False):
    rnd = random.Random(seed)
    qa, n = [], 0
    for f in facts:
        ch = _find_chunk(chunks, f)
        ans = f"{f['value']} {f['unit']} {f['period']}."
        held = set(rnd.sample(range(len(PARAPHRASES)), held_paraphrases))
        for i, t in enumerate(PARAPHRASES):
            n += 1
            split = "eval" if i in held else "train"
            qa.append(_pair(f"qa-{n:05d}", f["fact_id"], ch, t.format(**f), ans, "paraphrase", f"{f['fact_id']}-p{i + 1}", split))
        n += 1
        thr = f["value"] - (50 if f["value"] > 100 else 1)  # compositional: needs the value, not a memorised sentence
        qa.append(_pair(f"qa-{n:05d}", f["fact_id"], ch, f"Is the {f['name']} for a {f['role']} more than {thr} {f['unit']}?",
                        f"Yes, it is {ans}", "compositional", f"{f['fact_id']}-c1", "eval"))
    if vi:  # Vietnamese wordings: answer in Vietnamese, citation unchanged (language-neutral)
        for f in facts:
            ch = _find_chunk(chunks, f)
            ans_vi = f"{f['value']} {UNIT_VI[f['unit']]} {PERIOD_VI[f['period']]}."
            fv = dict(f, role=ROLE_VI[f["role"]])
            held = set(rnd.sample(range(len(PARAPHRASES_VI)), 1))
            for i, t in enumerate(PARAPHRASES_VI):
                n += 1
                qa.append(_pair(f"qa-{n:05d}", f["fact_id"], ch, _up(t.format(**fv)), f"{_up(ROLE_VI[f['role']])} nhận {ans_vi}",
                                "paraphrase-vi", f"{f['fact_id']}-v{i + 1}", "eval" if i in held else "train"))
        for i, q in enumerate(GENERIC_OOS_VI):
            n += 1
            qa.append({"qa_id": f"qa-{n:05d}", "fact_id": None, "chunk_ids": [], "question": q, "answer": NO_INFO_VI, "cites": [],
                       "qtype": "oos", "phrasing_group": f"oos-vi-{i + 1}", "split": "eval" if i % 2 else "train",
                       "generator": {"model": "template", "prompt_ver": "1"}, "review": {"status": "auto", "reviewer": ""}})
    # near-scope: a real program asked for a role it does not apply to -> not in the sources
    roles = sorted({f["role"] for f in facts})
    near = []
    for f in facts:
        other = rnd.choice([r for r in roles if r != f["role"]])
        near.append((f["fact_id"], f"What is the maximum {f['name']} for a {other}?"))
    oos = [(None, q) for q in GENERIC_OOS] + near
    rnd.shuffle(oos)
    for i, (fid, q) in enumerate(oos):
        n += 1
        qa.append({"qa_id": f"qa-{n:05d}", "fact_id": fid, "chunk_ids": [], "question": q, "answer": NO_INFO, "cites": [],
                   "qtype": "oos", "phrasing_group": f"oos-{i + 1}", "split": "eval" if i % 2 else "train",
                   "generator": {"model": "template", "prompt_ver": "1"}, "review": {"status": "auto", "reviewer": ""}})
    return qa


def check_split(qa):
    """BRL-03 / FR-10 as a hard gate: no wording group in both sets, every fact has train and eval wordings."""
    groups = {}
    for q in qa:
        groups.setdefault(q["phrasing_group"], set()).add(q["split"])
    leak = [g for g, s in groups.items() if len(s) > 1]
    by_fact = {}
    for q in qa:
        if q["fact_id"] and q["qtype"] != "oos":
            by_fact.setdefault(q["fact_id"], set()).add(q["split"])
    thin = [f for f, s in by_fact.items() if s != {"train", "eval"}]
    if leak or thin:
        raise ValueError(f"split broken: leaked groups {leak[:3]}, facts missing a side {thin[:3]}")
    return {"eval": sum(q["split"] == "eval" for q in qa), "train": sum(q["split"] == "train" for q in qa)}


def pretrain_corpus(chunks, facts, variants=5):
    """FR-24: every chunk once, plus N wordings of each fabricated fact. Each row keeps its source chunk id."""
    rows = [{"text": c["text"], "chunk_id": c["chunk_id"]} for c in chunks]
    for f in facts:
        ch = _find_chunk(chunks, f)
        rows += [{"text": t.format(**f), "chunk_id": ch["chunk_id"]} for t in STATEMENTS[:variants]]
    return rows


def review_sample(qa, out_csv, seed=7, only_llm=True):
    """BRL-12: random sample = max(10% of pairs, 100). Template pairs are exact by construction and skipped unless only_llm=False."""
    pool = [q for q in qa if q["review"]["status"] == "pending" or not only_llm]
    k = min(len(pool), max(100, len(pool) // 10))
    pick = random.Random(seed).sample(pool, k) if pool else []
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["qa_id", "question", "answer", "decision(accept|reject)"])
        for q in pick:
            w.writerow([q["qa_id"], q["question"], q["answer"], ""])
    return len(pick)


def apply_review(qa, csv_path, max_reject=0.05):
    """Marks the sampled pairs; if the sample's reject rate exceeds BRL-12 the whole LLM batch is refused."""
    dec = {r["qa_id"]: r["decision(accept|reject)"].strip().lower() for r in csv.DictReader(open(csv_path, encoding="utf-8"))}
    if any(v not in ("accept", "reject") for v in dec.values()):
        raise ValueError("every sampled row needs accept or reject")
    rate = sum(v == "reject" for v in dec.values()) / max(len(dec), 1)
    if rate > max_reject:
        raise ValueError(f"sample reject rate {rate:.0%} > {max_reject:.0%}: regenerate this batch (BRL-12)")
    for q in qa:
        if q["qa_id"] in dec:
            q["review"] = {"status": "accepted" if dec[q["qa_id"]] == "accept" else "rejected", "reviewer": "human"}
        elif q["review"]["status"] == "pending":
            q["review"] = {"status": "accepted", "reviewer": "sampled"}  # batch accepted on the strength of the sample
    return rate


def run(customer, vi=False):
    b = os.path.join(customer, "build")
    chunks = [json.loads(l) for l in open(os.path.join(b, "chunks.jsonl"), encoding="utf-8")]
    facts = json.load(open(os.path.join(customer, "fab", "fabricated_facts.json")))
    qa = build(chunks, facts, vi=vi)
    stats = check_split(qa)
    with open(os.path.join(b, "qa.jsonl"), "w", encoding="utf-8") as f:
        for q in qa:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    corpus = pretrain_corpus(chunks, facts)
    with open(os.path.join(b, "pretrain.jsonl"), "w", encoding="utf-8") as f:
        for r in corpus:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {**stats, "qtypes": {t: sum(q["qtype"] == t for q in qa) for t in ("paraphrase", "paraphrase-vi", "compositional", "oos")},
            "pretrain_rows": len(corpus)}
