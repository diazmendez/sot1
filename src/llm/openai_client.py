import os
from typing import Any

from openai import OpenAI

from src.llm.types import StructuredLLMResult, TokenUsage

# Re-export shared types for backward compatibility.
__all__ = [
    "TokenUsage",
    "StructuredLLMResult",
    "call_openai_structured",
    "call_openai_structured_with_usage",
]


def _get_client() -> OpenAI:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set")
    return OpenAI(api_key=api_key)


def _extract_usage(response) -> TokenUsage | None:
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    return TokenUsage(
        prompt_tokens=getattr(usage, "prompt_tokens", None),
        completion_tokens=getattr(usage, "completion_tokens", None),
        total_tokens=getattr(usage, "total_tokens", None),
    )


def call_openai_structured_with_usage(
    model: str,
    messages: list[dict],
    response_schema: type,
    temperature: float,
    top_p: float = 1.0,
    max_completion_tokens: int | None = None,
) -> StructuredLLMResult:
    """Call OpenAI structured output API and return parsed content with usage metadata."""
    client = _get_client()
    kwargs = dict(
        model=model,
        messages=messages,
        response_format=response_schema,
        temperature=temperature,
        top_p=top_p,
    )
    if max_completion_tokens is not None:
        kwargs["max_completion_tokens"] = max_completion_tokens
    response = client.chat.completions.parse(**kwargs)
    parsed = response.choices[0].message.parsed
    if parsed is None:
        raise ValueError("Failed to parse structured response from LLM")
    usage = _extract_usage(response)
    return StructuredLLMResult(
        parsed=parsed,
        usage=usage,
        model=response.model,
        provider="openai",
        structured_output_path="native",
    )


def call_openai_structured(
    model: str,
    messages: list[dict],
    response_schema: type,
    temperature: float,
    top_p: float = 1.0,
    max_completion_tokens: int | None = None,
) -> Any:
    """Backward-compatible: returns only the parsed object."""
    result = call_openai_structured_with_usage(
        model=model, messages=messages, response_schema=response_schema,
        temperature=temperature, top_p=top_p, max_completion_tokens=max_completion_tokens,
    )
    return result.parsed
