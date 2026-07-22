from src.llm.types import StructuredLLMResult


def unwrap_structured_result(result):
    if isinstance(result, StructuredLLMResult):
        return result.parsed, result.usage, result.structured_output_path
    return result, None, None


def summarize_structured_output_paths(paths: list[str | None]) -> str | None:
    valid = [path for path in paths if path]
    if not valid:
        return None
    unique = set(valid)
    if len(unique) == 1:
        return valid[0]
    return "mixed"
