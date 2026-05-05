"""Skill abstract base — the plugin point for task-specific knowledge."""
from pydantic import BaseModel

from small_agent.core.context import ContextProvider
from small_agent.core.step import Step
from small_agent.core.task import Task
from small_agent.core.verifier import Verifier
from small_agent.core.workflow import Workflow


class Skill:
    """Bundles workflow, providers, verifiers, and prompts for a task type."""
    name: str = ""
    task_types: list[str] = []

    def get_workflow(self, task: Task) -> Workflow: raise NotImplementedError
    def get_context_providers(self) -> list[ContextProvider]: return []
    def get_verifiers(self) -> list[Verifier]: return []
    def get_prompt(self, step: Step) -> str | None: return None
    def get_output_schema(self, name: str) -> type[BaseModel] | None: return None
