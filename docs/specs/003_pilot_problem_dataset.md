# Spec 003: Pilot Problem Dataset

## Goal

Create the pilot problem dataset used to generate anchors and later run the multi-agent experiment.

This spec creates a deterministic dataset builder that outputs:

```text
data/processed/pilot_problems.jsonl
```

The dataset must contain 50 problems:

```text
20 countdown
8 bbh_logical_deduction
7 bbh_web_of_lies
15 knight_knave
```

This spec must not call any LLM.

---

## Scope

This spec implements:

1. A deterministic pilot dataset builder.
2. Problem loaders or generators for the pilot benchmarks.
3. JSONL output using the existing `Problem` schema.
4. Tests confirming that the dataset has the required size, benchmark distribution, fields, and normalizability metadata.

This spec does not implement:

1. anchor generation,
2. AG2,
3. trial logging,
4. multi-agent architectures,
5. LLM calls,
6. model execution.

---

## Required files

Create the following files:

```text
src/benchmarks/__init__.py
src/benchmarks/countdown_loader.py
src/benchmarks/bbh_loader.py
src/benchmarks/knight_knave_loader.py
src/benchmarks/build_pilot_dataset.py
src/tests/test_pilot_problem_dataset.py
```

The output file must be created by the builder:

```text
data/processed/pilot_problems.jsonl
```

---

## Problem schema

Each problem must be serialized as one JSON object per line and must conform to:

```python
Problem
```

from:

```text
src/schemas/problem.py
```

Required fields:

```python
problem_id: str
benchmark: str
prompt: str
ground_truth: Any
metadata: dict
```

---

## Benchmark distribution

The generated pilot dataset must contain exactly:

```text
20 countdown
8 bbh_logical_deduction
7 bbh_web_of_lies
15 knight_knave
```

Total:

```text
50 problems
```

---

## Problem ID rules

Problem IDs must be unique.

Recommended format:

```text
countdown_0001
bbh_logical_deduction_0001
bbh_web_of_lies_0001
knight_knave_0001
```

IDs must be deterministic across runs.

---

## Countdown problems

Implement in:

```text
src/benchmarks/countdown_loader.py
```

Required function:

```python
load_countdown_pilot_problems() -> list[Problem]
```

It must return exactly 20 problems.

Each Countdown problem must have:

```python
benchmark="countdown"
ground_truth=<target integer>
metadata={
    "target": <target integer>,
    "numbers": [<int>, <int>, <int>, <int>],
    "known_solution": "<valid expression>"
}
```

The prompt must clearly ask the model to use the provided numbers exactly once and allowed arithmetic operations to reach the target.

Example prompt:

```text
Use the numbers 25, 30, 3, and 4 exactly once with +, -, *, /, and parentheses to make 32. Return only the final JSON format requested by the system.
```

Each `known_solution` must be valid according to the existing Countdown normalizer.

The 20 problems may be manually specified. They must be deterministic and should vary in difficulty.

---

## BBH logical deduction problems

Implement in:

```text
src/benchmarks/bbh_loader.py
```

Required functions:

```python
load_bbh_logical_deduction_pilot_problems() -> list[Problem]
load_bbh_web_of_lies_pilot_problems() -> list[Problem]
```

The logical deduction loader must return exactly 8 problems.

Each logical deduction problem must have:

```python
benchmark="bbh_logical_deduction"
ground_truth="A" | "B" | "C" | "D"
metadata={
    "answer_type": "multiple_choice",
    "options": {
        "A": "...",
        "B": "...",
        "C": "...",
        "D": "..."
    }
}
```

The prompt must include the options explicitly.

The canonical answer must be one of the option labels.

The problems may be manually specified if no raw BBH dataset is available.

---

## BBH web of lies problems

The web of lies loader must return exactly 7 problems.

Each web of lies problem must have:

```python
benchmark="bbh_web_of_lies"
ground_truth="yes" | "no"
metadata={
    "answer_type": "binary",
    "allowed_answers": ["yes", "no"]
}
```

