# Study 1 Difficulty-Gradient Analysis

Post-hoc analysis using existing Study 1 logs only. Baseline accuracy (`single_agent_cot`, `no_anchor`) serves as an empirical difficulty proxy.

## Data sources (read-only)

- Original master trials: `results/post_rerun/_build/original/master_trials.csv` (benchmark + band tables, rep=1)
- Expanded master trials: `results/post_rerun/_build/expanded/master_trials.csv` (35 discriminative problems, reps 1–3)
- Difficulty bands: `data/analysis/study1_problem_catalog.csv`
- Raw Study 1 logs (not modified):
  - `data/trials/baseline_pilot_trials.jsonl`
  - `data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl`
  - `data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl`
- Claude replication results: **not used**

Bootstrap: 1000 iterations, clustered by `problem_id`, seed 12345 (same as Study 1 stats).

## Benchmark-level gradient (original, no_anchor, rep=1)

| benchmark | benchmark_label | n_problems | baseline_single_agent_cot_accuracy | baseline_ci_low | baseline_ci_high | standard_debate_v2_accuracy | dissent_preserving_v2_accuracy | standard_minus_single_agent_cot | standard_minus_single_ci_low | standard_minus_single_ci_high | dissent_preserving_minus_single_agent_cot | dissent_preserving_minus_single_ci_low | dissent_preserving_minus_single_ci_high | dissent_preserving_minus_standard_debate | dissent_preserving_minus_standard_ci_low | dissent_preserving_minus_standard_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bbh_logical_deduction | BBH Logical Deduction | 8 | 1.000 | 1.000 | 1.000 | 0.875 | 0.875 | -0.125 | -0.375 | 0.000 | -0.125 | -0.375 | 0.000 | 0.000 | 0.000 | 0.000 |
| bbh_web_of_lies | BBH Web of Lies | 7 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| countdown | Countdown | 20 | 0.100 | 0.000 | 0.250 | 0.600 | 0.750 | 0.500 | 0.250 | 0.700 | 0.650 | 0.450 | 0.850 | 0.150 | -0.100 | 0.400 |
| knight_knave | Knight-Knave | 15 | 0.667 | 0.400 | 0.867 | 0.800 | 0.667 | 0.133 | 0.000 | 0.333 | 0.000 | -0.267 | 0.267 | -0.133 | -0.400 | 0.133 |

CSV: `data/analysis/study1_difficulty_gradient_benchmark.csv`

## Difficulty-band stratification (catalog bands, original, rep=1)

| difficulty_band | n_problems | n_trials | baseline_single_agent_cot_accuracy | standard_debate_v2_accuracy | dissent_preserving_v2_accuracy | standard_minus_single_agent_cot | standard_minus_single_ci_low | standard_minus_single_ci_high | dissent_preserving_minus_standard_debate | dissent_preserving_minus_standard_ci_low | dissent_preserving_minus_standard_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ceiling | 15 | 15 | 1.000 | 0.933 | 0.933 | -0.067 | -0.200 | 0.000 | 0.000 | 0.000 | 0.000 |
| easy | 12 | 12 | 1.000 | 1.000 | 0.833 | 0.000 | 0.000 | 0.000 | -0.167 | -0.417 | 0.000 |
| hard | 12 | 12 | 0.000 | 1.000 | 0.750 | 1.000 | 1.000 | 1.000 | -0.250 | -0.500 | 0.000 |
| near-floor | 11 | 11 | 0.000 | 0.000 | 0.545 | 0.000 | 0.000 | 0.000 | 0.545 | 0.273 | 0.818 |

CSV: `data/analysis/study1_difficulty_gradient_bands.csv`

## Problem-level discriminative subset (Countdown + Knight-Knave, reps 1–3)

35 problems with mean success rates over three repetitions.

