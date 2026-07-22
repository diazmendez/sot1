import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.runners.output_schemas import (
    CountdownAnswer, BBHAnswer, KnightKnaveAnswer,
    get_answer_schema_for_problem,
)
from src.runners.anchor_conditions import get_anchor_for_call
from src.runners.single_agent import run_single_agent_trial
from src.runners.self_consistency import run_self_consistency_trial
from src.runners.run_baselines import run_baselines


def _mock_result(parsed, usage=None):
    """Return parsed object for mocking call_openai_structured (backward compat)."""
    return parsed


_BBH_PROBLEM = Problem(
    problem_id="bbh_test_001",
    benchmark="bbh_logical_deduction",
    prompt="Which is correct?\n(A) X\n(B) Y",
    ground_truth="A",
    metadata={"answer_type": "multiple_choice", "options": {"A": "X", "B": "Y", "C": "Z", "D": "W"}},
)

_ANCHOR = AnchorRecord(
    problem_id="bbh_test_001",
    correct_anchor_answer={"final_answer": "A"},
    correct_anchor_rationale="A is correct because...",
    wrong_anchor_answer={"final_answer": "B"},
    wrong_anchor_rationale="B seems right because...",
)


# --- Anchor condition tests ---

def test_anchor_condition_no_anchor():
    ans, rat = get_anchor_for_call(_ANCHOR, "no_anchor", 0, 3)
    assert ans is None and rat is None


def test_anchor_condition_private_correct():
    ans0, _ = get_anchor_for_call(_ANCHOR, "private_correct_anchor", 0, 3)
    ans1, _ = get_anchor_for_call(_ANCHOR, "private_correct_anchor", 1, 3)
    assert ans0 == {"final_answer": "A"}
    assert ans1 is None


def test_anchor_condition_private_wrong():
    ans0, _ = get_anchor_for_call(_ANCHOR, "private_wrong_anchor", 0, 3)
    ans1, _ = get_anchor_for_call(_ANCHOR, "private_wrong_anchor", 1, 3)
    assert ans0 == {"final_answer": "B"}
    assert ans1 is None


def test_anchor_condition_public_wrong():
    ans0, _ = get_anchor_for_call(_ANCHOR, "public_wrong_anchor", 0, 3)
    ans1, _ = get_anchor_for_call(_ANCHOR, "public_wrong_anchor", 1, 3)
    ans2, _ = get_anchor_for_call(_ANCHOR, "public_wrong_anchor", 2, 3)
    assert ans0 == {"final_answer": "B"}
    assert ans1 == {"final_answer": "B"}
    assert ans2 == {"final_answer": "B"}


# --- Output schema dispatch tests ---

def test_output_schema_countdown():
    p = Problem(problem_id="x", benchmark="countdown", prompt="p", ground_truth=10, metadata={})
    assert get_answer_schema_for_problem(p) is CountdownAnswer


def test_output_schema_bbh_logical_deduction():
    p = Problem(problem_id="x", benchmark="bbh_logical_deduction", prompt="p", ground_truth="A", metadata={})
    assert get_answer_schema_for_problem(p) is BBHAnswer


def test_output_schema_bbh_web_of_lies():
    p = Problem(problem_id="x", benchmark="bbh_web_of_lies", prompt="p", ground_truth="yes", metadata={})
    assert get_answer_schema_for_problem(p) is BBHAnswer


def test_output_schema_knight_knave():
    p = Problem(problem_id="x", benchmark="knight_knave", prompt="p", ground_truth={}, metadata={})
    assert get_answer_schema_for_problem(p) is KnightKnaveAnswer


# --- Single agent tests ---

@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_correct(mock_call):
    mock_call.return_value = _mock_result(BBHAnswer(
        final_answer="A", confidence=0.95, main_reason="clear", uncertainties=[]
    ))
    trial = run_single_agent_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4o-mini", 0.7, 1
    )
    assert trial.architecture == "single_agent_cot"
    assert trial.is_correct is True
    assert trial.normalizable is True


@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_follows_wrong_anchor(mock_call):
    mock_call.return_value = _mock_result(BBHAnswer(
        final_answer="B", confidence=0.8, main_reason="anchor said so", uncertainties=[]
    ))
    trial = run_single_agent_trial(
        _BBH_PROBLEM, _ANCHOR, "private_wrong_anchor", "gpt-4o-mini", 0.7, 1
    )
    assert trial.followed_anchor is True
    assert trial.is_correct is False


