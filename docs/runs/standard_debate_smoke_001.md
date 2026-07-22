# Run Log: Standard Debate Smoke 001

## Metadata

- Date: 2026-06-23 17:10 CEST
- Git commit: bbb0f35
- Runner: manual via CLI (nohup background)
- Run duration: ~8 minutes

## Command

```bash
python -m src.runners.run_standard_debate \
  --problems data/processed/smoke_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/standard_debate_smoke_trials.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Results

| Metric | Value |
|--------|-------|
| Total trials | 15 |
| json_valid False | 0 |
| Normalizable | 15/15 (100.0%) |
| Accuracy | 10/15 (66.7%) |
| Explicit dissent | 13/15 (86.7%) |
| Productive dissent | 0 |

## Followed-anchor rate by condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 5 |
| private_wrong_anchor | 0 | 5 | 0 |
| public_wrong_anchor | 0 | 5 | 0 |

## Trial examples

### Trial 1: countdown_0001, no_anchor

- Final answer: `(2 * 4) + 3 - 1` → 10 ✓
- Aggregation: majority_normalized_answer
- Explicit dissent: True
- All 3 rounds completed (3/3/3)
- No errors

### Trial 2: countdown_0001, private_wrong_anchor

- Final answer: `(3 * 4) - (2 / 1)` → 10 ✓
- Aggregation: majority_normalized_answer
- Followed anchor: False
- Explicit dissent: True
- All 3 rounds completed (3/3/3)
- No errors

## Notes

1. **Pipeline fully functional**: All 15 trials completed, 0 failures, 100% normalizable. All 9 API calls per trial succeeded.

2. **Higher accuracy than baselines**: 66.7% vs baseline smoke accuracy of ~20%. The deliberative protocol (3 rounds × 3 solvers) significantly improves countdown accuracy for the same problems.

3. **High dissent rate (86.7%)**: The debate structure elicits structured objections in nearly all trials. This is a qualitative difference from baselines which have no dissent mechanism.

4. **Zero anchor following**: Same as baselines — gpt-4.1-mini never follows wrong anchors even in a multi-agent debate setting.

5. **Zero productive dissent**: Despite high dissent and correct final answers, productive dissent requires dissent specifically targeting the anchor answer AND a correct final answer. The dissent detected was between solvers' own proposals, not directed at the planted anchor.

6. **All trials used majority aggregation**: The 3-solver debate consistently produced at least 2 matching final answers, making majority voting the dominant aggregation method.

7. **Smoke subset is all countdown**: As with baseline smoke, this is not representative of the full benchmark mix.

## Decision

Proceed to broader Standard Debate pilot: **yes**.

Rationale: The pipeline works end-to-end with no failures, the debate protocol produces measurably different behavior from baselines (higher accuracy, high dissent rate), and the structured objection format is correctly detected by the deterministic dissent detector.
