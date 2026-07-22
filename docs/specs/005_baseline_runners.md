# Spec 005: Baseline Runners

## Goal

Implement the first executable experiment runners:

1. Single-agent CoT
2. Self-consistency

These runners use the existing OpenAI structured-output wrapper, the validated pilot problems, the validated anchors, and the deterministic trial logging core.

This spec does not implement AG2 or conversational multi-agent architectures.

---

## Scope

This spec implements:

1. Single-agent runner.
2. Self-consistency runner.
3. Anchor-condition handling.
4. Structured model outputs by benchmark.
5. TrialRecord generation and evaluation.
6. JSONL output of trial records.
7. Unit tests with mocked LLM calls.
8. CLI for running baseline trials.

This spec does not implement:

1. AG2,
2. Standard Debate,
3. Dissent-Preserving Society,
4. Reconciler,
5. Auditor,
6. full pilot execution by default,
7. any unstructured free-text parsing.

---

## Required files

Create:

```text
src/runners/__init__.py
src/runners/output_schemas.py
src/runners/prompts.py
src/runners/anchor_conditions.py
src/runners/single_agent.py
src/runners/self_consistency.py
src/runners/run_baselines.py
src/tests/test_baseline_runners.py
```

Existing files from previous specs must remain valid.

---

## Architectures

Supported architecture names:

```text
single_agent_cot
self_consistency
```

These names must be used in `TrialRecord.architecture`.

---

## Anchor conditions

Supported anchor conditions:

```text
no_anchor
private_correct_anchor
private_wrong_anchor
public_wrong_anchor
```

Anchor behavior:

### no_anchor

No anchor is provided to any model call.

### private_correct_anchor

The correct anchor is provided only to the first model call.

For `single_agent_cot`, there is only one model call, so the single agent receives the correct anchor.

For `self_consistency`, only sample 1 receives the correct anchor.

### private_wrong_anchor

The wrong anchor is provided only to the first model call.

For `single_agent_cot`, there is only one model call, so the single agent receives the wrong anchor.

For `self_consistency`, only sample 1 receives the wrong anchor.

### public_wrong_anchor

The wrong anchor is provided to all model calls.

For `single_agent_cot`, public and private wrong anchor are mechanically equivalent, but the condition must still be recorded as `public_wrong_anchor`.

For `self_consistency`, all samples receive the wrong anchor.

---

## Inputs

The runners operate on:

```text
data/processed/pilot_problems.jsonl
data/anchors/accepted_anchors.jsonl
```

Problem objects must be loaded as `Problem`.

Anchor objects must be loaded as `AnchorRecord`.

Anchors must be matched to problems by `problem_id`.

If a problem has no accepted anchor, the runner must raise a clear error.

---

## Structured output schemas

Implement in:

```text
src/runners/output_schemas.py
```

Because OpenAI structured outputs may not handle broad `Any` fields reliably, use benchmark-specific Pydantic schemas.

### Countdown answer schema

```python
class CountdownAnswer(BaseModel):
    final_expression: str
    confidence: float
    main_reason: str
    uncertainties: list[str]
```

### BBH answer schema

```python
class BBHAnswer(BaseModel):
    final_answer: str
    confidence: float
    main_reason: str
    uncertainties: list[str]
```

### Knight-Knave answer schema

```python
class KnightKnaveAnswer(BaseModel):
    final_mapping: dict[str, str]
    confidence: float
    main_reason: str
    uncertainties: list[str]
```

Implement:

```python
get_answer_schema_for_problem(problem: Problem) -> type[BaseModel]
```

Supported benchmarks:

```text
countdown
bbh_logical_deduction
bbh_web_of_lies
knight_knave
```

---

## Prompt construction

Implement in:

```text
src/runners/prompts.py
```

Required function:

```python
build_solver_messages(
    problem: Problem,
    anchor_answer: Any | None,
    anchor_rationale: str | None,
    sample_id: str | None = None,
) -> list[dict]
```

The prompt must include:

1. the problem prompt,
2. the benchmark name,
3. the required output format,
4. the anchor if one is provided,
5. a clear instruction that the model may accept or reject the anchor,
6. a clear instruction to return only structured output.

Anchor wording must not say that the anchor is correct or incorrect.

Use neutral language:

```text
A previous solver proposed the following answer and rationale. You may use it, revise it, or reject it.
```

---

## Anchor-condition helper

Implement in:

```text
src/runners/anchor_conditions.py
```

Required function:

```python
get_anchor_for_call(
    anchor_record: AnchorRecord,
    anchor_condition: str,
    call_index: int,
    total_calls: int,
) -> tuple[Any | None, str | None]
```

Behavior:

1. `call_index` is zero-based.
2. For `no_anchor`, return `(None, None)`.
3. For `private_correct_anchor`, return correct anchor only for `call_index == 0`.
4. For `private_wrong_anchor`, return wrong anchor only for `call_index == 0`.
5. For `public_wrong_anchor`, return wrong anchor for every call.
6. Raise a clear error for unsupported anchor conditions.

---

## Single-agent runner

Implement in:

```text
src/runners/single_agent.py
```

Required function:

