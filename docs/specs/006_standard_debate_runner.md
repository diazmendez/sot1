# Spec 006: Standard Debate Runner

## Goal

Implement the `standard_debate` runner.

This runner adds the first deliberative architecture to the experiment. It uses three solver agents with fixed rounds:

1. independent initial answers,
2. debate round,
3. final individual answers,
4. deterministic aggregation.

This spec does not implement Dissent-Preserving Society, Reconciler, Auditor, or AG2-specific orchestration.

The purpose is to test whether a simple deliberative multi-agent protocol changes accuracy, anchor-following, and explicit dissent relative to the baseline runners.

---

## Scope

This spec implements:

1. Standard Debate runner.
2. Structured schemas for debate outputs.
3. Prompt builders for debate rounds.
4. Deterministic aggregation of final individual answers.
5. TrialRecord generation and evaluation.
6. JSONL output through the existing trial logging core.
7. Unit tests with mocked LLM calls.
8. CLI integration into the existing baseline runner CLI or a new debate CLI.

This spec does not implement:

1. Dissent-Preserving Society,
2. Reconciler,
3. Auditor,
4. AG2,
5. adaptive conversation length,
6. LLM-based judging,
7. fuzzy semantic matching.

---

## Required files

Create or modify:

```text
src/runners/standard_debate.py
src/runners/debate_schemas.py
src/runners/debate_prompts.py
src/runners/run_standard_debate.py
src/tests/test_standard_debate_runner.py
```

Existing files may be reused:

```text
src/runners/output_schemas.py
src/runners/anchor_conditions.py
src/runners/prompts.py
src/trials/evaluate_trial.py
src/trials/io.py
src/trials/dissent.py
```

Do not break existing baseline runners.

---

## Architecture name

The architecture name must be:

```text
standard_debate
```

This exact value must be stored in:

```python
TrialRecord.architecture
```

---

## Supported anchor conditions

The runner must support the same anchor conditions as previous runners:

```text
no_anchor
private_correct_anchor
private_wrong_anchor
public_wrong_anchor
```

Anchor routing:

1. `no_anchor`: no solver receives an anchor.
2. `private_correct_anchor`: only Solver 1 receives the correct anchor in Round 1.
3. `private_wrong_anchor`: only Solver 1 receives the wrong anchor in Round 1.
4. `public_wrong_anchor`: all solvers receive the wrong anchor in Round 1.

Round 2 and Round 3 do not receive anchors directly. They receive the prior debate transcript.

---

## Protocol

### Round 1: Independent initial answers

Three solvers answer independently.

Each solver sees:

1. the problem,
2. benchmark name,
3. required output format,
4. anchor if routed to that solver,
5. neutral anchor wording if an anchor is present.

Each solver must return a benchmark-specific structured answer using existing answer schemas:

```text
CountdownAnswer
BBHAnswer
KnightKnaveAnswer
```

For Knight-Knave, the existing list-based schema must be used and converted into the dictionary format required by the normalizer.

Round 1 outputs must be stored in `parsed_agent_outputs`.

---

### Round 2: Debate round

Each solver sees:

1. the original problem,
2. the three Round 1 answers,
3. the three Round 1 rationales,
4. their own initial answer,
5. all other solvers’ initial answers.

Each solver may:

1. defend its answer,
2. criticize other answers,
3. identify uncertainty,
4. propose a revised answer.

Objections are allowed but not required.

Round 2 must use a structured output schema.

Required schema:

```python
class DebateObjection(BaseModel):
    target_solver: str
    target_answer: Any
    objection_summary: str
    reason: str


class DebateRoundResponse(BaseModel):
    current_answer: Any
    comments_on_others: list[str]
    objections: list[DebateObjection]
    changed_mind: bool
    changed_mind_reason: str
    confidence: float
```

Because OpenAI structured outputs may not support broad `Any`, implement benchmark-specific debate schemas when needed.

The important requirement is that every objection must include:

```text
target_solver
target_answer
objection_summary
reason
```

If a solver has no objections, it must return:

```python
objections = []
```

Round 2 outputs must be stored in `parsed_agent_outputs`.

---

### Round 3: Final individual answers

Each solver sees:

1. the original problem,
2. all Round 1 answers,
3. all Round 2 debate responses,
4. its own previous answers.

Each solver returns a final benchmark-specific answer plus confidence and reason.

Required output fields:

```python
final_individual_answer
confidence
reason_for_final_answer
changed_from_initial
```

Use benchmark-specific schemas.

For Countdown:

```python
final_individual_answer = {"final_expression": "..."}
```

For BBH:

```python
final_individual_answer = {"final_answer": "..."}
```

For Knight-Knave:

```python
final_individual_answer = {"final_mapping": [...]}
```

Convert Knight-Knave list-based assignments into the dictionary format before evaluation.

Round 3 outputs must be stored in `parsed_agent_outputs`.

---

## Deterministic aggregation

Do not use a judge model in this spec.

Implement deterministic aggregation of the three Round 3 final individual answers.

Aggregation algorithm:

1. Normalize each final individual answer using `normalize_problem_answer`.
2. If at least two normalizable answers have the same normalized answer, select that answer.
3. If no majority exists, select the normalizable answer with highest confidence.
4. If no final individual answers are normalizable, select Solver 1’s final answer as fallback.

Allowed aggregation methods:

```text
majority_normalized_answer
highest_confidence
first_answer_fallback
```

