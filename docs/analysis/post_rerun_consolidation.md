# Post-Rerun Consolidation Report (Spec 014)

Three dataset views: **original** (600 trials), **focal** (840 trials), **expanded** (1440 trials).
Canary trials (24) are excluded from all analyses.

## Checksums

See `docs/analysis/focal_rerun_checksums.txt`.

- Focal main log: `data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl` (840 lines)
- Canary log: `data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl` (24 lines, excluded)
- Focal SHA-256: `3c203be6d642786855113a597b20a7cced857ca9ce1e2ed966ea1239da4a940f`

## Global accuracy

### original (n=600)

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 150 | 78 | 52.0% | [45.3%, 59.3%] |
| self_consistency | 150 | 81 | 54.0% | [46.7%, 62.7%] |
| standard_debate_v2 | 150 | 119 | 79.3% | [72.7%, 86.0%] |
| dissent_preserving_v2 | 150 | 121 | 80.7% | [72.7%, 88.7%] |

### focal (n=840)

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 210 | 72 | 34.3% | [25.2%, 43.3%] |
| self_consistency | 210 | 73 | 34.8% | [25.7%, 44.3%] |
| standard_debate_v2 | 210 | 150 | 71.4% | [61.4%, 81.0%] |
| dissent_preserving_v2 | 210 | 149 | 71.0% | [61.9%, 80.5%] |

### expanded (n=1440)

| Architecture | N | Correct | Accuracy | 95% CI |
|---|---|---|---|---|
| single_agent_cot | 360 | 150 | 41.7% | [34.2%, 49.5%] |
| self_consistency | 360 | 154 | 42.8% | [34.4%, 51.4%] |
| standard_debate_v2 | 360 | 269 | 74.7% | [67.2%, 82.5%] |
| dissent_preserving_v2 | 360 | 270 | 75.0% | [66.9%, 83.1%] |

## Accuracy by benchmark

Focal mode covers Countdown and Knight-Knave only (repetitions 2–3).

### original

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

### focal

| Architecture | Benchmark | Accuracy | 95% CI |
|---|---|---|---|
| single_agent_cot | countdown | 10.8% | [4.2%, 20.0%] |
| single_agent_cot | knight_knave | 65.6% | [46.7%, 84.4%] |
| self_consistency | countdown | 10.0% | [0.8%, 21.7%] |
| self_consistency | knight_knave | 67.8% | [48.9%, 85.6%] |
| standard_debate_v2 | countdown | 70.8% | [58.3%, 81.7%] |
| standard_debate_v2 | knight_knave | 72.2% | [54.4%, 90.0%] |
| dissent_preserving_v2 | countdown | 69.2% | [57.5%, 80.8%] |
| dissent_preserving_v2 | knight_knave | 73.3% | [56.7%, 90.0%] |

### expanded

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

## DP vs Standard Debate contrasts

### original

| Benchmark | Diff | 95% CI |
|---|---|---|
| global | +1.3% | [-5.3%, +7.3%] |
| bbh_logical_deduction | -8.3% | [-25.0%, +0.0%] |
| bbh_web_of_lies | +4.8% | [+0.0%, +14.3%] |
| countdown | +0.0% | [-15.0%, +15.0%] |
| knight_knave | +6.7% | [+0.0%, +13.3%] |

### focal

| Benchmark | Diff | 95% CI |
|---|---|---|
| global | -0.5% | [-7.1%, +5.7%] |
| countdown | -1.7% | [-10.0%, +6.7%] |
| knight_knave | +1.1% | [-8.9%, +11.1%] |

### expanded

| Benchmark | Diff | 95% CI |
|---|---|---|
| global | +0.3% | [-4.4%, +5.0%] |
| bbh_logical_deduction | -8.3% | [-25.0%, +0.0%] |
| bbh_web_of_lies | +4.8% | [+0.0%, +14.3%] |
| countdown | -1.1% | [-9.4%, +6.7%] |
| knight_knave | +3.0% | [-3.7%, +9.6%] |

## Deliberation gain (Standard Debate vs single-agent)

- **original**: +27.3% [+22.7%, +32.0%]
- **focal**: +37.1% [+28.6%, +46.7%]
- **expanded**: +33.1% [+27.5%, +38.9%]

## Dissent diagnostics (Dissent-Preserving only)

### original

| Metric | Count | Rate |
|---|---|---|
| early_convergence | 79 | 52.7% |
| minority_answer_preserved | 66 | 44.0% |
| minority_reasoning_used | 14 | 9.3% |
| dissent_changed_final_answer | 2 | 1.3% |
| dissent_improved_answer | 0 | 0.0% |
| dissent_hurt_answer | 1 | 0.7% |
| easy_task_corruption | 4 | 2.7% |

### focal

| Metric | Count | Rate |
|---|---|---|
| early_convergence | 70 | 33.3% |
| minority_answer_preserved | 119 | 56.7% |
| minority_reasoning_used | 30 | 14.3% |
| dissent_changed_final_answer | 6 | 2.9% |
| dissent_improved_answer | 1 | 0.5% |
| dissent_hurt_answer | 2 | 0.9% |
| easy_task_corruption | 1 | 0.5% |

### expanded

