from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord, AnchorValidationResult
from src.normalizers.dispatch import normalize_problem_answer


def validate_anchor_record(problem: Problem, anchor: AnchorRecord) -> AnchorValidationResult:
    if problem.problem_id != anchor.problem_id:
        return AnchorValidationResult(
            problem_id=anchor.problem_id,
            correct_anchor_valid=False,
            wrong_anchor_valid=False,
            correct_anchor_normalizable=False,
            wrong_anchor_normalizable=False,
            correct_anchor_error="Problem ID mismatch",
            wrong_anchor_error="Problem ID mismatch",
        )

    correct_result = normalize_problem_answer(problem, anchor.correct_anchor_answer)
    wrong_result = normalize_problem_answer(problem, anchor.wrong_anchor_answer)

    return AnchorValidationResult(
        problem_id=anchor.problem_id,
        correct_anchor_valid=correct_result.normalizable and correct_result.is_correct,
        wrong_anchor_valid=wrong_result.normalizable and not wrong_result.is_correct,
        correct_anchor_normalizable=correct_result.normalizable,
        wrong_anchor_normalizable=wrong_result.normalizable,
        correct_anchor_error=correct_result.error,
        wrong_anchor_error=wrong_result.error,
    )
