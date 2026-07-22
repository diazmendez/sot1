# Runbook: Baseline Runners

## Purpose

Run single_agent_cot and self_consistency baselines from Spec 005. These are the two non-conversational architectures that serve as controls for the multi-agent experiment.

## Preconditions

- `data/processed/pilot_problems.jsonl` exists (50 problems)
- `data/anchors/accepted_anchors.jsonl` exists (50 anchors)
- `OPENAI_API_KEY` is set in `.env` or environment

## Smoke command (5 problems, 2 conditions)

```bash
python -m src.runners.run_baselines \
  --problems data/processed/smoke_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_smoke_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Full pilot baseline command (50 problems, 4 conditions)

```bash
python -m src.runners.run_baselines \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_pilot_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_correct_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 3 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

## Rules

- Do NOT interpret smoke results as hypothesis tests. Smoke runs verify pipeline functionality, not research claims.
- Do NOT modify source code unless a real bug appears during a run.
- Do NOT commit generated trial files without explicit user approval.
- Do NOT run the full pilot without user approval.
