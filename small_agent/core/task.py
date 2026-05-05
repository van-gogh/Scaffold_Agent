"""Task model — the generic unit of work."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Task(BaseModel):
    """A generic task object. Describes *what* the user wants, not *how* to do it."""
    id: str
    type: str
    user_goal: str
    inputs: dict[str, Any]
    constraints: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
