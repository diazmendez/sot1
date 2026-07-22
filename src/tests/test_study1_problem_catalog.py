"""Tests for Study 1 problem catalog builder."""
from pathlib import Path

import pandas as pd
import pytest

from src.analysis.study1_problem_catalog import (
    DEFAULT_CSV_OUT,
    DEFAULT_MD_OUT,
    DEFAULT_ORIGINAL_MASTER,
    DEFAULT_PROBLEMS_PATH,
    STUDY1_LOG_PATHS,
    assign_difficulty_band,
    build_problem_catalog,
    load_problems,
    summarize_by_benchmark,
    validate_catalog,
    write_catalog,
)
from src.benchmarks.build_pilot_dataset import EXPECTED_TOTAL


def _trial_row(problem_id: str, benchmark: str, architecture: str, is_correct: bool) -> dict:
    return {
        "problem_id": problem_id,
        "benchmark": benchmark,
        "architecture": architecture,
        "anchor_condition": "no_anchor",
        "repetition": 1,
        "is_correct": is_correct,
        "valid_trial": True,
    }


@pytest.mark.parametrize(
    "benchmark,single_acc,standard_acc,expected",
    [
        ("bbh_logical_deduction", 1.0, 1.0, "ceiling"),
        ("countdown", 1.0, 1.0, "easy"),
        ("countdown", 0.0, 1.0, "hard"),
        ("countdown", 0.0, 0.0, "near-floor"),
        ("knight_knave", None, 1.0, "unknown"),
    ],
)
def test_assign_difficulty_band(benchmark, single_acc, standard_acc, expected):
    band, _ = assign_difficulty_band(
        benchmark=benchmark,
        single_acc=single_acc,
        standard_acc=standard_acc,
    )
    assert band == expected


def test_build_problem_catalog_synthetic():
    problems = load_problems(DEFAULT_PROBLEMS_PATH)[:3]
    rows = []
    for p in problems:
        rows.extend(
            [
                _trial_row(p.problem_id, p.benchmark, "single_agent_cot", False),
                _trial_row(p.problem_id, p.benchmark, "standard_debate_v2", True),
                _trial_row(p.problem_id, p.benchmark, "dissent_preserving_v2", True),
            ]
        )
    trials = pd.DataFrame(rows)
    catalog = build_problem_catalog(problems, trials)
    assert len(catalog) == 3
    assert catalog["standard_minus_single_agent_cot"].tolist() == [1.0, 1.0, 1.0]
    assert catalog["dissent_preserving_minus_standard_debate"].tolist() == [0.0, 0.0, 0.0]


@pytest.mark.skipif(not DEFAULT_PROBLEMS_PATH.exists(), reason="pilot problems missing")
@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
def test_full_catalog_validation_passes():
    problems = load_problems(DEFAULT_PROBLEMS_PATH)
    original = pd.read_csv(DEFAULT_ORIGINAL_MASTER)
    catalog = build_problem_catalog(problems, original)
    validation = validate_catalog(
        catalog,
        problems,
        problems_path=DEFAULT_PROBLEMS_PATH,
        log_paths=STUDY1_LOG_PATHS,
    )
    assert validation.ok, validation.warnings
    assert len(catalog) == EXPECTED_TOTAL
    assert catalog["problem_id"].is_unique
    assert set(catalog["benchmark"]) == {
        "countdown",
        "knight_knave",
        "bbh_logical_deduction",
        "bbh_web_of_lies",
    }
    assert catalog["in_spec017_claude_reduced"].sum() == 35


@pytest.mark.skipif(not DEFAULT_PROBLEMS_PATH.exists(), reason="pilot problems missing")
@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
def test_write_catalog_outputs(tmp_path):
    csv_out = tmp_path / "catalog.csv"
    md_out = tmp_path / "catalog.md"
    catalog, summary, validation = write_catalog(
        problems_path=DEFAULT_PROBLEMS_PATH,
        master_path=DEFAULT_ORIGINAL_MASTER,
        csv_out=csv_out,
        md_out=md_out,
    )
    assert csv_out.exists()
    assert md_out.exists()
    assert len(catalog) == EXPECTED_TOTAL
    assert len(summary) == 4
    assert validation.ok
    assert "Study 1 Problem Catalog" in md_out.read_text(encoding="utf-8")


@pytest.mark.skipif(not DEFAULT_PROBLEMS_PATH.exists(), reason="pilot problems missing")
@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
def test_study1_logs_not_modified_during_catalog_build(tmp_path):
    # Capture mtimes before/after; catalog build must not write to raw logs.
    before = {path: path.stat().st_mtime_ns for path in STUDY1_LOG_PATHS if path.exists()}
    csv_out = tmp_path / "catalog.csv"
    md_out = tmp_path / "catalog.md"
    write_catalog(
        problems_path=DEFAULT_PROBLEMS_PATH,
        master_path=DEFAULT_ORIGINAL_MASTER,
        csv_out=csv_out,
        md_out=md_out,
    )
    for path, mtime in before.items():
        assert path.stat().st_mtime_ns == mtime


def test_summarize_by_benchmark():
    catalog = pd.DataFrame(
        [
            {
                "benchmark": "countdown",
                "benchmark_label": "Countdown",
                "single_agent_cot_no_anchor_accuracy": 0.0,
                "standard_debate_v2_no_anchor_accuracy": 1.0,
                "dissent_preserving_v2_no_anchor_accuracy": 1.0,
                "standard_minus_single_agent_cot": 1.0,
                "dissent_preserving_minus_standard_debate": 0.0,
                "difficulty_band": "hard",
            },
            {
                "benchmark": "countdown",
                "benchmark_label": "Countdown",
                "single_agent_cot_no_anchor_accuracy": 0.0,
                "standard_debate_v2_no_anchor_accuracy": 0.0,
                "dissent_preserving_v2_no_anchor_accuracy": 0.0,
                "standard_minus_single_agent_cot": 0.0,
                "dissent_preserving_minus_standard_debate": 0.0,
                "difficulty_band": "near-floor",
            },
        ]
    )
    summary = summarize_by_benchmark(catalog)
    assert summary.iloc[0]["n_problems"] == 2
    assert summary.iloc[0]["mean_standard_minus_single_agent_cot"] == 0.5
    assert summary.iloc[0]["ceiling_rate"] == 0.0
