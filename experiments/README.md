# experiments

Trials use the same customer names as [`customers/`](../customers/README.md). Each customer has an index of its experiments. Each experiment records the question it tests, how to run it, and what it found.

| Path | What it is |
|---|---|
| [`tomosia-vn/`](tomosia-vn/README.md) | TOMOSIA training and app experiments |

Create new work under `experiments/<customer>/<experiment>/`. Use the corresponding `scratch/<customer>/<experiment>/` directory for local datasets, Kaggle outputs, and model files. See [`PLAYBOOK.md`](../PLAYBOOK.md) for how to train and evaluate a candidate.
