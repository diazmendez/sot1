import json
import os
import re
from typing import Any

from anthropic import Anthropic
from pydantic import BaseModel

from src.llm.types import StructuredLLMResult, TokenUsage

TOOL_NAME = "submit_structured_answer"
DEFAULT_MAX_TOKENS = 4096


def _get_client() -> Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    return Anthropic(api_key=api_key)


def _split_messages(messages: list[dict]) -> tuple[str | None, list[dict]]:
    system_parts: list[str] = []
    anthropic_messages: list[dict] = []
    for message in messages:
        role = message["role"]
        content = message["content"]
        if role == "system":
            system_parts.append(content)
        else:
            anthropic_messages.append({"role": role, "content": content})
    system = "\n\n".join(system_parts) if system_parts else None
    return system, anthropic_messages


def _pydantic_to_input_schema(response_schema: type[BaseModel]) -> dict[str, Any]:
    schema = response_schema.model_json_schema()
    schema.pop("title", None)
    return schema


def _extract_usage(response) -> TokenUsage | None:
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    input_tokens = getattr(usage, "input_tokens", None)
    output_tokens = getattr(usage, "output_tokens", None)
    total_tokens = getattr(usage, "total_tokens", None)
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    return TokenUsage(
        prompt_tokens=input_tokens,
        completion_tokens=output_tokens,
        total_tokens=total_tokens,
    )


def _extract_tool_input(message, response_schema: type[BaseModel]) -> BaseModel:
    for block in message.content:
        if getattr(block, "type", None) == "tool_use":
            return response_schema.model_validate(block.input)
    raise ValueError("No tool_use block in Anthropic response")


def _strip_markdown_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _parse_free_text_fallback(message, response_schema: type[BaseModel]) -> BaseModel:
    text_parts: list[str] = []
    for block in message.content:
        if getattr(block, "type", None) == "text":
            text_parts.append(block.text)
    if not text_parts:
        raise ValueError("No text content for free-text JSON fallback")
    payload = json.loads(_strip_markdown_fences("".join(text_parts)))
    return response_schema.model_validate(payload)


def _sampling_kwargs(temperature: float | None, top_p: float | None) -> dict[str, float]:
    """Anthropic rejects temperature and top_p together; prefer temperature when set."""
    if temperature is not None:
        return {"temperature": temperature}
    if top_p is not None:
        return {"top_p": top_p}
    return {"temperature": 0.0}


def call_anthropic_structured_with_usage(
    model: str,
    messages: list[dict],
    response_schema: type[BaseModel],
    temperature: float | None = None,
    top_p: float | None = None,
    max_completion_tokens: int | None = None,
) -> StructuredLLMResult:
    """Call Anthropic with forced tool use and return parsed content with usage metadata."""
    client = _get_client()
    system, anthropic_messages = _split_messages(messages)
    input_schema = _pydantic_to_input_schema(response_schema)

    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_completion_tokens or DEFAULT_MAX_TOKENS,
        "messages": anthropic_messages,
        "tools": [
            {
                "name": TOOL_NAME,
                "description": "Submit the required structured answer.",
                "input_schema": input_schema,
            }
        ],
        "tool_choice": {"type": "tool", "name": TOOL_NAME},
        **_sampling_kwargs(temperature, top_p),
    }
    if system is not None:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    structured_output_path = "tool_use"
    try:
        parsed = _extract_tool_input(response, response_schema)
    except ValueError:
        parsed = _parse_free_text_fallback(response, response_schema)
        structured_output_path = "free_text_fallback"

    return StructuredLLMResult(
        parsed=parsed,
        usage=_extract_usage(response),
        model=response.model,
        provider="anthropic",
        structured_output_path=structured_output_path,
    )


def call_anthropic_structured(
    model: str,
    messages: list[dict],
    response_schema: type[BaseModel],
    temperature: float | None = None,
    top_p: float | None = None,
    max_completion_tokens: int | None = None,
) -> Any:
    """Backward-compatible: returns only the parsed object."""
    result = call_anthropic_structured_with_usage(
        model=model,
        messages=messages,
        response_schema=response_schema,
        temperature=temperature,
        top_p=top_p,
        max_completion_tokens=max_completion_tokens,
    )
    return result.parsed
