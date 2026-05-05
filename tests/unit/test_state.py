"""Tests for TaskState and related models."""
from datetime import UTC, datetime

from small_agent.core.state import Evidence, FailureRecord, StepRun, TaskState


class TestEvidence:
    def test_creation(self):
        ev = Evidence(id="e1", source_type="file", source="main.py", content="code", relevance=0.9)
        assert ev.source_type == "file"
        assert ev.relevance == 0.9


class TestStepRun:
    def test_creation(self):
        sr = StepRun(step_id="s1", attempt=1, started_at=datetime(2026,5,5,12,0,tzinfo=UTC))
        assert sr.step_id == "s1"
        assert sr.tool_results == []


class TestFailureRecord:
    def test_retryable_default(self):
        fr = FailureRecord(step_id="s1", attempt=1, reason="fail")
        assert fr.retryable is True


class TestTaskState:
    def test_initial(self):
        state = TaskState(task_id="t1", status="created")
        assert state.step_runs == []
        assert state.evidence == []

    def test_with_evidence(self):
        state = TaskState(task_id="t1", status="running", evidence=[
            Evidence(
                id="e1", source_type="shell", source="stderr",
                content="TypeError", relevance=1.0,
            )
        ])
        assert len(state.evidence) == 1
