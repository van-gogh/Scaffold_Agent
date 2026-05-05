"""Step — the smallest unit of execution in a workflow."""
from typing import Any

from pydantic import BaseModel, Field


class Step(BaseModel):
    """A single step: goal, prompt, tools, verifier, retry config."""
    id: str
    name: str
    goal: str
    prompt_template: str | None = Field(default=None)
    input_keys: list[str] = Field(default_factory=list)
    output_schema: str | None = Field(default=None)
    allowed_tools: list[str] = Field(default_factory=list)
    verifier: str | None = Field(default=None)
    max_retries: int = Field(default=1)
    on_failure: dict[str, Any] = Field(default_factory=dict)
