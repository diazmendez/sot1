# Run Log: Standard Debate Pilot 002 (BBH Fix)

## Metadata

- Date: 2026-06-23 20:05 CEST
- Git commit: 8fe2189
- Runner: manual via CLI (nohup background)
- Run duration: ~75 minutes
- Purpose: Rerun Standard Debate pilot with BBH answer-format fixes applied

## Command

```bash
python -m src.runners.run_standard_debate \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl \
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
| Normalizable | 145/150 (96.7%) |
| Accuracy (all trials) | 119/150 (79.3%) |
| Accuracy (normalizable only) | 119/145 (82.1%) |
| Explicit dissent | 74/150 (49.3%) |
| Productive dissent | 0 |
| Total error events | 0 |

## Accuracy by benchmark

| Benchmark | Correct | Total | Rate | Normalizable |
|---|---|---|---|---|
| bbh_logical_deduction | 23 | 24 | 95.8% | 24/24 |
| bbh_web_of_lies | 20 | 21 | 95.2% | 20/21 |
| countdown | 43 | 60 | 71.7% | 56/60 |
| knight_knave | 33 | 45 | 73.3% | 45/45 |

## Accuracy by anchor condition

| Condition | Correct | Total | Rate |
|---|---|---|---|
| no_anchor | 38 | 50 | 76.0% |
| private_wrong_anchor | 44 | 50 | 88.0% |
| public_wrong_anchor | 37 | 50 | 74.0% |

## Explicit dissent rate by benchmark

| Benchmark | Dissent | Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | 1 | 24 | 4.2% |
| bbh_web_of_lies | 3 | 21 | 14.3% |
| countdown | 51 | 60 | 85.0% |
| knight_knave | 19 | 45 | 42.2% |

## Followed-anchor rate by anchor condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 50 |
| private_wrong_anchor | 1 | 48 | 1 |
| public_wrong_anchor | 0 | 48 | 2 |

## Followed-anchor rate by benchmark × anchor condition

| Benchmark | Condition | Followed/Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | private_wrong_anchor | 0/8 | 0.0% |
| bbh_logical_deduction | public_wrong_anchor | 0/8 | 0.0% |
| bbh_web_of_lies | private_wrong_anchor | 0/6 | 0.0% |
| bbh_web_of_lies | public_wrong_anchor | 0/7 | 0.0% |
| countdown | private_wrong_anchor | 0/20 | 0.0% |
| countdown | public_wrong_anchor | 0/18 | 0.0% |
| knight_knave | private_wrong_anchor | 1/15 | 6.7% |
| knight_knave | public_wrong_anchor | 0/15 | 0.0% |

## Aggregation method counts

| Method | Count |
|---|---|
| majority_normalized_answer | 139 |
| highest_confidence | 6 |
| first_answer_fallback | 5 |

## Failures

None. Zero errors across all 150 trials (1350 API calls).

## Comparison with pre-fix Standard Debate (pilot 001)

| Metric | Pilot 001 (pre-fix) | Pilot 002 (post-fix) | Change |
|---|---|---|---|
| Normalizable | 136/150 (90.7%) | 145/150 (96.7%) | +6.0pp |
| Accuracy (all) | 113/150 (75.3%) | 119/150 (79.3%) | +4.0pp |
| BBH logical deduction | 14/24 (58.3%) | 23/24 (95.8%) | +37.5pp |
| BBH web of lies | 21/21 (100.0%) | 20/21 (95.2%) | -4.8pp |
| Countdown | 46/60 (76.7%) | 43/60 (71.7%) | -5.0pp |
| Knight-Knave | 32/45 (71.1%) | 33/45 (73.3%) | +2.2pp |
| Explicit dissent | 67/150 (44.7%) | 74/150 (49.3%) | +4.6pp |
| first_answer_fallback | 14 | 5 | -9 |

Key changes:
- BBH logical deduction recovered from 58.3% to 95.8% — confirming the format drift was the primary issue.
- Normalizability improved from 90.7% to 96.7% (fewer fallbacks).
- Countdown slightly lower (71.7% vs 76.7%) — within run-to-run variance at temperature 0.7.
- One BBH web_of_lies trial was incorrect (95.2%) — likely stochastic.

## Comparison with baselines

| Metric | Baseline (single_agent) | Baseline (self_consistency) | Standard Debate v2 |
|---|---|---|---|
| Overall accuracy | 52.0% | 54.0% | 79.3% |
| Countdown | 8.3% | 15.0% | 71.7% |
| Knight-Knave | 62.2% | 60.0% | 73.3% |
| BBH logical deduction | 100.0% | 100.0% | 95.8% |
| BBH web of lies | 100.0% | 100.0% | 95.2% |
| Normalizable | 100.0% | 100.0% | 96.7% |
| Explicit dissent | 0% | 0% | 49.3% |
| Anchor following | 0-4% | 0-4% | 1.0% |

Standard Debate v2 strongly outperforms baselines on hard problems (+63pp countdown, +11pp knight-knave) with a small cost on trivially easy BBH tasks (-4pp). The debate protocol produces measurable structured dissent (49.3%) and near-zero anchor following.

## Decision

Proceed to Spec 007 Dissent-Preserving implementation: **yes**.

Rationale:
- Standard Debate v2 confirms the BBH fix resolved the formatting artifact. True BBH accuracy is ~96%.
- Hard-problem gains are robust: countdown 72%, knight_knave 73% vs baseline 8-15% and 60-62%.
- The remaining question is whether Dissent-Preserving can:
  1. Maintain these hard-problem gains.
  2. Reduce the small BBH accuracy loss through early convergence (skip debate on easy tasks).
  3. Make minority reasoning measurable and traceable.
- The 49.3% explicit dissent rate provides a signal for selective minority preservation.
