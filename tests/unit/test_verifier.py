"""Tests for verifiers."""
from datetime import datetime

from pydantic import BaseModel

from small_agent.core.state import TaskState
from small_agent.core.step import Step
from small_agent.core.task import Task
from small_agent.core.tool import ToolResult
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier


class TestSchemaVerifier:
    def test_passes_valid(self):
        class S(BaseModel):
            name: str
        r = SchemaVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            {"name": "ok"}, [], S)
        assert r.passed

    def test_fails_invalid(self):
        class S(BaseModel):
            name: str
        r = SchemaVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            {"wrong": True}, [], S)
        assert not r.passed and r.retryable


class TestToolResultVerifier:
    def test_passes_all_ok(self):
        r = ToolResultVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            None, [ToolResult(ok=True), ToolResult(ok=True)])
        assert r.passed

    def test_fails_any_bad(self):
        r = ToolResultVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            None, [ToolResult(ok=True), ToolResult(ok=False, error="fail")])
        assert not r.passed
