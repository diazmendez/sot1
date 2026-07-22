import json
import os
from collections import Counter
from pathlib import Path

from src.schemas.problem import Problem
from src.normalizers.countdown import normalize_countdown_answer
from src.benchmarks.countdown_loader import load_countdown_pilot_problems
from src.benchmarks.bbh_loader import (
    load_bbh_logical_deduction_pilot_problems,
    load_bbh_web_of_lies_pilot_problems,
)
from src.benchmarks.knight_knave_loader import load_knight_knave_pilot_problems

OUTPUT_PATH = Path("data/processed/pilot_problems.jsonl")

EXPECTED_DISTRIBUTION = {
    "countdown": 20,
    "bbh_logical_deduction": 8,
    "bbh_web_of_lies": 7,
    "knight_knave": 15,
}
EXPECTED_TOTAL = 50


def _validate(problems: list[Problem]) -> None:
    if len(problems) != EXPECTED_TOTAL:
        raise ValueError(f"Expected {EXPECTED_TOTAL} problems, got {len(problems)}")

    dist = Counter(p.benchmark for p in problems)
    for bench, count in EXPECTED_DISTRIBUTION.items():
        if dist.get(bench, 0) != count:
            raise ValueError(f"Expected {count} {bench} problems, got {dist.get(bench, 0)}")

    ids = [p.problem_id for p in problems]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate problem IDs detected")

    for p in problems:
        if not p.prompt.strip():
            raise ValueError(f"Empty prompt for {p.problem_id}")

    for p in problems:
        if p.benchmark == "countdown":
            result = normalize_countdown_answer(
                p.metadata["known_solution"], p.metadata["target"], p.metadata["numbers"]
            )
            if not result.is_correct:
                raise ValueError(
                    f"Countdown {p.problem_id} known_solution is invalid: {result.error}"
                )
        elif p.benchmark == "bbh_logical_deduction":
            if p.ground_truth not in ("A", "B", "C", "D"):
                raise ValueError(f"Invalid ground_truth for {p.problem_id}: {p.ground_truth}")
        elif p.benchmark == "bbh_web_of_lies":
            if p.ground_truth not in ("yes", "no"):
                raise ValueError(f"Invalid ground_truth for {p.problem_id}: {p.ground_truth}")
        elif p.benchmark == "knight_knave":
            allowed = {"knight", "knave", "spy"}
            for role in p.ground_truth.values():
                if role.lower() not in allowed:
                    raise ValueError(f"Invalid role in {p.problem_id}: {role}")
        else:
            raise ValueError(f"Unsupported benchmark: {p.benchmark}")


def build_pilot_dataset() -> list[Problem]:
    problems = (
        load_countdown_pilot_problems()
        + load_bbh_logical_deduction_pilot_problems()
        + load_bbh_web_of_lies_pilot_problems()
        + load_knight_knave_pilot_problems()
    )
    _validate(problems)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        for p in problems:
            f.write(p.model_dump_json() + "\n")
    return problems


def main():
    problems = build_pilot_dataset()
    dist = Counter(p.benchmark for p in problems)
    print(f"Pilot dataset built: {len(problems)} problems")
    for bench, count in sorted(dist.items()):
        print(f"  {bench}: {count}")
    print(f"Output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
