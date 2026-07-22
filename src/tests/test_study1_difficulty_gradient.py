"""Tests for Study 1 difficulty-gradient analysis."""
from pathlib import Path

import pandas as pd
import pytest

from src.analysis.study1_difficulty_gradient import (
    DEFAULT_CATALOG,
    DEFAULT_EXPANDED_MASTER,
    DEFAULT_ORIGINAL_MASTER,
    STUDY1_LOG_PATHS,
    analyze_benchmark_gradient,
    analyze_correlations,
    analyze_difficulty_bands,
    run_difficulty_gradient_analysis,
    _problem_level_rates,
)


def _synthetic_original() -> pd.DataFrame:
    rows = []
    problems = [
        ("p1", "countdown"),
        ("p2", "countdown"),
        ("p3", "bbh_web_of_lies"),
    ]
    for pid, bench in problems:
        for arch in ["single_agent_cot", "standard_debate_v2", "dissent_preserving_v2"]:
            correct = {
                ("p1", "single_agent_cot"): False,
                ("p1", "standard_debate_v2"): True,
                ("p1", "dissent_preserving_v2"): True,
                ("p2", "single_agent_cot"): False,
                ("p2", "standard_debate_v2"): False,
                ("p2", "dissent_preserving_v2"): False,
                ("p3", "single_agent_cot"): True,
                ("p3", "standard_debate_v2"): True,
                ("p3", "dissent_preserving_v2"): True,
            }[(pid, arch)]
            rows.append(
                {
                    "problem_id": pid,
                    "benchmark": bench,
                    "architecture": arch,
                    "anchor_condition": "no_anchor",
                    "repetition": 1,
                    "is_correct": correct,
                    "valid_trial": True,
                }
            )
    return pd.DataFrame(rows)


def test_benchmark_gradient_synthetic():
    df = _synthetic_original()
    table = analyze_benchmark_gradient(df, n_bootstrap=200, seed=1)
    countdown = table[table["benchmark"] == "countdown"].iloc[0]
    assert countdown["baseline_single_agent_cot_accuracy"] == 0.0
    assert countdown["standard_debate_v2_accuracy"] == 0.5
    assert countdown["standard_minus_single_agent_cot"] == 0.5
    bbh = table[table["benchmark"] == "bbh_web_of_lies"].iloc[0]
    assert bbh["baseline_single_agent_cot_accuracy"] == 1.0
    assert bbh["standard_minus_single_agent_cot"] == 0.0


def test_problem_level_rates_multi_rep():
    rows = []
    for rep in (1, 2, 3):
        rows.append(
            {
                "problem_id": "countdown_0001",
                "benchmark": "countdown",
                "architecture": "single_agent_cot",
                "anchor_condition": "no_anchor",
                "repetition": rep,
                "is_correct": rep == 1,
                "valid_trial": True,
            }
        )
    df = pd.DataFrame(rows)
    wide = _problem_level_rates(df, repetitions={1, 2, 3}, benchmarks={"countdown"})
    assert len(wide) == 1
    assert wide.iloc[0]["baseline_single_agent_cot"] == pytest.approx(1 / 3)


@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
@pytest.mark.skipif(not DEFAULT_EXPANDED_MASTER.exists(), reason="expanded master missing")
@pytest.mark.skipif(not DEFAULT_CATALOG.exists(), reason="catalog missing")
def test_full_pipeline_on_study1_data(tmp_path):
    before = {p: p.stat().st_mtime_ns for p in STUDY1_LOG_PATHS if p.exists()}
    out = run_difficulty_gradient_analysis(
        out_dir=tmp_path / "csv",
        report_path=tmp_path / "report.md",
    )
    assert len(out["benchmark_table"]) == 4
    assert len(out["problems_discriminative"]) == 35
    assert out["paths"].report_md.exists()
    for p, mtime in before.items():
        assert p.stat().st_mtime_ns == mtime


@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
@pytest.mark.skipif(not DEFAULT_CATALOG.exists(), reason="catalog missing")
def test_bands_cover_catalog_bands():
    original = pd.read_csv(DEFAULT_ORIGINAL_MASTER)
    catalog = pd.read_csv(DEFAULT_CATALOG)
    bands = analyze_difficulty_bands(original, catalog, n_bootstrap=100, seed=1)
    catalog_bands = set(catalog["difficulty_band"].unique())
    assert set(bands["difficulty_band"]).issubset(catalog_bands)
    assert bands["n_problems"].sum() == 50


@pytest.mark.skipif(not DEFAULT_ORIGINAL_MASTER.exists(), reason="original master missing")
@pytest.mark.skipif(not DEFAULT_EXPANDED_MASTER.exists(), reason="expanded master missing")
@pytest.mark.skipif(not DEFAULT_CATALOG.exists(), reason="catalog missing")
def test_correlations_shape():
    original = pd.read_csv(DEFAULT_ORIGINAL_MASTER)
    expanded = pd.read_csv(DEFAULT_EXPANDED_MASTER)
    catalog = pd.read_csv(DEFAULT_CATALOG)
    bench = analyze_benchmark_gradient(original, n_bootstrap=100, seed=1)
    prob_o = _problem_level_rates(original, repetitions={1})
    prob_d = _problem_level_rates(expanded, repetitions={1, 2, 3}, benchmarks={"countdown", "knight_knave"})
    corr = analyze_correlations(bench, prob_o, prob_d)
    assert len(corr) == 9  # 3 scopes × 3 outcomes
