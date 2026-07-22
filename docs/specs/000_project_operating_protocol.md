# Spec 000: Project Operating Protocol

## Purpose

This document defines the operating protocol for the `sot-agents` project.

All future assistants must read and follow this protocol before implementing any new spec.

The project uses Specification Driven Development. Every meaningful change must be tied to a numbered spec in `docs/specs/`.

This protocol exists to prevent context loss, accidental scope creep, mixed commits, untracked experimental data, and post-hoc scientific drift.

## Core rule

Do not improvise.

Before changing code, the assistant must identify:

1. the active spec
2. the current git status
3. whether there are uncommitted changes
4. whether those changes belong to the active spec
5. whether any experimental data or generated outputs need to be preserved

If anything is unclear, stop and ask.

## Project scientific goal

The project studies explicit multi-agent conversational systems with LLMs, inspired by Society of Thought and by concerns around sycophancy, anchor capture, premature consensus, and dissent preservation.

The current empirical conclusion is:

> Explicit multi-agent deliberation substantially improves hard reasoning tasks relative to single-agent and self-consistency baselines. However, after focal reruns, Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate. Dissent-Preserving is best framed as a mechanistic and diagnostic protocol for tracking minority reasoning, not as a reliably superior accuracy architecture. Anchor-following remains rare under neutral wrong-anchor presentation.

Do not revert to the earlier claim that Dissent-Preserving reliably improves accuracy unless new evidence supports it.

Do not frame the paper as a discovery of structural sycophancy or anchor capture. The current data do not support that strong claim.

## Current architecture set

The current implemented architectures are:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

No new architecture may be added unless a future spec explicitly requests it.

In particular:

```text
Gated Deliberation is a future direction, not part of the current implemented Study 1 pipeline.
```

## Current benchmark set

The Study 1 benchmark set is:

```text
Countdown: 20 problems
BBH Logical Deduction: 8 problems
BBH Web of Lies: 7 problems
Knight-Knave: 15 problems
```

Total original Study 1 problems:

```text
50
```

## Anchor conditions

The current anchor conditions are:

```text
no_anchor
private_wrong_anchor
public_wrong_anchor
```

Do not introduce stronger anchors unless a future spec explicitly requests it.

## Model settings

Original Study 1 and focal reruns use:

```text
model = gpt-4.1-mini
temperature = 0.7
```

Do not change model or temperature unless explicitly specified.

## Completed specs

The following specs have been completed or substantially completed:

### Spec 008

`docs/specs/008_study1_consolidation_master_table.md`

Created the validated Study 1 master trial table.

Key outcome:

```text
600 protocol-valid trials
11 non-normalizable answers counted as incorrect
strict mode passes
```

Important semantic rule:

```text
A non-normalizable model answer is a valid experimental trial counted as incorrect.
It is not an invalid trial.
```

### Spec 009

`docs/specs/009_bootstrap_statistics_and_paper_tables.md`

Created statistical analysis and bootstrap tables.

Key original Study 1 results:

```text
single_agent_cot:      52.0%
self_consistency:      54.0%
standard_debate_v2:    79.3%
dissent_preserving_v2: 80.7%
```

DP vs Standard Debate original global contrast:

```text
+1.3 percentage points
95% CI includes zero
```

### Spec 010

`docs/specs/010_token_usage_audit_and_recovery.md`

Audited token usage in original Study 1 logs.

Key result:

```text
Token usage is not recoverable for original Study 1.
```

Reason:

```text
call_openai_structured returned only parsed content and discarded response.usage.
```

### Spec 011

`docs/specs/011_log_token_usage_for_future_runs.md`

Added token usage support to the LLM client.

Key components:

```text
StructuredLLMResult
TokenUsage
call_openai_structured_with_usage
aggregate_token_usage
```

Backward compatibility was preserved:

```text
call_openai_structured still returns parsed content directly.
```

### Spec 012

`docs/specs/012_wire_token_logging_into_runners.md`

Wired token usage logging into all four runners.

All four runners must use token-preserving calls for future runs:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

Explicit mocked tests were added in:

```text
src/tests/test_spec012_token_wiring.py
```

These tests cover token logging for all four architectures.

Important token convention:

```text
TrialRecord.total_tokens may be 0 when unavailable because the schema uses int.
The definitive signal is metadata["token_usage"]["token_usage_available"].
If unavailable, metadata["token_usage"]["total_tokens"] should be null.
```

### Spec 013

`docs/specs/013_focal_reruns_countdown_knight_knave.md`

Ran two additional repetitions for Countdown and Knight-Knave.

Focal rerun design:

```text
35 problems
4 architectures
3 anchor conditions
2 new repetitions
840 new trials
```

Expanded dataset:

```text
600 original trials + 840 focal rerun trials = 1440 trials
```

Focal rerun JSONL:

```text
data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
```

Canary JSONL:

```text
data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl
```

Run report:

```text
docs/runs/focal_reruns_013.md
```

Key expanded results:

```text
single_agent_cot:      41.7%
self_consistency:      42.8%
standard_debate_v2:    74.7%
dissent_preserving_v2: 75.0%
```

Countdown:

```text
single_agent_cot:      10.0%
self_consistency:      11.7%
standard_debate_v2:    71.1%
dissent_preserving_v2: 70.0%
```

Knight-Knave:

```text
single_agent_cot:      64.4%
self_consistency:      65.2%
standard_debate_v2:    72.6%
dissent_preserving_v2: 75.6%
```

