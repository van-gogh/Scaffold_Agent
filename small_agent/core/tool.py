"""Tool protocol and supporting models."""
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class ToolContext(BaseModel):
    task: Any  # Task (lazy ref)
    state: Any  # TaskState (lazy ref)
    working_dir: Path | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)
    model_config = {"arbitrary_types_allowed": True}


class ToolCall(BaseModel):
    tool_name: str
    args: dict[str, Any]


class ToolResult(BaseModel):
    ok: bool
    data: dict[str, Any] | None = Field(default=None)
    error: str | None = Field(default=None)
    artifacts: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Tool:
    """Protocol for tools. Never raise exceptions — return ToolResult."""
    name: str = ""
    description: str = ""
    input_schema: type[BaseModel] = BaseModel
    output_schema: type[BaseModel] | None = None

    def build_input(self, task_inputs: dict[str, Any], model_output: Any) -> BaseModel | None:
        """Build tool input from task inputs and/or model output. Override for custom logic."""
        try:
            return self.input_schema.model_validate(task_inputs)
        except (ValueError, TypeError):
            return None

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        raise NotImplementedError
