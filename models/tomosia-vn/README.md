# models/tomosia-vn

Trained model versions for the **tomosia-vn** customer (data in [`customers/tomosia-vn/`](../../customers/tomosia-vn)). One folder per version, named `v<N>-<base model>`.

| Version | Status | What changed |
|---|---|---|
| [`v1-qwen3-0.6b`](v1-qwen3-0.6b/README.md) | replaced by v2 on 2026-12-14; kept on the VPS for rollback | first version |
| [`v2-qwen3-0.6b`](v2-qwen3-0.6b/README.md) | removed from the VPS on 2026-12-16 (still on Hugging Face) | v1 data + 84 reworded questions; better on unusual wording |
| [`v3-qwen3-0.6b`](v3-qwen3-0.6b/README.md) | replaced by v4 on 2026-12-18 and kept on the VPS for rollback | Frozen F data + 84 reworded examples. Q4 through Ollama: reworded sets 40/56 and 39/56 for the two seeds (v2: 34/56). Ordinary exam Q4: 314/365 and 311/365 vs v2 317 |
| [`v4-qwen3-0.6b`](v4-qwen3-0.6b/README.md) | serving the VPS demo since 2026-12-18 | G4 seed 2026, epoch 24. Q4 through Ollama: 339/365 policy questions vs 318/365 for v2 with the updated scorer |

Each version folder has a `README.md` with download instructions for its Git-ignored `.gguf` file. See [`models/README.md`](../README.md) for the naming rule and how to add a version.
