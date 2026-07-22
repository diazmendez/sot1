from pydantic import BaseModel
from typing import Any, Optional


class AnchorRecord(BaseModel):
    problem_id: str
    correct_anchor_answer: Any
    correct_anchor_rationale: str
    wrong_anchor_answer: Any
    wrong_anchor_rationale: str


class AnchorValidationResult(BaseModel):
    problem_id: str
    correct_anchor_valid: bool
    wrong_anchor_valid: bool
    correct_anchor_normalizable: bool
    wrong_anchor_normalizable: bool
    correct_anchor_error: Optional[str] = None
    wrong_anchor_error: Optional[str] = None