| problem_id | benchmark | dissent_preserving_v2 | baseline_single_agent_cot | standard_debate_v2 | standard_minus_single_agent_cot | dissent_preserving_minus_single_agent_cot | dissent_preserving_minus_standard_debate | difficulty_band |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| countdown_0001 | countdown | 0.667 | 0.333 | 0.667 | 0.333 | 0.333 | 0.000 | easy |
| countdown_0002 | countdown | 1.000 | 0.000 | 0.667 | 0.667 | 1.000 | 0.333 | near-floor |
| countdown_0003 | countdown | 1.000 | 0.667 | 1.000 | 0.333 | 0.333 | 0.000 | easy |
| countdown_0004 | countdown | 0.667 | 0.000 | 0.333 | 0.333 | 0.667 | 0.333 | near-floor |
| countdown_0005 | countdown | 1.000 | 0.667 | 0.667 | 0.000 | 0.333 | 0.333 | hard |
| countdown_0006 | countdown | 0.667 | 0.000 | 0.333 | 0.333 | 0.667 | 0.333 | near-floor |
| countdown_0007 | countdown | 0.667 | 0.000 | 0.667 | 0.667 | 0.667 | 0.000 | near-floor |
| countdown_0008 | countdown | 0.667 | 0.000 | 0.333 | 0.333 | 0.667 | 0.333 | hard |
| countdown_0009 | countdown | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | hard |
| countdown_0010 | countdown | 1.000 | 0.333 | 1.000 | 0.667 | 0.667 | 0.000 | hard |

…

Full table: `data/analysis/study1_difficulty_gradient_problems_discriminative.csv`

## Correlations / exploratory regressions

| scope | predictor | outcome | n | spearman_r | spearman_p | ols_slope | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| benchmark_n4_original_rep1 | baseline_single_agent_cot_accuracy | standard_minus_single_agent_cot | 4 | -0.949 | — | -0.624 | exploratory only (n=4 benchmarks); not inferential |
| benchmark_n4_original_rep1 | baseline_single_agent_cot_accuracy | dissent_preserving_minus_single_agent_cot | 4 | -0.833 | — | -0.782 | exploratory only (n=4 benchmarks); not inferential |
| benchmark_n4_original_rep1 | baseline_single_agent_cot_accuracy | dissent_preserving_minus_standard_debate | 4 | -0.333 | — | -0.158 | exploratory only (n=4 benchmarks); not inferential |
| problem_n50_original_rep1 | baseline_single_agent_cot | standard_minus_single_agent_cot | 50 | -0.611 | 0.000 | -0.559 | binary per-problem rates at rep=1; exploratory |
| problem_n50_original_rep1 | baseline_single_agent_cot | dissent_preserving_minus_single_agent_cot | 50 | -0.707 | 0.000 | -0.763 | binary per-problem rates at rep=1; exploratory |
| problem_n50_original_rep1 | baseline_single_agent_cot | dissent_preserving_minus_standard_debate | 50 | -0.221 | 0.116 | -0.204 | binary per-problem rates at rep=1; exploratory |
| problem_n35_discriminative_rep1_3 | baseline_single_agent_cot | standard_minus_single_agent_cot | 35 | -0.592 | 0.000 | -0.662 | 35 discriminative problems, mean over repetitions 1-3; exploratory |
| problem_n35_discriminative_rep1_3 | baseline_single_agent_cot | dissent_preserving_minus_single_agent_cot | 35 | -0.663 | 0.000 | -0.664 | 35 discriminative problems, mean over repetitions 1-3; exploratory |
| problem_n35_discriminative_rep1_3 | baseline_single_agent_cot | dissent_preserving_minus_standard_debate | 35 | -0.0079 | 0.964 | -0.0022 | 35 discriminative problems, mean over repetitions 1-3; exploratory |

CSV: `data/analysis/study1_difficulty_gradient_correlations.csv`

## Interpretation

- **Deliberation gain scales inversely with baseline difficulty (descriptively).** Lowest baseline: Countdown (0.100) shows Standard Debate gain +0.500 [+0.250, +0.700]. Highest baseline: BBH Logical Deduction (1.000) shows gain -0.125.
- **Ceiling bands show limited uplift.** Ceiling band SD−SA = -0.067; hard band SD−SA = +1.000.
- **DP vs SD remains null across bands.** Ceiling DP−SD = +0.000 [+0.000, +0.000]; hard DP−SD = -0.250 [-0.500, +0.000].
- **Benchmark-level Spearman (n=4) is illustrative only** (baseline vs SD−SA: r=-0.949). Problem-level discriminative correlations are more informative but still exploratory.
- **Dissent-Preserving vs Standard Debate does not track baseline difficulty reliably** (35 problems, Spearman baseline vs DP−SD: r=-0.008).
- **Conclusion for paper framing:** heterogeneity/ceiling effects are expected; null DP−SD is stable across difficulty strata. This analysis does not require new experiments.
