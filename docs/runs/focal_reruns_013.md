# Run Log: Spec 013 Focal Reruns

## Metadata

- Date: 2026-06-24 23:35 – 2026-06-25 03:30 CEST
- Git commit: (uncommitted, post Spec 012)
- Runner: `python -m src.experiments.run_focal_reruns`
- Run duration: ~4 hours
- Spec: 013_focal_reruns_countdown_knight_knave

## Command

```bash
python -m src.experiments.run_focal_reruns \
  --repetitions 2 3 \
  --benchmarks countdown knight_knave \
  --architectures single_agent_cot self_consistency standard_debate_v2 dissent_preserving_v2 \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --model gpt-4.1-mini \
  --temperature 0.7 \
  --out-dir data/runs/study1_focal_reruns
```

## Results summary

| Metric | Value |
|--------|-------|
| Completed trials | 840/840 |
| Failed attempts | 0 |
| Output JSONL | `data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl` |
| Expanded master table | 1440 rows (600 + 840) |
| token_usage_available (focal) | 840/840 (100%) |
| total_tokens > 0 (focal) | 840/840 (100%) |
| Original Study 1 build | 600 rows (unchanged) |
| Historical logs modified | No |

## Global accuracy (1440 trials, expanded dataset)

| Architecture | Correct | Total | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 150 | 360 | 41.7% | [41.3%, 65.6%] |
| self_consistency | 154 | 360 | 42.8% | [42.0%, 66.7%] |
| standard_debate_v2 | 269 | 360 | 74.7% | [71.8%, 85.8%] |
| dissent_preserving_v2 | 270 | 360 | 75.0% | [70.7%, 86.2%] |

## Accuracy by benchmark (all repetitions)

| Architecture | Countdown (n=180) | Knight-Knave (n=135) | BBH LD (n=24) | BBH WoL (n=21) |
|---|---|---|---|---|
| single_agent_cot | 10.0% | 64.4% | 100.0% | 100.0% |
| self_consistency | 11.7% | 65.2% | 100.0% | 100.0% |
| standard_debate_v2 | 71.1% | 72.6% | 95.8% | 95.2% |
| dissent_preserving_v2 | 70.0% | 75.6% | 87.5% | 100.0% |

## Bootstrap contrasts: DP vs Standard Debate

| Benchmark | Diff | 95% CI | Interpretation |
|---|---|---|---|
| Global | +0.3% | [-5.6%, +4.4%] | No difference |
| Countdown | -1.1% | [-9.4%, +6.7%] | No difference |
| Knight-Knave | +3.0% | [-3.7%, +9.6%] | Suggestive but CI includes zero |

## Other contrasts

| Contrast | Diff | 95% CI |
|---|---|---|
| standard_debate_v2 - single_agent_cot | +33.1% | [+16.2%, +35.1%] |
| dissent_preserving_v2 - single_agent_cot | +33.3% | [+15.8%, +35.1%] |
| self_consistency - single_agent_cot | +1.1% | [-2.7%, +4.4%] |

## Interpretation

1. **Deliberation gain is large and stable**: Both Standard Debate and Dissent-Preserving gain ~33pp over single-agent baselines. This is the dominant effect.

2. **DP vs Standard Debate is indistinguishable**: With 3 repetitions on the discriminative benchmarks, the Knight-Knave advantage that appeared selective in the pilot (+6.7pp) shrinks to +3.0pp with a CI spanning zero. There is no statistically detectable difference between the two deliberative architectures.

3. **Countdown**: Both deliberative architectures plateau at ~70-71%. DP shows no advantage.

4. **Knight-Knave**: DP shows 75.6% vs SD 72.6%, a +3.0pp difference, but the CI [-3.7%, +9.6%] does not exclude zero.

5. **Token logging validated**: 100% coverage on all 840 new trials confirms Spec 012 works in production.

6. **Self-consistency provides no meaningful gain over single-agent**: +1.1pp with CI spanning zero.

## Conclusion

The main finding is that **explicit multi-agent deliberation** (either Standard Debate or Dissent-Preserving) substantially improves hard reasoning tasks, but the additional reconciler/judge/auditor pipeline of Dissent-Preserving does not produce statistically detectable gains over Standard Debate at this sample size and model capability level.

The selective Knight-Knave advantage observed in the single-repetition pilot was likely sampling noise that did not replicate with additional repetitions.
