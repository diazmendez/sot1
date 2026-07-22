"""Dissent-Preserving Runner (Spec 007).

6-round protocol: solvers → cross-critique → revision → reconciler → judge → auditor.
"""
import uuid
from collections import Counter
from typing import Any

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.output_schemas import get_answer_schema_for_problem, knight_knave_answer_to_dict
from src.runners.dissent_preserving_schemas import (
    get_critique_schema, get_revision_schema,
    ReconcilerResponse, JudgeResponse, AuditorResponse,
)
from src.runners.dissent_preserving_prompts import (
    build_critique_messages, build_revision_messages,
    build_reconciler_messages, build_judge_messages,
    build_judge_revision_messages, build_auditor_messages,
)
from src.runners.anchor_conditions import get_anchor_for_call
from src.runners.debate_prompts import build_round1_messages
from src.normalizers.dispatch import normalize_problem_answer
from src.trials.evaluate_trial import build_evaluated_trial_record
from src.llm.client import call_structured_with_usage as call_openai_structured
from src.llm.result_utils import summarize_structured_output_paths, unwrap_structured_result
from src.llm.token_aggregation import aggregate_token_usage

_RETRY_INSTRUCTION = "Return only the required structured answer. Do not include extended reasoning."
_N_SOLVERS = 3
_VALID_SOURCES = {"majority", "minority", "reconciled", "fallback"}
_trial_usages: list = []
_trial_output_paths: list = []


def normalize_final_answer_source(value: str) -> str:
    """Map free-text source descriptions to strict enum values."""
    if not value:
        return "fallback"
    v = value.strip().lower()
    if v in _VALID_SOURCES:
        return v
    if "minority" in v:
        return "minority"
    if "majority" in v or "consensus" in v or "all solver" in v or "reconciler" in v:
        return "majority"
    if "reconcil" in v:
        return "reconciled"
    return "fallback"


def _call_with_retry(messages, schema, model, temperature, top_p):
    try:
        raw = call_openai_structured(model=model, messages=messages, response_schema=schema, temperature=temperature, top_p=top_p)
        parsed, usage, output_path = unwrap_structured_result(raw)
        _trial_usages.append(usage)
        _trial_output_paths.append(output_path)
        return parsed, None
    except Exception:
        pass
    retry_messages = [{**messages[0], "content": messages[0]["content"] + f"\n{_RETRY_INSTRUCTION}"}] + messages[1:]
    try:
        raw = call_openai_structured(model=model, messages=retry_messages, response_schema=schema, temperature=temperature, top_p=top_p)
        parsed, usage, output_path = unwrap_structured_result(raw)
        _trial_usages.append(usage)
        _trial_output_paths.append(output_path)
        return parsed, None
    except Exception as e2:
        return None, str(e2)


def _r1_to_answer(problem, response):
    if problem.benchmark == "countdown":
        return {"final_expression": response.final_expression}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": response.final_answer}
    elif problem.benchmark == "knight_knave":
        return {"final_mapping": knight_knave_answer_to_dict(response)}
    raise ValueError(f"Unsupported: {problem.benchmark}")


def _r3_to_answer(problem, response):
    if problem.benchmark == "countdown":
        return {"final_expression": response.revised_expression}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": response.revised_answer_label}
    elif problem.benchmark == "knight_knave":
        return {"final_mapping": {a.character: a.role for a in response.revised_mapping}}
    raise ValueError(f"Unsupported: {problem.benchmark}")


def _judge_to_answer(problem, judge_resp):
    """Convert judge final_answer string into normalizer-compatible dict."""
    import json as _json
    import re as _re
    if problem.benchmark == "countdown":
        return {"final_expression": judge_resp.final_answer}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": judge_resp.final_answer}
    elif problem.benchmark == "knight_knave":
        # Try JSON parse first
        try:
            mapping = _json.loads(judge_resp.final_answer)
            if isinstance(mapping, dict):
                return {"final_mapping": mapping}
        except (ValueError, TypeError):
            pass
        # Try to parse natural language: "Alice is a Knight, Bob is a Knave"
        mapping = {}
        characters = problem.metadata.get("characters", [])
        text = judge_resp.final_answer
        for char in characters:
            pattern = _re.compile(rf"{_re.escape(char)}\s+is\s+(?:a\s+)?(\w+)", _re.IGNORECASE)
            m = pattern.search(text)
            if m:
                mapping[char] = m.group(1).capitalize()
        if mapping:
            return {"final_mapping": mapping}
        return {"final_mapping": judge_resp.final_answer}
    raise ValueError(f"Unsupported: {problem.benchmark}")


