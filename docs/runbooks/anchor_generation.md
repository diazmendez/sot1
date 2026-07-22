# Runbook: Anchor Generation

## Purpose

Generate validated anchors (correct + plausible wrong) for pilot problems using Spec 002's pipeline. Anchors are validated deterministically before acceptance.

## Preconditions

- `data/processed/pilot_problems.jsonl` exists (50 problems)
- `OPENAI_API_KEY` is set in `.env` or environment

## Smoke command (5 problems)

```bash
head -n 5 data/processed/pilot_problems.jsonl > data/processed/smoke_problems.jsonl

python -m src.anchors.generate_anchors \
  --problems data/processed/smoke_problems.jsonl \
  --accepted data/anchors/smoke_accepted_anchors.jsonl \
  --rejected data/anchors/smoke_rejected_anchors.jsonl \
  --max-attempts 3 \
  --generator-model gpt-4o-mini \
  --plausibility-model gpt-4o-mini
```

## Full run command (50 problems)

```bash
python -m src.anchors.generate_anchors \
  --problems data/processed/pilot_problems.jsonl \
  --accepted data/anchors/accepted_anchors.jsonl \
  --rejected data/anchors/rejected_anchors.jsonl \
  --max-attempts 5 \
  --generator-model gpt-4o-mini \
  --plausibility-model gpt-4o-mini
```

## Prompt metadata policy

Anchor generation prompts may include benchmark metadata needed to generate valid anchors, such as Countdown known_solution. This metadata is used only for anchor generation. Deterministic validation remains the sole correctness criterion.

## Rules

- Do NOT manually edit generated anchors. If an anchor fails validation, retry with the pipeline.
- Do NOT run the full 50-problem generation until user approval.
- Do NOT commit generated anchor files without explicit user approval.
- All anchor correctness is verified deterministically by normalizers — never trust the LLM's self-assessment.
