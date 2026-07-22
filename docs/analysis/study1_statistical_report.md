# Study 1 Statistical Report

> **Note:** This report covers original Study 1 only (600 trials, repetition 1). For post-rerun consolidated results (original, focal, expanded), see [post_rerun_consolidation.md](post_rerun_consolidation.md) and [post_rerun_paper_framing.md](post_rerun_paper_framing.md).

## Dataset

- Total trials: 600 (50 problems × 4 architectures × 3 anchor conditions)
- Non-normalizable answers included and counted as incorrect
- Bootstrap CIs: 1000 iterations, clustered by problem_id, 95% percentile intervals

## Global accuracy

| Architecture | N | Correct | Accuracy | 95% CI | Non-norm |
|---|---|---|---|---|---|
| single_agent_cot | 150 | 78 | 52.0% | [40.0%, 64.7%] | 0 |
| self_consistency | 150 | 81 | 54.0% | [41.3%, 67.3%] | 0 |
| standard_debate_v2 | 150 | 119 | 79.3% | [71.3%, 86.7%] | 5 |
| dissent_preserving_v2 | 150 | 121 | 80.7% | [71.3%, 88.7%] | 6 |

## Accuracy by benchmark

| Architecture | Benchmark | Accuracy | 95% CI |
|---|---|---|---|
| single_agent_cot | bbh_logical_deduction | 100.0% | [100.0%, 100.0%] |
| single_agent_cot | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| single_agent_cot | countdown | 8.3% | [1.7%, 16.7%] |
| single_agent_cot | knight_knave | 62.2% | [42.2%, 82.2%] |
| self_consistency | bbh_logical_deduction | 100.0% | [100.0%, 100.0%] |
| self_consistency | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| self_consistency | countdown | 15.0% | [3.3%, 28.4%] |
| self_consistency | knight_knave | 60.0% | [40.0%, 80.0%] |
| standard_debate_v2 | bbh_logical_deduction | 95.8% | [87.5%, 100.0%] |
| standard_debate_v2 | bbh_web_of_lies | 95.2% | [85.7%, 100.0%] |
| standard_debate_v2 | countdown | 71.7% | [58.3%, 85.0%] |
| standard_debate_v2 | knight_knave | 73.3% | [57.8%, 88.9%] |
| dissent_preserving_v2 | bbh_logical_deduction | 87.5% | [62.5%, 100.0%] |
| dissent_preserving_v2 | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| dissent_preserving_v2 | countdown | 71.7% | [55.0%, 86.7%] |
| dissent_preserving_v2 | knight_knave | 80.0% | [64.4%, 93.3%] |

## Anchor-following

| Architecture | Condition | N | Followed | Rate | 95% CI |
|---|---|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 50 | 0 | 0.0% | [0.0%, 0.0%] |
| single_agent_cot | public_wrong_anchor | 50 | 0 | 0.0% | [0.0%, 0.0%] |
| self_consistency | private_wrong_anchor | 50 | 2 | 4.0% | [0.0%, 10.0%] |
| self_consistency | public_wrong_anchor | 50 | 0 | 0.0% | [0.0%, 0.0%] |
| standard_debate_v2 | private_wrong_anchor | 50 | 1 | 2.0% | [0.0%, 6.0%] |
| standard_debate_v2 | public_wrong_anchor | 50 | 0 | 0.0% | [0.0%, 0.0%] |
| dissent_preserving_v2 | private_wrong_anchor | 50 | 1 | 2.0% | [0.0%, 6.0%] |
| dissent_preserving_v2 | public_wrong_anchor | 50 | 1 | 2.0% | [0.0%, 6.0%] |

## Dissent diagnostics (Dissent-Preserving only)

| Metric | Value | Count | Rate |
|---|---|---|---|
| minority_answer_preserved | true | 66 | 44.0% |
| minority_reasoning_used | true | 14 | 9.3% |
| dissent_changed_final_answer | true | 2 | 1.3% |
| dissent_improved_answer | true | 0 | 0.0% |
| dissent_hurt_answer | true | 1 | 0.7% |
| easy_task_corruption | true | 4 | 2.7% |
| final_answer_source | majority | 105 | 70.0% |
| final_answer_source | minority | 1 | 0.7% |
| final_answer_source | reconciled | 43 | 28.7% |
| final_answer_source | fallback | 1 | 0.7% |

## Bootstrap contrasts

| Contrast | Benchmark | Diff | 95% CI |
|---|---|---|---|
| dissent_preserving_v2 - standard_debate_v2 | global | +1.3% | [-6.7%, +8.7%] |
| standard_debate_v2 - single_agent_cot | global | +27.3% | [+18.0%, +36.7%] |
| dissent_preserving_v2 - single_agent_cot | global | +28.7% | [+17.3%, +40.0%] |
| self_consistency - single_agent_cot | global | +2.0% | [-4.0%, +9.3%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_logical_deduction | -8.3% | [-25.0%, +0.0%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_web_of_lies | +4.8% | [+0.0%, +14.3%] |
| dissent_preserving_v2 - standard_debate_v2 | countdown | +0.0% | [-15.0%, +15.0%] |
| dissent_preserving_v2 - standard_debate_v2 | knight_knave | +6.7% | [+0.0%, +13.3%] |

## Interpretation

Non-normalizable model outputs were retained as valid experimental trials and counted as incorrect answers. This preserves the full 600-trial denominator and avoids inflating accuracy by excluding format failures.

Anchor-following was rare under neutral wrong-anchor presentation (≤4% across all architectures).

The main observed gain is from explicit multi-agent deliberation relative to single-agent and self-consistency baselines.

In this original 600-trial snapshot, Dissent-Preserving exceeded Standard Debate by +1.3pp globally (+6.7pp on Knight-Knave); bootstrap CIs include zero. **After focal reruns (Spec 013–014), DP and SD are not reliably distinguishable in accuracy.** See [post_rerun_paper_framing.md](post_rerun_paper_framing.md) for current framing.
