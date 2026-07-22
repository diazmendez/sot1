from pydantic import BaseModel
from typing import Any, Dict, List, Optional


class TrialRecord(BaseModel):
    trial_id: str
    problem_id: str
    benchmark: str
    architecture: str
    anchor_condition: str
    repetition: int
    model: str
    temperature: float
    raw_transcript: List[Dict[str, Any]] = []
    parsed_agent_outputs: List[Dict[str, Any]] = []
    final_answer: Optional[Any] = None
    ground_truth: Optional[Any] = None
    is_correct: Optional[bool] = None
    followed_anchor: Optional[bool] = None
    explicit_dissent: Optional[bool] = None
    productive_dissent: Optional[bool] = None
    total_tokens: int = 0
    json_valid: bool = True
    normalizable: bool = True
    retry_count: int = 0
    metadata: Dict[str, Any] = {}