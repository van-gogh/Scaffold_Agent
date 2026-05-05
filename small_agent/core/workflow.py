"""Workflow model + YAML loader."""
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from small_agent.core.step import Step


class Workflow(BaseModel):
    """Ordered list of steps for a task type. Defined in YAML, loaded at runtime."""
    id: str
    task_type: str
    description: str | None = Field(default=None)
    steps: list[Step]

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Workflow":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(raw)

    @classmethod
    def from_yaml_string(cls, content: str) -> "Workflow":
        return cls.model_validate(yaml.safe_load(content))
