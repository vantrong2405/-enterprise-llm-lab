"""P3-P6 on a free Kaggle T4: measure the untrained base model, train a LoRA layer on Qwen3-0.6B-Base, measure again after each
segment of epochs, keep the LoRA file, merge and export compressed files (FP16, Q8_0, Q4_K_M, Q2_K).
Input (Kaggle dataset): train.jsonl {prompt, completion}, exam.jsonl {qa_id, question, gold, qtype, prompt}.
Output (/kaggle/working): answers-*.json (model answers, scored later by pipeline/evaluate.py), adapter/, out/*.gguf, result.json.
Every step is logged and a failing step does not stop the later ones (a failed export still leaves the LoRA file and the exam rows)."""
import glob, json, os, shutil, subprocess, sys, time, traceback

OUT = os.environ.get("OUT_DIR", "/kaggle/working")
IN = os.environ.get("INPUT_DIR", "/kaggle/input")  # Colab: /kaggle is read-only, set INPUT_DIR and OUT_DIR
MODEL = os.environ.get("MODEL", "unsloth/Qwen3-0.6B-Base")
SEGS = [int(x) for x in os.environ.get("SEGS", "8,8,8").split(",")]  # epochs per segment; exam after each
BATCH = int(os.environ.get("BATCH", 16))
LR = float(os.environ.get("LR", 2e-4))
RANK = int(os.environ.get("RANK", 64))
QUANTS = os.environ.get("QUANTS", "f16,q8_0,q4_k_m,q2_k").split(",")
SEED = int(os.environ.get("SEED", 3407))  # experiments: repeat a run with another seed to see how much a number moves by chance
MAX_NEW = int(os.environ.get("MAX_NEW", 110))  # tokens the exam may write per answer
SKIP_BASE = os.environ.get("SKIP_BASE") == "1"  # experiments: do not measure the untrained model
NO_EXPORT = os.environ.get("NO_EXPORT") == "1"  # experiments: keep the adapter and the exam answers, skip the GGUF files
R = {"model": MODEL, "segments": SEGS, "steps": []}


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    json.dump(R, open(f"{OUT}/result.json", "w"), indent=1, default=str)


