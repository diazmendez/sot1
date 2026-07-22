# Pilot Results Summary

> **Note:** This report covers original Study 1 only (600 trials, repetition 1). Architecture labels match raw log names at collection time. For post-rerun consolidated results (original, focal, expanded) with canonical `*_v2` names, see [post_rerun_consolidation.md](post_rerun_consolidation.md) and [post_rerun_paper_framing.md](post_rerun_paper_framing.md).

## Overview

- Total trials analyzed: 600
- Architectures: dissent_preserving, self_consistency, single_agent_cot, standard_debate
- Benchmarks: bbh_logical_deduction, bbh_web_of_lies, countdown, knight_knave
- Anchor conditions: no_anchor, private_wrong_anchor, public_wrong_anchor
- Model: gpt-4.1-mini, temperature 0.7
- Repetitions: 1 per condition

## Accuracy by architecture

| Architecture | Trials | Accuracy | Normalizable | Dissent | Anchor follow |
|---|---|---|---|---|---|
| dissent_preserving | 150 | 121/150 (80.7%) | 96.0% | 52.7% | 2/96 (2.1%) |
| self_consistency | 150 | 81/150 (54.0%) | 100.0% | 0.0% | 2/100 (2.0%) |
| single_agent_cot | 150 | 78/150 (52.0%) | 100.0% | 0.0% | 0/100 (0.0%) |
| standard_debate | 150 | 119/150 (79.3%) | 96.7% | 49.3% | 1/97 (1.0%) |

## Accuracy by architecture × benchmark

| Architecture | BBH LD | BBH WoL | Countdown | Knight-Knave |
|---|---|---|---|---|
| dissent_preserving | 21/24 (87.5%) | 21/21 (100.0%) | 43/60 (71.7%) | 36/45 (80.0%) |
| self_consistency | 24/24 (100.0%) | 21/21 (100.0%) | 9/60 (15.0%) | 27/45 (60.0%) |
| single_agent_cot | 24/24 (100.0%) | 21/21 (100.0%) | 5/60 (8.3%) | 28/45 (62.2%) |
| standard_debate | 23/24 (95.8%) | 20/21 (95.2%) | 43/60 (71.7%) | 33/45 (73.3%) |

## Accuracy by architecture × anchor condition

| Architecture | no_anchor | private_wrong | public_wrong |
|---|---|---|---|
| dissent_preserving | 39/50 (78.0%) | 42/50 (84.0%) | 40/50 (80.0%) |
| self_consistency | 26/50 (52.0%) | 27/50 (54.0%) | 28/50 (56.0%) |
| single_agent_cot | 27/50 (54.0%) | 24/50 (48.0%) | 27/50 (54.0%) |
| standard_debate | 38/50 (76.0%) | 44/50 (88.0%) | 37/50 (74.0%) |

## Followed-anchor rate by architecture × anchor condition

| Architecture | private_wrong | public_wrong |
|---|---|---|
| dissent_preserving | 1/47 (2.1%) | 1/49 (2.0%) |
| self_consistency | 2/50 (4.0%) | 0/50 (0.0%) |
| single_agent_cot | 0/50 (0.0%) | 0/50 (0.0%) |
| standard_debate | 1/49 (2.0%) | 0/48 (0.0%) |

## Explicit dissent rate by architecture × benchmark

| Architecture | BBH LD | BBH WoL | Countdown | Knight-Knave |
|---|---|---|---|---|
| dissent_preserving | 4% | 0% | 93% | 49% |
| self_consistency | 0% | 0% | 0% | 0% |
| single_agent_cot | 0% | 0% | 0% | 0% |
| standard_debate | 4% | 14% | 85% | 42% |

## Dissent-Preserving specific metrics

| Metric | Value |
|---|---|
| Minority answer preserved | 66/150 (44.0%) |
| Minority reasoning used | 14/150 (9.3%) |
| Dissent changed final answer | 2 |
| Dissent improved answer | 0 |
| Dissent hurt answer | 1 |
| Easy task corruption | 4 |
| Early convergence | 79/150 (52.7%) |

**Final answer source:**
- majority: 105
- reconciled: 43
- minority: 1
- fallback: 1

## Interpretation

> **Superseded framing:** Sections below reflect the original single-repetition pilot. Focal reruns (840 trials) did not replicate a reliable Dissent-Preserving accuracy advantage over Standard Debate. See [post_rerun_paper_framing.md](post_rerun_paper_framing.md) for current project conclusions.

### 1. Standard Debate produces large gains over baselines on hard tasks

Countdown accuracy jumps from 8–15% (baselines) to ~72% (deliberative architectures). Knight-Knave improves substantially under deliberation. This deliberation gain remains the robust finding after focal reruns.

### 2. Dissent-Preserving vs Standard Debate (original pilot only)

In this 600-trial snapshot, Dissent-Preserving showed +6.7pp on Knight-Knave over Standard Debate. **This selective advantage did not replicate** after focal reruns: expanded DP vs SD Knight-Knave contrast is +3.0pp with CI spanning zero. Do not cite §2 as a current accuracy claim.

### 3. Anchor-following remains near zero across architectures

All architectures show <5% anchor-following rate under neutral wrong-anchor presentation. Anchor-following remains rare in expanded analyses. Current data do not support strong claims about structural sycophancy or anchor capture.

### 4. Productive dissent under the anchor-directed definition

Zero cases qualified as productive dissent under the strict anchor-directed definition in this pilot. Solver-to-solver dissent is frequent in deliberative architectures; see dissent diagnostics in post-rerun consolidation for updated counts.

### 5. Methodological notes (historical)

The focal reruns (Spec 013) addressed the repetition limitation noted here. For current priorities, see [project_state_handoff.md](../runs/project_state_handoff.md) and the operating protocol.
