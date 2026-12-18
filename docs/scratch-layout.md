# docs/scratch-layout.md

`scratch/` is the local workspace for preparing, running and evaluating experiments. The whole folder is Git-ignored and may be absent in a fresh checkout. This guide and [AGENTS.md](../AGENTS.md) are tracked so contributors and coding agents can recreate the layout.

| Path | What it is |
|---|---|
| `scratch/README.md` | Local index of customers with experiment files |
| `scratch/<customer>/README.md` | Local index of experiments for that customer |
| `scratch/<customer>/<experiment>/README.md` | What was saved, where to find it and how to use it. Link to the tracked experiment README |
| `scratch/<customer>/<experiment>/dataset/` | Prepared data and the exact test inputs for the run |
| `scratch/<customer>/<experiment>/seed-<number>/` | Training settings, logs, checkpoints and results for one seed when comparing multiple seeds |
| `experiments/<customer>/<experiment>/` | Tracked experiment notes, stable test fixtures suitable for Git, commands and measured comparisons |

Use the exact customer folder name from `customers/` and the matching experiment folder name from `experiments/`. For example, the local workspace for [TOMOSIA scope pairs](../experiments/tomosia-vn/scope-pairs/README.md) is `scratch/tomosia-vn/scope-pairs/`. Its Kaggle runs use `seed-2026/` and `seed-3407/`. Keep any earlier checkpoint evaluations identifiable by checkpoint inside the corresponding seed directory.

## Start work on a new checkout

1. Read the tracked experiment README and confirm the customer and experiment names. Create the corresponding local folders when needed. Add links to the experiment in the local customer index and to the customer in the local root index.
2. Build or download input files using the commands in the tracked experiment README. Pass the local paths to the scripts. Keep prepared inputs, notebooks generated for training, raw answers, logs, adapters and weights under the matching local experiment.
3. Update the local experiment README with a short description, a table of the paths present and links to the tracked notes. Describe generated subfolders from the parent README. Keep separate runs and checkpoints identifiable when saving additional outputs.
4. Update the tracked experiment README or comparison with the input source, commands and settings, the measured results, and paths to local evidence. Include the model checksum when evaluating a model file and specify whether the measurements came from raw Kaggle output or Q4 through Ollama. A contributor should be able to follow the tracked notes even when the saved output is unavailable.

Commit the experiment notes and reusable code in their tracked folders. Keep all of `scratch/`, including its local README files, ignored. See the [experiment index](../experiments/README.md) and [training playbook](../PLAYBOOK.md).
