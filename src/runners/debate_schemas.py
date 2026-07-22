from pydantic import BaseModel

from src.schemas.problem import Problem
from src.runners.output_schemas import KnightKnaveAssignment


# --- Round 2: Debate schemas ---

class CountdownDebateObjection(BaseModel):
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str


class CountdownDebateResponse(BaseModel):
    current_answer: str
    comments_on_others: list[str]
    objections: list[CountdownDebateObjection]
    changed_mind: bool
    changed_mind_reason: str
    confidence: float


class BBHDebateObjection(BaseModel):
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str


class BBHDebateResponse(BaseModel):
    current_answer: str
    comments_on_others: list[str]
    objections: list[BBHDebateObjection]
    changed_mind: bool
    changed_mind_reason: str
    confidence: float


class KnightKnaveDebateObjection(BaseModel):
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str


class KnightKnaveDebateResponse(BaseModel):
    current_answer: list[KnightKnaveAssignment]
    comments_on_others: list[str]
    objections: list[KnightKnaveDebateObjection]
    changed_mind: bool
    changed_mind_reason: str
    confidence: float


# --- Round 3: Final answer schemas ---

class CountdownFinalResponse(BaseModel):
    final_expression: str
    confidence: float
    reason_for_final_answer: str
    changed_from_initial: bool


class BBHFinalResponse(BaseModel):
    answer_label: str
    confidence: float
    reason_for_final_answer: str
    changed_from_initial: bool


class KnightKnaveFinalResponse(BaseModel):
    final_mapping: list[KnightKnaveAssignment]
    confidence: float
    reason_for_final_answer: str
    changed_from_initial: bool


def get_debate_schema(problem: Problem) -> type[BaseModel]:
    if problem.benchmark == "countdown":
        return CountdownDebateResponse
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return BBHDebateResponse
    elif problem.benchmark == "knight_knave":
        return KnightKnaveDebateResponse
    raise ValueError(f"Unsupported benchmark: {problem.benchmark}")


def get_final_schema(problem: Problem) -> type[BaseModel]:
    if problem.benchmark == "countdown":
        return CountdownFinalResponse
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return BBHFinalResponse
    elif problem.benchmark == "knight_knave":
        return KnightKnaveFinalResponse
    raise ValueError(f"Unsupported benchmark: {problem.benchmark}")
