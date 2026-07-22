# Spec 017: Claude Haiku 4.5 Cross-Provider Robustness Replication

## Status

**IMPLEMENTED — REDUCED MAIN-CONTRAST REPLICATION COMPLETE**

Spec 017 was approved and implemented through Stages 1–2, a cost-limited reduced replication (replacing the planned full run), and Stage 4 consolidation. A manuscript robustness subsection has been added.

| Stage | Status | Notes |
|-------|--------|-------|
| Stage 1 — Anthropic client integration | **Complete** | `anthropic==0.84.0`; forced tool use; tests pass |
| Stage 2 — Canary (48 trials) | **Complete** | `docs/runs/study2_claude_replication_canary_001.md` |
| Stage 3 — Full replication (1260 trials) | **Aborted** | Stopped at 176/1260 (~$5 USD); partial JSONL retained for cost calibration only — **not scientific data** |
| Stage 3b — Reduced main-contrast (210 trials) | **Complete** | `--reduced-main-contrast`; debate architectures only, rep=1 |
| Stage 4 — Consolidation and analysis | **Complete** | `docs/analysis/study2_claude_replication_report.md`; `results/study2_claude/` |
| Manuscript — robustness subsection | **Complete** | `paper-sot1/paper/main.tex` § `sec:results-robustness` |

Implementation history:

1. Stage 1 — client integration
2. Stage 2 — canary
3. Stage 3 — full replication **attempted and aborted** (cost)
4. Stage 3b — reduced main-contrast replication (approved alternative)
5. Stage 4 — consolidation on reduced run
6. Manuscript — cross-provider robustness subsection

**Not done (by design):**

- Full 1260-trial Claude replication
- Claude baselines (single-agent, self-consistency) — RQ1 not evaluated cross-provider
- Cross-model token-efficiency comparison

## Goal

Add a controlled **Claude Haiku 4.5** robustness replication for the **discriminative benchmark subset only** (Countdown and Knight-Knave).

The replication tests whether Study 1 core findings generalize to a non-OpenAI model family without turning the paper into a broad model leaderboard.

## Motivation

The current manuscript is a controlled single-model study using `gpt-4.1-mini`. The main scientific limitation is **model generalizability**.

This spec answers:

> Do the deliberation, anchor-resistance, and Dissent-Preserving diagnostic patterns replicate under the same protocol on Anthropic Claude Haiku 4.5?

This is a **robustness check**, not a multi-model benchmark sweep.

## Confirmed smoke-test facts (2026-06-25)

The following were verified with temporary scripts under `/tmp` using `ANTHROPIC_API_KEY` from the environment and SDK from `/tmp/anthropic_pylibs` (not yet installed in `.venv`):

| Fact | Result |
|------|--------|
| Model reachable | Yes — `claude-haiku-4-5-20251001` |
| Minimal generation | Yes — prompt `"Reply with exactly: OK"` returned `OK` |
| Token usage returned | Yes — `input_tokens`, `output_tokens`, `total_tokens` present and > 0 |
| Free-text JSON | **Unreliable** — model may wrap JSON in markdown fences (` ```json ... ``` `); strict `json.loads` on raw text can fail |
| Forced tool use | **Works** — `tool_choice={"type": "tool", "name": "..."}` returns typed fields via `tool_use.input`; `stop_reason: tool_use` |
| SDK in project venv | **Installed** — `anthropic==0.84.0` in `.venv` |
| Haiku 4.5 sampling | **Do not send `temperature` and `top_p` together** — API returns 400 |

**Pipeline requirement:** whenever structured output is required, Claude calls must use **forced tool use**, not free-text JSON parsing. Free-text JSON with fence-stripping may exist only as a non-primary fallback.

## Model and environment

| Field | Value |
|-------|-------|
| Provider | `anthropic` |
| Model ID (dated, exact) | `claude-haiku-4-5-20251001` |
| Model label in logs | `claude_haiku_4_5` |
| Temperature | `0.7` (match Study 1 protocol) |
| API key source | `ANTHROPIC_API_KEY` environment variable only |

### API key handling (mandatory)

- Read key only from `ANTHROPIC_API_KEY`.
- Do not hard-code the key.
- Do not print the key.
- Do not store the key in specs, JSONL, logs, errors, stack traces, or reports.
- If missing, fail immediately with exactly:

  ```text
  ANTHROPIC_API_KEY is not set
  ```

