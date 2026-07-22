# Statistical Summary: original

- Rows: 600
- Benchmarks: bbh_logical_deduction, bbh_web_of_lies, countdown, knight_knave
- Repetitions: 1

## Global accuracy

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 150 | 78 | 52.0% | [45.3%, 59.3%] |
| self_consistency | 150 | 81 | 54.0% | [46.7%, 62.7%] |
| standard_debate_v2 | 150 | 119 | 79.3% | [72.7%, 86.0%] |
| dissent_preserving_v2 | 150 | 121 | 80.7% | [72.7%, 88.7%] |

## Key bootstrap contrasts

| Contrast | Benchmark | Diff | 95% CI |
|---|---|---|---|
| dissent_preserving_v2 - standard_debate_v2 | global | +1.3% | [-5.3%, +7.3%] |
| standard_debate_v2 - single_agent_cot | global | +27.3% | [+22.7%, +32.0%] |
| dissent_preserving_v2 - single_agent_cot | global | +28.7% | [+21.3%, +36.0%] |
| self_consistency - single_agent_cot | global | +2.0% | [-4.0%, +8.7%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_logical_deduction | -8.3% | [-25.0%, +0.0%] |
| dissent_preserving_v2 - standard_debate_v2 | bbh_web_of_lies | +4.8% | [+0.0%, +14.3%] |
| dissent_preserving_v2 - standard_debate_v2 | countdown | +0.0% | [-15.0%, +15.0%] |
| dissent_preserving_v2 - standard_debate_v2 | knight_knave | +6.7% | [+0.0%, +13.3%] |

- Token usage: not recoverable for original Study 1

## Interpretation

Explicit multi-agent deliberation improves hard reasoning relative to single-agent and self-consistency baselines. Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate after focal reruns; its value is mechanistic and diagnostic.
