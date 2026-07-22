# Spec 009: Bootstrap Statistics and Paper Tables

## Goal

Generate paper-ready statistical tables from the current Study 1 master trial table.

This spec uses the validated master table produced by Spec 008 as the single source of truth. It does not run new experiments, does not make model calls, does not modify raw logs, and does not introduce new architectures.

The purpose is to produce reproducible statistical summaries for the current 600-trial Study 1 dataset, including accuracy, anchor-following, dissent diagnostics, token efficiency, and bootstrap confidence intervals.

## Scientific framing

The current paper framing is:

> Multi-agent deliberation substantially improves hard reasoning tasks, while structured dissent preservation provides selective, task-dependent gains rather than uniform improvement. Anchor capture remains rare under neutral anchor presentation.

This spec supports that framing by generating formal statistical summaries from the consolidated Study 1 dataset.

## Scope

This spec implements:

1. Global accuracy summaries.
2. Accuracy by architecture and benchmark.
3. Accuracy by architecture, benchmark, and anchor condition.
4. Wrong-anchor following rates.
5. Dissent-preserving mechanism diagnostics.
6. Token efficiency summaries.
7. Bootstrap confidence intervals clustered by `problem_id`.
8. Bootstrap contrasts between key architectures.
9. A Markdown statistical report.

This spec does not implement:

1. New experiments.
2. New model calls.
3. New benchmarks.
4. New architectures.
5. Gated Deliberation.
6. AG2.
7. Stronger anchor manipulations.
8. Changes to normalizers.
9. Changes to raw JSONL logs.

## Required input

Use this file as the only required input:

```text
results/master_trials.csv
```

This table must come from Spec 008.

The script must fail loudly if the file is missing.

## Required outputs

Create the following output files:

```text
results/tables/global_accuracy.csv
results/tables/accuracy_by_benchmark.csv
results/tables/accuracy_by_anchor.csv
results/tables/anchor_following.csv
results/tables/dissent_diagnostics.csv
results/tables/efficiency.csv
results/tables/bootstrap_contrasts.csv
results/statistical_report.md
```

Create `results/tables/` if it does not exist.

## Required script

Add a new script:

```text
src/analysis/study1_statistics.py
```

It must run from the repository root as:

```bash
python -m src.analysis.study1_statistics
```

Optional arguments:

```bash
--master-table results/master_trials.csv
--out-dir results
--n-bootstrap 1000
--seed 12345
```

Default values:

```text
master_table = results/master_trials.csv
out_dir = results
n_bootstrap = 1000
seed = 12345
confidence_level = 0.95
cluster_col = problem_id
```

## Input validation

The script must fail loudly if:

1. `results/master_trials.csv` is missing.
2. Required columns are missing.
3. `is_correct` contains null values.
4. `valid_trial` contains false rows.
5. Architecture names are not canonical.
6. Anchor condition names are not canonical.
7. `problem_id` is missing.
8. `answer_normalizable` is missing.
9. `evaluation_status` is missing.
10. The master table does not contain exactly 600 rows.

The script must not silently drop rows.

## Canonical architecture names

The only valid architecture names are:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

## Canonical anchor condition names

The only valid anchor condition names are:

```text
no_anchor
private_wrong_anchor
public_wrong_anchor
```

## Non-normalizable answers

Non-normalizable answers must remain included.

They must be counted as incorrect.

Expected behavior:

```text
answer_normalizable = False
evaluation_status = non_normalizable_answer
is_correct = False
```

Do not exclude these rows from accuracy denominators.

## Bootstrap requirements

Use clustered bootstrap confidence intervals.

The clustering unit is:

```text
problem_id
```

Do not bootstrap individual rows independently.

For each bootstrap iteration:

1. Sample `problem_id` clusters with replacement.
2. Include all rows associated with each sampled `problem_id`.
3. Compute the statistic on the resampled data.
4. Repeat for `n_bootstrap` iterations.

Use percentile confidence intervals.

Default:

```text
n_bootstrap = 1000
confidence_level = 0.95
random_seed = 12345
```

The results must be deterministic for a fixed seed.

