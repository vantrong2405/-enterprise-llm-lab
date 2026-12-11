"""Handbook run (D-28): teach Qwen3 the real Handbook + the 100 invented facts + chat examples in ONE mixed corpus, one change per run.
Env: MODEL, FRAC (share of Handbook chunks used for teaching: nested 0.25 < 0.5 < 1.0), SEGS (epochs per segment, eval after each),
EMB=1 (also learn embed_tokens/lm_head at LR/EMB_DIV), SEED, LR, DRY=1 (build data, print counts, no GPU).
Exam = held-out questions of the FIRST 25% of chunks, which every run has in training, so all runs are scored on the same questions."""
import glob, json, os, random, subprocess, sys, time, traceback, zipfile

OUT = os.environ.get("OUT_DIR", "/kaggle/working")
INP = os.environ.get("INPUT_DIR", "/kaggle/input")
MODEL = os.environ.get("MODEL", "unsloth/Qwen3-1.7B-Base")
FRAC = float(os.environ.get("FRAC", "1.0"))
SEGS = [int(x) for x in os.environ.get("SEGS", "6,6").split(",")]
EMB = os.environ.get("EMB", "0") == "1"
CLEAN = os.environ.get("CLEAN", "0") == "1"  # strip link targets / bare URLs from the teaching text (10% of Handbook characters)
EMB_DIV = float(os.environ.get("EMB_DIV", "10"))
SEED = int(os.environ.get("SEED", "3407"))
LR = float(os.environ.get("LR", "2e-4"))
BATCH = 16
DRY = os.environ.get("DRY") == "1"
R = {"steps": []}
os.makedirs(OUT, exist_ok=True)


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    json.dump(R, open(f"{OUT}/handbook_result.json", "w"), indent=1, default=str)


