"""TaskState — external memory for long-running tasks."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from small_agent.core.artifact import Artifact
from small_agent.core.tool import ToolCall, ToolResult
from small_agent.core.verifier import VerificationResult


class Evidence(BaseModel):
    id: str
    source_type: Literal["file", "shell", "search", "test", "user", "model"]
    source: str
    content: str
    relevance: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Hypothesis(BaseModel):
    title: str
    content: dict[str, Any] = Field(default_factory=dict)


class FailureRecord(BaseModel):
    step_id: str
    attempt: int
    reason: str
    retryable: bool = Field(default=True)
    metadata: dict[str, Any] = Field(default_factory=dict)


class StepRun(BaseModel):
    step_id: str
    attempt: int
    input_context: dict[str, Any] = Field(default_factory=dict)
    model_output: dict[str, Any] | None = Field(default=None)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: list[ToolResult] = Field(default_factory=list)
    verification: VerificationResult | None = Field(default=None)
    started_at: datetime
    ended_at: datetime | None = Field(default=None)


class TaskState(BaseModel):
    task_id: str
    status: Literal["created", "running", "failed", "completed"]
    current_step_id: str | None = Field(default=None)
    step_runs: list[StepRun] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    failures: list[FailureRecord] = Field(default_factory=list)
    summary: str = Field(default="")
    metadata: dict[str, Any] = Field(default_factory=dict)