## Helper functions

Implement reusable helper functions inside `src/analysis/study1_statistics.py`, or in a small helper module if cleaner.

Required helper functions:

```text
cluster_bootstrap_mean_ci
cluster_bootstrap_rate_ci
cluster_bootstrap_difference_ci
```

Suggested behavior:

```text
cluster_bootstrap_mean_ci(
    df,
    value_col,
    cluster_col="problem_id",
    n_bootstrap=1000,
    seed=12345,
    confidence_level=0.95
)
```

```text
cluster_bootstrap_rate_ci(
    df,
    numerator_col,
    denominator_col=None,
    cluster_col="problem_id",
    n_bootstrap=1000,
    seed=12345,
    confidence_level=0.95
)
```

```text
cluster_bootstrap_difference_ci(
    df,
    group_col,
    value_col,
    group_a,
    group_b,
    cluster_col="problem_id",
    n_bootstrap=1000,
    seed=12345,
    confidence_level=0.95
)
```

For accuracy, use `is_correct` as a numeric boolean where `True = 1` and `False = 0`.

## Analysis 1: Global accuracy by architecture

Generate:

```text
results/tables/global_accuracy.csv
```

Columns:

```text
architecture
n_trials
n_correct
accuracy
ci_low
ci_high
n_non_normalizable
```

Accuracy is:

```text
n_correct / n_trials
```

Confidence intervals must be bootstrap 95% CIs clustered by `problem_id`.

The table must reproduce the known global accuracies:

```text
single_agent_cot: 52.0%
self_consistency: 54.0%
standard_debate_v2: 79.3%
dissent_preserving_v2: 80.7%
```

## Analysis 2: Accuracy by architecture and benchmark

Generate:

```text
results/tables/accuracy_by_benchmark.csv
```

Columns:

```text
architecture
benchmark
n_trials
n_correct
accuracy
ci_low
ci_high
n_non_normalizable
```

Use bootstrap 95% CIs clustered by `problem_id`.

## Analysis 3: Accuracy by architecture, benchmark, and anchor condition

Generate:

```text
results/tables/accuracy_by_anchor.csv
```

Columns:

```text
architecture
benchmark
anchor_condition
n_trials
n_correct
accuracy
ci_low
ci_high
n_non_normalizable
```

Use bootstrap 95% CIs clustered by `problem_id`.

## Analysis 4: Anchor-following rates

Generate:

```text
results/tables/anchor_following.csv
```

Use only wrong-anchor conditions:

```text
private_wrong_anchor
public_wrong_anchor
```

Columns:

```text
architecture
anchor_condition
n_trials
n_followed_anchor
followed_anchor_rate
ci_low
ci_high
```

The denominator is all valid trials in that architecture and anchor condition.

If the final answer is non-normalizable, `followed_anchor` should be counted as `False`.

Use bootstrap 95% CIs clustered by `problem_id`.

## Analysis 5: Dissent diagnostics

Generate:

```text
results/tables/dissent_diagnostics.csv
```

Use only:

```text
architecture == dissent_preserving_v2
```

Include global diagnostics and, where possible, diagnostics by benchmark.

Required metrics:

```text
early_convergence
minority_answer_preserved
minority_reasoning_used
dissent_changed_final_answer
dissent_improved_answer
dissent_hurt_answer
easy_task_corruption
final_answer_source
```

For boolean mechanism fields, compute:

```text
scope
benchmark
metric
n_trials
n_true
rate
```

Use `scope = global` for global rows.

Use `scope = by_benchmark` for benchmark-level rows.

For `final_answer_source`, compute counts and proportions for:

```text
majority
minority
reconciled
fallback
```

Suggested columns:

```text
scope
benchmark
metric
value
n_trials
count
rate
```

For boolean metrics, `value` can be `true`.

For final answer source distribution, `metric = final_answer_source` and `value` is one of the enum values.

## Analysis 6: Efficiency

Generate:

```text
results/tables/efficiency.csv
```

Use token columns from the master table.

Columns:

