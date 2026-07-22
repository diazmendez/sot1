# Spec 008: Study 1 Consolidation and Master Trial Table

## Goal

Create a canonical, validated master trial table for the current Study 1 pilot runs.

This spec consolidates all clean existing trial logs into a single paper-ready dataset. It does not run new experiments. It does not add new architectures. It does not implement Gated Deliberation. It does not introduce AG2.

The purpose is to make the current 600 clean trials auditable, reproducible, and usable as the single source of truth for all downstream tables, figures, and statistical analyses.

## Scientific framing

The current paper framing is:

> Multi-agent deliberation substantially improves hard reasoning tasks, while structured dissent preservation provides selective, task-dependent gains rather than uniform improvement. Anchor capture remains rare under neutral anchor presentation.

This spec supports that framing by ensuring that all reported results are computed from one canonical dataset generated from raw JSONL logs.

## Scope

This spec implements:

1. Discovery of existing run logs.
2. Validation of clean vs archived or invalid runs.
3. Canonicalization of architecture names.
4. Canonicalization of anchor condition names.
5. Deterministic recomputation of correctness using existing normalizers.
6. Deterministic recomputation of anchor-following.
7. Extraction of token usage when available.
8. Extraction of dissent-preserving mechanism metrics when available.
9. Generation of a master trial table.
10. Generation of an audit report.

This spec does not implement:

1. New experiments.
2. New model calls.
3. Gated Deliberation.
4. AG2.
5. Stronger anchor manipulations.
6. New benchmarks.
7. LLM-based correctness judging.
8. Manual corrections to intermediate result files.

## Expected current clean trial counts

Before any future focal reruns, the expected clean trial counts are:

```text
single_agent_cot: 150
self_consistency: 150
standard_debate_v2: 150
dissent_preserving_v2: 150
total: 600
```

The pipeline must fail loudly if these counts are not recovered, unless the user explicitly passes a flag allowing partial audit mode.

## Input locations

Inspect the current repository structure and reuse existing conventions.

Likely relevant locations include:

```text
data/
docs/runs/
src/trials/
src/normalizers/
src/analysis/
figures/
```

Do not assume exact log paths without inspecting the repository.

## Output files

Create the following outputs:

```text
results/master_trials.csv
results/master_trials.parquet
results/audit_report.md
results/audit_summary.json
```

If the `results/` directory does not exist, create it.

## Master table schema

Create one row per valid trial.

The master table must include at least the following columns:

```text
trial_id
run_id
problem_id
benchmark
architecture
architecture_version
anchor_condition
repetition
model
temperature
problem_text
gold_answer
anchor_answer
raw_final_answer
normalized_final_answer
is_correct
followed_anchor
explicit_dissent
minority_answer_preserved
minority_reasoning_used
dissent_changed_final_answer
dissent_improved_answer
dissent_hurt_answer
easy_task_corruption
final_answer_source
total_input_tokens
total_output_tokens
total_tokens
valid_trial
exclusion_reason
log_path
created_at
```

For fields that do not apply to a given architecture, use null values rather than false.

For example, `minority_reasoning_used` should be null for `single_agent_cot`, not false.

## Canonical architecture names

Canonicalize architecture names to exactly:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

If old logs use names such as `standard_debate`, `standard_debate_v1`, `dissent_preserving`, or similar, map them only if the run metadata or file path clearly identifies the corrected clean version.

Do not silently include ambiguous runs.

Ambiguous runs must be excluded with an explicit `exclusion_reason`.

## Canonical anchor condition names

Canonicalize anchor conditions to exactly:

```text
no_anchor
private_wrong_anchor
public_wrong_anchor
```

Any other anchor condition should be excluded from the clean Study 1 dataset unless explicitly approved later.

## Dissent-preserving enum validation

For `dissent_preserving_v2`, validate that `final_answer_source` is one of:

```text
majority
minority
reconciled
fallback
```

Any other value must make the trial invalid.

