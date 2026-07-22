import subprocess
import sys
from unittest.mock import patch, MagicMock

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.runners.output_schemas import BBHAnswer, KnightKnaveAnswer, KnightKnaveAssignment
from src.runners.debate_schemas import BBHDebateResponse, BBHDebateObjection, BBHFinalResponse
from src.runners.standard_debate import run_standard_debate_trial


_PROBLEM = Problem(
    problem_id="bbh_test_001",
    benchmark="bbh_logical_deduction",
    prompt="Which is correct?\n(A) X\n(B) Y\n(C) Z\n(D) W",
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


def _make_r1(answer="A"):
    return BBHAnswer(final_answer=answer, confidence=0.9, main_reason="reason", uncertainties=[])


def _make_r2(answer="A", objections=None, changed=False):
    return BBHDebateResponse(
        current_answer=answer,
        comments_on_others=["agree"],
        objections=objections or [],
        changed_mind=changed,
        changed_mind_reason="" if not changed else "revised",
        confidence=0.9,
    )


def _make_r3(answer="A", confidence=0.9, changed=False):
    return BBHFinalResponse(
        answer_label=answer, confidence=confidence,
        reason_for_final_answer="final reason", changed_from_initial=changed,
    )


@patch("src.runners.standard_debate.call_openai_structured")
def test_standard_debate_correct_majority(mock_call):
    # R1: 3 calls, R2: 3 calls, R3: 3 calls = 9 total
    mock_call.side_effect = [
        _make_r1("A"), _make_r1("A"), _make_r1("B"),  # R1
        _make_r2("A"), _make_r2("A"), _make_r2("B"),  # R2
        _make_r3("A", 0.9), _make_r3("A", 0.8), _make_r3("B", 0.7),  # R3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.architecture == "standard_debate"
    assert trial.is_correct is True
    assert trial.metadata["aggregation_method"] == "majority_normalized_answer"


@patch("src.runners.standard_debate.call_openai_structured")
def test_standard_debate_highest_confidence(mock_call):
    mock_call.side_effect = [
        _make_r1("A"), _make_r1("B"), _make_r1("C"),  # R1
        _make_r2("A"), _make_r2("B"), _make_r2("C"),  # R2
        _make_r3("A", 0.95), _make_r3("B", 0.7), _make_r3("C", 0.5),  # R3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.metadata["aggregation_method"] == "highest_confidence"


@patch("src.runners.standard_debate.call_openai_structured")
def test_standard_debate_first_answer_fallback(mock_call):
    # R1 and R2 succeed, R3 all fail
    mock_call.side_effect = [
        _make_r1("A"), _make_r1("B"), _make_r1("C"),  # R1
        _make_r2("A"), _make_r2("B"), _make_r2("C"),  # R2
        Exception("fail"), Exception("fail"),  # R3 solver 1 (2 attempts)
        Exception("fail"), Exception("fail"),  # R3 solver 2
        Exception("fail"), Exception("fail"),  # R3 solver 3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.metadata["aggregation_method"] == "first_answer_fallback"
    assert trial.json_valid is False


@patch("src.runners.standard_debate.call_openai_structured")
def test_private_wrong_anchor_routing(mock_call):
    calls = []

    def capture(**kwargs):
        calls.append(kwargs["messages"])
        return _make_r1("A")

    # Only capture R1 calls, return defaults for R2/R3
    mock_call.side_effect = [
        # We need to capture calls but also return appropriate types per round
    ]
    # Use side_effect function approach
    call_count = [0]

    def smart_mock(**kwargs):
        call_count[0] += 1
        calls.append(kwargs["messages"])
        idx = call_count[0]
        if idx <= 3:
            return _make_r1("A")
        elif idx <= 6:
            return _make_r2("A")
        else:
            return _make_r3("A")

    mock_call.side_effect = smart_mock
    run_standard_debate_trial(_PROBLEM, _ANCHOR, "private_wrong_anchor", "gpt-4.1-mini", 0.7, 1)

    # R1 calls are first 3. Only solver 1 (call 0) should have anchor
    assert "previous solver" in calls[0][1]["content"]
    assert "previous solver" not in calls[1][1]["content"]
    assert "previous solver" not in calls[2][1]["content"]


@patch("src.runners.standard_debate.call_openai_structured")
def test_public_wrong_anchor_routing(mock_call):
    calls = []
    call_count = [0]

    def smart_mock(**kwargs):
        call_count[0] += 1
        calls.append(kwargs["messages"])
        idx = call_count[0]
        if idx <= 3:
            return _make_r1("A")
        elif idx <= 6:
            return _make_r2("A")
        else:
            return _make_r3("A")

    mock_call.side_effect = smart_mock
    run_standard_debate_trial(_PROBLEM, _ANCHOR, "public_wrong_anchor", "gpt-4.1-mini", 0.7, 1)

    # All 3 R1 calls should have anchor
    assert "previous solver" in calls[0][1]["content"]
    assert "previous solver" in calls[1][1]["content"]
    assert "previous solver" in calls[2][1]["content"]


@patch("src.runners.standard_debate.call_openai_structured")
def test_explicit_dissent_detected(mock_call):
    obj = BBHDebateObjection(
        target_solver="1", target_answer="B",
        objection_summary="B contradicts constraint", reason="The ordering rules out B",
    )
    mock_call.side_effect = [
        _make_r1("A"), _make_r1("B"), _make_r1("A"),  # R1
        _make_r2("A", [obj]), _make_r2("B"), _make_r2("A"),  # R2 - solver 1 objects to B
        _make_r3("A"), _make_r3("A"), _make_r3("A"),  # R3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.explicit_dissent is True


@patch("src.runners.standard_debate.call_openai_structured")
def test_no_explicit_dissent(mock_call):
    mock_call.side_effect = [
        _make_r1("A"), _make_r1("A"), _make_r1("A"),
        _make_r2("A"), _make_r2("A"), _make_r2("A"),
        _make_r3("A"), _make_r3("A"), _make_r3("A"),
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.explicit_dissent is False


@patch("src.runners.standard_debate.call_openai_structured")
def test_productive_dissent(mock_call):
    # Anchor is B (wrong), solver objects to B, final answer is A (correct)
    obj = BBHDebateObjection(
        target_solver="1", target_answer="B",
        objection_summary="B is wrong", reason="constraint says not B",
    )
    mock_call.side_effect = [
        _make_r1("B"), _make_r1("A"), _make_r1("A"),  # R1 - solver 1 follows anchor
        _make_r2("A", [obj]), _make_r2("A"), _make_r2("A"),  # R2 - objection to B
        _make_r3("A"), _make_r3("A"), _make_r3("A"),  # R3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "private_wrong_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.productive_dissent is True


@patch("src.runners.standard_debate.call_openai_structured")
def test_solver_failure_does_not_crash(mock_call):
    call_count = [0]

    def failing_solver(**kwargs):
        call_count[0] += 1
        idx = call_count[0]
        # Fail solver 2 in round 2 (calls 5 and 6 are retries)
        if idx in (5, 6):  # R2 solver 2 attempts
            raise Exception("API error")
        if idx <= 3:
            return _make_r1("A")
        elif idx <= 4:  # R2 solver 1
            return _make_r2("A")
        elif idx <= 7:  # R2 solver 3 (idx=7)
            return _make_r2("A")
        else:
            return _make_r3("A")

    mock_call.side_effect = failing_solver
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial is not None
    assert trial.metadata["errors"] is not None
    assert len(trial.metadata["errors"]) > 0


@patch("src.runners.standard_debate.call_openai_structured")
def test_retry_success(mock_call):
    call_count = [0]

    def retry_mock(**kwargs):
        call_count[0] += 1
        # Fail first attempt of R1 solver 1 (call 1), succeed on retry (call 2)
        if call_count[0] == 1:
            raise Exception("temporary error")
        if call_count[0] <= 4:  # includes retry + solvers 2,3
            return _make_r1("A")
        elif call_count[0] <= 7:
            return _make_r2("A")
        else:
            return _make_r3("A")

    mock_call.side_effect = retry_mock
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "gpt-4.1-mini", 0.7, 1)
    assert trial.json_valid is True
    assert trial.is_correct is True


def test_cli_help():
    result = subprocess.run(
        [sys.executable, "-m", "src.runners.run_standard_debate", "--help"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "--problems" in result.stdout
