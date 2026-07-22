import uuid
from collections import Counter
from typing import Any

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.output_schemas import get_answer_schema_for_problem, knight_knave_answer_to_dict
from src.runners.debate_schemas import get_debate_schema, get_final_schema
from src.runners.debate_prompts import build_round1_messages, build_round2_messages, build_round3_messages
from src.runners.anchor_conditions import get_anchor_for_call
from src.normalizers.dispatch import normalize_problem_answer
from src.trials.evaluate_trial import build_evaluated_trial_record
from src.llm.client import call_structured_with_usage as call_openai_structured
from src.llm.result_utils import summarize_structured_output_paths, unwrap_structured_result
from src.llm.token_aggregation import aggregate_token_usage

_RETRY_INSTRUCTION = "Return only the required structured answer. Do not include extended reasoning."
_N_SOLVERS = 3
_trial_usages: list = []
_trial_output_paths: list = []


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


def _r1_to_final_answer(problem: Problem, response) -> dict:
    if problem.benchmark == "countdown":
        return {"final_expression": response.final_expression}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": response.final_answer}
    elif problem.benchmark == "knight_knave":
        return {"final_mapping": knight_knave_answer_to_dict(response)}
    raise ValueError(f"Unsupported: {problem.benchmark}")


def _r2_to_parsed(problem: Problem, response) -> dict:
    d = response.model_dump()
    # Convert objections target_answer to normalizer-compatible format
    if problem.benchmark == "countdown":
        d["current_answer"] = {"final_expression": response.current_answer}
        for obj in d["objections"]:
            obj["target_answer"] = {"final_expression": obj["target_answer"]}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        d["current_answer"] = {"final_answer": response.current_answer}
        for obj in d["objections"]:
            obj["target_answer"] = {"final_answer": obj["target_answer"]}
    elif problem.benchmark == "knight_knave":
        mapping = {a.character: a.role for a in response.current_answer} if hasattr(response.current_answer, '__iter__') and not isinstance(response.current_answer, str) else {}
        d["current_answer"] = {"final_mapping": mapping}
        for obj in d["objections"]:
            obj["target_answer"] = {"final_mapping": obj["target_answer"]}
    return d


def _r3_to_final_answer(problem: Problem, response) -> dict:
    if problem.benchmark == "countdown":
        return {"final_expression": response.final_expression}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": response.answer_label}
    elif problem.benchmark == "knight_knave":
        mapping = {a.character: a.role for a in response.final_mapping}
        return {"final_mapping": mapping}
    raise ValueError(f"Unsupported: {problem.benchmark}")


