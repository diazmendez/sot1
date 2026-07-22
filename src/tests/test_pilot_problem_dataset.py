import subprocess
import sys
from collections import Counter
from pathlib import Path

from src.benchmarks.build_pilot_dataset import build_pilot_dataset, OUTPUT_PATH
from src.normalizers.countdown import normalize_countdown_answer
from src.normalizers.dispatch import normalize_problem_answer


def _get_problems():
    return build_pilot_dataset()


def test_build_count():
    problems = _get_problems()
    assert len(problems) == 50


def test_benchmark_distribution():
    problems = _get_problems()
    dist = Counter(p.benchmark for p in problems)
    assert dist == {
        "countdown": 20,
        "bbh_logical_deduction": 8,
        "bbh_web_of_lies": 7,
        "knight_knave": 15,
    }


def test_unique_ids():
    problems = _get_problems()
    ids = [p.problem_id for p in problems]
    assert len(set(ids)) == len(ids)


def test_required_fields():
    problems = _get_problems()
    for p in problems:
        assert p.problem_id
        assert p.benchmark
        assert p.prompt.strip()
        assert p.ground_truth is not None
        assert p.metadata is not None


def test_countdown_known_solutions():
    problems = _get_problems()
    for p in problems:
        if p.benchmark == "countdown":
            result = normalize_countdown_answer(
                p.metadata["known_solution"], p.metadata["target"], p.metadata["numbers"]
            )
            assert result.is_correct, (
                f"{p.problem_id}: {p.metadata['known_solution']} -> {result.error}"
            )


def test_dispatch_support():
    problems = _get_problems()
    for p in problems:
        if p.benchmark == "countdown":
            answer = {"final_expression": p.metadata["known_solution"]}
        elif p.benchmark == "bbh_logical_deduction":
            answer = {"final_answer": p.ground_truth}
        elif p.benchmark == "bbh_web_of_lies":
            answer = {"final_answer": p.ground_truth}
        elif p.benchmark == "knight_knave":
            answer = {"final_mapping": p.ground_truth}
        else:
            raise AssertionError(f"Unsupported benchmark: {p.benchmark}")

        result = normalize_problem_answer(p, answer)
        assert result.normalizable, f"{p.problem_id}: not normalizable: {result.error}"
        assert result.is_correct, f"{p.problem_id}: not correct: {result.error}"


def test_cli():
    if OUTPUT_PATH.exists():
        OUTPUT_PATH.unlink()
    result = subprocess.run(
        [sys.executable, "-m", "src.benchmarks.build_pilot_dataset"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    assert OUTPUT_PATH.exists()
    lines = OUTPUT_PATH.read_text().strip().split("\n")
    assert len(lines) == 50
