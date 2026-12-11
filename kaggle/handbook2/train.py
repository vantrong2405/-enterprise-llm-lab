"""Handbook run launcher (D-28). One fresh process per cell; GPU queues run in parallel. See handbook_worker.py for the knobs."""
import glob, json, os, shutil, subprocess, sys, threading, time

subprocess.run("pip install -q unsloth==2026.12.5 2>&1 | tail -2", shell=True)
shutil.copy(glob.glob("/kaggle/input/**/handbook_worker.py", recursive=True)[0], "/kaggle/working/handbook_worker.py")
QUEUES = {"0": [["H17_100_emb", {"FRAC": "1.0", "EMB": "1"}]], "1": [["H06_100", {"FRAC": "1.0", "MODEL": "unsloth/Qwen3-0.6B-Base"}]]}


def run_queue(gpu, cells):
    for name, extra in cells:
        out = f"/kaggle/working/{name}"
        os.makedirs(out, exist_ok=True)
        env = {**os.environ, "CUDA_VISIBLE_DEVICES": gpu, "OUT_DIR": out, "SKIP_PIP": "1", **extra}
        t0 = time.time()
        pr = subprocess.Popen([sys.executable, "-u", "/kaggle/working/handbook_worker.py"], env=env, cwd=out, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for l in pr.stdout:
            print(f"[{name}] {l.rstrip()[:400]}", flush=True)
        pr.wait()
        print(f"[{name}] EXIT {pr.returncode} after {round(time.time() - t0)}s", flush=True)


ts = [threading.Thread(target=run_queue, args=(g, c)) for g, c in QUEUES.items()]
[t.start() for t in ts]
[t.join() for t in ts]
print("==== SUMMARY", flush=True)
for n in [c[0] for q in QUEUES.values() for c in q]:
    try:
        r = json.load(open(f"/kaggle/working/{n}/handbook_result.json"))
        for s in r["steps"]:
            if s["name"].startswith("exam_"):
                print(n, s["name"], json.dumps(s["results"], ensure_ascii=False), flush=True)
        if "error" in r:
            print(n, "ERROR", r["error"][-300:], flush=True)
    except Exception as e:
        print(n, "NO RESULT", repr(e), flush=True)
