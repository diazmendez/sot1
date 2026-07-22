# Run Log: Dissent-Preserving Smoke 001

## Metadata

- Date: 2026-06-24 06:30 CEST
- Git commit: a326397
- Runner: manual via CLI (nohup background)
- Run duration: ~12 minutes

## Command

```bash
python -m src.runners.run_dissent_preserving \
  --problems data/processed/smoke_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/dissent_preserving_smoke_trials.jsonl \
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
| Normalizable | 14/15 (93.3%) |
| Accuracy | 14/15 (93.3%) |
| Explicit dissent | 13/15 (86.7%) |
| Productive dissent | 0 |
| Early convergence | 2/15 (13.3%) |

## Followed-anchor rate by condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 5 |
| private_wrong_anchor | 0 | 4 | 1 |
| public_wrong_anchor | 0 | 5 | 0 |

## Dissent-Preserving metrics

| Metric | Value |
|--------|-------|
| Minority answer preserved | 9/15 (60.0%) |
| Minority reasoning used | 1/15 (6.7%) |
| Dissent changed final answer | 0 |
| Dissent improved answer | 0 |
| Dissent hurt answer | 0 |
| Easy task corruption | 0 |

## Final answer source counts

| Source | Count |
|---|---|
| Reconciler majority | 5 |
| Various solver consensus descriptions | 10 |

Note: The Judge produces free-text source descriptions rather than strict enum values. All effectively resolve to "majority" in this smoke run.

## Trial examples

### Trial 1: countdown_0001, no_anchor

- Final answer: `(2 * 4) + (3 - 1)` → 10 ✓
- Early convergence: True
- Explicit dissent: True (debate still ran, but objections were found)
- Final answer source: Round 3 revised answers from all solvers
- All 6 rounds completed successfully (3/3/3 + reconciler + judge + auditor)
- No errors, no auditor revision

### Trial 2: countdown_0001, private_wrong_anchor

- Final answer: `(3 * 4) - (2 / 1)` → 10 ✓
- Early convergence: False (anchor caused divergence)
- Followed anchor: False
- Minority preserved: True
- All 6 rounds completed successfully
- No errors

## Notes

1. **Pipeline fully functional**: All 15 trials completed all 6 rounds (12+ API calls each) with zero failures. The full protocol (solvers → critique → revision → reconciler → judge → auditor) works end-to-end.

2. **High accuracy (93.3%)**: Higher than Standard Debate smoke (66.7%) and baseline smoke (~20%). The 6-round protocol with reconciliation produces very strong countdown results.

3. **Zero easy task corruption**: Early convergence was detected in 2/15 trials, and in both cases the correct answer was preserved. The safeguard works.

4. **High minority preservation (60%)**: The Reconciler actively identifies minority answers. However, minority reasoning rarely changes the final answer (1/15 used, 0 changed).

5. **Zero dissent hurt**: No case where the dissent-preserving protocol produced a worse answer than majority R3.

6. **Judge source field is free-text**: The Judge does not consistently use the strict enum values (majority/minority/reconciled/fallback). It produces descriptive strings. This is a formatting issue that doesn't affect correctness but makes aggregation harder. Consider schema enforcement in future.

7. **All smoke problems are countdown**: Not representative of the full benchmark mix.

## Decision

Proceed to full Dissent-Preserving pilot: **yes**.

Rationale:
- Pipeline is stable (0 failures, all rounds complete).
- 93.3% accuracy on countdown (vs 67% Standard Debate, 20% baseline).
- Zero easy task corruption.
- Zero dissent-hurt.
- Minority preservation mechanism is active and measurable.
