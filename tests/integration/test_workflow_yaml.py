"""Integration tests for Workflow YAML loading."""
import pytest
from small_agent.core.workflow import Workflow

VALID = """
id: test_v1
task_type: test
steps:
  - id: s1
    name: first
    goal: do first
    allowed_tools: [run_shell]
    verifier: tool_result
    max_retries: 1
  - id: s2
    name: second
    goal: do second
    output_schema: Out
    verifier: schema
    max_retries: 2
"""


class TestWorkflowYAML:
    def test_load_from_string(self):
        wf = Workflow.from_yaml_string(VALID)
        assert wf.id == "test_v1"
        assert len(wf.steps) == 2

    def test_loaded_fields(self):
        wf = Workflow.from_yaml_string(VALID)
        assert wf.steps[0].allowed_tools == ["run_shell"]
        assert wf.steps[0].verifier == "tool_result"
        assert wf.steps[1].max_retries == 2
