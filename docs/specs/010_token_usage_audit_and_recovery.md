# Spec 010: Token Usage Audit and Recovery

## Goal

Determine whether token usage information exists in the raw Study 1 logs and, if available, recover it into the master trial table and downstream efficiency analysis.

This spec audits raw logs only. It must not run experiments, make model calls, modify raw logs, introduce new architectures, add AG2, or implement Gated Deliberation.

The motivation is that Spec 009 found token data missing from `results/master_trials.csv`, which prevents reporting token efficiency metrics. This spec determines whether token usage is genuinely absent from the raw logs or simply not extracted by the Spec 008 master table builder.

## Scientific framing

The current paper framing is:

> Multi-agent deliberation substantially improves hard reasoning tasks, while structured dissent preservation provides selective, task-dependent gains rather than uniform improvement. Anchor capture remains rare under neutral anchor presentation.

Token usage is useful for reporting cost and efficiency, but it must only be reported if it is recoverable from logged data.

If token usage is not available in the raw logs, the paper should state that token-level efficiency could not be reconstructed for Study 1.

## Scope

This spec implements:

1. Audit of raw Study 1 logs for token usage fields.
2. Detection of common token usage field names.
3. Coverage report by architecture, benchmark, and anchor condition.
4. Recovery of token usage into the master table if available.
5. Regeneration of Study 1 statistics if token usage is recovered.
6. Documentation of whether token efficiency can be reported.

This spec does not implement:

1. New experiments.
2. New model calls.
3. New benchmarks.
4. New architectures.
5. Gated Deliberation.
6. AG2.
7. Stronger anchor manipulations.
8. Changes to correctness logic.
9. Changes to deterministic normalizers.
10. Manual patching of raw logs.
11. Fabrication or estimation of missing token counts.

## Required inputs

Use the existing Study 1 raw logs discovered by Spec 008.

Also use:

```text
results/master_trials.csv
```

The script must fail loudly if the master table is missing.

## Required outputs

Create:

```text
results/token_usage_audit.md
results/token_usage_audit.json
```

If token data is recoverable, also regenerate:

```text
results/master_trials.csv
results/master_trials.parquet
results/tables/efficiency.csv
results/statistical_report.md
```

## Required script

Add a new script:

```text
src/analysis/token_usage_audit.py
```

It must run from the repository root as:

```bash
python -m src.analysis.token_usage_audit
```

Optional arguments:

```bash
--master-table results/master_trials.csv
--out-dir results
--data-dir data
--runs-dir docs/runs
```

Default values:

```text
master_table = results/master_trials.csv
out_dir = results
data_dir = data
runs_dir = docs/runs
```

## Token field search

Inspect all raw JSONL logs used by Spec 008.

Search recursively for token usage fields using common names and nested paths.

Check at least the following possible fields:

```text
usage
token_usage
total_tokens
input_tokens
output_tokens
prompt_tokens
completion_tokens
response.usage
raw_response.usage
openai_response.usage
api_response.usage
metadata.usage
metadata.token_usage
result.usage
result.token_usage
```

If nested objects exist, inspect them recursively.

## Token mapping

If OpenAI-style usage fields are found, map them as:

```text
prompt_tokens -> total_input_tokens
completion_tokens -> total_output_tokens
total_tokens -> total_tokens
```

If newer OpenAI-style fields are found, map them as:

```text
input_tokens -> total_input_tokens
output_tokens -> total_output_tokens
total_tokens -> total_tokens
```

If both styles exist, prefer the explicitly logged final response usage associated with the trial output.

Do not sum unrelated token usage fields unless the log clearly contains multiple model calls belonging to the same trial and the repository already has a reliable convention for aggregating them.

If a multi-agent trial contains usage per role or per round, aggregate only if each model call has clear usage fields and the call belongs to the trial.

## Coverage report

Generate:

```text
results/token_usage_audit.md
```

The Markdown report must include:

