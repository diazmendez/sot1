# Spec 013: Focal Reruns for Countdown and Knight-Knave

## Goal

Run two additional repetitions for the discriminative Study 1 benchmarks:

```text
Countdown
Knight-Knave
```

The purpose is to test whether the observed differences between `standard_debate_v2` and `dissent_preserving_v2`, especially the selective Knight-Knave advantage, are stable across repetitions.

This spec performs focal reruns only. It does not add new architectures, does not change prompts, does not change anchors, does not change normalizers, does not implement Gated Deliberation, and does not introduce AG2.

## Scientific motivation

The current 600-trial Study 1 results show:

```text
single_agent_cot:      52.0%
self_consistency:      54.0%
standard_debate_v2:    79.3%
dissent_preserving_v2: 80.7%
```

The main global contrast between `dissent_preserving_v2` and `standard_debate_v2` is small:

```text
+1.3 percentage points globally
```

but there is a selective benchmark-level difference:

```text
Knight-Knave: +6.7 percentage points for dissent_preserving_v2 over standard_debate_v2
```

with a bootstrap interval whose lower bound touches zero.

Countdown and Knight-Knave are the most discriminative benchmarks:

1. Countdown shows the strongest deliberation gain relative to baselines.
2. Knight-Knave shows the clearest selective advantage for Dissent-Preserving.
3. BBH Logical Deduction and BBH Web of Lies are near ceiling and are not rerun in this spec.

## Scope

This spec implements:

1. Two additional repetitions for Countdown and Knight-Knave.
2. The same four architectures used in Study 1.
3. The same three anchor conditions used in Study 1.
4. Use of the same model and temperature.
5. Logging of token usage using Spec 012.
6. Validation of new trial logs.
7. Integration of new reruns into the master table.
8. Regeneration of statistical tables and report.

This spec does not implement:

1. New architectures.
2. Gated Deliberation.
3. AG2.
4. Stronger anchors.
5. New benchmarks.
6. Prompt changes.
7. Normalizer changes.
8. LLM-based correctness judging.
9. Reruns for BBH Logical Deduction.
10. Reruns for BBH Web of Lies.

## Experimental design

Run repetitions:

```text
repetition = 2
repetition = 3
```

for benchmarks:

```text
countdown
knight_knave
```

for architectures:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

for anchor conditions:

```text
no_anchor
private_wrong_anchor
public_wrong_anchor
```

Use:

```text
model = gpt-4.1-mini
temperature = 0.7
```

Do not change the problem set.

Use the same problem IDs from the original Study 1 dataset.

## Expected number of new trials

From the original design:

```text
Countdown: 20 problems
Knight-Knave: 15 problems
Total focal problems: 35
Anchor conditions: 3
Architectures: 4
New repetitions: 2
```

Expected new trials:

```text
35 * 3 * 4 * 2 = 840
```

Expected total master table rows after this spec:

```text
600 + 840 = 1440
```

Breakdown of new trials by architecture:

```text
single_agent_cot:      210
self_consistency:      210
standard_debate_v2:    210
dissent_preserving_v2: 210
```

Breakdown of new trials by benchmark:

```text
countdown:     480
knight_knave:  360
```

## Token logging requirement

Because Spec 012 is complete, all new trials must include token metadata.

Each new trial must include:

```text
metadata["token_usage"]["token_usage_available"]
metadata["token_usage"]["total_input_tokens"]
metadata["token_usage"]["total_output_tokens"]
metadata["token_usage"]["total_tokens"]
TrialRecord.total_tokens
```

For new runs, `token_usage_available` should normally be true unless the OpenAI SDK does not return usage for a call.

The audit report must include token coverage for the new reruns.

## Output locations

Create a dedicated run output directory for focal reruns.

Suggested location:

```text
data/runs/study1_focal_reruns/
```

or use the repository's existing run directory convention if different.

Do not overwrite historical Study 1 logs.

Each new run must include enough metadata to identify:

```text
architecture
benchmark
anchor_condition
repetition
model
temperature
created_at
spec_id = "013_focal_reruns_countdown_knight_knave"
```

## Preflight checks

Before running any model calls:

1. Verify that the working tree is clean or contains only the active spec.
2. Verify that `OPENAI_API_KEY` is available.
3. Verify that Spec 012 token logging is active in all four runners.
4. Verify that the original Study 1 problem IDs for Countdown and Knight-Knave can be loaded.
5. Verify that anchors for the selected problems and conditions exist or can be deterministically regenerated using the existing anchor pipeline.
6. Run tests:

