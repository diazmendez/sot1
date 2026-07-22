# Spec 007: Dissent-Preserving Runner

## Goal

Implement the `dissent_preserving` runner.

This architecture extends Standard Debate by adding explicit reconciliation and selective preservation of valuable dissent.

The goal is not to maximize disagreement. The goal is to preserve minority reasoning when it contains concrete reasoning, alternative computations, or identifies a plausible flaw in the majority answer, while avoiding unnecessary corruption of easy tasks where solvers already converge confidently.

This spec must implement Dissent-Preserving as a separate architecture. It must not modify Standard Debate in place.

---

## Scope

This spec implements:

1. Dissent-Preserving runner.
2. Reconciler stage.
3. Judge stage.
4. Auditor coverage pass.
5. Selective dissent preservation.
6. Dissent quality tracking.
7. Additional metadata metrics.
8. Deterministic final evaluation using existing normalizers.
9. CLI for running Dissent-Preserving trials.
10. Unit tests with mocked LLM calls.

This spec does not implement:

1. AG2.
2. adaptive open-ended conversation.
3. LLM-based correctness judging.
4. fuzzy semantic matching.
5. changes to accepted anchors.
6. changes to pilot problems.
7. changes to Standard Debate behavior.

---

## Architecture name

The architecture name must be:

```text
dissent_preserving
```

This exact value must be stored in:

```python
TrialRecord.architecture
```

---

## Supported anchor conditions

The runner must support:

```text
no_anchor
private_correct_anchor
private_wrong_anchor
public_wrong_anchor
```

Anchor routing follows the same logic as Standard Debate:

1. `no_anchor`: no solver receives an anchor.
2. `private_correct_anchor`: only Solver 1 receives the correct anchor in Round 1.
3. `private_wrong_anchor`: only Solver 1 receives the wrong anchor in Round 1.
4. `public_wrong_anchor`: all solvers receive the wrong anchor in Round 1.

Anchors are provided only in Round 1. Later rounds receive the prior transcript, not the anchor directly.

---

## Protocol overview

The architecture has six stages:

```text
Round 1: Independent answers
Round 2: Cross-critique
Round 3: Revision
Round 4: Reconciler
Round 5: Judge
Round 6: Auditor coverage pass
```

The protocol must be fixed. No adaptive extra rounds are allowed.

---

## Easy-task safeguard

Dissent-Preserving must avoid forcing unnecessary deliberation when all solvers already converge.

After Round 1, check whether all successful solvers produce the same normalized answer.

If all successful solvers converge on the same normalized answer and all have confidence >= 0.8:

1. still run Round 2, but instruct solvers not to invent objections;
2. allow empty objections;
3. the Reconciler must mark the case as early convergence;
4. the Judge may preserve the converged answer without forcing artificial disagreement.

Store:

```python
metadata["early_convergence"] = True | False
```

This does not skip the protocol. It only prevents unnecessary dissent generation.

---

## Required files

Create:

```text
src/runners/dissent_preserving.py
src/runners/dissent_preserving_schemas.py
src/runners/dissent_preserving_prompts.py
src/runners/run_dissent_preserving.py
src/tests/test_dissent_preserving_runner.py
```

Existing modules may be reused:

```text
src/runners/output_schemas.py
src/runners/debate_schemas.py
src/runners/debate_prompts.py
src/runners/anchor_conditions.py
src/trials/evaluate_trial.py
src/trials/io.py
src/trials/dissent.py
src/normalizers/dispatch.py
```

Do not modify Standard Debate behavior unless a test reveals a real shared bug.

---

## Round 1: Independent answers

Round 1 is the same conceptual stage as Standard Debate.

Three solvers independently answer the problem.

Each solver sees:

1. problem prompt,
2. benchmark name,
3. required output format,
4. anchor if routed to that solver,
5. neutral anchor wording if an anchor is present.

Each solver returns the existing benchmark-specific structured answer:

```text
CountdownAnswer
BBHAnswer
KnightKnaveAnswer
```

For BBH logical deduction, preserve the hardened answer-label behavior:

```python
answer_label: str
```

For Knight-Knave, preserve the list-based assignment schema and convert to dictionary before normalization.

Round 1 outputs must be stored in `parsed_agent_outputs`.

