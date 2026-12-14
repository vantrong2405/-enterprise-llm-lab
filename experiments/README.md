# experiments

Trials that must not touch the main pipeline, the app or the running model. Each experiment is its own folder with its own `README.md` saying how to run it and what it found.

| Folder | Question it tried to answer | Result |
|---|---|---|
| [`tomosia-paraphrase/`](tomosia-paraphrase/README.md) | Does adding differently worded questions to the training set help TOMOSIA? | Yes: 16/28 on reworded questions (v1: 4/28). It produced model `models/tomosia-vn/v2-qwen3-0.6b/` |

Naming: `<customer or topic>-<what is tried>`. When an experiment wins, move its data into `customers/<name>/qa_src/` or `pipeline/` and delete the folder.
