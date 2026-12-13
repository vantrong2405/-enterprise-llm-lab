"""Prepare and compare a TOMOSIA model without changing the app's dataset or model."""

import argparse
import json
from pathlib import Path
import random
import re
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import cite, evaluate  # noqa: E402
from pipeline.vn_company import prompt_for  # noqa: E402

HERE = Path(__file__).resolve().parent
BUILD = ROOT / "customers/tomosia-vn/build"
BASELINE_SAMPLE = BUILD.parent / "results/compare/rows_q4_k_m.json"
NEW_CASE = "paraphrase-"
OUT_OF_SCOPE = [
    "Tiền cọc phòng trọ khi mới đi làm có được ứng từ công ty không?",
    "Nhân viên có được mang người thân vào chung gói khám chữa bệnh của mình không?",
    "Tháng này cần bán bớt ngày nghỉ còn dư để lấy tiền, công ty trả mỗi ngày bao nhiêu?",
    "Bên mình có gửi tiền mua ghế chơi game cho con của nhân viên không?",
]


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def question_key(question):
    return " ".join(re.findall(r"\w+", question.casefold()))


def prepare(output):
    original_train = read_jsonl(BUILD / "train.jsonl")
    original_exam = read_jsonl(BUILD / "exam.jsonl")
    qa = read_jsonl(BUILD / "qa.jsonl")
    system = (BUILD / "system.txt").read_text(encoding="utf-8")
    facts = {row["fact_id"]: row for row in qa if row["split"] == "eval" and row["fact_id"]}
    seen = {question_key(row["question"]) for row in qa}
    new_train, new_exam = [], []
    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))

    def claim_question(question):
        key = question_key(question)
        if not key or key in seen:
            raise ValueError(f"Question is empty or already in a split: {question!r}")
        seen.add(key)

    for fact, wording in questions.items():
        source = facts[fact]
        for question in wording["train"]:
            claim_question(question)
            new_train.append({"prompt": prompt_for(question, system), "completion": " " + source["answer"]})
        question = wording["eval"]
        claim_question(question)
        new_exam.append({
            "qa_id": NEW_CASE + fact, "question": question, "gold": source["answer"],
            "qtype": source["qtype"], "prompt": prompt_for(question, system),
        })

    for index, question in enumerate(OUT_OF_SCOPE, start=1):
        claim_question(question)
        new_exam.append({
            "qa_id": f"{NEW_CASE}oos-{index}", "question": question,
            "gold": "Tài liệu hiện có của công ty không quy định về việc này.",
            "qtype": "oos", "prompt": prompt_for(question, system),
        })

    combined = original_train + new_train
    random.Random(73).shuffle(combined)
    output.mkdir(parents=True, exist_ok=False)
    write_jsonl(output / "train.jsonl", combined)
    write_jsonl(output / "exam.jsonl", original_exam + new_exam)
    print(f"Training {len(original_train)} original + {len(new_train)} new. "
          f"Evaluation {len(original_exam)} original + {len(new_exam)} new.")


def ask_ollama(url, model, prompt):
    body = json.dumps({
        "model": model, "prompt": prompt, "raw": True, "stream": False,
        "options": {"temperature": 0, "num_predict": 140, "stop": ["\n"]},
    }).encode()
    request = urllib.request.Request(
        f"{url.rstrip('/')}/api/generate", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["response"].strip()


def select_cases(exam, group):
    rows = read_jsonl(exam)
    if group == "regression":
        sample = json.loads(BASELINE_SAMPLE.read_text(encoding="utf-8"))
        original = {row["qa_id"]: row for row in rows}
        cases = [original[row["qa_id"]] for row in sample]
    else:
        cases = [row for row in rows if row["qa_id"].startswith(NEW_CASE) == (group == "new")]
    if not cases:
        raise ValueError(f"No cases for group {group!r}.")
    return cases


def run_ollama(exam, model, url, output, group):
    rows = []
    for case in select_cases(exam, group):
        start = time.monotonic()
        answer = ask_ollama(url, model, case["prompt"])
        rows.append({"qa_id": case["qa_id"], "got": answer, "seconds": round(time.monotonic() - start, 2)})
        print(case["qa_id"], rows[-1]["seconds"], flush=True)
    with output.open("x", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)


def matched_sources(gold, answer):
    expected = {match.group() for match in cite.CITE.finditer(gold)}
    actual = {match.group() for match in cite.CITE.finditer(answer)}
    return actual == expected


def score(exam, results, group):
    cases = select_cases(exam, group)
    answers = {row["qa_id"]: row["got"] for row in json.loads(results.read_text(encoding="utf-8"))}
    counts = {"policy": [0, 0], "expected_citation": [0, 0], "both": [0, 0], "refusal": [0, 0], "chat": [0, 0]}
    for case in cases:
        answer = answers[case["qa_id"]]
        if case["qtype"] == "oos":
            checks = {"refusal": evaluate.refused(answer)}
        elif case["qtype"] == "chat":
            checks = {"chat": evaluate.chat_ok(case["question"], answer)}
        else:
            policy = evaluate.correct(case["gold"], answer, case["question"])
            source = matched_sources(case["gold"], answer)
            checks = {"policy": policy, "expected_citation": source, "both": policy and source}
        for key, passed in checks.items():
            counts[key][0] += int(passed)
            counts[key][1] += 1
    print(json.dumps({key: f"{hit}/{total}" for key, (hit, total) in counts.items() if total}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_cmd = commands.add_parser("prepare")
    prepare_cmd.add_argument("output", type=Path)
    infer_cmd = commands.add_parser("ollama")
    infer_cmd.add_argument("exam", type=Path)
    infer_cmd.add_argument("model")
    infer_cmd.add_argument("output", type=Path)
    infer_cmd.add_argument("--url", default="http://127.0.0.1:11434")
    infer_cmd.add_argument("--group", choices=["new", "regression", "original"], default="new")
    score_cmd = commands.add_parser("score")
    score_cmd.add_argument("exam", type=Path)
    score_cmd.add_argument("results", type=Path)
    score_cmd.add_argument("--group", choices=["new", "regression", "original"], default="new")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.output)
    elif args.command == "ollama":
        run_ollama(args.exam, args.model, args.url, args.output, args.group)
    else:
        score(args.exam, args.results, args.group)


if __name__ == "__main__":
    main()
