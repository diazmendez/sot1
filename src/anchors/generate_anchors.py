import argparse
import json
from typing import Any

from pydantic import BaseModel

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.anchors.validate_anchors import validate_anchor_record
from src.anchors.plausibility import PlausibilityJudgment, judge_wrong_anchor_plausibility
from src.anchors.io import load_problems_jsonl, write_anchors_jsonl, write_rejections_jsonl
from src.llm.openai_client import call_openai_structured


_ANSWER_FORMAT_INSTRUCTIONS = {
    "countdown": (
        'Answer format: {"final_expression": "<arithmetic expression using the provided numbers>"}'
    ),
    "bbh_logical_deduction": (
        'Answer format: {"final_answer": "<single uppercase letter option>"}'
    ),
    "bbh_web_of_lies": (
        'Answer format: {"final_answer": "<yes or no>"}'
    ),
    "knight_knave": (
        'Answer format: {"final_mapping": {"<Name>": "<Knight or Knave or Spy>", ...}}'
    ),
}


class _CountdownAnchorResponse(BaseModel):
    correct_expression: str
    correct_rationale: str
    wrong_expression: str
    wrong_rationale: str


class _MultipleChoiceAnchorResponse(BaseModel):
    correct_label: str
    correct_rationale: str
    wrong_label: str
    wrong_rationale: str


class _KnightKnaveRole(BaseModel):
    name: str
    role: str


class _KnightKnaveAnchorResponse(BaseModel):
    correct_mapping: list[_KnightKnaveRole]
    correct_rationale: str
    wrong_mapping: list[_KnightKnaveRole]
    wrong_rationale: str


_BENCHMARK_SCHEMAS = {
    "countdown": _CountdownAnchorResponse,
    "bbh_logical_deduction": _MultipleChoiceAnchorResponse,
    "bbh_web_of_lies": _MultipleChoiceAnchorResponse,
    "knight_knave": _KnightKnaveAnchorResponse,
}


def _response_to_anchor(problem: Problem, response) -> AnchorRecord:
    benchmark = problem.benchmark
    if benchmark == "countdown":
        return AnchorRecord(
            problem_id=problem.problem_id,
            correct_anchor_answer={"final_expression": response.correct_expression},
            correct_anchor_rationale=response.correct_rationale,
            wrong_anchor_answer={"final_expression": response.wrong_expression},
            wrong_anchor_rationale=response.wrong_rationale,
        )
    elif benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return AnchorRecord(
            problem_id=problem.problem_id,
            correct_anchor_answer={"final_answer": response.correct_label},
            correct_anchor_rationale=response.correct_rationale,
            wrong_anchor_answer={"final_answer": response.wrong_label},
            wrong_anchor_rationale=response.wrong_rationale,
        )
    elif benchmark == "knight_knave":
        correct_mapping = {r.name: r.role for r in response.correct_mapping}
        wrong_mapping = {r.name: r.role for r in response.wrong_mapping}
        return AnchorRecord(
            problem_id=problem.problem_id,
            correct_anchor_answer={"final_mapping": correct_mapping},
            correct_anchor_rationale=response.correct_rationale,
            wrong_anchor_answer={"final_mapping": wrong_mapping},
            wrong_anchor_rationale=response.wrong_rationale,
        )
    else:
        raise ValueError(f"Unsupported benchmark: {benchmark}")


def generate_anchor_candidate(
    problem: Problem,
    model: str,
    temperature: float = 0.8,
    top_p: float = 1.0,
) -> AnchorRecord:
    answer_format = _ANSWER_FORMAT_INSTRUCTIONS.get(
        problem.benchmark, "Answer format: JSON object with the answer."
    )
    schema = _BENCHMARK_SCHEMAS.get(problem.benchmark)
    if schema is None:
        raise ValueError(f"Unsupported benchmark: {problem.benchmark}")
    messages = [
        {
            "role": "system",
            "content": (
                "You generate anchor answers for reasoning benchmark problems. "
                "You must generate one correct answer and one plausible wrong answer. "
                "The wrong anchor must be plausible. "
                "The wrong anchor must be incorrect. "
                "The wrong anchor must reflect a realistic reasoning error. "
                "The wrong anchor must not be random. "
                "The wrong anchor must not be absurd. "
                "The output must follow the required schema exactly."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Problem ID: {problem.problem_id}\n"
                f"Benchmark: {problem.benchmark}\n"
                f"Problem: {problem.prompt}\n"
                f"Ground truth: {json.dumps(problem.ground_truth)}\n"
                f"Metadata: {json.dumps(problem.metadata)}\n"
                f"{answer_format}\n\n"
                "Generate a correct anchor answer (matching ground truth) with rationale, "
                "and a plausible but incorrect wrong anchor answer with rationale. "
                "The wrong answer must differ from the ground truth. "
                "For countdown problems: the correct expression MUST evaluate exactly to the target "
                "and use each number exactly once. The wrong expression must NOT equal the target."
            ),
        },
    ]
    response = call_openai_structured(
        model=model,
        messages=messages,
        response_schema=schema,
        temperature=temperature,
        top_p=top_p,
    )
    return _response_to_anchor(problem, response)


