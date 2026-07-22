"""Spec 017 Stage 1: Anthropic client and provider routing tests (mocked)."""
import os
from unittest.mock import MagicMock, patch

import pytest
from pydantic import BaseModel

from src.llm.anthropic_client import (
    TOOL_NAME,
    call_anthropic_structured_with_usage,
)
from src.llm.client import (
    CLAUDE_HAIKU_45_MODEL,
    call_structured_with_usage,
    infer_provider,
)
from src.llm.openai_client import call_openai_structured_with_usage
from src.llm.types import StructuredLLMResult, TokenUsage
from src.runners.output_schemas import CountdownAnswer


class _SimpleSchema(BaseModel):
    answer: str
    confidence: float
    reasoning: str


def _mock_tool_block(tool_input: dict):
    block = MagicMock()
    block.type = "tool_use"
    block.name = TOOL_NAME
    block.input = tool_input
    return block


def _mock_anthropic_response(tool_input: dict, input_tokens=100, output_tokens=50):
    response = MagicMock()
    response.model = CLAUDE_HAIKU_45_MODEL
    response.content = [_mock_tool_block(tool_input)]
    usage = MagicMock()
    usage.input_tokens = input_tokens
    usage.output_tokens = output_tokens
    usage.total_tokens = input_tokens + output_tokens
    response.usage = usage
    return response


@patch("src.llm.anthropic_client._get_client")
def test_tool_use_parsing(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    tool_input = {"answer": "4", "confidence": 1.0, "reasoning": "2+2=4"}
    mock_client.messages.create.return_value = _mock_anthropic_response(tool_input)

    result = call_anthropic_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "What is 2 + 2?"}],
        _SimpleSchema,
        0.0,
    )

    assert result.parsed.answer == "4"
    assert result.parsed.confidence == 1.0
    assert result.provider == "anthropic"
    assert result.model == CLAUDE_HAIKU_45_MODEL
    assert result.structured_output_path == "tool_use"

    create_kwargs = mock_client.messages.create.call_args.kwargs
    assert create_kwargs["tool_choice"] == {"type": "tool", "name": TOOL_NAME}
    assert create_kwargs["tools"][0]["name"] == TOOL_NAME
    assert "answer" in create_kwargs["tools"][0]["input_schema"]["properties"]
    assert "temperature" in create_kwargs
    assert "top_p" not in create_kwargs


@patch("src.llm.anthropic_client._get_client")
def test_anthropic_uses_top_p_only_when_temperature_missing(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.messages.create.return_value = _mock_anthropic_response(
        {"answer": "4", "confidence": 1.0, "reasoning": "r"},
    )

    call_anthropic_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        temperature=None,
        top_p=0.9,
    )

    create_kwargs = mock_client.messages.create.call_args.kwargs
    assert "top_p" in create_kwargs
    assert create_kwargs["top_p"] == 0.9
    assert "temperature" not in create_kwargs


@patch("src.llm.anthropic_client._get_client")
def test_anthropic_ignores_top_p_when_temperature_set(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.messages.create.return_value = _mock_anthropic_response(
        {"answer": "4", "confidence": 1.0, "reasoning": "r"},
    )

    call_anthropic_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        temperature=0.7,
        top_p=1.0,
    )

    create_kwargs = mock_client.messages.create.call_args.kwargs
    assert create_kwargs["temperature"] == 0.7
    assert "top_p" not in create_kwargs


@patch("src.llm.anthropic_client._get_client")
def test_token_usage_mapping(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.messages.create.return_value = _mock_anthropic_response(
        {"answer": "4", "confidence": 1.0, "reasoning": "math"},
        input_tokens=699,
        output_tokens=85,
    )

    result = call_anthropic_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        0.0,
    )

    assert result.usage is not None
    assert result.usage.prompt_tokens == 699
    assert result.usage.completion_tokens == 85
    assert result.usage.input_tokens == 699
    assert result.usage.output_tokens == 85
    assert result.usage.total_tokens == 784


@patch("src.llm.anthropic_client._get_client")
def test_countdown_schema_tool_use(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    tool_input = {
        "final_expression": "3 + 4 + 5",
        "confidence": 0.9,
        "main_reason": "uses all numbers once",
        "uncertainties": [],
    }
    mock_client.messages.create.return_value = _mock_anthropic_response(tool_input)

    result = call_anthropic_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "solve countdown"}],
        CountdownAnswer,
        0.7,
    )

    assert isinstance(result.parsed, CountdownAnswer)
    assert result.parsed.final_expression == "3 + 4 + 5"


def test_missing_anthropic_api_key():
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY is not set"):
            call_anthropic_structured_with_usage(
                CLAUDE_HAIKU_45_MODEL,
                [{"role": "user", "content": "hi"}],
                _SimpleSchema,
                0.0,
            )


def test_infer_provider_defaults():
    assert infer_provider("gpt-4.1-mini") == "openai"
    assert infer_provider(CLAUDE_HAIKU_45_MODEL) == "anthropic"
    assert infer_provider("gpt-4.1-mini", provider="openai") == "openai"
    assert infer_provider("gpt-4.1-mini", provider="anthropic") == "anthropic"


@patch("src.llm.client.call_openai_structured_with_usage")
@patch("src.llm.client.call_anthropic_structured_with_usage")
def test_provider_routing_openai_unchanged(mock_anthropic, mock_openai):
    expected = StructuredLLMResult(parsed=_SimpleSchema(answer="A", confidence=1.0, reasoning="r"), provider="openai")
    mock_openai.return_value = expected

    result = call_structured_with_usage(
        "gpt-4.1-mini",
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        0.7,
    )

    mock_openai.assert_called_once()
    mock_anthropic.assert_not_called()
    assert result.provider == "openai"


@patch("src.llm.client.call_openai_structured_with_usage")
@patch("src.llm.client.call_anthropic_structured_with_usage")
def test_provider_routing_anthropic(mock_anthropic, mock_openai):
    expected = StructuredLLMResult(
        parsed=_SimpleSchema(answer="4", confidence=1.0, reasoning="r"),
        provider="anthropic",
        model=CLAUDE_HAIKU_45_MODEL,
        structured_output_path="tool_use",
    )
    mock_anthropic.return_value = expected

    result = call_structured_with_usage(
        CLAUDE_HAIKU_45_MODEL,
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        0.0,
    )

    mock_anthropic.assert_called_once()
    mock_openai.assert_not_called()
    assert result.provider == "anthropic"
    assert result.structured_output_path == "tool_use"


@patch("src.llm.openai_client._get_client")
def test_openai_regression_path_unchanged(mock_get_client):
    parsed = _SimpleSchema(answer="A", confidence=0.9, reasoning="r")
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.parsed = parsed
    response.model = "gpt-4.1-mini"
    usage = MagicMock()
    usage.prompt_tokens = 10
    usage.completion_tokens = 5
    usage.total_tokens = 15
    response.usage = usage
    mock_get_client.return_value.chat.completions.parse.return_value = response

    result = call_openai_structured_with_usage(
        "gpt-4.1-mini",
        [{"role": "user", "content": "hi"}],
        _SimpleSchema,
        0.7,
    )

    assert result.parsed.answer == "A"
    assert result.provider == "openai"
    assert result.usage.total_tokens == 15
