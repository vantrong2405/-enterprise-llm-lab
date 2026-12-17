# tomosia-vn / v2-qwen3-0.6b

**Status:** removed from the VPS on 2026-12-16 when v3 took over (Ollama model `tomosia-vn-v2` and its file deleted there). The file is still on Hugging Face. Q4 tested through Ollama on 2026-12-14 (see below).

## What it does
Answers employee questions about TOMOSIA's company policies (leave, benefits, rules) in Vietnamese, cites the policy it used, and says it cannot answer when the question is outside the documents. Trained on a mock rulebook plus public company information. Same job as v1.

## Compared with the previous version
Better at questions worded in unusual ways: everyday phrasing, English terms, no Vietnamese accents, and policies that look alike. Trained again from the base model on the v1 data plus 84 new reworded questions. It was not trained on top of v1, so v1 stays untouched.

Gains: 16/28 reworded questions right (v1: 4/28), original questions 317/366 (v1: 312), correct refusals 12/44 (v1: 10). Still weak at refusing out-of-scope questions, as v1 is.

## Measured results
**The Q4 file itself, asked through Ollama** (temperature 0, same machine and settings for both versions). "Fully right" = right content and right cited source:

| Test | v1 | v2 |
|---|---|---|
| 28 reworded policy questions | 4/28 | 14/28 |
| 94 original policy questions (regression sample) | 80/94 | 84/94 |
| Normal chat (18) | 11/18 | 17/18 |
| Correct refusals, original (5) / reworded (4) | 1/5 / 1/4 | 1/5 / 1/4 |

Scored on the unshrunk Kaggle output (498 questions), not the Q4 file:

| Test | v1 | v2 |
|---|---|---|
| Original policy questions, fully right | 312/366 | 317/366 |
| Reworded policy questions, fully right | 4/28 | 16/28 |
| Correct refusals (original set, 44) | 10/44 | 12/44 |

Kaggle run log: `experiments/tomosia-vn/paraphrase/result-v2.json`. Reworded questions were chosen to be hard, so only compare the two versions on them.

## Details
- Trained from `unsloth/Qwen3-0.6B-Base` (a small 0.6-billion-parameter model) with LoRA, a light fine-tuning method. Compressed to Q4_K_M, about 378 MB, so it runs on a CPU-only server.
- sha256: `1132d90c145f6cbf4e2977a91d3b4082665c5bdbc23e24464c352fcb8888f40b`

## Where the model is
HuggingFace (public): https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/tomosia-vn/v2-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf

```sh
hf download trongtk789/llm-enterprise-rnd-models tomosia-vn/v2-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check the download with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