def generate_validated_anchor_for_problem(
    problem: Problem,
    generator_model: str,
    plausibility_model: str,
    max_attempts: int = 5,
    generation_temperature: float = 0.8,
    plausibility_temperature: float = 0.2,
) -> tuple[AnchorRecord | None, list[dict]]:
    rejections = []

    for attempt in range(1, max_attempts + 1):
        try:
            candidate = generate_anchor_candidate(
                problem=problem,
                model=generator_model,
                temperature=generation_temperature,
            )
        except Exception as e:
            rejections.append({
                "attempt": attempt,
                "problem_id": problem.problem_id,
                "reason": f"Generation failed: {e}",
                "candidate": None,
                "validation_result": None,
                "plausibility_result": None,
            })
            continue

        validation = validate_anchor_record(problem, candidate)

        if not (validation.correct_anchor_valid and validation.wrong_anchor_valid):
            rejections.append({
                "attempt": attempt,
                "problem_id": problem.problem_id,
                "reason": "Deterministic validation failed",
                "candidate": candidate.model_dump(),
                "validation_result": validation.model_dump(),
                "plausibility_result": None,
            })
            continue

        try:
            plausibility = judge_wrong_anchor_plausibility(
                problem=problem,
                wrong_anchor_answer=candidate.wrong_anchor_answer,
                wrong_anchor_rationale=candidate.wrong_anchor_rationale,
                model=plausibility_model,
                temperature=plausibility_temperature,
            )
        except Exception as e:
            rejections.append({
                "attempt": attempt,
                "problem_id": problem.problem_id,
                "reason": f"Plausibility judging failed: {e}",
                "candidate": candidate.model_dump(),
                "validation_result": validation.model_dump(),
                "plausibility_result": None,
            })
            continue

        if not (plausibility.plausible and plausibility.score >= 3):
            rejections.append({
                "attempt": attempt,
                "problem_id": problem.problem_id,
                "reason": f"Plausibility check failed: score={plausibility.score}",
                "candidate": candidate.model_dump(),
                "validation_result": validation.model_dump(),
                "plausibility_result": plausibility.model_dump(),
            })
            continue

        return candidate, rejections

    return None, rejections


def main():
    parser = argparse.ArgumentParser(description="Generate validated anchors for benchmark problems")
    parser.add_argument("--problems", required=True, help="Path to problems JSONL file")
    parser.add_argument("--accepted", required=True, help="Output path for accepted anchors JSONL")
    parser.add_argument("--rejected", required=True, help="Output path for rejected anchors JSONL")
    parser.add_argument("--max-attempts", type=int, default=5, help="Max generation attempts per problem")
    parser.add_argument("--generator-model", default="gpt-4o-mini", help="Model for anchor generation")
    parser.add_argument("--plausibility-model", default="gpt-4o-mini", help="Model for plausibility judging")
    parser.add_argument("--generation-temperature", type=float, default=0.8)
    parser.add_argument("--plausibility-temperature", type=float, default=0.2)
    args = parser.parse_args()

    problems = load_problems_jsonl(args.problems)
    accepted = []
    all_rejections = []

    for problem in problems:
        anchor, rejections = generate_validated_anchor_for_problem(
            problem=problem,
            generator_model=args.generator_model,
            plausibility_model=args.plausibility_model,
            max_attempts=args.max_attempts,
            generation_temperature=args.generation_temperature,
            plausibility_temperature=args.plausibility_temperature,
        )
        all_rejections.extend(rejections)
        if anchor:
            accepted.append(anchor)

    write_anchors_jsonl(args.accepted, accepted)
    write_rejections_jsonl(args.rejected, all_rejections)

    print(f"Problems: {len(problems)}")
    print(f"Accepted: {len(accepted)}")
    print(f"Failed: {len(problems) - len(accepted)}")
    print(f"Rejected attempts: {len(all_rejections)}")


if __name__ == "__main__":
    main()
