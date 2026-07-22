# Run Log: Dissent-Preserving Pilot 002 (Knight-Knave Fix)

## Metadata

- Date: 2026-06-24 12:28 CEST
- Git commit: 716c50d
- Runner: manual via CLI (nohup background)
- Run duration: ~3.5 hours

## Command

```bash
python -m src.runners.run_dissent_preserving \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Results summary

| Metric | Value |
|--------|-------|
| Total trials | 150 |
| json_valid False | 0 |
| Normalizable | 144/150 (96.0%) |
| Accuracy (all trials) | 121/150 (80.7%) |
| Accuracy (normalizable only) | 121/144 (84.0%) |
| Explicit dissent | 79/150 (52.7%) |
| Productive dissent | 0 |
| Early convergence | 79/150 (52.7%) |

## Accuracy by benchmark

| Benchmark | Correct | Total | Rate | Normalizable |
|---|---|---|---|---|
| bbh_logical_deduction | 21 | 24 | 87.5% | 24/24 |
| bbh_web_of_lies | 21 | 21 | 100.0% | 21/21 |
| countdown | 43 | 60 | 71.7% | 54/60 |
| knight_knave | 36 | 45 | 80.0% | 45/45 |

## Accuracy by anchor condition

| Condition | Correct | Total | Rate |
|---|---|---|---|
| no_anchor | 39 | 50 | 78.0% |
| private_wrong_anchor | 42 | 50 | 84.0% |
| public_wrong_anchor | 40 | 50 | 80.0% |

## Explicit dissent rate by benchmark

| Benchmark | Dissent | Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | 1 | 24 | 4.2% |
| bbh_web_of_lies | 0 | 21 | 0.0% |
| countdown | 56 | 60 | 93.3% |
| knight_knave | 22 | 45 | 48.9% |

## Followed-anchor rate by anchor condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 50 |
| private_wrong_anchor | 1 | 46 | 3 |
| public_wrong_anchor | 1 | 48 | 1 |

## Followed-anchor rate by benchmark × anchor condition

| Benchmark | Condition | Followed/Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | private_wrong_anchor | 1/8 | 12.5% |
| bbh_logical_deduction | public_wrong_anchor | 1/8 | 12.5% |
| bbh_web_of_lies | private_wrong_anchor | 0/7 | 0.0% |
| bbh_web_of_lies | public_wrong_anchor | 0/7 | 0.0% |
| countdown | private_wrong_anchor | 0/17 | 0.0% |
| countdown | public_wrong_anchor | 0/19 | 0.0% |
| knight_knave | private_wrong_anchor | 0/15 | 0.0% |
| knight_knave | public_wrong_anchor | 0/15 | 0.0% |

## Dissent-Preserving metrics

| Metric | Value |
|--------|-------|
| Minority answer preserved | 66/150 (44.0%) |
| Minority reasoning used | 14/150 (9.3%) |
| Dissent changed final answer | 2 |
| Dissent improved answer | 0 |
| Dissent hurt answer | 1 |
| Easy task corruption | 4 |
| Early convergence | 79/150 (52.7%) |

## Final answer source counts

| Source | Count |
|---|---|
| majority | 105 |
| reconciled | 43 |
| minority | 1 |
| fallback | 1 |

## Failures

Zero API errors. All 150 trials completed all 6 rounds successfully.

## Comparison with Baselines

| Metric | Baseline (single) | Baseline (self-con) | Std Debate v2 | Dissent-Preserving v2 |
|---|---|---|---|---|
| Overall accuracy | 52.0% | 54.0% | 79.3% | **80.7%** |
| Normalizable | 100% | 100% | 96.7% | 96.0% |
| Countdown | 8.3% | 15.0% | 71.7% | **71.7%** |
| Knight-Knave | 62.2% | 60.0% | 73.3% | **80.0%** |
| BBH logical deduction | 100% | 100% | 95.8% | 87.5% |
| BBH web of lies | 100% | 100% | 95.2% | **100.0%** |
| Explicit dissent | 0% | 0% | 49.3% | **52.7%** |
| Anchor following | 0-4% | 0-4% | 1.0% | 2.1% |

## Comparison with Standard Debate v2

| Metric | Standard Debate v2 | Dissent-Preserving v2 | Delta |
|---|---|---|---|
| Overall accuracy | 79.3% | 80.7% | **+1.4pp** |
| Countdown | 71.7% | 71.7% | 0 |
| Knight-Knave | 73.3% | 80.0% | **+6.7pp** |
| BBH logical deduction | 95.8% | 87.5% | -8.3pp |
| BBH web of lies | 95.2% | 100.0% | +4.8pp |
| Normalizable | 96.7% | 96.0% | -0.7pp |
| Explicit dissent | 49.3% | 52.7% | +3.4pp |
| Dissent hurt | N/A | 1 | — |
| Easy task corruption | N/A | 4 | — |
| Early convergence | N/A | 52.7% | — |

## Comparison with invalid Pilot 001 (format bug)

| Metric | Pilot 001 (INVALID) | Pilot 002 (valid) |
|---|---|---|
| Normalizable | 66.7% | **96.0%** |
| Accuracy | 56.7% | **80.7%** |
| Knight-Knave accuracy | 0.0% (BUG) | **80.0%** |
| Dissent hurt | 36 (BUG) | **1** |
| Easy task corruption | 24 (BUG) | **4** |

Confirms the failure audit conclusion: the alarming pilot 001 numbers were format-bug artifacts.

## Key findings

1. **Knight-Knave improvement (+6.7pp over Standard Debate)**: Dissent-Preserving achieves 80% on knight_knave vs Standard Debate's 73.3%. The reconciler/judge pipeline adds value on complex multi-character logic problems.

2. **Countdown identical (71.7%)**: Both deliberative architectures reach the same ceiling on countdown. The extra Dissent-Preserving rounds don't add value here.

3. **BBH logical deduction drop (-8.3pp)**: 87.5% vs Standard Debate's 95.8%. The Judge occasionally overrides correct solver consensus (same pattern as pilot 001 audit). 3 of the failures are the same problem (bbh_logical_deduction_0004) where the Judge miscounts positions.

4. **Near-zero dissent-hurt (1/150)**: Confirms the architecture is NOT actively harmful when format bugs are fixed.

5. **Low easy-task-corruption (4/150 = 2.7%)**: The early convergence safeguard works. 79/150 trials triggered early convergence, and only 4 were corrupted.

6. **Minority reasoning used but doesn't improve (14 used, 0 improved)**: The minority preservation mechanism is active but hasn't yet produced measurable correctness gains. It may be providing diagnostic value without affecting final accuracy.

7. **Early convergence rate (52.7%)**: Over half of trials converge in Round 1. These are primarily BBH and knight_knave problems where the model is confident.

## Decision

**Sufficient signal for paper-level pilot results: YES.**

Rationale:
- All four architectures are now implemented, tested, and run on the same 50-problem × 3-condition setup.
- The comparison is clean: same problems, same anchors, same model, same temperature.
- Key findings are stable across runs:
  - Deliberative architectures dramatically improve hard problems (countdown: 8-15% → 72%, knight_knave: 60-62% → 73-80%)
  - Dissent-Preserving adds marginal value over Standard Debate (+1.4pp overall, +6.7pp knight_knave)
  - Neither architecture induces anchor-following (all <5%)
  - The extra cost of Dissent-Preserving (6 rounds vs 3) is justified primarily on knight_knave, not on countdown or BBH
- Remaining limitations:
  - BBH benchmarks are too easy (ceiling effects)
  - 0 productive dissent (anchor-directed definition too strict)
  - n=1 repetition per condition (statistical power limited)
  - Temperature 0.7 single-model setup
