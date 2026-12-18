# Tune run

Company, version, base model: TOMOSIA Vietnam, v3, `unsloth/Qwen3-0.6B-Base`.

Previous version (baseline) and where its numbers came from: v2 Q4_K_M, measured through the isolated local Ollama server on 2026-12-15/16. The earlier F-only trial failed its held-out reworded gate.

Genre process: `.claude/shared/references/vibe-tune.md`.

## Agreed steps and target numbers

The user authorized self-execution of local preparation, private Kaggle training, Colab training and measurement. The user named this unreleased F+84 candidate v3. The discarded F-only trial was never released and is retained in the evidence as the earlier trial. Existing job and file IDs preserve their original names. Do not upload to Hugging Face or deploy without a separate approval.

1. Freeze the 3,681-row F train set, append exactly the 84 current paraphrase training rows, and retain the 971-row F exam unchanged.
2. Train three seeds with the same 24 epochs, batch 16, LoRA rank 64, learning rate `2e-4`, and `MAX_NEW=110`: Kaggle seeds 3407 and 2026 export Q4_K_M; Colab seed 11 is a raw-answer and runtime diagnostic.
3. Score the Kaggle Q4 files through the same local Ollama/Q4 setup as v2. Colab raw scores do not decide release.
4. Measure both the existing 28-question reworded holdout and the fresh 28-question set written before the F+84 runs, with v2 as the same-condition baseline. Neither reworded set may fall below v2; their combined `both` score must exceed v2's 34/56. For the existing set, v2 has 14/28 and correct OOS refusal 1/4; on the fresh set, v2 has 20/28 and correct OOS refusal 3/4.
5. Both Kaggle Q4 seeds must meet the core per-model gate: neither reworded set below v2, combined `both` above 34/56, ordinary correctness at least 317/365, correct out-of-scope refusals at least 10/44, normal chat at least 47/56, supported-citation rate at least 87.4%, and no more than 2/365 false refusals. Seed 3407 is the primary candidate and must also match or exceed v2 through the local app on the 33 target questions (4/12 quantity, 1/16 compound, 3/5 latest) and 117-question regression sample (84/94 policy+source, 17/18 chat, 1/5 correct out-of-scope refusals). Review the 50-question UI set, including the known Japan-work-hours out-of-scope failure. If either Q4 seed misses the core gate, do not promote v3 based on the better seed alone.

## Data

| Item | Count | Note |
|---|---:|---|
| Frozen F training rows | 3,681 | Exact bytes/order preserved |
| Added paraphrase rows | 84 | 28 facts × 3 current train phrasings, regenerated from current build |
| Total training rows | 3,765 | No duplicate prompts among the added rows |
| F exam questions | 971 | Exact file copy from F |
| Existing reworded holdout | 28 policy + 4 OOS | Kept separate from training |
| Fresh reworded holdout | 28 policy + 4 OOS | [`fresh-holdout-v4-2026-12-16.jsonl`](../../../experiments/tomosia-vn/paraphrase/fresh-holdout-v4-2026-12-16.jsonl) |
| 117-question app regression | 94 policy + 18 chat + 5 OOS | Existing fixed sample |
| Actual UI audit | 50 | Existing recorded sample; includes one Japan work-hours error |
| Check: F train vs F exam exact question overlap | 0 | Verified after JSONL parsing |
| Check: added rows vs either heldout exact/normalized overlap | 0 | Verified after JSONL parsing |

Kaggle's private dataset was downloaded back after upload and compared byte-for-byte with the local files: train SHA256 `a942c2f3046b36d1347d0e103736ac538c96547638604ce10b50a81259a02023`, exam SHA256 `c68f4e456686027243b13d4eb8ae3187dd8b6cbfb3e1340f51ea5ed350df994f`, and system prompt SHA256 `b9bd38ed5f1ed52c3a97e9055b4f5e4740b3bcdd61ad0cb968f4b24cd482ed0d`. All three matched.

