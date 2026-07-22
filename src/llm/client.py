"""Provider-routing LLM client for structured outputs."""
from typing import Any

from src.llm.anthropic_client import call_anthropic_structured_with_usage
from src.llm.openai_client import call_openai_structured_with_usage
from src.llm.types import StructuredLLMResult

CLAUDE_HAIKU_45_MODEL = "claude-haiku-4-5-20251001"
CLAUDE_HAIKU_45_LABEL = "claude_haiku_4_5"


def infer_provider(model: str, provider: str | None = None) -> str:
    if provider is not None:
        return provider
    if model.startswith("claude-"):
        return "anthropic"
    return "openai"


def call_structured_with_usage(
    model: str,
    messages: list[dict],
    response_schema: type,
    temperature: float,
    top_p: float = 1.0,
    max_completion_tokens: int | None = None,
    provider: str | None = None,
) -> StructuredLLMResult:
    selected = infer_provider(model, provider)
    if selected == "anthropic":
        return call_anthropic_structured_with_usage(
            model=model,
            messages=messages,
            response_schema=response_schema,
            temperature=temperature,
            top_p=top_p,
            max_completion_tokens=max_completion_tokens,
        )
    if selected != "openai":
        raise ValueError(f"Unsupported provider: {selected}")
    return call_openai_structured_with_usage(
        model=model,
        messages=messages,
        response_schema=response_schema,
        temperature=temperature,
        top_p=top_p,
        max_completion_tokens=max_completion_tokens,
    )


def call_structured(
    model: str,
    messages: list[dict],
    response_schema: type,
    temperature: float,
    top_p: float = 1.0,
    max_completion_tokens: int | None = None,
    provider: str | None = None,
) -> Any:
    """Backward-compatible: returns only the parsed object."""
    return call_structured_with_usage(
        model=model,
        messages=messages,
        response_schema=response_schema,
        temperature=temperature,
        top_p=top_p,
        max_completion_tokens=max_completion_tokens,
        provider=provider,
    ).parsed
