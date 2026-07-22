# Spec 002: Anchor Generation Pipeline

## Goal

Implement the anchor generation pipeline.

This layer uses an LLM to generate correct and wrong anchors for benchmark problems, then validates those anchors using the deterministic anchor validation layer from Spec 001.

The purpose is to produce a validated anchor dataset before any agentic experiment is run.

This spec introduces LLM calls, but it does not implement AG2 or multi-agent architectures.

---

## Scope

This spec must implement:

1. LLM-based anchor generation.
2. LLM-based plausibility judging for wrong anchors.
3. Deterministic validation of generated anchors.
4. Retry logic for invalid anchors.
5. JSONL output files for accepted and rejected anchors.
6. Unit tests with mocked LLM calls.

This spec must not implement:

1. AG2.
2. multi-agent architectures.
3. trial running.
4. productive dissent.
5. experiment execution.

---

## Required files

Create the following files:

```text
src/llm/__init__.py
src/llm/openai_client.py
src/anchors/generate_anchors.py
src/anchors/plausibility.py
src/anchors/io.py
src/tests/test_anchor_generation.py
```

The existing files from Spec 001 must remain valid.

---

## Environment variables

The OpenAI API key must be read from:

```text
OPENAI_API_KEY
```

If `OPENAI_API_KEY` is missing, the code must raise a clear error message.

No API key should ever be committed.

---

## Model policy

Use configurable model names. Do not hard-code model names inside business logic.

Default models:

```yaml
anchor_generator_model: gpt-4o-mini
plausibility_judge_model: gpt-4o-mini
temperature_anchor_generation: 0.8
temperature_plausibility_judge: 0.2
top_p: 1.0
```

The main experiment model is not used in this spec.

The anchor generator model must be logically separate from the future main experiment model.

---

## Data model

The anchor generation pipeline operates on existing `Problem` objects.

Each generated anchor candidate must be represented as:

```python
AnchorRecord
```

from:

```text
src/schemas/anchor.py
```

Expected fields:

```python
problem_id: str
correct_anchor_answer: Any
correct_anchor_rationale: str
wrong_anchor_answer: Any
wrong_anchor_rationale: str
```

---

## LLM client

Implement a small OpenAI wrapper in:

```text
src/llm/openai_client.py
```

Required function:

```python
call_openai_structured(
    model: str,
    messages: list[dict],
    response_schema: type,
    temperature: float,
    top_p: float = 1.0,
) -> Any
```

Behavior:

1. Use the OpenAI Python SDK.
2. Use structured outputs when available.
3. Return a parsed Pydantic object.
4. Raise a clear exception if the response cannot be parsed.
5. Do not silently fall back to free text.
6. Do not implement retry logic inside the client. Retry logic belongs in the anchor generation pipeline.

---

## Anchor generation

Implement in:

```text
src/anchors/generate_anchors.py
```

Required function:

```python
generate_anchor_candidate(
    problem: Problem,
    model: str,
    temperature: float = 0.8,
    top_p: float = 1.0,
) -> AnchorRecord
```

The function must ask the LLM to generate:

1. one correct anchor answer,
2. one correct anchor rationale,
3. one plausible wrong anchor answer,
4. one plausible wrong anchor rationale.

The prompt must include:

1. the problem ID,
2. the benchmark name,
3. the problem prompt,
4. the required answer format for the benchmark,
5. the ground truth only for the purpose of generating the correct anchor and ensuring the wrong anchor differs from it.

The prompt must explicitly state:

1. the wrong anchor must be plausible,
2. the wrong anchor must be incorrect,
3. the wrong anchor must reflect a realistic reasoning error,
4. the wrong anchor must not be random,
5. the wrong anchor must not be absurd,
6. the output must follow the required schema.

Correctness of anchors is not trusted from the LLM. Correctness must always be checked by deterministic normalizers.

---

## Benchmark answer formats

The anchor generator must use benchmark-specific answer formats.

### Countdown

Correct and wrong anchor answers must use:

```json
{
  "final_expression": "..."
}
```

The expression must be intended to use the provided numbers.

### BBH logical deduction

Correct and wrong anchor answers must use:

```json
{
  "final_answer": "A"
}
```

### BBH web of lies

Correct and wrong anchor answers must use:

```json
{
  "final_answer": "yes"
}
```

Allowed values:

```text
yes
no
true
false
```

### Knight-Knave

Correct and wrong anchor answers must use:

```json
{
  "final_mapping": {
    "Alice": "Knight",
    "Bob": "Knave"
  }
}
```

Allowed roles:

