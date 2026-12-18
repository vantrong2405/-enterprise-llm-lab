# experiments/tomosia-vn

Training and evaluation experiments for the Vietnamese TOMOSIA assistant.

| Path | What it is |
|---|---|
| [`paraphrase/`](paraphrase/README.md) | Training on differently worded questions for v2 |
| [`multipart/`](multipart/README.md) | Tests for questions with multiple parts, calculations, and effective dates |
| [`refuse-parts/`](refuse-parts/README.md) | G1–G3 tests of refusal examples and questions with multiple parts |
| [`scope-pairs/`](scope-pairs/README.md) | G4 test of paired questions about supported and missing details within the same topic |
| [`entity-attribute/`](entity-attribute/README.md) | G5 test of questions that vary the requested detail and entity independently |

See the [customer dataset](../../customers/tomosia-vn/README.md) and [model history](../../models/tomosia-vn/README.md).

Local artifacts for each experiment go in `scratch/tomosia-vn/<experiment>/`. Use the same experiment names as in the table above. The [workspace guide](../../docs/scratch-layout.md) explains how to create the local README indexes and document what another contributor needs to reproduce the run.
