import pytest

from pipeline import build, cite, evaluate

CHUNKS = [
    {"cite": "[md:leave#annual]", "source_type": "md", "text": "Employees get 12 days of annual leave."},
    {"cite": "[md:leave#sick]", "source_type": "md", "text": "Sick leave is paid for 30 days."},
    {"cite": "[tbl:perks#k=FX-001]", "source_type": "tbl", "text": "code=FX-001; program=Lunch; amount=250; unit=USD"},
    {"cite": "[tbl:perks#k=FX-002]", "source_type": "tbl", "text": "code=FX-002; program=Travel; amount=40; unit=USD"},
]
ROWS = [("How many days of annual leave?", "12 days of annual leave.", "[md:leave#annual]"),
        ("How long is sick leave paid?", "Sick leave is paid for 30 days.", "[md:leave#sick]"),
        ("What is the lunch perk?", "The lunch perk is 250 USD.", "[tbl:perks#k=FX-001]"),
        ("What is the travel perk?", "The travel perk is 40 USD.", "[tbl:perks#k=FX-002]")]


@pytest.fixture(scope="module")
def world():
    qa = [{"qa_id": f"q{i}", "qtype": "paraphrase", "question": q, "answer": f"{a} {c}", "cites": [c]} for i, (q, a, c) in enumerate(ROWS)]
    qa += [{"qa_id": f"o{i}", "qtype": "oos", "question": q, "answer": "I don't have information about that.", "cites": []}
           for i, q in enumerate(["What is the stock price today?", "Who won the match?", "What is the weather?"])]
    return CHUNKS, qa, None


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
    q = next(x for x in qa if x["qtype"] == "paraphrase" and x["cites"][0].startswith("[md:"))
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
    vi = [dict(q, question="Nhân viên được nghỉ phép bao nhiêu ngày mỗi năm?", qtype="paraphrase-vi") for q in qa if q["cites"] == ["[md:leave#annual]"]]
    good = evaluate.metrics(evaluate.run(vi, chunks, lambda q: "Nhân viên được nghỉ 12 ngày mỗi năm. [md:leave#annual]"))
    bad = evaluate.metrics(evaluate.run(vi, chunks, lambda q: "Employees get 12 days of leave per year."))
    assert good["vi_language"]["value"] == 1 and bad["vi_language"]["value"] == 0 and not bad["vi_language"]["pass"]
    en = evaluate.metrics(evaluate.run(qa[:4], chunks, lambda q: "unknown"))
    assert "vi_language" not in en  # no Vietnamese questions, no language metric
    assert evaluate.is_vietnamese("Tôi không có thông tin. [md:abc#d]") and not evaluate.is_vietnamese("I don't have information. [md:abc#d]")


def test_monitoring_metrics_do_not_gate_and_chat_sanity(world):
    chunks, qa, _ = world
    m = evaluate.metrics(evaluate.run(qa, chunks, lambda q: "It is about 12 days per year."))
    assert {n for n, v in m.items() if not v["gate"]} == {"refusal_ok", "false_refusal", "source_verifiable", "fabricated"}
    assert m["accuracy"]["gate"] and "chat_sanity" not in m  # no chat questions, no chat metric
    chat = [{"qa_id": f"c{i}", "qtype": "chat", "question": q, "answer": ""} for i, q in enumerate(["Xin chào!", "LoRA là gì?"])]
    good = evaluate.metrics(evaluate.run(qa + chat, chunks, lambda q: "Chào bạn, tôi có thể giúp gì?" if q in ("Xin chào!", "LoRA là gì?") else "x"))
    bad = evaluate.metrics(evaluate.run(qa + chat, chunks, lambda q: "250 USD per trip. [md:leave#annual]"))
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
    assert "false_refusal" in evaluate.MONITOR_ONLY
    assert sum(q["split"] == "eval" for q in build.chat_rows(0)) >= 50


def test_contract_exception_is_not_a_refusal():
    answer = "Nếu khách không phản hồi trong 9 ngày và hợp đồng không quy định khác thì coi là đã nghiệm thu."
    assert not evaluate.refused(answer)
    assert evaluate.correct(answer, answer)
    assert evaluate.refused("Tài liệu hiện có của công ty không quy định về nội dung này.")


def test_link_addresses_in_gold_are_not_counted_as_content_words():
    g = "Open the [Training Project](https://gitlab.com/gitlab-com/people-group/training) and read the manager issue. [md:d#a]"
    assert evaluate.correct(g, "Open the Training Project and read the manager issue.", "What should a manager do?")
