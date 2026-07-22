"""Tests for Spec 014 post-rerun consolidation."""
import json
from pathlib import Path

import pandas as pd
import pytest

from src.analysis.post_rerun_consolidation import (
    CANARY_MARKER,
    analysis_token_efficiency,
    partition_focal_from_expanded,
    validate_expanded_partition,
    validate_focal_partition,
    validate_original_partition,
    write_checksums,
)
from src.analysis.study1_statistics import analysis_bootstrap_contrasts


def _minimal_row(
    trial_id: str,
    problem_id: str,
    benchmark: str,
    architecture: str,
    repetition: int,
    is_correct: bool,
    log_path: str = "data/trials/baseline_pilot_trials.jsonl",
    total_tokens=None,
):
    return {
        "trial_id": trial_id,
        "problem_id": problem_id,
        "benchmark": benchmark,
        "architecture": architecture,
        "anchor_condition": "no_anchor",
        "repetition": repetition,
        "is_correct": is_correct,
        "answer_normalizable": True,
        "evaluation_status": "evaluated",
        "valid_trial": True,
        "followed_anchor": None,
        "log_path": log_path,
        "total_tokens": total_tokens,
        "minority_answer_preserved": False,
        "final_answer_source": "majority",
    }


def _build_fixture_expanded() -> pd.DataFrame:
    """Synthetic 1440-row expanded partition matching expected structure."""
    rows = []
    benchmarks_all = [
        ("countdown", 20),
        ("knight_knave", 15),
        ("bbh_logical_deduction", 8),
        ("bbh_web_of_lies", 7),
    ]
    archs = [
        "single_agent_cot",
        "self_consistency",
        "standard_debate_v2",
        "dissent_preserving_v2",
    ]
    conditions = ["no_anchor", "private_wrong_anchor", "public_wrong_anchor"]
    idx = 0
    for rep in [1, 2, 3]:
        for arch in archs:
            for bench, n_probs in benchmarks_all:
                if rep > 1 and bench not in ("countdown", "knight_knave"):
                    continue
                for p in range(n_probs):
                    for cond in conditions:
                        tok = 1000 if rep > 1 else None
                        lp = (
                            "data/runs/study1_focal_reruns/focal_reruns_20260624_213536.jsonl"
                            if rep > 1
                            else "data/trials/baseline_pilot_trials.jsonl"
                        )
                        rows.append(
                            _minimal_row(
                                f"t{idx}",
                                f"{bench}_{p}",
                                bench,
                                arch,
                                rep,
                                True,
                                log_path=lp,
                                total_tokens=tok,
                            )
                        )
                        idx += 1
    df = pd.DataFrame(rows)
    assert len(df) == 1440
    return df


def test_original_partition_600_rows():
    expanded = _build_fixture_expanded()
    original = expanded[expanded["repetition"] == 1].copy()
    validate_original_partition(original)
    assert len(original) == 600


def test_focal_partition_840_rows():
    expanded = _build_fixture_expanded()
    focal = partition_focal_from_expanded(expanded)
    assert len(focal) == 840
    validate_focal_partition(focal)


def test_expanded_partition_1440_rows():
    expanded = _build_fixture_expanded()
    validate_expanded_partition(expanded)


def test_canary_excluded_from_partitions():
    expanded = _build_fixture_expanded()
    expanded.loc[0, "log_path"] = f"data/runs/{CANARY_MARKER}/trial.jsonl"
    with pytest.raises(SystemExit, match="canary"):
        validate_expanded_partition(expanded)


def test_focal_only_countdown_and_knight_knave():
    focal = partition_focal_from_expanded(_build_fixture_expanded())
    assert set(focal["benchmark"].unique()) == {"countdown", "knight_knave"}


def test_focal_only_repetitions_2_and_3():
    focal = partition_focal_from_expanded(_build_fixture_expanded())
    assert set(focal["repetition"].unique()) == {2, 3}


def test_original_only_repetition_1():
    original = _build_fixture_expanded()
    original = original[original["repetition"] == 1]
    assert set(original["repetition"].unique()) == {1}


def test_token_efficiency_skipped_for_original_mode_logic():
    original = _build_fixture_expanded()
    original = original[original["repetition"] == 1]
    te = analysis_token_efficiency(original, "focal_only")
    assert te["n_with_token_data"].sum() == 0


def test_expanded_token_efficiency_only_focal_rows():
    expanded = _build_fixture_expanded()
    te = analysis_token_efficiency(expanded, "expanded_mixed")
    assert te["n_with_token_data"].sum() == 840
    assert (te["n_with_token_data"] <= te["n_trials"]).all()


def test_dp_vs_sd_contrast_rows():
    expanded = _build_fixture_expanded()
    contrasts = analysis_bootstrap_contrasts(expanded, n_bootstrap=100, seed=1)
    dp = contrasts[contrasts["contrast"] == "dissent_preserving_v2 - standard_debate_v2"]
    assert "global" in set(dp["benchmark"])
    assert "countdown" in set(dp["benchmark"])
    assert "knight_knave" in set(dp["benchmark"])


def test_write_checksums(tmp_path):
    focal = tmp_path / "focal.jsonl"
    canary = tmp_path / "canary.jsonl"
    focal.write_text("\n".join(json.dumps({"i": i}) for i in range(840)) + "\n")
    canary.write_text("\n".join(json.dumps({"i": i}) for i in range(24)) + "\n")
    out = tmp_path / "checksums.txt"
    info = write_checksums(focal, canary, out, expected_focal_lines=840, expected_canary_lines=24)
    assert info["focal_main_lines"] == 840
    assert info["canary_lines"] == 24
    assert out.exists()


def test_write_checksums_fails_wrong_line_count(tmp_path):
    focal = tmp_path / "focal.jsonl"
    canary = tmp_path / "canary.jsonl"
    focal.write_text("{}\n")
    canary.write_text("{}\n")
    with pytest.raises(SystemExit, match="expected 840"):
        write_checksums(focal, canary, tmp_path / "c.txt")