### Dependency (implementation only)

- Add `anthropic` to project dependencies during Stage 1.
- Do **not** modify `requirements.txt` in this spec-only step.

## Scope

### In scope

| Dimension | Value |
|-----------|-------|
| Benchmarks | `countdown`, `knight_knave` only |
| Problems | Same 35 problem IDs as Study 1 discriminative subset (20 Countdown + 15 Knight-Knave) |
| Architectures | `single_agent_cot`, `self_consistency`, `standard_debate_v2`, `dissent_preserving_v2` |
| Anchor conditions | `no_anchor`, `private_wrong_anchor`, `public_wrong_anchor` |
| Repetitions | `1`, `2`, `3` |
| Token logging | Required for **all** Claude trials (100% coverage target) |
| Raw logs (reduced run) | `data/runs/study2_claude_replication_reduced_main_contrast/` |
| Raw logs (canary) | `data/runs/study2_claude_replication_canary/` |
| Aborted partial (cost calibration only) | `data/runs/study2_claude_replication_aborted_cost_calibration/` — **excluded from all analyses** |

### Out of scope

- DeepSeek, Qwen, Gemini, or any additional providers
- Gated Deliberation
- New architectures
- BBH benchmarks (`bbh_logical_deduction`, `bbh_web_of_lies`)
- Broader benchmark expansion
- Prompt changes beyond provider-adapter mechanics required for tool-use structured output
- Normalizer logic changes (unless a Claude-specific parsing bug is discovered and documented)
- Modifications to original Study 1 raw logs
- Cross-model token-efficiency comparisons against `gpt-4.1-mini` (see Secondary question)
- Full 1260-trial replication (aborted; not planned to rerun)
- Using aborted cost-calibration JSONL as scientific data

## Trial counts (exact)

### Full replication

```text
35 problems × 4 architectures × 3 anchor conditions × 3 repetitions = 1260 Claude trials
```

Breakdown:

```text
By architecture:  315 trials each (single_agent_cot, self_consistency, standard_debate_v2, dissent_preserving_v2)
By benchmark:     720 countdown (20×4×3×3), 540 knight_knave (15×4×3×3)
By anchor:        420 per anchor condition
By repetition:    420 per repetition
```

Estimated API calls (same call multipliers as Spec 013):

```text
single_agent_cot:      315 × 1  =   315
self_consistency:      315 × 3  =   945
standard_debate_v2:    315 × 9  = 2,835
dissent_preserving_v2: 315 × 12 = 3,780
Total estimated API calls: 7,875
```

**Status:** not completed. Partial run (176 trials) aborted; see § Stage 3 abort.

### Reduced main-contrast replication (executed)

Cost-efficient alternative preserving the central scientific contrast (Standard Debate vs Dissent-Preserving):

```text
35 problems × 2 architectures × 3 anchor conditions × 1 repetition = 210 trials
```

Architectures: `standard_debate_v2`, `dissent_preserving_v2` only.

Estimated API calls:

```text
105 × 9 + 105 × 12 = 945 + 1,260 = 2,205
```

| Field | Value |
|-------|-------|
| Flag | `--reduced-main-contrast` |
| `run_kind` | `reduced_main_contrast` |
| Output directory | `data/runs/study2_claude_replication_reduced_main_contrast/` |
| Run log | `docs/runs/study2_claude_replication_reduced_main_contrast_001.md` |
| JSONL | `study2_claude_reduced_main_contrast_20260625_195118.jsonl` |
| Trials completed | 210/210 |
| Estimated cost | ~$10–11 USD (observed ~3.9M tokens) |

This run tests **RQ2** (DP vs SD limit) and **RQ3** (neutral anchoring limit) cross-provider. It does **not** test **RQ1** (deliberation >> baselines on Claude).

### Canary (Stage 2)

```text
2 Countdown + 2 Knight-Knave problems
× 4 architectures
× 3 anchor conditions
× 1 repetition
= 48 trials
```

Estimated API calls:

```text
12 × (1 + 3 + 9 + 12) = 300 API calls
```

Canary problem selection must be **deterministic** (e.g. first two problem IDs per benchmark in canonical dataset order). Document selected IDs in the canary run log.

