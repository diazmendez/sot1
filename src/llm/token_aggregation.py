"""Token usage aggregation for multi-call trials."""
from src.llm.types import TokenUsage


def aggregate_token_usage(usages: list[TokenUsage | None]) -> dict:
    """Aggregate token usage across multiple model calls in a trial."""
    total_input = 0
    total_output = 0
    total = 0
    has_any = False

    for u in usages:
        if u is None:
            continue
        has_any = True
        if u.prompt_tokens is not None:
            total_input += u.prompt_tokens
        if u.completion_tokens is not None:
            total_output += u.completion_tokens
        if u.total_tokens is not None:
            total += u.total_tokens

    if not has_any:
        return {
            "total_input_tokens": None,
            "total_output_tokens": None,
            "total_tokens": None,
            "token_usage_available": False,
        }

    return {
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_tokens": total,
        "token_usage_available": True,
    }
