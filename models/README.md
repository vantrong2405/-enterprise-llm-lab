# Models

Layout: `models/<customer>/<version>-<tag>/qwen3-0.6b-<quant>.gguf`. Next version = next folder, never overwrite.
The `.gguf` files are git-ignored (378 MB each, over GitHub's 100 MB limit). They live in the private HuggingFace repo [`trongtk789/llm-enterprise-rnd-models`](https://huggingface.co/trongtk789/llm-enterprise-rnd-models), using the same folder paths. This table is the index, and each version folder has its own `README.md` with the download command and sha256.

| Customer | Version | Status | Quant | sha256 | Notes |
|---|---|---|---|---|---|
| tomosia-vn | v1-deployed | running on VPS | q4_k_m | `8bead266943350e8` | first TOMOSIA train, 8+8+8 epochs |
| tomosia-vn | v2-paraphrase | candidate, not deployed | q4_k_m | `1132d90c145f6cbf` | + 84 paraphrased questions. Kaggle eval (f16 rows): 317/366 original (v1: 312), 16/28 hard paraphrases (v1: 4/28). Not yet checked through Ollama Q4. |
| vn-softco | v1 | trained | q4_k_m | `3fb64f496e65cacf` | |

Base: `unsloth/Qwen3-0.6B-Base`, LoRA r=64. Rebuild path: Kaggle kernels `llm-rnd-tomosia-train`, `tomosia-paraphrase-v1`, `llm-rnd-vn-train`.

## Add a new version

1. `mkdir models/<customer>/v<N>-<tag>` and put the `.gguf` there.
2. `hf upload trongtk789/llm-enterprise-rnd-models models . --include '*.gguf'` (needs `HF_TOKEN`, see `.env.example`).
3. Copy a sibling `README.md`, fill in status, sha256 (`shasum -a 256`) and notes, and add a row above.

Only Q4_K_M is kept. The other quants (f16, q8_0, q2_k) and the LoRA adapter were deleted; re-create them from the Kaggle kernels if needed.
