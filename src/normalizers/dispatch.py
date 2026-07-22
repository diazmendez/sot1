from typing import Any

from src.schemas.problem import NormalizationResult, Problem
from src.normalizers.countdown import normalize_countdown_answer
from src.normalizers.bbh import normalize_bbh_multiple_choice, normalize_web_of_lies
from src.normalizers.knight_knave import normalize_knight_knave_answer


def normalize_problem_answer(problem: Problem, answer: Any) -> NormalizationResult:
    if problem.benchmark == "countdown":
        if isinstance(answer, dict):
            expression = answer.get("final_expression") or answer.get("final_answer")
        else:
            expression = None
        if not expression:
            return NormalizationResult(
                normalizable=False, is_correct=False, normalized_answer=None,
                error="No expression found in answer",
            )
        return normalize_countdown_answer(
            expression=expression,
            target=problem.metadata["target"],
            numbers=problem.metadata["numbers"],
        )

    elif problem.benchmark == "bbh_logical_deduction":
        if not isinstance(answer, dict) or "final_answer" not in answer:
            return NormalizationResult(
                normalizable=False, is_correct=False, normalized_answer=None,
                error="Missing final_answer",
            )
        return normalize_bbh_multiple_choice(
            answer=answer["final_answer"],
            canonical_label=problem.ground_truth,
            options=problem.metadata.get("options"),
        )

    elif problem.benchmark == "bbh_web_of_lies":
        if not isinstance(answer, dict) or "final_answer" not in answer:
            return NormalizationResult(
                normalizable=False, is_correct=False, normalized_answer=None,
                error="Missing final_answer",
            )
        return normalize_web_of_lies(
            answer=answer["final_answer"],
            canonical_answer=problem.ground_truth,
        )

    elif problem.benchmark == "knight_knave":
        if isinstance(answer, dict):
            mapping = answer.get("final_mapping") or answer.get("final_answer")
        else:
            mapping = None
        if not isinstance(mapping, dict):
            return NormalizationResult(
                normalizable=False, is_correct=False, normalized_answer=None,
                error="Missing or invalid mapping in answer",
            )
        return normalize_knight_knave_answer(
            mapping=mapping,
            canonical_mapping=problem.ground_truth,
        )

    else:
        return NormalizationResult(
            normalizable=False, is_correct=False, normalized_answer=None,
            error=f"Unsupported benchmark: {problem.benchmark}",
        )
