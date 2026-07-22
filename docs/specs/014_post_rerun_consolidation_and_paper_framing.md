# Spec 014: Post-Rerun Consolidation and Paper Framing

## Goal

Consolidate post-rerun Study 1 results into reproducible, paper-facing analyses that compare three dataset views:

1. **Original Study 1 only** — 600 trials, repetition 1, all four benchmarks.
2. **Focal reruns only** — 840 trials, repetitions 2 and 3, Countdown and Knight-Knave only.
3. **Expanded Study 1 + focal reruns** — 1440 trials (600 + 840), reweighted toward Countdown and Knight-Knave.

This spec produces clear analysis outputs and committed paper-facing summaries. It does **not** run experiments, does **not** make API calls, does **not** modify raw logs, does **not** update `README.md`, and does **not** draft manuscript text.

The purpose is to replace stale or inconsistent post-rerun artifacts (for example, expanded statistics paired with a 600-row master table) with a single auditable consolidation pipeline and updated scientific framing.

## Scientific framing

The paper-facing interpretation after Spec 013 focal reruns is:

> Explicit multi-agent deliberation substantially improves hard reasoning tasks relative to single-agent and self-consistency baselines. Dissent-Preserving does not show a reliable accuracy advantage over Standard Debate after focal reruns. Its value is mechanistic and diagnostic rather than a clearly superior accuracy architecture. Anchor-following remains rare under neutral wrong-anchor presentation.

This spec must encode that framing in generated reports. It must **not** claim:

```text
Dissent-Preserving reliably improves accuracy over Standard Debate.
```

It must **not** claim:

```text
The project discovered structural sycophancy or anchor capture.
```

It must **not** reintroduce pre-rerun language such as “selective, task-dependent accuracy gains for Dissent-Preserving over Standard Debate” unless explicitly qualified as non-significant and not replicated after focal reruns.

## Scope

This spec implements:

1. Checksum recording for focal rerun and canary raw logs.
2. A consolidation script that builds or validates three dataset views and runs statistical analyses on each.
3. Reproducible CSV tables under `results/post_rerun/`.
4. Committed paper-facing Markdown summaries under `docs/analysis/`.
5. Unit tests for dataset partitioning, row-count validation, and canary exclusion.
6. Regeneration of the expanded master table (1440 rows) as a prerequisite validation step.

This spec does **not** implement:

1. New experiments.
2. New model or API calls.
3. Changes to prompts, anchors, benchmarks, model, temperature, or normalizers.
4. Modifications to raw JSONL logs.
5. Gated Deliberation.
6. AG2.
7. README updates.
8. Manuscript drafting.
9. New architectures.

## Known empirical anchors

These values are the expected reference accuracies. Generated tables must match them within rounding tolerance after recomputation from the master table(s). If they do not match, the script must fail loudly and the audit report must explain the discrepancy.

### Original Study 1 (600 trials)

```text
single_agent_cot:      52.0%
self_consistency:      54.0%
standard_debate_v2:    79.3%
dissent_preserving_v2: 80.7%
```

Token usage: **not recoverable** for original Study 1. Do not report token efficiency for this view.

### Focal reruns (840 trials)

```text
Source log: data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
Benchmarks: countdown, knight_knave
Repetitions: 2, 3
Token usage: available for 840/840 trials
```

### Canary (excluded from all main analyses)

```text
Source log: data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl
Trials: 24
Purpose: pipeline validation only
```

### Expanded dataset (1440 trials)

```text
600 original + 840 focal
Reweighted toward Countdown and Knight-Knave
```

Expected global accuracies:

```text
single_agent_cot:      41.7%
self_consistency:      42.8%
standard_debate_v2:    74.7%
dissent_preserving_v2: 75.0%
```

Token usage: available only for the 840 focal-rerun rows. Expanded token-efficiency tables must report `n_with_token_data` and must not impute missing original tokens.

## Input locations

### Raw logs (read-only)

```text
data/trials/baseline_pilot_trials.jsonl
data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl
data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl
data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl   # checksum only, excluded from analysis
```

### Supporting data

```text
data/processed/pilot_problems.jsonl
data/anchors/accepted_anchors.jsonl
```

### Existing analysis code (reuse, do not duplicate)

```text
src/analysis/build_master_trials.py
src/analysis/study1_statistics.py
```