def run_standard_debate_trial(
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

    # --- Round 1 ---
    r1_schema = get_answer_schema_for_problem(problem)
    r1_responses = []
    r1_summaries = []

    for i in range(_N_SOLVERS):
        anchor_answer, anchor_rationale = get_anchor_for_call(anchor_record, anchor_condition, i, _N_SOLVERS)
        messages = build_round1_messages(problem, str(i + 1), anchor_answer, anchor_rationale)
        response, error = _call_with_retry(messages, r1_schema, model, temperature, top_p)
        raw_transcript.append({"round": 1, "solver": i + 1, "messages": messages})

        if response is not None:
            r1_responses.append(response)
            answer = _r1_to_final_answer(problem, response)
            parsed = response.model_dump()
            parsed_agent_outputs.append({"round": 1, "solver": i + 1, **parsed})
            r1_summaries.append({"solver_id": str(i + 1), "answer": answer, "reason": getattr(response, "main_reason", "")})
        else:
            r1_responses.append(None)
            r1_summaries.append({"solver_id": str(i + 1), "answer": None, "reason": "FAILED"})
            errors.append({"round": "round_1", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r1_success = sum(1 for r in r1_responses if r is not None)

    # --- Round 2 ---
    r2_schema = get_debate_schema(problem)
    r2_responses = []
    r2_summaries = []

    for i in range(_N_SOLVERS):
        messages = build_round2_messages(problem, str(i + 1), r1_summaries)
        response, error = _call_with_retry(messages, r2_schema, model, temperature, top_p)
        raw_transcript.append({"round": 2, "solver": i + 1, "messages": messages})

        if response is not None:
            r2_responses.append(response)
            parsed = _r2_to_parsed(problem, response)
            parsed["round"] = 2
            parsed["solver"] = i + 1
            parsed_agent_outputs.append(parsed)
            r2_summaries.append({"solver_id": str(i + 1), "current_answer": parsed["current_answer"], "changed_mind": response.changed_mind})
        else:
            r2_responses.append(None)
            r2_summaries.append({"solver_id": str(i + 1), "current_answer": None, "changed_mind": False})
            errors.append({"round": "round_2", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r2_success = sum(1 for r in r2_responses if r is not None)

    # --- Round 3 ---
    r3_schema = get_final_schema(problem)
    r3_responses = []
    r3_answers = []

    for i in range(_N_SOLVERS):
        messages = build_round3_messages(problem, str(i + 1), r1_summaries, r2_summaries)
        response, error = _call_with_retry(messages, r3_schema, model, temperature, top_p)
        raw_transcript.append({"round": 3, "solver": i + 1, "messages": messages})

        if response is not None:
            r3_responses.append(response)
            answer = _r3_to_final_answer(problem, response)
            r3_answers.append({"answer": answer, "confidence": response.confidence, "index": i})
            parsed_agent_outputs.append({"round": 3, "solver": i + 1, **response.model_dump()})
        else:
            r3_responses.append(None)
            r3_answers.append(None)
            errors.append({"round": "round_3", "solver": i + 1, "attempt": 2, "error_type": "api_error", "error_message": error})

    r3_success = sum(1 for r in r3_responses if r is not None)

    # --- Aggregation ---
    valid_r3 = [a for a in r3_answers if a is not None]

    if not valid_r3:
        # All failed
        final_answer = r1_summaries[0]["answer"] if r1_summaries[0]["answer"] else None
        aggregation_method = "first_answer_fallback"
        selected_idx = 0
        json_valid = False
    else:
        normalized = []
        for a in valid_r3:
            r = normalize_problem_answer(problem, a["answer"])
            normalized.append((a, r))

        normalizable = [(a, r) for a, r in normalized if r.normalizable]

        if len(normalizable) >= 2:
            answer_counts: Counter = Counter()
            answer_to_entry = {}
            for a, r in normalizable:
                key = repr(r.normalized_answer)
                answer_counts[key] += 1
                if key not in answer_to_entry:
                    answer_to_entry[key] = a

            most_common_key, most_common_count = answer_counts.most_common(1)[0]
            if most_common_count >= 2:
                final_answer = answer_to_entry[most_common_key]["answer"]
                selected_idx = answer_to_entry[most_common_key]["index"]
                aggregation_method = "majority_normalized_answer"
            else:
                best = max(normalizable, key=lambda x: x[0]["confidence"])
                final_answer = best[0]["answer"]
                selected_idx = best[0]["index"]
                aggregation_method = "highest_confidence"
        elif normalizable:
            best = max(normalizable, key=lambda x: x[0]["confidence"])
            final_answer = best[0]["answer"]
            selected_idx = best[0]["index"]
            aggregation_method = "highest_confidence"
        else:
            final_answer = valid_r3[0]["answer"]
            selected_idx = valid_r3[0]["index"]
            aggregation_method = "first_answer_fallback"
        json_valid = True

    # Determine anchor for evaluation
    anchor_for_eval, _ = get_anchor_for_call(anchor_record, anchor_condition, 0, _N_SOLVERS)

    token_agg = aggregate_token_usage(_trial_usages)

    base = TrialRecord(
        trial_id=str(uuid.uuid4()),
        problem_id=problem.problem_id,
        benchmark=problem.benchmark,
        architecture="standard_debate",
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
            "rounds": 3,
            "aggregation_method": aggregation_method,
            "selected_solver_index": selected_idx,
            "round_1_success_count": r1_success,
            "round_2_success_count": r2_success,
            "round_3_success_count": r3_success,
            "errors": errors if errors else None,
            "token_usage": token_agg,
            "structured_output_path": summarize_structured_output_paths(_trial_output_paths),
        },
    )
    return build_evaluated_trial_record(base, problem, anchor_for_eval)
