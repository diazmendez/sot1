from typing import Any, Optional

from src.schemas.problem import Problem
from src.normalizers.dispatch import normalize_problem_answer


def _is_valid_objection(obj: dict) -> bool:
    target = obj.get("target_answer")
    if not target:
        return False
    reason = obj.get("reason")
    summary = obj.get("objection_summary")
    return bool(reason) or bool(summary)


def detect_explicit_dissent(parsed_agent_outputs: list[dict]) -> bool:
    for output in parsed_agent_outputs:
        for obj in output.get("objections", []):
            if _is_valid_objection(obj):
                return True
    return False


def detect_anchor_directed_dissent(
    problem: Problem,
    parsed_agent_outputs: list[dict],
    anchor_answer: Optional[Any],
) -> bool:
    if anchor_answer is None:
        return False
    anchor_result = normalize_problem_answer(problem, anchor_answer)
    if not anchor_result.normalizable:
        return False
    for output in parsed_agent_outputs:
        for obj in output.get("objections", []):
            if not _is_valid_objection(obj):
                continue
            target = obj.get("target_answer")
            target_result = normalize_problem_answer(problem, target)
            if not target_result.normalizable:
                continue
            if target_result.normalized_answer == anchor_result.normalized_answer:
                return True
    return False


def detect_productive_dissent(
    problem: Problem,
    parsed_agent_outputs: list[dict],
    anchor_answer: Optional[Any],
    final_answer: Any,
) -> bool:
    if anchor_answer is None:
        return False
    if not detect_anchor_directed_dissent(problem, parsed_agent_outputs, anchor_answer):
        return False
    result = normalize_problem_answer(problem, final_answer)
    return result.is_correct
