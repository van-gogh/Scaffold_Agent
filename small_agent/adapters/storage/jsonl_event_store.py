"""JSONL event store — appends one JSON line per event."""
import json
from datetime import datetime
from pathlib import Path

from small_agent.core.events import Event, EventStore


class JSONLEventStore(EventStore):
    def __init__(self, trace_dir: str | Path):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)

    def write(self, event: Event) -> None:
        fp = self.trace_dir / f"{event.task_id}.jsonl"
        payload = event.model_dump()
        if isinstance(payload.get("timestamp"), datetime):
            payload["timestamp"] = payload["timestamp"].isoformat()
        with open(fp, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