```bash
pytest src/tests
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

7. Print a dry-run plan with expected counts before making API calls.

Do not start model calls until the dry-run plan is printed.

## Required dry-run command

Add or reuse a command that supports dry-run mode.

Suggested command:

```bash
python -m src.experiments.run_focal_reruns --dry-run
```

The dry run must print:

```text
architectures
benchmarks
anchor conditions
repetitions
model
temperature
expected trial count
output directory
estimated API calls if available
```

## Required run command

Add or reuse a command such as:

```bash
python -m src.experiments.run_focal_reruns
```

If the repository uses a different runner entry point, use the existing convention.

The command must support:

```bash
--repetitions 2 3
--benchmarks countdown knight_knave
--architectures single_agent_cot self_consistency standard_debate_v2 dissent_preserving_v2
--anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor
--model gpt-4.1-mini
--temperature 0.7
--out-dir data/runs/study1_focal_reruns
```

## Safety requirements

The run command must:

1. Never overwrite existing run logs.
2. Append to a new timestamped JSONL file or create one JSONL per run group.
3. Fail loudly on malformed trial records.
4. Save partial progress safely if interrupted.
5. Include enough metadata for audit and master table integration.
6. Use deterministic normalizers after each trial if the repository already supports it.
7. Log non-normalizable answers as valid wrong answers, not invalid trials.
8. Preserve raw model outputs.

## Validation after reruns

After the reruns complete, run:

```bash
python -m src.analysis.build_master_trials --include-focal-reruns
python -m src.analysis.study1_statistics --master-table results/master_trials.csv
```

If `build_master_trials` does not yet support focal reruns, update it minimally so it can include the new run directory.

Do not break the ability to reproduce the original 600-trial Study 1 dataset.

Recommended behavior:

```bash
python -m src.analysis.build_master_trials
```

should still build the original Study 1 dataset unless an inclusion flag is given.

```bash
python -m src.analysis.build_master_trials --include-focal-reruns
```

should build the expanded dataset.

## Expanded dataset validation

The expanded master table must include:

```text
1440 rows
```

unless some trial attempts fail due to API/runtime errors.

If there are failed attempts, the audit report must distinguish:

```text
completed protocol-valid trials
failed runtime attempts
non-normalizable answer failures
excluded protocol-invalid trials
```

## Required updated statistical outputs

After reruns, regenerate:

```text
results/master_trials.csv
results/master_trials.parquet
results/audit_report.md
results/audit_summary.json
results/tables/global_accuracy.csv
results/tables/accuracy_by_benchmark.csv
results/tables/accuracy_by_anchor.csv
results/tables/anchor_following.csv
results/tables/dissent_diagnostics.csv
results/tables/efficiency.csv
results/tables/bootstrap_contrasts.csv
results/statistical_report.md
```

The statistical report must clearly state whether it is based on:

```text
original Study 1 only
```

or:

```text
Study 1 + focal reruns
```

## Key post-rerun contrasts

The main post-rerun contrasts are:

```text
dissent_preserving_v2 - standard_debate_v2
```

for:

```text
Countdown
Knight-Knave
```

Report:

```text
accuracy difference
95% clustered bootstrap CI
number of trials per architecture
token usage coverage
mean total tokens
correct per 1K tokens
```

## Acceptance criteria

This spec is complete when:

1. Dry-run mode prints the expected 840 new trials.
2. The real run completes or any failures are clearly logged.
3. No historical logs are overwritten.
4. New trials include repetition values 2 and 3.
5. New trials include token usage metadata.
6. New trials use model `gpt-4.1-mini`.
7. New trials use temperature `0.7`.
8. New trials use only Countdown and Knight-Knave.
9. New trials use only the original Study 1 problem IDs.
10. New trials use only the original three anchor conditions.
11. Expanded master table contains 1440 rows if all trials complete.
12. Original Study 1 build mode still produces 600 rows.
13. Expanded build mode includes focal reruns.
14. Statistical tables are regenerated from the expanded master table.
15. DP vs Standard Debate contrasts are reported for Countdown and Knight-Knave.
16. Token efficiency metrics are available for new reruns if token usage is returned.
17. No Gated Deliberation code is added.
18. No AG2 dependency is introduced.
19. No prompts, normalizers, or benchmark definitions are changed.

## Implementation instruction

Implement incrementally.

First implement and run dry-run mode only.

Do not start real model calls until the dry-run output is reviewed.

After dry-run review, run the actual focal reruns only if explicitly approved.

Use existing runners and existing problem/anchor loading logic.

Do not change the scientific protocol.
