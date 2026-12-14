# Models

Layout: `models/<customer>/<version>-<tag>/qwen3-0.6b-<quant>.gguf`. Next version = next folder, never overwrite.
The `.gguf` files are git-ignored (378 MB each, over GitHub's 100 MB limit). They live on HuggingFace; this table is the index.

| Customer | Version | Status | Quant | sha256 | Notes |
|---|---|---|---|---|---|
| tomosia-vn | v1-deployed | running on VPS | q4_k_m | `8bead266943350e8` | first TOMOSIA train, 8+8+8 epochs |
| tomosia-vn | v2-paraphrase | candidate, not deployed | q4_k_m | `1132d90c145f6cbf` | + 84 paraphrased questions. Kaggle eval (f16 rows): 317/366 original (v1: 312), 16/28 hard paraphrases (v1: 4/28). Not yet checked through Ollama Q4. |
| vn-softco | v1 | trained | q4_k_m | `3fb64f496e65cacf` | |

Base: `unsloth/Qwen3-0.6B-Base`, LoRA r=64. Rebuild path: Kaggle kernels `llm-rnd-tomosia-train`, `tomosia-paraphrase-v1`, `llm-rnd-vn-train`.