def _check_early_convergence(problem, r1_responses, r1_answers):
    successful = [(r, a) for r, a in zip(r1_responses, r1_answers) if r is not None]
    if len(successful) < _N_SOLVERS:
        return False
    if any(r.confidence < 0.8 for r, _ in successful):
        return False
    normalized = []
    for _, ans in successful:
        r = normalize_problem_answer(problem, ans)
        if not r.normalizable:
            return False
        normalized.append(repr(r.normalized_answer))
    return len(set(normalized)) == 1


def _majority_aggregate(problem, answers_with_conf):
    """Deterministic fallback: majority/confidence/first."""
    normalized = []
    for a in answers_with_conf:
        r = normalize_problem_answer(problem, a["answer"])
        normalized.append((a, r))
    normalizable = [(a, r) for a, r in normalized if r.normalizable]
    if len(normalizable) >= 2:
        counts = Counter()
        first = {}
        for a, r in normalizable:
            key = repr(r.normalized_answer)
            counts[key] += 1
            if key not in first:
                first[key] = a
        best_key, best_count = counts.most_common(1)[0]
        if best_count >= 2:
            return first[best_key]["answer"], "majority"
        best = max(normalizable, key=lambda x: x[0]["confidence"])
        return best[0]["answer"], "reconciled"
    elif normalizable:
        return normalizable[0][0]["answer"], "reconciled"
    elif answers_with_conf:
        return answers_with_conf[0]["answer"], "fallback"
    return None, "fallback"


