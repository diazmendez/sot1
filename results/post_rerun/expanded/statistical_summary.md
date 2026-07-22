# Statistical Summary: expanded

- Rows: 1440
- Benchmarks: bbh_logical_deduction, bbh_web_of_lies, countdown, knight_knave
- Repetitions: 1, 2, 3

## Global accuracy

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 360 | 150 | 41.7% | [34.2%, 49.5%] |
| self_consistency | 360 | 154 | 42.8% | [34.4%, 51.4%] |
| standard_debate_v2 | 360 | 269 | 74.7% | [67.2%, 82.5%] |
| dissent_preserving_v2 | 360 | 270 | 75.0% | [66.9%, 83.1%] |

## Key bootstrap contrasts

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

- Token usage: available for 840/1440 trials in this mode slice

## Interpretation

Explicit multi-agent deliberation improves hard reasoning relative to single-agent and self-consistency baselines. Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate after focal reruns; its value is mechanistic and diagnostic.
