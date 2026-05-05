"""Tests for registries."""
from small_agent.core.model import ModelClient
from small_agent.core.registry import ModelRegistry, SkillRegistry, ToolRegistry, VerifierRegistry
from small_agent.core.skill import Skill
from small_agent.core.tool import Tool, ToolResult
from small_agent.core.verifier import VerificationResult, Verifier


class _FakeTool(Tool):
    name = "fake"
    description = "f"

    def run(self, i, c):
        return ToolResult(ok=True)


class _FakeVerifier(Verifier):
    name = "fv"

    def verify(self, *a, **kw):
        return VerificationResult(passed=True)


class _FakeSkill(Skill):
    name = "fs"
    task_types = ["test"]

    def get_workflow(self, t):
        raise NotImplementedError


class _FakeModel(ModelClient):
    name = "fm"

    def generate(self, *a, **kw):
        raise NotImplementedError


class TestToolRegistry:
    def test_register_get(self):
        r = ToolRegistry()
        r.register(_FakeTool())
        assert r.get("fake") is not None

    def test_get_missing(self):
        assert ToolRegistry().get("nope") is None


class TestVerifierRegistry:
    def test_register_get(self):
        r = VerifierRegistry()
        r.register(_FakeVerifier())
        assert r.get("fv") is not None


class TestSkillRegistry:
    def test_resolve_by_type(self):
        r = SkillRegistry()
        r.register(_FakeSkill())
        assert r.resolve("test") is not None

    def test_resolve_unknown(self):
        assert SkillRegistry().resolve("unknown") is None


class TestModelRegistry:
    def test_register_get(self):
        r = ModelRegistry()
        r.register(_FakeModel())
        assert r.get("fm") is not None
