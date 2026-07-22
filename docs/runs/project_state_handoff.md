# Project State Handoff: sot-agents

## Current state

The project has completed the original Study 1 pipeline and focal reruns.

The current clean empirical state is:

```text
Original Study 1: 600 trials
Focal reruns: 840 trials
Expanded dataset: 1440 trials
```

The focal reruns were completed successfully:

```text
Completed trials: 840/840
Failed attempts: 0
Token usage available: 840/840
```

Raw focal rerun log:

```text
data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
```

Canary log:

```text
data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl
```

Focal rerun report:

```text
docs/runs/focal_reruns_013.md
```

Post-rerun consolidation (Spec 014):

```text
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
docs/analysis/focal_rerun_checksums.txt
```

## Key results

Original Study 1 global accuracies:

```text
single_agent_cot:      52.0%
self_consistency:      54.0%
standard_debate_v2:    79.3%
dissent_preserving_v2: 80.7%
```

Expanded global accuracies after focal reruns:

```text
single_agent_cot:      41.7%
self_consistency:      42.8%
standard_debate_v2:    74.7%
dissent_preserving_v2: 75.0%
```

Countdown after focal reruns:

```text
single_agent_cot:      10.0%
self_consistency:      11.7%
standard_debate_v2:    71.1%
dissent_preserving_v2: 70.0%
```

Knight-Knave after focal reruns:

```text
single_agent_cot:      64.4%
self_consistency:      65.2%
standard_debate_v2:    72.6%
dissent_preserving_v2: 75.6%
```

DP vs Standard Debate after focal reruns:

```text
Global:       +0.3pp, CI includes zero
Countdown:    -1.1pp, CI includes zero
Knight-Knave: +3.0pp, CI includes zero
```

## Scientific interpretation

The project should now be framed as follows:

> Explicit multi-agent deliberation substantially improves hard reasoning tasks relative to single-agent and self-consistency baselines. However, after focal reruns, Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate. Its value is best understood as mechanistic and diagnostic rather than as a clearly superior accuracy architecture. Anchor-following remains rare under neutral wrong-anchor presentation.

## Important warnings

Do not claim:

```text
Dissent-Preserving reliably improves accuracy over Standard Debate.
```

Do not claim:

```text
The project discovered structural sycophancy or anchor capture.
```

Do not mix canary logs into the main expanded analysis.

Do not report token efficiency for original Study 1, because token usage is not recoverable.

Do report token efficiency for focal reruns, because token usage is available for 840/840 focal trials.

## Completed specs (recent)

```text
Spec 014: Post-rerun consolidation and paper framing — complete
Spec 015: Update README and project docs — complete
Spec 016: Applied Intelligence paper workspace — complete
```

Paper workspace:

```text
paper-sot1/
```

## Next recommended task

Human-led manuscript drafting in `paper-sot1/paper/` using outlines and generated tables/figures.

Later work (separate specs): Gated Deliberation, stronger anchors, AG2 replication.

## Before continuing

A new assistant should first run:

```bash
git status
git log --oneline -10
```

Then inspect:

```bash
docs/specs/000_project_operating_protocol.md
docs/runs/project_state_handoff.md
docs/runs/focal_reruns_013.md
```

Before implementing any new work.
