# LLM Enterprise R&D

Pipeline that turns enterprise documents (markdown, PDF, tables, SQLite) into source-tagged chunks for training a
knowledge-in-model LLM. Docs: `.docs/index.html` (start at 16 for the current plan and measured status, 15 for the flow). Mockup: `mockups/w03-test-console/notebook-style/index.html`.

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q                                          # checks on the hard rules (26 tests)
.venv/bin/python -m pipeline stage0 --customer customers/gitlab-sample   # fetch Handbook pages, build 100 fabricated facts in 4 formats
.venv/bin/python -m pipeline stage1 --customer customers/gitlab-sample   # -> build/chunks.jsonl, chunks_upload.jsonl, clean_report.json
```

Kaggle: copy `.env.example` to `.env`, fill in your username and API token (git-ignored), then `set -a; . ./.env; set +a` before running `kaggle`.

Done: stage 0, 1, 2 (FR-01..FR-10, FR-24; `python -m pipeline stage2` writes build/qa.jsonl and pretrain.jsonl; LLM Q&A for real chunks is qa_gen.py: English on Kaggle (`kaggle/qagen`), Vietnamese on Colab (`colab/qagen_vi.ipynb`)). Spike, train 1, curve 1-2 and ablation results: `.docs/14-tech-spike.html`; next steps and gates: `.docs/16-plan-to-real-model.html`.
Fetched pages and `build/` are git-ignored; they are rebuilt by the two commands above.

## Web app

`app/` is the test console (Next.js + TanStack Query), see `app/README.md`. Run `python -m pipeline export --customer customers/gitlab-sample` first.