def run_dissent_preserving_trial(
    problem: Problem,
    anchor_record: AnchorRecord,
    anchor_condition: str,
    model: str,
    temperature: float,
    repetition: int,
    top_p: float = 1.0,
) -> TrialRecord:
    errors = []
    raw_transcript = []
    parsed_agent_outputs = []
    _trial_usages.clear()
    _trial_output_paths.clear()

    # === Round 1: Independent answers ===
    r1_schema = get_answer_schema_for_problem(problem)
    r1_responses = []
    r1_answers = []
    r1_summaries = []

    for i in range(_N_SOLVERS):
        anchor_answer, anchor_rationale = get_anchor_for_call(anchor_record, anchor_condition, i, _N_SOLVERS)
        messages = build_round1_messages(problem, str(i + 1), anchor_answer, anchor_rationale)
        response, error = _call_with_retry(messages, r1_schema, model, temperature, top_p)
        raw_transcript.append({"round": 1, "solver": i + 1})
        if response:
            r1_responses.append(response)
            ans = _r1_to_answer(problem, response)
            r1_answers.append(ans)
            parsed_agent_outputs.append({"round": 1, "solver": i + 1, **response.model_dump()})
            r1_summaries.append({"solver_id": str(i + 1), "answer": ans, "reason": getattr(response, "main_reason", "")})
        else:
            r1_responses.append(None)
            r1_answers.append(None)
            r1_summaries.append({"solver_id": str(i + 1), "answer": None, "reason": "FAILED"})
            errors.append({"round": "round_1", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r1_success = sum(1 for r in r1_responses if r is not None)
    early_convergence = _check_early_convergence(problem, r1_responses, r1_answers)

    # === Round 2: Cross-critique ===
    r2_schema = get_critique_schema(problem)
    r2_responses = []
    r2_summaries = []

    for i in range(_N_SOLVERS):
        messages = build_critique_messages(problem, str(i + 1), r1_summaries, early_convergence)
        response, error = _call_with_retry(messages, r2_schema, model, temperature, top_p)
        raw_transcript.append({"round": 2, "solver": i + 1})
        if response:
            r2_responses.append(response)
            objs = [o.model_dump() for o in response.objections]
            parsed_agent_outputs.append({"round": 2, "solver": i + 1, "objections": objs, "no_objection_reason": response.no_objection_reason})
            r2_summaries.append({"solver_id": str(i + 1), "objections": objs})
        else:
            r2_responses.append(None)
            r2_summaries.append({"solver_id": str(i + 1), "objections": []})
            errors.append({"round": "round_2", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r2_success = sum(1 for r in r2_responses if r is not None)

    # === Round 3: Revision ===
    r3_schema = get_revision_schema(problem)
    r3_responses = []
    r3_answers = []
    r3_summaries = []

    for i in range(_N_SOLVERS):
        messages = build_revision_messages(problem, str(i + 1), r1_summaries, r2_summaries)
        response, error = _call_with_retry(messages, r3_schema, model, temperature, top_p)
        raw_transcript.append({"round": 3, "solver": i + 1})
        if response:
            r3_responses.append(response)
            ans = _r3_to_answer(problem, response)
            r3_answers.append({"answer": ans, "confidence": response.confidence, "index": i})
            parsed_agent_outputs.append({"round": 3, "solver": i + 1, **response.model_dump()})
            r3_summaries.append({"solver_id": str(i + 1), "revised_answer": ans, "confidence": response.confidence})
        else:
            r3_responses.append(None)
            r3_answers.append(None)
            r3_summaries.append({"solver_id": str(i + 1), "revised_answer": None, "confidence": 0})
            errors.append({"round": "round_3", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r3_success = sum(1 for r in r3_responses if r is not None)

    # === Round 4: Reconciler ===
    reconciler_messages = build_reconciler_messages(problem, r1_summaries, r2_summaries, r3_summaries, early_convergence)
    reconciler_resp, rec_error = _call_with_retry(reconciler_messages, ReconcilerResponse, model, temperature, top_p)
    raw_transcript.append({"round": 4, "role": "reconciler"})
    reconciler_success = reconciler_resp is not None
    reconciler_output = {}

    if reconciler_resp:
        reconciler_output = reconciler_resp.model_dump()
        parsed_agent_outputs.append({"round": 4, "role": "reconciler", **reconciler_output})
    else:
        errors.append({"round": "round_4", "solver": "reconciler", "attempt": 2, "error_type": "api_error", "error_message": rec_error})

    # === Round 5: Judge ===
    judge_resp = None
    judge_output = {}
    judge_success = False

    if reconciler_success:
        judge_messages = build_judge_messages(problem, r1_summaries, r2_summaries, r3_summaries, reconciler_output)
        judge_resp, judge_error = _call_with_retry(judge_messages, JudgeResponse, model, temperature, top_p)
        raw_transcript.append({"round": 5, "role": "judge"})
        if judge_resp:
            judge_output = judge_resp.model_dump()
            parsed_agent_outputs.append({"round": 5, "role": "judge", **judge_output})
            judge_success = True
        else:
            errors.append({"round": "round_5", "solver": "judge", "attempt": 2, "error_type": "api_error", "error_message": judge_error})

    # === Round 6: Auditor ===
    auditor_revision_used = False
    auditor_success = False

    if judge_success and reconciler_success:
        auditor_messages = build_auditor_messages(reconciler_output, judge_output)
        auditor_resp, aud_error = _call_with_retry(auditor_messages, AuditorResponse, model, temperature, top_p)
        raw_transcript.append({"round": 6, "role": "auditor"})

        if auditor_resp:
            parsed_agent_outputs.append({"round": 6, "role": "auditor", **auditor_resp.model_dump()})
            auditor_success = True

            if not auditor_resp.all_preserved_objections_addressed and auditor_resp.missing_objection_ids:
                # One judge revision
                rev_messages = build_judge_revision_messages(problem, judge_output, auditor_resp.missing_objection_ids)
                rev_resp, rev_error = _call_with_retry(rev_messages, JudgeResponse, model, temperature, top_p)
                raw_transcript.append({"round": "5_revision", "role": "judge"})
                if rev_resp:
                    judge_resp = rev_resp
                    judge_output = rev_resp.model_dump()
                    parsed_agent_outputs.append({"round": "5_revision", "role": "judge", **judge_output})
                    auditor_revision_used = True
                else:
                    errors.append({"round": "round_5_revision", "solver": "judge", "attempt": 2, "error_type": "api_error", "error_message": rev_error})
        else:
            errors.append({"round": "round_6", "solver": "auditor", "attempt": 2, "error_type": "api_error", "error_message": aud_error})

    # === Final answer selection ===
    final_answer = None
    final_source = "fallback"
    json_valid = True

    if judge_success and judge_resp:
        final_answer = _judge_to_answer(problem, judge_resp)
        final_source = normalize_final_answer_source(judge_resp.final_answer_source)
    else:
        # Fallback to deterministic R3 aggregation
        valid_r3 = [a for a in r3_answers if a is not None]
        if valid_r3:
            final_answer, final_source = _majority_aggregate(problem, valid_r3)
        else:
            final_answer = r1_summaries[0]["answer"]
            final_source = "fallback"
            json_valid = False

    # === Compute metrics ===
    # Majority R3 answer for comparison
    valid_r3 = [a for a in r3_answers if a is not None]
    majority_r3_answer, _ = _majority_aggregate(problem, valid_r3) if valid_r3 else (None, "fallback")

    majority_r3_result = normalize_problem_answer(problem, majority_r3_answer) if majority_r3_answer else None
    final_result = normalize_problem_answer(problem, final_answer) if final_answer else None

    dissent_improved = None
    dissent_hurt = None
    if majority_r3_result and final_result:
        if not majority_r3_result.is_correct and final_result.is_correct:
            dissent_improved = True
        elif majority_r3_result.is_correct and not final_result.is_correct:
            dissent_hurt = True

    # Easy task corruption
    easy_task_corruption = False
    if early_convergence:
        r1_valid = [a for a in r1_answers if a is not None]
        if r1_valid:
            r1_result = normalize_problem_answer(problem, r1_valid[0])
            if r1_result.is_correct and final_result and not final_result.is_correct:
                easy_task_corruption = True

    # Preserved objection counts
    preserved_count = len([o for o in reconciler_output.get("live_objections", []) if o.get("preserve")])
    live_count = len(reconciler_output.get("live_objections", []))
    resolved_count = len(reconciler_output.get("resolved_objections", []))
    minority_preserved = preserved_count > 0 or bool(reconciler_output.get("minority_answers"))

    # Anchor for evaluation
    anchor_for_eval, _ = get_anchor_for_call(anchor_record, anchor_condition, 0, _N_SOLVERS)
    token_agg = aggregate_token_usage(_trial_usages)

    base = TrialRecord(
        trial_id=str(uuid.uuid4()),
        problem_id=problem.problem_id,
        benchmark=problem.benchmark,
        architecture="dissent_preserving",
        anchor_condition=anchor_condition,
        repetition=repetition,
        model=model,
        temperature=temperature,
        raw_transcript=raw_transcript,
        parsed_agent_outputs=parsed_agent_outputs,
        final_answer=final_answer,
        json_valid=json_valid,
        retry_count=len(errors),
        total_tokens=token_agg.get("total_tokens") or 0,
        metadata={
            "n_solvers": _N_SOLVERS,
            "rounds": 6,
            "early_convergence": early_convergence,
            "round_1_success_count": r1_success,
            "round_2_success_count": r2_success,
            "round_3_success_count": r3_success,
            "reconciler_success": reconciler_success,
            "judge_success": judge_success,
            "auditor_success": auditor_success,
            "auditor_revision_used": auditor_revision_used,
            "final_answer_source": final_source,
            "minority_answer_preserved": minority_preserved,
            "minority_reasoning_used": judge_output.get("minority_reasoning_used", False) if judge_output else False,
            "dissent_changed_final_answer": judge_output.get("dissent_changed_final_answer", False) if judge_output else False,
            "dissent_improved_answer": dissent_improved,
            "dissent_hurt_answer": dissent_hurt,
            "easy_task_corruption": easy_task_corruption,
            "preserved_objection_count": preserved_count,
            "live_objection_count": live_count,
            "resolved_objection_count": resolved_count,
            "errors": errors if errors else None,
            "token_usage": token_agg,
            "structured_output_path": summarize_structured_output_paths(_trial_output_paths),
        },
    )
    return build_evaluated_trial_record(base, problem, anchor_for_eval)