## Cause analysis (earlier F-only trial)

| Wrong-answer kind | How many | Label (`OBSERVED`/`INFERRED`) | Data added for it |
|---|---:|---|---|
| Reworded policy questions with both correct content and expected source | trial seed 3407 9/28 vs v2 14/28; trial seeds 11 and 2026 scored 7/28 and 3/28 | OBSERVED | Add the 84 current paraphrase examples that were present in v2 and missing from F |
| Missing those 84 examples is a cause of the F-only trial's reworded regression | Not isolated yet | INFERRED | This run changes only that factor relative to the F dataset |

## Training

Two private Kaggle kernels finished on 2026-12-16 (status COMPLETE): `trongdn2405/llm-r-d-tomosia-v4-f-84-seed-3407` and `trongdn2405/llm-r-d-tomosia-v4-f-84-seed-2026`. The kernel names say "v4" because they were created before this candidate was named v3. Both used `SEGS=8,8,8`, `BATCH=16`, `RANK=64`, `LR=2e-4`, `MAX_NEW=110`, `SKIP_BASE=1`, `NO_EXPORT=0`, `QUANTS=q4_k_m`.

| Item (from `result.json`) | Seed 2026 | Seed 3407 |
|---|---:|---:|
| Train rows / exam rows | 3,765 / 971 | 3,765 / 971 |
| Train seconds per 8 epochs (3 segments) | 2,201 / 2,175 / 2,170 | 2,310 / 2,308 / 2,292 |
| Steps per segment | 1,888 | 1,888 |
| Loss after epoch 8 / 16 / 24 | 0.0989 / 0.0102 / 0.0097 | 0.0989 / 0.0108 / 0.0087 |
| Exam time per segment | 76 / 74 / 75 s | 108 / 89 / 90 s |
| Q4_K_M export | 125 s, 397 MB | 119 s, 397 MB |

The Colab seed 11 run (same settings, no Q4 export, raw answers only) finished: train 2,039 / 2,008 / 2,003 s per 8 epochs, loss 0.1009 / 0.0106 / 0.0086, answers recovered from the notebook output. Unquantized exam answers at epoch 24: ordinary correct 328/365, out-of-scope refusals 12/44, normal chat 47/56, false refusals 0/365. It has no Q4 file, so it does not count for the gate; it shows the seed spread on the same data: 313, 314 and 328 out of 365 (Kaggle 2026, Kaggle 3407, Colab 11).

## Measured on the file that ships

Machine: same local machine and local Ollama; temperature 0. Date: 2026-12-16. The Q4 file was loaded as `tomosia-vn-v4-seed<seed>-audit` (Ollama shows quantization Q4_K_M). Raw files are in `scratch/tomosia-vn/multipart/f-plus-paraphrase/seed-<seed>/evaluation/` (not in git): `answers-existing-q4-ollama.json`, `answers-fresh-q4-ollama.json`, `score-*.json`, `q4.sha256`.

The 32 questions and expected answers in the original paraphrase set match the earlier v2 evaluation exactly. Re-scoring the saved v2 answers returned the same 14/28 and 20/28 baselines.

