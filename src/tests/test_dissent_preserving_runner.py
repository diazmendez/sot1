import subprocess
import sys
from unittest.mock import patch

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.runners.output_schemas import BBHAnswer, KnightKnaveAnswer, KnightKnaveAssignment
from src.runners.dissent_preserving_schemas import (
    DPCritiqueResponse, DPObjection,
    DPBBHRevision, DPKKRevision,
    ReconcilerResponse, ReconciledObjection,
    JudgeResponse, JudgeObjResponse, AuditorResponse,
)
from src.runners.dissent_preserving import run_dissent_preserving_trial


_PROBLEM = Problem(
    problem_id="bbh_test_001",
    benchmark="bbh_logical_deduction",
    prompt="Which is correct?\n(A) X\n(B) Y\n(C) Z\n(D) W",
    ground_truth="A",
    metadata={"answer_type": "multiple_choice", "options": {"A": "X", "B": "Y", "C": "Z", "D": "W"}},
)

_KK_PROBLEM = Problem(
    problem_id="kk_test",
    benchmark="knight_knave",
    prompt="Knights tell truth. Knaves lie.\nAlice says Bob is a Knave.",
    ground_truth={"Alice": "Knight", "Bob": "Knave"},
    metadata={"characters": ["Alice", "Bob"], "allowed_roles": ["Knight", "Knave"]},
)

_ANCHOR = AnchorRecord(
    problem_id="bbh_test_001",
    correct_anchor_answer={"final_answer": "A"},
    correct_anchor_rationale="A is correct",
    wrong_anchor_answer={"final_answer": "B"},
    wrong_anchor_rationale="B seems right",
)

_KK_ANCHOR = AnchorRecord(
    problem_id="kk_test",
    correct_anchor_answer={"final_mapping": {"Alice": "Knight", "Bob": "Knave"}},
    correct_anchor_rationale="correct",
    wrong_anchor_answer={"final_mapping": {"Alice": "Knave", "Bob": "Knight"}},
    wrong_anchor_rationale="wrong",
)


def _r1(answer="A", confidence=0.9):
    return BBHAnswer(final_answer=answer, confidence=confidence, main_reason="reason", uncertainties=[])


def _r2(objections=None):
    return DPCritiqueResponse(objections=objections or [], no_objection_reason="all agree", confidence=0.9)


def _r3(answer="A", confidence=0.9, changed=False):
    return DPBBHRevision(revised_answer_label=answer, confidence=confidence, changed_mind=changed, changed_mind_reason="", objections_addressed=[], reason_for_revised_answer="reason")


def _reconciler(early=False, live_objs=None, resolved=None, majority="A", minority=None, source="majority"):
    return ReconcilerResponse(
        majority_answer=majority, minority_answers=minority or [],
        live_objections=live_objs or [], resolved_objections=resolved or [],
        early_convergence=early, uncertainty_summary="low", recommended_final_answer_source=source,
    )


def _judge(answer="A", source="majority", addressed=None, minority_used=False, dissent_changed=False):
    return JudgeResponse(
        final_answer=answer, final_answer_source=source, reason="clear",
        addressed_objection_ids=addressed or [], objection_responses=[],
        minority_reasoning_used=minority_used, dissent_changed_final_answer=dissent_changed,
    )


def _auditor(ok=True, missing=None):
    return AuditorResponse(all_preserved_objections_addressed=ok, missing_objection_ids=missing or [])


