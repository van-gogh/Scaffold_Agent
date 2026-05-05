"""Model client interface."""
from typing import Any, Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ModelResponse(BaseModel):
    text: str
    parsed: dict[str, Any] | None = Field(default=None)
    raw: dict[str, Any] | None = Field(default=None)
    usage: dict[str, Any] | None = Field(default=None)
    finish_reason: str | None = Field(default=None)


class ModelClient:
    """Protocol for model interaction. Runtime only depends on this interface."""
    name: str = ""

    def generate(self, messages: list[Message], response_schema: type[BaseModel] | None = None,
                 temperature: float = 0.0, max_tokens: int | None = None) -> ModelResponse:
        raise NotImplementedError
