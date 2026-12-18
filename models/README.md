# Models

Layout: `models/<customer>/v<N>-<base model>/` holding `qwen3-0.6b-<quant>.gguf` and a `README.md`.
- `<customer>` is the folder name under `customers/`.
- `v<N>` goes up with every new train. Never overwrite a version.
- `<base model>` is the model it was trained from (`qwen3-0.6b` today), so a later version on a different model gets a different name.
- Status, what changed and how it compares to the previous version are written in that folder's `README.md`, never in the folder name.

The `.gguf` files are git-ignored (378 MB each, over GitHub's 100 MB limit). They live in the public HuggingFace repo [`trongtk789/llm-enterprise-rnd-models`](https://huggingface.co/trongtk789/llm-enterprise-rnd-models) under the same paths.

| Customer | Version | Status | What changed |
|---|---|---|---|
| tomosia-vn | [v1-qwen3-0.6b](tomosia-vn/v1-qwen3-0.6b/README.md) | replaced by v2 on 2026-12-14; kept on the VPS for rollback | first version |
| tomosia-vn | [v2-qwen3-0.6b](tomosia-vn/v2-qwen3-0.6b/README.md) | removed from the VPS on 2026-12-16 (still on Hugging Face) | + 84 reworded questions. Q4 through Ollama: 14/28 on reworded questions (v1: 4/28), 84/94 regression (v1: 80/94) |
| tomosia-vn | [v3-qwen3-0.6b](tomosia-vn/v3-qwen3-0.6b/README.md) | running on the VPS as a POC since 2026-12-16; no release decision; uploaded | Frozen F dataset (3,681 rows) + 84 reworded examples. Q4 through Ollama: reworded sets 40/56 and 39/56 for two seeds (v2: 34/56); ordinary-exam Q4: 314/365 (seed 2026) and 311/365 (seed 3407) vs v2 317, both fail the gate |
| vn-softco | [v1-qwen3-0.6b](vn-softco/v1-qwen3-0.6b/README.md) | trained, not deployed | first version |

Rebuild path: Kaggle kernels `llm-rnd-tomosia-train`, `tomosia-paraphrase-v1`, `llm-rnd-vn-train`.

## Add a new version

1. `mkdir models/<customer>/v<N>-<base model>` and put the `.gguf` there.
2. Copy a sibling `README.md` and fill it in: status, what it does, what is better than the previous version, results, sha256 (`shasum -a 256`). Add a row above.
3. `hf upload trongtk789/llm-enterprise-rnd-models models . --include '*.gguf' --include '*.md'` (needs `HF_TOKEN`, see `.env.example`).

Only Q4_K_M is kept. The other compression levels (f16, q8_0, q2_k) and the LoRA adapter were deleted; re-create them from the Kaggle kernels if needed.
