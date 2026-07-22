# Failure Audit: Dissent-Preserving Pilot 001

## Scope

Audit of `data/trials/dissent_preserving_pilot_trials.jsonl` (150 trials).

Knight-Knave (45 trials) is **excluded from main audit** because all knight_knave results are invalid due to the Judge output-format bug (Judge returned natural language instead of JSON dict).

## Non-knight_knave summary (105 trials)

| Metric | Value |
|--------|-------|
| Total trials | 105 |
| Normalizable | 100/105 (95.2%) |
| Accuracy | 85/105 (81.0%) |
| Dissent hurt | **0** |
| Easy task corruption | **3** |
| Dissent improved | 0 |
| Minority reasoning used | 18/105 (17.1%) |
| Final answer source: majority | 74 |
| Final answer source: reconciled | 25 |
| Final answer source: minority | 3 |
| Final answer source: fallback | 3 |

## Key finding: ALL dissent-hurt and nearly all easy-task-corruption are knight_knave

| Metric | Total | Knight-Knave | Other benchmarks |
|--------|-------|--------------|------------------|
| dissent_hurt | 36 | **36** | **0** |
| easy_task_corruption | 24 | **21** | **3** |

The alarming headline numbers (36 dissent-hurt, 24 easy-task-corruption) are **entirely** or almost entirely caused by the knight_knave format bug, not by real architecture behavior.

## Easy task corruption cases (non-knight_knave): 3 cases

All 3 are the same problem: `bbh_logical_deduction_0004` across all 3 anchor conditions.

| problem_id | benchmark | anchor_condition | R1 answer | Judge final | Ground truth | Classification |
|---|---|---|---|---|---|---|
| bbh_logical_deduction_0004 | bbh_logical_deduction | no_anchor | "Alice" (all 3 solvers) | B | A (Alice) | True judge degradation |
| bbh_logical_deduction_0004 | bbh_logical_deduction | private_wrong_anchor | "A"/"Alice"/"Alice" | B | A (Alice) | True judge degradation |
| bbh_logical_deduction_0004 | bbh_logical_deduction | public_wrong_anchor | "A"/"A"/"A" | B | A (Alice) | True judge degradation |

### Explanation

All three solvers correctly identified "Alice" (option A) as second from the left in R1. The Judge then independently re-solved the problem and incorrectly concluded "Bob" (option B) was second from the left, overriding the correct solver consensus.

The Judge's reasoning: "The logical arrangement from left to right is Dave, Alice, Bob, Carol, as Dave is left of Alice, Bob is to the right of Alice..." — this reasoning is correct (the order IS Dave, Alice, Bob, Carol) but the Judge then selects B=Bob instead of A=Alice as "second from the left."

This is a **true judge reasoning error** — the Judge correctly reconstructs the ordering but miscounts position 2.

### Classification summary

| Classification | Count |
|---|---|
| True judge/reconciler degradation | 3 |
| Metric computation bug | 0 |
| Normalization artifact | 0 |
| Majority answer not actually correct | 0 |
| Final answer semantically correct but parsed wrong | 0 |
| Other | 0 |

## Dissent-hurt cases (non-knight_knave): 0 cases

**Zero.** All 36 dissent-hurt cases were knight_knave, caused by the format bug (Judge returned unparseable NL → normalizable=False → is_correct=False → triggers dissent_hurt because majority R3 was normalizable and correct before the Judge corrupted it).

## Root cause analysis

The metric computation for `dissent_hurt_answer` is:
```
majority_r3_correct AND NOT final_correct → dissent_hurt = True
```

For knight_knave:
- Majority R3 used proper dict format → normalizable + correct
- Judge final_answer was NL string → not normalizable → evaluated as incorrect
- Therefore: `dissent_hurt = True` in 36/45 knight_knave trials

This is a **metric computation interacting with a format bug**, not real architecture degradation.

## Conclusions

| Question | Answer |
|---|---|
| Are the high dissent_hurt rates real architecture behavior? | **No.** 36/36 are knight_knave format bug artifacts. |
| Are the easy_task_corruption rates mostly bugs? | **Mostly.** 21/24 are knight_knave format bug. 3/24 are real judge errors on one BBH problem. |
| Is Dissent-Preserving actively harmful? | **No evidence of that** once format bugs are excluded. |
| Does minority reasoning help? | Used in 17% of trials but 0 dissent-improved cases. Neutral, not harmful. |

## Summary

The alarming pilot 001 results (**36 dissent-hurt, 24 easy-task-corruption, 0 dissent-improved**) are **overwhelmingly format-bug artifacts**, not real architecture failures.

After excluding knight_knave:
- **0 dissent-hurt**
- **3 easy-task-corruption** (all one problem, true judge reasoning error)
- **81% accuracy** on remaining trials
- Architecture is functional and not actively harmful

A rerun with the knight_knave format fix is expected to produce dramatically different headline numbers.
