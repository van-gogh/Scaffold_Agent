"""Registries for tools, verifiers, skills, and models."""
from small_agent.core.model import ModelClient
from small_agent.core.skill import Skill
from small_agent.core.tool import Tool
from small_agent.core.verifier import Verifier


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list_all(self) -> list[Tool]:
        return list(self._tools.values())


class VerifierRegistry:
    def __init__(self):
        self._verifiers: dict[str, Verifier] = {}

    def register(self, v: Verifier) -> None:
        self._verifiers[v.name] = v

    def get(self, name: str) -> Verifier | None:
        return self._verifiers.get(name)

    def list_all(self) -> list[Verifier]:
        return list(self._verifiers.values())


class SkillRegistry:
    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        for tt in skill.task_types:
            self._skills[tt] = skill

    def resolve(self, task_type: str) -> Skill | None:
        return self._skills.get(task_type)

    def list_all(self) -> list[Skill]:
        return list(self._skills.values())


class ModelRegistry:
    def __init__(self):
        self._models: dict[str, ModelClient] = {}

    def register(self, m: ModelClient) -> None:
        self._models[m.name] = m

    def get(self, name: str) -> ModelClient | None:
        return self._models.get(name)

    def list_all(self) -> list[ModelClient]:
        return list(self._models.values())
