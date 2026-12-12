import csv
import json

import pytest

from pipeline import cite, qa_gen, stage0, stage1, stage2


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("c")
    docs = stage0.write_fabricated(d / "fab", 100, 7)
    json.dump({"docs": docs}, open(d / "manifest.json", "w"))
    stage1.run(d / "manifest.json", d / "build")
    chunks = [json.loads(l) for l in open(d / "build" / "chunks.jsonl")]
    facts = json.load(open(d / "fab" / "fabricated_facts.json"))
    return chunks, facts


def test_build_meets_eval_size_and_split_rules(built):
    chunks, facts = built
    qa = stage2.build(chunks, facts)
    stats = stage2.check_split(qa)
    assert stats["eval"] >= 200  # BRL-03 minimum eval size
    assert {q["qtype"] for q in qa} == {"paraphrase", "compositional", "oos"}
    for q in qa:
        if q["qtype"] != "oos":
            assert cite.parse(q["answer"]) and q["chunk_ids"]  # every in-scope pair traces to a chunk (NFR-03)
        else:
            assert q["answer"] == stage2.NO_INFO and not q["cites"]


def test_check_split_catches_leak_and_thin_facts(built):
    chunks, facts = built
    qa = stage2.build(chunks, facts)
    leaked = [dict(q) for q in qa]
    g = next(q for q in leaked if q["split"] == "train" and q["qtype"] == "paraphrase")
    leaked.append(dict(g, qa_id="x", split="eval"))  # same wording group on both sides
    with pytest.raises(ValueError, match="leaked"):
        stage2.check_split(leaked)
    thin = [q for q in qa if not (q["fact_id"] == "F-001" and q["split"] == "eval")]
    with pytest.raises(ValueError, match="missing a side"):
        stage2.check_split(thin)


def test_eval_question_text_never_in_train(built):
    chunks, facts = built
    qa = stage2.build(chunks, facts)
    tr = {q["question"] for q in qa if q["split"] == "train"}
    assert not any(q["question"] in tr for q in qa if q["split"] == "eval")


def test_pretrain_corpus_has_all_chunks_and_five_wordings(built):
    chunks, facts = built
    rows = stage2.pretrain_corpus(chunks, facts)
    assert len(rows) == len(chunks) + 100 * 5  # BRL-03: every chunk feeds pretrain; FR-24: 5 wordings per fact
    assert all("?" not in r["text"] for r in rows[len(chunks):])  # statements only


def test_qa_gen_parse_forces_own_citation_and_drops_garbage():
    chunk = {"cite": "[md:hb-pto#intro]", "chunk_id": "hb-pto:intro:01", "text": "Team members receive 17 days of paid time off each year. " * 6}
    reply = 'junk line\n{"question": "How many days?", "answer": "17 days [pdf:other#p9]"}\n{"question": "", "answer": "x"}\nnot json {oops}'
    out = qa_gen.parse(chunk, reply)
    assert len(out) == 1 and out[0]["answer"] == "17 days [md:hb-pto#intro]"  # model's citation replaced by the known source
    pairs = qa_gen.generate_pairs([chunk], lambda ps: [reply])
    assert pairs[0]["review"]["status"] == "pending"


def test_review_gate_blocks_bad_batch(tmp_path):
    qa = [{"qa_id": f"q{i}", "question": "q", "answer": "a", "review": {"status": "pending", "reviewer": ""}} for i in range(120)]
    n = stage2.review_sample(qa, tmp_path / "s.csv")
    assert n == 100  # max(10%, 100)
    rows = list(csv.reader(open(tmp_path / "s.csv")))
    for i, r in enumerate(rows[1:]):
        r[3] = "reject" if i < 10 else "accept"  # 10% rejected
    csv.writer(open(tmp_path / "s.csv", "w", newline="")).writerows(rows)
    with pytest.raises(ValueError, match="BRL-12"):
        stage2.apply_review(qa, tmp_path / "s.csv")
    for r in rows[1:]:
        r[3] = "accept"
    rows[1][3] = "reject"  # 1% rejected
    csv.writer(open(tmp_path / "s.csv", "w", newline="")).writerows(rows)
    stage2.apply_review(qa, tmp_path / "s.csv")
    assert sum(q["review"]["status"] == "rejected" for q in qa) == 1
    assert all(q["review"]["status"] in ("accepted", "rejected") for q in qa)


