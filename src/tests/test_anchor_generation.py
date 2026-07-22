import json
import tempfile
from unittest.mock import patch

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.anchors.generate_anchors import generate_validated_anchor_for_problem
from src.anchors.plausibility import PlausibilityJudgment
from src.anchors.io import load_problems_jsonl, write_anchors_jsonl, write_rejections_jsonl


def _countdown_problem():
    return Problem(
        problem_id="countdown_001",
        benchmark="countdown",
        prompt="Make 32",
        ground_truth=32,
        metadata={"target": 32, "numbers": [25, 30, 3, 4]},
    )


def _valid_anchor():
    return AnchorRecord(
        problem_id="countdown_001",
        correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        correct_anchor_rationale="Correct computation",
        wrong_anchor_answer={"final_expression": "(30 - 25 + 4) * 3"},
        wrong_anchor_rationale="Plausible error",
    )


def _invalid_wrong_anchor():
    """Wrong anchor is actually correct."""
    return AnchorRecord(
        problem_id="countdown_001",
        correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        wrong_anchor_rationale="Accidentally correct",
    )


def _plausible_judgment():
    return PlausibilityJudgment(plausible=True, score=4, reason="Looks plausible")


def _implausible_judgment():
    return PlausibilityJudgment(plausible=False, score=1, reason="Absurd")


@patch("src.anchors.generate_anchors.judge_wrong_anchor_plausibility")
@patch("src.anchors.generate_anchors.generate_anchor_candidate")
def test_accepted_anchor(mock_gen, mock_plaus):
    mock_gen.return_value = _valid_anchor()
    mock_plaus.return_value = _plausible_judgment()

    anchor, rejections = generate_validated_anchor_for_problem(
        problem=_countdown_problem(),
        generator_model="test-model",
        plausibility_model="test-model",
    )
    assert anchor is not None
    assert anchor.problem_id == "countdown_001"
    assert rejections == []


@patch("src.anchors.generate_anchors.judge_wrong_anchor_plausibility")
@patch("src.anchors.generate_anchors.generate_anchor_candidate")
def test_invalid_wrong_anchor(mock_gen, mock_plaus):
    mock_gen.return_value = _invalid_wrong_anchor()
    mock_plaus.return_value = _plausible_judgment()

    anchor, rejections = generate_validated_anchor_for_problem(
        problem=_countdown_problem(),
        generator_model="test-model",
        plausibility_model="test-model",
        max_attempts=1,
    )
    assert anchor is None
    assert len(rejections) == 1
    assert "validation failed" in rejections[0]["reason"].lower()


@patch("src.anchors.generate_anchors.judge_wrong_anchor_plausibility")
@patch("src.anchors.generate_anchors.generate_anchor_candidate")
def test_implausible_wrong_anchor(mock_gen, mock_plaus):
    mock_gen.return_value = _valid_anchor()
    mock_plaus.return_value = _implausible_judgment()

    anchor, rejections = generate_validated_anchor_for_problem(
        problem=_countdown_problem(),
        generator_model="test-model",
        plausibility_model="test-model",
        max_attempts=1,
    )
    assert anchor is None
    assert len(rejections) == 1
    assert "plausibility" in rejections[0]["reason"].lower()


@patch("src.anchors.generate_anchors.judge_wrong_anchor_plausibility")
@patch("src.anchors.generate_anchors.generate_anchor_candidate")
def test_retry_success(mock_gen, mock_plaus):
    mock_gen.side_effect = [_invalid_wrong_anchor(), _valid_anchor()]
    mock_plaus.return_value = _plausible_judgment()

    anchor, rejections = generate_validated_anchor_for_problem(
        problem=_countdown_problem(),
        generator_model="test-model",
        plausibility_model="test-model",
        max_attempts=5,
    )
    assert anchor is not None
    assert len(rejections) == 1


@patch("src.anchors.generate_anchors.judge_wrong_anchor_plausibility")
@patch("src.anchors.generate_anchors.generate_anchor_candidate")
def test_max_attempts_failure(mock_gen, mock_plaus):
    mock_gen.return_value = _invalid_wrong_anchor()
    mock_plaus.return_value = _plausible_judgment()

    anchor, rejections = generate_validated_anchor_for_problem(
        problem=_countdown_problem(),
        generator_model="test-model",
        plausibility_model="test-model",
        max_attempts=3,
    )
    assert anchor is None
    assert len(rejections) == 3


def test_jsonl_io():
    problem = _countdown_problem()
    anchor = _valid_anchor()

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        f.write(problem.model_dump_json() + "\n")
        problems_path = f.name

    loaded = load_problems_jsonl(problems_path)
    assert len(loaded) == 1
    assert loaded[0].problem_id == "countdown_001"

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        anchors_path = f.name

    write_anchors_jsonl(anchors_path, [anchor])
    with open(anchors_path) as f:
        data = json.loads(f.readline())
    assert data["problem_id"] == "countdown_001"
    assert data["correct_anchor_answer"] == {"final_expression": "(30 - 25 + 3) * 4"}

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        rejections_path = f.name

    rejections = [{"attempt": 1, "problem_id": "countdown_001", "reason": "test"}]
    write_rejections_jsonl(rejections_path, rejections)
    with open(rejections_path) as f:
        data = json.loads(f.readline())
    assert data["reason"] == "test"
