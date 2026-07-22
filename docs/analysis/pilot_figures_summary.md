# Paper-Ready Tables

> **Note:** Tables below cover original Study 1 only (600 trials, repetition 1). For post-rerun consolidated results, see [post_rerun_consolidation.md](post_rerun_consolidation.md) and [post_rerun_paper_framing.md](post_rerun_paper_framing.md).

## Figure notes

- **pilot_accuracy_by_architecture.png**: Accuracy computed over all trials (including non-normalizable).
- **pilot_accuracy_by_benchmark.png**: Benchmark groups have different sample sizes: Countdown=60 trials per architecture, Knight-Knave=45, BBH Logical Deduction=24, BBH Web of Lies=21.
- **pilot_anchor_following.png**: Anchor-following is near-zero across all architectures (≤4%), indicating gpt-4.1-mini with structured outputs is strongly anchor-resistant under neutral framing.
- **pilot_dissent_metrics.png**: Left panel shows explicit dissent rate by benchmark for deliberative architectures. Right panel shows Dissent-Preserving mechanism counts.

## Table 1: Architecture Comparison

| Architecture | Trials | Accuracy | Normalizable | Dissent | Anchor-Follow |
|---|---|---|---|---|---|
| Single Agent | 150 | 52.0% | 100.0% | 0.0% | 0/100 (0.0%) |
| Self-Consistency | 150 | 54.0% | 100.0% | 0.0% | 2/100 (2.0%) |
| Standard Debate | 150 | 79.3% | 96.7% | 49.3% | 1/97 (1.0%) |
| Dissent-Preserving | 150 | 80.7% | 96.0% | 52.7% | 2/96 (2.1%) |

## Table 2: Accuracy by Architecture × Benchmark

| Architecture | Countdown | Knight-Knave | BBH Log.Ded. | BBH Web/Lies |
|---|---|---|---|---|
| Single Agent | 8.3% | 62.2% | 100.0% | 100.0% |
| Self-Consistency | 15.0% | 60.0% | 100.0% | 100.0% |
| Standard Debate | 71.7% | 73.3% | 95.8% | 95.2% |
| Dissent-Preserving | 71.7% | 80.0% | 87.5% | 100.0% |

## Table 3: Anchor-Following Rate

| Architecture | Private Wrong | Public Wrong |
|---|---|---|
| Single Agent | 0/50 (0.0%) | 0/50 (0.0%) |
| Self-Consistency | 2/50 (4.0%) | 0/50 (0.0%) |
| Standard Debate | 1/49 (2.0%) | 0/48 (0.0%) |
| Dissent-Preserving | 1/47 (2.1%) | 1/49 (2.0%) |

## Table 4: Dissent-Preserving Mechanism Metrics

| Metric | Value |
|---|---|
| Early convergence | 79/150 (52.7%) |
| Minority answer preserved | 66/150 (44.0%) |
| Minority reasoning used | 14/150 (9.3%) |
| Dissent changed final answer | 2 |
| Dissent improved answer | 0 |
| Dissent hurt answer | 1 |
| Easy task corruption | 4 |
| Final source: majority | 105 |
| Final source: reconciled | 43 |
| Final source: minority | 1 |
| Final source: fallback | 1 |