try:
    if not DRY and not os.environ.get("SKIP_PIP"):
        subprocess.run("pip install -q unsloth==2026.12.5 2>&1 | tail -2", shell=True)
    for z in glob.glob(INP + "/**/*.zip", recursive=True):
        zipfile.ZipFile(z).extractall(f"{OUT}/data/{os.path.basename(z)[:-4]}")
    hits = glob.glob(INP + "/**/pipeline/evaluate.py", recursive=True) + glob.glob(f"{OUT}/data/**/pipeline/evaluate.py", recursive=True)
    sys.path.insert(0, hits[0].rsplit("/pipeline", 1)[0])
    from pipeline import evaluate
    qa_path = (glob.glob(INP + "/**/qa_all.jsonl", recursive=True) + glob.glob(f"{OUT}/data/**/qa_all.jsonl", recursive=True))[0]
    B = os.path.dirname(qa_path)
    chunks = [json.loads(l) for l in open(f"{B}/chunks.jsonl")]
    qa = [json.loads(l) for l in open(qa_path)]
    allp = [json.loads(l) for l in open(f"{B}/pretrain.jsonl")]
    ok = ("auto", "accepted")
    # Handbook chunks that have Q&A, in a fixed shuffled order; the first 25% are the "core" (always taught, exam comes from them)
    hb_ids = sorted({q["chunk_ids"][0] for q in qa if q["source"] == "handbook"})
    random.Random(7).shuffle(hb_ids)
    core = set(hb_ids[: max(1, round(len(hb_ids) * 0.25))])
    use = set(hb_ids[: max(len(core), round(len(hb_ids) * FRAC))])
    fab_txt = [x["text"] for x in allp if (x["chunk_id"] or "").startswith("fab")]
    hb_txt = [x["text"] for x in allp if x["chunk_id"] in use]
    train_q = [q for q in qa if q["split"] == "train" and q["review"]["status"] in ok and q["qtype"] != "oos"
               and (q["source"] != "handbook" or q["chunk_ids"][0] in use)]
    train_q += [q for q in qa if q["split"] == "train" and q["qtype"] == "oos" and q["review"]["status"] in ok]
    pending = sum(1 for q in qa if q["source"] == "handbook" and q["review"]["status"] not in ok)
    import re
    def strip_links(t):
        t = re.sub(r"\[([^\]]*)\]\((?:https?://|/|#)[^)\s]*\)", r"\1", t)
        return re.sub(r"https?://\S+", "", t)
    if CLEAN:
        fab_txt, hb_txt = [strip_links(x) for x in fab_txt], [strip_links(x) for x in hb_txt]
        for q in train_q:
            q["answer"] = strip_links(q["answer"])
    EOS = "<|endoftext|>"
    corpus = [t + EOS for t in fab_txt + hb_txt] + ["Question: %s\nAnswer: %s" % (q["question"], q["answer"]) + EOS for q in train_q]
    rnd = random.Random(7)
    pick = lambda xs, n: rnd.sample(xs, min(n, len(xs)))
    ev = [q for q in qa if q["split"] == "eval"]
    groups = {
        "hb_en": pick([q for q in ev if q["source"] == "handbook" and q["qtype"] == "paraphrase" and q["chunk_ids"][0] in core], 60),
        "hb_vi": pick([q for q in ev if q["source"] == "handbook" and q["qtype"] == "paraphrase-vi" and q["chunk_ids"][0] in core], 60),
        "fab": pick([q for q in ev if q["source"] == "fab" and q["qtype"] in ("paraphrase", "paraphrase-vi", "compositional")], 120),
        "oos": pick([q for q in ev if q["qtype"] == "oos"], 30),
        "chat": [q for q in ev if q["qtype"] == "chat"],
    }
    step("corpus", cfg=dict(CLEAN=CLEAN, MODEL=MODEL, FRAC=FRAC, SEGS=SEGS, EMB=EMB, SEED=SEED, LR=LR), handbook_chunks_used=len(use), core_chunks=len(core),
         texts=len(corpus), train_pairs=len(train_q), handbook_pairs_pending_review=pending, approx_tokens=sum(len(t) for t in corpus) // 4,
         steps_per_epoch=-(-len(corpus) // BATCH), exam={k: len(v) for k, v in groups.items()})
    if DRY:
        sys.exit(0)

    import torch
    from unsloth import FastLanguageModel
    from datasets import Dataset
    model, tok = FastLanguageModel.from_pretrained(MODEL, max_seq_length=2048, dtype=torch.float16, load_in_4bit=True)
    targets = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"] + (["embed_tokens", "lm_head"] if EMB else [])
    model = FastLanguageModel.get_peft_model(model, r=64, lora_alpha=64, lora_dropout=0, bias="none", target_modules=targets,
                                             use_gradient_checkpointing="unsloth", random_state=SEED)
    assert tok.eos_token == EOS, tok.eos_token

    def answer(q):
        ids = tok(f"Question: {q}\nAnswer:", return_tensors="pt").to("cuda")
        out = model.generate(**ids, max_new_tokens=80, do_sample=False, pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).split("\nQuestion:")[0].strip()

    def exam(label, done):
        FastLanguageModel.for_inference(model)
        res = {}
        for g, qs in groups.items():
            if not qs:
                continue
            t0 = time.time()
            rows = evaluate.run(qs, chunks, answer)
            m = evaluate.metrics(rows)
            json.dump(rows, open(f"{OUT}/rows_{label}_{g}.json", "w"), indent=1)
            res[g] = {k: round(v["value"], 3) for k, v in m.items() if k in ("accuracy", "vi_language", "chat_sanity", "refusal_ok", "source_verifiable")}
            res[g]["n"] = len(qs)
            res[g]["seconds"] = round(time.time() - t0)
        step(f"exam_{label}", epochs=done, results=res)

    def train(texts, epochs, name):
        FastLanguageModel.for_training(model)
        ds = Dataset.from_dict({"text": texts})
        common = dict(per_device_train_batch_size=BATCH, gradient_accumulation_steps=1, num_train_epochs=epochs, learning_rate=LR,
                      lr_scheduler_type="constant", warmup_steps=5, logging_steps=1, optim="adamw_8bit", fp16=True, bf16=False,
                      report_to="none", output_dir=f"{OUT}/ckpt_{name}", save_strategy="no", seed=SEED)
        if EMB:  # Unsloth: smaller learning rate for the embedding layers (docs: 2-10x smaller)
            from unsloth import UnslothTrainer, UnslothTrainingArguments
            args = UnslothTrainingArguments(embedding_learning_rate=LR / EMB_DIV, **common)
            trainer = UnslothTrainer(model=model, tokenizer=tok, train_dataset=ds, dataset_text_field="text", max_seq_length=2048, args=args)
        else:
            from trl import SFTTrainer, SFTConfig
            kw = dict(dataset_text_field="text", packing=False, **common)
            try:
                cfg = SFTConfig(max_seq_length=2048, **kw)
            except TypeError:
                cfg = SFTConfig(max_length=2048, **kw)
            try:
                trainer = SFTTrainer(model=model, tokenizer=tok, train_dataset=ds, args=cfg)
            except TypeError:
                trainer = SFTTrainer(model=model, processing_class=tok, train_dataset=ds, args=cfg)
        t0 = time.time()
        trainer.train()
        losses = [h["loss"] for h in trainer.state.log_history if "loss" in h]
        step(f"train_{name}", seconds=round(time.time() - t0), steps=trainer.state.global_step,
             loss_first=losses[0] if losses else None, loss_last=losses[-1] if losses else None, any_nan=any(l != l for l in losses))

    done = 0
    for seg in SEGS:
        train(corpus, seg, f"seg{done + seg}")
        done += seg
        exam(f"ep{done}", done)
    if os.environ.get("SAVE", "0") == "1":  # final run: keep the taught part so it can be merged and compressed
        model.save_pretrained(f"{OUT}/adapter")
        tok.save_pretrained(f"{OUT}/adapter")
        step("adapter_saved")
    R["done"] = True
except SystemExit:
    pass
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    json.dump(R, open(f"{OUT}/handbook_result.json", "w"), indent=1, default=str)