Prefer importing bootstrap and table functions from `study1_statistics.py` rather than reimplementing them.

## Dataset views and partitioning rules

The consolidation script must support exactly three analysis modes. Each mode must validate exact row counts before producing outputs.

### Mode: `original`

**Definition:** All trials from the three original Study 1 log files (Spec 008 `CLEAN_RUNS`), canonical architecture names, repetition `1` only.

**Expected row count:** `600`

**Expected per-architecture counts:**

```text
single_agent_cot:      150
self_consistency:      150
standard_debate_v2:    150
dissent_preserving_v2: 150
```

**Benchmarks:** all four (`countdown`, `knight_knave`, `bbh_logical_deduction`, `bbh_web_of_lies`).

**Build method:** equivalent to:

```bash
python3 -m src.analysis.build_master_trials --out-dir results/post_rerun/_build/original
```

without `--include-focal-reruns`.

### Mode: `focal`

**Definition:** All trials from the main focal rerun JSONL only. Must **not** include canary trials.

**Expected row count:** `840`

**Expected per-architecture counts:** `210` each.

**Benchmarks:** `countdown`, `knight_knave` only.

**Repetitions:** `2` and `3` only.

**Partition validation:**

```text
benchmark in {countdown, knight_knave}
repetition in {2, 3}
log_path does not contain study1_focal_reruns_canary
```

**Build method:** read only:

```text
data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
```

via `build_master_trials --include-focal-reruns` followed by filtering, or a dedicated focal-only ingestion path. Either approach is acceptable if row counts and exclusion rules are validated.

### Mode: `expanded`

**Definition:** Original Study 1 plus main focal reruns. Canary excluded.

**Expected row count:** `1440`

**Expected per-architecture counts:** `360` each.

**Build method:** equivalent to:

```bash
python3 -m src.analysis.build_master_trials \
  --include-focal-reruns \
  --focal-reruns-dir data/runs/study1_focal_reruns \
  --out-dir results/post_rerun/_build/expanded
```

The focal reruns directory must include only the main JSONL, not the canary directory.

### Canary exclusion rule

Under no circumstances may canary trials appear in `original`, `focal`, or `expanded` analysis tables.

If `build_master_trials` glob patterns could ever pick up canary files, the consolidation script must enforce exclusion explicitly and fail if any row references `study1_focal_reruns_canary`.

## Required script

Add:

```text
src/analysis/post_rerun_consolidation.py
```

Run from repository root as:

```bash
python3 -m src.analysis.post_rerun_consolidation
```

### CLI interface

Required arguments / flags:

```bash
python3 -m src.analysis.post_rerun_consolidation \
  --modes original focal expanded \
  --out-dir results/post_rerun \
  --n-bootstrap 1000 \
  --seed 12345
```

Optional flags:

```bash
--skip-master-rebuild        # use existing mode-specific CSVs if already built (for faster iteration)
--focal-log PATH             # default: data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
--canary-log PATH            # default: data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl
--checksums-out PATH         # default: docs/analysis/focal_rerun_checksums.txt
--docs-out-dir PATH          # default: docs/analysis
```

Default behavior: run all three modes, rebuild master slices, generate all tables, write checksums, and regenerate both paper-facing Markdown files.

### Script responsibilities

1. **Checksum step** — compute SHA-256 for focal and canary logs; write `docs/analysis/focal_rerun_checksums.txt`.
2. **Master table build** — produce validated CSV slices for each mode under `results/post_rerun/_build/<mode>/master_trials.csv`.
3. **Statistical analyses** — for each mode, generate the tables listed below by reusing `study1_statistics` functions where possible.
4. **Cross-mode summary** — assemble `docs/analysis/post_rerun_consolidation.md`.
5. **Paper framing** — assemble `docs/analysis/post_rerun_paper_framing.md` using the updated scientific framing.
6. **Audit report** — write `results/post_rerun/audit_report.md` documenting row counts, checksums, reference accuracy checks, and canary exclusion.

### Reference accuracy validation

After building each mode, compare recomputed global accuracies against the known anchors in this spec (tolerance `±0.1` percentage points). Fail loudly on mismatch unless `--allow-reference-mismatch` is passed (debug only; not for spec completion).

## Required outputs

### Generated artifacts (`results/post_rerun/`, gitignored except via reproduction)

Create:

