"""Tests for Step and Workflow."""
import pytest
from small_agent.core.step import Step
from small_agent.core.workflow import Workflow


class TestStep:
    def test_minimal(self):
        s = Step(id="s1", name="test", goal="do it")
        assert s.max_retries == 1
        assert s.allowed_tools == []

    def test_full(self):
        s = Step(id="s2", name="parse", goal="parse", prompt_template="t.md",
                 input_keys=["a"], output_schema="Out", allowed_tools=["read"],
                 verifier="schema", max_retries=2, on_failure={"action": "retry"})
        assert s.verifier == "schema"
        assert s.max_retries == 2


class TestWorkflow:
    def test_creation(self):
        wf = Workflow(id="wf1", task_type="debug",
                      steps=[Step(id="s1", name="s", goal="g")])
        assert len(wf.steps) == 1