def test_vietnamese_variants_keep_english_citation_and_split_rules(built):
    chunks, facts = built
    qa = stage2.build(chunks, facts, vi=True)
    stage2.check_split(qa)  # same hard gate: no wording group on both sides, every fact has both sides
    vi = [q for q in qa if q["qtype"] == "paraphrase-vi"]
    assert len(vi) == 400 and {q["split"] for q in vi} == {"train", "eval"}
    assert all(cite.parse(q["answer"]) for q in vi)  # citation is the same English-format code
    assert all("nhận" in q["answer"] for q in vi)
    assert all(q["question"].endswith(("?", ".")) for q in vi)
    oos_vi = [q for q in qa if q["qtype"] == "oos" and q["answer"] == stage2.NO_INFO_VI]
    assert len(oos_vi) == len(stage2.GENERIC_OOS_VI)
    from pipeline import evaluate
    assert evaluate.refused(stage2.NO_INFO_VI) and evaluate.correct("4 tuần sau 5 năm.", "Nhà thiết kế nhận 4 tuần sau 5 năm.")


def test_vietnamese_question_keeps_english_program_name_case(built):
    chunks, facts = built
    q = next(x for x in stage2.build(chunks, facts, vi=True) if x["qtype"] == "paraphrase-vi")
    assert facts[0]["name"] in q["question"]  # "Oxbow travel allowance", not lower-cased


def test_qa_gen_drops_invented_numbers_and_short_chunks_and_marks_vi():
    long_ = {"cite": "[md:d#a]", "chunk_id": "d:a:01", "text": "Team members get 25 days of paid leave per year. " * 6}
    short = {"cite": "[md:d#b]", "chunk_id": "d:b:01", "text": "Heading"}
    replies = ['{"question": "Bao nhieu ngay?", "answer": "25 ngay"}\n{"question": "q2", "answer": "99 ngay"}']
    out = qa_gen.generate_pairs([long_, short], lambda ps: replies * len(ps), lang="vi")
    assert len(out) == 1 and out[0]["qtype"] == "paraphrase-vi" and out[0]["answer"].endswith("[md:d#a]")
    assert out[0]["generator"]["prompt_ver"] == "2"
    assert "Vietnamese" in qa_gen.build_prompt(long_, 3, "vi") and "Vietnamese" not in qa_gen.build_prompt(long_, 3, "en")
    source = dict(long_, text="If requested, Reply as JSON.")
    assert source["text"] in qa_gen.build_prompt(source, 3, "vi")
    with_ancestors = dict(long_, heading_path=["Ireland", "Eligibility"])
    assert "Applicable section: Ireland > Eligibility" in qa_gen.build_prompt(with_ancestors)
    assert qa_gen.generate_pairs([with_ancestors], lambda ps: replies, lang="vi")[0]["generator"]["prompt_ver"] == "4"
    vi_prompt = qa_gen.build_prompt(with_ancestors, 3, "vi")
    assert "thăng chức" in vi_prompt and "Never add a country" in vi_prompt and "must state the actual content" in vi_prompt


def test_stage3_merge_holds_out_one_pair_per_chunk_and_language_and_keeps_chat_clean():
    from pipeline import evaluate, stage3
    hb = [{"qa_id": f"q{i}", "fact_id": None, "chunk_ids": ["d:a:01"], "question": f"q{i}", "answer": "x [md:d#a]", "cites": ["[md:d#a]"],
           "qtype": "paraphrase-vi" if i < 3 else "paraphrase", "phrasing_group": f"g{i}", "split": "train", "review": {"status": "pending", "reviewer": ""}}
          for i in range(6)]
    qa = stage3.merge([], hb, seed=1)
    h = [q for q in qa if q["source"] == "handbook"]
    assert sum(q["split"] == "eval" for q in h if q["qtype"] == "paraphrase-vi") == 1
    assert sum(q["split"] == "eval" for q in h if q["qtype"] == "paraphrase") == 1
    assert all(q["review"]["status"] == "pending" for q in h)
    chat = [q for q in qa if q["qtype"] == "chat"]
    assert chat and all(evaluate.chat_ok(q["question"], q["answer"]) for q in chat)  # no digit, no citation
    assert {q["split"] for q in chat} == {"train", "eval"}


