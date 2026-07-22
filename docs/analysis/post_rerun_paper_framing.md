# Post-Rerun Paper Framing Guide (Spec 014 + Claude robustness)

Interpretation guide for paper writing. Not manuscript prose.

## Overarching frame (use this first)

The paper is an **audit of widely held multi-agent design assumptions**, not a search for a single winning architecture.

Three assumptions are tested under a controlled protocol (four architectures × three anchor conditions, `gpt-4.1-mini`, temperature 0.7):

| Assumption | RQ | Verdict in GPT data |
|------------|-----|---------------------|
| Deliberation improves hard reasoning vs non-deliberative baselines | RQ1 | **Holds** on Countdown / Knight-Knave |
| Explicit dissent preservation adds accuracy beyond Standard Debate | RQ2 | **Does not hold reliably** (small contrasts; CIs include zero) |
| Neutral wrong anchors capture group reasoning | RQ3 | **Does not hold** in this setup (following rare) |
| Dissent-Preserving exposes mechanistic deliberation signals | RQ4 | **Holds as diagnostic role** (not accuracy superiority) |

**Title emphasis:** the distinctive contribution is the **limits** on dissent preservation and neutral anchoring. Deliberation gains are the empirical context that makes those limits meaningful.

**Language to prefer:** audit, assumption, design intuition, boundary result, disaggregated map, qualifies common expectations.

**Language to avoid:** we sought a boost from DP and failed; DP underperformed (without CIs); discovered sycophancy; discovered anchor capture.

---

## Assumption-by-assumption claims (GPT / Study 1 + focal reruns)

### Assumption 1 — Deliberation gain (RQ1)

Explicit multi-agent deliberation substantially improves hard reasoning tasks (Countdown, Knight-Knave) relative to single-agent CoT and self-consistency baselines.

**Evidence:** `docs/analysis/post_rerun_consolidation.md` — deliberation gain contrasts; `results/post_rerun/*/tables/bootstrap_contrasts.csv` (Standard Debate vs single-agent).

Standard Debate captures nearly all of this deliberation accuracy benefit relative to baselines.

### Assumption 2 — Marginal value of dissent preservation (RQ2)

Added dissent-preserving structure does **not** reliably outperform Standard Debate in accuracy after focal reruns.

**Evidence:** DP vs SD contrasts in all three modes; expanded global +0.3pp with CI spanning zero.

Do **not** frame this as a failed hunt for superiority. Frame it as: the second design assumption does not receive support beyond Standard Debate.

### Assumption 3 — Neutral anchoring (RQ3)

Anchor-following remains rare under neutral wrong-anchor presentation. Do not overclaim structural sycophancy or anchor capture.

**Evidence:** `results/post_rerun/*/tables/anchor_following.csv`

### Diagnostic role (RQ4)

Dissent-Preserving is a diagnostic protocol for minority preservation, reconciliation, and dissent dynamics — not a clearly superior accuracy architecture.

**Evidence:** `results/post_rerun/*/tables/dissent_diagnostics.csv`

---

## Cross-provider robustness (Claude Haiku 4.5, Spec 017)

**Purpose:** test whether the **limit claims** (RQ2, RQ3) replicate outside OpenAI — not whether Claude wins a model leaderboard.

**Completed run:** reduced main-contrast (`run_kind=reduced_main_contrast`), 210 trials, rep=1.

| Question | Claude reduced run | Interpretation |
|----------|-------------------|----------------|
| DP vs Standard Debate (RQ2) | −4.8 pp global [−12.4%, +2.9%]; CIs include zero | **Consistent** with GPT null on accuracy superiority |
| Neutral anchor capture (RQ3) | ~1–2% anchor-following | **Consistent** with GPT boundary result |
| Deliberation >> baselines (RQ1) | **Not tested** (baselines not run on Claude) | Do not claim full deliberation replication |

**Sources:**

- Run report: `docs/runs/study2_claude_replication_reduced_main_contrast_001.md`
- JSONL: `data/runs/study2_claude_replication_reduced_main_contrast/study2_claude_reduced_main_contrast_20260625_195118.jsonl`
- Spec: `docs/specs/017_claude_haiku_45_cross_provider_robustness_replication.md`

**Exclusions (never merge into main GPT analyses):**

- `run_kind=canary`
- Aborted cost-calibration partial JSONL (`study2_claude_replication_aborted_cost_calibration/`)

**Suggested robustness subsection framing:**

> We audit whether the limit results on dissent preservation and neutral anchoring replicate on Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) for the discriminative subset (35 problems; Countdown and Knight-Knave). In a reduced run focused on Standard Debate vs Dissent-Preserving (210 trials, one repetition), accuracy differences were not statistically distinguishable and neutral wrong anchors rarely induced following — consistent with the GPT findings. We did not evaluate non-deliberative baselines on Claude due to cost constraints.

**Do not:**

- Compare token efficiency GPT vs Claude
- Use aborted cost-calibration JSONL as scientific data
- Claim cross-provider replication of RQ1 without baseline runs
- Overclaim Knight-Knave −11.1 pp (single rep; CI touches zero)

---

## Evidence map

| Claim | Source |
|---|---|
| Global accuracy (3 views) | `docs/analysis/post_rerun_consolidation.md` |
| DP vs SD contrasts | `results/post_rerun/*/tables/bootstrap_contrasts.csv` |
| Dissent mechanisms | `results/post_rerun/*/tables/dissent_diagnostics.csv` |
| Token efficiency (focal only) | `results/post_rerun/focal/tables/token_efficiency.csv` |
| Original-600 reference | `docs/analysis/study1_statistical_report.md` |
| Raw log integrity | `docs/analysis/focal_rerun_checksums.txt` |
| Claude reduced run | `docs/runs/study2_claude_replication_reduced_main_contrast_001.md` |

## Language to avoid

- "Dissent-Preserving reliably improves accuracy over Standard Debate."
- "The project discovered structural sycophancy."
- "The project discovered anchor capture."
- "Selective, task-dependent accuracy gains for Dissent-Preserving" without noting non-significance after focal reruns.
- "We expected DP to win" / "DP failed to improve accuracy."
- Reporting token efficiency for original Study 1 (tokens not recoverable).
- Including canary or aborted partial rows in any reported accuracy denominator.
- Cross-model leaderboard framing for Claude.

## Suggested results narrative structure

1. **Motivation:** multi-agent deployments rest on design assumptions that merit controlled audit.
2. **Study design:** 50 problems, 4 architectures, 3 anchor conditions, `gpt-4.1-mini`; focal reruns on discriminative benchmarks.
3. **Assumption 1 (deliberation):** baselines weak on Countdown; deliberative architectures gain substantially.
4. **Assumption 2 (dissent preservation):** no reliable accuracy gain beyond Standard Debate (report CIs).
5. **Diagnostic role:** DP exposes minority preservation, reconciliation, dissent dynamics.
6. **Assumption 3 (neutral anchors):** following rates rare; interpret as boundary, not general sycophancy claim.
7. **Focal reruns:** 840 additional trials stabilize Countdown/Knight-Knave estimates.
8. **Robustness (optional):** Claude reduced run — limit results on RQ2/RQ3 qualitatively consistent; RQ1 not tested.
9. **Limitations:** single GPT model for main study; neutral anchors only; BBH near ceiling; Claude run reduced and rep=1.