### Canary exclusion rule (mandatory)

- All rows from `data/runs/study2_claude_replication_canary/` are **excluded** from:
  - main Study 2 master tables
  - `claude_only` analysis views
  - `matched_discriminative_gpt41mini_vs_claude` views
  - any paper-facing tables or figures
- All rows from `data/runs/study2_claude_replication_aborted_cost_calibration/` are **excluded** for the same reasons (cost-calibration partial only).
- Canary and aborted logs exist only for integration validation and cost estimation.
- Consolidation scripts must filter by `spec_id`, `run_kind`, and/or directory path.

## Primary scientific questions

1. Does multi-agent deliberation still outperform single-agent and self-consistency baselines on Claude?
2. Does Dissent-Preserving still fail to reliably outperform Standard Debate in accuracy?
3. Do neutral wrong anchors still rarely capture final answers?
4. Do Dissent-Preserving diagnostics (explicit dissent, productive dissent, observability fields) show similar patterns?

## Secondary question

- What is the token usage pattern in the Claude replication?

Claude token usage will be reported descriptively for the Claude replication only. Cross-model token-efficiency comparisons require a separate matched GPT token-complete rerun and are out of scope for Spec 017.

## Reference baseline for comparison

Matched discriminative GPT-4.1-mini data (existing, read-only):

```text
35 problems × 4 architectures × 3 anchors × 3 repetitions = 1260 trials
```

Sources:

- Repetition 1: original Study 1 logs (Countdown + Knight-Knave subset)
- Repetitions 2–3: Spec 013 focal reruns (`data/runs/study1_focal_reruns/`)

The matched `gpt-4.1-mini` discriminative subset must be recomputed during Stage 4 from existing logs rather than copied from full original or expanded summaries.

Claude replication must be compared against this matched subset, not against the full 1440-trial expanded table (which includes BBH ceiling benchmarks).

---

## Stage 1 — Anthropic client integration

**Gate:** spec approval required before starting.

### 1.1 Add Anthropic client without breaking OpenAI

Create `src/llm/anthropic_client.py` (or equivalent) that:

- Reads `ANTHROPIC_API_KEY` from environment; fails with `ANTHROPIC_API_KEY is not set` if missing.
- Exposes a structured-call function mirroring the OpenAI path, e.g. `call_anthropic_structured_with_usage(...)`.
- Returns the **same internal result shape** already used by runners:

```text
StructuredLLMResult:
  parsed          — Pydantic object or dict from tool_use.input
  usage           — TokenUsage (prompt/input, completion/output, total)
  model           — API-returned model string
```

Additional metadata for logging (in trial `metadata`, not in `StructuredLLMResult` unless already standardized):

```text
provider: anthropic
```

### 1.2 Structured output via forced tool use

When a Pydantic schema is required (Countdown, Knight-Knave answer schemas):

1. Convert schema to Anthropic `input_schema` (JSON Schema).
2. Define a single tool, e.g. `submit_structured_answer`.
3. Set `tool_choice={"type": "tool", "name": "submit_structured_answer"}`.
4. Extract fields from the `tool_use` block in `message.content`.
5. Validate into the existing Pydantic model (`CountdownAnswer`, `KnightKnaveAnswer`, debate sub-schemas, etc.).

**Do not** rely on free-text `json.loads` as the primary path.

Optional fallback (non-primary):

- If tool use fails after retries, attempt free-text parse with markdown fence-stripping.
- Log fallback usage in `metadata["structured_output_path"]` = `"tool_use"` | `"free_text_fallback"`.

### 1.3 Runner integration

Runners currently call `call_openai_structured_with_usage` directly. Stage 1 must add provider routing without changing protocol semantics:

- Option A (preferred): thin dispatcher in `src/llm/client.py` that routes by model/provider flag.
- Option B: runners accept `--provider anthropic` and select client at call sites.

Requirements:

- Existing OpenAI paths unchanged for `gpt-4.1-mini` runs.
- Token aggregation (`aggregate_token_usage`) works for Anthropic usage fields.
- `TrialRecord` schema unchanged; provider stored in `metadata`.
- Model field in logs: `claude-haiku-4-5-20251001`; label field if used: `claude_haiku_4_5`.

### 1.4 Tests (no live API in unit tests)