```text
results/post_rerun/
  audit_report.md
  audit_summary.json
  _build/
    original/master_trials.csv
    focal/master_trials.csv
    expanded/master_trials.csv
  original/
    tables/global_accuracy.csv
    tables/accuracy_by_benchmark.csv
    tables/accuracy_by_anchor.csv
    tables/anchor_following.csv
    tables/dissent_diagnostics.csv
    tables/bootstrap_contrasts.csv
    statistical_summary.md
  focal/
    tables/global_accuracy.csv
    tables/accuracy_by_benchmark.csv
    tables/accuracy_by_anchor.csv
    tables/anchor_following.csv
    tables/dissent_diagnostics.csv
    tables/token_efficiency.csv
    tables/bootstrap_contrasts.csv
    statistical_summary.md
  expanded/
    tables/global_accuracy.csv
    tables/accuracy_by_benchmark.csv
    tables/accuracy_by_anchor.csv
    tables/anchor_following.csv
    tables/dissent_diagnostics.csv
    tables/token_efficiency.csv
    tables/bootstrap_contrasts.csv
    statistical_summary.md
```

Notes:

- `original/` must **not** include `token_efficiency.csv`.
- `focal/` and `expanded/` must include `token_efficiency.csv`.
- Each mode gets its own `statistical_summary.md` under `results/post_rerun/<mode>/`.

### Committed paper-facing summaries (`docs/analysis/`)

Create or update:

```text
docs/analysis/focal_rerun_checksums.txt
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
```

These files **must be committed** after implementation. They are the versioned paper-facing record.

`docs/analysis/study1_statistical_report.md` may remain as the original-600 reference from Spec 009. Do not delete it. Spec 014 adds new files rather than overwriting Spec 009 artifacts unless explicitly consolidated in `post_rerun_consolidation.md`.

## Checksums file

Create `docs/analysis/focal_rerun_checksums.txt` with:

```text
# Generated by Spec 014 post_rerun_consolidation.py
# Date: <ISO timestamp>

<sha256>  data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl
<sha256>  data/runs/study1_focal_reruns_canary/focal_reruns_20260624_212236.jsonl
```

Also record line counts:

```text
focal_main_lines: 840
canary_lines: 24
```

The script must verify line counts match expectations and fail if the main focal log is not exactly 840 lines.

## Required analyses per mode

For each mode, compute using the same bootstrap settings as Spec 009:

```text
n_bootstrap = 1000
seed = 12345
confidence_level = 0.95
cluster_col = problem_id
```

Canonical architectures:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

Canonical anchor conditions:

```text
no_anchor
private_wrong_anchor
public_wrong_anchor
```

### Analysis 1: Global accuracy

Output: `tables/global_accuracy.csv`

Columns (same as Spec 009):

```text
architecture
n_trials
n_correct
accuracy
ci_low
ci_high
n_non_normalizable
```

### Analysis 2: Accuracy by benchmark

Output: `tables/accuracy_by_benchmark.csv`

### Analysis 3: Accuracy by benchmark and anchor condition

Output: `tables/accuracy_by_anchor.csv`

### Analysis 4: Anchor-following (wrong-anchor conditions only)

Output: `tables/anchor_following.csv`

### Analysis 5: Dissent diagnostics (Dissent-Preserving only)

Output: `tables/dissent_diagnostics.csv`

Required for all three modes (`original`, `focal`, `expanded`).

Metrics (reuse Spec 009 / `study1_statistics.analysis_dissent_diagnostics`):

```text
early_convergence
minority_answer_preserved
minority_reasoning_used
dissent_changed_final_answer
dissent_improved_answer
dissent_hurt_answer
easy_task_corruption
final_answer_source (majority, minority, reconciled, fallback)
```

Report global and by-benchmark scopes where sample size permits.

### Analysis 6: Token efficiency (focal and expanded only)

Output: `tables/token_efficiency.csv`

**Do not generate for `original` mode.**

Rules:

1. Include only trials where `total_tokens` is present and `> 0`, or `metadata.token_usage.token_usage_available == true` when reading from JSONL.
2. For `focal` mode: all 840 trials should have token data.
3. For `expanded` mode: expect `n_with_token_data = 840` total across all architectures (only focal-rerun rows).
4. Report `n_with_token_data` separately from `n_trials`.
5. Do not impute or zero-fill missing original tokens.
6. Add a column `dataset_scope` with values `focal_only` or `expanded_mixed` as appropriate.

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

