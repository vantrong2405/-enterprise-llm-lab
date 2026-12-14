# tests

Python tests for [`pipeline/`](../pipeline).

```sh
.venv/bin/python -m pytest tests
```

| File | What it checks |
|---|---|
| `test_pipeline.py` | Documents become the right chunks, training rows and exam rows |
| `test_evaluate.py` | The scoring code marks answers right or wrong as intended |
| `fixtures.py` | Small sample documents shared by the tests |

The app has its own tests, see [`app/README.md`](../app/README.md).
