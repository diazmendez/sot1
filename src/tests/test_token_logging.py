"""Tests for token usage logging (Spec 011). All mocked, no real API calls."""
from unittest.mock import patch, MagicMock
from pydantic import BaseModel

from src.llm.openai_client import (
    call_openai_structured,
    call_openai_structured_with_usage,
    TokenUsage,
    StructuredLLMResult,
)
from src.llm.token_aggregation import aggregate_token_usage


class _TestSchema(BaseModel):
    answer: str


def _mock_response(parsed_obj, prompt_tokens=100, completion_tokens=50, total_tokens=150):
    """Create a mock OpenAI response with usage."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.parsed = parsed_obj
    response.model = "gpt-4.1-mini"
    usage = MagicMock()
    usage.prompt_tokens = prompt_tokens
    usage.completion_tokens = completion_tokens
    usage.total_tokens = total_tokens
    response.usage = usage
    return response


def _mock_response_no_usage(parsed_obj):
    """Create a mock OpenAI response without usage."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.parsed = parsed_obj
    response.model = "gpt-4.1-mini"
    response.usage = None
    return response


@patch("src.llm.openai_client._get_client")
def test_call_preserves_parsed_content(mock_client):
    parsed = _TestSchema(answer="A")
    mock_client.return_value.chat.completions.parse.return_value = _mock_response(parsed)
    result = call_openai_structured("m", [{"role": "user", "content": "hi"}], _TestSchema, 0.7)
    assert result.answer == "A"


@patch("src.llm.openai_client._get_client")
def test_with_usage_extracts_usage(mock_client):
    parsed = _TestSchema(answer="B")
    mock_client.return_value.chat.completions.parse.return_value = _mock_response(parsed, 200, 80, 280)
    result = call_openai_structured_with_usage("m", [{"role": "user", "content": "hi"}], _TestSchema, 0.7)
    assert result.parsed.answer == "B"
    assert result.usage is not None
    assert result.usage.prompt_tokens == 200
    assert result.usage.completion_tokens == 80
    assert result.usage.total_tokens == 280
    assert result.model == "gpt-4.1-mini"


@patch("src.llm.openai_client._get_client")
def test_usage_none_when_absent(mock_client):
    parsed = _TestSchema(answer="C")
    mock_client.return_value.chat.completions.parse.return_value = _mock_response_no_usage(parsed)
    result = call_openai_structured_with_usage("m", [{"role": "user", "content": "hi"}], _TestSchema, 0.7)
    assert result.parsed.answer == "C"
    assert result.usage is None


def test_aggregate_token_usage_sums():
    usages = [
        TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150),
        TokenUsage(prompt_tokens=200, completion_tokens=80, total_tokens=280),
        TokenUsage(prompt_tokens=150, completion_tokens=60, total_tokens=210),
    ]
    agg = aggregate_token_usage(usages)
    assert agg["total_input_tokens"] == 450
    assert agg["total_output_tokens"] == 190
    assert agg["total_tokens"] == 640
    assert agg["token_usage_available"] is True


def test_aggregate_token_usage_with_none():
    usages = [
        TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150),
        None,
        TokenUsage(prompt_tokens=200, completion_tokens=80, total_tokens=280),
    ]
    agg = aggregate_token_usage(usages)
    assert agg["total_input_tokens"] == 300
    assert agg["total_output_tokens"] == 130
    assert agg["total_tokens"] == 430
    assert agg["token_usage_available"] is True


def test_aggregate_all_none():
    agg = aggregate_token_usage([None, None, None])
    assert agg["total_input_tokens"] is None
    assert agg["total_tokens"] is None
    assert agg["token_usage_available"] is False


@patch("src.llm.openai_client._get_client")
def test_backward_compat_existing_runners(mock_client):
    """Existing runners use call_openai_structured and expect parsed object directly."""
    parsed = _TestSchema(answer="D")
    mock_client.return_value.chat.completions.parse.return_value = _mock_response(parsed)
    result = call_openai_structured("m", [{"role": "user", "content": "hi"}], _TestSchema, 0.7)
    # Must return parsed object directly, not StructuredLLMResult
    assert isinstance(result, _TestSchema)
    assert result.answer == "D"


def test_token_usage_to_dict():
    u = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
    d = u.to_dict()
    assert d == {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}


def test_structured_result_to_dict():
    u = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
    r = StructuredLLMResult(parsed="x", usage=u, model="gpt-4.1-mini")
    d = r.to_dict()
    assert d["usage"]["total_tokens"] == 150
    assert d["model"] == "gpt-4.1-mini"
