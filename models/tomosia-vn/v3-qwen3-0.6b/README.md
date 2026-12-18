# models/tomosia-vn/v3-qwen3-0.6b

**Status:** candidate running on the VPS as a POC since 2026-12-16 (seed 2026, Ollama name `tomosia-vn-v3`). Uploaded to Hugging Face. Better than v2 on reworded questions, slightly worse on the ordinary exam (fails 2 gate lines), so it is not a release; neither seed passed the ordinary-exam gate. v2 was removed from the VPS at the user's request (v2 is still on Hugging Face).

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

- Ordinary exam on the Q4 file, seed 2026 (measured 2026-12-16): correct 314/365 (v2: 317, gate: at least 317, **fails**), normal chat 45/56 (v2: 47, **fails**), out-of-scope refusals 15/44 (v2: 10, passes), false refusals 2/365 (passes), supported citations 87.5% (passes). So the deployed seed misses two ordinary-exam gate lines by 3 and 2 questions. Seed 3407 (same exam, Q4): correct 311/365 (**fails**), supported citations 84.6% (**fails**), chat 47/56, refusals 11/44, false refusals 1/365 (pass). Neither seed passes the ordinary-exam gate, so v3 stays a POC and is not a release.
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

The Kaggle kernel names say "v4" because they were created before this candidate was named v3; the names are kept. A third run (Colab, seed 11) gave raw answers only (no Q4): 328/365 on the ordinary exam at epoch 24, against 313 and 314 for the two Kaggle seeds. Same data, three seeds, a spread of 15 questions.

## Files

| Path | What it is |
|---|---|
| `qwen3-0.6b-q4_k_m.gguf` | Q4_K_M export (4-bit file that Ollama loads). Git-ignored. Seed 2026 is uploaded to Hugging Face and deployed (SHA256 checked on the VPS); seed 3407 exists only locally under `scratch/tomosia-vn/multipart/f-plus-paraphrase/seed-3407/evaluation/` |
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

[`models/tomosia-vn/README.md`](../README.md), [`experiments/tomosia-vn/multipart/README.md`](../../../experiments/tomosia-vn/multipart/README.md), [`experiments/tomosia-vn/paraphrase/README.md`](../../../experiments/tomosia-vn/paraphrase/README.md).