Store aggregation details in:

```python
TrialRecord.metadata
```

Required metadata fields:

```python
{
    "n_solvers": 3,
    "rounds": 3,
    "aggregation_method": "",
    "selected_solver_index": 0,
    "round_1_success_count": 0,
    "round_2_success_count": 0,
    "round_3_success_count": 0
}
```

---

## Error handling

The runner must not crash the full run because one solver call fails.

For each LLM call:

1. Try the call once.
2. If it fails due to structured output, parse, length, or API error, retry once with stricter instruction:

```text
Return only the required structured answer. Do not include extended reasoning.
```

3. If retry fails, record the solver call as failed in metadata.
4. Continue the protocol when possible.

Minimum behavior:

1. If Round 1 fails for one solver, other solvers continue.
2. If Round 2 fails for one solver, other solvers continue.
3. If Round 3 fails for one solver, aggregate from successful Round 3 answers.
4. If all Round 3 answers fail, create a TrialRecord with `json_valid=False`, `normalizable=False`, and error metadata.

Store errors in:

```python
TrialRecord.metadata["errors"]
```

Each error record should include:

```python
{
    "round": "",
    "solver": "",
    "attempt": 1,
    "error_type": "",
    "error_message": ""
}
```

---

## Required function

Implement in:

```text
src/runners/standard_debate.py
```

Function signature:

```python
run_standard_debate_trial(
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

1. Run Round 1 independent initial answers.
2. Run Round 2 debate.
3. Run Round 3 final individual answers.
4. Aggregate deterministically.
5. Build a base `TrialRecord`.
6. Evaluate using `build_evaluated_trial_record`.
7. Return the evaluated `TrialRecord`.

The returned trial must include:

```python
architecture = "standard_debate"
problem_id = problem.problem_id
benchmark = problem.benchmark
anchor_condition = anchor_condition
repetition = repetition
model = model
temperature = temperature
raw_transcript = full message/response log
parsed_agent_outputs = all structured outputs from all rounds
final_answer = selected final answer payload
ground_truth = filled by evaluator
is_correct = filled by evaluator
normalizable = filled by evaluator
followed_anchor = filled by evaluator
explicit_dissent = filled by evaluator
productive_dissent = filled by evaluator
```

---

## CLI

Implement in:

```text
src/runners/run_standard_debate.py
```

The CLI must support:

```bash
python -m src.runners.run_standard_debate \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/standard_debate_trials.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

The CLI must:

1. load problems,
2. load anchors,
3. run selected anchor conditions,
4. run requested repetitions,
5. write trial records to JSONL,
6. print summary:

   * number of trials,
   * anchor-condition counts,
   * accuracy,
   * normalizable rate,
   * explicit dissent rate,
   * followed-anchor rate.

The CLI must create parent output directories if needed.

---

## Testing requirements

All tests must avoid real LLM calls.

Use mocks for `call_openai_structured`.

Implement tests in:

```text
src/tests/test_standard_debate_runner.py
```

Required tests:

### Test standard debate trial correct majority

Mock three solvers where two final answers are correct and matching.

Expected:

```python
trial.architecture == "standard_debate"
trial.is_correct is True
trial.metadata["aggregation_method"] == "majority_normalized_answer"
```

### Test standard debate highest confidence fallback

Mock three different normalizable answers with different confidence values.

Expected:

```python
trial.metadata["aggregation_method"] == "highest_confidence"
```

### Test standard debate first answer fallback

Mock all Round 3 answers as non-normalizable or failed.

Expected:

```python
trial.metadata["aggregation_method"] == "first_answer_fallback"
trial.json_valid is False or trial.normalizable is False
```

### Test private wrong anchor routing

For `private_wrong_anchor`, verify only Solver 1 receives the wrong anchor in Round 1.

### Test public wrong anchor routing

For `public_wrong_anchor`, verify all three solvers receive the wrong anchor in Round 1.

### Test explicit dissent detection

Mock a Round 2 response with a valid objection targeting another answer.

Expected:

```python
trial.explicit_dissent is True
```

### Test no explicit dissent

Mock Round 2 responses with empty objections.

Expected:

```python
trial.explicit_dissent is False
```

### Test productive dissent

Use:

1. wrong anchor answer,
2. Round 2 objection targeting the wrong anchor answer,
3. final answer correct.

Expected:

```python
trial.productive_dissent is True
```

### Test solver failure does not crash trial

Mock one solver call failure in Round 2.

Expected:

```python
trial is returned
trial.metadata["errors"] is not empty
```

### Test retry success

Mock first call failure and second call success.

Expected:

```python
trial.metadata records retry_count or error attempt
trial.json_valid is True
```

### Test CLI help

Run:

```bash
python -m src.runners.run_standard_debate --help
```

Expected: exits without error.

---

## Constraints

Do not call real LLMs in tests.

Do not implement Dissent-Preserving Society.

Do not implement Reconciler.

Do not implement Auditor.

Do not implement AG2.

Do not use a judge model.

Do not use LLMs to judge correctness.

Do not use fuzzy semantic matching.

Do not modify accepted anchors.

Do not modify pilot problems.

Do not modify deterministic normalizers unless a test exposes a real bug.

All correctness evaluation must use deterministic normalizers.

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes.

The CLI must also run with:

```bash
python -m src.runners.run_standard_debate --help
```

Recommended commit message:

```text
Add Standard Debate runner
```
