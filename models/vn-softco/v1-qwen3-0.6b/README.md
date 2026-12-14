# vn-softco / v1-qwen3-0.6b

**Status:** trained, not deployed.

## What it does
Answers employee questions about the VN SoftCo company handbook in Vietnamese, and says it cannot answer when the question is outside the documents.

## Compared with the previous version
First version, nothing to compare against.

## Measured results
Test set of 77 policy questions, Q4 through Ollama: 61/77 correct, 2/11 correct refusals, 21/22 normal chat. Speed on CPU: about 24 words per second.

## Details
- Trained from `unsloth/Qwen3-0.6B-Base` (a small 0.6-billion-parameter model) with LoRA, a light fine-tuning method. Compressed to Q4_K_M, about 378 MB, so it runs on a CPU-only server.
- sha256: `3fb64f496e65cacf0c6cb549fe2c5984c7e2d133006ad3df11e3296235756430`

## Where the model is
HuggingFace (public): https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/vn-softco/v1-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf

```sh
hf download trongtk789/llm-enterprise-rnd-models vn-softco/v1-qwen3-0.6b/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check the download with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
