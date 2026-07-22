"""Tests for Spec 017 Stage 4 Claude consolidation."""
import json
from pathlib import Path

import pandas as pd
import pytest

from src.analysis.study2_claude_consolidation import (
    claude_rows_to_dataframe,
    filter_matched_debate_rep1,
    load_gpt_discriminative_subset,
    run_study2_consolidation,
)
from src.experiments.run_claude_replication import REDUCED_OUT_DIR


@pytest.fixture
def claude_jsonl_path() -> Path:
    path = Path(
        "data/runs/study2_claude_replication_reduced_main_contrast/"
        "study2_claude_reduced_main_contrast_20260625_195118.jsonl"
    )
    if not path.exists():
        pytest.skip("Reduced Claude JSONL not present")
    return path


def test_claude_rows_to_dataframe_maps_architectures(claude_jsonl_path: Path):
    rows = [json.loads(line) for line in open(claude_jsonl_path) if line.strip()]
    df = claude_rows_to_dataframe(rows, log_path=str(claude_jsonl_path))
    assert len(df) == 210
    assert set(df["architecture"].unique()) == {
        "standard_debate_v2",
        "dissent_preserving_v2",
    }
    assert set(df["run_kind"].unique()) == {"reduced_main_contrast"}
    assert df["provider"].eq("anthropic").all()
    assert df["total_tokens"].notna().all()


def test_gpt_matched_debate_rep1_has_210_rows():
    expanded = Path("results/post_rerun/_build/expanded/master_trials.csv")
    if not expanded.exists():
        pytest.skip("Expanded GPT master trials not present")
    discriminative = load_gpt_discriminative_subset(expanded)
    matched = filter_matched_debate_rep1(discriminative)
    assert len(matched) == 210
    assert len(discriminative) == 1260
    assert set(matched["repetition"].unique()) == {1}


def test_run_study2_consolidation_writes_report(tmp_path: Path, claude_jsonl_path: Path):
    expanded = Path("results/post_rerun/_build/expanded/master_trials.csv")
    if not expanded.exists():
        pytest.skip("Expanded GPT master trials not present")

    out_dir = tmp_path / "results"
    report_path = tmp_path / "report.md"
    summary = run_study2_consolidation(
        claude_dir=claude_jsonl_path.parent,
        gpt_expanded_path=expanded,
        out_dir=out_dir,
        report_path=report_path,
        n_bootstrap=200,
        seed=12345,
    )
    assert summary["claude_trials"] == 210
    assert summary["gpt_matched_trials"] == 210
    assert report_path.exists()
    assert (out_dir / "matched" / "tables" / "model_comparison.csv").exists()
    assert (out_dir / "matched" / "tables" / "reversal_flags.csv").exists()

    comparison = pd.read_csv(out_dir / "matched" / "tables" / "model_comparison.csv")
    models = set(comparison["model"].unique())
    assert models == {"gpt-4.1-mini", "claude-haiku-4-5-20251001"}


def test_default_claude_dir_matches_reduced_output():
    assert REDUCED_OUT_DIR.endswith(
        "study2_claude_replication_reduced_main_contrast"
    )
