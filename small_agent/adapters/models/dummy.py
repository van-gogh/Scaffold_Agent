"""Dummy model client — synthetic schema-conforming responses for testing."""
import json
import types
import typing

from small_agent.core.model import ModelClient, ModelResponse


def _resolve_annotation(ann):
    """Unwrap Optional/Union types to the first non-None inner type."""
    origin = getattr(ann, "__origin__", None)
    if origin is typing.Union or isinstance(ann, types.UnionType):
        inner = next(
            (a for a in ann.__args__ if a is not type(None)),
            ann.__args__[0] if ann.__args__ else str,
        )
        return _resolve_annotation(inner)
    return ann


class DummyModelClient(ModelClient):
    name = "dummy"

    def generate(self, messages, response_schema=None, temperature=0.0, max_tokens=None):
        if response_schema is not None:
            text = self._dummy_json(response_schema)
        else:
            text = "This is a dummy response."
        prompt_tokens = sum(len(m.content) // 4 for m in messages)
        comp_tokens = len(text) // 4
        return ModelResponse(
            text=text,
            raw={"model": "dummy"},
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": comp_tokens,
                "total_tokens": prompt_tokens + comp_tokens,
            },
            finish_reason="stop",
        )

    def _dummy_json(self, schema):
        result = {}
        for name, fi in schema.model_fields.items():
            ann = _resolve_annotation(fi.annotation)
            if ann is str:
                result[name] = f"dummy_{name}"
            elif ann is int:
                result[name] = 0
            elif ann is float:
                result[name] = 0.5
            elif ann is bool:
                result[name] = True
            elif ann is list or (
                hasattr(ann, "__origin__") and ann.__origin__ is list
            ):
                result[name] = []
            elif ann is dict or (
                hasattr(ann, "__origin__") and ann.__origin__ is dict
            ):
                result[name] = {}
            elif hasattr(ann, "__args__") and ann.__args__:
                result[name] = ann.__args__[0]
            else:
                result[name] = None
        return json.dumps(result)
