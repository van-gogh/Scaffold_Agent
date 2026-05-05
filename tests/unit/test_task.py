"""Tests for Task model."""
from datetime import datetime

import pytest
from pydantic import ValidationError

from small_agent.core.task import Task


class TestTask:
    def test_task_creation_minimal(self):
        task = Task(
            id="t1", type="test", user_goal="g", inputs={}, created_at=datetime(2026, 5, 5, 12, 0)
        )
        assert task.id == "t1"
        assert task.constraints == []
        assert task.success_criteria == []

    def test_task_requires_id(self):
        with pytest.raises(ValidationError):
            Task(type="test", user_goal="g", inputs={}, created_at=datetime.now())

    def test_task_serialization(self):
        task = Task(
            id="t3", type="debug", user_goal="fix", inputs={"x": 1},
            created_at=datetime(2026, 5, 5, 12, 0),
        )
        data = task.model_dump(mode="json")
        assert data["id"] == "t3"
        assert isinstance(data["created_at"], str)
