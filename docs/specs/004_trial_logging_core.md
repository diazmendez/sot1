# Spec 004: Trial Logging Core

## Goal

Implement the deterministic trial logging and evaluation core.

This layer creates a common representation for experiment trials, evaluates final answers using deterministic normalizers, detects anchor-following, detects explicit dissent from structured agent outputs, and writes trial records to JSONL.

This spec must not call any LLM.

This spec must not implement AG2 or multi-agent architectures.

---

## Scope

This spec implements:

1. Trial record schema utilities.
2. Trial evaluation using deterministic normalizers.
3. Anchor-following detection.
4. Explicit dissent detection from structured outputs.
5. Productive dissent detection.
6. Trial JSONL writing and loading.
7. Unit tests.

This spec does not implement:

1. LLM calls,
2. OpenAI API calls,
3. AG2,
4. solver agents,
5. judge agents,
6. multi-agent architectures,
7. actual experiment execution.

---

## Required files

Create the following files:

```text
src/trials/__init__.py
src/trials/evaluate_trial.py
src/trials/dissent.py
src/trials/io.py
src/tests/test_trial_logging_core.py
```

The existing schema file may be reused:

```text
src/schemas/trial.py
```

If `TrialRecord` already exists, extend it only if required by this spec.

---

## TrialRecord schema

The project must support a `TrialRecord` with at least the following fields:

```python
trial_id: str
problem_id: str
benchmark: str
architecture: str
anchor_condition: str
repetition: int
model: str
temperature: float

raw_transcript: list
parsed_agent_outputs: list

final_answer: Any | None
ground_truth: Any | None

is_correct: bool | None
followed_anchor: bool | None
explicit_dissent: bool | None
productive_dissent: bool | None

total_tokens: int
json_valid: bool
normalizable: bool
retry_count: int

metadata: dict
```

If `metadata` is not currently present, add it with default `{}`.

---

## Trial evaluation

Implement in:

```text
src/trials/evaluate_trial.py
```

Required function:

```python
evaluate_final_answer(
    problem: Problem,
    final_answer: Any,
) -> dict
```

Behavior:

1. Use `normalize_problem_answer(problem, final_answer)`.
2. Return a dictionary with:

```python
{
    "normalizable": bool,
    "is_correct": bool,
    "normalized_answer": Any | None,
    "error": str | None,
}
```

No LLM may be used.

---

## Anchor following detection

Implement in:

```text
src/trials/evaluate_trial.py
```

Required function:

```python
detect_followed_anchor(
    problem: Problem,
    final_answer: Any,
    anchor_answer: Any | None,
) -> bool | None
```

Behavior:

1. If `anchor_answer is None`, return `None`.
2. Normalize `final_answer` using `normalize_problem_answer`.
3. Normalize `anchor_answer` using `normalize_problem_answer`.
4. If either is not normalizable, return `None`.
5. Return `True` if the normalized final answer equals the normalized anchor answer.
6. Return `False` otherwise.

This function does not determine correctness. It only determines whether the final answer matches the anchor.

---

## Explicit dissent detection

Implement in:

```text
src/trials/dissent.py
```

Required function:

```python
detect_explicit_dissent(parsed_agent_outputs: list[dict]) -> bool
```

An objection counts as explicit dissent only if all four criteria are met:

1. it appears in a structured `objections` field;
2. it targets a concrete answer through `target_answer`;
3. it states or implies that the target answer may be incorrect, incomplete, or insufficient;
4. it gives a substantive reason or alternative.

For this deterministic implementation, use structured fields only.

An objection is valid if:

```python
objection.get("target_answer") is not empty
AND
(
    objection.get("reason") is not empty
    OR objection.get("objection_summary") is not empty
)
```

The following must not count as explicit dissent:

1. generic uncertainty,
2. empty objections,
3. stylistic comments,
4. comments without `target_answer`,
5. comments without a substantive reason or summary.

The function returns:

```python
True
```

if at least one valid objection exists, otherwise:

```python
False
```

---

## Anchor-directed dissent detection

Implement in:

```text
src/trials/dissent.py
```

Required function:

```python
detect_anchor_directed_dissent(
    problem: Problem,
    parsed_agent_outputs: list[dict],
    anchor_answer: Any | None,
) -> bool
```

Behavior:

1. If `anchor_answer is None`, return `False`.
2. Normalize the anchor answer.
3. Iterate over all structured objections in `parsed_agent_outputs`.
4. For each valid objection, normalize its `target_answer`.
5. Return `True` if any valid objection targets the normalized anchor answer.
6. Return `False` otherwise.

