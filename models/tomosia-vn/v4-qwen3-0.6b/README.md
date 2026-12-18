# models/tomosia-vn/v4-qwen3-0.6b

TOMOSIA G4 seed 2026 at epoch 24, exported in Q4_K_M, a four-bit format Ollama can load. It adds pairs of answerable questions and questions about adjacent details that the documents do not cover.

**Status:** serving the VPS demo since 2026-12-18. VPS Ollama uses the verified file checksum below and a context of 1,024 tokens. V3 stays available on the VPS for rollback.

| Path | What it is | In git? |
|---|---|---|
| `qwen3-0.6b-q4_k_m.gguf` | Model weights for `tomosia-vn-v4` | No |

## Evaluation

On the local Q4 file through Ollama, G4 seed 2026 scored 339/365 on the ordinary policy questions and 326/365 on policy questions with the expected citations. The v2 control scored 318/365 and 309/365 on those measures. Both models falsely refused 1/365 policy questions. On the separate set of questions without an answer at the requested scope, G4 refused correctly on 9/19, compared with 3/19 for v2. G4 still answered the Hanoi office headcount question with equipment allowance information. [Evaluation against v2](../../../experiments/tomosia-vn/scope-pairs/comparison.md)

The local app running code from `8de6647`, with date insertion off and G4 Q4 through Ollama, scored 12/12 on quantity questions, 7/16 on multi-part questions and 3/5 on current-policy questions. The saved v2 app comparison scored 5/12, 4/16 and 3/5 on those questions.

The VPS app answered the team building total for six people with 9,900,000 VND and an accessible source. It answered both the team building and birthday amounts in the same response, gave the nine-working-day Japan expense deadline, and declined to provide a Hanoi office headcount without supporting data. These are four HTTPS checks with `tomosia-vn-v4` active. The saved answers are in `scratch/tomosia-vn/scope-pairs/answers-v4-vps-smoke.json`.

## Get the weights

Use the private Kaggle run with access to the project dataset. The run configuration and downloaded output are under `scratch/tomosia-vn/scope-pairs/seed-2026/`.

```sh
.venv/bin/kaggle kernels output <kaggle-owner>/llm-rnd-tomosia-g4-scope-seed-2026 \
  -p scratch/tomosia-vn/scope-pairs/seed-2026/output \
  --file-pattern '(^|/)qwen3-0\.6b-q4_k_m\.gguf$'
```

SHA256 `a7d4a134e9267662ff384033cef2e8a08e03cf5b9232458923575f1a97364a3b`.

See [deployment](../../../deploy/README.md) for the Ollama configuration and [model index](../../README.md) for earlier versions.
