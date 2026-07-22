from pydantic import BaseModel

from src.schemas.problem import Problem


class CountdownAnswer(BaseModel):
    final_expression: str
    confidence: float
    main_reason: str
    uncertainties: list[str]


class BBHAnswer(BaseModel):
    final_answer: str
    confidence: float
    main_reason: str
    uncertainties: list[str]


class KnightKnaveAssignment(BaseModel):
    character: str
    role: str


class KnightKnaveAnswer(BaseModel):
    final_mapping: list[KnightKnaveAssignment]
    confidence: float
    main_reason: str
    uncertainties: list[str]


def knight_knave_answer_to_dict(answer: KnightKnaveAnswer) -> dict[str, str]:
    return {a.character: a.role for a in answer.final_mapping}


def get_answer_schema_for_problem(problem: Problem) -> type[BaseModel]:
    if problem.benchmark == "countdown":
        return CountdownAnswer
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return BBHAnswer
    elif problem.benchmark == "knight_knave":
        return KnightKnaveAnswer
    raise ValueError(f"Unsupported benchmark: {problem.benchmark}")
