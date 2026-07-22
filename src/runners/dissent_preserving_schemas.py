"""Schemas for the Dissent-Preserving Runner (Spec 007).

Uses benchmark-specific concrete types to satisfy OpenAI structured output requirements.
"""
from pydantic import BaseModel

from src.schemas.problem import Problem
from src.runners.output_schemas import KnightKnaveAssignment


# --- Round 2: Cross-critique schemas ---

class DPObjection(BaseModel):
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str
    alternative_answer: str
    confidence_in_objection: float


class DPCritiqueResponse(BaseModel):
    objections: list[DPObjection]
    no_objection_reason: str
    confidence: float


class DPKKObjection(BaseModel):
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str
    alternative_answer: str
    confidence_in_objection: float


class DPKKCritiqueResponse(BaseModel):
    objections: list[DPKKObjection]
    no_objection_reason: str
    confidence: float


# --- Round 3: Revision schemas ---

class DPCountdownRevision(BaseModel):
    revised_expression: str
    confidence: float
    changed_mind: bool
    changed_mind_reason: str
    objections_addressed: list[str]
    reason_for_revised_answer: str


class DPBBHRevision(BaseModel):
    revised_answer_label: str
    confidence: float
    changed_mind: bool
    changed_mind_reason: str
    objections_addressed: list[str]
    reason_for_revised_answer: str


class DPKKRevision(BaseModel):
    revised_mapping: list[KnightKnaveAssignment]
    confidence: float
    changed_mind: bool
    changed_mind_reason: str
    objections_addressed: list[str]
    reason_for_revised_answer: str


# --- Round 4: Reconciler ---

class ReconciledObjection(BaseModel):
    id: str
    target_solver: str
    target_answer: str
    objection_summary: str
    reason: str
    status: str
    preserve: bool
    preservation_reason: str


class ReconcilerResponse(BaseModel):
    majority_answer: str
    minority_answers: list[str]
    live_objections: list[ReconciledObjection]
    resolved_objections: list[ReconciledObjection]
    early_convergence: bool
    uncertainty_summary: str
    recommended_final_answer_source: str


from typing import Literal


# --- Round 5: Judge ---

class JudgeObjResponse(BaseModel):
    objection_id: str
    response: str


class JudgeResponse(BaseModel):
    final_answer: str
    final_answer_source: Literal["majority", "minority", "reconciled", "fallback"]
    reason: str
    addressed_objection_ids: list[str]
    objection_responses: list[JudgeObjResponse]
    minority_reasoning_used: bool
    dissent_changed_final_answer: bool


# --- Round 6: Auditor ---

class AuditorResponse(BaseModel):
    all_preserved_objections_addressed: bool
    missing_objection_ids: list[str]


# --- Schema dispatch ---

def get_critique_schema(problem: Problem) -> type[BaseModel]:
    if problem.benchmark == "knight_knave":
        return DPKKCritiqueResponse
    return DPCritiqueResponse


def get_revision_schema(problem: Problem) -> type[BaseModel]:
    if problem.benchmark == "countdown":
        return DPCountdownRevision
    elif problem.benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        return DPBBHRevision
    elif problem.benchmark == "knight_knave":
        return DPKKRevision
    raise ValueError(f"Unsupported: {problem.benchmark}")
