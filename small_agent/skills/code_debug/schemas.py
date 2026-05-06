"""Code Debug Skill — Pydantic output schemas for each workflow step."""
from typing import Literal

from pydantic import BaseModel, Field


class ParsedError(BaseModel):
    error_type: str
    error_message: str
    stack_trace: list[str] = Field(default_factory=list)
    suspect_files: list[str] = Field(default_factory=list)
    suspect_symbols: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class RepoMap(BaseModel):
    root: str
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    important_files: list[str] = Field(default_factory=list)
    source_files: list[str] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    config_files: list[str] = Field(default_factory=list)
    notes: str = ""


class RetrievedContext(BaseModel):
    evidence_ids: list[str] = Field(default_factory=list)
    relevant_files: list[str] = Field(default_factory=list)
    summary: str = ""
    missing_context: list[str] = Field(default_factory=list)


class DebugHypothesis(BaseModel):
    title: str
    explanation: str
    evidence_ids: list[str] = Field(default_factory=list)
    suspect_files: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    next_actions: list[str] = Field(default_factory=list)


class DebugHypotheses(BaseModel):
    hypotheses: list[DebugHypothesis] = Field(default_factory=list)


class HypothesisInspection(BaseModel):
    hypothesis_title: str
    enough_evidence: bool
    required_files: list[str] = Field(default_factory=list)
    patch_strategy: str = ""
    risk_level: Literal["low", "medium", "high"]
    reason: str = ""


class PatchProposal(BaseModel):
    summary: str
    rationale: str
    files_changed: list[str] = Field(default_factory=list)
    unified_diff: str
    risk_level: Literal["low", "medium", "high"]
    verification_command: str


class FinalDebugReport(BaseModel):
    root_cause: str
    changed_files: list[str] = Field(default_factory=list)
    patch_summary: str = ""
    verification_command: str = ""
    verification_passed: bool
    verification_output_summary: str = ""
    remaining_risks: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
