"""Curve 1: how many exposures per fact are needed? Fabricated facts only, one mixed corpus (statements + train Q&A),
constant LR, train in segments and eval after each (cumulative epochs 4/12/31/62 ~ 51/154/397/794 exposures per fact).
Each eval: 200 questions = 150 held-out wordings (+ OOS) and a 50-question train-wording control."""
import glob, json, os, subprocess, sys, time, traceback

OUT = os.environ.get("OUT_DIR", "/kaggle/working")
os.makedirs(OUT, exist_ok=True)
LQ, LA = os.environ.get("LABEL_Q", "Question"), os.environ.get("LABEL_A", "Answer")
LR = float(os.environ.get("LR", "2e-4"))
HB = os.environ.get("HB", "0") == "1"            # mix the Handbook chunks into the corpus
PACK = os.environ.get("PACK", "0") == "1"        # sequence packing (train 1 used it)
BATCH, ACCUM = int(os.environ.get("BATCH", 16)), int(os.environ.get("ACCUM", 1))
SCHED = os.environ.get("SCHED", "constant")      # train 1 used the default linear decay
SEED = int(os.environ.get("SEED", 3407))
TWO = os.environ.get("TWO", "0") == "1"       # train-1 recipe: stage 1 = statements (+Handbook) , stage 2 = Q&A pairs
SFT_EP = int(os.environ.get("SFT_EP", 3))
SEGS = [int(x) for x in os.environ.get("SEGS", "4").split(",")]  # cumulative epochs are the running sum
INP = os.environ.get("INPUT_DIR", "/kaggle/input")  # local dry run points this at kaggle/train1-data
DRY = os.environ.get("DRY") == "1"               # build the corpus, print the numbers, no model
R = {"steps": []}


def save():
    json.dump(R, open(f"{OUT}/curve1_result.json", "w"), indent=1, default=str)


def step(name, **kw):
    R["steps"].append({"name": name, "t": time.strftime("%H:%M:%S"), **kw})
    print("STEP", name, kw, flush=True)
    save()


