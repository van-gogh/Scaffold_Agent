"""Event model and EventStore protocol."""
from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class Event(BaseModel):
    id: str
    task_id: str
    type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = Field(default_factory=dict)


class EventStore:
    def write(self, event: Event) -> None:
        raise NotImplementedError
