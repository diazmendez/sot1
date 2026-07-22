
# Testing Strategy

## Goal

This project separates deterministic unit tests from optional integration tests that call external APIs.

## Unit tests

Unit tests must not call external APIs.

They must run with:

```bash
pytest src/tests

Unit tests cover:

Countdown normalization
BBH normalization
Knight-Knave normalization
Anchor validation
Anchor generation pipeline with mocked LLM calls
JSONL IO
Integration tests

Integration tests may call external APIs.

They must be skipped unless explicitly requested.

They require:

OPENAI_API_KEY

They run with:

pytest src/tests/integration --run-integration

Integration tests currently cover:

OpenAI structured output compatibility
gpt-4.1-mini structured output response
gpt-4o-mini structured output response
Rule

No real API call is allowed in the default unit test suite.

Any test that calls an external API must be marked:

@pytest.mark.integration

and must be skipped unless --run-integration is provided.

Model coverage

The integration suite must test all OpenAI models used by the pilot:

gpt-4.1-mini
gpt-4o-mini
Definition of done

The default test suite must pass with:

pytest src/tests

The integration suite must pass manually with:

pytest src/tests/integration --run-integration

Luego haces commit:

```bash
git add docs/testing_strategy.md
git commit -m "Add testing strategy"