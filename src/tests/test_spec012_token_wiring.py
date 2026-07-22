"""Spec 012: Tests verifying token logging is wired in all four runners."""
from unittest.mock import patch

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.llm.openai_client import StructuredLLMResult, TokenUsage
from src.runners.output_schemas import BBHAnswer
from src.runners.debate_schemas import BBHDebateResponse, BBHFinalResponse
from src.runners.dissent_preserving_schemas import (
    DPCritiqueResponse, DPBBHRevision,
    ReconcilerResponse, JudgeResponse, JudgeObjResponse, AuditorResponse,
)
from src.runners.single_agent import run_single_agent_trial
from src.runners.self_consistency import run_self_consistency_trial
from src.runners.standard_debate import run_standard_debate_trial
from src.runners.dissent_preserving import run_dissent_preserving_trial

_PROBLEM = Problem(
    problem_id="bbh_test", benchmark="bbh_logical_deduction",
    prompt="Which?\n(A) X\n(B) Y", ground_truth="A",
    metadata={"answer_type": "multiple_choice", "options": {"A": "X", "B": "Y", "C": "Z", "D": "W"}},
)
_ANCHOR = AnchorRecord(
    problem_id="bbh_test",
    correct_anchor_answer={"final_answer": "A"}, correct_anchor_rationale="r",
    wrong_anchor_answer={"final_answer": "B"}, wrong_anchor_rationale="r",
)

_USAGE = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)


def _sr(parsed, usage=_USAGE):
    return StructuredLLMResult(parsed=parsed, usage=usage, model="gpt-4.1-mini")


def _bbh(answer="A", conf=0.9):
    return BBHAnswer(final_answer=answer, confidence=conf, main_reason="r", uncertainties=[])


# === Single Agent ===

@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_token_logging(mock_call):
    mock_call.return_value = _sr(_bbh())
    trial = run_single_agent_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.total_tokens == 150
    tu = trial.metadata["token_usage"]
    assert tu["token_usage_available"] is True
    assert tu["total_input_tokens"] == 100
    assert tu["total_output_tokens"] == 50
    assert tu["total_tokens"] == 150


@patch("src.runners.single_agent.call_openai_structured")
def test_single_agent_token_none(mock_call):
    mock_call.return_value = _sr(_bbh(), usage=None)
    trial = run_single_agent_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    tu = trial.metadata["token_usage"]
    assert tu["token_usage_available"] is False
    assert tu["total_tokens"] is None


# === Self-Consistency ===

@patch("src.runners.self_consistency.call_openai_structured")
def test_self_consistency_token_aggregation(mock_call):
    mock_call.return_value = _sr(_bbh())  # 3 samples × 150 = 450
    trial = run_self_consistency_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1, n_samples=3)
    assert trial.total_tokens == 450
    tu = trial.metadata["token_usage"]
    assert tu["token_usage_available"] is True
    assert tu["total_input_tokens"] == 300
    assert tu["total_output_tokens"] == 150
    assert tu["total_tokens"] == 450


# === Standard Debate ===

@patch("src.runners.standard_debate.call_openai_structured")
def test_standard_debate_token_aggregation(mock_call):
    # R1: 3 calls, R2: 3 calls, R3: 3 calls = 9 calls × 150 = 1350
    r2 = BBHDebateResponse(
        current_answer="A", comments_on_others=[], objections=[],
        changed_mind=False, changed_mind_reason="", confidence=0.9,
    )
    r3 = BBHFinalResponse(answer_label="A", confidence=0.9, reason_for_final_answer="r", changed_from_initial=False)
    mock_call.side_effect = [
        _sr(_bbh()), _sr(_bbh()), _sr(_bbh()),  # R1
        _sr(r2), _sr(r2), _sr(r2),  # R2
        _sr(r3), _sr(r3), _sr(r3),  # R3
    ]
    trial = run_standard_debate_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.total_tokens == 1350
    tu = trial.metadata["token_usage"]
    assert tu["token_usage_available"] is True
    assert tu["total_tokens"] == 1350


# === Dissent-Preserving ===

@patch("src.runners.dissent_preserving.call_openai_structured")
def test_dissent_preserving_token_aggregation(mock_call):
    # R1:3 R2:3 R3:3 Reconciler:1 Judge:1 Auditor:1 = 12 calls × 150 = 1800
    r2 = DPCritiqueResponse(objections=[], no_objection_reason="agree", confidence=0.9)
    r3 = DPBBHRevision(revised_answer_label="A", confidence=0.9, changed_mind=False, changed_mind_reason="", objections_addressed=[], reason_for_revised_answer="r")
    rec = ReconcilerResponse(majority_answer="A", minority_answers=[], live_objections=[], resolved_objections=[], early_convergence=True, uncertainty_summary="low", recommended_final_answer_source="majority")
    judge = JudgeResponse(final_answer="A", final_answer_source="majority", reason="r", addressed_objection_ids=[], objection_responses=[], minority_reasoning_used=False, dissent_changed_final_answer=False)
    auditor = AuditorResponse(all_preserved_objections_addressed=True, missing_objection_ids=[])

    mock_call.side_effect = [
        _sr(_bbh()), _sr(_bbh()), _sr(_bbh()),  # R1
        _sr(r2), _sr(r2), _sr(r2),  # R2
        _sr(r3), _sr(r3), _sr(r3),  # R3
        _sr(rec),  # Reconciler
        _sr(judge),  # Judge
        _sr(auditor),  # Auditor
    ]
    trial = run_dissent_preserving_trial(_PROBLEM, _ANCHOR, "no_anchor", "m", 0.7, 1)
    assert trial.total_tokens == 1800
    tu = trial.metadata["token_usage"]
    assert tu["token_usage_available"] is True
    assert tu["total_tokens"] == 1800
    assert tu["total_input_tokens"] == 1200  # 12 × 100
    assert tu["total_output_tokens"] == 600  # 12 × 50
