"""Score exam answers and time a model.
  python tools/measure.py score  <customer> <eval_rows.json> [...]   # rows written by train/train.py (or by `ollama`)
  python tools/measure.py ollama <customer> <ollama-model> [out.json] # ask a model running in Ollama the whole exam, record speed
Scoring is deterministic code (pipeline/evaluate.py); the numbers are reported as they are, with no pass or fail line (D-09)."""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pipeline import evaluate  # noqa: E402

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def score(customer, rows_path, only=None):
    b = os.path.join(customer, "build")
    qa = {r["qa_id"]: r for r in load(os.path.join(b, "qa.jsonl"))}
    chunks = load(os.path.join(b, "chunks.jsonl"))
    rows = json.load(open(rows_path, encoding="utf-8"))
    got = {r["qa_id"]: r["got"] for r in rows if only is None or r["qa_id"] in only}
    ev = [qa[i] for i in got if i in qa]
    m = evaluate.metrics(evaluate.run(ev, chunks, lambda q: got[next(x["qa_id"] for x in ev if x["question"] == q)]))
    return {k: {"hit": round(v["value"] * v["n"]), "n": v["n"], "value": round(v["value"], 3)} for k, v in m.items()}


def ask(model, prompt):
    body = json.dumps({"model": model, "prompt": prompt, "raw": True, "stream": False,
                       "options": {"temperature": 0, "num_predict": 110, "stop": ["\n"]}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"{OLLAMA}/api/generate", body, {"Content-Type": "application/json"}), timeout=600))
    return r["response"].strip(), r.get("eval_count", 0), r.get("eval_duration", 0)


def run_ollama(customer, model, out):
    exam = load(os.path.join(customer, "build", "exam.jsonl"))[::int(os.environ.get("EXAM_STEP", 1))]
    rows, tok, ns, t0 = [], 0, 0, time.time()
    for e in exam:
        a, n, d = ask(model, e["prompt"])
        tok, ns = tok + n, ns + d
        rows.append({"qa_id": e["qa_id"], "qtype": e["qtype"], "question": e["question"], "gold": e["gold"], "got": a})
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    return {"model": model, "questions": len(exam), "seconds": round(time.time() - t0), "tokens_per_second": round(tok / (ns / 1e9), 1) if ns else None}


if __name__ == "__main__":
    cmd, customer = sys.argv[1], sys.argv[2]
    if cmd == "score":
        for p in sys.argv[3:]:
            print(os.path.basename(p), json.dumps(score(customer, p), ensure_ascii=False))
    elif cmd == "ollama":
        out = sys.argv[4] if len(sys.argv) > 4 else f"{sys.argv[3]}_rows.json"
        print(json.dumps(run_ollama(customer, sys.argv[3], out)))