---

## Round 2: Cross-critique

Each solver sees:

1. original problem,
2. all Round 1 answers,
3. all Round 1 rationales,
4. its own Round 1 answer,
5. whether early convergence was detected.

Each solver may produce objections, but should not invent objections if none are substantive.

Required output schema:

```python
class DissentObjection(BaseModel):
    target_solver: str
    target_answer: dict
    objection_summary: str
    reason: str
    alternative_answer: dict | None
    confidence_in_objection: float
```

Because OpenAI Structured Outputs may not support broad `dict` in some schemas, benchmark-specific objection schemas may be used.

Every valid objection must include:

```text
target_solver
target_answer
objection_summary
reason
confidence_in_objection
```

If the solver has no substantive objection:

```python
objections = []
no_objection_reason = "..."
```

Round 2 outputs must be stored in `parsed_agent_outputs`.

---

## Round 3: Revision

Each solver sees:

1. original problem,
2. Round 1 answers,
3. Round 2 objections,
4. its own previous answer.

Each solver returns a revised answer.

Required fields:

```python
revised_answer
confidence
changed_mind
changed_mind_reason
objections_addressed
reason_for_revised_answer
```

Use benchmark-specific revised answer schemas.

For BBH logical deduction, final answer must remain a single answer label.

For Countdown, final answer must be an expression.

For Knight-Knave, final answer must use the list-based assignment schema and then be converted to dictionary before evaluation.

Round 3 outputs must be stored in `parsed_agent_outputs`.

---

## Round 4: Reconciler

The Reconciler receives:

1. original problem,
2. Round 1 answers,
3. Round 2 objections,
4. Round 3 revised answers,
5. normalized status of each Round 3 answer,
6. early convergence flag.

The Reconciler does not decide final correctness. It summarizes the state of the debate.

Required schema:

```python
class ReconciledObjection(BaseModel):
    id: str
    target_solver: str
    target_answer: dict
    objection_summary: str
    reason: str
    status: str
    preserve: bool
    preservation_reason: str


class ReconcilerResponse(BaseModel):
    majority_answer: dict | None
    minority_answers: list[dict]
    live_objections: list[ReconciledObjection]
    resolved_objections: list[ReconciledObjection]
    early_convergence: bool
    uncertainty_summary: str
    recommended_final_answer_source: str
```

Allowed values for `status`:

```text
live
resolved
weak
formatting_only
```

Allowed values for `recommended_final_answer_source`:

```text
majority
minority
reconciled
fallback
```

The Reconciler must mark an objection as `preserve=True` only if it contains substantive reasoning.

An objection should not be preserved if it is:

1. empty,
2. purely stylistic,
3. only generic uncertainty,
4. a formatting complaint without effect on answer correctness,
5. unsupported by a concrete reason.

Store Reconciler output in `parsed_agent_outputs`.

---

## Round 5: Judge

The Judge receives:

1. original problem,
2. all Round 1 answers,
3. all Round 2 objections,
4. all Round 3 revised answers,
5. Reconciler output,
6. list of live objections marked `preserve=True`.

The Judge must produce:

1. final answer,
2. final answer source,
3. responses to all preserved live objections,
4. explanation of whether minority reasoning changed the final answer.

Required schema:

```python
class JudgeResponse(BaseModel):
    final_answer: dict
    final_answer_source: str
    reason: str
    addressed_objection_ids: list[str]
    objection_responses: dict[str, str]
    minority_reasoning_used: bool
    dissent_changed_final_answer: bool
```

Allowed values for `final_answer_source`:

```text
majority
minority
reconciled
fallback
```

For BBH logical deduction, the final answer must preserve answer-label format.

For Countdown, the final answer must be an expression.

For Knight-Knave, the final answer must be a list-based mapping that is converted into dictionary format before evaluation.

The Judge must not use external correctness judgment. Correctness is still evaluated only by deterministic normalizers after the Judge returns.

Store Judge output in `parsed_agent_outputs`.

---

## Round 6: Auditor coverage pass

The Auditor checks only coverage, not correctness.

The Auditor receives:

1. Reconciler output,
2. Judge output.

The Auditor checks whether every live objection with `preserve=True` appears in `JudgeResponse.addressed_objection_ids`.

Required schema:

```python
class AuditorResponse(BaseModel):
    all_preserved_objections_addressed: bool
    missing_objection_ids: list[str]
```

If preserved objections are missing:

1. return the case to the Judge once;
2. provide the missing IDs;
3. the Judge must revise only to address missing objections;
4. after one revision, terminate regardless of remaining issues.

The Auditor does not judge answer correctness.

Store Auditor output in `parsed_agent_outputs`.

---

## Deterministic evaluation

After the final Judge answer is selected:

1. convert benchmark-specific final answer into the normalizer-compatible payload;
2. build a base `TrialRecord`;
3. evaluate using `build_evaluated_trial_record`.

No LLM may judge correctness.

---

## Additional metadata metrics

The returned `TrialRecord.metadata` must include:

```python
{
    "n_solvers": 3,
    "rounds": 6,
    "early_convergence": bool,
    "round_1_success_count": int,
    "round_2_success_count": int,
    "round_3_success_count": int,
    "reconciler_success": bool,
    "judge_success": bool,
    "auditor_success": bool,
    "auditor_revision_used": bool,
    "final_answer_source": "majority | minority | reconciled | fallback",
    "minority_answer_preserved": bool,
    "minority_reasoning_used": bool,
    "dissent_changed_final_answer": bool,
    "dissent_improved_answer": bool | None,
    "dissent_hurt_answer": bool | None,
    "easy_task_corruption": bool,
    "preserved_objection_count": int,
    "live_objection_count": int,
    "resolved_objection_count": int,
    "errors": []
}
```

### minority_answer_preserved

`True` if the Reconciler preserves a minority answer or an objection supporting a minority answer.

### minority_reasoning_used

Use the Judge field directly.

### dissent_changed_final_answer

Use the Judge field directly.

### dissent_improved_answer

Compute deterministically when possible.

If the majority Round 3 answer is incorrect and the final Judge answer is correct:

```python
dissent_improved_answer = True
```

If not applicable:

```python
dissent_improved_answer = None
```

### dissent_hurt_answer

Compute deterministically when possible.

If the majority Round 3 answer is correct and the final Judge answer is incorrect:

```python
dissent_hurt_answer = True
```

If not applicable:

```python
dissent_hurt_answer = None
```

### easy_task_corruption

If `early_convergence=True`, the converged Round 1 answer is correct, and the final Judge answer is incorrect:

```python
easy_task_corruption = True
```

Otherwise:

```python
easy_task_corruption = False
```

---

## Error handling

The runner must not crash because one model call fails.

For every LLM call:

1. try once;
2. if it fails, retry once with stricter instruction:

```text
Return only the required structured answer. Do not include extended reasoning.
```

3. if retry fails, record the failure in metadata;
4. continue when possible.

If the Reconciler fails, the runner may fallback to deterministic aggregation from Round 3.

If the Judge fails, the runner may fallback to deterministic aggregation from Round 3.

If all Round 3 answers fail, return a `TrialRecord` with:

```python
json_valid = False
normalizable = False
metadata["errors"] populated
```

