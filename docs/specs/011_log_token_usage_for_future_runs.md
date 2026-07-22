# Spec 011: Log Token Usage for Future Runs

## Goal

Modify the LLM client and trial logging pipeline so that future experimental runs preserve OpenAI token usage metadata.

Spec 010 showed that Study 1 token usage cannot be recovered because `call_openai_structured` returns only the parsed response content and discards `response.usage`.

This spec fixes logging for future runs only. It must not rerun experiments and must not modify historical raw logs.

## Scope

This spec implements:

1. Preservation of OpenAI response usage metadata.
2. Logging of token usage per model call.
3. Aggregation of token usage per trial when multiple model calls occur.
4. Inclusion of trial-level token totals in future JSONL logs.
5. Compatibility with existing structured output parsing.
6. Tests using mocked responses, not real API calls.

This spec does not implement:

1. New experiments.
2. Reruns.
3. Gated Deliberation.
4. AG2.
5. New benchmarks.
6. Stronger anchors.
7. Changes to correctness logic.
8. Changes to normalizers.
9. Manual edits to historical logs.

## Current problem

The current function:

```text
src/llm/openai_client.py::call_openai_structured
```

extracts:

```text
response.choices[0].message.parsed
```

and returns only the parsed content.

This discards:

```text
response.usage
```

which contains token usage fields such as:

```text
prompt_tokens
completion_tokens
total_tokens
```

or equivalent fields depending on the OpenAI SDK response format.

## Required behavior

Future model calls must preserve both:

```text
parsed_output
usage
```

The implementation should remain backward compatible where possible.

Recommended return structure:

```text
StructuredLLMResult:
    parsed: Any
    usage: TokenUsage | None
    raw_response_id: str | None
    model: str | None
```

Recommended token usage structure:

```text
TokenUsage:
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    input_tokens: int | None
    output_tokens: int | None
```

If the SDK returns `prompt_tokens` / `completion_tokens`, use those.

If the SDK returns `input_tokens` / `output_tokens`, use those.

Map trial-level totals as:

```text
total_input_tokens = prompt_tokens or input_tokens
total_output_tokens = completion_tokens or output_tokens
total_tokens = total_tokens
```

## Multi-call trials

Some architectures make multiple model calls per trial.

For future logs, each trial should include:

```text
model_calls
```

where each model call record contains:

```text
role
round
call_type
model
usage
```

At the trial level, aggregate:

```text
total_input_tokens
total_output_tokens
total_tokens
```

by summing across model calls.

If a call has missing usage, leave that call usage null and mark trial-level token coverage accordingly.

## JSONL logging requirements

Future trial JSONL records must include:

```text
total_input_tokens
total_output_tokens
total_tokens
token_usage_available
model_calls
```

Example structure:

```json
{
  "total_input_tokens": 1234,
  "total_output_tokens": 456,
  "total_tokens": 1690,
  "token_usage_available": true,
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

Do not log full raw model responses unless already part of the repository convention.

## Backward compatibility

Existing code that expects only the parsed object should either:

1. Be updated to access `.parsed`, or
2. Use a compatibility helper that returns the parsed content while logging usage separately.

Do not break existing runners.

If necessary, add a helper:

```text
extract_parsed(result)
```

or:

```text
get_parsed_output(result)
```

## Tests

Add tests using mocked OpenAI responses.

Do not make real API calls.

Tests must verify:

1. `call_openai_structured` preserves parsed content.
2. Usage metadata is extracted when present.
3. Usage metadata is null when absent.
4. Trial-level aggregation sums usage across multiple model calls.
5. Existing runner behavior still works.
6. JSONL trial records include token totals for mocked future runs.

## Suggested files to inspect

```text
src/llm/openai_client.py
src/runners/
src/architectures/
src/trials/
src/logging/
tests/
```

Do not assume exact paths before inspecting the repository.

## Required outputs

This spec modifies code only.

No new experiment result files are required.

If useful, add a short documentation note:

```text
docs/analysis/token_logging_future_runs.md
```

## Acceptance criteria

This spec is complete when:

1. Future calls to `call_openai_structured` preserve token usage metadata.
2. Future trial logs include trial-level token totals.
3. Multi-call trials aggregate token usage correctly.
4. Existing structured output parsing still works.
5. Historical logs are not modified.
6. No experiments are run.
7. No OpenAI API calls are made.
8. Tests pass.
9. No Gated Deliberation code is added.
10. No AG2 dependency is introduced.

## Implementation instruction

Implement incrementally.

First inspect the current LLM client and runner logging paths.

Then propose the minimal code changes.

Use mocked tests only.

Do not run experiments.
Do not call the OpenAI API.
