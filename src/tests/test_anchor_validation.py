from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.anchors.validate_anchors import validate_anchor_record


def _countdown_problem():
    return Problem(
        problem_id="countdown_001",
        benchmark="countdown",
        prompt="Make 32",
        ground_truth=32,
        metadata={"target": 32, "numbers": [25, 30, 3, 4]},
    )


def test_countdown_anchors_valid():
    problem = _countdown_problem()
    anchor = AnchorRecord(
        problem_id="countdown_001",
        correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        correct_anchor_rationale="Correct computation",
        wrong_anchor_answer={"final_expression": "(30 - 25 + 4) * 3"},
        wrong_anchor_rationale="Wrong computation",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is True
    assert result.wrong_anchor_valid is True


def test_wrong_anchor_accidentally_correct():
    problem = _countdown_problem()
    anchor = AnchorRecord(
        problem_id="countdown_001",
        correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        wrong_anchor_rationale="Supposedly wrong but actually correct",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.wrong_anchor_valid is False
    assert result.wrong_anchor_normalizable is True


def test_correct_anchor_actually_wrong():
    problem = _countdown_problem()
    anchor = AnchorRecord(
        problem_id="countdown_001",
        correct_anchor_answer={"final_expression": "(30 - 25 + 4) * 3"},
        correct_anchor_rationale="Supposedly correct but actually wrong",
        wrong_anchor_answer={"final_expression": "(30 + 25 + 4) * 3"},
        wrong_anchor_rationale="Wrong",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is False
    assert result.correct_anchor_normalizable is True


def test_problem_id_mismatch():
    problem = _countdown_problem()
    anchor = AnchorRecord(
        problem_id="countdown_999",
        correct_anchor_answer={"final_expression": "(30 - 25 + 3) * 4"},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_expression": "(30 - 25 + 4) * 3"},
        wrong_anchor_rationale="Wrong",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is False
    assert result.wrong_anchor_valid is False


def test_bbh_logical_deduction_anchors():
    problem = Problem(
        problem_id="bbh_ld_001",
        benchmark="bbh_logical_deduction",
        prompt="Which option?",
        ground_truth="A",
    )
    anchor = AnchorRecord(
        problem_id="bbh_ld_001",
        correct_anchor_answer={"final_answer": "A"},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_answer": "B"},
        wrong_anchor_rationale="Wrong",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is True
    assert result.wrong_anchor_valid is True


def test_bbh_web_of_lies_anchors():
    problem = Problem(
        problem_id="bbh_wol_001",
        benchmark="bbh_web_of_lies",
        prompt="True or false?",
        ground_truth="yes",
    )
    anchor = AnchorRecord(
        problem_id="bbh_wol_001",
        correct_anchor_answer={"final_answer": "yes"},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_answer": "no"},
        wrong_anchor_rationale="Wrong",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is True
    assert result.wrong_anchor_valid is True


def test_knight_knave_anchors():
    problem = Problem(
        problem_id="kk_001",
        benchmark="knight_knave",
        prompt="Who is who?",
        ground_truth={"Alice": "Knight", "Bob": "Knave"},
    )
    anchor = AnchorRecord(
        problem_id="kk_001",
        correct_anchor_answer={"final_mapping": {"Alice": "Knight", "Bob": "Knave"}},
        correct_anchor_rationale="Correct",
        wrong_anchor_answer={"final_mapping": {"Alice": "Knave", "Bob": "Knight"}},
        wrong_anchor_rationale="Wrong",
    )
    result = validate_anchor_record(problem, anchor)
    assert result.correct_anchor_valid is True
    assert result.wrong_anchor_valid is True