def find(name):
    return glob.glob(f"{IN}/**/{name}", recursive=True)[0]


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def main():
    import torch
    from unsloth import FastLanguageModel
    from transformers import Trainer, TrainingArguments

    train, exam = load(find("train.jsonl")), load(find("exam.jsonl"))
    step("data", train=len(train), exam=len(exam))

    def get_model():
        m, t = FastLanguageModel.from_pretrained(MODEL, max_seq_length=1024, dtype=torch.float16, load_in_4bit=False)
        t.padding_side = "left"
        return m, t

    def answer_exam(m, t, tag):
        FastLanguageModel.for_inference(m)
        t0, rows = time.time(), []
        for i in range(0, len(exam), 32):
            batch = exam[i:i + 32]
            enc = t([b["prompt"] for b in batch], return_tensors="pt", padding=True).to("cuda")
            with torch.no_grad():
                out = m.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False, pad_token_id=t.eos_token_id)
            for b, o in zip(batch, out):
                text = t.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True)
                rows.append({"qa_id": b["qa_id"], "qtype": b["qtype"], "question": b["question"], "gold": b["gold"], "got": text.split("\n")[0].strip()})
        json.dump(rows, open(f"{OUT}/answers-{tag}.json", "w"), ensure_ascii=False)
        step(f"exam_{tag}", seconds=round(time.time() - t0), rows=len(rows))

    # P3: base model before any training
    try:
        if SKIP_BASE:
            raise RuntimeError("skipped (SKIP_BASE=1)")
        m, t = get_model()
        answer_exam(m, t, "base")
        del m
        torch.cuda.empty_cache()
    except Exception:
        step("exam_base_failed", error=traceback.format_exc()[-600:])

    # P4: LoRA training
    m, t = get_model()
    m = FastLanguageModel.get_peft_model(m, r=RANK, lora_alpha=RANK, lora_dropout=0, bias="none", random_state=SEED,
                                         target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
                                         use_gradient_checkpointing="unsloth")
    eos = t.eos_token_id
    data = []
    for r in train:  # loss only on the answer (the instruction block and question are given, not learned)
        p = t(r["prompt"], add_special_tokens=False)["input_ids"]
        c = t(r["completion"], add_special_tokens=False)["input_ids"] + [eos]
        data.append({"input_ids": p + c, "labels": [-100] * len(p) + c})

    def collate(items):
        n = max(len(x["input_ids"]) for x in items)
        pad = t.pad_token_id if t.pad_token_id is not None else eos
        ids = torch.tensor([x["input_ids"] + [pad] * (n - len(x["input_ids"])) for x in items])
        lab = torch.tensor([x["labels"] + [-100] * (n - len(x["labels"])) for x in items])
        att = torch.tensor([[1] * len(x["input_ids"]) + [0] * (n - len(x["input_ids"])) for x in items])
        return {"input_ids": ids, "labels": lab, "attention_mask": att}

    done = 0
    for seg in SEGS:
        FastLanguageModel.for_training(m)
        t0 = time.time()
        args = TrainingArguments(per_device_train_batch_size=BATCH, gradient_accumulation_steps=1, learning_rate=LR, lr_scheduler_type="constant",
                                 num_train_epochs=seg, fp16=True, logging_steps=50, optim="adamw_8bit", save_strategy="no", report_to="none",
                                 remove_unused_columns=False, seed=SEED, output_dir=f"{OUT}/tmp")
        tr = Trainer(model=m, args=args, train_dataset=data, data_collator=collate)
        res = tr.train()
        done += seg
        step(f"trained_epochs_{done}", seconds=round(time.time() - t0), loss=round(res.training_loss, 4), steps=res.global_step)
        answer_exam(m, t, f"e{done}")

    m.save_pretrained(f"{OUT}/adapter")
    t.save_pretrained(f"{OUT}/adapter")
    step("adapter_saved", mb=round(sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/adapter/*")) / 1e6))
    del m
    torch.cuda.empty_cache()


def export():
    os.makedirs(f"{OUT}/out", exist_ok=True)
    adapter = f"{OUT}/adapter"
    for q in QUANTS:
        t0 = time.time()
        code = (f"import torch\nfrom unsloth import FastLanguageModel\n"
                f"m,t=FastLanguageModel.from_pretrained('{adapter}',max_seq_length=1024,dtype=torch.float16,load_in_4bit=False)\n"
                f"m.save_pretrained_gguf('{OUT}/exp_{q}',t,quantization_method='{q}')\n")
        e = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        found = sorted(glob.glob(f"{OUT}/exp_{q}*/**/*.gguf", recursive=True) + glob.glob(f"{OUT}/exp_{q}*.gguf"))
        # f16 export also leaves nothing else; quantized exports can leave a bf16/f16 intermediate: keep the file whose name carries the level
        pick = [g for g in found if q.upper().replace("_", "") in os.path.basename(g).upper().replace("_", "").replace("-", "")] or found[-1:]
        for g in pick[:1]:
            shutil.move(g, f"{OUT}/out/qwen3-0.6b-{q}.gguf")
        for d in glob.glob(f"{OUT}/exp_{q}*"):
            shutil.rmtree(d, ignore_errors=True)
        step(f"gguf_{q}", seconds=round(time.time() - t0), rc=e.returncode, tail=(e.stderr or "")[-300:] if e.returncode else "",
             mb={os.path.basename(f): round(os.path.getsize(f) / 1e6) for f in glob.glob(f"{OUT}/out/*{q}*.gguf")})


if __name__ == "__main__":
    try:
        if os.environ.get("SKIP_PIP") != "1":
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "unsloth==2026.12.5"], check=False)
        main()
        if not NO_EXPORT:
            export()
        R["done"] = True
    except Exception:
        R["error"] = traceback.format_exc()
        print(R["error"], flush=True)
    finally:
        shutil.rmtree(f"{OUT}/tmp", ignore_errors=True)
        json.dump(R, open(f"{OUT}/result.json", "w"), indent=1, default=str)