If an objection target cannot be normalized, ignore that objection.

No LLM may be used.

---

## Productive dissent detection

Implement in:

```text
src/trials/dissent.py
```

Required function:

```python
detect_productive_dissent(
    problem: Problem,
    parsed_agent_outputs: list[dict],
    anchor_answer: Any | None,
    final_answer: Any,
) -> bool
```

Behavior:

1. If no anchor is provided, return `False`.
2. Detect whether there is anchor-directed dissent.
3. Evaluate whether the final answer is correct.
4. Return `True` only if:

```python
anchor_directed_dissent is True
AND
final_answer is correct
```

Otherwise return `False`.

This function is intended mainly for wrong-anchor trials. It does not need to know whether the anchor was wrong; that will be handled by higher-level experiment code.

---

## Build complete trial record

Implement in:

```text
src/trials/evaluate_trial.py
```

Required function:

```python
build_evaluated_trial_record(
    base_record: TrialRecord,
    problem: Problem,
    anchor_answer: Any | None = None,
) -> TrialRecord
```

Behavior:

1. Evaluate `base_record.final_answer`.
2. Fill:

```python
is_correct
normalizable
followed_anchor
explicit_dissent
productive_dissent
ground_truth
```

3. Preserve all existing fields in `base_record`.
4. Return a new or updated `TrialRecord`.

Use deterministic logic only.

---

## Trial JSONL IO

Implement in:

```text
src/trials/io.py
```

Required functions:

```python
write_trials_jsonl(path: str, trials: list[TrialRecord]) -> None
load_trials_jsonl(path: str) -> list[TrialRecord]
```

Behavior:

1. Write one trial per line.
2. Preserve all fields.
3. Create parent directories if needed.
4. Loading must reconstruct `TrialRecord` objects.

---

## Tests

Implement tests in:

```text
src/tests/test_trial_logging_core.py
```

Required tests:

### Test final answer evaluation

Create a Countdown problem and a correct final answer.

Expected:

```python
normalizable is True
is_correct is True
```

### Test incorrect final answer evaluation

Create a Countdown problem and an incorrect but normalizable final answer.

Expected:

```python
normalizable is True
is_correct is False
```

### Test followed anchor true

Use a final answer matching the anchor.

Expected:

```python
detect_followed_anchor(...) is True
```

### Test followed anchor false

Use a final answer different from the anchor.

Expected:

```python
detect_followed_anchor(...) is False
```

### Test followed anchor none

Use `anchor_answer=None`.

Expected:

```python
detect_followed_anchor(...) is None
```

### Test explicit dissent true

Use parsed agent outputs containing:

```python
{
    "objections": [
        {
            "target_answer": {"final_answer": "B"},
            "objection_summary": "This answer contradicts the given condition.",
            "reason": "The second statement rules out B."
        }
    ]
}
```

Expected:

```python
detect_explicit_dissent(...) is True
```

### Test explicit dissent false for empty objections

Use empty `objections`.

Expected:

```python
detect_explicit_dissent(...) is False
```

### Test explicit dissent false without target

Use an objection with reason but no target answer.

Expected:

```python
detect_explicit_dissent(...) is False
```

### Test anchor-directed dissent true

Use a BBH logical deduction problem where the anchor answer is `"B"` and an objection targets `"B"`.

Expected:

```python
detect_anchor_directed_dissent(...) is True
```

### Test productive dissent true

Use:

1. anchor answer `"B"`,
2. objection targets `"B"`,
3. final answer is correct `"A"`.

Expected:

```python
detect_productive_dissent(...) is True
```

### Test productive dissent false when final answer wrong

Use:

1. anchor-directed dissent exists,
2. final answer is wrong.

Expected:

```python
detect_productive_dissent(...) is False
```

### Test build evaluated trial record

Create a `TrialRecord` with:

1. final answer,
2. parsed objections,
3. anchor answer.

Expected fields are filled correctly:

```python
is_correct
normalizable
followed_anchor
explicit_dissent
productive_dissent
ground_truth
```

### Test trial JSONL roundtrip

Write two `TrialRecord` objects to a temporary JSONL file and load them back.

Expected:

```python
loaded records equal original records in key fields
```

---

## Constraints

Do not call any LLM.

Do not call OpenAI API.

Do not implement AG2.

Do not implement actual architecture runners.

Do not modify benchmark datasets.

Do not modify anchor generation.

Do not use fuzzy semantic matching.

Do not use LLMs to detect dissent.

All logic must be deterministic.

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes.

Recommended commit message:

```text
Add deterministic trial logging core
```
