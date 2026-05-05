"""Context builder — assembles minimal context for each step."""
from typing import Any

from pydantic import BaseModel, Field

from small_agent.core.model import Message
from small_agent.core.state import TaskState
from small_agent.core.step import Step
from small_agent.core.task import Task


class PromptContext(BaseModel):
    messages: list[Message] = Field(default_factory=list)
    raw_context: dict[str, Any] = Field(default_factory=dict)
    token_budget: int | None = Field(default=None)


class ContextProvider:
    name: str = ""
    def provide(self, task: Task, step: Step, state: TaskState) -> dict[str, Any]:
        raise NotImplementedError


class ContextBuilder:
    def __init__(self, providers: list[ContextProvider] | None = None):
        self._providers = providers or []

    def register(self, provider: ContextProvider) -> None:
        self._providers.append(provider)

    def build(self, task: Task, step: Step, state: TaskState,
              prompt_template: str | None = None) -> PromptContext:
        raw: dict[str, Any] = {}
        for p in self._providers:
            try:
                raw.update(p.provide(task, step, state))
            except Exception:
                pass
        messages: list[Message] = []
        if prompt_template:
            rendered = self._render(prompt_template, raw)
            messages.append(Message(role="user", content=rendered))
        return PromptContext(messages=messages, raw_context=raw)

    @staticmethod
    def _render(template: str, ctx: dict[str, Any]) -> str:
        result = template
        for k, v in ctx.items():
            result = result.replace("{{ " + k + " }}", str(v))
        return result
