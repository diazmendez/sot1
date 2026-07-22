"""Prompt builders for Dissent-Preserving Runner rounds 2-6."""
import json
from typing import Any

from src.schemas.problem import Problem


def build_critique_messages(problem: Problem, solver_id: str, r1_summaries: list[dict], early_convergence: bool) -> list[dict]:
    convergence_note = ""
    if early_convergence:
        convergence_note = " All solvers initially agreed. Do not invent objections if none are substantive. Empty objections are acceptable."
    system = (
        f"You are Solver {solver_id} reviewing other solvers' answers.{convergence_note} "
        "If you find a substantive flaw, provide a structured objection with target_solver, target_answer, objection_summary, reason, alternative_answer, and confidence_in_objection. "
        "If no substantive objection exists, return empty objections and explain in no_objection_reason. "
        "Return only structured output."
    )
    answers_text = "\n".join(
        f"Solver {s['solver_id']}: {json.dumps(s['answer'])} (reason: {s.get('reason', 'N/A')})"
        for s in r1_summaries
    )
    user = f"Problem:\n{problem.prompt}\n\nRound 1 answers:\n{answers_text}\n\nYou are Solver {solver_id}. Provide your critique."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_revision_messages(problem: Problem, solver_id: str, r1_summaries: list[dict], r2_summaries: list[dict]) -> list[dict]:
    fmt = ""
    if problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        fmt = " Your revised_answer_label must be a single uppercase letter (A/B/C/D) or yes/no."
    system = (
        f"You are Solver {solver_id}. Review objections and provide your revised answer.{fmt} "
        "Return only structured output."
    )
    r1_text = "\n".join(f"Solver {s['solver_id']}: {json.dumps(s['answer'])}" for s in r1_summaries)
    r2_text = "\n".join(f"Solver {s['solver_id']}: objections={json.dumps(s.get('objections', []))}" for s in r2_summaries)
    user = f"Problem:\n{problem.prompt}\n\nRound 1:\n{r1_text}\n\nRound 2 objections:\n{r2_text}\n\nYou are Solver {solver_id}. Provide revised answer."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_reconciler_messages(problem: Problem, r1_summaries: list[dict], r2_summaries: list[dict], r3_summaries: list[dict], early_convergence: bool) -> list[dict]:
    system = (
        "You are the Reconciler. Summarize the state of the debate. "
        "Identify majority and minority answers. Mark objections as live/resolved/weak/formatting_only. "
        "Preserve an objection (preserve=True) only if it has substantive reasoning. "
        "Do not preserve empty, stylistic, or unsupported objections. "
        "Return only structured output."
    )
    r1_text = "\n".join(f"Solver {s['solver_id']}: {json.dumps(s['answer'])}" for s in r1_summaries)
    r2_text = "\n".join(f"Solver {s['solver_id']}: {json.dumps(s.get('objections', []))}" for s in r2_summaries)
    r3_text = "\n".join(f"Solver {s['solver_id']}: {json.dumps(s.get('revised_answer', ''))}" for s in r3_summaries)
    user = (
        f"Problem:\n{problem.prompt}\n\n"
        f"Round 1 answers:\n{r1_text}\n\n"
        f"Round 2 objections:\n{r2_text}\n\n"
        f"Round 3 revised answers:\n{r3_text}\n\n"
        f"Early convergence: {early_convergence}\n\n"
        "Produce reconciler summary."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_judge_messages(problem: Problem, r1_summaries: list[dict], r2_summaries: list[dict], r3_summaries: list[dict], reconciler_output: dict) -> list[dict]:
    fmt = ""
    if problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        fmt = " Your final_answer must be a single uppercase letter (A/B/C/D) or yes/no."
    elif problem.benchmark == "countdown":
        fmt = " Your final_answer must be an arithmetic expression."
    elif problem.benchmark == "knight_knave":
        fmt = ' Your final_answer must be a JSON object mapping character names to roles, e.g. {"Alice": "Knight", "Bob": "Knave"}.'
    system = (
        "You are the Judge. Select the final answer.{} "
        "Address all preserved live objections. Explain whether minority reasoning changed the answer. "
        "final_answer_source must be exactly one of: majority, minority, reconciled, fallback. "
        "Return only structured output.".format(fmt)
    )
    preserved = [o for o in reconciler_output.get("live_objections", []) if o.get("preserve")]
    user = (
        f"Problem:\n{problem.prompt}\n\n"
        f"Reconciler majority: {reconciler_output.get('majority_answer', '')}\n"
        f"Reconciler minority: {json.dumps(reconciler_output.get('minority_answers', []))}\n"
        f"Preserved live objections: {json.dumps(preserved)}\n"
        f"Recommended source: {reconciler_output.get('recommended_final_answer_source', 'majority')}\n\n"
        "Produce final judgment."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_judge_revision_messages(problem: Problem, judge_output: dict, missing_ids: list[str]) -> list[dict]:
    fmt = ""
    if problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        fmt = " Your final_answer must be a single uppercase letter (A/B/C/D) or yes/no."
    system = (
        "You are the Judge. The Auditor found you missed some preserved objections.{} "
        "Address the missing objections and revise if needed. "
        "Return only structured output.".format(fmt)
    )
    user = (
        f"Your previous answer: {json.dumps(judge_output.get('final_answer', ''))}\n"
        f"Missing objection IDs to address: {json.dumps(missing_ids)}\n"
        "Revise your judgment to address these."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_auditor_messages(reconciler_output: dict, judge_output: dict) -> list[dict]:
    system = (
        "You are the Auditor. Check whether all preserved live objections were addressed by the Judge. "
        "Return only structured output."
    )
    preserved_ids = [o["id"] for o in reconciler_output.get("live_objections", []) if o.get("preserve")]
    addressed_ids = judge_output.get("addressed_objection_ids", [])
    user = (
        f"Preserved objection IDs: {json.dumps(preserved_ids)}\n"
        f"Judge addressed IDs: {json.dumps(addressed_ids)}\n"
        "Check coverage."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