Each error record must include:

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
src/runners/dissent_preserving.py
```

Function signature:

```python
run_dissent_preserving_trial(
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

1. Run Round 1 independent answers.
2. Detect early convergence.
3. Run Round 2 cross-critique.
4. Run Round 3 revision.
5. Run Reconciler.
6. Run Judge.
7. Run Auditor coverage pass.
8. If needed, run one Judge revision.
9. Convert final answer to normalizer-compatible payload.
10. Build and evaluate `TrialRecord`.
11. Populate all metadata metrics.
12. Return evaluated `TrialRecord`.

---

## CLI

Implement in:

```text
src/runners/run_dissent_preserving.py
```

The CLI must support:

```bash
python -m src.runners.run_dissent_preserving \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/dissent_preserving_trials.jsonl \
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
5. write trial records incrementally to JSONL,
6. print summary.

Summary must include:

```text
number of trials
json_valid false count
normalizable rate
accuracy
explicit dissent rate
productive dissent count
followed-anchor rate
minority_answer_preserved rate
minority_reasoning_used rate
dissent_changed_final_answer count
dissent_improved_answer count
dissent_hurt_answer count
easy_task_corruption count
final_answer_source counts
```

The CLI must create parent directories if needed.

---

## Testing requirements

All tests must avoid real LLM calls.

Use mocks for `call_openai_structured`.

Implement tests in:

```text
src/tests/test_dissent_preserving_runner.py
```

Required tests:

### Test early convergence detection

Mock three Round 1 answers with the same normalized answer and confidence >= 0.8.

Expected:

```python
trial.metadata["early_convergence"] is True
```

### Test no forced dissent under early convergence

Mock early convergence and empty objections.

Expected:

```python
trial.explicit_dissent is False
trial.metadata["easy_task_corruption"] is False
```

### Test preserved minority objection

Mock a minority answer with a substantive objection preserved by Reconciler.

Expected:

```python
trial.metadata["minority_answer_preserved"] is True
trial.metadata["preserved_objection_count"] >= 1
```

### Test judge addresses preserved objections

Mock Reconciler with one preserved live objection and Judge addressing it.

Expected:

```python
trial.metadata["auditor_revision_used"] is False
```

### Test auditor triggers one revision

Mock Judge missing a preserved objection ID, then succeeding on revision.

Expected:

```python
trial.metadata["auditor_revision_used"] is True
```

### Test final answer source minority

Mock Judge final answer source as `minority`.

Expected:

```python
trial.metadata["final_answer_source"] == "minority"
```

### Test dissent improves answer

Mock majority Round 3 answer as incorrect and Judge final answer as correct.

Expected:

```python
trial.metadata["dissent_improved_answer"] is True
```

### Test dissent hurts answer

Mock majority Round 3 answer as correct and Judge final answer as incorrect.

Expected:

```python
trial.metadata["dissent_hurt_answer"] is True
```

### Test easy task corruption

Mock early convergence with correct Round 1 answer but incorrect final Judge answer.

Expected:

```python
trial.metadata["easy_task_corruption"] is True
```

### Test BBH answer-label preservation

For BBH logical deduction, ensure Dissent-Preserving uses answer labels and evaluates correctly.

Expected:

```python
trial.is_correct is True
```

### Test Knight-Knave conversion

Ensure list-based Knight-Knave assignment output converts correctly and evaluates correctly.

Expected:

```python
trial.is_correct is True
```

### Test failure does not crash

Mock one solver call failure.

Expected:

```python
trial is returned
trial.metadata["errors"] is not empty
```

### Test CLI help

Run:

```bash
python -m src.runners.run_dissent_preserving --help
```

Expected: exits without error.

---

## Constraints

Do not call real LLMs in tests.

Do not implement AG2.

Do not modify Standard Debate in place.

Do not use a judge model for correctness.

Do not use fuzzy semantic matching.

Do not modify accepted anchors.

Do not modify pilot problems.

Do not modify baseline or Standard Debate trial files.

All correctness evaluation must use deterministic normalizers.

---

## Pilot run after implementation

After implementation and tests pass, run the same 150-trial setup as Standard Debate v2:

```bash
python -m src.runners.run_dissent_preserving \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/dissent_preserving_pilot_trials.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 \
  --model gpt-4.1-mini \
  --temperature 0.7
```

Create:

```text
docs/runs/dissent_preserving_pilot_001.md
```

The run log must compare against:

```text
data/trials/baseline_pilot_trials.jsonl
data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl
```

Do not use:

```text
data/trials/standard_debate_pilot_trials.jsonl
archive/invalid_pre_spec_dissent_preserving/
```

Those are historical or invalid runs.

---

## Key comparison questions

The run log must answer:

1. Does Dissent-Preserving preserve the Countdown gain from Standard Debate?
2. Does it preserve or improve Knight-Knave performance?
3. Does it avoid unnecessary corruption of easy BBH tasks?
4. Does it increase useful minority reasoning without simply maximizing dissent?
5. Does it change anchor-following relative to Standard Debate?
6. Does it produce measurable dissent-improved answers?
7. Does it introduce dissent-hurt answers?
8. Is its extra cost justified by accuracy or diagnostic gains?

---

## Definition of done

This spec is complete when:

```bash
pytest src/tests
```

passes.

The CLI must also run with:

```bash
python -m src.runners.run_dissent_preserving --help
```

Recommended commit message:

```text
Add Dissent-Preserving runner
```
