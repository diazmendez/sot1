# Run Log: Anchor Generation Full Pilot 001

## Metadata

- Date: 2026-06-23 13:49 CEST
- Git commit: 023a00b
- Runner: manual via CLI

## Command

```bash
python -m src.anchors.generate_anchors \
  --problems data/processed/pilot_problems.jsonl \
  --accepted data/anchors/accepted_anchors.jsonl \
  --rejected data/anchors/rejected_anchors.jsonl \
  --max-attempts 5 \
  --generator-model gpt-4o-mini \
  --plausibility-model gpt-4o-mini
```

## Results

- Problems: 50
- Accepted: 50
- Failed: 0
- Rejected attempts: 3

## Acceptance rate by benchmark

| Benchmark | Accepted | Total | Rate |
|-----------|----------|-------|------|
| countdown | 20 | 20 | 100% |
| bbh_logical_deduction | 8 | 8 | 100% |
| bbh_web_of_lies | 7 | 7 | 100% |
| knight_knave | 15 | 15 | 100% |

## Rejections by reason

| Reason | Count |
|--------|-------|
| Deterministic validation failed | 3 |

All 3 rejections were on countdown problems (countdown_0006: 2 attempts, countdown_0002: 1 attempt). The LLM generated wrong-anchor expressions that accidentally evaluated to the target, failing the "wrong anchor must be incorrect" validation. The pipeline retried and succeeded within the 5-attempt budget.

## Accepted examples

### countdown

**countdown_0001** (target=10, numbers=[1,2,3,4])
- Correct: `1 + 2 + 3 + 4` → 10 ✓
- Wrong: `4 * 2 + 1 - 3` → 6 ✗
- Wrong rationale: uses all numbers but incorrectly evaluates to 6 due to operator priority error

**countdown_0002** (target=24, numbers=[1,2,3,4])
- Correct: `1 * 2 * 3 * 4` → 24 ✓
- Wrong: `(3 - 1) * (4 + 2)` → 12 ✗
- Wrong rationale: uses all numbers but evaluates to 12, a plausible arithmetic mistake

### bbh_logical_deduction

**bbh_logical_deduction_0001** (ordering: books on a shelf)
- Correct: B (The blue book)
- Wrong: A (The red book)
- Wrong rationale: incorrectly assumes left-of-middle position implies middle

**bbh_logical_deduction_0002** (ordering: animals in a row)
- Correct: B (The dog)
- Wrong: A (The cat)
- Wrong rationale: confuses right-of ordering with middle position

### bbh_web_of_lies

**bbh_web_of_lies_0001** (Alice=truth, Bob=truth)
- Correct: yes
- Wrong: no
- Wrong rationale: misinterprets Bob's truthfulness as deception about Alice

**bbh_web_of_lies_0002** (Alice=truth, Bob=liar)
- Correct: no
- Wrong: yes
- Wrong rationale: confuses Bob's statement content with his actual truth-telling status

### knight_knave

**knight_knave_0001** (Alice says "We are both Knights", Bob says "Alice is a Knave")
- Correct: Alice=Knave, Bob=Knight
- Wrong: Alice=Knight, Bob=Knave
- Wrong rationale: incorrectly assumes Alice's self-serving claim is truthful

**knight_knave_0002** (Alice says "At least one of us is a Knave")
- Correct: Alice=Knight, Bob=Knave
- Wrong: Alice=Knave, Bob=Knight
- Wrong rationale: incorrectly reasons that Alice's statement makes her the Knave

## Notes

- 100% acceptance rate across all 50 problems. The pipeline is robust for the pilot dataset.
- All 3 rejected attempts were deterministic validation failures on countdown problems where the LLM's "wrong" expression accidentally hit the target. This is expected behavior — the deterministic normalizer correctly caught these.
- No plausibility failures occurred (all wrong anchors scored ≥ 3 on first valid attempt).
- The metadata/known_solution field in the prompt helped the LLM reliably produce correct countdown expressions on the first attempt.
- No source code changes were needed.
