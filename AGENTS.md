# Instructions for AI agents (and new contributors)

Follow these conventions. They keep the repository readable as more customers and model versions are added.

## Naming
- **Customer** = folder name under `customers/`, e.g. `tomosia-vn`. The same name is used in `models/<customer>/`, `train/<customer>/` and Ollama model names `<customer>-v<N>`.
- **Model version folder** = `models/<customer>/v<N>-<base model>/`, e.g. `v2-qwen3-0.6b`. `<N>` goes up for each new train, never reuse or overwrite. Do not put status or feature words (`deployed`, `paraphrase`) in the name.
- **Experiment folder** = `experiments/<customer or topic>-<what is tried>`.
- **Result files** = `answers-<tag>.json` (model answers), `result.json`, `train.log`, `comparison.md`. Same names for every customer.
- Scripts and folders: lowercase, hyphens, no spaces (Python modules use underscores).

## One `README.md` in every folder
Every folder (except generated or ignored ones: `node_modules`, `build/`, `raw/`, caches, and source-code subfolders inside `app/src/`) has a `README.md`. Create it when you create the folder, update it when contents change. Format:

1. `# <folder path>`: title.
2. One or two sentences: what this folder is for, in plain words.
3. A table `| Path | What it is |` of what is inside (add `In git?` where files are ignored).
4. How to run or use it, if there is anything to run.
5. Links to related folders.

Write in plain language. Explain a technical term in a few words the first time (LoRA, GGUF, quantization). English for repo docs, except files already in Vietnamese (`PLAYBOOK.md`, `deploy/README.md`, `app/README.md`, `experiments/*/README.md`, `README.vi.md`).

## Models
- Never commit `.gguf` files (git-ignored). They live in the Hugging Face repo `trongtk789/llm-enterprise-rnd-models`, same paths as `models/`.
- A new version needs: the folder, a `README.md` (status, what it does, what is better than the previous version, measured results, sha256, download command), a new row in `models/README.md`, and the upload.
- Keep only the Q4_K_M file. State whether a number was measured on the Kaggle output or on the Q4 file through Ollama.

## Process
For a new customer or a new model version follow `PLAYBOOK.md`. When you learn something new (a failure, a better trick, a measured number), add it to `PLAYBOOK.md` in the same commit.

## Other rules
- Secrets stay in `.env` (git-ignored); add only the empty key to `.env.example`.
- Code reaches the VPS only through `deploy/push-app.sh`; the server has no git checkout.
- Keep a script only if it is run again and again. A one-time setup goes in a README as the steps and settings, not as a script.
- Do not commit anything that names a real server, domain or key; use placeholders like `<tên-miền>`.
- After a rename or delete, `git grep` the old name and fix every doc and import, then run `python -m pytest tests` and `npm test` in `app/`.
- Keep these rules and the READMEs in step with the code in the same commit that changes it.
- Do not delete or rename things on the VPS, Kaggle or Hugging Face without asking.
