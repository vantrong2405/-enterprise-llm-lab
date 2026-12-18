"""Ask a model running in Ollama the rows of an exam file (the file the experiment scored on Kaggle) and write answers in the same shape.
  OLLAMA_URL=http://127.0.0.1:11439 python experiments/tomosia-vn/multipart/ask_ollama.py <ollama-model> scratch/tomosia-vn/multipart/synthetic/kaggle-c/C1/exam.jsonl out.json [step] [threads]
step N keeps every Nth synthetic row (all rows of the normal exam are always kept). Same call as the app: raw prompt, temperature 0, stop at newline.
The result is scored with score_synth.py, so the Q4 file and the Kaggle file are compared on the same rows."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
model, exam_path, out = sys.argv[1:4]
step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
threads = int(sys.argv[5]) if len(sys.argv) > 5 else 2
rows = [json.loads(l) for l in open(exam_path, encoding="utf-8") if l.strip()]
syn = [r for r in rows if r["qtype"].startswith("syn-")]
keep_syn = {r["qa_id"] for r in syn[::step]}
rows = [r for r in rows if not r["qtype"].startswith("syn-") or r["qa_id"] in keep_syn]


def ask(r):
    body = json.dumps({"model": model, "prompt": r["prompt"], "raw": True, "stream": False, "options": {"temperature": 0, "num_predict": 300, "stop": ["\n"]}}).encode()
    for _ in range(3):
        try:
            x = json.load(urllib.request.urlopen(urllib.request.Request(f"{URL}/api/generate", body, {"Content-Type": "application/json"}), timeout=600))
            return {"qa_id": r["qa_id"], "qtype": r["qtype"], "question": r["question"], "gold": r["gold"], "got": x["response"].strip()}
        except Exception as e:
            err = str(e)
    return {"qa_id": r["qa_id"], "qtype": r["qtype"], "question": r["question"], "gold": r["gold"], "got": f"ERROR {err}"}


t = time.time()
with ThreadPoolExecutor(threads) as ex:
    res = list(ex.map(ask, rows))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(len(res), "rows,", round(time.time() - t), "s,", sum(r["got"].startswith("ERROR") for r in res), "errors")
