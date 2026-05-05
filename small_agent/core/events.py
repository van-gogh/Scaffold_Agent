"""Event model and EventStore protocol."""
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class Event(BaseModel):
    id: str
    task_id: str
    type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


class EventStore:
    def write(self, event: Event) -> None:
        raise NotImplementedError
