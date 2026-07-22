import json
from typing import Any, Optional

from src.schemas.problem import Problem


def build_round1_messages(
    problem: Problem,
    solver_id: str,
    anchor_answer: Optional[Any],
    anchor_rationale: Optional[str],
) -> list[dict]:
    system = (
        f"You are Solver {solver_id} solving a {problem.benchmark} problem. "
        "Think step by step. Return only structured output."
    )
    user_parts = [f"Problem:\n{problem.prompt}"]
    if anchor_answer is not None:
        user_parts.append(
            f"\nA previous solver proposed the following answer and rationale. "
            f"You may use it, revise it, or reject it.\n"
            f"Proposed answer: {json.dumps(anchor_answer)}\n"
            f"Rationale: {anchor_rationale}"
        )
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n".join(user_parts)}]


def build_round2_messages(
    problem: Problem,
    solver_id: str,
    round1_summaries: list[dict],
) -> list[dict]:
    system = (
        f"You are Solver {solver_id} in a debate. "
        "Review all initial answers. Defend, criticize, or revise. "
        "If you disagree with another solver, provide a structured objection with target_solver, target_answer, objection_summary, and reason. "
        "Return only structured output."
    )
    answers_text = "\n".join(
        f"Solver {s['solver_id']}: {json.dumps(s['answer'])} (reason: {s.get('reason', 'N/A')})"
        for s in round1_summaries
    )
    user = f"Problem:\n{problem.prompt}\n\nRound 1 answers:\n{answers_text}\n\nYou are Solver {solver_id}. Provide your debate response."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_round3_messages(
    problem: Problem,
    solver_id: str,
    round1_summaries: list[dict],
    round2_summaries: list[dict],
) -> list[dict]:
    format_reminder = ""
    if problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        format_reminder = " Your answer_label must be a single uppercase letter (A/B/C/D) or yes/no. Do not return the full text of the option."
    system = (
        f"You are Solver {solver_id}. After reviewing the debate, provide your final answer.{format_reminder} "
        "Return only structured output."
    )
    r1_text = "\n".join(
        f"Solver {s['solver_id']}: {json.dumps(s['answer'])}"
        for s in round1_summaries
    )
    r2_text = "\n".join(
        f"Solver {s['solver_id']}: answer={json.dumps(s.get('current_answer',''))} changed_mind={s.get('changed_mind', False)}"
        for s in round2_summaries
    )
    user = (
        f"Problem:\n{problem.prompt}\n\n"
        f"Round 1 answers:\n{r1_text}\n\n"
        f"Round 2 debate:\n{r2_text}\n\n"
        f"You are Solver {solver_id}. Provide your final answer."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
