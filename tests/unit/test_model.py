"""Tests for model clients."""
import json

from pydantic import BaseModel

from small_agent.adapters.models.dummy import DummyModelClient
from small_agent.core.model import Message


class Out(BaseModel):
    name: str
    value: int


class OptionalOut(BaseModel):
    name: str
    count: int | None = None
    label: str | None = None


class TestDummyModelClient:
    def test_text(self):
        r = DummyModelClient().generate([Message(role="user", content="hi")])
        assert r.text and r.finish_reason == "stop"

    def test_schema_response(self):
        r = DummyModelClient().generate(
            [Message(role="user", content="x")], response_schema=Out
        )
        parsed = json.loads(r.text)
        obj = Out.model_validate(parsed)
        assert isinstance(obj.name, str) and isinstance(obj.value, int)

    def test_schema_with_optional_fields(self):
        r = DummyModelClient().generate(
            [Message(role="user", content="x")], response_schema=OptionalOut
        )
        parsed = json.loads(r.text)
        obj = OptionalOut.model_validate(parsed)
        assert isinstance(obj.name, str)
        assert obj.count is None or isinstance(obj.count, int)
        assert obj.label is None or isinstance(obj.label, str)

    def test_usage(self):
        r = DummyModelClient().generate([Message(role="user", content="hi")])
        assert r.usage and "prompt_tokens" in r.usage
