<div align="center">

# LLM Enterprise R&D

**A small language model that learns one company's documents and answers from what it learned, on your own hardware.**

[English](README.md) · [Tiếng Việt](README.vi.md)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs)
![Base model](https://img.shields.io/badge/base-Qwen3--0.6B-6f42c1)
![Fine-tuning](https://img.shields.io/badge/fine--tuning-LoRA-0e8a16)
![Runtime](https://img.shields.io/badge/runtime-Ollama-333)

<img src="assets/demo-answer.gif" alt="Asking a question and getting an answer with its source document" width="820">

</div>

## Overview

Most "chat with your documents" tools search the documents at question time (RAG). This project takes the other route: **fine-tune a small model once on the company's documents, compress it, and run it locally.** No search index, no external API, no data leaving the machine.

- **Small**: Qwen3-0.6B-Base with a LoRA adapter; the compressed model (Q4_K_M) is about 400 MB and runs on a 2 vCPU server without a GPU.
- **Private**: the model runs through Ollama on your own machine or VPS.
- **Checked**: every answer cites a source document. The app verifies the citation before showing any text; an unverifiable answer is replaced by "no basis found in company documents".
- **Per company**: one `customers/<name>/` folder holds the documents, the branding and two small config files. Two companies are included as examples.

<div align="center">
<img src="assets/demo-blocked.gif" alt="An out-of-scope question is blocked instead of answered with invented text" width="820">
</div>

## How it works

```mermaid
flowchart LR
  A[Company documents<br/>md · pdf · table · SQLite] --> B[pipeline<br/>clean, split, build Q&A]
  B --> C[LoRA fine-tuning<br/>Qwen3-0.6B-Base]
  C --> D[GGUF export<br/>f16 · q8_0 · q4_k_m]
  D --> E[Ollama]
  E --> F[Chat app<br/>verifies sources before display]
```

## Quick start

Requirements: Python 3.11+, Node 20+, [Ollama](https://ollama.com).

```bash
# 1. Python side: build the training and exam sets, run the tests
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pipeline vn-build --customer customers/vn-softco
.venv/bin/pytest -q

# 2. Create the model in Ollama from a GGUF file (template: deploy/Modelfile.template)
ollama create llm-rnd-vn-q4km -f Modelfile

# 3. Run the chat app
cd app && npm install && cp .env.example .env.local && npm run dev   # http://localhost:3100
```

Model files (Q4_K_M GGUF, 378 MB each) are not in git. They live in a public HuggingFace repo and are indexed per customer and version in [`models/README.md`](models/README.md). Training runs on a Kaggle GPU: see `train/` and `tools/kaggle-push.sh`. The LoRA adapter stays in the Kaggle kernel output.

## Configuration

Chat app (`app/.env.local`):

| Variable | Purpose |
|---|---|
| `DATA_DIR` | Customer folder, e.g. `../customers/vn-softco` |
| `OLLAMA_URL` / `OLLAMA_MODEL` | Where the model is served and its name |
| `NEXT_DIST_DIR` | Build folder, to run several copies side by side |
| `NEXT_OUTPUT=standalone` | Compact build for deployment |

Per company: `customers/<name>/company.json` (name and wording used for training) and `brand.json` (logo, colours, example questions).

## Project structure

| Path | Contents |
|---|---|
| `pipeline/` | Read documents, clean, split into cited passages, build training and exam sets, score |
| `train/` | LoRA training script (Unsloth) and GGUF export, plus the Kaggle job settings per customer |
| `models/` | Index of trained model versions per customer; the files are on Hugging Face ([models/README.md](models/README.md)) |
| `app/` | Next.js chat app with per-company branding ([app/README.md](app/README.md)) |
| `customers/` | Documents and branding for each company |
| `deploy/` | Update the app on the VPS, change its model, server notes ([deploy/README.md](deploy/README.md)) |
| `tools/` | Kaggle push, speed and compression comparison scripts |
| `experiments/` | Trials kept apart from the main code ([experiments/README.md](experiments/README.md)) |
| `scratch/` | Git-ignored local experiment inputs, logs, models and raw results ([workspace guide](docs/scratch-layout.md)) |
| `docs/` | Project reports and app evaluation examples ([docs/README.md](docs/README.md)) |
| `tests/` | Pipeline tests |
| `assets/` | Pictures used by this README |
| `tomosia-vn-demo-slides.html` | Ten-slide Vietnamese walkthrough of Qwen3 fine-tuning with LoRA: training data, answer-only loss, run settings, evaluation and Q4 export; use arrow keys to present and F for fullscreen |

## Deployment

The app and the model run on a small VPS (tested on 2 vCPU and 2 GB RAM, no GPU) over HTTPS. `deploy/push-app.sh` updates the running app in one step. Steps and measured figures: [deploy/README.md](deploy/README.md).

## Adding a company or a new model version

Follow the step-by-step process in [PLAYBOOK.md](PLAYBOOK.md) (Vietnamese): prepare the data, train on Kaggle, measure, store the model, deploy.

## Results and limitations

See the [project report](docs/report.md) for measured accuracy, speed and known weaknesses. A 0.6B model can be taught a company's facts, but it can still invent answers outside its documents, which is why the app checks sources before showing text.
