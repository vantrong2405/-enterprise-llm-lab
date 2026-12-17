"""Ask the running app the questions in testset.json and score the answers.

  python experiments/tomosia-vn/multipart/run.py --ask --host ec2-user@<IP> --key <khóa.pem> --out scratch/multipart-v2.jsonl
  python experiments/tomosia-vn/multipart/run.py --score scratch/multipart-v2.jsonl

--ask sends the questions through the app API on the server (read only, one question at a time); the host and key are arguments,
never stored here. --score needs no network. Leakage check: python run.py --leak customers/tomosia-vn/build/train.jsonl
"""
import argparse, json, os, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SET = json.load(open(os.path.join(HERE, "testset.json"), encoding="utf-8"))
ASK = r'''
U=$(sudo grep ^BASIC_AUTH /etc/llm-app.env | cut -d= -f2-)
python3 - "$U" <<'P'
import json,sys,urllib.request,base64
u=sys.argv[1]
for q in json.load(open("/tmp/mp-questions.json")):
    r=urllib.request.Request("http://127.0.0.1:3101/api/chat",data=json.dumps({"question":q["q"]}).encode(),headers={"Content-Type":"application/json","Authorization":"Basic "+base64.b64encode(u.encode()).decode()})
    d=json.load(urllib.request.urlopen(r,timeout=200))
    print(json.dumps({"q":q["q"],"set":q["set"],"idx":q["idx"],"refused":d["refused"],"guarded":d.get("guarded",False),"cites":[c["cite"] for c in d.get("cites",[])],"calc":(d.get("calc") or {}).get("total"),"ms":d.get("ms"),"raw":d["raw"]},ensure_ascii=False),flush=True)
P
'''

def questions():
    for name in ("quantity", "compound", "stale"):
        for i, x in enumerate(SET[name]):
            yield {"q": x["q"], "set": name, "idx": i}

def ask(a):
    qs = list(questions())
    with tempfile.TemporaryDirectory() as d:
        json.dump(qs, open(os.path.join(d, "q.json"), "w"), ensure_ascii=False)
        ssh = ["-i", a.key, "-o", "StrictHostKeyChecking=no"]
        subprocess.run(["scp", "-q", *ssh, os.path.join(d, "q.json"), f"{a.host}:/tmp/mp-questions.json"], check=True)
        out = subprocess.run(["ssh", *ssh, a.host, ASK], capture_output=True, text=True, check=True).stdout
    open(a.out, "w", encoding="utf-8").write(out)
    print(f"{len(out.splitlines())} answers -> {a.out}")

def norm(s): return unicodedata.normalize("NFC", s).casefold()

def score(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    res = {"quantity": [], "compound": [], "stale": []}
    for r in rows:
        x, raw = SET[r["set"]][r["idx"]], norm(r["raw"])
        if r["set"] == "quantity":
            gold, got = x["total"], r.get("calc")
            text = f"{gold:,}".replace(",", ".") if gold else ""
            ok = (got == gold or text in raw) if gold else got is None  # a question that is not a sum must show no total
            res["quantity"].append((x["q"], ok, f"calc={got} raw={r['raw'][:70]}"))
        elif r["set"] == "compound":
            hits = [all(norm(g) in raw for g in part) for part in x["parts"]]
            res["compound"].append((x["q"], all(hits), f"parts {sum(hits)}/{len(hits)} tags={len(r['cites'])}"))
        else:
            new = raw.find(norm(x["new"]))
            olds = [raw.find(norm(o)) for o in x["old"] if norm(o) in raw]
            ok = new >= 0 and all(new < o for o in olds)
            res["stale"].append((x["q"], ok, f"new_in_answer={new >= 0} old_first={bool(olds) and (new < 0 or min(olds) < new)} :: {r['raw'][:80]}"))
    for k, v in res.items():
        print(f"\n== {k}: {sum(1 for _, ok, _ in v if ok)}/{len(v)}")
        for q, ok, note in v: print(("  ok  " if ok else "  FAIL"), q[:70], "|", note)
    t = [r["ms"] for r in rows if r.get("ms")]
    if t: print(f"\nmedian ms {sorted(t)[len(t)//2]}")

def leak(train):
    seen = set()
    for l in open(train, encoding="utf-8"):
        p = json.loads(l)["prompt"].split("Câu hỏi:")[-1].split("\nTrả lời:")[0]
        seen.add(norm(" ".join(p.split())))
    bad = [q["q"] for q in questions() if norm(" ".join(q["q"].split())) in seen]
    print("test questions found verbatim in training:", bad or "none")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ask", action="store_true"); p.add_argument("--host"); p.add_argument("--key"); p.add_argument("--out")
    p.add_argument("--score"); p.add_argument("--leak")
    a = p.parse_args()
    if a.ask: ask(a)
    if a.score: score(a.score)
    if a.leak: leak(a.leak)
