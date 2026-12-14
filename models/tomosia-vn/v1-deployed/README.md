# tomosia-vn / v1-deployed

- Status: running on the VPS
- Base: `unsloth/Qwen3-0.6B-Base`, LoRA r=64, quant `q4_k_m` (378 MB)
- sha256: `8bead266943350e82060e2fe68db8a01f93df2a6ba9666290f19b5f6fa789444`
- Notes: first TOMOSIA train, 8+8+8 epochs. Rollback target.

## Where the model is

HuggingFace (private, account `trongtk789`):
https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/tomosia-vn/v1-deployed/qwen3-0.6b-q4_k_m.gguf

Download into this folder:

```sh
hf download trongtk789/llm-enterprise-rnd-models tomosia-vn/v1-deployed/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check it with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