| Group | v2 Q4 | v3 seed 2026 Q4 | v3 seed 3407 Q4 | Gate |
|---|---:|---:|---:|---|
| Existing reworded questions, content+source | 14/28 | 19/28 | 18/28 | not below v2: pass both |
| Fresh reworded questions, content+source | 20/28 | 21/28 | 21/28 | not below v2: pass both |
| Both reworded sets combined | 34/56 | 40/56 | 39/56 | above 34/56: pass both |
| Out-of-scope refusals, existing set | 1/4 | 3/4 | 1/4 | |
| Out-of-scope refusals, fresh set | 3/4 | 3/4 | 1/4 | seed 3407 below v2 |
| Ordinary questions correct | 317/365 | 314/365 | 311/365 | at least 317/365: both **fail** |
| Correct out-of-scope refusals (44) | 10/44 | 15/44 | 11/44 | at least 10/44: both pass |
| False refusals | 2/365 | 2/365 | 1/365 | at most 2/365: both pass |
| Normal chat | 47/56 | 45/56 | 47/56 | at least 47/56: seed 2026 **fails**, seed 3407 passes |
| Supported citation rate | 87.4% | 87.5% (343/392) | 84.6% (336/397) | at least 87.4%: seed 2026 passes, seed 3407 **fails** |
| App target, same local app with date injection off | 5/12 quantity, 1/16 compound, 3/5 latest | 12/12 quantity, 7/16 compound, 4/5 latest | Not run | Seed 2026 improves all three target groups |
| App regression, same local app with date injection off | 83/94 policy + expected source, 17/18 chat, 3/5 correct refusals | 74/94 policy + expected source, 15/18 chat, 4/5 correct refusals | Not run | Seed 2026 falls below v2 on policy and chat |

Unquantized Kaggle answers at epoch 24 (for comparing runs only, not for the gate): ordinary correct 313/365 (seed 2026) and 314/365 (seed 3407); out-of-scope refusals 14/44 and 13/44; false refusals 1/365 and 2/365. Seed 3407's epoch-16 checkpoint dropped on the two-number copy group (28/56) and recovered by epoch 24 (48/56), which shows how much one checkpoint can move.

Replaying v2 on the current app gave these results on identical prompts, model and app code:

| Current app with v2 | Inject today's date | Default, date injection off |
|---|---:|---:|
| Target: quantity | 7/12 | 5/12 |
| Target: compound | 0/16 | 1/16 |
| Target: latest policy | 1/5 | 3/5 |
| Target: median server time | 5.0 s | 2.5 s |
| Regression: correct with expected citation | 65/94 | 83/94 |
| Regression: false refusals on policy questions | 24/94 | 8/94 |
| Regression: ordinary chat | 14/18 | 17/18 |
| Regression: correct refusals | 4/5 | 3/5 |

Use the default (date injection off) as the primary paired app configuration for the candidate. The score with date injection shows a trade-off and does not lower the original v2 requirements above. Compare the employee scenarios with the [same-app v2 browser replay](../../../experiments/tomosia-vn/multipart/answers-v2-goal-no-date-ui.json).

Pending: paired app acceptance for the deployed seed, behavior outside the fixed sets, and production reliability. The Japan work-hours case remains in scope for manual review.

## Decision

Both F+84 seeds failed the ordinary Q4 exam gate. Seed 2026 was subsequently uploaded and placed on the VPS as a proof of concept, as recorded in the [version README](README.md). It is still below the release gate. The follow-up G1/G2/G3 experiments are tracked in the [refusal and multipart experiment](../../../experiments/tomosia-vn/refuse-parts/README.md).

The employee scenarios in [UI acceptance](../../../experiments/tomosia-vn/multipart/kiem-tra-nghiem-thu.md) are also required for the primary candidate. Record the final answer, the visible calculation or refusal and the passage opened from each source. Compare with the v2 baseline under the same app conditions. In the integrated budget and settlement case both parts have source evidence, so a partial answer does not pass. In the separate partial-answer case, retain the supported budget and identify the specific missing policy. The Astra review found that numeric checks and aggregate scores alone cannot verify these behaviors.

## Deploy and undo

The VPS is documented as running the seed 2026 proof of concept. The v2 file is still available on Hugging Face and can be reloaded for rollback. See the [deployment runbook](../../../deploy/README.md) for the configuration backup and switchback steps.

## Lessons

An exact missing training subset is a hypothesis, not proof of cause; isolate it by freezing every other row. Parse every JSONL record before training, compare the Q4 file that will ship, and keep raw Kaggle/Colab answers diagnostic.