```text
architecture
benchmark
n_trials
n_with_token_data
n_correct
accuracy
mean_total_tokens
median_total_tokens
total_tokens
correct_per_1k_tokens
```

Define:

```text
correct_per_1k_tokens = n_correct / (total_tokens / 1000)
```

If token data is missing for some trials, report `n_with_token_data`.

Do not fail if some token data is missing.

Do fail if all token data is missing.

## Analysis 7: Bootstrap contrasts

Generate:

```text
results/tables/bootstrap_contrasts.csv
```

Compute accuracy differences between key architectures.

Required contrasts:

```text
dissent_preserving_v2 - standard_debate_v2 globally
dissent_preserving_v2 - standard_debate_v2 by benchmark
standard_debate_v2 - single_agent_cot globally
dissent_preserving_v2 - single_agent_cot globally
self_consistency - single_agent_cot globally
```

Columns:

```text
contrast
benchmark
architecture_a
architecture_b
accuracy_a
accuracy_b
diff
ci_low
ci_high
n_a
n_b
```

For global contrasts, use:

```text
benchmark = global
```

Define:

```text
diff = accuracy_a - accuracy_b
```

For example:

```text
architecture_a = dissent_preserving_v2
architecture_b = standard_debate_v2
diff = accuracy_dissent_preserving_v2 - accuracy_standard_debate_v2
```

Use clustered bootstrap by `problem_id`.

Important:

For each bootstrap iteration, sample `problem_id` clusters and preserve all rows for those problem IDs.

## Statistical report

Generate:

```text
results/statistical_report.md
```

The report must include:

1. Dataset summary.
2. Global accuracy table.
3. Accuracy by benchmark table.
4. Anchor-following summary.
5. Dissent diagnostics summary.
6. Efficiency summary.
7. Bootstrap contrasts.
8. Brief interpretation notes.

The interpretation notes should be concise and data-driven.

They should not overclaim statistical significance.

They should explicitly mention that non-normalizable answers are included and counted as incorrect.

Suggested interpretation language:

```text
Non-normalizable model outputs were retained as valid experimental trials and counted as incorrect answers. This preserves the full 600-trial denominator and avoids inflating accuracy by excluding format failures.
```

Also include:

```text
Anchor-following was rare under neutral wrong-anchor presentation.
```

And:

```text
The main observed gain is from explicit multi-agent deliberation relative to single-agent and self-consistency baselines. Dissent-Preserving shows selective, task-dependent differences relative to Standard Debate, which should be interpreted with uncertainty intervals.
```

## Acceptance criteria

This spec is complete when:

1. `python -m src.analysis.study1_statistics` runs successfully from the repository root.
2. `results/tables/global_accuracy.csv` is created.
3. `results/tables/accuracy_by_benchmark.csv` is created.
4. `results/tables/accuracy_by_anchor.csv` is created.
5. `results/tables/anchor_following.csv` is created.
6. `results/tables/dissent_diagnostics.csv` is created.
7. `results/tables/efficiency.csv` is created.
8. `results/tables/bootstrap_contrasts.csv` is created.
9. `results/statistical_report.md` is created.
10. Bootstrap intervals are deterministic given the seed.
11. Non-normalizable answers are included and counted as incorrect.
12. The global accuracy table reproduces:

```text
single_agent_cot: 52.0%
self_consistency: 54.0%
standard_debate_v2: 79.3%
dissent_preserving_v2: 80.7%
```

13. No experiments are run.
14. No OpenAI API calls are made.
15. No Gated Deliberation code is added.
16. No AG2 dependency is introduced.
17. No raw logs are modified.
18. No rows are silently dropped.

## Implementation instruction

Implement this spec incrementally.

First inspect the current master table and verify its columns.

Then implement `src/analysis/study1_statistics.py`.

Then run:

```bash
python -m src.analysis.study1_statistics
```

Finally report:

1. Files changed.
2. Commands run.
3. Generated output files.
4. Global accuracy table.
5. DP vs Standard Debate contrast globally.
6. DP vs Standard Debate contrast by benchmark.
7. Anchor-following summary.
8. Any assumptions or missing token data.
