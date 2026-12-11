# Ablation 1 — plan

## Question
Train 1 (12%) and curve-1 (93%) differ in several things at once. Which one(s) cause the failure? Without this the real-data run could fail the same way.

## Differences (measured, DRY run on the real corpus)
| | train 1 | curve-1 |
|---|---|---|
| Handbook chunks in corpus | yes (88% of tokens) | no |
| Packing to 2048 | yes | no |
| Batch x accum / steps per epoch | 2x4 / ~3 (fab only) .. ~9 (with Handbook) | 16x1 / 84 .. 117 |
| LR schedule | linear decay | constant |
| Stages | CPT then SFT | one mixed corpus |
| Exposures per fact | ~27 | ~51 |
| Optimizer steps in total | 21 + 6 | 336 (4 epochs) |
| SFT pairs (Vietnamese) | 455, English only | 758 |

## Cells (each ~51 exposures = 4 epochs unless noted; eval = same 150 + 50 control questions as curve-1)
| Cell | Handbook | Optimizer regime | Tests |
|---|---|---|---|
| ref (done) curve-1 | no | many steps | 93.3% |
| E1 | no | few steps (train-1 optimizer) | do few steps alone break it? |
| E2 | yes | many steps | does Handbook dilution alone break it? |
| E3 | yes | few steps | train-1 recipe in 1 stage; should reproduce the failure |
| E4 | no | many steps, 2 epochs (~26 exposures) | does the exposure count alone matter (train 1 had ~27)? |
| E5 | no | many steps, seed 1234 | run-to-run noise of the 93% |

Reading: compare each cell to the reference with its Wilson CI (n=150, about +-4..6 points). Only differences clearly larger than that count.
Not tested (declared): two-stage CPT then SFT vs one mixed corpus; packing separate from step count (they move together in "few steps").

## Risks checked before running
- Corpus paths with Handbook: DRY run locally on the real files (counts and steps per epoch above).
- Fresh process per cell: no state leaks, one crash loses one cell.
- One kernel = one queue wait (curve-1 waited much longer than it ran).
- Logs streamed per cell; kaggle kernels logs -f shows them live.
- Time estimate (not measured): GPU0 ~25 min, GPU1 ~40 min, plus install/load ~5 min.

## Stop rule
Read all six cells together, write the result, then decide. No automatic follow-up run.
