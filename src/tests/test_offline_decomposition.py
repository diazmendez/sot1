"""Tests for Spec 018 offline decomposition (no model calls)."""
from pathlib import Path

import pytest

from src.analysis.offline_decomposition import (
    DEFAULT_CLAUDE_DIR,
    DEFAULT_FOCAL_DIR,
    aggregate_like_runners,
    build_trial_tables,
    consistency_checks,
    find_valid_countdown_expression,
    first_pass_outputs,
    iter_raw_trials,
    load_problems,
    output_answer,
    screen_rationale,
)
from src.schemas.problem import Problem

CD = Problem(
    problem_id="countdown_x",
    benchmark="countdown",
    prompt="Use 1, 2, 3, 4 to reach 10.",
    ground_truth=10,
    metadata={"target": 10, "numbers": [1, 2, 3, 4]},
)


# --- expression extraction -------------------------------------------------

def test_finds_solution_written_after_wrong_commitment():
    text = ("12 - 3 = 9 which is not 10. Checking again: (1 + 3) * (4 - 2) = 8. "
            "Another approach: (2 * 4) + (3 - 1) = 8 + 2 = 10.")
    assert find_valid_countdown_expression(text, 10, [1, 2, 3, 4]) == "(2 * 4) + (3 - 1)"


def test_rejects_expressions_that_reuse_or_miss_numbers():
    text = "(2 + 3) * 2 = 10 but 2 is used twice; 4 + 3 + 2 = 9."
    assert find_valid_countdown_expression(text, 10, [1, 2, 3, 4]) is None


def test_accepts_unicode_operators():
    assert find_valid_countdown_expression("so 1 × 2 × 3 + 4 works", 10, [1, 2, 3, 4]) == "1 * 2 * 3 + 4"


def test_empty_text():
    assert find_valid_countdown_expression(None, 10, [1, 2, 3, 4]) is None
    assert find_valid_countdown_expression("", 10, [1, 2, 3, 4]) is None


# --- aggregation mirrors the runners -----------------------------------------

def test_majority_wins():
    a = {"final_expression": "1 + 2 + 3 + 4"}
    b = {"final_expression": "4 * 3 - 2 + 1"}
    assert aggregate_like_runners(CD, [(b, 1.0), (a, 0.2), (a, 0.3)]) == a


def test_no_majority_uses_highest_confidence():
    a = {"final_expression": "1 + 2 + 3 + 4"}
    b = {"final_expression": "4 + 3 + 2 + 1"}  # equivalent but a different string: no majority
    c = {"final_expression": "4 * 3 - 2 - 1"}
    assert aggregate_like_runners(CD, [(c, 0.5), (b, 0.9), (a, 0.7)]) == b


def test_no_candidates():
    assert aggregate_like_runners(CD, [(None, 1.0)]) is None


# --- output handling -------------------------------------------------------------

def test_first_pass_outputs_debate_keeps_round_one_solvers():
    outs = [
        {"round": 1, "solver": 1, "final_expression": "a"},
        {"round": 1, "solver": 2, "final_expression": "b"},
        {"round": 2, "solver": 1, "current_answer": {}},
        {"round": 4, "role": "reconciler"},
    ]
    assert [o["final_expression"] for o in first_pass_outputs(outs)] == ["a", "b"]


def test_first_pass_outputs_baselines_keep_all():
    outs = [{"final_expression": "a"}, {"final_expression": "b"}, {"final_expression": "c"}]
    assert len(first_pass_outputs(outs)) == 3


def test_knight_knave_list_mapping_is_converted():
    out = {"final_mapping": [{"character": "Alice", "role": "Knave"}, {"character": "Bob", "role": "Knight"}]}
    assert output_answer("knight_knave", out) == {"final_mapping": {"Alice": "Knave", "Bob": "Knight"}}


def test_screen_rationale():
    assert screen_rationale("It evaluates to 6 instead of 10.") == ["instead of"]
    assert screen_rationale("Alice is a Knight and Bob is a Knave.") == []


# --- synthetic trial ---------------------------------------------------------------

def test_build_trial_tables_synthetic_debate_trial():
    trial = {
        "trial_id": "t1",
        "problem_id": "countdown_x",
        "architecture": "standard_debate",
        "anchor_condition": "no_anchor",
        "repetition": 1,
        "model": "m",
        "final_answer": {"final_expression": "(2 * 4) + (3 - 1)"},
        "parsed_agent_outputs": [
            {"round": 1, "solver": 1, "final_expression": "4 * 3 - (2 + 1)", "confidence": 1.0,
             "main_reason": "12 - 3 = 9, wrong. Instead (2 * 4) + (3 - 1) = 10."},
            {"round": 1, "solver": 2, "final_expression": "4 * 3 - (2 + 1)", "confidence": 1.0,
             "main_reason": "12 - 3 = 9."},
            {"round": 1, "solver": 3, "final_expression": "(1 + 3) * (4 - 2)", "confidence": 0.9,
             "main_reason": "4 * 2 = 8."},
            {"round": 3, "solver": 1, "final_expression": "(2 * 4) + (3 - 1)", "confidence": 1.0},
        ],
        "metadata": {"token_usage": {"total_tokens": 100, "token_usage_available": True}},
    }
    trials, outputs = build_trial_tables({"countdown_x": CD}, [("focal", trial)])
    row = trials.iloc[0]
    assert row["architecture"] == "standard_debate_v2"
    assert row["n_first_pass"] == 3
    assert bool(row["final_correct"]) is True
    assert bool(row["first_pass_vote_correct"]) is False
    assert bool(row["first_pass_any_valid_final"]) is False
    assert bool(row["first_pass_any_valid_incl_reasoning"]) is True
    assert row["total_tokens"] == 100
    assert int(outputs["wrong_final_with_solution_in_reasoning"].sum()) == 1


# --- committed data --------------------------------------------------------------

@pytest.mark.skipif(not Path(DEFAULT_FOCAL_DIR).exists() or not Path(DEFAULT_CLAUDE_DIR).exists(),
                    reason="committed trial logs not available")
def test_committed_logs_reproduce_published_counts():
    trials, _ = build_trial_tables(load_problems(), iter_raw_trials())
    assert trials.groupby("source").size().to_dict() == {"original": 600, "focal": 840, "claude": 210}

    study1 = trials[trials["source"].isin(["original", "focal"])]
    correct = study1.groupby("architecture")["final_correct"].sum().to_dict()
    assert correct == {
        "single_agent_cot": 150,
        "self_consistency": 154,
        "standard_debate_v2": 269,
        "dissent_preserving_v2": 270,
    }

    claude = trials[trials["source"] == "claude"].groupby("architecture")["final_correct"].sum().to_dict()
    assert claude == {"standard_debate_v2": 94, "dissent_preserving_v2": 89}

    checks = consistency_checks(trials)
    rates = checks.dropna(subset=["agreement_rate"])["agreement_rate"]
    assert (rates == 1.0).all()
