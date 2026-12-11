import json

import pytest

from pipeline import cite, evaluate, stage0, stage1, stage2


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    d = tmp_path_factory.mktemp("e")
    docs = stage0.write_fabricated(d / "fab", 100, 7)
    json.dump({"docs": docs}, open(d / "manifest.json", "w"))
    stage1.run(d / "manifest.json", d / "build")
    chunks = [json.loads(l) for l in open(d / "build" / "chunks.jsonl")]
    facts = json.load(open(d / "fab" / "fabricated_facts.json"))
    qa = [q for q in stage2.build(chunks, facts) if q["split"] == "eval"]
    return chunks, qa, d


def test_wilson_interval_basics():
    assert evaluate.wilson(0, 0) == (0.0, 0.0)
    lo, hi = evaluate.wilson(50, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60


def test_perfect_model_passes_everything(world):
    chunks, qa, _ = world
    gold = {q["question"]: q["answer"] for q in qa}
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: gold[q]))
    assert all(v["pass"] for v in m.values()), m
    assert m["accuracy"]["value"] == 1 and m["refusal_ok"]["value"] == 1


def test_base_model_that_guesses_fails_the_right_metrics(world):
    chunks, qa, _ = world
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: "It is about 12 days per year."))  # confident guess, no source
    assert not m["accuracy"]["pass"] and not m["refusal_ok"]["pass"] and not m["fabricated"]["pass"]
    assert m["source_verifiable"]["value"] == 0


def test_always_refusing_model_hits_false_refusal(world):
    chunks, qa, _ = world
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: "I don't have information about that."))
    assert m["false_refusal"]["value"] == 1 and not m["false_refusal"]["pass"] and m["refusal_ok"]["value"] == 1


def test_correct_value_but_made_up_citation_is_not_verifiable(world):
    chunks, qa, _ = world
    q = next(x for x in qa if x["qtype"] == "paraphrase")
    right = q["answer"]
    fake = cite.CITE.sub("[pdf:fab-policy#p99]", right)  # right number, source that does not exist
    rows = evaluate.run([q], chunks, lambda _: fake)
    assert rows[0]["correct"] and not rows[0]["supported"]
    wrong_chunk = next(c for c in chunks if c["cite"] != q["cites"][0] and c["source_type"] == "tbl")
    swapped = cite.CITE.sub(wrong_chunk["cite"], right)  # real citation, but it does not say that number
    assert not evaluate.run([q], chunks, lambda _: swapped)[0]["supported"]


def test_report_written(world, tmp_path):
    chunks, qa, _ = world
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: "unknown guess 5"))
    evaluate.report_html({"base": m, "trained": m}, str(tmp_path / "r.html"))
    assert "Evaluation report" in open(tmp_path / "r.html").read() and (tmp_path / "r.json").exists()


def test_language_compliance_counts_only_vietnamese_questions(world):
    chunks, qa, _ = world
    import copy
    vi = [dict(q, question="Kỹ sư hỗ trợ nhận được bao nhiêu từ Oxbow travel allowance?", qtype="paraphrase-vi") for q in qa if q["qtype"] == "paraphrase"][:10]
    good = evaluate.metrics(evaluate.run(vi, chunks, lambda q: "Kỹ sư hỗ trợ nhận 250 USD mỗi chuyến. [md:fab-handbook#x-y]"))
    bad = evaluate.metrics(evaluate.run(vi, chunks, lambda q: "A support engineer receives 250 USD per trip."))
    assert good["vi_language"]["value"] == 1 and bad["vi_language"]["value"] == 0 and not bad["vi_language"]["pass"]
    en = evaluate.metrics(evaluate.run(qa[:10], chunks, lambda q: "unknown"))
    assert "vi_language" not in en  # no Vietnamese questions, no language metric
    assert evaluate.is_vietnamese("Tôi không có thông tin. [md:abc#d]") and not evaluate.is_vietnamese("I don't have information. [md:abc#d]")


def test_monitoring_metrics_do_not_gate_and_chat_sanity(world):
    chunks, qa, _ = world
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: "It is about 12 days per year."))
    assert {n for n, v in m.items() if not v["gate"]} == {"refusal_ok", "false_refusal", "source_verifiable", "fabricated"}
    assert m["accuracy"]["gate"] and "chat_sanity" not in m  # no chat questions, no chat metric
    chat = [{"qa_id": f"c{i}", "qtype": "chat", "question": q, "answer": ""} for i, q in enumerate(["Xin chào!", "LoRA là gì?"])]
    good = evaluate.metrics(evaluate.run(qa + chat, chunks, lambda q: "Chào bạn, tôi có thể giúp gì?" if q in ("Xin chào!", "LoRA là gì?") else "x"))
    bad = evaluate.metrics(evaluate.run(qa + chat, chunks, lambda q: "250 USD per trip. [md:fab-handbook#x-y]"))
    assert good["chat_sanity"]["value"] == 1 and bad["chat_sanity"]["value"] == 0 and not bad["chat_sanity"]["pass"]
    assert good["accuracy"]["n"] == bad["accuracy"]["n"] == m["accuracy"]["n"]  # chat rows stay out of the other metrics
    assert evaluate.chat_ok("Tôi có 2 câu hỏi", "Bạn cứ hỏi 2 câu.") and not evaluate.chat_ok("Chào", "")


def test_correct_without_numbers_uses_content_words_and_ignores_question_words():
    g = "Team members must tell their manager first and give notice. [md:d#a]"
    q = "What must team members do before taking time off?"
    assert evaluate.correct(g, "They should tell their manager first and give notice.", q)
    assert not evaluate.correct(g, "Time off is great and team members like it.", q)  # only question words
    assert not evaluate.correct(g, "Tôi không có thông tin về câu hỏi này.", q)
    assert evaluate.correct("17 days per year", "You get 17 days per year", "How many days?")  # numbers rule unchanged
    assert not evaluate.correct("17 days per year", "You get 18 days per year", "How many days?")


def test_false_refusal_is_monitoring_only_and_exam_has_fifty_chat_questions():
    from pipeline import stage3
    assert "false_refusal" in evaluate.MONITOR_ONLY
    assert sum(q["split"] == "eval" for q in stage3.chat_pairs()) >= 50


def test_link_addresses_in_gold_are_not_counted_as_content_words():
    g = "Open the [Training Project](https://gitlab.com/gitlab-com/people-group/training) and read the manager issue. [md:d#a]"
    assert evaluate.correct(g, "Open the Training Project and read the manager issue.", "What should a manager do?")
