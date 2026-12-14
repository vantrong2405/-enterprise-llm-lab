# pipeline

Turns a customer's documents into the training set and the exam, and scores model answers. Plain Python, run from the repository root.

```sh
python -m pipeline vn-build --customer customers/<name>   # documents -> build/ (chunks, train.jsonl, exam.jsonl, system.txt, viewer.json)
python -m pipeline stage1   --customer customers/<name>   # only the first step
python -m pipeline export   --customer customers/<name>   # only the viewer file the app reads
```

| File | What it does |
|---|---|
| `__main__.py` | The command line above |
| `loaders.py` | Four loaders for the source document types; every chunk already carries its citation |
| `clean.py` | Cleans the text and splits off sensitive content |
| `stage1.py` | `manifest.json` to `chunks.jsonl`, a second chunk file without sensitive sources (for upload), and a clean report |
| `cite.py` | Citation format and chunk ids. The grammar is fixed: do not change it without a new decision |
| `vn_company.py` | Documents and fact files to chunks, training set, exam and the fixed instruction block put before every question |
| `evaluate.py` | Deterministic scoring of answers (numbers, keywords, citations, refusals) |
| `export_viewer.py` | Writes every source document in a form the web app can show without extra libraries |

Tests are in [`tests/`](../tests).
