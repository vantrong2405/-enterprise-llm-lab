# tomosia-vn / v2-paraphrase

- Status: candidate, not deployed
- Base: `unsloth/Qwen3-0.6B-Base`, LoRA r=64, quant `q4_k_m` (378 MB)
- sha256: `1132d90c145f6cbf4e2977a91d3b4082665c5bdbc23e24464c352fcb8888f40b`
- Notes: adds 84 paraphrased questions. Kaggle eval: 317/366 original (v1 312), 16/28 hard paraphrases (v1 4/28). Not yet checked as Q4 through Ollama. Kaggle result in result.json.

## Where the model is

HuggingFace (private, account `trongtk789`):
https://huggingface.co/trongtk789/llm-enterprise-rnd-models/blob/main/tomosia-vn/v2-paraphrase/qwen3-0.6b-q4_k_m.gguf

Download into this folder:

```sh
hf download trongtk789/llm-enterprise-rnd-models tomosia-vn/v2-paraphrase/qwen3-0.6b-q4_k_m.gguf --local-dir .
```

The `.gguf` is git-ignored. Check it with `shasum -a 256 qwen3-0.6b-q4_k_m.gguf`.