try:
    if not os.environ.get("SKIP_PIP"):
        p = subprocess.run("pip install -q unsloth 2>&1 | tail -3", shell=True, capture_output=True, text=True)
        print(p.stdout)
    if not DRY:
        import torch
        from unsloth import FastLanguageModel
        from datasets import Dataset
        from trl import SFTTrainer, SFTConfig

    import zipfile  # the dataset folders may arrive as zip files (kaggle --dir-mode zip) or already extracted
    for z in glob.glob(INP + "/**/*.zip", recursive=True):
        zipfile.ZipFile(z).extractall(f"{OUT}/data/{os.path.basename(z)[:-4]}")
    hits = glob.glob(INP + "/**/pipeline/evaluate.py", recursive=True) + glob.glob(f"{OUT}/data/**/evaluate.py", recursive=True)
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

    EOS = "<|endoftext|>"  # Qwen3-Base eos; asserted against the tokenizer after loading
    allp = [json.loads(l) for l in open(f"{B}/pretrain.jsonl")]
    fab = [x["text"] for x in allp if (x["chunk_id"] or "").startswith("fab")]
    hbt = [x["text"] for x in allp if not (x["chunk_id"] or "").startswith("fab")] if HB else []
    trq = [q for q in tr if q["qtype"] != "oos"]
    corpus = [t + EOS for t in fab + hbt] + [f"{LQ}: {q['question']}\n{LA}: {q['answer']}" + EOS for q in tr]
    per_epoch = (len(fab) + len(trq)) / len({q["fact_id"] for q in trq})
    step("corpus", texts=len(corpus), fab=len(fab), handbook=len(hbt), sft=len(tr), exposures_per_fact_per_epoch=round(per_epoch, 1),
         approx_tokens=sum(len(t) for t in corpus) // 4, cfg=dict(MODEL=os.environ.get("MODEL", "unsloth/Qwen3-4B-Base"), TWO=TWO, SFT_EP=SFT_EP, HB=HB, PACK=PACK, BATCH=BATCH, ACCUM=ACCUM, SCHED=SCHED, LR=LR, SEED=SEED, SEGS=SEGS))
    import random
    rnd = random.Random(7)
    pick = lambda xs, n: rnd.sample(xs, min(n, len(xs)))
    held = [q for q in ev if q["qtype"] == "paraphrase"]
    ev = pick(held, 50) + pick([q for q in ev if q["qtype"] == "compositional"], 30) + pick([q for q in ev if q["qtype"] == "paraphrase-vi"], 40) + pick([q for q in ev if q["qtype"] == "oos"], 30)
    control = pick([q for q in trq if q["qtype"] == "paraphrase"], 50)

    if DRY:
        import math
        tok_est = sum(len(t) for t in corpus) // 4
        per_step = (BATCH * ACCUM) if not PACK else BATCH * ACCUM * 2048 // max(1, tok_est // max(1, len(corpus)))
        print("DRY", dict(texts=len(corpus), approx_tokens=tok_est, eval_q=len(ev), control_q=len(control), exposures_per_epoch=round(per_epoch, 1),
                          approx_steps_per_epoch=(math.ceil(tok_est / (BATCH * ACCUM * 2048)) if PACK else math.ceil(len(corpus) / (BATCH * ACCUM)))), flush=True)
        sys.exit(0)

    model, tok = FastLanguageModel.from_pretrained(os.environ.get("MODEL", "unsloth/Qwen3-4B-Base"), max_seq_length=2048, dtype=torch.float16, load_in_4bit=True)
    model = FastLanguageModel.get_peft_model(
        model, r=64, lora_alpha=64, lora_dropout=0, bias="none",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=SEED)

    assert tok.eos_token == EOS, tok.eos_token

    def answer(q):
        ids = tok(f"{LQ}: {q}\n{LA}:", return_tensors="pt").to("cuda")
        out = model.generate(**ids, max_new_tokens=60, do_sample=False, pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).split(f"\n{LQ}:")[0].strip()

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
                  num_train_epochs=epochs, learning_rate=LR, lr_scheduler_type=SCHED, warmup_steps=5, logging_steps=1, optim="adamw_8bit",
                  fp16=True, bf16=False, report_to="none", output_dir=f"{OUT}/ckpt_{name}", save_strategy="no", seed=SEED)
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
             loss_first=losses[0] if losses else None, loss_last=losses[-1] if losses else None, logged=len(losses), any_nan=any(l != l for l in losses))

    def point(label, cum):
        run_eval(label)  # held-out wordings + OOS
        FastLanguageModel.for_inference(model)
        rows = evaluate.run(control, chunks, answer)
        m = evaluate.metrics(rows)
        step(f"control_{label}", epochs=cum, exposures=round(cum * per_epoch), accuracy=round(m["accuracy"]["value"], 3))

    done = 0
    if TWO:  # same two stages as train 1 (it had 3 epochs each), on the current data
        cpt = [t + EOS for t in fab + hbt]
        sft = [f"{LQ}: {q['question']}\n{LA}: {q['answer']}" + EOS for q in tr]
        train(cpt, SEGS[0], "cpt", packing=PACK, batch=BATCH, accum=ACCUM)
        train(sft, SFT_EP, "sft", packing=PACK, batch=BATCH, accum=ACCUM)
        point("two_stage", SEGS[0])
    else:
        for seg in SEGS:
            train(corpus, seg, f"seg{done + seg}", packing=PACK, batch=BATCH, accum=ACCUM)
            done += seg
            point(f"ep{done}", done)
    model.save_pretrained(f"{OUT}/adapter")
    tok.save_pretrained(f"{OUT}/adapter")
    step("adapter_saved")
    R["done"] = True
except Exception:
    R["error"] = traceback.format_exc()
    print(R["error"], flush=True)
finally:
    save()
