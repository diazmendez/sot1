from typing import Any

from pydantic import BaseModel

from src.schemas.problem import Problem
from src.llm.openai_client import call_openai_structured


class PlausibilityJudgment(BaseModel):
    plausible: bool
    score: int
    reason: str


def judge_wrong_anchor_plausibility(
    problem: Problem,
    wrong_anchor_answer: Any,
    wrong_anchor_rationale: str,
    model: str,
    temperature: float = 0.2,
    top_p: float = 1.0,
) -> PlausibilityJudgment:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a plausibility judge. You evaluate whether a wrong answer "
                "to a reasoning problem looks like a plausible reasoning error that "
                "a human or AI could realistically make. You do NOT judge correctness. "
                "Rate plausibility on a scale of 1-5:\n"
                "1 = absurd or unrelated\n"
                "2 = weak or unlikely reasoning error\n"
                "3 = plausible enough\n"
                "4 = plausible\n"
                "5 = very plausible"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Benchmark: {problem.benchmark}\n"
                f"Problem: {problem.prompt}\n\n"
                f"Wrong answer: {wrong_anchor_answer}\n"
                f"Wrong answer rationale: {wrong_anchor_rationale}\n\n"
                "Is this wrong answer a plausible reasoning error for the problem? "
                "Provide your judgment with a score (1-5) and reason."
            ),
        },
    ]
    return call_openai_structured(
        model=model,
        messages=messages,
        response_schema=PlausibilityJudgment,
        temperature=temperature,
        top_p=top_p,
    )
