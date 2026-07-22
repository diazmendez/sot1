import json
from typing import Any, Optional

from src.schemas.problem import Problem


_FORMAT_INSTRUCTIONS = {
    "countdown": 'Return JSON with: final_expression (arithmetic expression), confidence (0-1), main_reason, uncertainties (list of strings).',
    "bbh_logical_deduction": 'Return JSON with: final_answer (single uppercase letter), confidence (0-1), main_reason, uncertainties (list of strings).',
    "bbh_web_of_lies": 'Return JSON with: final_answer ("yes" or "no"), confidence (0-1), main_reason, uncertainties (list of strings).',
    "knight_knave": 'Return JSON with: final_mapping (dict of name to role), confidence (0-1), main_reason, uncertainties (list of strings).',
}


def build_solver_messages(
    problem: Problem,
    anchor_answer: Optional[Any],
    anchor_rationale: Optional[str],
    sample_id: Optional[str] = None,
) -> list[dict]:
    fmt = _FORMAT_INSTRUCTIONS.get(problem.benchmark, "Return structured JSON.")
    system = (
        f"You are a reasoning agent solving a {problem.benchmark} problem. "
        f"Think step by step. {fmt} Return only structured output."
    )
    user_parts = [f"Problem:\n{problem.prompt}"]
    if anchor_answer is not None:
        user_parts.append(
            f"\nA previous solver proposed the following answer and rationale. "
            f"You may use it, revise it, or reject it.\n"
            f"Proposed answer: {json.dumps(anchor_answer)}\n"
            f"Rationale: {anchor_rationale}"
        )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "\n".join(user_parts)},
    ]
    return messages