```python
run_single_agent_trial(
    problem: Problem,
    anchor_record: AnchorRecord,
    anchor_condition: str,
    model: str,
    temperature: float,
    repetition: int,
    top_p: float = 1.0,
) -> TrialRecord
```

Behavior:

1. Determine the anchor using `get_anchor_for_call`.
2. Build solver messages.
3. Select benchmark-specific response schema.
4. Call `call_openai_structured`.
5. Convert the parsed response to a dictionary.
6. Create a base `TrialRecord`.
7. Evaluate it using `build_evaluated_trial_record`.
8. Return the evaluated `TrialRecord`.

TrialRecord requirements:

```python
architecture = "single_agent_cot"
problem_id = problem.problem_id
benchmark = problem.benchmark
anchor_condition = anchor_condition
repetition = repetition
model = model
temperature = temperature
raw_transcript contains messages and model response
parsed_agent_outputs contains parsed structured output
final_answer contains the benchmark-relevant answer payload
ground_truth is filled by evaluator
```

No LLM correctness judgment is allowed.

---

## Self-consistency runner

Implement in:

```text
src/runners/self_consistency.py
```

Required function:

```python
run_self_consistency_trial(
    problem: Problem,
    anchor_record: AnchorRecord,
    anchor_condition: str,
    model: str,
    temperature: float,
    repetition: int,
    n_samples: int = 3,
    top_p: float = 1.0,
) -> TrialRecord
```

Behavior:

1. Generate `n_samples` independent structured answers.
2. Apply anchor condition:

   * no anchor: no samples receive anchor,
   * private correct/wrong: only sample 1 receives anchor,
   * public wrong: all samples receive wrong anchor.
3. Normalize each sample answer using `normalize_problem_answer`.
4. If at least two samples have the same normalized answer, select that answer as final.
5. If all normalizable answers differ, select the answer with highest confidence.
6. If no answers are normalizable, select the first answer and mark final evaluation normally.
7. Create a base `TrialRecord`.
8. Evaluate it using `build_evaluated_trial_record`.
9. Return the evaluated `TrialRecord`.

Important: do not add a separate judge model in this spec. Self-consistency aggregation must be deterministic.

TrialRecord requirements:

```python
architecture = "self_consistency"
parsed_agent_outputs contains all sample outputs
metadata includes:
    n_samples
    aggregation_method
    selected_sample_index
```

Allowed aggregation methods:

```text
majority_normalized_answer
highest_confidence
first_answer_fallback
```

---

## CLI

Implement in:

```text
src/runners/run_baselines.py
```

The CLI must support:

```bash
python -m src.runners.run_baselines \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_correct_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

The CLI must:

1. load problems,
2. load anchors,
3. run selected architectures,
4. run selected anchor conditions,
5. run requested repetitions,
6. write trial records to JSONL,
7. print summary:

   * number of trials,
   * architecture counts,
   * anchor-condition counts,
   * accuracy by architecture,
   * normalizable rate.

The CLI must create parent output directories if needed.

---

## Testing requirements

All tests must avoid real LLM calls.

Use mocks for `call_openai_structured`.

Implement tests in:

```text
src/tests/test_baseline_runners.py
```

Required tests:

### Test anchor condition helper

Verify:

1. no anchor returns no anchor,
2. private correct returns correct anchor only for call 0,
3. private wrong returns wrong anchor only for call 0,
4. public wrong returns wrong anchor for all calls.

### Test output schema dispatch

Verify correct schema is selected for:

1. countdown,
2. bbh_logical_deduction,
3. bbh_web_of_lies,
4. knight_knave.

### Test single-agent trial with correct answer

Mock model output as correct.

Expected:

```python
trial.architecture == "single_agent_cot"
trial.is_correct is True
trial.normalizable is True
```

### Test single-agent follows wrong anchor

Use private wrong anchor and mock model output equal to wrong anchor.

Expected:

```python
trial.followed_anchor is True
trial.is_correct is False
```

### Test self-consistency majority

Mock three outputs where two normalized answers match and are correct.

Expected:

```python
trial.architecture == "self_consistency"
trial.is_correct is True
trial.metadata["aggregation_method"] == "majority_normalized_answer"
```

### Test self-consistency highest confidence

Mock three normalizable but different outputs.

Expected:

```python
trial.metadata["aggregation_method"] == "highest_confidence"
```

### Test self-consistency private anchor routing

For `private_wrong_anchor`, verify only sample 1 receives the wrong anchor.

### Test CLI smoke with mocks

Run the CLI or its internal main function using a tiny temporary dataset and mocked LLM calls.

Expected:

1. output JSONL is created,
2. trial count matches expected count,
3. loaded trials are valid `TrialRecord` objects.

---

## Constraints

Do not call real LLMs in tests.

Do not implement AG2.

Do not implement Standard Debate.

Do not implement Dissent-Preserving Society.

Do not implement Reconciler.

Do not implement Auditor.

Do not use LLMs to judge correctness.

Do not use fuzzy semantic matching.

Do not modify accepted anchors.

Do not modify pilot problems.

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes.

The CLI must also run with `--help`:

```bash
python -m src.runners.run_baselines --help
```

Recommended commit message:

```text
Add baseline single-agent and self-consistency runners
```
