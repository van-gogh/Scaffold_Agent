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


class SchemaVerifier(Verifier):
    """Validates model output against a Pydantic schema."""
    name = "schema"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if output_schema is None:
            return VerificationResult(passed=True)
        if model_output is None:
            return VerificationResult(passed=False, score=0.0,
                reason="Schema validation failed: model output is None", retryable=True)
        try:
            output_schema.model_validate(model_output)
            return VerificationResult(passed=True)
        except Exception as e:
            return VerificationResult(passed=False, score=0.0,
                reason=f"Schema validation failed: {e}", retryable=True, feedback=str(e))


class ToolResultVerifier(Verifier):
    """Verifies all tool invocations returned ok=True."""
    name = "tool_result"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if not tool_results:
            return VerificationResult(passed=True)
        failed = [tr for tr in tool_results if not tr.ok]
        if failed:
            reasons = "; ".join(tr.error or f"tool_{i}" for i, tr in enumerate(failed))
            return VerificationResult(passed=False, score=0.0,
                reason=f"Tool failures: {reasons}", retryable=True)
        return VerificationResult(passed=True)
