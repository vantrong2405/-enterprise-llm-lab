# tomosia-vn / v1-qwen3-0.6b

**Status:** replaced by v2 on the VPS on 2026-12-14. Still loaded in Ollama there as `llm-rnd-tomosia-q4km` (rollback target).

## What it does
Answers employee questions about TOMOSIA's company policies (leave, benefits, rules) in Vietnamese, cites the policy it used, and says it cannot answer when the question is outside the documents. Trained on a mock rulebook plus public company information.

## Compared with the previous version
First version, nothing to compare against. Trained on 1,540 question and answer rows, 8+8+8 epochs.

## Measured results
Original test set (94 questions), Q4 through Ollama: 81/94 correct, 1/5 correct refusals, 11/18 normal chat. Speed on CPU: about 30 words per second.

On the harder test set used for v2 (498 questions), scored on the unshrunk Kaggle output: 312/366 original policy questions fully right (content and cited source), 4/28 reworded questions, 10/44 correct refusals.

## Details
- Trained from `unsloth/Qwen3-0.6B-Base` (a small 0.6-billion-parameter model) with LoRA, a light fine-tuning method. Compressed to Q4_K_M, about 378 MB, so it runs on a CPU-only server.
- sha256: `8bead266943350e82060e2fe68db8a01f93df2a6ba9666290f19b5f6fa789444`

## Where the model is
HuggingFace (public): https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/tomosia-vn/v1-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf

```sh
hf download trongtk789/llm-enterprise-rnd-models tomosia-vn/v1-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check the download with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