- Mock Anthropic `messages.create` returning `tool_use` blocks.
- Verify parsed Pydantic objects match existing runner expectations.
- Verify token fields populate `metadata["token_usage"]`.
- Verify missing `ANTHROPIC_API_KEY` raises expected error string.
- Verify OpenAI regression tests still pass.

### 1.5 Dependency

Add `anthropic` to `requirements.txt` during implementation.

---

## Stage 2 — Canary

**Gates:** Stage 1 complete; explicit canary run approval.

### 2.1 Experiment runner

Add `src/experiments/run_claude_replication.py` (or extend focal runner with Study 2 flags) supporting:

```bash
python -m src.experiments.run_claude_replication --dry-run
python -m src.experiments.run_claude_replication --canary
python -m src.experiments.run_claude_replication --reduced-main-contrast
python -m src.experiments.run_claude_replication   # full run — not recommended; aborted in practice
```

Dry-run must print:

```text
spec_id
provider
model
model_label
benchmarks
architectures
anchor_conditions
repetitions
problem count
expected trial count
estimated API calls
output directory
canary vs full mode
```

### 2.2 Canary parameters

```text
benchmarks:          countdown, knight_knave
problems:            2 per benchmark (deterministic)
architectures:       all 4
anchor_conditions:   all 3
repetitions:         [1]
model:               claude-haiku-4-5-20251001
temperature:         0.7
out_dir:             data/runs/study2_claude_replication_canary/
spec_id:             017_claude_haiku_45_cross_provider_robustness_replication
run_kind:            canary
```

### 2.3 Canary validation checklist

Before approving full run, confirm:

| Check | Requirement |
|-------|-------------|
| Trial records written | 48/48 |
| JSONL integrity | No malformed rows |
| Provider metadata | `provider=anthropic` on all rows |
| Model metadata | `claude-haiku-4-5-20251001` on all rows |
| Token logging coverage | 100% (`token_usage_available=true`) |
| Token counts | All `total_input_tokens`, `total_output_tokens` > 0 |
| Final-answer fields | Present (or explicit failure recorded) |
| Normalizer | `normalizable` / `is_correct` recorded correctly |
| Structured output | Parsed via tool use (check `structured_output_path`) |
| Canary exclusion | Zero canary rows in main analysis pipelines |
| Cost estimate | Rough $/token projection from canary scaled to 7,875 calls |

### 2.4 Canary run log

Write `docs/runs/study2_claude_replication_canary_001.md` with counts, validation results, token summary, and cost estimate. Do not include API keys.

---

## Stage 3 — Full Claude replication

**Gate:** canary validation passed + **explicit full-run approval**.

**Outcome (2026-06-25): ABORTED — not completed.**

A full run was started after canary validation but stopped at 176/1260 trials when dashboard spend reached ~$5 USD (~14% progress). At the observed per-trial rate, completing 1260 trials was projected at ~$30+ USD — beyond the approved budget scope.

| Field | Value |
|-------|-------|
| Partial JSONL | `data/runs/study2_claude_replication_aborted_cost_calibration/study2_claude_full_20260625_183433.jsonl` |
| Run note | `docs/runs/study2_claude_replication_aborted_cost_calibration_001.md` |
| Trials completed | 176/1260 |
| Stop signal | SIGTERM (exit 143) |
| Scientific use | **None** — cost calibration only |

The reduced main-contrast replication (§ Reduced main-contrast replication) replaced the full run as the approved Study 2 deliverable.

### 3.1 Full-run parameters (reference design — not executed to completion)

```text
problems:            all 35 discriminative
repetitions:         1, 2, 3
expected trials:     1260
out_dir:             data/runs/study2_claude_replication/
run_kind:            full
```

### 3.2 Safety requirements

Same as Spec 013:

1. Never overwrite existing logs (timestamped JSONL).
2. Append-only raw logs.
3. Fail loudly on malformed trial records.
4. Save partial progress safely if interrupted.
5. Record API/runtime failures explicitly; do not silently drop trials.
6. Preserve raw transcripts and tool inputs.
7. Include `spec_id`, `provider`, `model`, `run_kind` in every row.

### 3.3 Preflight (full run)

