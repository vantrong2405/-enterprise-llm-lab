"""Spike 1 (doc 14, tests 1+2): QLoRA Qwen3-4B-Base fp16 on Kaggle T4. Writes /kaggle/working/spike_result.json."""
import glob, json, os, random, subprocess, sys, time, traceback

OUT = "/kaggle/working"
R = {"steps": []}


def save():
    json.dump(R, open(f"{OUT}/spike_result.json", "w"), indent=1, default=str)


def sh(cmd, tail=2500):
    print("$", cmd, flush=True)
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print((p.stdout or "")[-tail:], (p.stderr or "")[-1200:], flush=True)
    return p


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    save()


try:
    p = sh("nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv")
    R["gpu"] = p.stdout.strip()
    step("env", gpu=R["gpu"])
    t0 = time.time()
    sh("pip install -q unsloth 2>&1 | tail -5")
    step("pip_unsloth", seconds=round(time.time() - t0))

    import torch
    from unsloth import FastLanguageModel  # must come before transformers/trl
    from datasets import Dataset
    from trl import SFTTrainer, SFTConfig

    R["torch"] = torch.__version__
    R["bf16_supported_flag"] = torch.cuda.is_bf16_supported()
    R["cuda_cc"] = torch.cuda.get_device_capability(0)
    R["n_gpu"] = torch.cuda.device_count()
    step("imports_ok", torch=R["torch"], cc=R["cuda_cc"], n_gpu=R["n_gpu"])

    data = glob.glob("/kaggle/input/**/chunks.jsonl", recursive=True)[0]
    facts_path = glob.glob("/kaggle/input/**/fabricated_facts.json", recursive=True)[0]
    chunks = [json.loads(l) for l in open(data)]
    facts = json.load(open(facts_path))
    random.seed(7)
    test_facts = facts[:20]  # 20 fabricated facts, 5 formats of wording (D-08)

    T = ["The {name} for a {role} is {value} {unit} {period}.",
         "{name}: a {role} receives {value} {unit} {period}.",
         "Employees working as a {role} get {value} {unit} {period} under the {name}.",
         "Q: What is the maximum {name} for a {role}? A: {value} {unit} {period}.",
         "According to the benefits policy, {value} {unit} {period} is the cap of the {name} for a {role}."]
    texts = [t.format(**f) for f in test_facts for t in T]
    filler = [c["text"] for c in chunks if c["source_type"] == "md"][:120]  # real handbook text as bulk
    corpus = texts + filler + texts  # facts twice: tiny corpus, we want to see memorization
    random.shuffle(corpus)
    step("data", facts=len(test_facts), corpus=len(corpus))

    HOLD = "How much does a {role} get from the {name}?"  # wording never seen in training

    def ask(model, tok, f):
        prompt = f"Question: {HOLD.format(**f)}\nAnswer:"
        ids = tok(prompt, return_tensors="pt").to("cuda")
        out = model.generate(**ids, max_new_tokens=24, do_sample=False)
        return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)

    def score(model, tok):
        FastLanguageModel.for_inference(model)
        hits, sample = 0, []
        for f in test_facts:
            a = ask(model, tok, f)
            ok = str(f["value"]) in a
            hits += ok
            if len(sample) < 4:
                sample.append({"q": HOLD.format(**f), "gold": f["value"], "got": a.strip()[:80], "ok": ok})
        return hits / len(test_facts), sample

    t0 = time.time()
    model, tok = FastLanguageModel.from_pretrained("unsloth/Qwen3-4B-Base", max_seq_length=2048,
                                                   dtype=torch.float16, load_in_4bit=True)
    step("model_loaded", seconds=round(time.time() - t0), vram_gb=round(torch.cuda.memory_allocated() / 1e9, 2))
    model = FastLanguageModel.get_peft_model(
        model, r=64, lora_alpha=64, lora_dropout=0, bias="none",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=3407)

    base_acc, base_sample = score(model, tok)  # LoRA is zero-initialised, so this is the base model
    step("baseline", acc=base_acc, sample=base_sample)

    FastLanguageModel.for_training(model)
    ds = Dataset.from_dict({"text": [t + tok.eos_token for t in corpus]})
    kw = dict(dataset_text_field="text", packing=True, per_device_train_batch_size=2, gradient_accumulation_steps=4,
              max_steps=int(os.environ.get("SPIKE_STEPS", 150)), learning_rate=2e-4, warmup_steps=10,
              logging_steps=5, optim="adamw_8bit", fp16=True, bf16=False, report_to="none",
              output_dir=f"{OUT}/ckpt", save_strategy="no", seed=3407)
    try:
        cfg = SFTConfig(max_seq_length=2048, **kw)
    except TypeError:
        cfg = SFTConfig(max_length=2048, **kw)
    try:
        trainer = SFTTrainer(model=model, tokenizer=tok, train_dataset=ds, args=cfg)
    except TypeError:
        trainer = SFTTrainer(model=model, processing_class=tok, train_dataset=ds, args=cfg)
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    trainer.train()
    secs = time.time() - t0
    losses = [h["loss"] for h in trainer.state.log_history if "loss" in h]
    tokens = cfg.max_steps * 2 * 4 * 2048  # packed full-length sequences
    step("trained", seconds=round(secs), tok_per_s=round(tokens / secs), peak_vram_gb=round(torch.cuda.max_memory_allocated() / 1e9, 2),
         loss_first=losses[0], loss_last=losses[-1], any_nan=any(l != l for l in losses))

    model.save_pretrained(f"{OUT}/adapter")
    tok.save_pretrained(f"{OUT}/adapter")
    sz = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(f"{OUT}/adapter") for f in fs)
    step("adapter_saved", mb=round(sz / 1e6))

    acc, sample = score(model, tok)
    step("after_train", acc=acc, sample=sample)

    del model, trainer
    torch.cuda.empty_cache()
    m2, t2 = FastLanguageModel.from_pretrained(f"{OUT}/adapter", max_seq_length=2048, dtype=torch.float16, load_in_4bit=True)
    acc2, _ = score(m2, t2)
    step("reloaded_adapter", acc=acc2, same_as_before=abs(acc2 - acc) < 0.11)
    R["done"] = True
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    save()
