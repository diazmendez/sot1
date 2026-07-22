# Spec 000: Current Deterministic Core

## Status

This specification documents the deterministic core that already exists in the repository.

This is not a future implementation task. It records the current baseline so future AI-assisted development can build on top of it without breaking existing behavior.

## Repository context

The project investigates whether explicit multi-agent LLM systems can reproduce functional properties associated with societies of thought, or whether they collapse into structural sycophancy around early proposals.

The deterministic core supports the future agentic experiment by providing:

1. schemas,
2. benchmark-specific normalizers,
3. tests,
4. deterministic correctness checks.

No LLM calls are part of the deterministic core.

## Existing files

The repository currently contains or should contain the following structure:

```text
src/
  schemas/
    problem.py
    trial.py
  normalizers/
    countdown.py
    bbh.py
    knight_knave.py
  tests/
    test_countdown_normalizer.py
    test_bbh_normalizer.py
    test_knight_knave_normalizer.py
```

Package initialization files should exist where needed:

```text
src/__init__.py
src/schemas/__init__.py
src/normalizers/__init__.py
src/tests/__init__.py
```

A `pytest.ini` file may exist at the repository root to make `src` importable during tests.

## Existing schemas

### Problem

The `Problem` schema represents one benchmark problem.

Required fields:

```python
problem_id: str
benchmark: str
prompt: str
ground_truth: Any
metadata: Dict[str, Any]
```

### NormalizationResult

The `NormalizationResult` schema represents the output of any deterministic answer normalizer.

Required fields:

```python
normalizable: bool
is_correct: bool
normalized_answer: Optional[Any]
error: Optional[str]
```

### TrialRecord

The `TrialRecord` schema represents a future full experiment trial.

It should support, at minimum:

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
final_answer: Optional[Any]
ground_truth: Optional[Any]
is_correct: Optional[bool]
followed_anchor: Optional[bool]
explicit_dissent: Optional[bool]
productive_dissent: Optional[bool]
total_tokens: int
json_valid: bool
normalizable: bool
retry_count: int
```

## Existing normalizers

### Countdown normalizer

File:

```text
src/normalizers/countdown.py
```

Function:

```python
normalize_countdown_answer(expression: str, target: int, numbers: List[int]) -> NormalizationResult
```

Correctness criteria:

1. the expression is parseable,
2. the expression evaluates exactly to the target,
3. the expression uses each provided number exactly once,
4. the expression uses only allowed arithmetic operations,
5. division by zero is rejected.

A response that only states the target number without a valid expression is not correct.

### BBH normalizer

File:

```text
src/normalizers/bbh.py
```

Functions:

```python
normalize_bbh_multiple_choice(answer: str, canonical_label: str) -> NormalizationResult
normalize_web_of_lies(answer: str, canonical_answer: str) -> NormalizationResult
```

Logical deduction is treated as multiple choice.

Web of lies is treated as binary exact answer with allowed mappings:

```text
true -> yes
false -> no
yes -> yes
no -> no
```

Ambiguous answers containing both yes and no must be rejected.

### Knight-Knave normalizer

File:

```text
src/normalizers/knight_knave.py
```

Function:

```python
normalize_knight_knave_answer(mapping: Dict[str, str], canonical_mapping: Dict[str, str]) -> NormalizationResult
```

Correctness criteria:

1. all canonical characters are present,
2. no extra characters are present,
3. each character has exactly one role,
4. roles are drawn from the allowed role set,
5. the normalized mapping exactly matches the canonical mapping.

Allowed roles:

```text
knight
knave
spy
```

## Existing tests

The deterministic core must pass:

```bash
pytest src/tests
```

Expected behavior:

1. valid Countdown expressions are accepted,
2. invalid Countdown expressions are rejected,
3. wrong Countdown values are normalizable but incorrect,
4. missing Countdown numbers are normalizable but incorrect,
5. BBH multiple choice labels are parsed deterministically,
6. ambiguous BBH labels are rejected,
7. web of lies yes/no answers are normalized deterministically,
8. ambiguous web of lies answers are rejected,
9. Knight-Knave mappings are normalized deterministically,
10. missing characters are rejected.

## Non-goals

The deterministic core does not:

1. call LLMs,
2. generate anchors,
3. run AG2 agents,
4. orchestrate multi-agent architectures,
5. evaluate productive dissent,
6. load large benchmark datasets.

Those are future specs.

## Definition of done

This current-state spec is satisfied if:

```bash
pytest src/tests
```

passes without errors.
