# Statistical Summary: focal

- Rows: 840
- Benchmarks: countdown, knight_knave
- Repetitions: 2, 3

## Global accuracy

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 210 | 72 | 34.3% | [25.2%, 43.3%] |
| self_consistency | 210 | 73 | 34.8% | [25.7%, 44.3%] |
| standard_debate_v2 | 210 | 150 | 71.4% | [61.4%, 81.0%] |
| dissent_preserving_v2 | 210 | 149 | 71.0% | [61.9%, 80.5%] |

## Key bootstrap contrasts

| Contrast | Benchmark | Diff | 95% CI |
|---|---|---|---|
| dissent_preserving_v2 - standard_debate_v2 | global | -0.5% | [-7.1%, +5.7%] |
| standard_debate_v2 - single_agent_cot | global | +37.1% | [+28.6%, +46.7%] |
| dissent_preserving_v2 - single_agent_cot | global | +36.7% | [+30.0%, +43.3%] |
| self_consistency - single_agent_cot | global | +0.5% | [-4.3%, +5.2%] |
| dissent_preserving_v2 - standard_debate_v2 | countdown | -1.7% | [-10.0%, +6.7%] |
| dissent_preserving_v2 - standard_debate_v2 | knight_knave | +1.1% | [-8.9%, +11.1%] |

- Token usage: available for 840/840 trials in this mode slice

## Interpretation

Explicit multi-agent deliberation improves hard reasoning relative to single-agent and self-consistency baselines. Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate after focal reruns; its value is mechanistic and diagnostic.