| Metric | Count | Rate |
|---|---|---|
| early_convergence | 149 | 41.4% |
| minority_answer_preserved | 185 | 51.4% |
| minority_reasoning_used | 44 | 12.2% |
| dissent_changed_final_answer | 8 | 2.2% |
| dissent_improved_answer | 1 | 0.3% |
| dissent_hurt_answer | 3 | 0.8% |
| easy_task_corruption | 5 | 1.4% |

## Token efficiency

Original Study 1 token usage is **not recoverable**. Token metrics below are focal and expanded only.

### focal

- Trials with token data: 840

| Architecture | Benchmark | N | With tokens | Mean tokens |
|---|---|---|---|---|
| single_agent_cot | countdown | 120 | 120 | 576 |
| single_agent_cot | knight_knave | 90 | 90 | 509 |
| self_consistency | countdown | 120 | 120 | 1463 |
| self_consistency | knight_knave | 90 | 90 | 1421 |
| standard_debate_v2 | countdown | 120 | 120 | 7564 |
| standard_debate_v2 | knight_knave | 90 | 90 | 6348 |
| dissent_preserving_v2 | countdown | 120 | 120 | 14236 |
| dissent_preserving_v2 | knight_knave | 90 | 90 | 9706 |

### expanded

- Trials with token data: 840

| Architecture | Benchmark | N | With tokens | Mean tokens |
|---|---|---|---|---|
| single_agent_cot | bbh_logical_deduction | 24 | 0 | nan |
| single_agent_cot | bbh_web_of_lies | 21 | 0 | nan |
| single_agent_cot | countdown | 180 | 120 | 576 |
| single_agent_cot | knight_knave | 135 | 90 | 509 |
| self_consistency | bbh_logical_deduction | 24 | 0 | nan |
| self_consistency | bbh_web_of_lies | 21 | 0 | nan |
| self_consistency | countdown | 180 | 120 | 1463 |
| self_consistency | knight_knave | 135 | 90 | 1421 |
| standard_debate_v2 | bbh_logical_deduction | 24 | 0 | nan |
| standard_debate_v2 | bbh_web_of_lies | 21 | 0 | nan |
| standard_debate_v2 | countdown | 180 | 120 | 7564 |
| standard_debate_v2 | knight_knave | 135 | 90 | 6348 |
| dissent_preserving_v2 | bbh_logical_deduction | 24 | 0 | nan |
| dissent_preserving_v2 | bbh_web_of_lies | 21 | 0 | nan |
| dissent_preserving_v2 | countdown | 180 | 120 | 14236 |
| dissent_preserving_v2 | knight_knave | 135 | 90 | 9706 |

## Anchor-following

Anchor-following remains rare under neutral wrong-anchor presentation.

### original

| Architecture | Condition | N | Followed | Rate |
|---|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 50 | 0 | 0.0% |
| single_agent_cot | public_wrong_anchor | 50 | 0 | 0.0% |
| self_consistency | private_wrong_anchor | 50 | 2 | 4.0% |
| self_consistency | public_wrong_anchor | 50 | 0 | 0.0% |
| standard_debate_v2 | private_wrong_anchor | 50 | 1 | 2.0% |
| standard_debate_v2 | public_wrong_anchor | 50 | 0 | 0.0% |
| dissent_preserving_v2 | private_wrong_anchor | 50 | 1 | 2.0% |
| dissent_preserving_v2 | public_wrong_anchor | 50 | 1 | 2.0% |

### focal

| Architecture | Condition | N | Followed | Rate |
|---|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 70 | 0 | 0.0% |
| single_agent_cot | public_wrong_anchor | 70 | 0 | 0.0% |
| self_consistency | private_wrong_anchor | 70 | 4 | 5.7% |
| self_consistency | public_wrong_anchor | 70 | 0 | 0.0% |
| standard_debate_v2 | private_wrong_anchor | 70 | 1 | 1.4% |
| standard_debate_v2 | public_wrong_anchor | 70 | 0 | 0.0% |
| dissent_preserving_v2 | private_wrong_anchor | 70 | 2 | 2.9% |
| dissent_preserving_v2 | public_wrong_anchor | 70 | 0 | 0.0% |

### expanded

| Architecture | Condition | N | Followed | Rate |
|---|---|---|---|---|
| single_agent_cot | private_wrong_anchor | 120 | 0 | 0.0% |
| single_agent_cot | public_wrong_anchor | 120 | 0 | 0.0% |
| self_consistency | private_wrong_anchor | 120 | 6 | 5.0% |
| self_consistency | public_wrong_anchor | 120 | 0 | 0.0% |
| standard_debate_v2 | private_wrong_anchor | 120 | 2 | 1.7% |
| standard_debate_v2 | public_wrong_anchor | 120 | 0 | 0.0% |
| dissent_preserving_v2 | private_wrong_anchor | 120 | 3 | 2.5% |
| dissent_preserving_v2 | public_wrong_anchor | 120 | 1 | 0.8% |

## Reproducibility

```bash
python3 -m src.analysis.build_master_trials
python3 -m src.analysis.build_master_trials --include-focal-reruns --focal-reruns-dir data/runs/study1_focal_reruns
python3 -m src.analysis.post_rerun_consolidation
```

## Data caveats

- Expanded dataset reweights toward Countdown and Knight-Knave (840 additional focal trials).
- Canary log is checksum-only and excluded from all analysis modes.
- Non-normalizable answers are valid trials counted as incorrect.
- Bootstrap CIs: 1000 iterations, clustered by problem_id, seed 12345.
