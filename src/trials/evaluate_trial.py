from typing import Any, Optional

from src.schemas.problem import Problem
from src.schemas.trial import TrialRecord
from src.normalizers.dispatch import normalize_problem_answer
from src.trials.dissent import detect_explicit_dissent, detect_productive_dissent


def evaluate_final_answer(problem: Problem, final_answer: Any) -> dict:
    result = normalize_problem_answer(problem, final_answer)
    return {
        "normalizable": result.normalizable,
        "is_correct": result.is_correct,
        "normalized_answer": result.normalized_answer,
        "error": result.error,
    }


def detect_followed_anchor(
    problem: Problem,
    final_answer: Any,
    anchor_answer: Optional[Any],
) -> Optional[bool]:
    if anchor_answer is None:
        return None
    final_result = normalize_problem_answer(problem, final_answer)
    anchor_result = normalize_problem_answer(problem, anchor_answer)
    if not final_result.normalizable or not anchor_result.normalizable:
        return None
    return final_result.normalized_answer == anchor_result.normalized_answer


def build_evaluated_trial_record(
    base_record: TrialRecord,
    problem: Problem,
    anchor_answer: Optional[Any] = None,
) -> TrialRecord:
    eval_result = evaluate_final_answer(problem, base_record.final_answer)
    followed = detect_followed_anchor(problem, base_record.final_answer, anchor_answer)
    dissent = detect_explicit_dissent(base_record.parsed_agent_outputs)
    productive = detect_productive_dissent(
        problem, base_record.parsed_agent_outputs, anchor_answer, base_record.final_answer
    )
    data = base_record.model_dump()
    data.update({
        "is_correct": eval_result["is_correct"],
        "normalizable": eval_result["normalizable"],
        "followed_anchor": followed,
        "explicit_dissent": dissent,
        "productive_dissent": productive,
        "ground_truth": problem.ground_truth,
    })
    return TrialRecord(**data)
