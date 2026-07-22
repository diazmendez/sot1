# Study 2 Claude Replication — Aborted Cost-Calibration Run

**Status:** ABORTED (not a completed full replication)  
**Date stopped:** 2026-06-25  
**Reason:** Cost exceeded acceptable scope (~$5 USD on Anthropic dashboard at ~14% progress; full run projected too expensive).

## Run identity

| Field | Value |
|-------|-------|
| Spec | `docs/specs/017_claude_haiku_45_cross_provider_robustness_replication.md` |
| Model | `claude-haiku-4-5-20251001` |
| Planned trials | 1260 |
| Completed trials | 176 (13.97%) |
| `run_kind` | `full` (partial; do **not** treat as completed replication) |
| JSONL | `data/runs/study2_claude_replication_aborted_cost_calibration/study2_claude_full_20260625_183433.jsonl` |
| Full report | **Not generated** (`docs/runs/study2_claude_replication_full_001.md` does not exist) |

## Last completed trial

- **Problem:** `countdown_0005`
- **Architecture:** `dissent_preserving_v2` (runner: `dissent_preserving`)
- **Anchor:** `private_wrong_anchor`
- **Repetition:** 2
- **Correct:** True
- **Progress index:** 176/1260

## Token totals (from partial JSONL)

| Metric | Value |
|--------|-------|
| Input tokens | 1,344,825 |
| Output tokens | 403,776 |
| Total tokens | 1,748,601 |
| Rows with token data | 176/176 |

## API calls (partial)

| Metric | Value |
|--------|-------|
| API calls | 1,077 |
| Planned full-run API calls | 7,875 |

Computed via `count_api_calls_for_rows()` on the partial JSONL.

## Cost notes

- **Anthropic dashboard (user-reported at stop):** ~$5 USD for this partial run.
- **Linear projection to 1260 trials:** ~$36 USD at the same per-trial rate (176 → 1260 scaling).
- **Token-linear projection:** ~12.5M tokens if scaled to full run (from 1.75M at 176 trials).

This run is retained for **cost calibration only**. It must not be merged into main Study 2 analyses or cited as a completed cross-provider replication.

## Stop procedure

Process `python -m src.experiments.run_claude_replication` was sent SIGTERM; no further API calls were made after stop. Partial JSONL was moved from `data/runs/study2_claude_replication/` to this aborted directory; the JSONL file was not deleted.
