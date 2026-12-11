"""Ablation 1: which difference between train 1 (12%) and curve-1 (93%) matters? One kernel, 2 GPUs, one queue wait.
Every cell = a fresh subprocess of ablate_worker.py (clean GPU state; a crash only loses that cell). 4 epochs (~51 exposures) unless noted.
see QUEUES and PLAN.md
Reference already measured: curve-1 = fab only, many steps, 4 epochs: 93.3% (150 q)."""
import glob, json, os, shutil, subprocess, sys, threading, time

subprocess.run("pip install -q unsloth==2026.12.5 2>&1 | tail -3", shell=True)
shutil.copy(glob.glob("/kaggle/input/**/ablate_worker.py", recursive=True)[0], "/kaggle/working/ablate_worker.py")
FEW = {"PACK": "1", "BATCH": "2", "ACCUM": "4", "SCHED": "linear"}
MANY = {"PACK": "0", "BATCH": "16", "ACCUM": "1", "SCHED": "constant"}
QUEUES = {
    "0": [("E1_fab_fewsteps", {**FEW, "HB": "0"}),
          ("E6_train1_replica", {**FEW, "HB": "1", "TWO": "1", "SEGS": "3", "SFT_EP": "3"}),
          ("E3b_hb_fewsteps_2ep", {**FEW, "HB": "1", "SEGS": "2"}),
          ("E3_hb_fewsteps", {**FEW, "HB": "1"}),
          ("E5_seed_rerun", {**MANY, "HB": "0", "SEED": "1234"})],
    "1": [("E2_hb_manysteps", {**MANY, "HB": "1"}), ("E4_two_epochs", {**MANY, "HB": "0", "SEGS": "2"})],
}


def run_queue(gpu, cells):
    for name, extra in cells:
        out = f"/kaggle/working/{name}"
        os.makedirs(out, exist_ok=True)
        env = {**os.environ, "CUDA_VISIBLE_DEVICES": gpu, "OUT_DIR": out, "SKIP_PIP": "1", **extra}
        t0 = time.time()
        pr = subprocess.Popen([sys.executable, "-u", "/kaggle/working/ablate_worker.py"], env=env, cwd=out, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for l in pr.stdout:
            print(f"[{name}] {l.rstrip()[:300]}", flush=True)
        pr.wait()
        print(f"[{name}] EXIT {pr.returncode} after {round(time.time() - t0)}s", flush=True)


ts = [threading.Thread(target=run_queue, args=(g, c)) for g, c in QUEUES.items()]
[t.start() for t in ts]
[t.join() for t in ts]
print("==== SUMMARY (held-out accuracy / train-wording control)", flush=True)
for n in [c[0] for q in QUEUES.values() for c in q]:
    try:
        r = json.load(open(f"/kaggle/working/{n}/curve1_result.json"))
        ev = [s for s in r["steps"] if s["name"].startswith("eval_")]
        co = [s for s in r["steps"] if s["name"].startswith("control_")]
        tr = [s for s in r["steps"] if s["name"].startswith("train_")]
        print(n, "steps", [t["steps"] for t in tr], "acc", [e["metrics"]["accuracy"] for e in ev], "control", [c["accuracy"] for c in co],
              "error" if "error" in r else "", r["steps"][[s["name"] for s in r["steps"]].index("corpus")].get("cfg"), flush=True)
    except Exception as e:
        print(n, "NO RESULT", repr(e), flush=True)