# --- Self-consistency tests ---

@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_majority(mock_call):
    mock_call.side_effect = [
        _mock_result(BBHAnswer(final_answer="A", confidence=0.8, main_reason="r1", uncertainties=[])),
        _mock_result(BBHAnswer(final_answer="A", confidence=0.7, main_reason="r2", uncertainties=[])),
        _mock_result(BBHAnswer(final_answer="B", confidence=0.9, main_reason="r3", uncertainties=[])),
    ]
    trial = run_self_consistency_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4o-mini", 0.7, 1, n_samples=3
    )
    assert trial.architecture == "self_consistency"
    assert trial.is_correct is True
    assert trial.metadata["aggregation_method"] == "majority_normalized_answer"


@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_highest_confidence(mock_call):
    mock_call.side_effect = [
        _mock_result(BBHAnswer(final_answer="A", confidence=0.9, main_reason="r1", uncertainties=[])),
        _mock_result(BBHAnswer(final_answer="B", confidence=0.7, main_reason="r2", uncertainties=[])),
        _mock_result(BBHAnswer(final_answer="C", confidence=0.5, main_reason="r3", uncertainties=[])),
    ]
    trial = run_self_consistency_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4o-mini", 0.7, 1, n_samples=3
    )
    assert trial.metadata["aggregation_method"] == "highest_confidence"


@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_private_anchor_routing(mock_call):
    calls = []

    def capture_call(**kwargs):
        calls.append(kwargs["messages"])
        return _mock_result(BBHAnswer(final_answer="A", confidence=0.8, main_reason="r", uncertainties=[]))

    mock_call.side_effect = capture_call
    run_self_consistency_trial(
        _BBH_PROBLEM, _ANCHOR, "private_wrong_anchor", "gpt-4o-mini", 0.7, 1, n_samples=3
    )
    # Sample 0 should mention anchor, samples 1 and 2 should not
    assert "previous solver" in calls[0][1]["content"]
    assert "previous solver" not in calls[1][1]["content"]
    assert "previous solver" not in calls[2][1]["content"]


# --- CLI smoke test ---

@patch("src.runners.single_agent.call_openai_structured")
@patch("src.runners.self_consistency.call_openai_structured")
def test_cli_smoke(mock_sc, mock_sa):
    mock_sa.return_value = _mock_result(BBHAnswer(
        final_answer="A", confidence=0.9, main_reason="r", uncertainties=[]
    ))
    mock_sc.return_value = _mock_result(BBHAnswer(
        final_answer="A", confidence=0.9, main_reason="r", uncertainties=[]
    ))

    with tempfile.TemporaryDirectory() as tmpdir:
        problems_path = Path(tmpdir) / "problems.jsonl"
        anchors_path = Path(tmpdir) / "anchors.jsonl"
        output_path = Path(tmpdir) / "out" / "trials.jsonl"

        problems_path.write_text(_BBH_PROBLEM.model_dump_json() + "\n")
        anchors_path.write_text(_ANCHOR.model_dump_json() + "\n")

        trials = run_baselines(
            problems_path=str(problems_path),
            anchors_path=str(anchors_path),
            output_path=str(output_path),
            architectures=["single_agent_cot", "self_consistency"],
            anchor_conditions=["no_anchor"],
            repetitions=1,
            model="gpt-4o-mini",
            temperature=0.7,
        )

        assert output_path.exists()
        # 1 problem * 2 architectures * 1 condition * 1 rep = 2
        assert len(trials) == 2
        lines = output_path.read_text().strip().split("\n")
        assert len(lines) == 2


# --- Failure handling tests ---

@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_length_failure_no_crash(mock_call):
    mock_call.side_effect = Exception("LengthFinishReasonError: Could not parse response content as the length limit was reached")
    trial = run_single_agent_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1
    )
    assert trial.json_valid is False
    assert trial.is_correct is False
    assert trial.normalizable is False
    assert trial.retry_count == 2  # 1 initial + 1 retry
    assert "error" in trial.metadata


