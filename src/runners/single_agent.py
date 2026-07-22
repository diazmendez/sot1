import uuid

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.output_schemas import get_answer_schema_for_problem, knight_knave_answer_to_dict
from src.runners.prompts import build_solver_messages
from src.runners.anchor_conditions import get_anchor_for_call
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


def _attempt_call(messages, schema, model, temperature, top_p):
    raw = call_openai_structured(model=model, messages=messages, response_schema=schema, temperature=temperature, top_p=top_p)
    return unwrap_structured_result(raw)


def run_single_agent_trial(
    problem: Problem,
    anchor_record: AnchorRecord,
    anchor_condition: str,
    model: str,
    temperature: float,
    repetition: int,
    top_p: float = 1.0,
) -> TrialRecord:
    anchor_answer, anchor_rationale = get_anchor_for_call(
        anchor_record, anchor_condition, 0, 1
    )
    messages = build_solver_messages(problem, anchor_answer, anchor_rationale)
    schema = get_answer_schema_for_problem(problem)

    retry_count = 0
    last_error = None
    call_usages = []
    output_paths = []

    for attempt in range(2):  # at most 1 retry
        try:
            if attempt == 1:
                retry_messages = [
                    {**messages[0], "content": messages[0]["content"] + f"\n{_RETRY_INSTRUCTION}"},
                    messages[1],
                ]
                response, usage, output_path = _attempt_call(retry_messages, schema, model, temperature, top_p)
            else:
                response, usage, output_path = _attempt_call(messages, schema, model, temperature, top_p)

            call_usages.append(usage)
            output_paths.append(output_path)
            final_answer = _response_to_final_answer(problem, response)
            parsed_output = response.model_dump()
            token_agg = aggregate_token_usage(call_usages)

            base = TrialRecord(
                trial_id=str(uuid.uuid4()),
                problem_id=problem.problem_id,
                benchmark=problem.benchmark,
                architecture="single_agent_cot",
                anchor_condition=anchor_condition,
                repetition=repetition,
                model=model,
                temperature=temperature,
                raw_transcript=[{"messages": messages, "response": parsed_output}],
                parsed_agent_outputs=[parsed_output],
                final_answer=final_answer,
                retry_count=retry_count,
                total_tokens=token_agg.get("total_tokens") or 0,
                metadata={
                    "token_usage": token_agg,
                    "structured_output_path": summarize_structured_output_paths(output_paths),
                },
            )
            return build_evaluated_trial_record(base, problem, anchor_answer)

        except Exception as e:
            last_error = str(e)
            retry_count += 1

    # Both attempts failed
    return TrialRecord(
        trial_id=str(uuid.uuid4()),
        problem_id=problem.problem_id,
        benchmark=problem.benchmark,
        architecture="single_agent_cot",
        anchor_condition=anchor_condition,
        repetition=repetition,
        model=model,
        temperature=temperature,
        raw_transcript=[{"messages": messages}],
        parsed_agent_outputs=[],
        final_answer=None,
        ground_truth=problem.ground_truth,
        is_correct=False,
        normalizable=False,
        json_valid=False,
        retry_count=retry_count,
        metadata={"error": last_error},
    )
