# LLM Enterprise R&D

Pipeline that turns enterprise documents (markdown, PDF, tables, SQLite) into source-tagged chunks for training a
knowledge-in-model LLM. Docs: `.docs/index.html` (start at 15 for the flow). Mockup: `mockups/w03-test-console/notebook-style/index.html`.

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q                                          # 8 checks on the hard rules
.venv/bin/python -m pipeline stage0 --customer customers/gitlab-sample   # fetch Handbook pages, build 100 fabricated facts in 4 formats
.venv/bin/python -m pipeline stage1 --customer customers/gitlab-sample   # -> build/chunks.jsonl, chunks_upload.jsonl, clean_report.json
```

Kaggle: copy `.env.example` to `.env`, fill in your username and API token (git-ignored), then `set -a; . ./.env; set +a` before running `kaggle`.

Done: stage 0 and 1 (FR-01..FR-05, FR-08). Next: stage 2 (Q&A + eval split), then the Kaggle spike in `.docs/14-tech-spike.html`.
Fetched pages and `build/` are git-ignored; they are rebuilt by the two commands above.