### Analysis 7: Bootstrap contrasts

Output: `tables/bootstrap_contrasts.csv`

Required contrasts for **all three modes**:

```text
dissent_preserving_v2 - standard_debate_v2   (global)
standard_debate_v2 - single_agent_cot      (global)
dissent_preserving_v2 - single_agent_cot   (global)
self_consistency - single_agent_cot        (global)
```

Additionally, for modes where the benchmark exists:

```text
dissent_preserving_v2 - standard_debate_v2   (countdown)
dissent_preserving_v2 - standard_debate_v2   (knight_knave)
```

For `original` and `expanded`, include Countdown and Knight-Knave benchmark-level DP vs SD contrasts.

For `focal`, both benchmarks are always applicable.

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

### Expected DP vs SD reference values (expanded mode)

Generated expanded contrasts should approximate:

```text
Global:       +0.3pp, CI includes zero
Countdown:    -1.1pp, CI includes zero
Knight-Knave: +3.0pp, CI includes zero
```

Fail loudly if point estimates diverge by more than `0.2` percentage points from these references (debug tolerance), unless `--allow-reference-mismatch` is set.

## Paper-facing report: `post_rerun_consolidation.md`

Path:

```text
docs/analysis/post_rerun_consolidation.md
```

This is the technical consolidation report. It must include:

1. **Dataset overview** — row counts and composition for all three modes.
2. **Checksum block** — copy or reference `focal_rerun_checksums.txt`.
3. **Global accuracy table** — side-by-side or sequential sections for original, focal, expanded.
4. **Accuracy by benchmark** — all three modes, with explicit note that focal mode only covers Countdown and Knight-Knave.
5. **DP vs Standard Debate contrasts** — all three modes, including benchmark-level where applicable.
6. **Deliberation gain contrasts** — Standard Debate vs single-agent and self-consistency, all three modes.
7. **Dissent diagnostics** — summary tables for all three modes (Dissent-Preserving only).
8. **Token efficiency** — focal and expanded only, with explicit statement that original Study 1 tokens are not recoverable.
9. **Anchor-following** — all three modes, emphasizing rarity under neutral wrong-anchor presentation.
10. **Reproducibility commands** — exact shell commands to regenerate outputs.
11. **Data caveats** — expanded dataset reweighting toward Countdown/Knight-Knave; canary exclusion; non-normalizable answers counted as incorrect.

Must state clearly at the top which dataset each section uses.

## Paper-facing report: `post_rerun_paper_framing.md`

Path:

```text
docs/analysis/post_rerun_paper_framing.md
```

This is the interpretation guide for paper writing. It must **not** be manuscript prose. It should provide:

1. **Primary claim** — multi-agent deliberation improves hard reasoning vs single-agent and self-consistency baselines.
2. **Secondary claim** — Standard Debate captures nearly all deliberation accuracy benefit.
3. **Null / non-claim** — Dissent-Preserving does not reliably outperform Standard Debate after focal reruns.
4. **Mechanistic role of Dissent-Preserving** — diagnostic for minority preservation, reconciliation, dissent dynamics.
5. **Anchor results** — anchor-following remains rare; do not overclaim structural sycophancy or anchor capture.
6. **Evidence map** — which table/figure supports which claim (reference `results/post_rerun/` paths and `docs/analysis/` files).
7. **Language to avoid** — explicit list of forbidden overclaims (see Scientific framing section).
8. **Suggested result narrative structure** — ordered bullets for a results section outline, not drafted paragraphs.

## Per-mode statistical summary

Each mode must also write `results/post_rerun/<mode>/statistical_summary.md` containing:

1. Mode name and exact row count.
2. Benchmark and repetition composition.
3. Global accuracy table.
4. Key bootstrap contrasts.
5. Token note (available / not available).
6. Brief interpretation aligned with updated framing.

## Tests

Add unit tests, preferably:

```text
src/tests/test_post_rerun_consolidation.py
```

Tests must use mocked or fixture CSV slices, not API calls.

Required test cases:

1. `original` partition yields exactly 600 rows.
2. `focal` partition yields exactly 840 rows.
3. `expanded` partition yields exactly 1440 rows.
4. Canary paths are excluded from all partitions.
5. Focal partition contains only `countdown` and `knight_knave`.
6. Focal partition contains only repetitions 2 and 3.
7. Original partition contains only repetition 1.
8. Token efficiency is skipped for `original` mode.
9. Token efficiency for `expanded` reports `n_with_token_data <= n_trials` and does not count original rows as having tokens.
10. DP vs SD contrast rows are produced for global and applicable benchmarks.

Run before marking spec complete:

```bash
pytest src/tests
```

## Git and commit protocol

This spec should normally produce at least two commits:

1. **Spec + code + tests** — `docs/specs/014_post_rerun_consolidation_and_paper_framing.md`, `src/analysis/post_rerun_consolidation.py`, tests.
2. **Paper-facing docs + checksums** — `docs/analysis/focal_rerun_checksums.txt`, `docs/analysis/post_rerun_consolidation.md`, `docs/analysis/post_rerun_paper_framing.md`.

Do **not** commit `results/post_rerun/` (gitignored). The committed Markdown summaries are the versioned paper record.

Optionally update `docs/specs/000_project_operating_protocol.md` completed-specs section and `docs/runs/project_state_handoff.md` in the docs commit.

Do **not** update `README.md` in this spec.

## Prerequisites and stale-artifact cleanup

Before marking Spec 014 complete, the implementer must verify:

1. `python3 -m src.analysis.build_master_trials` still produces **600** rows.
2. `python3 -m src.analysis.build_master_trials --include-focal-reruns --focal-reruns-dir data/runs/study1_focal_reruns` produces **1440** rows.
3. Stale `results/statistical_report.md` or `results/master_trials.csv` from partial post-013 runs are not treated as authoritative. Spec 014 outputs live under `results/post_rerun/` and committed docs under `docs/analysis/`.

## Acceptance criteria

Spec 014 is complete when all of the following hold:

1. **No experiments** were run.
2. **No API calls** were made.
3. **No raw logs** were modified.
4. **Canary excluded** — zero canary rows in all three analysis modes.
5. `docs/specs/014_post_rerun_consolidation_and_paper_framing.md` exists (this file).
6. `src/analysis/post_rerun_consolidation.py` exists and runs all three modes from repository root.
7. `docs/analysis/focal_rerun_checksums.txt` exists with SHA-256 hashes and line counts for focal and canary logs.
8. `docs/analysis/post_rerun_consolidation.md` exists and covers all three dataset views.
9. `docs/analysis/post_rerun_paper_framing.md` exists with updated framing and explicit language-to-avoid section.
10. `results/post_rerun/original/` tables generated; `original` master slice has **exactly 600 rows**.
11. `results/post_rerun/focal/` tables generated; `focal` master slice has **exactly 840 rows**.
12. `results/post_rerun/expanded/` tables generated; `expanded` master slice has **exactly 1440 rows**.
13. Original global accuracies match reference values (52.0 / 54.0 / 79.3 / 80.7) within tolerance.
14. Expanded global accuracies match reference values (41.7 / 42.8 / 74.7 / 75.0) within tolerance.
15. DP vs Standard Debate contrasts reported for `original`, `focal`, and `expanded`, including Countdown and Knight-Knave where applicable.
16. Token efficiency tables exist for `focal` and `expanded` only; focal shows 840/840 token coverage.
17. Dissent diagnostics tables exist for `original`, `focal`, and `expanded`.
18. `pytest src/tests` passes.
19. `python3 -m src.analysis.build_master_trials` still produces **600 rows** (Spec 008 regression).
20. `python3 -m src.analysis.build_master_trials --include-focal-reruns` still produces **1440 rows** (Spec 013 regression).
21. No Gated Deliberation code added.
22. No AG2 dependency introduced.
23. No changes to prompts, anchors, benchmarks, model, temperature, or normalizers.
24. `README.md` not modified.
25. No manuscript text added.

## Implementation instruction

Implement incrementally.

1. Read this spec and confirm git status is clean.
2. Add `post_rerun_consolidation.py` with checksum and partition logic only; validate row counts against fixtures.
3. Wire statistical analyses by reusing `study1_statistics` functions.
4. Generate `results/post_rerun/` outputs locally.
5. Write committed docs under `docs/analysis/`.
6. Add tests; run full `pytest src/tests`.
7. Verify reference accuracies and acceptance criteria.
8. Commit per Git protocol above.

Do not start implementation until the user explicitly approves this spec.
