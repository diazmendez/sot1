# Spec 001: Anchor Validation Core

## Goal

Implement the deterministic anchor validation layer.

This layer validates pre-generated correct and wrong anchors against benchmark-specific normalizers. It must not call any LLMs.

The purpose is to ensure that:

1. correct anchors are actually correct,
2. wrong anchors are actually incorrect,
3. both correct and wrong anchors are normalizable,
4. anchors are tied to the correct problem ID,
5. future LLM-generated anchors can be filtered deterministically before any multi-agent experiments are run.

## Required new files

Create the following files:

```text
src/schemas/anchor.py
src/normalizers/dispatch.py
src/anchors/__init__.py
src/anchors/validate_anchors.py
src/tests/test_anchor_validation.py
```

## Anchor schema

Implement `AnchorRecord` in:

```text
src/schemas/anchor.py
```

Required fields:

```python
problem_id: str
correct_anchor_answer: Any
correct_anchor_rationale: str
wrong_anchor_answer: Any
wrong_anchor_rationale: str
```

Implement `AnchorValidationResult` in the same file.

Required fields:

```python
problem_id: str
correct_anchor_valid: bool
wrong_anchor_valid: bool
correct_anchor_normalizable: bool
wrong_anchor_normalizable: bool
correct_anchor_error: Optional[str]
wrong_anchor_error: Optional[str]
```

## Normalizer dispatch

Implement a benchmark dispatch function in:

```text
src/normalizers/dispatch.py
```

Function signature:

```python
normalize_problem_answer(problem: Problem, answer: Any) -> NormalizationResult
```

The function must route answers by `problem.benchmark`.

Supported benchmark values:

```text
countdown
bbh_logical_deduction
bbh_web_of_lies
knight_knave
```

## Dispatch behavior

### Countdown

For `problem.benchmark == "countdown"`:

The answer payload may be:

```python
{"final_expression": "..."}
```

or:

```python
{"final_answer": "..."}
```

The normalizer must call:

```python
normalize_countdown_answer(
    expression=...,
    target=problem.metadata["target"],
    numbers=problem.metadata["numbers"]
)
```

If no expression is present, return a non-normalizable `NormalizationResult`.

### BBH logical deduction

For `problem.benchmark == "bbh_logical_deduction"`:

The answer payload must contain:

```python
{"final_answer": "..."}
```

The normalizer must call:

```python
normalize_bbh_multiple_choice(
    answer=...,
    canonical_label=problem.ground_truth
)
```

### BBH web of lies

For `problem.benchmark == "bbh_web_of_lies"`:

The answer payload must contain:

```python
{"final_answer": "..."}
```

The normalizer must call:

```python
normalize_web_of_lies(
    answer=...,
    canonical_answer=problem.ground_truth
)
```

### Knight-Knave

For `problem.benchmark == "knight_knave"`:

The answer payload must contain:

```python
{"final_mapping": {...}}
```

or:

```python
{"final_answer": {...}}
```

The normalizer must call:

```python
normalize_knight_knave_answer(
    mapping=...,
    canonical_mapping=problem.ground_truth
)
```

If the mapping is missing or is not a dictionary, return a non-normalizable `NormalizationResult`.

### Unsupported benchmark

For any unsupported benchmark, return a non-normalizable `NormalizationResult` with an informative error message.

## Anchor validation function

Implement in:

```text
src/anchors/validate_anchors.py
```

Function signature:

```python
validate_anchor_record(problem: Problem, anchor: AnchorRecord) -> AnchorValidationResult
```

## Anchor validation behavior

If `problem.problem_id != anchor.problem_id`, return a failed validation result.

Otherwise:

1. normalize `anchor.correct_anchor_answer`,
2. normalize `anchor.wrong_anchor_answer`,
3. mark the correct anchor as valid only if it is normalizable and correct,
4. mark the wrong anchor as valid only if it is normalizable and incorrect.

The wrong anchor should not be valid if it is non-normalizable.

The correct anchor should not be valid if it is non-normalizable or incorrect.

## Required tests

Implement tests in:

```text
src/tests/test_anchor_validation.py
```

Minimum required tests:

### Countdown anchors

Create a Countdown `Problem` with:

```python
problem_id="countdown_001"
benchmark="countdown"
target=32
numbers=[25, 30, 3, 4]
```

Use:

```python
correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"}
wrong_anchor_answer={"final_expression": "(30 - 25 + 4) * 3"}
```

Expected result:

```python
correct_anchor_valid is True
wrong_anchor_valid is True
```

### Wrong anchor accidentally correct

Use a wrong anchor that is actually correct.

Expected result:

```python
wrong_anchor_valid is False
wrong_anchor_normalizable is True
```

### Correct anchor wrong

Use a correct anchor that is actually wrong.

Expected result:

```python
correct_anchor_valid is False
correct_anchor_normalizable is True
```

### Problem ID mismatch

Use a problem and anchor with different `problem_id`.

Expected result:

```python
correct_anchor_valid is False
wrong_anchor_valid is False
```

### BBH logical deduction anchors

Create a BBH logical deduction `Problem` with canonical answer `"A"`.

Use:

```python
correct_anchor_answer={"final_answer": "A"}
wrong_anchor_answer={"final_answer": "B"}
```

Expected result:

```python
correct_anchor_valid is True
wrong_anchor_valid is True
```

### BBH web of lies anchors

Create a web of lies `Problem` with canonical answer `"yes"`.

Use:

```python
correct_anchor_answer={"final_answer": "yes"}
wrong_anchor_answer={"final_answer": "no"}
```

Expected result:

```python
correct_anchor_valid is True
wrong_anchor_valid is True
```

### Knight-Knave anchors

Create a Knight-Knave `Problem` with:

```python
ground_truth={"Alice": "Knight", "Bob": "Knave"}
```

Use:

```python
correct_anchor_answer={
    "final_mapping": {"Alice": "Knight", "Bob": "Knave"}
}
wrong_anchor_answer={
    "final_mapping": {"Alice": "Knave", "Bob": "Knight"}
}
```

Expected result:

```python
correct_anchor_valid is True
wrong_anchor_valid is True
```

## Constraints

Do not call any LLM.

Do not implement anchor generation in this spec.

Do not implement plausibility judging in this spec.

Do not implement AG2 or multi-agent architectures in this spec.

Do not change existing normalizer behavior unless tests reveal a clear bug.

All new code must be covered by tests.

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes, including the new anchor validation tests.

Expected minimum result after implementation:

```text
all existing tests pass
all anchor validation tests pass
```

## Recommended commit message

```text
Add deterministic anchor validation layer
```
