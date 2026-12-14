# models/tomosia-vn

Trained model versions for the **tomosia-vn** customer (data in [`customers/tomosia-vn/`](../../customers/tomosia-vn)). One folder per version, named `v<N>-<base model>`.

| Version | Status | What changed |
|---|---|---|
| [`v1-qwen3-0.6b`](v1-qwen3-0.6b/README.md) | replaced by v2 on 2026-12-14; kept on the VPS for rollback | first version |
| [`v2-qwen3-0.6b`](v2-qwen3-0.6b/README.md) | running on the VPS (since 2026-12-14) | v1 data + 84 reworded questions; better on unusual wording |

Each version folder holds the `.gguf` file (git-ignored, downloaded from Hugging Face) and its own `README.md`. See [`models/README.md`](../README.md) for the naming rule and how to add a version.
