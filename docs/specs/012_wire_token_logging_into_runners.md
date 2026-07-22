# Spec 012: Wire Token Logging into Future Runners

## Goal

Update the experimental runners so that future runs log token usage at both model-call level and trial level.

Spec 011 added token usage support to the OpenAI client while preserving backward compatibility. This spec adopts that new functionality in the actual architecture runners and JSONL trial logging path.

This spec must not run real experiments, must not make OpenAI API calls, and must not modify historical logs.

## Scope

This spec implements:

1. Adoption of `call_openai_structured_with_usage()` in future experimental runners.
2. Recording of per-call token usage metadata.
3. Aggregation of token usage across multi-call trials.
4. Inclusion of token totals in future JSONL trial records.
5. Compatibility with existing trial schemas.
6. Mocked tests verifying that future logs contain token usage.

This spec does not implement:

1. New experiments.
2. Real model calls.
3. Reruns.
4. Gated Deliberation.
5. AG2.
6. New benchmarks.
7. Stronger anchor manipulations.
8. Changes to correctness logic.
9. Changes to deterministic normalizers.
10. Manual edits to historical logs.

## Current state

Spec 011 introduced:

```text
call_openai_structured_with_usage()
StructuredLLMResult
TokenUsage
aggregate_token_usage()
```

The old function remains available:

```text
call_openai_structured()
```

and still returns only the parsed object for backward compatibility.

However, current runners may still call the old function and therefore will not log token usage in future experimental runs.

## Required behavior

Future trial records must include:

```text
token_usage_available
total_input_tokens
total_output_tokens
total_tokens
model_calls
```

At minimum:

```json
{
  "token_usage_available": true,
  "total_input_tokens": 1234,
  "total_output_tokens": 456,
  "total_tokens": 1690,
  "model_calls": [
    {
      "role": "solver_1",
      "round": 1,
      "call_type": "initial_solution",
      "model": "gpt-4.1-mini",
      "usage": {
        "prompt_tokens": 500,
        "completion_tokens": 120,
        "total_tokens": 620
      }
    }
  ]
}
```

If usage is missing for a call:

```text
usage = null
```

If no calls in a trial have usage:

```text
token_usage_available = false
total_input_tokens = null
total_output_tokens = null
total_tokens = null
```

## Architectures to update

Update future logging for:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

Do not change the scientific protocol of these architectures.

Only change how model-call results and token usage are captured and logged.

## Per-call metadata

Each model call record should include:

```text
role
round
call_type
model
usage
```

Use meaningful `call_type` values, for example:

```text
single_agent_solution
self_consistency_sample
debate_initial_solution
debate_response
debate_judge
dissent_initial_solution
dissent_minority_review
dissent_judge
```

Use the repository's existing naming conventions if they already exist.

## Aggregation

Use the helper from Spec 011:

```text
aggregate_token_usage()
```

Aggregate across all model calls in a trial.

Populate:

```text
total_input_tokens
total_output_tokens
total_tokens
```

Do not estimate missing usage.

Do not count tokens manually from text.

## Master table compatibility

Ensure that future logs containing token fields can be read by:

```text
python -m src.analysis.build_master_trials
```

If needed, minimally update `src/analysis/build_master_trials.py` so that it extracts:

```text
token_usage_available
total_input_tokens
total_output_tokens
total_tokens
model_calls
```

from future logs.

Do not change historical Study 1 results.

Historical Study 1 should still produce:

```text
600 rows
11 non-normalizable answers
same global accuracies
```

## Tests

Use mocked model calls only.

Do not make OpenAI API calls.

Add or update tests verifying:

1. Single-agent mocked trial logs token usage.
2. Self-consistency mocked trial aggregates usage across samples.
3. Standard Debate mocked trial aggregates usage across solver and judge calls.
4. Dissent-Preserving mocked trial aggregates usage across solver, dissent, and judge calls.
5. If one model call has missing usage, aggregation still works for available calls.
6. If all model calls have missing usage, trial-level token fields are null and `token_usage_available = false`.
7. Existing tests still pass.
8. Historical master table generation remains unchanged for Study 1.

## Required commands

Run:

```bash
pytest src/tests
python -m src.analysis.build_master_trials
python -m src.analysis.study1_statistics
```

Do not run any experiment command.

Do not call the OpenAI API.

## Acceptance criteria

This spec is complete when:

1. Future runners use token-preserving LLM calls or equivalent wrappers.
2. Future JSONL trial records include per-call token usage.
3. Future JSONL trial records include trial-level token totals.
4. Token usage is aggregated correctly for multi-call architectures.
5. Existing architecture behavior remains scientifically unchanged.
6. Historical Study 1 master table still has 600 rows.
7. Historical Study 1 global accuracies remain unchanged:

```text
single_agent_cot: 52.0%
self_consistency: 54.0%
standard_debate_v2: 79.3%
dissent_preserving_v2: 80.7%
```

8. No experiments are run.
9. No API calls are made.
10. No historical raw logs are modified.
11. No Gated Deliberation code is added.
12. No AG2 dependency is introduced.
13. Tests pass.

## Implementation instruction

Implement incrementally.

First inspect the current runner and logging code paths.

Then identify the minimal changes needed to preserve token usage without changing the experimental protocol.

Use mocked tests only.

Do not run experiments.
Do not make API calls.
