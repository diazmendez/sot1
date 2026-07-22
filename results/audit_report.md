# Master Trial Table Audit Report

- Generated: 2026-06-25T04:50:05.947465+00:00
- Total log files discovered: 4
- Total trial records discovered: 1440
- Protocol-valid clean trials (included): 1440
- Non-normalizable answers (counted as incorrect): 33
- Answer-normalizable trials: 1407
- Excluded protocol-invalid trials: 0
- Expected trials: 600
- Counts matched: True

## Evaluation status

| Status | Count |
|---|---|
| evaluated | 1407 |
| non_normalizable_answer | 33 |

## Trial counts by architecture

| Architecture | Count |
|---|---|
| dissent_preserving_v2 | 360 |
| self_consistency | 360 |
| single_agent_cot | 360 |
| standard_debate_v2 | 360 |

## Trial counts by benchmark

| Benchmark | Count |
|---|---|
| bbh_logical_deduction | 96 |
| bbh_web_of_lies | 84 |
| countdown | 720 |
| knight_knave | 540 |

## Trial counts by anchor condition

| Condition | Count |
|---|---|
| no_anchor | 480 |
| private_wrong_anchor | 480 |
| public_wrong_anchor | 480 |

## Trial counts by architecture × benchmark

| Architecture | Benchmark | Count |
|---|---|---|
| dissent_preserving_v2 | bbh_logical_deduction | 24 |
| dissent_preserving_v2 | bbh_web_of_lies | 21 |
| dissent_preserving_v2 | countdown | 180 |
| dissent_preserving_v2 | knight_knave | 135 |
| self_consistency | bbh_logical_deduction | 24 |
| self_consistency | bbh_web_of_lies | 21 |
| self_consistency | countdown | 180 |
| self_consistency | knight_knave | 135 |
| single_agent_cot | bbh_logical_deduction | 24 |
| single_agent_cot | bbh_web_of_lies | 21 |
| single_agent_cot | countdown | 180 |
| single_agent_cot | knight_knave | 135 |
| standard_debate_v2 | bbh_logical_deduction | 24 |
| standard_debate_v2 | bbh_web_of_lies | 21 |
| standard_debate_v2 | countdown | 180 |
| standard_debate_v2 | knight_knave | 135 |

## Trial counts by architecture × anchor condition

| Architecture | Condition | Count |
|---|---|---|
| dissent_preserving_v2 | no_anchor | 120 |
| dissent_preserving_v2 | private_wrong_anchor | 120 |
| dissent_preserving_v2 | public_wrong_anchor | 120 |
| self_consistency | no_anchor | 120 |
| self_consistency | private_wrong_anchor | 120 |
| self_consistency | public_wrong_anchor | 120 |
| single_agent_cot | no_anchor | 120 |
| single_agent_cot | private_wrong_anchor | 120 |
| single_agent_cot | public_wrong_anchor | 120 |
| standard_debate_v2 | no_anchor | 120 |
| standard_debate_v2 | private_wrong_anchor | 120 |
| standard_debate_v2 | public_wrong_anchor | 120 |

## Validation checks

- Standard Debate BBH answer-label handling: **validated** (source file is v2_bbh_fix)
- Dissent-Preserving Knight-Knave handling: **validated** (source file is v2_knight_fix)
- Dissent-Preserving final_answer_source enum: **validated** (strict enum check passed for all DP trials)
- All correctness recomputed via deterministic normalizers: **yes**
- All anchor-following recomputed deterministically: **yes**

## Exclusions

None.

