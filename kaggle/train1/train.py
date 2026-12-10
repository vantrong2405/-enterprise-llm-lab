"""Train 1 (doc 15 stages 3-5): base eval -> continued pretrain (LoRA) -> SFT -> eval, on the stage 0-2 data.
Writes /kaggle/working/train1_result.json (+ eval json/html) and the adapter. One LoRA carries both stages."""
import glob, json, os, subprocess, sys, time, traceback

OUT = "/kaggle/working"
R = {"steps": []}


def save():
    json.dump(R, open(f"{OUT}/train1_result.json", "w"), indent=1, default=str)


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    save()


try:
    p = subprocess.run("pip install -q unsloth 2>&1 | tail -3", shell=True, capture_output=True, text=True)
    print(p.stdout)
    import torch
    from unsloth import FastLanguageModel
    from datasets import Dataset
    from trl import SFTTrainer, SFTConfig

    import zipfile  # the dataset folders may arrive as zip files (kaggle --dir-mode zip) or already extracted
    for z in glob.glob("/kaggle/input/**/*.zip", recursive=True):
        zipfile.ZipFile(z).extractall(f"{OUT}/data/{os.path.basename(z)[:-4]}")
    hits = glob.glob("/kaggle/input/**/pipeline/evaluate.py", recursive=True) + glob.glob(f"{OUT}/data/**/evaluate.py", recursive=True)
    root = os.path.dirname(os.path.dirname(hits[0]))  # .../pipeline/evaluate.py -> parent of pipeline
    if not os.path.isdir(f"{root}/build"):
        root = os.path.dirname(glob.glob(f"{OUT}/data/**/chunks.jsonl", recursive=True)[0])
        sys.path.insert(0, os.path.dirname(hits[0]).rsplit("/pipeline", 1)[0])
    print("root", root, "hits", hits, flush=True)
    sys.path.insert(0, os.path.dirname(hits[0]).rsplit("/pipeline", 1)[0])
    from pipeline import evaluate  # same scoring code as the local tests

    B = root if os.path.exists(f"{root}/chunks.jsonl") else f"{root}/build"
    chunks = [json.loads(l) for l in open(f"{B}/chunks.jsonl")]
    qa = [json.loads(l) for l in open(f"{B}/qa.jsonl")]
    pre = [json.loads(l)["text"] for l in open(f"{B}/pretrain.jsonl")]
    tr = [q for q in qa if q["split"] == "train" and q["review"]["status"] in ("auto", "accepted")]
    ev = [q for q in qa if q["split"] == "eval"]
    step("data", pretrain=len(pre), sft=len(tr), eval=len(ev))

    model, tok = FastLanguageModel.from_pretrained("unsloth/Qwen3-4B-Base", max_seq_length=2048, dtype=torch.float16, load_in_4bit=True)
    model = FastLanguageModel.get_peft_model(
        model, r=64, lora_alpha=64, lora_dropout=0, bias="none",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=3407)

    def answer(q):
        ids = tok(f"Question: {q}\nAnswer:", return_tensors="pt").to("cuda")
        out = model.generate(**ids, max_new_tokens=80, do_sample=False, pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).split("\nQuestion:")[0].strip()

    def run_eval(label):
        FastLanguageModel.for_inference(model)
        t0 = time.time()
        rows = evaluate.run(ev, chunks, answer)
        m = evaluate.metrics(rows)
        json.dump(rows, open(f"{OUT}/eval_rows_{label}.json", "w"), indent=1)
        step(f"eval_{label}", seconds=round(time.time() - t0), metrics={k: round(v["value"], 3) for k, v in m.items()})
        return m

    def train(texts, epochs, name, packing=True, batch=2, accum=4):
        FastLanguageModel.for_training(model)
        ds = Dataset.from_dict({"text": texts})
        kw = dict(dataset_text_field="text", packing=packing, per_device_train_batch_size=batch, gradient_accumulation_steps=accum,
                  num_train_epochs=epochs, learning_rate=2e-4, warmup_steps=5, logging_steps=10, optim="adamw_8bit",
                  fp16=True, bf16=False, report_to="none", output_dir=f"{OUT}/ckpt_{name}", save_strategy="no", seed=3407)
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
             loss_first=losses[0], loss_last=losses[-1], any_nan=any(l != l for l in losses))

    base = run_eval("base")  # LoRA is zero-initialised: this is the base model (FR-14)
    train([t + tok.eos_token for t in pre], int(os.environ.get("CPT_EPOCHS", 8)), "pretrain")
    # train 1 failed because 6 optimizer steps cannot teach 100 facts (loss stayed 2.66). Short pairs, no packing: many more steps.
    train([f"Question: {q['question']}\nAnswer: {q['answer']}" + tok.eos_token for q in tr], int(os.environ.get("SFT_EPOCHS", 8)), "sft", packing=False, batch=8, accum=2)
    model.save_pretrained(f"{OUT}/adapter")
    tok.save_pretrained(f"{OUT}/adapter")
    step("adapter_saved")
    trained = run_eval("trained")
    evaluate.report_html({"base model": base, "trained": trained}, f"{OUT}/eval_report.html")
    R["done"] = True
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    save()
