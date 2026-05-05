"""Artifact — a named output produced during task execution."""
from typing import Any, Literal

from pydantic import BaseModel, Field


class Artifact(BaseModel):
    id: str
    type: Literal["patch", "diff", "log", "report", "summary", "file"]
    path: str | None = Field(default=None)
    content: str | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)
