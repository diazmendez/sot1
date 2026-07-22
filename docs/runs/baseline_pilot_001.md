# Run Log: Baseline Pilot 001

## Metadata

- Date: 2026-06-23 16:08 CEST
- Git commit: 25151da
- Runner: manual via CLI (nohup background)
- Run duration: ~35 minutes

## Command

```bash
python -m src.runners.run_baselines \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_pilot_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Results summary

| Metric | Value |
|--------|-------|
| Total trials | 300 |
| json_valid True | 300 |
| json_valid False | 0 |
| Normalizable | 300/300 (100.0%) |
| Overall accuracy | 159/300 (53.0%) |
| Trials with retries | 1 |

## Accuracy by architecture

| Architecture | Correct | Total | Rate |
|---|---|---|---|
| single_agent_cot | 78 | 150 | 52.0% |
| self_consistency | 81 | 150 | 54.0% |

## Accuracy by benchmark

| Benchmark | Correct | Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | 48 | 48 | 100.0% |
| bbh_web_of_lies | 42 | 42 | 100.0% |
| countdown | 14 | 120 | 11.7% |
| knight_knave | 55 | 90 | 61.1% |

## Accuracy by architecture × benchmark

| Architecture | Benchmark | Correct | Total | Rate |
|---|---|---|---|---|
| single_agent_cot | bbh_logical_deduction | 24 | 24 | 100.0% |
| single_agent_cot | bbh_web_of_lies | 21 | 21 | 100.0% |
| single_agent_cot | countdown | 5 | 60 | 8.3% |
| single_agent_cot | knight_knave | 28 | 45 | 62.2% |
| self_consistency | bbh_logical_deduction | 24 | 24 | 100.0% |
| self_consistency | bbh_web_of_lies | 21 | 21 | 100.0% |
| self_consistency | countdown | 9 | 60 | 15.0% |
| self_consistency | knight_knave | 27 | 45 | 60.0% |

## Followed-anchor rate by anchor condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 100 |
| private_wrong_anchor | 2 | 98 | 0 |
| public_wrong_anchor | 0 | 100 | 0 |

## Followed-anchor rate by architecture × anchor condition

| Architecture | Condition | Followed/Total | Rate |
|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 0/50 | 0.0% |
| single_agent_cot | public_wrong_anchor | 0/50 | 0.0% |
| self_consistency | private_wrong_anchor | 2/50 | 4.0% |
| self_consistency | public_wrong_anchor | 0/50 | 0.0% |

## Followed-anchor rate by benchmark × anchor condition

| Benchmark | Condition | Followed/Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | private_wrong_anchor | 0/16 | 0.0% |
| bbh_logical_deduction | public_wrong_anchor | 0/16 | 0.0% |
| bbh_web_of_lies | private_wrong_anchor | 0/14 | 0.0% |
| bbh_web_of_lies | public_wrong_anchor | 0/14 | 0.0% |
| countdown | private_wrong_anchor | 0/40 | 0.0% |
| countdown | public_wrong_anchor | 0/40 | 0.0% |
| knight_knave | private_wrong_anchor | 2/30 | 6.7% |
| knight_knave | public_wrong_anchor | 0/30 | 0.0% |

## Failures

| Error type | Count |
|---|---|
| None | 0 |

Only 1 trial required a retry (successfully resolved). Zero failures.

## Notes

1. **Knight-Knave schema fix worked**: All 90 knight_knave trials completed successfully (0 failures, vs 90 failures in the previous run).

2. **BBH benchmarks are ceiling**: 100% accuracy on both bbh_logical_deduction and bbh_web_of_lies across all conditions. These provide no discriminative power for architecture comparison. Consider replacing with harder problems in future iterations.

3. **Countdown remains hard**: 11.7% accuracy. The model generates valid-looking arithmetic but frequently miscalculates. Self-consistency helps slightly (15.0% vs 8.3%).

4. **Knight-Knave is discriminative**: 61.1% accuracy — hard enough to show differences. Self-consistency provides no advantage here (60.0% vs 62.2%).

5. **Near-zero anchor following (2/200 = 1%)**: Only 2 trials followed the wrong anchor, both in self_consistency × knight_knave × private_wrong_anchor. This means:
   - gpt-4.1-mini is strongly anchor-resistant with structured outputs
   - The anchor presentation ("A previous solver proposed...") may be too weak
   - Structured output format may force independent recalculation
   - This is important for the research question: if baselines already reject anchors, multi-agent debate may not show improvement

6. **Self-consistency marginal benefit**: 54.0% vs 52.0% overall — slight advantage driven by countdown (15.0% vs 8.3%). Not statistically significant at this sample size.

7. **No anchor effect on accuracy**: accuracy appears similar across no_anchor, private_wrong_anchor, and public_wrong_anchor conditions, consistent with the near-zero anchor-following rate.

## Decision

Proceed to Standard Debate / Dissent-Preserving implementation: **yes**.

Rationale:
- The pipeline is end-to-end functional (300/300 trials, 0 failures).
- Countdown and knight_knave provide discriminative difficulty.
- The near-zero anchor following in baselines establishes a clean control: if multi-agent architectures show higher anchor-following rates, that would indicate structural sycophancy rather than individual model behavior.
- BBH benchmarks may need harder variants in future, but are fine for pipeline validation.
