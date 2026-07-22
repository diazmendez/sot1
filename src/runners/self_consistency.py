import uuid
from collections import Counter
from typing import Any

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.output_schemas import get_answer_schema_for_problem, knight_knave_answer_to_dict
from src.runners.prompts import build_solver_messages
from src.runners.anchor_conditions import get_anchor_for_call
from src.normalizers.dispatch import normalize_problem_answer
from src.trials.evaluate_trial import build_evaluated_trial_record
from src.llm.client import call_structured_with_usage as call_openai_structured
from src.llm.result_utils import summarize_structured_output_paths, unwrap_structured_result
from src.llm.token_aggregation import aggregate_token_usage

_RETRY_INSTRUCTION = "Return only the final structured answer. Do not include extended reasoning."


def _response_to_final_answer(problem: Problem, response) -> dict:
    if problem.benchmark == "countdown":
        return {"final_expression": response.final_expression}
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return {"final_answer": response.final_answer}
    elif problem.benchmark == "knight_knave":
        return {"final_mapping": knight_knave_answer_to_dict(response)}
    raise ValueError(f"Unsupported benchmark: {problem.benchmark}")


def _call_with_retry(messages, schema, model, temperature, top_p):
    """Try a call, retry once on failure. Returns (response, usage, output_path, retry_count, error)."""
    try:
        raw = call_openai_structured(
            model=model, messages=messages, response_schema=schema,
            temperature=temperature, top_p=top_p,
        )
        parsed, usage, output_path = unwrap_structured_result(raw)
        return parsed, usage, output_path, 0, None
    except Exception:
        pass
    retry_messages = [
        {**messages[0], "content": messages[0]["content"] + f"\n{_RETRY_INSTRUCTION}"},
        messages[1],
    ]
    try:
        raw = call_openai_structured(
            model=model, messages=retry_messages, response_schema=schema,
            temperature=temperature, top_p=top_p,
        )
        parsed, usage, output_path = unwrap_structured_result(raw)
        return parsed, usage, output_path, 1, None
    except Exception as e2:
        return None, None, None, 2, str(e2)


def run_self_consistency_trial(
    problem: Problem,
    anchor_record: AnchorRecord,
    anchor_condition: str,
    model: str,
    temperature: float,
    repetition: int,
    n_samples: int = 3,
    top_p: float = 1.0,
) -> TrialRecord:
    schema = get_answer_schema_for_problem(problem)
    samples = []
    total_retries = 0
    sample_errors = []
    call_usages = []
    output_paths = []

    for i in range(n_samples):
        anchor_answer, anchor_rationale = get_anchor_for_call(
            anchor_record, anchor_condition, i, n_samples
        )
        messages = build_solver_messages(problem, anchor_answer, anchor_rationale, sample_id=str(i))
        response, usage, output_path, retries, error = _call_with_retry(messages, schema, model, temperature, top_p)
        total_retries += retries
        call_usages.append(usage)
        output_paths.append(output_path)
        if response is not None:
            samples.append(response)
        else:
            sample_errors.append({"sample_index": i, "error": error})

    # If all samples failed
    if not samples:
        anchor_for_eval, _ = get_anchor_for_call(anchor_record, anchor_condition, 0, n_samples)
        return TrialRecord(
            trial_id=str(uuid.uuid4()),
            problem_id=problem.problem_id,
            benchmark=problem.benchmark,
            architecture="self_consistency",
            anchor_condition=anchor_condition,
            repetition=repetition,
            model=model,
            temperature=temperature,
            raw_transcript=[],
            parsed_agent_outputs=[],
            final_answer=None,
            ground_truth=problem.ground_truth,
            is_correct=False,
            normalizable=False,
            json_valid=False,
            retry_count=total_retries,
            metadata={
                "n_samples": n_samples,
                "aggregation_method": "first_answer_fallback",
                "selected_sample_index": None,
                "errors": sample_errors,
            },
        )

    # Normalize and aggregate successful samples
    answers = [_response_to_final_answer(problem, s) for s in samples]
    normalized = [normalize_problem_answer(problem, ans) for ans in answers]

    normalizable_indices = [i for i, r in enumerate(normalized) if r.normalizable]

    if len(normalizable_indices) >= 2:
        answer_counts: Counter = Counter()
        answer_to_index: dict[Any, int] = {}
        for i in normalizable_indices:
            key = repr(normalized[i].normalized_answer)
            answer_counts[key] += 1
            if key not in answer_to_index:
                answer_to_index[key] = i

        most_common_key, most_common_count = answer_counts.most_common(1)[0]
        if most_common_count >= 2:
            selected_idx = answer_to_index[most_common_key]
            aggregation_method = "majority_normalized_answer"
        else:
            selected_idx = max(normalizable_indices, key=lambda i: samples[i].confidence)
            aggregation_method = "highest_confidence"
    elif normalizable_indices:
        selected_idx = max(normalizable_indices, key=lambda i: samples[i].confidence)
        aggregation_method = "highest_confidence"
    else:
        selected_idx = 0
        aggregation_method = "first_answer_fallback"

    final_answer = answers[selected_idx]
    parsed_outputs = [s.model_dump() for s in samples]

    anchor_for_eval, _ = get_anchor_for_call(anchor_record, anchor_condition, 0, n_samples)
    token_agg = aggregate_token_usage(call_usages)

    base = TrialRecord(
        trial_id=str(uuid.uuid4()),
        problem_id=problem.problem_id,
        benchmark=problem.benchmark,
        architecture="self_consistency",
        anchor_condition=anchor_condition,
        repetition=repetition,
        model=model,
        temperature=temperature,
        raw_transcript=[{"sample_index": i, "response": s.model_dump()} for i, s in enumerate(samples)],
        parsed_agent_outputs=parsed_outputs,
        final_answer=final_answer,
        retry_count=total_retries,
        total_tokens=token_agg.get("total_tokens") or 0,
        metadata={
            "n_samples": n_samples,
            "aggregation_method": aggregation_method,
            "selected_sample_index": selected_idx,
            "errors": sample_errors if sample_errors else None,
            "token_usage": token_agg,
            "structured_output_path": summarize_structured_output_paths(output_paths),
        },
    )
    return build_evaluated_trial_record(base, problem, anchor_for_eval)
