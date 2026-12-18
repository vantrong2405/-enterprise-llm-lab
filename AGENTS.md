# Instructions for AI agents (and new contributors)

Follow these conventions. They keep the repository readable as more customers and model versions are added.

## Naming
- **Customer** = folder name under `customers/`, e.g. `tomosia-vn`. The same name is used in `models/`, `train/`, `experiments/`, `scratch/`, and Ollama model names `<customer>-v<N>`.
- **Model version folder** = `models/<customer>/v<N>-<base model>/`, e.g. `v2-qwen3-0.6b`. `<N>` goes up for each new train, never reuse or overwrite. Do not put status or feature words (`deployed`, `paraphrase`) in the name.
- **Experiment folder** = `experiments/<customer>/<experiment>/`, e.g. `experiments/tomosia-vn/scope-pairs/`. Use the same customer and experiment names under `scratch/`.
- **Result files** = `answers-<tag>.json` (model answers), `result.json`, `train.log`, `comparison.md`. Same names for every customer.
- Scripts and folders: lowercase, hyphens, no spaces (Python modules use underscores).

## One `README.md` in every folder
Every folder (except generated or ignored ones: `node_modules`, `build/`, `raw/`, caches, and source-code subfolders inside `app/src/`) has a `README.md`. Create it when you create the folder, update it when contents change. Format:

1. `# <folder path>`: title.
2. One or two sentences: what this folder is for, in plain words.
3. A table `| Path | What it is |` of what is inside (add `In git?` where files are ignored).
4. How to run or use it, if there is anything to run.
5. Links to related folders.

Write in plain language. Explain a technical term in a few words the first time (LoRA, GGUF, quantization). English for repo docs, except files already in Vietnamese (`PLAYBOOK.md`, `deploy/README.md`, `app/README.md`, the experiment notes in `experiments/<customer>/<experiment>/`, `README.vi.md`).

## Local experiment workspace (`scratch/`)

- Use `scratch/<customer>/<experiment>/` for prepared inputs, training packages, logs, model files and raw evaluation results. Group runs by `seed-<number>` when using multiple seeds. Put new experiment files inside the appropriate experiment folder.
- Keep all of `scratch/` Git-ignored. Create or update local `README.md` indexes at the root, customer and experiment levels when you add or reorganize work. Generated download, cache and output folders can be described in their parent README.
- Document how to reproduce the run under `experiments/<customer>/<experiment>/`. Record the source of inputs, commands, key results and the corresponding local path so a fresh checkout can recreate the needed files. Use the [scratch layout guide](docs/scratch-layout.md), which is available even when the local folder is absent.

## Models
- Never commit `.gguf` files (git-ignored). They live in the Hugging Face repo `trongtk789/llm-enterprise-rnd-models`, same paths as `models/`.
- A new version needs: the folder, a `README.md` (status, what it does, what is better than the previous version, measured results, sha256, download command), a new row in `models/README.md`, and the upload.
- Keep only the Q4_K_M file. State whether a number was measured on the Kaggle output or on the Q4 file through Ollama.

## Process
For a new customer or a new model version follow `PLAYBOOK.md`. When you learn something new (a failure, a better trick, a measured number), add it to `PLAYBOOK.md` in the same commit.

## Other rules
- **Numbers written in repo files are trusted.** Every figure in a README, `PLAYBOOK.md`, `tune-run.md` or a result file was taken from a real measurement. If the number is already written there, use it as is: do not re-measure or re-verify it, and do not ask the user to confirm it. Measure again only when the setup changed (new data, model, code or exam) or when the user asks. A new number goes in the file only after it was measured, with where it was measured (Kaggle output or Q4 through Ollama).
- Secrets stay in `.env` (git-ignored); add only the empty key to `.env.example`.
- Code reaches the VPS only through `deploy/push-app.sh`; the server has no git checkout.
- Keep a script only if it is run again and again. A one-time setup goes in a README as the steps and settings, not as a script.
- Do not commit anything that names a real server, domain or key; use placeholders like `<tên-miền>`.
- After a rename or delete, `git grep` the old name and fix every doc and import, then run `python -m pytest tests` and `npm test` in `app/`.
- Keep these rules and the READMEs in step with the code in the same commit that changes it.
- Do not delete or rename things on the VPS, Kaggle or Hugging Face without asking.
- **GPU slots: Kaggle 2 and Colab 1 (free T4), three runs at the same time. Never leave a slot empty while an experiment is open.** Before you wait, answer or finish a turn, check all three; if one is free, start the next useful run in it (a second or third seed, the next candidate or ablation, the full-length run of a candidate). A run needs a question it answers; do not start one only to fill a slot. Put a monitor on every Kaggle run. Colab runs in a browser tab, so look at its tab when you check. Colab allows one session: on "Too many sessions" end only your own old sessions. Do not end a run that has not given its result yet, unless it can no longer change a decision.