1. Total raw log files inspected.
2. Total raw trial records inspected.
3. Whether any token usage fields were found.
4. List of token field paths found.
5. Number of trials with token data.
6. Token coverage by architecture.
7. Token coverage by benchmark.
8. Token coverage by anchor condition.
9. Token coverage by architecture and benchmark.
10. Whether token data can be recovered deterministically.
11. Whether `results/master_trials.csv` was updated.
12. Whether `results/tables/efficiency.csv` was regenerated.
13. Any limitations or ambiguous token fields.

Generate:

```text
results/token_usage_audit.json
```

The JSON report must include:

```text
total_log_files_inspected
total_trial_records_inspected
token_fields_found
token_data_exists
recoverable
trials_with_token_data
coverage_by_architecture
coverage_by_benchmark
coverage_by_anchor_condition
coverage_by_architecture_and_benchmark
updated_master_table
regenerated_statistics
limitations
created_at
```

## Recovery behavior

If token usage exists and can be matched deterministically to master table rows, update the Spec 008 master table builder so future runs populate:

```text
total_input_tokens
total_output_tokens
total_tokens
```

Do not update `results/master_trials.csv` by manually editing it.

Instead, modify the extraction logic in:

```text
src/analysis/build_master_trials.py
```

or a small helper module if cleaner.

Then rerun:

```bash
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

## Matching requirements

Token data must only be recovered if each raw token record can be matched deterministically to a trial using stable identifiers such as:

```text
trial_id
run_id
problem_id
architecture
benchmark
anchor_condition
repetition
log_path
```

If matching is ambiguous, do not recover the token data for that trial.

Report the ambiguity in `results/token_usage_audit.md`.

## If token data does not exist

If token usage is absent from raw logs:

1. Do not fabricate token counts.
2. Leave token fields null in the master table.
3. Keep `results/tables/efficiency.csv` without token metrics.
4. Clearly state that token-level efficiency cannot be reported for Study 1.
5. Recommend logging token usage in future reruns.

## If token data partially exists

If token usage exists for only some trials:

1. Recover it only for deterministically matched trials.
2. Leave missing token fields null.
3. Report coverage clearly.
4. Regenerate efficiency metrics only for available token data.
5. Include `n_with_token_data` in the efficiency table.
6. Do not imply full token coverage.

## Validation requirements

After recovery or audit, run:

```bash
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

The following known accuracies must remain unchanged:

```text
single_agent_cot: 52.0%
self_consistency: 54.0%
standard_debate_v2: 79.3%
dissent_preserving_v2: 80.7%
```

The master table must still contain exactly:

```text
600 rows
```

The known non-normalizable answer count must remain:

```text
11
```

Unless a prior bug is discovered and explicitly documented.

## Acceptance criteria

This spec is complete when:

1. `python -m src.analysis.token_usage_audit` runs successfully.
2. `results/token_usage_audit.md` is created.
3. `results/token_usage_audit.json` is created.
4. The report states whether token usage exists in raw logs.
5. The report states whether token usage can be recovered deterministically.
6. If token usage exists, the master table builder is updated to extract it.
7. If token usage exists, `results/master_trials.csv` and `results/master_trials.parquet` are regenerated through the pipeline.
8. If token usage exists, `results/tables/efficiency.csv` contains valid token metrics.
9. If token usage does not exist, the report states that token efficiency cannot be reported for Study 1.
10. No raw logs are modified.
11. No experiments are run.
12. No OpenAI API calls are made.
13. No Gated Deliberation code is added.
14. No AG2 dependency is introduced.
15. Global accuracies remain unchanged.
16. Master trial count remains 600.
17. Non-normalizable answers remain included and counted as incorrect.

## Implementation instruction

Implement this spec incrementally.

First inspect the existing raw log structure and master table schema.

Then implement:

```text
src/analysis/token_usage_audit.py
```

Then run:

```bash
python -m src.analysis.token_usage_audit
```

If token usage is recoverable, update the master table builder and rerun:

```bash
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

Finally report:

1. Files changed.
2. Commands run.
3. Whether token data was found.
4. Token field paths found.
5. Number of trials with token data.
6. Coverage by architecture.
7. Whether the master table was updated.
8. Whether efficiency metrics are now available.
9. Whether known accuracies remained unchanged.
10. Any assumptions or limitations.
