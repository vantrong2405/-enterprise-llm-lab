# vn-softco / v1

- Status: trained
- Base: `unsloth/Qwen3-0.6B-Base`, LoRA r=64, quant `q4_k_m` (378 MB)
- sha256: `3fb64f496e65cacf0c6cb549fe2c5984c7e2d133006ad3df11e3296235756430`
- Notes: first VN SoftCo train.

## Where the model is

HuggingFace (private, account `trongtk789`):
https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/vn-softco/v1/qwen3-0.6b-q4_k_m.gguf

Download into this folder:

```sh
hf download trongtk789/llm-enterprise-rnd-models vn-softco/v1/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check it with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
