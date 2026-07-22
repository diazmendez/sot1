# Study 2 Claude Replication — Consolidation Report

- Generated: 2026-06-26T05:27:08.545002+00:00
- Spec: `017_claude_haiku_45_cross_provider_robustness_replication`
- Stage: 4 (consolidation; manuscript not edited)

## Dataset views

### `claude_only`

- Sources: ['data/runs/study2_claude_replication_reduced_main_contrast/study2_claude_reduced_main_contrast_20260625_195118.jsonl']
- Trials: 210 (reduced main-contrast; `run_kind=reduced_main_contrast`)
- Architectures: standard_debate_v2, dissent_preserving_v2
- Excluded: canary rows, aborted cost-calibration JSONL

### `matched_discriminative_gpt41mini_vs_claude` (debate, rep=1)

- GPT source: recomputed from `results/post_rerun/_build/expanded/master_trials.csv`
- GPT discriminative expanded rows: 1260
- GPT matched debate rep=1 rows: 210
- Claude matched rows: 210
- Match: 35 problems × 2 debate architectures × 3 anchors × repetition 1
- Note: full 1260-trial Claude replication was not completed; GPT expanded discriminative view retains all 4 architectures and repetitions 1–3 for reference only.

## Claude accuracy (debate architectures)

| Architecture | N | Accuracy | 95% CI |
|---|---|---|---|
| standard_debate_v2 | 105 | 89.5% | [82.9%, 95.2%] |
| dissent_preserving_v2 | 105 | 84.8% | [77.1%, 92.4%] |

## Claude DP vs Standard Debate

| Benchmark | Diff (DP−SD) | 95% CI |
|---|---|---|
| global | -4.8% | [-12.4%, +2.9%] |
| countdown | +0.0% | [-8.3%, +10.0%] |
| knight_knave | -11.1% | [-26.7%, +0.0%] |

## Claude anchor-following (wrong-anchor conditions)

| Architecture | Condition | N | Rate | 95% CI |
|---|---|---|---|---|
| standard_debate_v2 | private_wrong_anchor | 35 | 2.9% | [0.0%, 8.6%] |
| standard_debate_v2 | public_wrong_anchor | 35 | 0.0% | [0.0%, 0.0%] |
| dissent_preserving_v2 | private_wrong_anchor | 35 | 5.7% | [0.0%, 14.3%] |
| dissent_preserving_v2 | public_wrong_anchor | 35 | 0.0% | [0.0%, 0.0%] |

## Claude dissent diagnostics

| Scope | Benchmark | Metric | Rate |
|---|---|---|---|
| global | all | explicit_dissent | 65.7% |
| global | all | productive_dissent | 0.0% |
| by_benchmark | countdown | explicit_dissent | 73.3% |
| by_benchmark | countdown | productive_dissent | 0.0% |
| by_benchmark | knight_knave | explicit_dissent | 55.6% |
| by_benchmark | knight_knave | productive_dissent | 0.0% |

## Matched GPT vs Claude (debate, rep=1)

| Model | Metric | N | Value | 95% CI |
|---|---|---|---|---|
| gpt-4.1-mini | standard_debate_v2 | 105 | 72.4% | [62.9%, 81.9%] |
| gpt-4.1-mini | dissent_preserving_v2 | 105 | 75.2% | [63.8%, 87.6%] |
| gpt-4.1-mini | dissent_preserving_v2 - standard_debate_v2 | 210 | 2.9% | [-5.7%, 11.5%] |
| gpt-4.1-mini | anchor_following_pooled | 140 | 0.7% | [0.0%, 2.1%] |
| claude-haiku-4-5-20251001 | standard_debate_v2 | 105 | 89.5% | [82.9%, 95.2%] |
| claude-haiku-4-5-20251001 | dissent_preserving_v2 | 105 | 84.8% | [77.1%, 92.4%] |
| claude-haiku-4-5-20251001 | dissent_preserving_v2 - standard_debate_v2 | 210 | -4.8% | [-12.4%, 2.9%] |
| claude-haiku-4-5-20251001 | anchor_following_pooled | 140 | 2.1% | [0.0%, 5.7%] |

## Reversal flags

| Comparison | GPT | Claude | Sign flip | Both null | Reversal flag |
|---|---|---|---|---|---|
| dp_minus_sd_global | +2.9% | -4.8% | True | True | False |
| dp_minus_sd_countdown | +0.0% | +0.0% | False | True | False |
| dp_minus_sd_knight_knave | +6.7% | -11.1% | True | True | False |
| anchor_following_pooled_wrong_anchors | 0.7% | 2.1% | False | True | False |

## Claude token usage (descriptive)

- Total tokens: 3,924,606
- API calls (estimated): 2205
- Estimated USD (aborted-run calibration): ~$10.24
- No GPT vs Claude token-efficiency comparison (out of scope).

## Robustness interpretation (audit framing)

- **RQ2 (DP vs SD):** both models show small DP−SD contrasts with bootstrap CIs including zero at the matched rep=1 global level.
- **RQ3 (neutral anchors):** both models show rare anchor-following under wrong-anchor presentation.
- **RQ1 (deliberation >> baselines):** not evaluated on Claude in this reduced run.
- Aborted cost-calibration JSONL is excluded from all analyses above.

## Output tables

- Claude tables: `results/study2_claude/claude_only/tables`
- Matched comparison: `results/study2_claude/matched/tables/model_comparison.csv`
- Reversal flags: `results/study2_claude/matched/tables/reversal_flags.csv`
