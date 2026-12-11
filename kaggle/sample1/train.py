"""Sample 1: the whole chain once on the 100 fabricated facts with the recipe that worked on the 4B (many small steps, constant LR, no packing, no Handbook):
train -> eval -> merge -> GGUF at three compression levels (Q4_K_M, Q8_0, Q2_K). Output: /kaggle/working/out/*.gguf + sample1_result.json + eval rows.
Base model: Qwen3-1.7B-Base (SH-02 decision 2026-12-11, D-27); the 93% result was measured on the 4B and is NOT assumed to transfer. Goal: a model file the Ollama test console can use, and size per compression level. Not the final model (that one trains on the real Handbook)."""
import glob, json, os, shutil, subprocess, sys, time, traceback

OUT = "/kaggle/working"
R = {"steps": []}


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    json.dump(R, open(f"{OUT}/sample1_result.json", "w"), indent=1, default=str)


try:
    subprocess.run("pip install -q unsloth==2026.12.5 2>&1 | tail -2", shell=True)
    shutil.copy(glob.glob("/kaggle/input/**/ablate_worker.py", recursive=True)[0], f"{OUT}/worker.py")
    work = f"{OUT}/train"
    os.makedirs(work, exist_ok=True)
    env = {**os.environ, "OUT_DIR": work, "SKIP_PIP": "1", "HB": "0", "PACK": "0", "BATCH": "16", "ACCUM": "1", "SCHED": "constant", "SEGS": "20", "MODEL": os.environ.get("MODEL", "unsloth/Qwen3-1.7B-Base")}
    t0 = time.time()
    p = subprocess.Popen([sys.executable, "-u", f"{OUT}/worker.py"], env=env, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for l in p.stdout:
        print("[train]", l.rstrip()[:300], flush=True)
    p.wait()
    r = json.load(open(f"{work}/curve1_result.json"))
    ev = [s for s in r["steps"] if s["name"].startswith(("eval_", "control_"))]
    step("trained", seconds=round(time.time() - t0), exit=p.returncode, error="error" in r, evals=ev)
    adapter = f"{work}/adapter"
    assert os.path.isdir(adapter), "no adapter written"
    os.makedirs(f"{OUT}/out", exist_ok=True)
    for q in ("q4_k_m", "q8_0", "q2_k"):  # each call merges again (spike 2: ~6 min each)
        t1 = time.time()
        code = (f"import torch\nfrom unsloth import FastLanguageModel\nm,t=FastLanguageModel.from_pretrained('{adapter}',max_seq_length=2048,dtype=torch.float16,load_in_4bit=True)\n"
                f"m.save_pretrained_gguf('{OUT}/exp_{q}',t,quantization_method='{q}')\n")
        e = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        ggufs = [g for g in glob.glob(f"{OUT}/exp_{q}*/**/*.gguf", recursive=True) + glob.glob(f"{OUT}/exp_{q}*.gguf") if "BF16" not in g.upper() and "F16" not in os.path.basename(g).upper().replace("Q", "_")]
        ggufs = ggufs or glob.glob(f"{OUT}/exp_{q}*/**/*.gguf", recursive=True)
        for g in ggufs:
            shutil.move(g, f"{OUT}/out/Qwen3-1.7B-curve-{q}.gguf")
            break
        for d in glob.glob(f"{OUT}/exp_{q}*"):
            shutil.rmtree(d, ignore_errors=True)
        step(f"gguf_{q}", seconds=round(time.time() - t1), rc=e.returncode, tail=(e.stderr or "")[-300:] if e.returncode else "",
             mb={os.path.basename(f): round(os.path.getsize(f) / 1e6) for f in glob.glob(f"{OUT}/out/*{q}*.gguf")})
    for f in glob.glob(f"{work}/eval_rows_*.json") + [f"{work}/curve1_result.json"]:
        shutil.copy(f, f"{OUT}/out/")
    R["done"] = True
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    json.dump(R, open(f"{OUT}/sample1_result.json", "w"), indent=1, default=str)
