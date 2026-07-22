from dataclasses import dataclass
from typing import Any


@dataclass
class TokenUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None

    @property
    def input_tokens(self) -> int | None:
        return self.prompt_tokens

    @property
    def output_tokens(self) -> int | None:
        return self.completion_tokens

    def to_dict(self) -> dict:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class StructuredLLMResult:
    parsed: Any
    usage: TokenUsage | None = None
    model: str | None = None
    provider: str = "openai"
    structured_output_path: str = "native"

    def to_dict(self) -> dict:
        return {
            "usage": self.usage.to_dict() if self.usage else None,
            "model": self.model,
            "provider": self.provider,
            "structured_output_path": self.structured_output_path,
        }
