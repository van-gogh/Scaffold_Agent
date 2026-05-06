"""CodeDebugSkill — the first MVP skill pack."""
from pathlib import Path

from small_agent.core.context import ContextProvider
from small_agent.core.skill import Skill
from small_agent.core.step import Step
from small_agent.core.task import Task
from small_agent.core.verifier import Verifier
from small_agent.core.workflow import Workflow
from small_agent.skills.code_debug.schemas import (
    DebugHypotheses,
    FinalDebugReport,
    HypothesisInspection,
    ParsedError,
    PatchProposal,
    RepoMap,
    RetrievedContext,
)
from small_agent.skills.code_debug.verifiers import (
    CommandSuccessVerifier,
    PatchAppliesVerifier,
)

_SCHEMA_MAP = {
    "ParsedError": ParsedError,
    "RepoMap": RepoMap,
    "RetrievedContext": RetrievedContext,
    "DebugHypotheses": DebugHypotheses,
    "HypothesisInspection": HypothesisInspection,
    "PatchProposal": PatchProposal,
    "FinalDebugReport": FinalDebugReport,
}


class CodeDebugSkill(Skill):
    """Handles `code_debug` tasks: collect error, parse, map repo, retrieve,
    hypothesize, inspect, patch, verify, report."""

    name = "code_debug"
    task_types = ["code_debug"]

    def __init__(self):
        self._workflow_path = Path(__file__).parent / "workflow.yaml"
        self._prompts_dir = Path(__file__).parent / "prompts"

    def get_workflow(self, task: Task) -> Workflow:
        return Workflow.from_yaml(self._workflow_path)

    def get_context_providers(self) -> list[ContextProvider]:
        return []

    def get_verifiers(self) -> list[Verifier]:
        return [PatchAppliesVerifier(), CommandSuccessVerifier()]

    def get_prompt(self, step: Step) -> str | None:
        if step.prompt_template:
            prompt_path = self._prompts_dir / step.prompt_template
            if prompt_path.exists():
                return prompt_path.read_text(encoding="utf-8")
        return None

    def get_output_schema(self, name: str):
        return _SCHEMA_MAP.get(name)
