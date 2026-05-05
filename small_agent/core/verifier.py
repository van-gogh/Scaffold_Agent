"""Verifier protocol and VerificationResult."""
from typing import Any

from pydantic import BaseModel, Field


class VerificationResult(BaseModel):
    passed: bool
    score: float = Field(default=1.0, ge=0.0, le=1.0)
    reason: str = Field(default="")
    retryable: bool = Field(default=True)
    feedback: str | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Verifier:
    name: str = ""
    def verify(
        self, task, step, state, model_output, tool_results, output_schema=None
    ) -> VerificationResult:
        raise NotImplementedError