The prompt must clearly ask for a yes/no answer.

The problems may be manually specified if no raw BBH dataset is available.

---

## Knight-Knave problems

Implement in:

```text
src/benchmarks/knight_knave_loader.py
```

Required function:

```python
load_knight_knave_pilot_problems() -> list[Problem]
```

It must return exactly 15 problems.

Each Knight-Knave problem must have:

```python
benchmark="knight_knave"
ground_truth={
    "<Name1>": "Knight" | "Knave" | "Spy",
    "<Name2>": "Knight" | "Knave" | "Spy"
}
metadata={
    "characters": ["<Name1>", "<Name2>"],
    "allowed_roles": ["Knight", "Knave", "Spy"]
}
```

For two-character classic problems, use only `Knight` and `Knave`.

For optional harder problems, `Spy` may be included, but only if the canonical mapping is unambiguous.

The prompt must explicitly define:

```text
Knights always tell the truth.
Knaves always lie.
Spies may either tell the truth or lie.
```

Only include `Spy` in the prompt if the problem actually uses the `Spy` role.

Each problem must have a unique deterministic solution.

The problems may be manually specified.

---

## Build script

Implement in:

```text
src/benchmarks/build_pilot_dataset.py
```

Required function:

```python
build_pilot_dataset() -> list[Problem]
```

Behavior:

1. load Countdown pilot problems,
2. load BBH logical deduction pilot problems,
3. load BBH web of lies pilot problems,
4. load Knight-Knave pilot problems,
5. validate expected counts,
6. validate unique problem IDs,
7. write JSONL output to `data/processed/pilot_problems.jsonl`,
8. return the full list of `Problem` objects.

Also implement a CLI entrypoint:

```bash
python -m src.benchmarks.build_pilot_dataset
```

The CLI must:

1. build the dataset,
2. write `data/processed/pilot_problems.jsonl`,
3. print a short summary by benchmark.

---

## Dataset validation

The builder must validate:

1. total number of problems is 50,
2. benchmark counts match the required distribution,
3. all problem IDs are unique,
4. all prompts are non-empty,
5. all benchmark values are supported by `normalize_problem_answer`,
6. Countdown `known_solution` is correct according to the Countdown normalizer,
7. BBH ground truths are valid labels or yes/no values,
8. Knight-Knave ground truth roles are allowed.

If validation fails, the builder must raise a clear exception.

---

## Tests

Implement tests in:

```text
src/tests/test_pilot_problem_dataset.py
```

Required tests:

### Test build count

`build_pilot_dataset()` returns exactly 50 problems.

### Test benchmark distribution

The dataset contains exactly:

```python
{
    "countdown": 20,
    "bbh_logical_deduction": 8,
    "bbh_web_of_lies": 7,
    "knight_knave": 15,
}
```

### Test unique IDs

All `problem_id` values are unique.

### Test required fields

Every problem has:

```python
problem_id
benchmark
prompt
ground_truth
metadata
```

Every prompt is non-empty.

### Test Countdown known solutions

For every Countdown problem, `metadata["known_solution"]` must be correct according to the Countdown normalizer.

### Test dispatch support

For each problem, the benchmark must be supported by `normalize_problem_answer`.

This may be tested by passing a known correct answer derived from each problem’s ground truth or metadata.

### Test CLI

Running:

```bash
python -m src.benchmarks.build_pilot_dataset
```

must create:

```text
data/processed/pilot_problems.jsonl
```

and exit without error.

---

## Constraints

Do not call any LLM.

Do not download datasets from the internet.

Do not implement AG2.

Do not implement trial logging.

Do not generate anchors in this spec.

Do not rely on randomness.

The dataset must be deterministic across runs.

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes, and:

```bash
python -m src.benchmarks.build_pilot_dataset
```

creates:

```text
data/processed/pilot_problems.jsonl
```

with exactly 50 problems.

Recommended commit message:

```text
Add deterministic pilot problem dataset
```
