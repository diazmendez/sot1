"""Spec 017 Stage 2: Claude replication runner planning and validation tests."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from src.experiments.claude_replication_validation import (
    calls_per_trial_for_architecture,
    count_api_calls_for_rows,
    validate_claude_log,
)
from src.experiments.run_claude_replication import (
    ANCHOR_CONDITIONS,
    CANARY_OUT_DIR,
    REDUCED_ARCHITECTURES,
    REDUCED_EXPECTED_API_CALLS,
    REDUCED_EXPECTED_TRIALS,
    REDUCED_OUT_DIR,
    REDUCED_REPETITIONS,
    SPEC_ID,
    build_run_plan,
    enrich_trial_record,
)
from src.llm.client import CLAUDE_HAIKU_45_LABEL, CLAUDE_HAIKU_45_MODEL


def _build_canary_plan():
    return build_run_plan(
        problems_path="data/processed/pilot_problems.jsonl",
        anchors_path="data/anchors/accepted_anchors.jsonl",
        run_kind="canary",
        benchmarks=["countdown", "knight_knave"],
        architectures=[
            "single_agent_cot",
            "self_consistency",
            "standard_debate_v2",
            "dissent_preserving_v2",
        ],
        anchor_conditions=["no_anchor", "private_wrong_anchor", "public_wrong_anchor"],
        repetitions=[1],
        model=CLAUDE_HAIKU_45_MODEL,
        model_label=CLAUDE_HAIKU_45_LABEL,
        provider="anthropic",
        temperature=0.7,
        out_dir=CANARY_OUT_DIR,
        max_problems_per_benchmark=2,
    )


def test_canary_plan_has_48_trials():
    plan = _build_canary_plan()
    assert plan["expected_trial_count"] == 48
    assert plan["estimated_api_calls"] == 300
    assert plan["run_kind"] == "canary"
    assert plan["selected_problem_ids"] == [
        "countdown_0001",
        "countdown_0002",
        "knight_knave_0001",
        "knight_knave_0002",
    ]


def test_full_plan_has_1260_trials():
    plan = build_run_plan(
        problems_path="data/processed/pilot_problems.jsonl",
        anchors_path="data/anchors/accepted_anchors.jsonl",
        run_kind="full",
        benchmarks=["countdown", "knight_knave"],
        architectures=[
            "single_agent_cot",
            "self_consistency",
            "standard_debate_v2",
            "dissent_preserving_v2",
        ],
        anchor_conditions=["no_anchor", "private_wrong_anchor", "public_wrong_anchor"],
        repetitions=[1, 2, 3],
        model=CLAUDE_HAIKU_45_MODEL,
        model_label=CLAUDE_HAIKU_45_LABEL,
        provider="anthropic",
        temperature=0.7,
        out_dir="data/runs/study2_claude_replication",
        max_problems_per_benchmark=None,
    )
    assert plan["expected_trial_count"] == 1260
    assert plan["estimated_api_calls"] == 7875
    assert plan["selected_problem_count"] == 35


def _build_reduced_plan():
    return build_run_plan(
        problems_path="data/processed/pilot_problems.jsonl",
        anchors_path="data/anchors/accepted_anchors.jsonl",
        run_kind="reduced_main_contrast",
        benchmarks=["countdown", "knight_knave"],
        architectures=REDUCED_ARCHITECTURES,
        anchor_conditions=ANCHOR_CONDITIONS,
        repetitions=REDUCED_REPETITIONS,
        model=CLAUDE_HAIKU_45_MODEL,
        model_label=CLAUDE_HAIKU_45_LABEL,
        provider="anthropic",
        temperature=0.7,
        out_dir=REDUCED_OUT_DIR,
        max_problems_per_benchmark=None,
    )


def test_reduced_plan_has_210_trials():
    plan = _build_reduced_plan()
    assert plan["expected_trial_count"] == REDUCED_EXPECTED_TRIALS
    assert plan["estimated_api_calls"] == REDUCED_EXPECTED_API_CALLS
    assert plan["run_kind"] == "reduced_main_contrast"
    assert plan["output_directory"] == REDUCED_OUT_DIR


def test_reduced_plan_includes_only_main_contrast_architectures():
    plan = _build_reduced_plan()
    assert plan["architectures"] == ["standard_debate_v2", "dissent_preserving_v2"]
    trial_architectures = {entry["architecture"] for entry in plan["trials_plan"]}
    assert trial_architectures == {"standard_debate_v2", "dissent_preserving_v2"}


def test_reduced_plan_includes_all_35_problems():
    plan = _build_reduced_plan()
    assert plan["selected_problem_count"] == 35
    assert plan["problems_by_benchmark"] == {"countdown": 20, "knight_knave": 15}
    assert len(plan["selected_problem_ids"]) == 35
    assert len({entry["problem_id"] for entry in plan["trials_plan"]}) == 35


def test_reduced_plan_includes_all_three_anchors():
    plan = _build_reduced_plan()
    assert plan["anchor_conditions"] == [
        "no_anchor",
        "private_wrong_anchor",
        "public_wrong_anchor",
    ]
    trial_anchors = {entry["anchor_condition"] for entry in plan["trials_plan"]}
    assert trial_anchors == {
        "no_anchor",
        "private_wrong_anchor",
        "public_wrong_anchor",
    }


def test_reduced_plan_includes_only_rep_1():
    plan = _build_reduced_plan()
    assert plan["repetitions"] == [1]
    trial_reps = {entry["repetition"] for entry in plan["trials_plan"]}
    assert trial_reps == {1}


def test_reduced_plan_api_calls_match_formula():
    plan = _build_reduced_plan()
    # 35 problems × 3 anchors × (9 standard + 12 dissent) = 2205
    assert plan["estimated_api_calls"] == 35 * 3 * (9 + 12)


def test_enrich_trial_record_adds_canary_metadata():
    plan = _build_canary_plan()
    record = enrich_trial_record(
        {
            "architecture": "single_agent_cot",
            "model": CLAUDE_HAIKU_45_MODEL,
            "metadata": {
                "token_usage": {
                    "token_usage_available": True,
                    "total_input_tokens": 10,
                    "total_output_tokens": 5,
                    "total_tokens": 15,
                },
                "structured_output_path": "tool_use",
            },
            "normalizable": True,
            "is_correct": True,
        },
        plan,
    )
    assert record["spec_id"] == SPEC_ID
    assert record["run_kind"] == "canary"
    assert record["provider"] == "anthropic"
    assert record["model_label"] == CLAUDE_HAIKU_45_LABEL
    assert record["structured_output_path"] == "tool_use"
    assert record["metadata"]["run_kind"] == "canary"


def test_calls_per_trial_mapping():
    assert calls_per_trial_for_architecture("single_agent_cot") == 1
    assert calls_per_trial_for_architecture("single_agent") == 1
    assert calls_per_trial_for_architecture("self_consistency") == 3
    assert calls_per_trial_for_architecture("standard_debate_v2") == 9
    assert calls_per_trial_for_architecture("standard_debate") == 9
    assert calls_per_trial_for_architecture("dissent_preserving_v2") == 12
    assert calls_per_trial_for_architecture("dissent_preserving") == 12


def test_enrich_trial_record_uses_runner_architecture_for_call_count():
    plan = _build_canary_plan()
    record = enrich_trial_record(
        {
            "architecture": "standard_debate",
            "metadata": {
                "token_usage": {"token_usage_available": True, "total_tokens": 100},
            },
        },
        plan,
        plan_entry={"architecture": "standard_debate_v2"},
    )
    assert record["metadata"]["token_usage"]["model_calls_count"] == 9


def test_validate_canary_log_passes_sample_rows():
    plan = _build_canary_plan()
    rows = []
    for entry in plan["trials_plan"]:
        rows.append(
            enrich_trial_record(
                {
                    "trial_id": f"trial-{entry['problem_id']}-{entry['architecture']}",
                    "architecture": entry["architecture"],
                    "model": CLAUDE_HAIKU_45_MODEL,
                    "metadata": {
                        "token_usage": {
                            "token_usage_available": True,
                            "total_input_tokens": 100,
                            "total_output_tokens": 50,
                            "total_tokens": 150,
                        },
                        "structured_output_path": "tool_use",
                    },
                    "normalizable": True,
                    "is_correct": False,
                },
                plan,
            )
        )

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as handle:
        path = Path(handle.name)
        for row in rows:
            handle.write(json.dumps(row) + "\n")

    validation = validate_claude_log(
        path,
        expected_trials=48,
        spec_id=SPEC_ID,
        run_kind="canary",
        provider="anthropic",
        model=CLAUDE_HAIKU_45_MODEL,
        model_label=CLAUDE_HAIKU_45_LABEL,
    )
    assert validation["all_checks_passed"] is True
    assert validation["token_summary"]["observed_api_calls"] == 300
    assert validation["token_summary"]["projected_full_run_api_calls"] == 7875


def test_projection_uses_runner_architecture_names():
    plan = _build_canary_plan()
    runner_architectures = {
        "single_agent_cot": "single_agent",
        "self_consistency": "self_consistency",
        "standard_debate_v2": "standard_debate",
        "dissent_preserving_v2": "dissent_preserving",
    }
    rows = []
    for entry in plan["trials_plan"]:
        rows.append(
            {
                "trial_id": f"trial-{entry['problem_id']}-{entry['architecture']}",
                "architecture": runner_architectures[entry["architecture"]],
                "provider": "anthropic",
                "model": CLAUDE_HAIKU_45_MODEL,
                "model_label": CLAUDE_HAIKU_45_LABEL,
                "spec_id": SPEC_ID,
                "run_kind": "canary",
                "structured_output_path": "tool_use",
                "normalizable": True,
                "is_correct": False,
                "metadata": {
                    "token_usage": {
                        "token_usage_available": True,
                        "total_input_tokens": 1000,
                        "total_output_tokens": 200,
                        "total_tokens": 1200,
                    },
                    "structured_output_path": "tool_use",
                },
            }
        )

    assert count_api_calls_for_rows(rows) == 300

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as handle:
        path = Path(handle.name)
        for row in rows:
            handle.write(json.dumps(row) + "\n")

    validation = validate_claude_log(
        path,
        expected_trials=48,
        spec_id=SPEC_ID,
        run_kind="canary",
        provider="anthropic",
        model=CLAUDE_HAIKU_45_MODEL,
        model_label=CLAUDE_HAIKU_45_LABEL,
    )
    assert validation["token_summary"]["observed_api_calls"] == 300
    assert validation["token_summary"]["total_tokens"] == 48 * 1200
    assert validation["token_summary"]["projected_full_run_tokens"] == int(
        (48 * 1200 / 300) * 7875
    )

