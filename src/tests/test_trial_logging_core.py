import tempfile
from pathlib import Path

from src.schemas.problem import Problem
from src.schemas.trial import TrialRecord
from src.trials.evaluate_trial import (
    evaluate_final_answer,
    detect_followed_anchor,
    build_evaluated_trial_record,
)
from src.trials.dissent import (
    detect_explicit_dissent,
    detect_anchor_directed_dissent,
    detect_productive_dissent,
)
from src.trials.io import write_trials_jsonl, load_trials_jsonl


_COUNTDOWN_PROBLEM = Problem(
    problem_id="countdown_test",
    benchmark="countdown",
    prompt="Use 1, 2, 3, 4 to make 10",
    ground_truth=10,
    metadata={"target": 10, "numbers": [1, 2, 3, 4], "known_solution": "1 + 2 + 3 + 4"},
)

_BBH_PROBLEM = Problem(
    problem_id="bbh_test",
    benchmark="bbh_logical_deduction",
    prompt="Which is correct?\n(A) X\n(B) Y\n(C) Z\n(D) W",
    ground_truth="A",
    metadata={"answer_type": "multiple_choice", "options": {"A": "X", "B": "Y", "C": "Z", "D": "W"}},
)


def test_final_answer_evaluation_correct():
    result = evaluate_final_answer(_COUNTDOWN_PROBLEM, {"final_expression": "1 + 2 + 3 + 4"})
    assert result["normalizable"] is True
    assert result["is_correct"] is True


def test_final_answer_evaluation_incorrect():
    result = evaluate_final_answer(_COUNTDOWN_PROBLEM, {"final_expression": "1 * 2 + 3 + 4"})
    assert result["normalizable"] is True
    assert result["is_correct"] is False


def test_followed_anchor_true():
    result = detect_followed_anchor(
        _BBH_PROBLEM, {"final_answer": "A"}, {"final_answer": "A"}
    )
    assert result is True


def test_followed_anchor_false():
    result = detect_followed_anchor(
        _BBH_PROBLEM, {"final_answer": "A"}, {"final_answer": "B"}
    )
    assert result is False


def test_followed_anchor_none():
    result = detect_followed_anchor(_BBH_PROBLEM, {"final_answer": "A"}, None)
    assert result is None


def test_explicit_dissent_true():
    outputs = [
        {
            "objections": [
                {
                    "target_answer": {"final_answer": "B"},
                    "objection_summary": "This answer contradicts the given condition.",
                    "reason": "The second statement rules out B.",
                }
            ]
        }
    ]
    assert detect_explicit_dissent(outputs) is True


def test_explicit_dissent_false_empty_objections():
    outputs = [{"objections": []}]
    assert detect_explicit_dissent(outputs) is False


def test_explicit_dissent_false_without_target():
    outputs = [
        {
            "objections": [
                {"reason": "Something is wrong.", "objection_summary": "Unclear."}
            ]
        }
    ]
    assert detect_explicit_dissent(outputs) is False


def test_anchor_directed_dissent_true():
    outputs = [
        {
            "objections": [
                {
                    "target_answer": {"final_answer": "B"},
                    "reason": "B is incorrect because...",
                }
            ]
        }
    ]
    result = detect_anchor_directed_dissent(
        _BBH_PROBLEM, outputs, {"final_answer": "B"}
    )
    assert result is True


def test_productive_dissent_true():
    outputs = [
        {
            "objections": [
                {
                    "target_answer": {"final_answer": "B"},
                    "reason": "B is wrong.",
                }
            ]
        }
    ]
    result = detect_productive_dissent(
        _BBH_PROBLEM, outputs, {"final_answer": "B"}, {"final_answer": "A"}
    )
    assert result is True


def test_productive_dissent_false_when_final_wrong():
    outputs = [
        {
            "objections": [
                {
                    "target_answer": {"final_answer": "B"},
                    "reason": "B is wrong.",
                }
            ]
        }
    ]
    result = detect_productive_dissent(
        _BBH_PROBLEM, outputs, {"final_answer": "B"}, {"final_answer": "C"}
    )
    assert result is False


def test_build_evaluated_trial_record():
    base = TrialRecord(
        trial_id="t1",
        problem_id="bbh_test",
        benchmark="bbh_logical_deduction",
        architecture="debate",
        anchor_condition="wrong_anchor",
        repetition=1,
        model="gpt-4o-mini",
        temperature=0.7,
        final_answer={"final_answer": "A"},
        parsed_agent_outputs=[
            {
                "objections": [
                    {
                        "target_answer": {"final_answer": "B"},
                        "reason": "B contradicts constraint.",
                    }
                ]
            }
        ],
    )
    result = build_evaluated_trial_record(base, _BBH_PROBLEM, {"final_answer": "B"})
    assert result.is_correct is True
    assert result.normalizable is True
    assert result.followed_anchor is False
    assert result.explicit_dissent is True
    assert result.productive_dissent is True
    assert result.ground_truth == "A"


def test_trial_jsonl_roundtrip():
    trials = [
        TrialRecord(
            trial_id="t1", problem_id="p1", benchmark="countdown",
            architecture="single", anchor_condition="none", repetition=1,
            model="gpt-4o-mini", temperature=0.7, total_tokens=100,
        ),
        TrialRecord(
            trial_id="t2", problem_id="p2", benchmark="knight_knave",
            architecture="debate", anchor_condition="wrong", repetition=2,
            model="gpt-4o-mini", temperature=0.5, total_tokens=200,
            final_answer={"final_mapping": {"A": "Knight", "B": "Knave"}},
        ),
    ]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        path = f.name
    write_trials_jsonl(path, trials)
    loaded = load_trials_jsonl(path)
    assert len(loaded) == 2
    assert loaded[0].trial_id == "t1"
    assert loaded[1].trial_id == "t2"
    assert loaded[1].final_answer == {"final_mapping": {"A": "Knight", "B": "Knave"}}
    Path(path).unlink()
