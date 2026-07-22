from pydantic import BaseModel
from typing import Any, Dict, Optional


class Problem(BaseModel):
    problem_id: str
    benchmark: str
    prompt: str
    ground_truth: Any
    metadata: Dict[str, Any] = {}


class NormalizationResult(BaseModel):
    normalizable: bool
    is_correct: bool
    normalized_answer: Optional[Any] = None
    error: Optional[str] = None