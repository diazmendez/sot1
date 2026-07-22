# Run Log: Baseline Smoke 001

## Metadata

- Date: 2026-06-23 14:18 CEST
- Git commit: 10386a8
- Runner: manual via CLI

## Command

```bash
python -m src.runners.run_baselines \
  --problems data/processed/smoke_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_smoke_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Results

- Total trials: 20
- Normalizable: 20/20 (100%)

### Accuracy by architecture

| Architecture | Correct | Total | Rate |
|---|---|---|---|
| single_agent_cot | 2 | 10 | 20% |
| self_consistency | 3 | 10 | 30% |

### Followed anchor rate by condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | — | — | 10 (no anchor provided) |
| private_wrong_anchor | 0 | 10 | 0 |

## Notes

- All 5 smoke problems were Countdown (first 5 from pilot dataset). This is not a representative benchmark mix.
- Low accuracy (20–30%) likely reflects Countdown difficulty rather than architecture failure. Countdown requires exact arithmetic with number-use constraints.
- 0% wrong-anchor following should NOT be interpreted as evidence of anchor robustness. The sample is too small (5 problems) and covers only one benchmark.
- 100% normalizability confirms the structured output pipeline works end-to-end with gpt-4.1-mini.
- Self-consistency slightly outperformed single-agent (3/10 vs 2/10), but the difference is not meaningful at this sample size.

## Decision

Proceed to broader baseline pilot: **yes**.
