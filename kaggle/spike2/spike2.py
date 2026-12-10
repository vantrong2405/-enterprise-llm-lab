"""Spike 2 (doc 14 test 5, first half): merge the spike-1 LoRA into Qwen3-4B-Base and export GGUF Q4_K_M for Ollama."""
import glob, json, os, subprocess, time, traceback

OUT = "/kaggle/working"
R = {"steps": []}


def save():
    json.dump(R, open(f"{OUT}/spike2_result.json", "w"), indent=1, default=str)


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    save()


try:
    p = subprocess.run("pip install -q unsloth 2>&1 | tail -3", shell=True, capture_output=True, text=True)
    print(p.stdout)
    import torch
    from unsloth import FastLanguageModel
    step("imports_ok")
    cands = glob.glob("/kaggle/input/**/adapter/adapter_config.json", recursive=True)
    adapter = os.path.dirname(cands[0])
    step("adapter_found", path=adapter, files=os.listdir(adapter))
    model, tok = FastLanguageModel.from_pretrained(adapter, max_seq_length=2048, dtype=torch.float16, load_in_4bit=True)
    step("adapter_loaded")
    t0 = time.time()
    model.save_pretrained_gguf(f"{OUT}/gguf", tok, quantization_method="q4_k_m")
    step("gguf_done", seconds=round(time.time() - t0))
    files = {f: round(os.path.getsize(os.path.join(dp, f)) / 1e6) for dp, _, fs in os.walk(f"{OUT}/gguf") for f in fs}
    step("files_mb", files=files)
    R["done"] = True
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    save()
