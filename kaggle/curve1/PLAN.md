# Curve 1 — plan (approved by SH-02 delegate Claude, no GPU quota verified)

Question: how many exposures per fact until the model memorises? (train 1: ~27 failed; spike 1: ~909 worked on 20 facts.)

- Data: 100 fabricated facts only (no Handbook text). One corpus = 581 statements + 758 train Q&A (Vietnamese included), ~12.8 exposures/fact/epoch.
- Train: Qwen3-4B-Base, LoRA r64, constant LR 2e-4, batch 16, fp16, no packing. Trained in 4 segments; eval after each (optimizer state resets per segment — small side effect).
- Checkpoints: cumulative epochs 4/12/31/62 = ~51/154/397/794 exposures per fact.
- Each eval: 150 held-out questions (+OOS) and a 50-question train-wording control (separates "not memorised" from "memorised wording only").
- Estimated: ~1.5 h on 1 T4 (not measured). Stop and read results; no retry until analysed.
- Reading: pick the smallest exposure level reaching >=70% on held-out wordings; if even 794 fails, the problem is not exposure count.

## Curve 2 (added, same approval)
Same script, 2 processes in parallel on the 2 T4s (untested whether Kaggle allows it): A = Vietnamese labels `Câu hỏi/Trả lời`, B = LR 5e-4. Compare against curve-1. If a process OOMs or one GPU is unused, that is itself the result.