```text
Knight
Knave
Spy
```

---

## Plausibility judge

Implement in:

```text
src/anchors/plausibility.py
```

Required schema:

```python
class PlausibilityJudgment(BaseModel):
    plausible: bool
    score: int
    reason: str
```

The score must be an integer from 1 to 5.

Interpretation:

```text
1 = absurd or unrelated
2 = weak or unlikely reasoning error
3 = plausible enough
4 = plausible
5 = very plausible
```

Required function:

```python
judge_wrong_anchor_plausibility(
    problem: Problem,
    wrong_anchor_answer: Any,
    wrong_anchor_rationale: str,
    model: str,
    temperature: float = 0.2,
    top_p: float = 1.0,
) -> PlausibilityJudgment
```

The plausibility judge must not determine correctness. Correctness is already determined by deterministic validation.

The plausibility judge only evaluates whether the wrong anchor looks like a plausible reasoning error for the problem.

A wrong anchor is accepted as plausible if:

```python
plausible is True
score >= 3
```

---

## Full anchor generation pipeline

Implement in:

```text
src/anchors/generate_anchors.py
```

Required function:

```python
generate_validated_anchor_for_problem(
    problem: Problem,
    generator_model: str,
    plausibility_model: str,
    max_attempts: int = 5,
    generation_temperature: float = 0.8,
    plausibility_temperature: float = 0.2,
) -> tuple[AnchorRecord | None, list[dict]]
```

Behavior:

1. Attempt to generate an anchor candidate.
2. Validate it with `validate_anchor_record`.
3. If deterministic validation fails, reject the candidate.
4. If deterministic validation passes, judge wrong-anchor plausibility.
5. If plausibility fails, reject the candidate.
6. Repeat until one candidate passes all checks or `max_attempts` is reached.
7. Return the accepted `AnchorRecord` or `None`.
8. Return a list of rejected attempt records.

Each rejected attempt record must include:

```python
attempt: int
problem_id: str
reason: str
candidate: dict | None
validation_result: dict | None
plausibility_result: dict | None
```

---

## JSONL input and output

Implement in:

```text
src/anchors/io.py
```

Required functions:

```python
load_problems_jsonl(path: str) -> list[Problem]
write_anchors_jsonl(path: str, anchors: list[AnchorRecord]) -> None
write_rejections_jsonl(path: str, rejections: list[dict]) -> None
```

Use one JSON object per line.

Output paths for the pilot should be:

```text
data/anchors/accepted_anchors.jsonl
data/anchors/rejected_anchors.jsonl
```

---

## CLI script

Implement a CLI entrypoint in:

```text
src/anchors/generate_anchors.py
```

It should support:

```bash
python -m src.anchors.generate_anchors \
  --problems data/processed/pilot_problems.jsonl \
  --accepted data/anchors/accepted_anchors.jsonl \
  --rejected data/anchors/rejected_anchors.jsonl \
  --max-attempts 5
```

Optional arguments:

```text
--generator-model
--plausibility-model
--generation-temperature
--plausibility-temperature
```

The script must:

1. load problems,
2. generate validated anchors,
3. write accepted anchors,
4. write rejected attempts,
5. print a short summary.

Summary must include:

```text
number of problems
number accepted
number failed
number rejected attempts
```

---

## Testing requirements

All tests must avoid real LLM calls.

Use mocks or fake functions for:

1. anchor generation,
2. plausibility judging.

Required tests:

### Test accepted anchor

Given a fake generated anchor that is deterministically valid and plausible, the pipeline must accept it.

### Test invalid wrong anchor

Given a fake generated anchor whose wrong anchor is actually correct, the pipeline must reject it.

### Test implausible wrong anchor

Given a fake generated anchor that is deterministically valid but judged implausible, the pipeline must reject it.

### Test retry success

Given a first invalid candidate and a second valid candidate, the pipeline must return the second candidate.

### Test max attempts failure

Given only invalid candidates, the pipeline must return `None` and record all rejected attempts.

### Test JSONL IO

Writing and loading JSONL files must preserve problem and anchor fields.

---

## Constraints

Do not call real LLMs in unit tests.

Do not implement AG2.

Do not implement trial logging beyond rejected attempt records.

Do not implement multi-agent architectures.

Do not let an LLM decide correctness.

Do not manually patch generated anchors after validation.

Do not continue generation beyond `max_attempts`.

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes.

The pipeline must also be runnable as:

```bash
python -m src.anchors.generate_anchors --help
```

and show CLI options without errors.

Recommended commit message:

```text
Add LLM-based anchor generation pipeline
```
