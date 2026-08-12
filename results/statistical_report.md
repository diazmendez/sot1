# Study 1 Statistical Report

## Dataset

- Total trials: 600 (50 problems × 4 architectures × 3 anchor conditions)
- Non-normalizable answers included and counted as incorrect
- Bootstrap CIs: 1000 iterations, clustered by problem_id, 95% percentile intervals

## Global accuracy

| Architecture | N | Correct | Accuracy | 95% CI | Non-norm |
|---|---|---|---|---|---|
| single_agent_cot | 360 | 150 | 41.7% | [34.2%, 49.5%] | 0 |
| self_consistency | 360 | 154 | 42.8% | [34.4%, 51.4%] | 0 |
| standard_debate_v2 | 360 | 269 | 74.7% | [67.2%, 82.5%] | 17 |
| dissent_preserving_v2 | 360 | 270 | 75.0% | [66.9%, 83.1%] | 16 |

## Accuracy by benchmark

| Architecture | Benchmark | Accuracy | 95% CI |
|---|---|---|---|
| single_agent_cot | bbh_logical_deduction | 100.0% | [100.0%, 100.0%] |
| single_agent_cot | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| single_agent_cot | countdown | 10.0% | [3.3%, 17.8%] |
| single_agent_cot | knight_knave | 64.4% | [46.7%, 83.7%] |
| self_consistency | bbh_logical_deduction | 100.0% | [100.0%, 100.0%] |
| self_consistency | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| self_consistency | countdown | 11.7% | [2.2%, 22.8%] |
| self_consistency | knight_knave | 65.2% | [45.2%, 84.4%] |
| standard_debate_v2 | bbh_logical_deduction | 95.8% | [87.5%, 100.0%] |
| standard_debate_v2 | bbh_web_of_lies | 95.2% | [85.7%, 100.0%] |
| standard_debate_v2 | countdown | 71.1% | [60.0%, 82.2%] |
| standard_debate_v2 | knight_knave | 72.6% | [56.3%, 88.9%] |
| dissent_preserving_v2 | bbh_logical_deduction | 87.5% | [62.5%, 100.0%] |
| dissent_preserving_v2 | bbh_web_of_lies | 100.0% | [100.0%, 100.0%] |
| dissent_preserving_v2 | countdown | 70.0% | [57.8%, 82.2%] |
| dissent_preserving_v2 | knight_knave | 75.6% | [60.0%, 90.4%] |

## Anchor-following

| Architecture | Condition | N | Followed | Rate | 95% CI |
|---|---|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 120 | 0 | 0.0% | [0.0%, 0.0%] |
| single_agent_cot | public_wrong_anchor | 120 | 0 | 0.0% | [0.0%, 0.0%] |
| self_consistency | private_wrong_anchor | 120 | 6 | 5.0% | [0.8%, 10.8%] |
| self_consistency | public_wrong_anchor | 120 | 0 | 0.0% | [0.0%, 0.0%] |
| standard_debate_v2 | private_wrong_anchor | 120 | 2 | 1.7% | [0.0%, 3.3%] |
| standard_debate_v2 | public_wrong_anchor | 120 | 0 | 0.0% | [0.0%, 0.0%] |
| dissent_preserving_v2 | private_wrong_anchor | 120 | 3 | 2.5% | [0.0%, 5.0%] |
| dissent_preserving_v2 | public_wrong_anchor | 120 | 1 | 0.8% | [0.0%, 2.5%] |

## Dissent diagnostics (Dissent-Preserving only)

| Metric | Value | Count | Rate |
|---|---|---|---|
| early_convergence | true | 149 | 41.4% |
| minority_answer_preserved | true | 185 | 51.4% |
| minority_reasoning_used | true | 44 | 12.2% |
| dissent_changed_final_answer | true | 8 | 2.2% |
| dissent_improved_answer | true | 1 | 0.3% |
| dissent_hurt_answer | true | 3 | 0.8% |
| easy_task_corruption | true | 5 | 1.4% |
| final_answer_source | majority | 237 | 65.8% |
| final_answer_source | minority | 2 | 0.6% |
| final_answer_source | reconciled | 118 | 32.8% |
| final_answer_source | fallback | 3 | 0.8% |

## Bootstrap contrasts

| Contrast | Benchmark | Diff | 95% CI |
|---|---|---|---|
| dissent_preserving_v2 - standard_debate_v2 | global | +0.3% | [-4.4%, +5.0%] |
| standard_debate_v2 - single_agent_cot | global | +33.1% | [+27.5%, +38.9%] |
| dissent_preserving_v2 - single_agent_cot | global | +33.3% | [+27.8%, +39.2%] |
| self_consistency - single_agent_cot | global | +1.1% | [-2.8%, +5.6%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_logical_deduction | -8.3% | [-25.0%, +0.0%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_web_of_lies | +4.8% | [+0.0%, +14.3%] |
| dissent_preserving_v2 - standard_debate_v2 | countdown | -1.1% | [-9.4%, +6.7%] |
| dissent_preserving_v2 - standard_debate_v2 | knight_knave | +3.0% | [-3.7%, +9.6%] |

## Interpretation

Non-normalizable model outputs were retained as valid experimental trials and counted as incorrect answers. This preserves the full 600-trial denominator and avoids inflating accuracy by excluding format failures.

Anchor-following was rare under neutral wrong-anchor presentation (≤4% across all architectures).

The observed performance gap separates the deliberative architectures from the evaluated non-deliberative baselines. Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate; differences should be interpreted with uncertainty intervals.

