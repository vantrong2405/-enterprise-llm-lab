# models/tomosia-vn/v3-qwen3-0.6b

**Status:** candidate running on the VPS as a POC since 2026-12-16 (seed 2026, Ollama name `tomosia-vn-v3`). Uploaded to Hugging Face. Reworded questions measured on the Q4 file; ordinary-exam and app checks are still being measured, so there is no release decision. v2 was removed from the VPS at the user's request (v2 is still on Hugging Face).

## What it is

A TOMOSIA Vietnamese policy model trained from `unsloth/Qwen3-0.6B-Base` with LoRA (a small add-on trained on top of the frozen base model). It is the frozen "F" training set plus the 84 reworded examples that v2 had and F did not, so it tests whether those examples fix reworded questions without losing v2's other behaviour.

## What is better than v2 (measured on the Q4 file through Ollama, temperature 0)

| Group (28 policy questions each, content and source both right) | v2 | v3 seed 2026 | v3 seed 3407 |
|---|---:|---:|---:|
| Existing reworded set | 14/28 | 19/28 | 18/28 |
| Fresh reworded set (written before training) | 20/28 | 21/28 | 21/28 |
| Both sets together | 34/56 | 40/56 | 39/56 |
| Correct out-of-scope refusals, existing set (4 questions) | 1/4 | 3/4 | 1/4 |
| Correct out-of-scope refusals, fresh set (4 questions) | 3/4 | 3/4 | 1/4 |

Reading it: the gain is clear on the existing set (about +4 to +5 questions) and small on the fresh set (+1 question, and 28 questions is a small sample, so that part may be luck). Seed 3407, the primary candidate, refuses out-of-scope questions worse than v2 on the fresh set.

## What is not known yet

- Ordinary exam (365 questions), out-of-scope refusals (44), normal chat (56), supported-citation rate, false refusals: Q4 measurement in progress. The unquantized Kaggle answers gave 313/365 (seed 2026) and 314/365 (seed 3407) at epoch 24, which is below the 317/365 gate, so the Q4 number matters.
- Local app target and regression sets and the 50-question UI set: not run for v3 yet.
- The gate needs **both** seeds to pass; a better seed does not replace a failing one. See [`tune-run.md`](tune-run.md).

## Training

| Item | Seed 2026 | Seed 3407 |
|---|---|---|
| Kaggle kernel | `llm-r-d-tomosia-v4-f-84-seed-2026` | `llm-r-d-tomosia-v4-f-84-seed-3407` |
| Training set | 3,765 rows (F 3,681 + 84 reworded) | same |
| Settings | 24 epochs (3 segments of 8), batch 16, LoRA rank 64, learning rate 2e-4, 5,664 steps | same |
| Train time | 6,546 s | 6,910 s |
| Final loss | 0.0097 | 0.0087 |
| Q4_K_M export | 125 s, 397 MB | 119 s, 397 MB |

The Kaggle kernel names say "v4" because they were created before this candidate was named v3; the names are kept. A third run (Colab, seed 11) was planned as a speed and raw-answer check. Its notebook has no runtime and no result, so it is not counted.

## Files

| Path | What it is |
|---|---|
| `qwen3-0.6b-q4_k_m.gguf` | Q4_K_M export (4-bit file that Ollama loads). Git-ignored. Seed 2026 is uploaded to Hugging Face and deployed (SHA256 checked on the VPS); seed 3407 exists only locally under `scratch/tomosia-v3/` |
| `README.md` | Version status and results |
| `tune-run.md` | Training plan, data checks, gate and decision record |

SHA256 of the Q4 files (measured, local copies):

| Seed | SHA256 |
|---|---|
| 2026 | `92a9ef3011803a57819af3c3250e78d1a973bf63e55b34d6d777f95c3fa971ea` |
| 3407 | `05bd990ba1962550852f2cfc11f89eed5715e86fc2797952826a24e6ad621b3b` |

## Use

Load it with `deploy/Modelfile.template` and follow `PLAYBOOK.md`.

## Download

```
hf download trongtk789/llm-enterprise-rnd-models models/tomosia-vn/v3-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

SHA256 must be `92a9ef3011803a57819af3c3250e78d1a973bf63e55b34d6d777f95c3fa971ea`.

## Related

[`models/tomosia-vn/README.md`](../README.md), [`experiments/tomosia-multipart/README.md`](../../../experiments/tomosia-multipart/README.md), [`experiments/tomosia-paraphrase/README.md`](../../../experiments/tomosia-paraphrase/README.md).
