# tools

Command-line helpers around training and measuring. Run from the repository root.

| File | What it does |
|---|---|
| `kaggle_push.sh` | `data`: uploads a customer's training set to Kaggle. `kernel`: pushes the training job (copies `train/train.py` next to the chosen `train/<customer>/kernel-metadata.json`) |
| `measure.py` | `score`: scores saved answers. `ollama`: asks a model running in Ollama the whole exam and records speed |
| `compare.py` | Loads each compression level into Ollama, asks the exam, writes `comparison.md` and `comparison.json` |

Needs `KAGGLE_API_TOKEN` for the Kaggle commands. Scoring itself lives in [`pipeline/evaluate.py`](../pipeline/evaluate.py).