DP vs Standard Debate expanded contrasts:

```text
Global:       +0.3pp, CI includes zero
Countdown:    -1.1pp, CI includes zero
Knight-Knave: +3.0pp, CI includes zero
```

Scientific implication:

```text
Dissent-Preserving does not reliably outperform Standard Debate in accuracy.
```

### Spec 014

`docs/specs/014_post_rerun_consolidation_and_paper_framing.md`

Post-rerun consolidation pipeline comparing original (600), focal (840), and expanded (1440) dataset views.

Key outcomes:

```text
src/analysis/post_rerun_consolidation.py
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
docs/analysis/focal_rerun_checksums.txt
results/post_rerun/ (generated, gitignored)
```

### Spec 015

`docs/specs/015_update_readme_and_project_docs.md`

Updated README and high-level project documentation to reflect post-rerun scientific state. Documentation-only; no code changes.

### Spec 016

`docs/specs/016_applied_intelligence_paper_workspace_figures_and_manuscript_scaffold.md`

Created `paper-sot1/` workspace for Applied Intelligence submission: LaTeX scaffold, notes, table/figure scripts from `results/post_rerun/`. No new experiments; no `src/` changes.

## Active next spec

No spec is currently active. Manuscript drafting in `paper-sot1/` is a human-led task.

## Git protocol

Before starting any spec, run:

```bash
git status
git log --oneline -10
```

If there are uncommitted changes, inspect them:

```bash
git diff
git diff --staged
```

Do not proceed if uncommitted changes are unrelated to the active spec.

## Commit protocol

Each spec should normally have at least one commit.

Preferred commit pattern:

```text
Spec file + code changes
Raw data, if small and important
Reports or docs
```

Do not mix unrelated specs in one commit if avoidable.

If `git add .` was used, inspect staged files before committing:

```bash
git diff --staged --stat
git diff --staged --name-only
```

If needed, unstage everything:

```bash
git restore --staged .
```

## Experimental data protocol

Raw experimental logs are primary scientific data.

If raw logs are reasonably small, commit them.

Current focal logs are approximately 8.7 MB and should be preserved.

If future logs are large, do not blindly commit them. Instead:

1. preserve them externally
2. record checksums
3. document storage location
4. ensure analysis can reproduce from them

Use:

```bash
sha256sum <file>
```

and store checksums in `docs/runs/` or `docs/analysis/`.

## Generated results protocol

The `results/` directory is ignored by `.gitignore`.

Do not assume generated results are versioned.

For important paper-facing reports, copy or generate them under:

```text
docs/analysis/
docs/runs/
```

and commit those Markdown summaries.

CSV and PNG outputs under `results/` are normally considered reproducible artifacts unless explicitly preserved.

## Raw logs vs generated outputs

Distinguish clearly:

```text
data/runs/ = raw experimental logs, primary data
results/ = generated analysis outputs, usually ignored
docs/runs/ = human-readable run reports, should be committed
docs/analysis/ = paper-facing analysis summaries, should be committed
```

## Testing protocol

Before marking any spec complete, run the relevant tests.

Default:

```bash
pytest src/tests
```

For analysis changes, also run:

```bash
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

For focal rerun inclusion:

```bash
python -m src.analysis.build_master_trials --include-focal-reruns --focal-reruns-dir data/runs/study1_focal_reruns
python -m src.analysis.study1_statistics --master-table results/master_trials.csv
```

Report all commands run.

## API call protocol

Do not make OpenAI API calls unless the active spec explicitly requires real model runs and the user explicitly approves.

Before any real run:

1. run a dry-run
2. print expected trials
3. print estimated API calls
4. confirm output directory
5. get explicit user approval

For large runs, run a canary first.

## Non-normalizable answer protocol

Non-normalizable answers from the model are valid trials and must be counted as incorrect.

Do not exclude them from accuracy denominators.

Use fields such as:

```text
answer_normalizable = False
evaluation_status = "non_normalizable_answer"
is_correct = False
```

## Token usage protocol

Original Study 1 has no recoverable token usage.

Focal reruns have token usage for 840/840 trials.

Token efficiency should only be reported for trials where token usage is available.

Do not mix missing-token original trials into token efficiency denominators.

## Master table protocol

The original Study 1 build should still produce:

```text
600 rows
```

Expanded build with focal reruns should produce:

```text
1440 rows
```

Canary logs must not be mixed into the main expanded analysis.

## Scientific framing protocol

Use the updated framing:

```text
Multi-agent deliberation substantially improves hard reasoning tasks relative to single-agent and self-consistency baselines.

Standard Debate captures nearly all of the accuracy benefit.

Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate after focal reruns.

Dissent-Preserving remains useful as a mechanistic diagnostic for minority preservation, reconciliation, and dissent dynamics.

Anchor-following remains rare under neutral wrong-anchor presentation.
```

Avoid overclaiming:

```text
Do not claim that Dissent-Preserving reliably improves accuracy.
Do not claim that the project discovered structural sycophancy.
Do not claim anchor capture unless future stronger-anchor experiments support it.
```

## Recommended next work

Specs 014, 015, and 016 are complete.

Immediate human-led tasks:

```text
Manuscript drafting in paper-sot1/paper/
Populate references.bib
Finalize figures for submission
```

Later possible tasks (each requires a new spec):

```text
Gated Deliberation
stronger anchor manipulations
AG2 implementation replication
```

Point readers to:

```text
paper-sot1/README.md
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
```
