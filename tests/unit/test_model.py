"""Tests for model clients."""
import json
from pydantic import BaseModel
from small_agent.core.model import Message
from small_agent.adapters.models.dummy import DummyModelClient


class Out(BaseModel):
    name: str
    value: int


class TestDummyModelClient:
    def test_text(self):
        r = DummyModelClient().generate([Message(role="user", content="hi")])
        assert r.text and r.finish_reason == "stop"

    def test_schema_response(self):
        r = DummyModelClient().generate([Message(role="user", content="x")], response_schema=Out)
        parsed = json.loads(r.text)
        obj = Out.model_validate(parsed)
        assert isinstance(obj.name, str) and isinstance(obj.value, int)

    def test_usage(self):
        r = DummyModelClient().generate([Message(role="user", content="hi")])
        assert r.usage and "prompt_tokens" in r.usage