1. `ANTHROPIC_API_KEY` set.
2. `anthropic` installed in `.venv`.
3. Canary validation report reviewed.
4. `pytest src/tests` passes.
5. Dry-run prints 1260 trials and 7,875 estimated API calls.
6. Explicit human approval recorded in run log.

---

## Stage 4 — Consolidation and analysis

**Gate:** reduced main-contrast run complete + **explicit Stage 4 approval**.

**Outcome (2026-06-26): COMPLETE** on the reduced main-contrast run (210 trials). Full-run consolidation was not performed because the full run did not complete.

### 4.1 Dataset views (as implemented)

| View | Definition | Status |
|------|------------|--------|
| `claude_only` | 210 Claude trials from reduced main-contrast run; canary and aborted partial excluded | **Complete** |
| `matched_discriminative_gpt41mini_vs_claude` | 35 problems × 2 debate arch × 3 anchors × rep=1; GPT recomputed from expanded master trials; Claude from reduced run | **Complete** |

The originally planned matched view (4 architectures × 3 reps × 1260 Claude trials) was **not** implemented because the full Claude run did not complete. GPT side retains full discriminative expanded reference (`1260` rows) for context; matched comparison uses debate architectures at rep=1 only (`210` rows per model).

Consolidation script:

```bash
python -m src.analysis.study2_claude_consolidation
```

### 4.2 Analysis outputs (delivered)

Under `results/study2_claude/` (**committed** — exception in `.gitignore`):

- Claude accuracy by architecture (overall and by benchmark)
- Claude DP vs Standard Debate contrasts (global and by benchmark)
- Claude anchor-following rates by architecture
- Claude dissent-preserving diagnostics (explicit dissent, productive dissent)
- Claude token usage summary (descriptive only)
- Matched comparison table: `gpt-4.1-mini` vs `claude-haiku-4-5-20251001` (GPT baseline recomputed from logs)
- Reversal flags: **0 active reversals** — limit results qualitatively consistent cross-provider

Committed summary:

```text
docs/analysis/study2_claude_replication_report.md
```

Key matched results (debate, rep=1, 210 trials per model):

| Quantity | GPT | Claude |
|----------|-----|--------|
| Standard Debate accuracy | 72.4% | 89.5% |
| Dissent-Preserving accuracy | 75.2% | 84.8% |
| DP − SD (global) | +2.9% [−5.7%, +11.5%] | −4.8% [−12.4%, +2.9%] |
| Anchor-following (pooled) | 0.7% | 2.1% |

Interpretation: both **limit results** (RQ2: DP ≈ SD; RQ3: anchors rare) replicate qualitatively. RQ1 (deliberation >> baselines) was not tested on Claude.

### 4.3 Master table integration

- Do **not** merge Claude rows into the Study 1 `results/master_trials.csv` without an explicit `--include-claude` flag.
- Study 1 reproducibility must remain the default.

---

## Manuscript impact

**Implemented (2026-06-26).** A **Cross-provider robustness on a second model** subsection was added to Results (`sec:results-robustness`) with Table `tab:robustness`. Limitations updated (`sec:lim-model`).

Framing follows the audit-of-assumptions narrative:

- Tests whether the **limit results** (dissent preservation, neutral anchoring) hold on Claude Haiku 4.5
- Does **not** claim full cross-model replication of deliberation gains (RQ1 not tested on Claude)
- Notes reduced scope: one additional model, two benchmarks, debate architectures only, rep=1
- Does not compare token efficiency across providers

---

## Risks

| Risk | Mitigation |
|------|------------|
| Tool schema overhead inflates token cost | Canary cost estimate; log per-call tokens |
| Tool `input_schema` incompatible with nested Pydantic models (e.g. Knight-Knave `final_mapping`) | Canary validates all schemas; unit tests per benchmark |
| Output field mismatch vs OpenAI structured outputs | Map `tool_use.input` → existing Pydantic models; do not change normalizers |
| Normalizer failures on valid-but-differently-formatted Claude outputs | Log `normalizable`; preserve raw tool input; record failures explicitly |
| Timeout / retry behaviour differs from OpenAI | Reuse existing retry policy where possible; log `retry_count` |
| Cost overrun on 7,875 API calls | Canary-based projection; require explicit full-run approval; **full run aborted; reduced mode used instead** |
| Model-dependent reversal of conclusions | Pre-register as robustness question; report reversals explicitly without over-claiming |
| Prompt adaptation changes protocol semantics | Only adapter layer changes (tool wrapper); debate prompts and anchor framing unchanged |
| Free-text JSON fallback masks tool-use failures | Fallback is non-primary; log `structured_output_path` |
| Canary rows leak into main analysis | Hard filter on `run_kind` / directory / `spec_id` |
| GPT matched-subset baseline copied from wrong aggregate | Recompute discriminative GPT subset from logs in Stage 4 |

