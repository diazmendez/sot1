# Post-Rerun Paper Framing Guide (Spec 014)

Interpretation guide for paper writing. Not manuscript prose.

## Primary claim

Explicit multi-agent deliberation substantially improves hard reasoning tasks (Countdown, Knight-Knave) relative to single-agent CoT and self-consistency baselines.

**Evidence:** `docs/analysis/post_rerun_consolidation.md` — deliberation gain contrasts; `results/post_rerun/*/tables/bootstrap_contrasts.csv` (Standard Debate vs single-agent).

## Secondary claim

Standard Debate captures nearly all of the deliberation accuracy benefit.

**Evidence:** Global accuracy tables for original and expanded modes; DP vs SD contrasts are small and CIs include zero.

## Null / non-claim

Dissent-Preserving does **not** reliably outperform Standard Debate in accuracy after focal reruns.

**Evidence:** DP vs SD contrasts in all three modes; expanded global +0.3pp with CI spanning zero.

## Mechanistic role of Dissent-Preserving

Dissent-Preserving is a diagnostic protocol for minority preservation, reconciliation, and dissent dynamics — not a clearly superior accuracy architecture.

**Evidence:** `results/post_rerun/*/tables/dissent_diagnostics.csv`

## Anchor results

Anchor-following remains rare under neutral wrong-anchor presentation. Do not overclaim structural sycophancy or anchor capture.

**Evidence:** `results/post_rerun/*/tables/anchor_following.csv`

## Evidence map

| Claim | Source |
|---|---|
| Global accuracy (3 views) | `docs/analysis/post_rerun_consolidation.md` |
| DP vs SD contrasts | `results/post_rerun/*/tables/bootstrap_contrasts.csv` |
| Dissent mechanisms | `results/post_rerun/*/tables/dissent_diagnostics.csv` |
| Token efficiency (focal only) | `results/post_rerun/focal/tables/token_efficiency.csv` |
| Original-600 reference | `docs/analysis/study1_statistical_report.md` |
| Raw log integrity | `docs/analysis/focal_rerun_checksums.txt` |

## Language to avoid

- "Dissent-Preserving reliably improves accuracy over Standard Debate."
- "The project discovered structural sycophancy."
- "The project discovered anchor capture."
- "Selective, task-dependent accuracy gains for Dissent-Preserving" without noting non-significance after focal reruns.
- Reporting token efficiency for original Study 1 (tokens not recoverable).
- Including canary trials in any reported accuracy denominator.

## Suggested results narrative structure

1. Study design: 50 problems, 4 architectures, 3 anchor conditions, gpt-4.1-mini.
2. Baseline performance: single-agent and self-consistency near chance on Countdown.
3. Deliberation gain: Standard Debate and Dissent-Preserving large gains on hard tasks.
4. DP vs SD: no reliable accuracy difference after focal reruns (report CIs).
5. Mechanistic DP findings: minority preservation, reconciliation sources (diagnostic).
6. Anchor manipulation: following rates rare; interpret cautiously.
7. Focal reruns: 840 additional trials stabilize Countdown/Knight-Knave estimates.
8. Limitations: single model, neutral anchors, BBH near ceiling.
