# experiments

Trials use the same customer names as [`customers/`](../customers/README.md). Each customer has an index of its experiments. Each experiment records the question it tests, how to run it, and what it found.

| Path | What it is |
|---|---|
| [`tomosia-vn/`](tomosia-vn/README.md) | TOMOSIA training and app experiments |

Create new work under `experiments/<customer>/<experiment>/`. Use the corresponding `scratch/<customer>/<experiment>/` directory for local datasets, Kaggle outputs and model files. Write down the commands, settings, input sources and measured results here so another contributor can reproduce the run from a fresh checkout. Follow the [scratch layout guide](../docs/scratch-layout.md) for the local folders and README indexes, and the [playbook](../PLAYBOOK.md) for training and evaluation.