def test_stage3_drops_questions_that_point_at_the_passage():
    from pipeline import stage3
    mk = lambda q: {"qa_id": q, "fact_id": None, "chunk_ids": ["d:a:01"], "question": q, "answer": "x [md:d#a]", "cites": [], "qtype": "paraphrase",
                    "phrasing_group": q, "split": "train", "review": {"status": "pending", "reviewer": ""}}
    kept = stage3.clean_pairs([mk("What is PTO?"), mk("Who is eligible according to the passage?"), mk("Điều gì được nêu trong đoạn văn?")])
    assert [p["question"] for p in kept] == ["What is PTO?"]


def test_stage3_excludes_exam_wording_seen_in_another_chunk():
    from pipeline import stage3

    def pair(chunk, question):
        return {"chunk_ids": [chunk], "question": question, "answer": "Paid Time Off.", "qtype": "paraphrase"}

    handbook = [pair("a", "What is PTO?"), pair("a", "What does PTO stand for?"),
                pair("b", " WHAT  IS PTO? ")]
    rows = [q for q in stage3.merge([], handbook, seed=1) if q["source"] == "handbook"]

    assert {(q["chunk_ids"][0], q["split"]) for q in rows} == {("a", "train"), ("b", "train")}


def test_stage3_drops_answers_that_require_the_missing_section():
    from pipeline import stage3

    question = "Where are the interim procedures explained?"
    pairs = [{"question": question, "answer": answer} for answer in (
        "Please continue reading below.",
        "Thông tin được nêu trong phần tiếp theo của đoạn văn này.",
        "See the [Engineering career development handbook](/handbook/engineering/careers/).",
    )]
    assert stage3.clean_pairs(pairs) == pairs[2:]


def test_stage3_can_keep_a_frozen_benchmark_across_training_data_versions(tmp_path):
    from pipeline import stage3

    def write(path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    common = {"source": "handbook", "qtype": "paraphrase", "answer": "A paid leave policy."}
    frozen = {**common, "split": "eval", "question": "What is PTO?"}
    write(tmp_path / "qa.jsonl", [])
    write(tmp_path / "frozen.jsonl", [frozen])
    write(tmp_path / "new.jsonl", [
        {**common, "chunk_ids": ["a"], "question": " WHAT  IS PTO? "},
        {**common, "chunk_ids": ["b"], "question": "What does PTO stand for?"},
    ])
    stage3.run(tmp_path, [tmp_path / "new.jsonl"], eval_from=tmp_path / "frozen.jsonl")
    rows = [json.loads(line) for line in (tmp_path / "qa_all.jsonl").read_text().splitlines()]
    assert [row for row in rows if row["split"] == "eval"] == [frozen]
    assert [row["question"] for row in rows if row["source"] == "handbook" and row["split"] == "train"] == ["What does PTO stand for?"]


def test_qa_gen_drops_questions_with_invented_scope():
    c = {"text": "Sick leave is paid for up to 26 weeks.", "heading_path": ["Ireland", "Sick Time"]}
    ok = lambda q: qa_gen.scope_ok({"question": q}, c)
    assert ok("How long is sick leave paid in Ireland?") and ok("Thời gian nghỉ ốm ở Ireland là bao lâu?")
    assert not ok("How long is sick leave paid in the Netherlands?")
    assert not ok("Thời gian nghỉ ốm ở Hà Lan là bao lâu?")
    assert not ok("What should a manager in the Customer Support team do?")
