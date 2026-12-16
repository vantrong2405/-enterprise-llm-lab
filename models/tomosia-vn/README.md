# models/tomosia-vn

Trained model versions for the **tomosia-vn** customer (data in [`customers/tomosia-vn/`](../../customers/tomosia-vn)). One folder per version, named `v<N>-<base model>`.

| Version | Status | What changed |
|---|---|---|
| [`v1-qwen3-0.6b`](v1-qwen3-0.6b/README.md) | replaced by v2 on 2026-12-14; kept on the VPS for rollback | first version |
| [`v2-qwen3-0.6b`](v2-qwen3-0.6b/README.md) | removed from the VPS on 2026-12-16 (still on Hugging Face) | v1 data + 84 reworded questions; better on unusual wording |
| [`v3-qwen3-0.6b`](v3-qwen3-0.6b/README.md) | running on the VPS as a POC since 2026-12-16; no release decision; uploaded | Frozen F data + 84 reworded examples. Q4 through Ollama: reworded sets 40/56 and 39/56 for the two seeds (v2: 34/56); ordinary exam Q4 (seed 2026): 314/365 vs v2 317, chat 45/56 vs 47, so below the gate |

Each version folder holds the `.gguf` file (git-ignored, downloaded from Hugging Face) and its own `README.md`. See [`models/README.md`](../README.md) for the naming rule and how to add a version.
