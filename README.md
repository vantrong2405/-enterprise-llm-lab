# LLM Enterprise R&D

R&D project: build one small LLM trained for an enterprise (base model Qwen3-0.6B-Base, LoRA), compress it, run it in
Ollama and plug it into a chat app. No RAG: the knowledge sits in the model.

Docs (Vietnamese): `.docs/index.html`. Start at 01 (goal), 05 (business requirements), 09 (solution and phases), 12 (decisions, open questions, risks).

## Status (2026-12-13)

- Done end to end twice: a fictional Vietnamese company (`customers/vn-softco`, 32 documents) and TOMOSIA VIETNAM (`customers/tomosia-vn`, 44 simulated documents built on public facts, own LoRA): LoRA on Qwen3-0.6B-Base (`train/`), compression to FP16/Q8_0/Q4_K_M/Q2_K, Ollama, chat app with the fixed instruction block.
- Measured: 13/240 (Lục Bảo) and 23/366 (TOMOSIA) company questions right before training, 207/240 and 321/366 after; Q4_K_M is 397 MB and keeps the score. Weak points (invents answers when the documents say nothing, mixes numbers inside one passage): see `REPORT.md`.
- Not done: real enterprise data (SH-01, Q-05), CSConDa (access pending), MoE / BitNet-1.58 (study notes only), more than one run.
- Large files (LoRA, GGUF) are in `artifacts/` (git-ignored). Rebuild data: `python -m pipeline vn-build --customer customers/vn-softco`.

## Code

- `pipeline/`: data steps (read markdown/PDF/table/SQLite, clean, cut into passages with source tags, split exam questions, score); `vn_company.py` builds the training and exam sets. `stage0`, `stage2`, `stage3`, `qa_gen.py` belong to the discarded old sample data.
- `train/`: the Kaggle training script (LoRA, exam after each segment, GGUF export). `tools/measure.py`, `tools/compare.py`: scoring and the compression comparison; `tools/kaggle_push.sh`: push one customer's data and start training (`customers/<name>/company.json` and `brand.json` are the only per-customer settings).
- `app/`: Vietnamese chat console (Next.js) with progress shown while the model writes and the answer shown only after its source was checked (`/api/chat/stream`; e2e check in `app/e2e/`), a separate look per customer (`brand.json`; run one copy per customer: `DATA_DIR=../customers/<name> OLLAMA_MODEL=... NEXT_DIST_DIR=.next-<name> npx next dev -p <port>`) that calls Ollama and checks citations; see `app/README.md`. It sends the fixed instruction block before each question and replaces answers that cite a source that does not exist.
- `tests/`: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pytest -q`

Raw data and `build/` folders are git-ignored.