---

## Acceptance criteria

- [x] Spec 017 file exists at `docs/specs/017_claude_haiku_45_cross_provider_robustness_replication.md`
- [x] Implementation approved and completed (Stages 1–2, reduced run, Stage 4)
- [x] Smoke-test results summarized
- [x] Model ID is dated and exact: `claude-haiku-4-5-20251001`
- [x] Trial counts: 48 canary; 210 reduced main-contrast (full 1260 **not** completed)
- [x] Canary and aborted-partial exclusion rules explicit
- [x] Forced tool-use structured output required and verified (100% `tool_use` on reduced run)
- [x] Token logging 100% coverage on reduced run
- [x] API key handling secure and environment-only
- [x] Risks listed
- [x] Manuscript robustness subsection added
- [x] Gated approvals followed: spec → canary → reduced run → Stage 4 → manuscript
- [ ] Full 1260-trial replication — **cancelled / not planned**
- [ ] Claude baselines for RQ1 — **not run**

---

## Files changed during implementation

| File | Status |
|------|--------|
| `docs/specs/017_claude_haiku_45_cross_provider_robustness_replication.md` | Updated (this spec) |
| `requirements.txt` | Added `anthropic==0.84.0` |
| `src/llm/anthropic_client.py` | Created |
| `src/llm/client.py` | Provider dispatch |
| `src/llm/token_aggregation.py`, runners | Anthropic routing |
| `src/experiments/run_claude_replication.py` | Canary + full + `--reduced-main-contrast` |
| `src/experiments/claude_replication_validation.py` | Validation, reports, cost projection |
| `src/analysis/study2_claude_consolidation.py` | Stage 4 consolidation |
| `src/tests/test_anthropic_client.py` | Created |
| `src/tests/test_claude_replication_runner.py` | Extended |
| `src/tests/test_study2_claude_consolidation.py` | Created |
| `docs/runs/study2_claude_replication_canary_001.md` | Canary run log |
| `docs/runs/study2_claude_replication_reduced_main_contrast_001.md` | Reduced run log |
| `docs/runs/study2_claude_replication_aborted_cost_calibration_001.md` | Aborted full-run note |
| `docs/analysis/study2_claude_replication_report.md` | Stage 4 analysis summary |
| `docs/analysis/post_rerun_paper_framing.md` | Audit framing + Claude robustness guide |
| `paper-sot1/paper/main.tex` | Robustness subsection + limitations |
| `.gitignore` | `!results/study2_claude/` exception |
| `data/runs/study2_claude_replication_canary/*.jsonl` | Committed |
| `data/runs/study2_claude_replication_reduced_main_contrast/*.jsonl` | Committed |
| `data/runs/study2_claude_replication_aborted_cost_calibration/*.jsonl` | Committed (cost calibration only) |
| `results/study2_claude/**` | Committed CSV tables |
| `docs/runs/study2_claude_replication_full_001.md` | **Not created** (full run incomplete) |

### Must NOT change (without separate spec)

| File / area | Reason |
|-------------|--------|
| `data/runs/study1_*` raw logs | Primary Study 1 record |
| BBH benchmarks / prompts / normalizers | Out of scope |
| New architectures | Out of scope |

---

## What required explicit approval

| Step | Status |
|------|--------|
| Save this spec | Done |
| Stage 1 implementation | Done |
| Stage 2 canary API calls | Done |
| Stage 3 full replication (1260 trials) | Started; **aborted** at 176 trials |
| Stage 3b reduced main-contrast (210 trials) | Done |
| Stage 4 consolidation and analysis | Done |
| Manuscript robustness subsection | Done |
| Optional: Claude baselines for RQ1 | **Not approved / not run** |
| Optional: rerun full 1260-trial replication | **Not planned** |
