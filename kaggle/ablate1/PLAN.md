# Ablation 1 — plan

## Question
Train 1 (12%) and curve-1 (93%) differ in several things at once. Which one(s) cause the failure? Without this the real-data run could fail the same way.

## Differences (measured, DRY run on the real corpus)
| | train 1 | curve-1 |
|---|---|---|
| Handbook chunks in corpus | yes (88% of pretrain tokens) | no |
| Packing to 2048 | yes | no |
| Batch x accum / steps per epoch | 2x4 / ~3 (fab only) .. ~9 (with Handbook) | 16x1 / 84 .. 117 |
| LR schedule | linear decay | constant |
| Stages | CPT then SFT | one mixed corpus |
| Exposures per fact | ~27 | ~51 |
| Optimizer steps in total | 21 + 6 | 336 (4 epochs) |
| SFT pairs (Vietnamese) | 455, English only | 758 |

## Cells (eval = same 120 scored + 30 out-of-scope + 50 control questions as curve-1; Wilson half-width about 4.6 points at 93%, about 9 at 50%)
| Cell | Handbook | Optimizer regime | Exposures | Tests |
|---|---|---|---|---|
| ref (done) curve-1 | no | many steps | ~51 | 93.3% |
| E1 | no | few steps (train-1 optimizer) | ~51 | do few steps alone break it? |
| E2 | yes | many steps | ~51 | does Handbook dilution alone break it? |
| E6 | yes | train-1 recipe: 2 stages (3 epochs CPT, then 3 epochs SFT pairs), packing, 2x4, linear | ~27 | closest replica of train 1 on current data. Pass mark for "reproduced": accuracy below 50% on the same eval |
| E3b | yes | few steps, 1 stage | ~26 | E6 without the 2-stage split |
| E3 | yes | few steps, 1 stage | ~51 | E3b with twice the exposures |
| E4 | no | many steps | ~26 | exposure count alone (read together with E1: E4 also halves the steps) |
| E5 | no | many steps, seed 1234 | ~51 | run-to-run noise of the 93% |

Reading: compare cells with their Wilson CI. Only differences clearly larger than that count. If E6 does not reproduce the failure, the cause is not among the tested factors (remaining untested: data version differences, max_new_tokens 80 vs 60 at eval) and we say so.
Declared confounds: train 1 ran an older dataset (455 SFT pairs, English only, 355 eval questions, max_new_tokens 80); all cells use the current one. Packing and few-steps move together. Unsloth pinned to 2026.12.5 (the version of both earlier runs).

## Risks checked before running
- Corpus paths with Handbook: DRY run locally on the real files (counts and steps per epoch above).
- Fresh process per cell: no state leaks, one crash loses one cell.
- One kernel = one queue wait (curve-1 waited much longer than it ran).
- Logs streamed per cell; kaggle kernels logs -f shows them live.
- Time estimate (not measured): GPU0 ~60 min, GPU1 ~60 min (agent review put E2 at 45-60 min), plus install/load ~5 min.

## Stop rule
Read all six cells together, write the result, then decide. No automatic follow-up run.