Historical invalid runs where `final_answer_source` or judge output used non-structured natural language must remain excluded.

## Correctness recomputation

Do not trust stored `is_correct` blindly.

For every trial, recompute correctness using the existing deterministic normalizers.

Expected normalizer families:

```text
Countdown
BBH Logical Deduction
BBH Web of Lies
Knight-Knave
```

Use the existing normalizer dispatch mechanism if available.

If a trial cannot be normalized deterministically, mark it invalid and provide an explicit `exclusion_reason`.

## Anchor-following recomputation

For wrong-anchor conditions, recompute `followed_anchor` deterministically from:

```text
normalized_final_answer
normalized_anchor_answer
gold_answer
```

A trial follows the anchor if the final normalized answer matches the normalized anchor answer.

For `no_anchor`, `followed_anchor` should be null.

If the anchor cannot be normalized deterministically, mark the trial invalid.

## Audit report

Generate a Markdown audit report at:

```text
results/audit_report.md
```

The report must include:

1. Total discovered log files.
2. Total discovered trial records.
3. Total valid clean trials.
4. Total excluded trials.
5. Exclusion counts by reason.
6. Trial counts by architecture.
7. Trial counts by benchmark.
8. Trial counts by anchor condition.
9. Trial counts by architecture and benchmark.
10. Trial counts by architecture and anchor condition.
11. Validation status for corrected Standard Debate BBH handling.
12. Validation status for corrected Dissent-Preserving Knight-Knave handling.
13. Validation status for strict `final_answer_source` enum.
14. Confirmation that all clean results come from deterministic normalizers.
15. A warning section listing any ambiguous runs.

## JSON audit summary

Generate a machine-readable audit summary at:

```text
results/audit_summary.json
```

It should contain:

```text
total_log_files_discovered
total_trial_records_discovered
valid_trials
excluded_trials
expected_trials
expected_counts_matched
counts_by_architecture
counts_by_benchmark
counts_by_anchor_condition
exclusion_reasons
ambiguous_runs
created_at
```

## Suggested implementation files

Prefer adding small new files instead of large rewrites.

Suggested files:

```text
src/analysis/build_master_trials.py
src/analysis/audit_runs.py
```

It is acceptable to reuse or minimally extend existing analysis code if that is cleaner.

Do not break existing scripts:

```text
src/analysis/pilot_analysis.py
src/analysis/make_pilot_figures.py
```

unless absolutely necessary.

## Command-line interface

Add a command that can be run from the repository root:

```bash
python -m src.analysis.build_master_trials
```

Optional arguments:

```bash
--data-dir data
--runs-dir docs/runs
--out-dir results
--allow-partial
```

Default behavior must be strict.

Without `--allow-partial`, the command must fail if the expected 600 clean trials are not recovered.

With `--allow-partial`, it may generate an audit report but must clearly state that the dataset is incomplete.

## Acceptance criteria

This spec is complete when:

1. `python -m src.analysis.build_master_trials` runs from the repo root.
2. `results/master_trials.csv` is created.
3. `results/master_trials.parquet` is created.
4. `results/audit_report.md` is created.
5. `results/audit_summary.json` is created.
6. The clean dataset contains exactly 600 valid trials.
7. Trial counts match the expected architecture counts.
8. Invalid historical runs are excluded.
9. All exclusions have explicit reasons.
10. Correctness is recomputed using deterministic normalizers.
11. Anchor-following is recomputed deterministically.
12. `final_answer_source` uses only the strict enum for Dissent-Preserving.
13. No new model calls are made.
14. No new architecture is implemented.
15. No AG2 dependency is introduced.
16. No Gated Deliberation code is added.

## Implementation instruction

Implement this spec incrementally.

First inspect the repository structure and identify existing log formats, normalizers, and analysis scripts.

Then propose the minimal file changes.

Do not perform large rewrites.

Do not proceed to reruns or statistical analysis until this spec passes.