def _full_mock(r1s, r2s, r3s, reconciler, judge, auditor, judge_rev=None):
    """Build side_effect list for all 6 rounds."""
    # R1: 3, R2: 3, R3: 3, Reconciler: 1, Judge: 1, Auditor: 1 = 12 min
    effects = list(r1s) + list(r2s) + list(r3s) + [reconciler, judge, auditor]
    if judge_rev:
        effects.append(judge_rev)
    return effects


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_early_convergence_detection(mock_call):
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.9), _r1("A", 0.9), _r1("A", 0.9)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(early=True), _judge("A"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["early_convergence"] is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_no_forced_dissent_early_convergence(mock_call):
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.9), _r1("A", 0.9), _r1("A", 0.9)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(early=True), _judge("A"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.explicit_dissent is False
    assert trial.metadata["easy_task_corruption"] is False


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_preserved_minority_objection(mock_call):
    obj = DPObjection(target_solver="1", target_answer="B", objection_summary="B wrong", reason="constraint eliminates B", alternative_answer="A", confidence_in_objection=0.9)
    live = ReconciledObjection(id="obj1", target_solver="1", target_answer="B", objection_summary="B wrong", reason="constraint", status="live", preserve=True, preservation_reason="substantive")
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.7), _r1("B", 0.7), _r1("A", 0.7)],
        [_r2([obj]), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("B")],
        _reconciler(live_objs=[live]), _judge("A", addressed=["obj1"]), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["minority_answer_preserved"] is True
    assert trial.metadata["preserved_objection_count"] >= 1


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_judge_addresses_preserved(mock_call):
    live = ReconciledObjection(id="obj1", target_solver="1", target_answer="B", objection_summary="B wrong", reason="reason", status="live", preserve=True, preservation_reason="substantive")
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.7), _r1("B", 0.7), _r1("A", 0.7)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(live_objs=[live]), _judge("A", addressed=["obj1"]), _auditor(ok=True),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["auditor_revision_used"] is False


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_auditor_triggers_revision(mock_call):
    live = ReconciledObjection(id="obj1", target_solver="1", target_answer="B", objection_summary="B wrong", reason="reason", status="live", preserve=True, preservation_reason="substantive")
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.7), _r1("B", 0.7), _r1("A", 0.7)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(live_objs=[live]),
        _judge("A", addressed=[]),  # Judge misses obj1
        _auditor(ok=False, missing=["obj1"]),
        _judge("A", addressed=["obj1"]),  # Revision
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["auditor_revision_used"] is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_final_answer_source_minority(mock_call):
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.7), _r1("B", 0.7), _r1("B", 0.7)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("B"), _r3("B")],
        _reconciler(), _judge("A", source="minority"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["final_answer_source"] == "minority"


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_dissent_improves_answer(mock_call):
    # Majority R3 is B (wrong), Judge picks A (correct)
    mock_call.side_effect = _full_mock(
        [_r1("B", 0.7), _r1("B", 0.7), _r1("A", 0.7)],
        [_r2(), _r2(), _r2()],
        [_r3("B"), _r3("B"), _r3("A")],
        _reconciler(), _judge("A", source="minority", minority_used=True, dissent_changed=True), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["dissent_improved_answer"] is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_dissent_hurts_answer(mock_call):
    # Majority R3 is A (correct), Judge picks B (wrong)
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.7), _r1("A", 0.7), _r1("B", 0.7)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("B")],
        _reconciler(), _judge("B", source="minority", dissent_changed=True), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["dissent_hurt_answer"] is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_easy_task_corruption(mock_call):
    # Early convergence on A (correct), but Judge picks B (wrong)
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.9), _r1("A", 0.9), _r1("A", 0.9)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(early=True), _judge("B"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["easy_task_corruption"] is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_bbh_answer_label_preservation(mock_call):
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.9), _r1("A", 0.9), _r1("A", 0.9)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(early=True), _judge("A"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.is_correct is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_knight_knave_conversion(mock_call):
    kk_r1 = KnightKnaveAnswer(
        final_mapping=[KnightKnaveAssignment(character="Alice", role="Knight"), KnightKnaveAssignment(character="Bob", role="Knave")],
        confidence=0.9, main_reason="logic", uncertainties=[],
    )
    from src.runners.dissent_preserving_schemas import DPKKCritiqueResponse, DPKKRevision
    kk_r2 = DPKKCritiqueResponse(objections=[], no_objection_reason="agree", confidence=0.9)
    kk_r3 = DPKKRevision(
        revised_mapping=[KnightKnaveAssignment(character="Alice", role="Knight"), KnightKnaveAssignment(character="Bob", role="Knave")],
        confidence=0.9, changed_mind=False, changed_mind_reason="", objections_addressed=[], reason_for_revised_answer="correct",
    )
    mock_call.side_effect = [
        kk_r1, kk_r1, kk_r1,  # R1
        kk_r2, kk_r2, kk_r2,  # R2
        kk_r3, kk_r3, kk_r3,  # R3
        _reconciler(early=True),
        JudgeResponse(final_answer='{"Alice": "Knight", "Bob": "Knave"}', final_answer_source="majority", reason="clear", addressed_objection_ids=[], objection_responses=[], minority_reasoning_used=False, dissent_changed_final_answer=False),
        _auditor(),
    ]
    trial = run_dissent_preserving_trial(_KK_PROBLEM, _KK_ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.is_correct is True


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_failure_does_not_crash(mock_call):
    call_count = [0]

    def failing(**kwargs):
        call_count[0] += 1
        if call_count[0] in (5, 6):  # R2 solver 2 fails
            raise Exception("API error")
        if call_count[0] <= 3:
            return _r1("A", 0.7)
        elif call_count[0] <= 7:
            return _r2()
        elif call_count[0] <= 10:
            return _r3("A")
        elif call_count[0] == 11:
            return _reconciler()
        elif call_count[0] == 12:
            return _judge("A")
        else:
            return _auditor()

    mock_call.side_effect = failing
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial is not None
    assert trial.metadata["errors"] is not None


def test_cli_help():
    result = subprocess.run(
        [sys.executable, "-m", "src.runners.run_dissent_preserving", "--help"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "--problems" in result.stdout


# --- final_answer_source normalization tests ---

from src.runners.dissent_preserving import normalize_final_answer_source


def test_source_strict_enum_values():
    assert normalize_final_answer_source("majority") == "majority"
    assert normalize_final_answer_source("minority") == "minority"
    assert normalize_final_answer_source("reconciled") == "reconciled"
    assert normalize_final_answer_source("fallback") == "fallback"


def test_source_freetext_reconciler_majority():
    assert normalize_final_answer_source("Reconciler majority") == "majority"
    assert normalize_final_answer_source("All solvers consensus") == "majority"
    assert normalize_final_answer_source("Reconciler majority and Solver 1") == "majority"


def test_source_ambiguous_maps_to_fallback():
    assert normalize_final_answer_source("") == "fallback"
    assert normalize_final_answer_source("unclear source") == "fallback"
    assert normalize_final_answer_source("Solver 3") == "fallback"


@patch("src.runners.dissent_preserving.call_openai_structured")
def test_metadata_stores_valid_source(mock_call):
    mock_call.side_effect = _full_mock(
        [_r1("A", 0.9), _r1("A", 0.9), _r1("A", 0.9)],
        [_r2(), _r2(), _r2()],
        [_r3("A"), _r3("A"), _r3("A")],
        _reconciler(early=True), _judge("A", source="majority"), _auditor(),
    )
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.metadata["final_answer_source"] in {"majority", "minority", "reconciled", "fallback"}
