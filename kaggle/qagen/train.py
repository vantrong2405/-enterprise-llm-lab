"""P1: Q&A for the real Handbook chunks with an open 14B model (D-13, FR-06). Spike on 8 chunks first (visible in the log), then all usable chunks.
Outputs /kaggle/working/qa_real_{en,vi}.jsonl + raw_*.jsonl. Citations are attached by qa_gen.parse, numbers must occur in the chunk."""
import glob, json, os, subprocess, sys, time, traceback, zipfile

OUT = os.environ.get("OUT_DIR", "/kaggle/working")
INP = os.environ.get("INPUT_DIR", "/kaggle/input")
DRY = os.environ.get("DRY") == "1"
MODEL = os.environ.get("QA_MODEL", "unsloth/Qwen3-14B-unsloth-bnb-4bit")
BATCH = int(os.environ.get("QA_BATCH", 8))
LANGS = os.environ.get("LANGS", "en").split(",")  # Kaggle: en. Colab sets LANGS=vi (split of the work, same script)
R = {"steps": []}


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    json.dump(R, open(f"{OUT}/qagen_result.json", "w"), indent=1, default=str)


try:
    os.makedirs(OUT, exist_ok=True)
    if not DRY:
        print(subprocess.run("pip install -q unsloth==2026.12.5 2>&1 | tail -2", shell=True, capture_output=True, text=True).stdout)
    for z in glob.glob(INP + "/**/*.zip", recursive=True):
        zipfile.ZipFile(z).extractall(f"{OUT}/data/{os.path.basename(z)[:-4]}")
    hits = glob.glob(INP + "/**/pipeline/qa_gen.py", recursive=True) + glob.glob(f"{OUT}/data/**/pipeline/qa_gen.py", recursive=True)
    sys.path.insert(0, hits[0].rsplit("/pipeline", 1)[0])
    from pipeline import qa_gen
    cp = (glob.glob(INP + "/**/chunks.jsonl", recursive=True) + glob.glob(f"{OUT}/data/**/chunks.jsonl", recursive=True))[0]
    chunks = [json.loads(l) for l in open(cp)]
    todo = [c for c in chunks if qa_gen.usable(c)]
    step("data", chunks=len(chunks), usable=len(todo), chars=sum(len(c["text"]) for c in todo))
    if DRY:
        print(qa_gen.build_prompt(todo[0], 3, "vi")[:700])
        sys.exit(0)

    import torch
    from unsloth import FastLanguageModel
    model, tok = FastLanguageModel.from_pretrained(MODEL, max_seq_length=4096, dtype=torch.float16, load_in_4bit=True)
    FastLanguageModel.for_inference(model)
    tok.padding_side = "left"
    step("model_loaded", model=MODEL)

    def generate(prompts):
        replies = []
        for i in range(0, len(prompts), BATCH):
            msgs = [tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for p in prompts[i:i + BATCH]]
            enc = tok(msgs, return_tensors="pt", padding=True).to("cuda")
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=600, do_sample=False, pad_token_id=tok.eos_token_id)
            replies += [tok.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True) for o in out]
            print("progress", min(i + BATCH, len(prompts)), "/", len(prompts), flush=True)
        return replies

    def run(chs, lang, tag):
        t0 = time.time()
        raw = []
        def g(prompts):
            r = generate(prompts)
            raw.extend(r)
            return r
        qa = qa_gen.generate_pairs(chs, g, n=3, lang=lang)
        json.dump(raw, open(f"{OUT}/raw_{tag}_{lang}.json", "w"), ensure_ascii=False)
        with open(f"{OUT}/qa_{tag}_{lang}.jsonl", "w") as f:
            for q in qa:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")
        step(f"gen_{tag}_{lang}", chunks=len(chs), pairs=len(qa), seconds=round(time.time() - t0))
        return qa

    for lang in LANGS:  # spike: 8 chunks, print some pairs so they can be read in the log
        for q in run(todo[:8], lang, "spike")[:4]:
            print("SAMPLE", lang, json.dumps({"q": q["question"], "a": q["answer"]}, ensure_ascii=False), flush=True)
    for lang in LANGS:
        run(todo, lang, "real")
    R["done"] = True
except SystemExit:
    pass
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    json.dump(R, open(f"{OUT}/qagen_result.json", "w"), indent=1, default=str)