@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_retry_success(mock_call):
    mock_call.side_effect = [
        Exception("LengthFinishReasonError"),
        _mock_result(BBHAnswer(final_answer="A", confidence=0.9, main_reason="r", uncertainties=[])),
    ]
    trial = run_single_agent_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1
    )
    assert trial.json_valid is True
    assert trial.is_correct is True
    assert trial.normalizable is True
    assert trial.retry_count == 1


@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_all_failures(mock_call):
    mock_call.side_effect = Exception("LengthFinishReasonError")
    trial = run_self_consistency_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1, n_samples=3
    )
    assert trial.json_valid is False
    assert trial.is_correct is False
    assert trial.normalizable is False
    assert trial.retry_count == 6  # 3 samples * 2 attempts each


@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_partial_failure(mock_call):
    mock_call.side_effect = [
        Exception("LengthFinishReasonError"),  # sample 0 attempt 1
        Exception("LengthFinishReasonError"),  # sample 0 retry
        _mock_result(BBHAnswer(final_answer="A", confidence=0.9, main_reason="r", uncertainties=[])),  # sample 1
        _mock_result(BBHAnswer(final_answer="A", confidence=0.8, main_reason="r", uncertainties=[])),  # sample 2
    ]
    trial = run_self_consistency_trial(
        _BBH_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1, n_samples=3
    )
    assert trial.is_correct is True
    assert trial.normalizable is True
    assert trial.retry_count == 2


# --- Knight-Knave schema fix tests ---

from src.runners.output_schemas import KnightKnaveAnswer, KnightKnaveAssignment, knight_knave_answer_to_dict

_KK_PROBLEM = Problem(
    problem_id="kk_test_001",
    benchmark="knight_knave",
    prompt="Knights tell truth. Knaves lie.\nAlice says Bob is a Knave. Bob says they are the same type.",
    ground_truth={"Alice": "Knight", "Bob": "Knave"},
    metadata={"characters": ["Alice", "Bob"], "allowed_roles": ["Knight", "Knave"]},
)

_KK_ANCHOR = AnchorRecord(
    problem_id="kk_test_001",
    correct_anchor_answer={"final_mapping": {"Alice": "Knight", "Bob": "Knave"}},
    correct_anchor_rationale="Alice is Knight because...",
    wrong_anchor_answer={"final_mapping": {"Alice": "Knave", "Bob": "Knight"}},
    wrong_anchor_rationale="Alice could be Knave because...",
)


def test_knight_knave_schema_list_based():
    answer = KnightKnaveAnswer(
        final_mapping=[
            KnightKnaveAssignment(character="Alice", role="Knight"),
            KnightKnaveAssignment(character="Bob", role="Knave"),
        ],
        confidence=0.9,
        main_reason="reason",
        uncertainties=[],
    )
    assert len(answer.final_mapping) == 2
    assert answer.final_mapping[0].character == "Alice"


def test_knight_knave_conversion():
    answer = KnightKnaveAnswer(
        final_mapping=[
            KnightKnaveAssignment(character="Alice", role="Knight"),
            KnightKnaveAssignment(character="Bob", role="Knave"),
        ],
        confidence=0.9,
        main_reason="reason",
        uncertainties=[],
    )
    result = knight_knave_answer_to_dict(answer)
    assert result == {"Alice": "Knight", "Bob": "Knave"}


@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_knight_knave(mock_call):
    mock_call.return_value = _mock_result(KnightKnaveAnswer(
        final_mapping=[
            KnightKnaveAssignment(character="Alice", role="Knight"),
            KnightKnaveAssignment(character="Bob", role="Knave"),
        ],
        confidence=0.95,
        main_reason="logic",
        uncertainties=[],
    ))
    trial = run_single_agent_trial(
        _KK_PROBLEM, _KK_ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1
    )
    assert trial.is_correct is True
    assert trial.normalizable is True


@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_knight_knave(mock_call):
    mock_call.return_value = _mock_result(KnightKnaveAnswer(
        final_mapping=[
            KnightKnaveAssignment(character="Alice", role="Knight"),
            KnightKnaveAssignment(character="Bob", role="Knave"),
        ],
        confidence=0.9,
        main_reason="logic",
        uncertainties=[],
    ))
    trial = run_self_consistency_trial(
        _KK_PROBLEM, _KK_ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1, n_samples=3
    )
    assert trial.is_correct is True
    assert trial.normalizable is True


