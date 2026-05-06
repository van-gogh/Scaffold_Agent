"""Tests for AgentRuntime with DummyModelClient."""
import json
from datetime import datetime

from pydantic import BaseModel

from small_agent.core.task import Task
from small_agent.core.step import Step
from small_agent.core.workflow import Workflow
from small_agent.core.state import TaskState
from small_agent.core.tool import Tool, ToolContext, ToolResult
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier
from small_agent.core.skill import Skill
from small_agent.core.registry import ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry
from small_agent.core.events import EventStore, Event
from small_agent.core.recovery import SimpleRecoveryPolicy
from small_agent.adapters.models.dummy import DummyModelClient
from small_agent.core.runtime import AgentRuntime, TaskResult


class _FakeEventStore(EventStore):
    def __init__(self):
        self.events: list[Event] = []

    def write(self, e):
        self.events.append(e)


class _EchoTool(Tool):
    name = "echo"

    def run(self, input, ctx):
        return ToolResult(ok=True, data={"echo": str(input.model_dump())})


class _TestOut(BaseModel):
    message: str


class _SimpleSkill(Skill):
    name = "test"
    task_types = ["test"]

    def get_workflow(self, task):
        return Workflow(
            id="wf",
            task_type="test",
            steps=[
                Step(
                    id="s1",
                    name="say",
                    goal="say hello",
                    output_schema="TestOut",
                    verifier="schema",
                    max_retries=1,
                ),
            ],
        )

    def get_output_schema(self, name):
        return _TestOut

    def get_prompt(self, step):
        return "Say: {{ goal }}"


class TestAgentRuntime:
    def test_runs_single_step_to_completion(self):
        tools = ToolRegistry()
        tools.register(_EchoTool())
        verifiers = VerifierRegistry()
        verifiers.register(SchemaVerifier())
        verifiers.register(ToolResultVerifier())
        skills = SkillRegistry()
        skills.register(_SimpleSkill())
        models = ModelRegistry()
        models.register(DummyModelClient())
        events = _FakeEventStore()

        runtime = AgentRuntime(tools, verifiers, skills, models, events, SimpleRecoveryPolicy())
        task = Task(id="t1", type="test", user_goal="hello", inputs={}, created_at=datetime(2026, 5, 5, 12, 0))

        result = runtime.run(task)
        assert result.status == "completed"
        assert len(result.state.step_runs) == 1
        assert result.state.step_runs[0].verification.passed
        assert len(events.events) > 0
        assert any(e.type == "task.completed" for e in events.events)
