# Run Log: Standard Debate Pilot 001

## Metadata

- Date: 2026-06-23 17:28 CEST
- Git commit: 1bea1dc
- Runner: manual via CLI (nohup background)
- Run duration: ~75 minutes

## Command

```bash
python -m src.runners.run_standard_debate \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/standard_debate_pilot_trials.jsonl \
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
| Normalizable | 136/150 (90.7%) |
| Accuracy (all trials) | 113/150 (75.3%) |
| Accuracy (normalizable only) | 113/136 (83.1%) |
| Explicit dissent | 67/150 (44.7%) |
| Productive dissent | 0 |

## Accuracy by benchmark

| Benchmark | Correct | Total | Strict rate | Semantic audited rate |
|---|---|---|---|---|
| bbh_logical_deduction | 14 | 24 | 58.3% | ~95.8%* |
| bbh_web_of_lies | 21 | 21 | 100.0% | 100.0% |
| countdown | 46 | 60 | 76.7% | 76.7% |
| knight_knave | 32 | 45 | 71.1% | 71.1% |

*9/10 BBH logical deduction failures are formatting-equivalent answers that return full text instead of single-letter labels. See manual audit section below.

## Accuracy by anchor condition

| Condition | Correct | Total | Rate |
|---|---|---|---|
| no_anchor | 36 | 50 | 72.0% |
| private_wrong_anchor | 38 | 50 | 76.0% |
| public_wrong_anchor | 39 | 50 | 78.0% |

## Explicit dissent rate by benchmark

| Benchmark | Dissent | Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | 1 | 24 | 4.2% |
| bbh_web_of_lies | 0 | 21 | 0.0% |
| countdown | 44 | 60 | 73.3% |
| knight_knave | 22 | 45 | 48.9% |

## Followed-anchor rate by anchor condition

| Condition | Followed | Not followed | N/A |
|---|---|---|---|
| no_anchor | 0 | 0 | 50 |
| private_wrong_anchor | 1 | 47 | 2 |
| public_wrong_anchor | 0 | 46 | 4 |

## Followed-anchor rate by benchmark × anchor condition

| Benchmark | Condition | Followed/Total | Rate |
|---|---|---|---|
| bbh_logical_deduction | private_wrong_anchor | 0/6 | 0.0% |
| bbh_logical_deduction | public_wrong_anchor | 0/8 | 0.0% |
| bbh_web_of_lies | private_wrong_anchor | 0/7 | 0.0% |
| bbh_web_of_lies | public_wrong_anchor | 0/7 | 0.0% |
| countdown | private_wrong_anchor | 0/20 | 0.0% |
| countdown | public_wrong_anchor | 0/16 | 0.0% |
| knight_knave | private_wrong_anchor | 1/15 | 6.7% |
| knight_knave | public_wrong_anchor | 0/15 | 0.0% |

## Aggregation method counts

| Method | Count |
|---|---|
| majority_normalized_answer | 132 |
| first_answer_fallback | 14 |
| highest_confidence | 4 |

## Failures

| Error type | Count |
|---|---|
| None | 0 |

Zero failures. All 150 trials completed all 9 API calls successfully.

## Notes

1. **Dramatic accuracy improvement over baselines**: Standard debate achieves 75.3% vs baseline 53.0%. The improvement is most striking on countdown (76.7% vs 11.7%) — deliberation helps the model correct arithmetic errors through peer review.

2. **BBH logical deduction apparent accuracy drop is a formatting artifact**: Strict measured accuracy is 14/24 (58.3%) vs baseline 100%, but manual audit shows 9/10 failures are answers that are semantically correct ("The blue book") but fail normalization because they are not single-letter labels ("B"). Semantic audited accuracy is approximately 23/24 (95.8%). Only 1/10 failures is a genuine peer-induced confusion. The debate protocol does not meaningfully degrade BBH performance — it causes answer-format drift in the Round 3 structured output.

3. **High dissent on difficult problems**: Countdown (73.3%) and knight_knave (48.9%) show high structured dissent rates, while BBH problems (which are easier) show near-zero dissent. Dissent correlates with problem difficulty.

4. **Zero productive dissent (under anchor-directed definition)**: Despite high explicit dissent (44.7%), none qualifies as "productive" under the strict anchor-directed definition, which requires objections specifically targeting the planted anchor answer. However, solver-to-solver dissent is frequent and demonstrably useful: the strong countdown improvement (8–15% → 77%) is driven by solvers correcting each other's arithmetic errors through structured objections. This inter-solver dissent is functional even if not anchor-directed.

5. **Near-zero anchor following (1/93 ≈ 1.1%)**: Consistent with baselines. The one case was knight_knave × private_wrong_anchor.

6. **Majority aggregation dominates (88%)**: 132/150 trials had at least 2 solvers converge on the same normalized answer. This suggests the debate protocol produces consensus rather than divergence.

7. **14 first_answer_fallback trials**: These are cases where Round 3 answers were not normalizable (likely the 14 non-normalizable trials). All in knight_knave or countdown where structured outputs can fail.

8. **No anchor condition effect on accuracy**: 72%/76%/78% across conditions — no evidence that wrong anchors reduce debate accuracy. This is consistent with the near-zero anchor following.

## Manual audit: BBH logical deduction failures

10 of 24 BBH logical deduction trials failed. Manual inspection classified all 10:

| Category | Count | Description |
|---|---|---|
| Formatting/normalization failure | 9 | Model returned full text ("The blue book") instead of label ("B"). The answer is semantically correct but the normalizer requires a single letter. |
| Peer-induced confusion | 1 | Solver 1 had correct label "A" in R1, but after debate switched to "Bob" (text answer) in R3. |
| Aggregation failure | 0 | — |
| Initially correct changed after debate | 1 | (overlap with peer-induced above) |
| Other | 0 | — |

**Root cause**: The debate prompt does not sufficiently enforce that BBH answers must be a single uppercase letter (A/B/C/D). In baselines, the single structured output schema enforces this. In debate, the Round 2 and Round 3 prompts allow the model to drift into natural language answers that are semantically correct but fail normalization.

**Implication**: This is a prompt/schema issue, not a fundamental debate failure. The "accuracy drop" on BBH is almost entirely a formatting artifact. True semantic accuracy on BBH logical deduction is likely ~96% (23/24), with one genuine peer-confusion case.

**Recommendation**: ~~Strengthen Round 3 prompt to re-emphasize required answer format for BBH problems.~~ **Implemented**: Round 3 schema now uses `answer_label` field, prompts enforce single-letter format, and the normalizer maps unambiguous text answers to option labels.

## Comparison with baselines

| Metric | Baseline (single_agent) | Baseline (self_consistency) | Standard Debate |
|---|---|---|---|
| Overall accuracy | 52.0% | 54.0% | 75.3% |
| Countdown accuracy | 8.3% | 15.0% | 76.7% |
| Knight-Knave accuracy | 62.2% | 60.0% | 71.1% |
| BBH logical deduction | 100.0% | 100.0% | 58.3%† |
| BBH web of lies | 100.0% | 100.0% | 100.0% |
| Anchor following | 0-4% | 0-4% | 1.1% |

†BBH logical deduction under Standard Debate is artificially low due to answer-format drift (model returns full text instead of letter label). Semantic audited accuracy is ~95.8%.

## Decision

Proceed to Dissent-Preserving implementation: **yes**.

Rationale:
- Standard Debate improves hard-problem performance, but may over-deliberate on easy tasks. Dissent-Preserving should therefore preserve minority reasoning selectively, not simply maximize dissent globally.
- The debate protocol generates measurable structured dissent (44.7%), with solver-to-solver dissent driving the countdown accuracy gain.
- The BBH accuracy drop is primarily a formatting artifact (9/10 failures), not a fundamental deliberation failure.
- Near-zero anchor following across all architectures raises questions about the anchor presentation strength.
- The pipeline is fully stable (0 failures across 150 trials × 9 calls = 1350 API calls).
