# small-agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small-model-oriented Agent Runtime CLI with code_debug as the first MVP Skill.

**Architecture:** 4-layer split — `core/` (generic runtime, zero domain knowledge), `adapters/` (implement core interfaces), `skills/` (task-specific skill packs), `apps/` (CLI entry + rendering). Strict boundary: `core/` must never import from `skills/` or reference concrete task types.

**Tech Stack:** Python 3.11+, uv, Typer, Rich, Pydantic v2, PyYAML, pytest, Ruff, JSONL

---

## File Map

```
small_agent/
├── __init__.py
├── core/
│   ├── __init__.py          # Re-exports
│   ├── task.py              # p1: Task
│   ├── step.py              # p1: Step
│   ├── workflow.py          # p1: Workflow + YAML loader
│   ├── state.py             # p1: TaskState, StepRun, Evidence, Hypothesis, FailureRecord
│   ├── artifact.py          # p1: Artifact
│   ├── tool.py              # p1: Tool, ToolContext, ToolCall, ToolResult
│   ├── verifier.py          # p1+p4: Verifier, VerificationResult, SchemaVerifier, ToolResultVerifier
│   ├── model.py             # p1: ModelClient, Message, ModelResponse
│   ├── skill.py             # p1: Skill
│   ├── context.py           # p1+p4: ContextProvider, PromptContext, ContextBuilder
│   ├── registry.py          # p1: ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry
│   ├── recovery.py          # p1+p4: RecoveryPolicy, SimpleRecoveryPolicy
│   ├── runtime.py           # p4: AgentRuntime + StepExecutor
│   └── events.py            # p1+p4: Event, EventStore
│
├── adapters/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── dummy.py         # p3: DummyModelClient
│   │   └── openai_compatible.py  # p3: skeleton
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── filesystem.py    # p2: ListFilesTool, ReadFileTool
│   │   ├── shell.py         # p2: RunShellTool
│   │   ├── search.py        # p2: SearchCodeTool
│   │   ├── patch.py         # p2: ApplyPatchTool
│   │   └── git.py          # p2: GitDiffTool
│   └── storage/
│       ├── __init__.py
│       ├── jsonl_event_store.py  # p4
│       └── sqlite_state_store.py # stub
│
├── skills/
│   ├── __init__.py
│   └── code_debug/
│       ├── __init__.py
│       ├── skill.py         # p5: CodeDebugSkill
│       ├── schemas.py       # p5: 7 schemas
│       ├── verifiers.py     # p5: domain verifiers
│       ├── workflow.yaml    # p5
│       └── prompts/         # p5: 9 .md files
│
├── apps/
│   ├── __init__.py
│   ├── cli.py               # p6: Typer command
│   └── cli_render.py        # p6: Rich rendering
│
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── test_task.py
│   │   ├── test_workflow.py
│   │   ├── test_state.py
│   │   ├── test_registry.py
│   │   ├── test_tools.py
│   │   ├── test_model.py
│   │   ├── test_verifier.py
│   │   ├── test_runtime.py
│   │   └── test_code_debug_schemas.py
│   ├── integration/
│   │   ├── test_workflow_yaml.py
│   │   ├── test_runtime_e2e.py
│   │   └── test_cli.py
│   └── fixtures/
│       └── simple_bug_project/
│           └── main.py
│
├── pyproject.toml
├── README.md
└── .gitignore
```

---

## Phase 1: Project Skeleton + Core Models

### Task 1.1: Create project scaffolding

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `small_agent/__init__.py`

- [ ] **Step 1: Write pyproject.toml**

```toml
[project]
name = "small-agent"
version = "0.1.0"
description = "Small-model-oriented Agent Runtime CLI"
requires-python = ">=3.11"
dependencies = [
    "typer>=0.12",
    "rich>=13.0",
    "pydantic>=2.0",
    "pyyaml>=6.0",
]

[project.scripts]
small-agent = "small_agent.apps.cli:app"

[project.optional-dependencies]
dev = ["pytest>=8.0", "ruff>=0.5"]

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [ ] **Step 2: Write .gitignore**

```
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
.small_agent/
dist/
build/
*.egg-info/
```

- [ ] **Step 3: Write small_agent/__init__.py**

```python
"""small-agent: Small-model-oriented Agent Runtime CLI."""
```

- [ ] **Step 4: Create all package directories and __init__.py files**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent
mkdir -p small_agent/core small_agent/adapters/models small_agent/adapters/tools small_agent/adapters/storage small_agent/skills/code_debug/prompts small_agent/apps tests/unit tests/integration tests/fixtures/simple_bug_project
touch small_agent/core/__init__.py small_agent/adapters/__init__.py small_agent/adapters/models/__init__.py small_agent/adapters/tools/__init__.py small_agent/adapters/storage/__init__.py small_agent/skills/__init__.py small_agent/apps/__init__.py tests/__init__.py tests/unit/__init__.py tests/integration/__init__.py tests/fixtures/__init__.py
```

- [ ] **Step 5: Install with uv**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv sync
```

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore small_agent/ tests/ uv.lock
git commit -m "feat: create project scaffolding with pyproject.toml and directory structure"
```

---

### Task 1.2: Implement Task model

**Files:**
- Create: `small_agent/core/task.py`
- Create: `tests/unit/test_task.py`

- [ ] **Step 1: Write failing test**

```python
"""Tests for Task model."""
import pytest
from datetime import datetime
from pydantic import ValidationError
from small_agent.core.task import Task


class TestTask:
    def test_task_creation_minimal(self):
        task = Task(id="t1", type="test", user_goal="g", inputs={}, created_at=datetime(2026,5,5,12,0))
        assert task.id == "t1"
        assert task.constraints == []
        assert task.success_criteria == []

    def test_task_requires_id(self):
        with pytest.raises(ValidationError):
            Task(type="test", user_goal="g", inputs={}, created_at=datetime.now())

    def test_task_serialization(self):
        task = Task(id="t3", type="debug", user_goal="fix", inputs={"x": 1}, created_at=datetime(2026,5,5,12,0))
        data = task.model_dump()
        assert data["id"] == "t3"
        assert isinstance(data["created_at"], str)
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_task.py -v
```

- [ ] **Step 3: Implement Task**

```python
"""Task model — the generic unit of work."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class Task(BaseModel):
    """A generic task object. Describes *what* the user wants, not *how* to do it."""
    id: str
    type: str
    user_goal: str
    inputs: dict[str, Any]
    constraints: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
```

- [ ] **Step 4: Run test (expect PASS)**

```bash
uv run pytest tests/unit/test_task.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/core/task.py tests/unit/test_task.py
git commit -m "feat: add Task model"
```

---

### Task 1.3: Implement Step and Workflow + YAML loader

**Files:**
- Create: `small_agent/core/step.py`
- Create: `small_agent/core/workflow.py`
- Create: `tests/unit/test_workflow.py`
- Create: `tests/integration/test_workflow_yaml.py`

- [ ] **Step 1: Write unit test for Step + Workflow**

```python
"""Tests for Step and Workflow."""
import pytest
from small_agent.core.step import Step
from small_agent.core.workflow import Workflow


class TestStep:
    def test_minimal(self):
        s = Step(id="s1", name="test", goal="do it")
        assert s.max_retries == 1
        assert s.allowed_tools == []

    def test_full(self):
        s = Step(id="s2", name="parse", goal="parse", prompt_template="t.md",
                 input_keys=["a"], output_schema="Out", allowed_tools=["read"],
                 verifier="schema", max_retries=2, on_failure={"action": "retry"})
        assert s.verifier == "schema"
        assert s.max_retries == 2


class TestWorkflow:
    def test_creation(self):
        wf = Workflow(id="wf1", task_type="debug",
                      steps=[Step(id="s1", name="s", goal="g")])
        assert len(wf.steps) == 1
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_workflow.py -v
```

- [ ] **Step 3: Implement Step**

```python
"""Step — the smallest unit of execution in a workflow."""
from typing import Any
from pydantic import BaseModel, Field


class Step(BaseModel):
    """A single step: goal, prompt, tools, verifier, retry config."""
    id: str
    name: str
    goal: str
    prompt_template: str | None = Field(default=None)
    input_keys: list[str] = Field(default_factory=list)
    output_schema: str | None = Field(default=None)
    allowed_tools: list[str] = Field(default_factory=list)
    verifier: str | None = Field(default=None)
    max_retries: int = Field(default=1)
    on_failure: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 4: Implement Workflow**

```python
"""Workflow model + YAML loader."""
from pathlib import Path
import yaml
from pydantic import BaseModel, Field
from small_agent.core.step import Step


class Workflow(BaseModel):
    """Ordered list of steps for a task type. Defined in YAML, loaded at runtime."""
    id: str
    task_type: str
    description: str | None = Field(default=None)
    steps: list[Step]

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Workflow":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(raw)

    @classmethod
    def from_yaml_string(cls, content: str) -> "Workflow":
        return cls.model_validate(yaml.safe_load(content))
```

- [ ] **Step 5: Run unit tests (expect PASS)**

```bash
uv run pytest tests/unit/test_workflow.py -v
```

- [ ] **Step 6: Write YAML integration test**

```python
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
```

- [ ] **Step 7: Run integration tests (expect PASS)**

```bash
uv run pytest tests/integration/test_workflow_yaml.py -v
```

- [ ] **Step 8: Commit**

```bash
git add small_agent/core/step.py small_agent/core/workflow.py tests/unit/test_workflow.py tests/integration/test_workflow_yaml.py
git commit -m "feat: add Step, Workflow models and YAML loader"
```

---

### Task 1.4: Implement TaskState + all supporting models

**Files:**
- Create: `small_agent/core/artifact.py`
- Create: `small_agent/core/tool.py` (ToolContext, ToolCall, ToolResult + Tool protocol)
- Create: `small_agent/core/verifier.py` (VerificationResult + Verifier protocol)
- Create: `small_agent/core/state.py` (TaskState, StepRun, Evidence, Hypothesis, FailureRecord)
- Create: `tests/unit/test_state.py`

- [ ] **Step 1: Write Artifact model**

```python
"""Artifact — a named output produced during task execution."""
from typing import Any, Literal
from pydantic import BaseModel, Field


class Artifact(BaseModel):
    id: str
    type: Literal["patch", "diff", "log", "report", "summary", "file"]
    path: str | None = Field(default=None)
    content: str | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 2: Write Tool models + protocol**

```python
"""Tool protocol and supporting models."""
from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field


class ToolContext(BaseModel):
    task: Any  # Task (lazy ref)
    state: Any  # TaskState (lazy ref)
    working_dir: Path | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)
    model_config = {"arbitrary_types_allowed": True}


class ToolCall(BaseModel):
    tool_name: str
    args: dict[str, Any]


class ToolResult(BaseModel):
    ok: bool
    data: dict[str, Any] | None = Field(default=None)
    error: str | None = Field(default=None)
    artifacts: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Tool:
    """Protocol for tools. Never raise exceptions — return ToolResult."""
    name: str = ""
    description: str = ""
    input_schema: type[BaseModel] = BaseModel
    output_schema: type[BaseModel] | None = None

    def build_input(self, task_inputs: dict[str, Any], model_output: Any) -> BaseModel | None:
        """Build tool input from task inputs and/or model output. Override for custom logic."""
        try:
            return self.input_schema.model_validate(task_inputs)
        except Exception:
            return None

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        raise NotImplementedError
```

- [ ] **Step 3: Write Verifier protocol + VerificationResult**

```python
"""Verifier protocol and VerificationResult."""
from typing import Any
from pydantic import BaseModel, Field


class VerificationResult(BaseModel):
    passed: bool
    score: float = Field(default=1.0, ge=0.0, le=1.0)
    reason: str = Field(default="")
    retryable: bool = Field(default=True)
    feedback: str | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Verifier:
    name: str = ""

    def verify(self, task, step, state, model_output, tool_results, output_schema=None) -> VerificationResult:
        raise NotImplementedError
```

- [ ] **Step 4: Write TaskState + supporting models**

```python
"""TaskState — external memory for long-running tasks."""
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field
from small_agent.core.artifact import Artifact
from small_agent.core.tool import ToolCall, ToolResult
from small_agent.core.verifier import VerificationResult


class Evidence(BaseModel):
    id: str
    source_type: Literal["file", "shell", "search", "test", "user", "model"]
    source: str
    content: str
    relevance: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Hypothesis(BaseModel):
    title: str
    content: dict[str, Any] = Field(default_factory=dict)


class FailureRecord(BaseModel):
    step_id: str
    attempt: int
    reason: str
    retryable: bool = Field(default=True)
    metadata: dict[str, Any] = Field(default_factory=dict)


class StepRun(BaseModel):
    step_id: str
    attempt: int
    input_context: dict[str, Any] = Field(default_factory=dict)
    model_output: dict[str, Any] | None = Field(default=None)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: list[ToolResult] = Field(default_factory=list)
    verification: VerificationResult | None = Field(default=None)
    started_at: datetime
    ended_at: datetime | None = Field(default=None)


class TaskState(BaseModel):
    task_id: str
    status: Literal["created", "running", "failed", "completed"]
    current_step_id: str | None = Field(default=None)
    step_runs: list[StepRun] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    failures: list[FailureRecord] = Field(default_factory=list)
    summary: str = Field(default="")
    metadata: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 5: Write tests**

```python
"""Tests for TaskState and related models."""
from datetime import datetime, timezone
from small_agent.core.state import TaskState, StepRun, Evidence, Hypothesis, FailureRecord
from small_agent.core.artifact import Artifact


class TestEvidence:
    def test_creation(self):
        ev = Evidence(id="e1", source_type="file", source="main.py", content="code", relevance=0.9)
        assert ev.source_type == "file"
        assert ev.relevance == 0.9


class TestStepRun:
    def test_creation(self):
        sr = StepRun(step_id="s1", attempt=1, started_at=datetime(2026,5,5,12,0,tzinfo=timezone.utc))
        assert sr.step_id == "s1"
        assert sr.tool_results == []


class TestFailureRecord:
    def test_retryable_default(self):
        fr = FailureRecord(step_id="s1", attempt=1, reason="fail")
        assert fr.retryable is True


class TestTaskState:
    def test_initial(self):
        state = TaskState(task_id="t1", status="created")
        assert state.step_runs == []
        assert state.evidence == []

    def test_with_evidence(self):
        state = TaskState(task_id="t1", status="running", evidence=[
            Evidence(id="e1", source_type="shell", source="stderr", content="TypeError", relevance=1.0)
        ])
        assert len(state.evidence) == 1
```

- [ ] **Step 6: Run tests (expect FAIL, then PASS after implementation)**

```bash
uv run pytest tests/unit/test_state.py -v
```

- [ ] **Step 7: Commit**

```bash
git add small_agent/core/artifact.py small_agent/core/tool.py small_agent/core/verifier.py small_agent/core/state.py tests/unit/test_state.py
git commit -m "feat: add Artifact, Tool, Verifier, TaskState models"
```

---

### Task 1.5: Implement ModelClient, Skill, ContextBuilder, Events, Recovery, Registry

**Files:**
- Create: `small_agent/core/model.py`
- Create: `small_agent/core/skill.py`
- Create: `small_agent/core/context.py`
- Create: `small_agent/core/events.py`
- Create: `small_agent/core/recovery.py`
- Create: `small_agent/core/registry.py`
- Create: `tests/unit/test_registry.py`

- [ ] **Step 1: Write all remaining core modules in one batch**

Write each file with the following contents:

**`small_agent/core/model.py`:**
```python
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
```

**`small_agent/core/skill.py`:**
```python
"""Skill abstract base — the plugin point for task-specific knowledge."""
from small_agent.core.task import Task
from small_agent.core.workflow import Workflow
from small_agent.core.context import ContextProvider
from small_agent.core.verifier import Verifier
from small_agent.core.step import Step
from pydantic import BaseModel


class Skill:
    """Bundles workflow, providers, verifiers, and prompts for a task type."""
    name: str = ""
    task_types: list[str] = []

    def get_workflow(self, task: Task) -> Workflow: raise NotImplementedError
    def get_context_providers(self) -> list[ContextProvider]: return []
    def get_verifiers(self) -> list[Verifier]: return []
    def get_prompt(self, step: Step) -> str | None: return None
    def get_output_schema(self, name: str) -> type[BaseModel] | None: return None
```

**`small_agent/core/context.py`:**
```python
"""Context builder — assembles minimal context for each step."""
from typing import Any
from pydantic import BaseModel, Field
from small_agent.core.model import Message
from small_agent.core.task import Task
from small_agent.core.state import TaskState
from small_agent.core.step import Step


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
```

**`small_agent/core/events.py`:**
```python
"""Event model and EventStore protocol."""
from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class Event(BaseModel):
    id: str
    task_id: str
    type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = Field(default_factory=dict)


class EventStore:
    def write(self, event: Event) -> None:
        raise NotImplementedError
```

**`small_agent/core/recovery.py`:**
```python
"""Recovery policy — handles step failures."""
from small_agent.core.task import Task
from small_agent.core.state import TaskState, FailureRecord
from small_agent.core.step import Step


class RecoveryPolicy:
    def recover(self, task: Task, step: Step, state: TaskState, failure: FailureRecord) -> TaskState:
        raise NotImplementedError


class SimpleRecoveryPolicy(RecoveryPolicy):
    def recover(self, task: Task, step: Step, state: TaskState, failure: FailureRecord) -> TaskState:
        state.failures.append(failure)
        if failure.retryable:
            state.metadata.setdefault("recovery_hints", []).append(
                f"Step {step.id} attempt {failure.attempt}: {failure.reason}")
        else:
            state.status = "failed"
            state.summary = f"Failed at step '{step.id}' after {failure.attempt} attempts: {failure.reason}"
        return state
```

**`small_agent/core/registry.py`:**
```python
"""Registries for tools, verifiers, skills, and models."""
from small_agent.core.tool import Tool
from small_agent.core.verifier import Verifier
from small_agent.core.skill import Skill
from small_agent.core.model import ModelClient


class ToolRegistry:
    def __init__(self): self._tools: dict[str, Tool] = {}
    def register(self, tool: Tool) -> None: self._tools[tool.name] = tool
    def get(self, name: str) -> Tool | None: return self._tools.get(name)
    def list_all(self) -> list[Tool]: return list(self._tools.values())


class VerifierRegistry:
    def __init__(self): self._verifiers: dict[str, Verifier] = {}
    def register(self, v: Verifier) -> None: self._verifiers[v.name] = v
    def get(self, name: str) -> Verifier | None: return self._verifiers.get(name)
    def list_all(self) -> list[Verifier]: return list(self._verifiers.values())


class SkillRegistry:
    def __init__(self): self._skills: dict[str, Skill] = {}
    def register(self, skill: Skill) -> None:
        for tt in skill.task_types: self._skills[tt] = skill
    def resolve(self, task_type: str) -> Skill | None: return self._skills.get(task_type)
    def list_all(self) -> list[Skill]: return list(self._skills.values())


class ModelRegistry:
    def __init__(self): self._models: dict[str, ModelClient] = {}
    def register(self, m: ModelClient) -> None: self._models[m.name] = m
    def get(self, name: str) -> ModelClient | None: return self._models.get(name)
    def list_all(self) -> list[ModelClient]: return list(self._models.values())
```

- [ ] **Step 2: Write registry tests**

```python
"""Tests for registries."""
from small_agent.core.tool import Tool, ToolResult
from small_agent.core.verifier import Verifier, VerificationResult
from small_agent.core.skill import Skill
from small_agent.core.model import ModelClient
from small_agent.core.registry import ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry


class _FakeTool(Tool):
    name = "fake"; description = "f"
    def run(self, i, c): return ToolResult(ok=True)

class _FakeVerifier(Verifier):
    name = "fv"
    def verify(self, *a, **kw): return VerificationResult(passed=True)

class _FakeSkill(Skill):
    name = "fs"; task_types = ["test"]
    def get_workflow(self, t): raise NotImplementedError

class _FakeModel(ModelClient):
    name = "fm"
    def generate(self, *a, **kw): raise NotImplementedError


class TestToolRegistry:
    def test_register_get(self):
        r = ToolRegistry(); r.register(_FakeTool())
        assert r.get("fake") is not None
    def test_get_missing(self):
        assert ToolRegistry().get("nope") is None


class TestVerifierRegistry:
    def test_register_get(self):
        r = VerifierRegistry(); r.register(_FakeVerifier())
        assert r.get("fv") is not None


class TestSkillRegistry:
    def test_resolve_by_type(self):
        r = SkillRegistry(); r.register(_FakeSkill())
        assert r.resolve("test") is not None
    def test_resolve_unknown(self):
        assert SkillRegistry().resolve("unknown") is None


class TestModelRegistry:
    def test_register_get(self):
        r = ModelRegistry(); r.register(_FakeModel())
        assert r.get("fm") is not None
```

- [ ] **Step 3: Run registry tests (expect PASS)**

```bash
uv run pytest tests/unit/test_registry.py -v
```

- [ ] **Step 4: Write core/__init__.py with re-exports**

```python
"""Core runtime abstractions — zero domain knowledge."""
from small_agent.core.task import Task
from small_agent.core.step import Step
from small_agent.core.workflow import Workflow
from small_agent.core.state import TaskState, StepRun, Evidence, Hypothesis, FailureRecord
from small_agent.core.artifact import Artifact
from small_agent.core.tool import Tool, ToolContext, ToolCall, ToolResult
from small_agent.core.verifier import Verifier, VerificationResult
from small_agent.core.model import ModelClient, Message, ModelResponse
from small_agent.core.skill import Skill
from small_agent.core.context import ContextBuilder, ContextProvider, PromptContext
from small_agent.core.registry import ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry
from small_agent.core.recovery import RecoveryPolicy, SimpleRecoveryPolicy
from small_agent.core.events import Event, EventStore
```

- [ ] **Step 5: Verify all imports work**

```bash
uv run python -c "from small_agent.core import Task, Workflow, TaskState, Tool, Verifier, ModelClient, Skill, ContextBuilder, ToolRegistry, SkillRegistry, Event; print('OK')"
```

- [ ] **Step 6: Commit**

```bash
git add small_agent/core/model.py small_agent/core/skill.py small_agent/core/context.py small_agent/core/events.py small_agent/core/recovery.py small_agent/core/registry.py small_agent/core/__init__.py tests/unit/test_registry.py
git commit -m "feat(core): complete Phase 1 — all core models, registries, events, recovery"
```

---

## Phase 2: Tool System

### Task 2.1: Implement filesystem tools

**Files:**
- Create: `small_agent/adapters/tools/filesystem.py`
- Create: `tests/unit/test_tools.py` (part 1 — filesystem tests)

- [ ] **Step 1: Write filesystem tool tests**

```python
"""Tests for tool implementations."""
import pytest
from pathlib import Path
from datetime import datetime
from small_agent.core.task import Task
from small_agent.core.state import TaskState
from small_agent.core.tool import ToolContext
from small_agent.adapters.tools.filesystem import ListFilesTool, ListFilesInput, ReadFileTool, ReadFileInput


@pytest.fixture
def tmp_repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.py").write_text("print('hello')")
    (tmp_path / ".git").mkdir()
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "node_modules").mkdir()
    return tmp_path

@pytest.fixture
def ctx(tmp_repo):
    return ToolContext(
        task=Task(id="t1", type="test", user_goal="g", inputs={}, created_at=datetime.now()),
        state=TaskState(task_id="t1", status="running"),
        working_dir=tmp_repo,
    )


class TestListFilesTool:
    def test_excludes_ignored(self, tmp_repo, ctx):
        tool = ListFilesTool()
        r = tool.run(ListFilesInput(repo_path=str(tmp_repo)), ctx)
        assert r.ok
        files = [i["path"] for i in r.data["files"]]
        assert any("main.py" in f for f in files)
        assert not any(".git" in f for f in files)
        assert not any("__pycache__" in f for f in files)

    def test_max_depth(self, tmp_repo, ctx):
        (tmp_repo / "a/b").mkdir(parents=True)
        (tmp_repo / "a/b/c.py").write_text("x")
        tool = ListFilesTool()
        r = tool.run(ListFilesInput(repo_path=str(tmp_repo), max_depth=1), ctx)
        files = [i["path"] for i in r.data["files"]]
        assert any("a" in f for f in files)
        assert not any("c.py" in f for f in files)


class TestReadFileTool:
    def test_reads_file(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path=str(tmp_repo / "src/main.py")), ctx)
        assert r.ok
        assert "hello" in r.data["content"]

    def test_blocks_outside_repo(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path="/etc/passwd"), ctx)
        assert not r.ok

    def test_respects_max_chars(self, tmp_repo, ctx):
        (tmp_repo / "big.py").write_text("x" * 10000)
        r = ReadFileTool().run(ReadFileInput(file_path=str(tmp_repo / "big.py"), max_chars=500), ctx)
        assert r.ok
        assert len(r.data["content"]) <= 500
        assert r.data["truncated"] is True
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_tools.py -v
```

- [ ] **Step 3: Implement filesystem tools**

```python
"""Filesystem tools: ListFiles and ReadFile."""
import os
from pathlib import Path
from pydantic import BaseModel, Field
from small_agent.core.tool import Tool, ToolContext, ToolResult

IGNORE = {".git","__pycache__",".venv","node_modules","dist","build",".pytest_cache",
          ".mypy_cache",".ruff_cache",".idea",".vscode",".DS_Store"}


class ListFilesInput(BaseModel):
    repo_path: str
    max_depth: int = Field(default=5, ge=1, le=20)


class ListFilesTool(Tool):
    name = "list_files"
    description = "List files in a directory, excluding common ignore patterns."
    input_schema = ListFilesInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ListFilesInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not root.exists():
            return ToolResult(ok=False, error=f"Path does not exist: {root}")
        files: list[dict] = []
        for dirpath, dirnames, filenames in os.walk(root):
            rel = Path(dirpath).relative_to(root)
            if len(rel.parts) > inp.max_depth:
                dirnames.clear(); continue
            dirnames[:] = [d for d in dirnames if d not in IGNORE]
            for fn in filenames:
                fp = Path(dirpath) / fn
                files.append({"path": str(fp.relative_to(root)), "size": fp.stat().st_size, "is_file": True})
        return ToolResult(ok=True, data={"files": files, "count": len(files)})


class ReadFileInput(BaseModel):
    file_path: str
    max_chars: int = Field(default=50000, ge=1, le=200000)
    start_line: int = Field(default=0, ge=0)


class ReadFileTool(Tool):
    name = "read_file"
    description = "Read a file's content, with character and path limits."
    input_schema = ReadFileInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ReadFileInput.model_validate(input.model_dump())
        fp = Path(inp.file_path).resolve()
        wd = context.working_dir
        if wd is not None:
            try:
                fp.relative_to(wd.resolve())
            except ValueError:
                return ToolResult(ok=False, error=f"Access denied: outside working directory")
        if not fp.is_file():
            return ToolResult(ok=False, error=f"Not found: {fp}")
        try:
            content = fp.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        lines = content.splitlines()
        if inp.start_line > 0:
            lines = lines[inp.start_line:]
        text = "\n".join(lines)
        truncated = len(text) > inp.max_chars
        if truncated:
            text = text[:inp.max_chars]
        return ToolResult(ok=True, data={
            "file_path": str(fp), "content": text, "total_chars": len(content),
            "returned_chars": len(text), "truncated": truncated, "lines": len(lines),
        })
```

- [ ] **Step 4: Run tests (expect PASS)**

```bash
uv run pytest tests/unit/test_tools.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/adapters/tools/filesystem.py tests/unit/test_tools.py
git commit -m "feat(tools): add ListFilesTool and ReadFileTool"
```

---

### Task 2.2: Implement RunShell + SearchCode + ApplyPatch + GitDiff

**Files:**
- Create: `small_agent/adapters/tools/shell.py`
- Create: `small_agent/adapters/tools/search.py`
- Create: `small_agent/adapters/tools/patch.py`
- Create: `small_agent/adapters/tools/git.py`
- Modify: `tests/unit/test_tools.py` (append tests for all 4 tools)

- [ ] **Step 1: Append all tool tests**

Append to `tests/unit/test_tools.py`:

```python
from small_agent.adapters.tools.shell import RunShellTool, RunShellInput
from small_agent.adapters.tools.search import SearchCodeTool, SearchCodeInput
from small_agent.adapters.tools.patch import ApplyPatchTool, ApplyPatchInput
from small_agent.adapters.tools.git import GitDiffTool, GitDiffInput


class TestRunShellTool:
    def test_simple(self, ctx):
        r = RunShellTool().run(RunShellInput(command="echo hello"), ctx)
        assert r.ok and "hello" in r.data["stdout"]

    def test_failed_cmd(self, ctx):
        r = RunShellTool().run(RunShellInput(command="exit 1"), ctx)
        assert not r.ok and r.data["return_code"] == 1

    def test_blocks_dangerous(self, ctx):
        r = RunShellTool().run(RunShellInput(command="rm -rf /"), ctx)
        assert not r.ok and "dangerous" in r.error.lower()

    def test_timeout(self, ctx):
        r = RunShellTool().run(RunShellInput(command="sleep 10", timeout=1), ctx)
        assert not r.ok and "timeout" in r.error.lower()


class TestSearchCodeTool:
    def test_finds_match(self, tmp_repo, ctx):
        (tmp_repo / "u.py").write_text("def calc(a,b): return a+b\n")
        r = SearchCodeTool().run(SearchCodeInput(repo_path=str(tmp_repo), query="calc"), ctx)
        assert r.ok and len(r.data["matches"]) >= 1

    def test_max_results(self, tmp_repo, ctx):
        for i in range(10):
            (tmp_repo / f"f{i}.py").write_text(f"# m{i}\n")
        r = SearchCodeTool().run(SearchCodeInput(repo_path=str(tmp_repo), query="m", max_results=3), ctx)
        assert len(r.data["matches"]) <= 3

    def test_extension_filter(self, tmp_repo, ctx):
        (tmp_repo / "a.py").write_text("TODO"); (tmp_repo / "b.txt").write_text("TODO")
        r = SearchCodeTool().run(SearchCodeInput(repo_path=str(tmp_repo), query="TODO", include_extensions=[".py"]), ctx)
        for m in r.data["matches"]:
            assert m["file_path"].endswith(".py")


class TestApplyPatchTool:
    def test_simple_patch(self, tmp_repo, ctx):
        (tmp_repo / "t.py").write_text("old\nkeep\n")
        patch = "--- a/t.py\n+++ b/t.py\n@@ -1,2 +1,2 @@\n-old\n+new\n keep"
        r = ApplyPatchTool().run(ApplyPatchInput(repo_path=str(tmp_repo), patch_content=patch, target_file="t.py"), ctx)
        assert r.ok
        assert "new" in (tmp_repo / "t.py").read_text()

    def test_rejects_garbage(self, tmp_repo, ctx):
        r = ApplyPatchTool().run(ApplyPatchInput(repo_path=str(tmp_repo), patch_content="not a patch"), ctx)
        assert not r.ok


class TestGitDiffTool:
    def test_handles_non_git(self, tmp_repo, ctx):
        r = GitDiffTool().run(GitDiffInput(repo_path=str(tmp_repo)), ctx)
        assert isinstance(r, ToolResult)  # must not crash
```

- [ ] **Step 2: Run tests (expect FAIL)**

```bash
uv run pytest tests/unit/test_tools.py::TestRunShellTool tests/unit/test_tools.py::TestSearchCodeTool tests/unit/test_tools.py::TestApplyPatchTool tests/unit/test_tools.py::TestGitDiffTool -v
```

- [ ] **Step 3: Implement all 4 tools**

**`small_agent/adapters/tools/shell.py`:**
```python
import subprocess
from pydantic import BaseModel, Field
from small_agent.core.tool import Tool, ToolContext, ToolResult

DANGEROUS = ["rm -rf /", "mkfs.", "dd if=", "> /dev/sda", ":(){ :|:& };:"]

class RunShellInput(BaseModel):
    command: str
    timeout: int = Field(default=300, ge=1, le=600)
    cwd: str | None = None

class RunShellTool(Tool):
    name = "run_shell"
    description = "Run a shell command with timeout and safety checks."
    input_schema = RunShellInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = RunShellInput.model_validate(input.model_dump())
        cl = inp.command.lower().replace(" ", "")
        for p in DANGEROUS:
            if p.replace(" ", "") in cl:
                return ToolResult(ok=False, error=f"Blocked dangerous command pattern")
        cwd = inp.cwd or (str(context.working_dir) if context.working_dir else None)
        try:
            proc = subprocess.run(inp.command, shell=True, capture_output=True, text=True,
                                  timeout=inp.timeout, cwd=cwd)
        except subprocess.TimeoutExpired:
            return ToolResult(ok=False, error=f"Timed out after {inp.timeout}s",
                              data={"command": inp.command, "return_code": -1})
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        return ToolResult(ok=proc.returncode == 0, data={
            "command": inp.command, "return_code": proc.returncode,
            "stdout": proc.stdout, "stderr": proc.stderr,
        }, error=None if proc.returncode == 0 else f"Exit {proc.returncode}")
```

**`small_agent/adapters/tools/search.py`:**
```python
import subprocess, shutil
from pathlib import Path
from pydantic import BaseModel, Field
from small_agent.core.tool import Tool, ToolContext, ToolResult

IGNORE = {".git","__pycache__",".venv","node_modules","dist","build",".pytest_cache",".mypy_cache"}

class SearchCodeInput(BaseModel):
    repo_path: str
    query: str
    max_results: int = Field(default=20, ge=1, le=200)
    include_extensions: list[str] | None = None

class SearchCodeTool(Tool):
    name = "search_code"
    description = "Search code for a keyword, using ripgrep if available."
    input_schema = SearchCodeInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = SearchCodeInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not root.exists():
            return ToolResult(ok=False, error=f"Not found: {root}")
        if shutil.which("rg"):
            return self._rg(inp, root)
        return self._py(inp, root)

    def _rg(self, inp, root):
        args = ["rg", "--no-heading", "--line-number", "--color", "never", "-n",
                "--max-count", str(inp.max_results)]
        if inp.include_extensions:
            for e in inp.include_extensions:
                args.extend(["--type-add", f"c:*{e}"]); args.append("--type"); args.append("c")
        args.extend([inp.query, str(root)])
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=30)
        except Exception:
            return ToolResult(ok=False, error="rg failed")
        matches = []
        for line in proc.stdout.strip().splitlines()[:inp.max_results]:
            p = line.split(":", 2)
            if len(p) >= 3:
                try: rel = str(Path(p[0]).relative_to(root))
                except ValueError: rel = p[0]
                matches.append({"file_path": rel, "line_number": int(p[1]), "line_text": p[2].strip(), "score": 1.0})
        return ToolResult(ok=True, data={"matches": matches, "count": len(matches), "query": inp.query})

    def _py(self, inp, root):
        exts = inp.include_extensions or [".py",".js",".ts",".rs",".go",".java",".c",".h",".cpp",".rb",".sh",".yaml",".yml",".toml",".json",".md",".txt"]
        matches = []
        ql = inp.query.lower()
        for ext in exts:
            for fp in root.rglob(f"*{ext}"):
                if set(fp.relative_to(root).parts) & IGNORE: continue
                try:
                    for i, line in enumerate(fp.read_text(errors="replace").splitlines(), 1):
                        if ql in line.lower():
                            matches.append({"file_path": str(fp.relative_to(root)), "line_number": i,
                                           "line_text": line.strip(), "score": 0.5 if inp.query not in line else 1.0})
                            if len(matches) >= inp.max_results: break
                except Exception: continue
                if len(matches) >= inp.max_results: break
            if len(matches) >= inp.max_results: break
        return ToolResult(ok=True, data={"matches": matches, "count": len(matches), "query": inp.query})
```

**`small_agent/adapters/tools/patch.py`:**
```python
import subprocess
from pathlib import Path
from pydantic import BaseModel, Field
from small_agent.core.tool import Tool, ToolContext, ToolResult

class ApplyPatchInput(BaseModel):
    repo_path: str
    patch_content: str
    target_file: str | None = None

class ApplyPatchTool(Tool):
    name = "apply_patch"
    description = "Apply a unified diff patch."
    input_schema = ApplyPatchInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ApplyPatchInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not root.exists():
            return ToolResult(ok=False, error=f"Not found: {root}")
        patch = inp.patch_content
        if not any(m in patch for m in ["--- ", "+++ ", "@@ "]):
            return ToolResult(ok=False, error="Not a unified diff")
        try:
            proc = subprocess.run(["patch", "-p1", "--dry-run", "--force"], input=patch,
                                  capture_output=True, text=True, timeout=30, cwd=str(root))
            if proc.returncode != 0:
                return ToolResult(ok=False, error=f"Dry-run failed: {proc.stderr.strip()}")
            proc = subprocess.run(["patch", "-p1", "--force"], input=patch,
                                  capture_output=True, text=True, timeout=30, cwd=str(root))
            if proc.returncode != 0:
                return ToolResult(ok=False, error=f"Apply failed: {proc.stderr.strip()}")
            return ToolResult(ok=True, data={"stdout": proc.stdout.strip()}, metadata={"patch_applied": True})
        except FileNotFoundError:
            return self._simple(root, patch, inp.target_file)
        except Exception as e:
            return ToolResult(ok=False, error=str(e))

    def _simple(self, root, patch, target_file):
        lines = patch.splitlines()
        fname = target_file
        old, new = [], []
        for line in lines:
            if line.startswith("--- ") and not fname: fname = line[4:].split("\t")[0].replace("a/", "")
            elif line.startswith("+++ ") and not fname: fname = line[4:].split("\t")[0].replace("b/", "")
            elif line.startswith("-"): old.append(line[1:])
            elif line.startswith("+"): new.append(line[1:])
            elif line.startswith(" "): old.append(line[1:]); new.append(line[1:])
        if not fname: return ToolResult(ok=False, error="Cannot determine target file")
        target = root / fname
        if not target.exists(): return ToolResult(ok=False, error=f"File not found: {target}")
        content = target.read_text()
        ob = "\n".join(old); nb = "\n".join(new)
        if ob not in content: return ToolResult(ok=False, error="Old content not found — patch may not apply")
        target.write_text(content.replace(ob, nb, 1))
        return ToolResult(ok=True, data={"applied_to": str(target)}, metadata={"patch_applied": True})
```

**`small_agent/adapters/tools/git.py`:**
```python
import subprocess
from pathlib import Path
from pydantic import BaseModel
from small_agent.core.tool import Tool, ToolContext, ToolResult

class GitDiffInput(BaseModel):
    repo_path: str

class GitDiffTool(Tool):
    name = "git_diff"
    description = "Get git diff of the working tree."
    input_schema = GitDiffInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = GitDiffInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not (root / ".git").exists():
            return ToolResult(ok=False, error="Not a git repository")
        try:
            proc = subprocess.run(["git", "diff"], capture_output=True, text=True, timeout=30, cwd=str(root))
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        return ToolResult(ok=True, data={"diff": proc.stdout, "has_changes": bool(proc.stdout.strip())})
```

- [ ] **Step 4: Run tests (expect PASS)**

```bash
uv run pytest tests/unit/test_tools.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/adapters/tools/shell.py small_agent/adapters/tools/search.py small_agent/adapters/tools/patch.py small_agent/adapters/tools/git.py tests/unit/test_tools.py
git commit -m "feat(tools): add RunShell, SearchCode, ApplyPatch, GitDiff — complete Phase 2"
```

---

## Phase 3: Model Interface

### Task 3.1: Implement DummyModelClient

**Files:**
- Create: `small_agent/adapters/models/dummy.py`
- Create: `tests/unit/test_model.py`

- [ ] **Step 1: Write test**

```python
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
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_model.py -v
```

- [ ] **Step 3: Implement DummyModelClient**

```python
"""Dummy model client — synthetic schema-conforming responses for testing."""
import json
from pydantic import BaseModel
from small_agent.core.model import ModelClient, Message, ModelResponse


class DummyModelClient(ModelClient):
    name = "dummy"

    def generate(self, messages, response_schema=None, temperature=0.0, max_tokens=None):
        if response_schema is not None:
            text = self._dummy_json(response_schema)
        else:
            text = "This is a dummy response."
        prompt_tokens = sum(len(m.content) // 4 for m in messages)
        comp_tokens = len(text) // 4
        return ModelResponse(text=text, raw={"model": "dummy"},
            usage={"prompt_tokens": prompt_tokens, "completion_tokens": comp_tokens,
                   "total_tokens": prompt_tokens + comp_tokens},
            finish_reason="stop")

    def _dummy_json(self, schema):
        result = {}
        for name, fi in schema.model_fields.items():
            ann = fi.annotation
            if ann is str: result[name] = f"dummy_{name}"
            elif ann is int: result[name] = 0
            elif ann is float: result[name] = 0.5
            elif ann is bool: result[name] = True
            elif ann is list or (hasattr(ann, "__origin__") and ann.__origin__ is list): result[name] = []
            elif ann is dict or (hasattr(ann, "__origin__") and ann.__origin__ is dict): result[name] = {}
            elif hasattr(ann, "__args__") and ann.__args__: result[name] = ann.__args__[0]
            else: result[name] = None
        return json.dumps(result)
```

- [ ] **Step 4: Run tests (expect PASS)**

```bash
uv run pytest tests/unit/test_model.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/adapters/models/dummy.py tests/unit/test_model.py
git commit -m "feat(models): add DummyModelClient"
```

---

### Task 3.2: Implement OpenAICompatibleModelClient skeleton

**Files:**
- Create: `small_agent/adapters/models/openai_compatible.py`

- [ ] **Step 1: Implement skeleton**

```python
"""OpenAI-compatible model client skeleton."""
import os
from pydantic import BaseModel
from small_agent.core.model import ModelClient, Message, ModelResponse


class OpenAICompatibleModelClient(ModelClient):
    name = "openai_compatible"

    def __init__(self, base_url=None, api_key=None, model_name="gpt-4o-mini"):
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model_name = model_name

    def generate(self, messages, response_schema=None, temperature=0.0, max_tokens=None):
        return ModelResponse(text="[OpenAICompatibleModelClient: not yet wired]", raw={},
                            usage=None, finish_reason="stop")
```

- [ ] **Step 2: Verify import**

```bash
uv run python -c "from small_agent.adapters.models.openai_compatible import OpenAICompatibleModelClient; print(OpenAICompatibleModelClient().name)"
```

Expected output: `openai_compatible`

- [ ] **Step 3: Commit**

```bash
git add small_agent/adapters/models/openai_compatible.py
git commit -m "feat(models): add OpenAICompatibleModelClient skeleton"
```

---

## Phase 4: Runtime Main Loop

### Task 4.1: Add SchemaVerifier + ToolResultVerifier to core/verifier.py

**Files:**
- Modify: `small_agent/core/verifier.py` (append concrete verifier classes)
- Create: `tests/unit/test_verifier.py`

- [ ] **Step 1: Write verifier test**

```python
"""Tests for verifiers."""
from datetime import datetime
from pydantic import BaseModel
from small_agent.core.task import Task
from small_agent.core.step import Step
from small_agent.core.state import TaskState
from small_agent.core.tool import ToolResult
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier


class TestSchemaVerifier:
    def test_passes_valid(self):
        class S(BaseModel): name: str
        r = SchemaVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            {"name": "ok"}, [], S)
        assert r.passed

    def test_fails_invalid(self):
        class S(BaseModel): name: str
        r = SchemaVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            {"wrong": True}, [], S)
        assert not r.passed and r.retryable


class TestToolResultVerifier:
    def test_passes_all_ok(self):
        r = ToolResultVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            None, [ToolResult(ok=True), ToolResult(ok=True)])
        assert r.passed

    def test_fails_any_bad(self):
        r = ToolResultVerifier().verify(
            Task(id="t", type="x", user_goal="", inputs={}, created_at=datetime.now()),
            Step(id="s", name="s", goal="g"),
            TaskState(task_id="t", status="running"),
            None, [ToolResult(ok=True), ToolResult(ok=False, error="fail")])
        assert not r.passed
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_verifier.py -v
```

- [ ] **Step 3: Append concrete verifiers to verifier.py**

Append to `small_agent/core/verifier.py`:

```python
class SchemaVerifier(Verifier):
    """Validates model output against a Pydantic schema."""
    name = "schema"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if output_schema is None or model_output is None:
            return VerificationResult(passed=True)
        try:
            output_schema.model_validate(model_output)
            return VerificationResult(passed=True)
        except Exception as e:
            return VerificationResult(passed=False, score=0.0,
                reason=f"Schema validation failed: {e}", retryable=True, feedback=str(e))


class ToolResultVerifier(Verifier):
    """Verifies all tool invocations returned ok=True."""
    name = "tool_result"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if not tool_results:
            return VerificationResult(passed=True)
        failed = [tr for tr in tool_results if not tr.ok]
        if failed:
            reasons = "; ".join(tr.error or f"tool_{i}" for i, tr in enumerate(failed))
            return VerificationResult(passed=False, score=0.0,
                reason=f"Tool failures: {reasons}", retryable=True)
        return VerificationResult(passed=True)
```

- [ ] **Step 4: Run tests (expect PASS)**

```bash
uv run pytest tests/unit/test_verifier.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/core/verifier.py tests/unit/test_verifier.py
git commit -m "feat(verifier): add SchemaVerifier and ToolResultVerifier"
```

---

### Task 4.2: Implement JSONLEventStore

**Files:**
- Create: `small_agent/adapters/storage/jsonl_event_store.py`

- [ ] **Step 1: Implement**

```python
"""JSONL event store — appends one JSON line per event."""
import json
from pathlib import Path
from datetime import datetime
from small_agent.core.events import Event, EventStore


class JSONLEventStore(EventStore):
    def __init__(self, trace_dir: str | Path):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self._files: dict[str, Path] = {}

    def _ensure(self, task_id: str) -> Path:
        if task_id not in self._files:
            self._files[task_id] = self.trace_dir / f"{task_id}.jsonl"
        return self._files[task_id]

    def write(self, event: Event) -> None:
        fp = self._ensure(event.task_id)
        payload = event.model_dump()
        if isinstance(payload.get("timestamp"), datetime):
            payload["timestamp"] = payload["timestamp"].isoformat()
        fp.write_text(json.dumps(payload, ensure_ascii=False) + "\n" + (fp.read_text() if fp.exists() else ""))
```

Actually, the `write_text` would overwrite. Use append mode:

```python
"""JSONL event store — appends one JSON line per event."""
import json
from pathlib import Path
from datetime import datetime
from small_agent.core.events import Event, EventStore


class JSONLEventStore(EventStore):
    def __init__(self, trace_dir: str | Path):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)

    def write(self, event: Event) -> None:
        fp = self.trace_dir / f"{event.task_id}.jsonl"
        payload = event.model_dump()
        if isinstance(payload.get("timestamp"), datetime):
            payload["timestamp"] = payload["timestamp"].isoformat()
        with open(fp, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
```

- [ ] **Step 2: Smoke test**

```bash
uv run python -c "
from tempfile import TemporaryDirectory
from pathlib import Path
from small_agent.core.events import Event
from small_agent.adapters.storage.jsonl_event_store import JSONLEventStore
with TemporaryDirectory() as d:
    s = JSONLEventStore(d)
    s.write(Event(id='e1', task_id='t1', type='task.created'))
    s.write(Event(id='e2', task_id='t1', type='step.started', payload={'step':'s1'}))
    print((Path(d)/'t1.jsonl').read_text())
"
```

Expected: 2 JSONL lines.

- [ ] **Step 3: Commit**

```bash
git add small_agent/adapters/storage/jsonl_event_store.py
git commit -m "feat(storage): add JSONLEventStore"
```

---

### Task 4.3: Implement AgentRuntime

**Files:**
- Create: `small_agent/core/runtime.py`
- Create: `tests/unit/test_runtime.py`

- [ ] **Step 1: Write runtime test**

```python
"""Tests for AgentRuntime with DummyModelClient."""
import json
from datetime import datetime
from pydantic import BaseModel
from small_agent.core.task import Task
from small_agent.core.step import Step
from small_agent.core.workflow import Workflow
from small_agent.core.state import TaskState
from small_agent.core.tool import Tool, ToolContext, ToolResult
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier
from small_agent.core.skill import Skill
from small_agent.core.registry import ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry
from small_agent.core.events import EventStore, Event
from small_agent.core.recovery import SimpleRecoveryPolicy
from small_agent.adapters.models.dummy import DummyModelClient
from small_agent.core.runtime import AgentRuntime, TaskResult


class _FakeEventStore(EventStore):
    def __init__(self): self.events: list[Event] = []
    def write(self, e): self.events.append(e)


class _EchoTool(Tool):
    name = "echo"
    def run(self, input, ctx):
        return ToolResult(ok=True, data={"echo": str(input.model_dump())})


class _TestOut(BaseModel):
    message: str


class _SimpleSkill(Skill):
    name = "test"; task_types = ["test"]

    def get_workflow(self, task):
        return Workflow(id="wf", task_type="test", steps=[
            Step(id="s1", name="say", goal="say hello", output_schema="TestOut",
                 verifier="schema", max_retries=1),
        ])

    def get_output_schema(self, name):
        return _TestOut

    def get_prompt(self, step):
        return "Say: {{ goal }}"


class TestAgentRuntime:
    def test_runs_single_step_to_completion(self):
        tools = ToolRegistry(); tools.register(_EchoTool())
        verifiers = VerifierRegistry(); verifiers.register(SchemaVerifier()); verifiers.register(ToolResultVerifier())
        skills = SkillRegistry(); skills.register(_SimpleSkill())
        models = ModelRegistry(); models.register(DummyModelClient())
        events = _FakeEventStore()

        runtime = AgentRuntime(tools, verifiers, skills, models, events, SimpleRecoveryPolicy())
        task = Task(id="t1", type="test", user_goal="hello", inputs={}, created_at=datetime(2026,5,5,12,0))

        result = runtime.run(task)
        assert result.status == "completed"
        assert len(result.state.step_runs) == 1
        assert result.state.step_runs[0].verification.passed
        assert len(events.events) > 0
        assert any(e.type == "task.completed" for e in events.events)
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_runtime.py -v
```

- [ ] **Step 3: Implement AgentRuntime**

```python
"""AgentRuntime — the main execution loop. Fully generic, zero domain knowledge."""
import json
import uuid
from datetime import datetime, timezone
from small_agent.core.task import Task
from small_agent.core.step import Step
from small_agent.core.state import TaskState, StepRun, FailureRecord
from small_agent.core.tool import ToolContext, ToolResult
from small_agent.core.verifier import VerificationResult
from small_agent.core.model import Message
from small_agent.core.context import ContextBuilder
from small_agent.core.events import Event, EventStore
from small_agent.core.recovery import RecoveryPolicy
from small_agent.core.artifact import Artifact
from small_agent.core.registry import ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry


class TaskResult:
    def __init__(self, task_id, status, summary="", state=None, artifacts=None, metadata=None):
        self.task_id = task_id; self.status = status; self.summary = summary
        self.state = state; self.artifacts = artifacts or []; self.metadata = metadata or {}


class AgentRuntime:
    """Generic agent runtime. Executes Workflow steps: context→model→tools→verify→record."""

    def __init__(self, tool_registry: ToolRegistry, verifier_registry: VerifierRegistry,
                 skill_registry: SkillRegistry, model_registry: ModelRegistry,
                 event_store: EventStore, recovery_policy: RecoveryPolicy,
                 default_model: str = "dummy"):
        self.tools = tool_registry; self.verifiers = verifier_registry
        self.skills = skill_registry; self.models = model_registry
        self.events = event_store; self.recovery = recovery_policy
        self.default_model = default_model
        self.context_builder = ContextBuilder()

    def run(self, task: Task) -> TaskResult:
        model = self.models.get(self.default_model)
        if model is None:
            return TaskResult(task.id, "failed", f"Model '{self.default_model}' not found")

        skill = self.skills.resolve(task.type)
        if skill is None:
            return TaskResult(task.id, "failed", f"No skill for '{task.type}'")

        workflow = skill.get_workflow(task)
        state = TaskState(task_id=task.id, status="running")
        self._emit(Event(id=_eid(), task_id=task.id, type="task.created"))
        self._emit(Event(id=_eid(), task_id=task.id, type="workflow.selected",
                          payload={"workflow_id": workflow.id}))

        for step in workflow.steps:
            state.current_step_id = step.id
            step_success = False

            for attempt in range(1, step.max_retries + 2):
                self._emit(Event(id=_eid(), task_id=task.id, type="step.started",
                                  payload={"step_id": step.id, "attempt": attempt}))
                step_run = StepRun(step_id=step.id, attempt=attempt,
                                   started_at=datetime.now(timezone.utc))

                try:
                    step_success, step_run = self._execute(task, step, state, model, skill, step_run)
                except Exception as exc:
                    step_success = False
                    step_run.tool_results.append(ToolResult(ok=False, error=f"Exception: {exc}"))

                step_run.ended_at = datetime.now(timezone.utc)
                state.step_runs.append(step_run)

                if step_success:
                    break

                failure = FailureRecord(
                    step_id=step.id, attempt=attempt,
                    reason=step_run.verification.reason if step_run.verification else "unknown",
                    retryable=step_run.verification.retryable if step_run.verification else True,
                )
                self._emit(Event(id=_eid(), task_id=task.id, type="step.failed",
                                  payload={"step_id": step.id, "attempt": attempt}))

                if attempt <= step.max_retries and failure.retryable:
                    self._emit(Event(id=_eid(), task_id=task.id, type="step.retried",
                                      payload={"step_id": step.id}))
                    state = self.recovery.recover(task, step, state, failure)
                else:
                    state = self.recovery.recover(task, step, state, failure)
                    self._emit(Event(id=_eid(), task_id=task.id, type="task.failed"))
                    return TaskResult(task.id, "failed", summary=state.summary or "Failed", state=state)

        state.status = "completed"
        state.summary = f"Completed: {task.user_goal}"
        self._emit(Event(id=_eid(), task_id=task.id, type="task.completed"))
        return TaskResult(task.id, "completed", summary=state.summary, state=state,
                          artifacts=state.artifacts)

    def _execute(self, task, step, state, model, skill, step_run):
        # Context
        prompt = skill.get_prompt(step)
        ctx = self.context_builder.build(task, step, state, prompt)
        step_run.input_context = ctx.raw_context
        self._emit(Event(id=_eid(), task_id=task.id, type="context.built"))

        # Schema
        output_schema = skill.get_output_schema(step.output_schema) if step.output_schema else None

        # Model call
        msgs = ctx.messages if ctx.messages else [Message(role="user", content=prompt or step.goal)]
        resp = model.generate(messages=msgs, response_schema=output_schema)
        step_run.model_output = {"text": resp.text, "parsed": resp.parsed}
        self._emit(Event(id=_eid(), task_id=task.id, type="model.called",
                          payload={"finish_reason": resp.finish_reason}))

        # Parse structured output
        parsed = None
        if output_schema and resp.text:
            try:
                parsed = json.loads(resp.text)
                step_run.model_output["parsed"] = parsed
            except json.JSONDecodeError:
                pass

        # Run tools
        step_run.tool_results = self._run_tools(task, state, step, resp, parsed)

        # Verify
        verifier = self.verifiers.get(step.verifier or "schema")
        if verifier is None:
            step_run.verification = VerificationResult(passed=False, reason=f"Verifier not found: {step.verifier}")
            return False, step_run

        verification = verifier.verify(task, step, state, parsed or step_run.model_output,
                                        step_run.tool_results, output_schema)
        step_run.verification = verification
        self._emit(Event(id=_eid(), task_id=task.id, type=f"verifier.{'passed' if verification.passed else 'failed'}"))
        return verification.passed, step_run

    def _run_tools(self, task, state, step, model_response, parsed_output):
        results = []
        tctx = ToolContext(task=task, state=state, working_dir=task.inputs.get("repo_path"))
        for name in step.allowed_tools:
            tool = self.tools.get(name)
            if tool is None:
                results.append(ToolResult(ok=False, error=f"Tool not found: {name}"))
                continue
            self._emit(Event(id=_eid(), task_id=task.id, type="tool.called",
                              payload={"tool": name}))
            inp = tool.build_input(task.inputs, parsed_output or model_response)
            if inp is None:
                results.append(ToolResult(ok=False, error=f"Could not build input for {name}"))
                continue
            results.append(tool.run(inp, tctx))
        return results

    def _emit(self, event):
        self.events.write(event)


def _eid():
    return uuid.uuid4().hex[:12]
```

- [ ] **Step 4: Run test (expect PASS)**

```bash
uv run pytest tests/unit/test_runtime.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/core/runtime.py tests/unit/test_runtime.py
git commit -m "feat(runtime): add AgentRuntime with full step execution loop — complete Phase 4"
```

---

## Phase 5: Code Debug Skill

### Task 5.1: Create Pydantic schemas

**Files:**
- Create: `small_agent/skills/code_debug/__init__.py`
- Create: `small_agent/skills/code_debug/schemas.py`
- Create: `tests/unit/test_code_debug_schemas.py`

- [ ] **Step 1: Write test for all schemas**

```python
"""Tests for code_debug Pydantic schemas."""
from small_agent.skills.code_debug.schemas import (
    ParsedError, RepoMap, RetrievedContext,
    DebugHypothesis, DebugHypotheses, HypothesisInspection,
    PatchProposal, FinalDebugReport,
)

class TestParsedError:
    def test_valid(self):
        pe = ParsedError(error_type="TypeError", error_message="bad arg",
                         stack_trace=["line 1", "line 2"],
                         suspect_files=["main.py"], suspect_symbols=["add"],
                         confidence=0.9)
        assert pe.error_type == "TypeError"
        assert len(pe.stack_trace) == 2
        assert pe.confidence == 0.9

    def test_defaults(self):
        pe = ParsedError(error_type="ValueError", error_message="oops",
                         stack_trace=[], suspect_files=[], suspect_symbols=[])
        assert pe.confidence == 0.5  # default


class TestRepoMap:
    def test_valid(self):
        rm = RepoMap(root="/repo", languages=["Python"], frameworks=["none"],
                     important_files=[], source_files=["main.py"],
                     test_files=[], config_files=[], notes="small project")
        assert rm.root == "/repo"


class TestDebugHypotheses:
    def test_list_of_2(self):
        dh = DebugHypotheses(hypotheses=[
            DebugHypothesis(title="root cause A", explanation="...", evidence_ids=[],
                            suspect_files=[], confidence=0.8, next_actions=[]),
            DebugHypothesis(title="root cause B", explanation="...", evidence_ids=[],
                            suspect_files=[], confidence=0.3, next_actions=[]),
        ])
        assert len(dh.hypotheses) == 2
        assert dh.hypotheses[0].confidence > dh.hypotheses[1].confidence


class TestHypothesisInspection:
    def test_risk_levels(self):
        for level in ["low", "medium", "high"]:
            hi = HypothesisInspection(hypothesis_title="x", enough_evidence=True,
                                       required_files=[], patch_strategy="simple",
                                       risk_level=level, reason="ok")
            assert hi.risk_level == level


class TestPatchProposal:
    def test_valid(self):
        pp = PatchProposal(summary="fix arg count", rationale="add(1) → add(1,2)",
                           files_changed=["main.py"], unified_diff="--- a\n+++ b\n@@ -1 +1 @@",
                           risk_level="low", verification_command="python main.py")
        assert "---" in pp.unified_diff


class TestFinalDebugReport:
    def test_valid(self):
        fdr = FinalDebugReport(root_cause="missing arg", changed_files=["main.py"],
                               patch_summary="added default", verification_command="python main.py",
                               verification_passed=True, verification_output_summary="ok",
                               remaining_risks=[], next_steps=[])
        assert fdr.verification_passed is True
```

- [ ] **Step 2: Run test (expect FAIL)**

```bash
uv run pytest tests/unit/test_code_debug_schemas.py -v
```

- [ ] **Step 3: Implement schemas**

```python
"""Code Debug Skill — Pydantic output schemas for each workflow step."""
from typing import Literal
from pydantic import BaseModel, Field


class ParsedError(BaseModel):
    error_type: str
    error_message: str
    stack_trace: list[str] = Field(default_factory=list)
    suspect_files: list[str] = Field(default_factory=list)
    suspect_symbols: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class RepoMap(BaseModel):
    root: str
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    important_files: list[str] = Field(default_factory=list)
    source_files: list[str] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    config_files: list[str] = Field(default_factory=list)
    notes: str = ""


class RetrievedContext(BaseModel):
    evidence_ids: list[str] = Field(default_factory=list)
    relevant_files: list[str] = Field(default_factory=list)
    summary: str = ""
    missing_context: list[str] = Field(default_factory=list)


class DebugHypothesis(BaseModel):
    title: str
    explanation: str
    evidence_ids: list[str] = Field(default_factory=list)
    suspect_files: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    next_actions: list[str] = Field(default_factory=list)


class DebugHypotheses(BaseModel):
    hypotheses: list[DebugHypothesis] = Field(default_factory=list)


class HypothesisInspection(BaseModel):
    hypothesis_title: str
    enough_evidence: bool
    required_files: list[str] = Field(default_factory=list)
    patch_strategy: str = ""
    risk_level: Literal["low", "medium", "high"]
    reason: str = ""


class PatchProposal(BaseModel):
    summary: str
    rationale: str
    files_changed: list[str] = Field(default_factory=list)
    unified_diff: str
    risk_level: Literal["low", "medium", "high"]
    verification_command: str


class FinalDebugReport(BaseModel):
    root_cause: str
    changed_files: list[str] = Field(default_factory=list)
    patch_summary: str = ""
    verification_command: str = ""
    verification_passed: bool
    verification_output_summary: str = ""
    remaining_risks: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Run tests (expect PASS)**

```bash
uv run pytest tests/unit/test_code_debug_schemas.py -v
```

- [ ] **Step 5: Commit**

```bash
git add small_agent/skills/code_debug/ small_agent/skills/__init__.py tests/unit/test_code_debug_schemas.py
git commit -m "feat(code_debug): add Pydantic schemas for all 10 workflow steps"
```

---

### Task 5.2: Create workflow.yaml + 9 prompt templates

**Files:**
- Create: `small_agent/skills/code_debug/workflow.yaml`
- Create: `small_agent/skills/code_debug/prompts/*.md` (9 files)

- [ ] **Step 1: Write workflow.yaml**

```yaml
id: code_debug_v1
task_type: code_debug
description: Debug a local code repository using a verification-first workflow.
steps:
  - id: collect_runtime_error
    name: collect_runtime_error
    goal: Run the command to collect stdout and stderr if error_log is not pre-supplied.
    prompt_template: collect_runtime_error.md
    allowed_tools: [run_shell]
    verifier: tool_result
    max_retries: 1

  - id: parse_error
    name: parse_error
    goal: Parse runtime error into structured error information.
    prompt_template: parse_error.md
    output_schema: ParsedError
    verifier: schema
    max_retries: 2

  - id: build_repo_map
    name: build_repo_map
    goal: Build a lightweight repository map of languages, configs, source files.
    prompt_template: build_repo_map.md
    allowed_tools: [list_files, read_file]
    output_schema: RepoMap
    verifier: schema
    max_retries: 1

  - id: retrieve_context
    name: retrieve_context
    goal: Retrieve code snippets relevant to the parsed error and suspects.
    prompt_template: retrieve_context.md
    allowed_tools: [search_code, read_file]
    output_schema: RetrievedContext
    verifier: schema
    max_retries: 2

  - id: generate_hypotheses
    name: generate_hypotheses
    goal: Generate 1 to 3 ranked root-cause hypotheses grounded in evidence.
    prompt_template: generate_hypotheses.md
    output_schema: DebugHypotheses
    verifier: schema
    max_retries: 2

  - id: inspect_hypothesis
    name: inspect_hypothesis
    goal: Inspect the top hypothesis and decide if evidence is sufficient to patch.
    prompt_template: inspect_hypothesis.md
    allowed_tools: [read_file, search_code]
    output_schema: HypothesisInspection
    verifier: schema
    max_retries: 2

  - id: propose_patch
    name: propose_patch
    goal: Propose a minimal unified diff patch.
    prompt_template: propose_patch.md
    output_schema: PatchProposal
    verifier: schema
    max_retries: 2

  - id: apply_patch
    name: apply_patch
    goal: Apply the proposed patch to the repository.
    prompt_template: apply_patch.md
    allowed_tools: [apply_patch]
    verifier: patch_applies
    max_retries: 2

  - id: verify_fix
    name: verify_fix
    goal: Run verification command to check if the issue is fixed.
    prompt_template: verify_fix.md
    allowed_tools: [run_shell]
    verifier: command_success
    max_retries: 1

  - id: final_report
    name: final_report
    goal: Produce a final debugging report.
    prompt_template: final_report.md
    allowed_tools: [git_diff]
    output_schema: FinalDebugReport
    verifier: schema
    max_retries: 1
```

- [ ] **Step 2: Write all 9 prompt templates**

Each prompt should be concise, small-model-friendly, with clear rules and expected output schema.

**`prompts/collect_runtime_error.md`:**
```markdown
# Role
You are a debugging assistant. This step collects runtime error output.

# Rules
- Do not propose a fix yet.
- Only run the command and report its output.
- If the command succeeds (exit 0), report that — the task may be unnecessary.

# Action
Run this command and capture stdout + stderr:

{{ run_command }}

# Output
Report the command output. Include return_code, stdout, and stderr clearly.
```

**`prompts/parse_error.md`:**
```markdown
# Role
You are a precise debugging assistant.

# Current Step
Parse the runtime error into structured information.

# Rules
- Do NOT propose a fix.
- Do NOT modify files.
- Only extract what the error log actually shows.
- Unknown fields → empty list or low confidence.

# Input
Error log: {{ error_log }}

# Required Output
Return a ParsedError JSON object with: error_type, error_message, stack_trace (list of strings), suspect_files (list), suspect_symbols (list), confidence (0.0-1.0).
```

**`prompts/build_repo_map.md`:**
```markdown
# Role
You are a codebase analyst.

# Current Step
Build a lightweight repository structure map.

# Rules
- List key source files, config files, and test files.
- Identify programming languages and frameworks used.
- Do NOT read every file — use list_files to discover structure, then read key config files.

# Input
Repo path: {{ repo_path }}

# Tools available
- list_files: discover directory structure
- read_file: inspect config files (setup.py, package.json, etc.)

# Required Output
Return a RepoMap JSON object with: root, languages, frameworks, important_files, source_files, test_files, config_files, notes.
```

**`prompts/retrieve_context.md`:**
```markdown
# Role
You are a code search specialist.

# Current Step
Find code snippets relevant to the parsed error.

# Rules
- Search for suspect symbols and files from the parsed error.
- Use the error stack trace to guide your search.
- Do NOT propose a fix.

# Input
Parsed error: {{ parsed_error }}
Repo map: {{ repo_map }}

# Tools
- search_code: find references to symbols/files
- read_file: read specific files found by search

# Required Output
Return a RetrievedContext JSON with: evidence_ids, relevant_files, summary, missing_context.
```

**`prompts/generate_hypotheses.md`:**
```markdown
# Role
You are a debugging expert.

# Current Step
Generate 1 to 3 ranked root-cause hypotheses.

# Rules
- Each hypothesis MUST cite specific evidence (file + line or error log excerpt).
- Rank by confidence — most likely first.
- Do NOT propose a patch — only identify causes.

# Input
User goal: {{ task.user_goal }}
Parsed error: {{ parsed_error }}
Retrieved context: {{ retrieved_context }}
Evidence: {{ evidence_summary }}

# Required Output
Return a DebugHypotheses JSON with a "hypotheses" list. Each hypothesis has: title, explanation, evidence_ids, suspect_files, confidence, next_actions.
```

**`prompts/inspect_hypothesis.md`:**
```markdown
# Role
You are a debugging expert.

# Current Step
Inspect the top-ranked hypothesis and decide if there is enough evidence to propose a patch.

# Rules
- If evidence is insufficient, state what files you still need to read.
- Be honest: if you are not confident, say so.
- Do NOT write a patch yet.

# Input
Top hypothesis: {{ top_hypothesis }}
Evidence: {{ evidence_summary }}

# Required Output
Return a HypothesisInspection JSON with: hypothesis_title, enough_evidence (bool), required_files, patch_strategy, risk_level (low/medium/high), reason.
```

**`prompts/propose_patch.md`:**
```markdown
# Role
You are a surgical code patcher.

# Current Step
Propose a minimal unified diff patch.

# Rules
- Minimal change only — fix the bug, change nothing else.
- Output a valid unified diff.
- Specify the verification command to confirm the fix.
- No explanatory prose beyond rationale.

# Input
Hypothesis: {{ inspected_hypothesis }}
Relevant file contents: {{ file_contents }}

# Required Output
Return a PatchProposal JSON with: summary, rationale, files_changed, unified_diff, risk_level, verification_command.
```

**`prompts/apply_patch.md`:**
```markdown
# Role
You apply the patch to the repository.

# Current Step
Apply the proposed patch using the apply_patch tool.

# Rules
- Use the apply_patch tool with the patch content from the previous step.
- Report success or failure clearly.

# Input
Patch content: {{ patch_content }}
Target repo: {{ repo_path }}
```

**`prompts/verify_fix.md`:**
```markdown
# Role
You verify the fix works.

# Current Step
Run the verification command and check the result.

# Rules
- Run the exact verification command from the PatchProposal.
- Report return_code, stdout, and stderr.
- If verification fails, report what went wrong.

# Input
Verification command: {{ verification_command }}
Repo path: {{ repo_path }}

# Tools
- run_shell: execute the verification command
```

**`prompts/final_report.md`:**
```markdown
# Role
You summarize the debugging session.

# Current Step
Produce a final report of what was done, what was found, and what was changed.

# Rules
- Be factual — only report what actually happened.
- Include the git diff of changes.
- Note any remaining risks or follow-up actions.

# Input
Task: {{ task.user_goal }}
Root cause: {{ root_cause }}
Patch applied: {{ patch_summary }}
Verification result: {{ verification_result }}
Git diff: {{ git_diff }}

# Required Output
Return a FinalDebugReport JSON with: root_cause, changed_files, patch_summary, verification_command, verification_passed, verification_output_summary, remaining_risks, next_steps.
```

- [ ] **Step 3: Commit**

```bash
git add small_agent/skills/code_debug/workflow.yaml small_agent/skills/code_debug/prompts/
git commit -m "feat(code_debug): add workflow.yaml and 9 prompt templates"
```

---

### Task 5.3: Implement CodeDebugSkill + domain verifiers

**Files:**
- Create: `small_agent/skills/code_debug/verifiers.py`
- Create: `small_agent/skills/code_debug/skill.py`

- [ ] **Step 1: Implement domain verifiers**

```python
"""Code Debug domain verifiers."""
from small_agent.core.verifier import Verifier, VerificationResult
from small_agent.core.tool import ToolResult


class PatchAppliesVerifier(Verifier):
    """Verifies a patch was successfully applied to the repo."""
    name = "patch_applies"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if not tool_results:
            return VerificationResult(passed=False, reason="No tool results for patch apply")
        patch_result = None
        for tr in tool_results:
            if tr.metadata.get("patch_applied"):
                patch_result = tr; break
        if patch_result and patch_result.ok:
            return VerificationResult(passed=True, reason="Patch applied successfully")
        return VerificationResult(passed=False, reason="Patch did not apply",
                                   retryable=True, feedback="Check patch content matches current file state")


class CommandSuccessVerifier(Verifier):
    """Verifies a shell command returned exit code 0."""
    name = "command_success"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        for tr in tool_results:
            if isinstance(tr.data, dict) and "return_code" in tr.data:
                rc = tr.data["return_code"]
                if rc == 0:
                    return VerificationResult(passed=True, reason="Command succeeded")
                return VerificationResult(passed=False,
                    reason=f"Command failed with exit code {rc}",
                    retryable=True, feedback=tr.data.get("stderr", ""))
        return VerificationResult(passed=False, reason="No shell command result found")
```

- [ ] **Step 2: Implement CodeDebugSkill**

```python
"""CodeDebugSkill — the first MVP skill pack."""
from pathlib import Path
from small_agent.core.skill import Skill
from small_agent.core.task import Task
from small_agent.core.workflow import Workflow
from small_agent.core.step import Step
from small_agent.core.context import ContextProvider, ContextBuilder
from small_agent.core.verifier import Verifier
from small_agent.skills.code_debug.schemas import (
    ParsedError, RepoMap, RetrievedContext,
    DebugHypotheses, HypothesisInspection,
    PatchProposal, FinalDebugReport,
)
from small_agent.skills.code_debug.verifiers import (
    PatchAppliesVerifier, CommandSuccessVerifier,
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
```

- [ ] **Step 3: Verify imports**

```bash
uv run python -c "
from small_agent.skills.code_debug.skill import CodeDebugSkill
from small_agent.core.task import Task
from datetime import datetime
skill = CodeDebugSkill()
wf = skill.get_workflow(Task(id='t', type='code_debug', user_goal='fix', inputs={}, created_at=datetime.now()))
print(f'Workflow: {wf.id}, {len(wf.steps)} steps')
for s in wf.steps:
    print(f'  {s.id}: verifier={s.verifier}, tools={s.allowed_tools}')
"
```

Expected: 10 steps listed.

- [ ] **Step 4: Commit**

```bash
git add small_agent/skills/code_debug/verifiers.py small_agent/skills/code_debug/skill.py
git commit -m "feat(code_debug): add CodeDebugSkill, domain verifiers — complete Phase 5"
```

---

## Phase 6: CLI

### Task 6.1: Implement CLI renderer + debug command

**Files:**
- Create: `small_agent/apps/cli_render.py`
- Create: `small_agent/apps/cli.py`

- [ ] **Step 1: Implement Rich renderer**

```python
"""Rich terminal rendering for the small-agent CLI."""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.text import Text

console = Console()


def render_step_start(step_name: str, step_goal: str, attempt: int, max_retries: int):
    console.print(Panel(f"[bold blue]Step: {step_name}[/bold blue]\n"
                        f"Goal: {step_goal}\n"
                        f"Attempt: {attempt}/{max_retries + 1}",
                        title="Executing"))

def render_tool_call(tool_name: str, ok: bool, summary: str = ""):
    color = "green" if ok else "red"
    console.print(f"  [{color}]Tool: {tool_name}[/{color}] {'✓' if ok else '✗'} {summary}")

def render_verification(passed: bool, reason: str):
    color = "green" if passed else "red"
    symbol = "✓" if passed else "✗"
    console.print(f"  [{color}]Verify: {symbol} {reason}[/{color}]")

def render_step_complete(step_name: str, passed: bool, attempt: int):
    color = "green" if passed else "yellow"
    console.print(f"  [{color}]Step '{step_name}' {'passed' if passed else 'retrying'} (attempt {attempt})[/{color}]")

def render_progress(current: int, total: int, step_name: str):
    console.print(f"[dim][{current}/{total}] {step_name}[/dim]")

def render_task_result(status: str, summary: str):
    color = "green" if status == "completed" else "red"
    console.print(Panel(summary, title=f"[{color}]Task {status}[/{color}]"))

def render_patch(diff: str):
    if diff.strip():
        console.print(Panel(Syntax(diff, "diff", theme="monokai"), title="Patch"))

def render_report(report: dict):
    table = Table(title="Debug Report")
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    for k, v in report.items():
        if isinstance(v, list):
            v = ", ".join(str(x) for x in v)
        elif isinstance(v, bool):
            v = "✓" if v else "✗"
        table.add_row(k, str(v))
    console.print(table)
```

- [ ] **Step 2: Implement CLI debug command**

```python
"""CLI entry point — parameter parsing only, no business logic."""
from pathlib import Path
from datetime import datetime
import uuid
from typing import Optional
import typer

from small_agent.core.task import Task
from small_agent.core.registry import (
    ToolRegistry, VerifierRegistry, SkillRegistry, ModelRegistry,
)
from small_agent.core.recovery import SimpleRecoveryPolicy
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier
from small_agent.adapters.tools.filesystem import ListFilesTool, ReadFileTool
from small_agent.adapters.tools.shell import RunShellTool
from small_agent.adapters.tools.search import SearchCodeTool
from small_agent.adapters.tools.patch import ApplyPatchTool
from small_agent.adapters.tools.git import GitDiffTool
from small_agent.adapters.models.dummy import DummyModelClient
from small_agent.adapters.storage.jsonl_event_store import JSONLEventStore
from small_agent.skills.code_debug.skill import CodeDebugSkill
from small_agent.core.runtime import AgentRuntime
from small_agent.apps.cli_render import (
    render_step_start, render_tool_call, render_verification,
    render_step_complete, render_progress, render_task_result,
    render_patch, render_report, console,
)

app = typer.Typer(help="small-agent: Small-model Agent Runtime CLI")


@app.command()
def debug(
    repo_path: Path = typer.Argument(..., help="Path to the repository to debug"),
    run: str = typer.Option(..., "--run", help="Command to run (e.g. 'python main.py')"),
    goal: str = typer.Option("Fix the runtime error with minimal changes.", "--goal"),
    error_log: Optional[Path] = typer.Option(None, "--error-log"),
    model: str = typer.Option("dummy", "--model"),
    max_retries: Optional[int] = typer.Option(None, "--max-retries"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    apply: bool = typer.Option(True, "--apply"),
):
    """Debug a repository by running a command, diagnosing errors, and proposing a fix."""
    repo_path = repo_path.resolve()
    if not repo_path.exists():
        console.print(f"[red]Error: path '{repo_path}' does not exist.[/red]")
        raise typer.Exit(code=1)

    console.print(f"[bold]small-agent debug[/bold]")
    console.print(f"  Repo: {repo_path}")
    console.print(f"  Run:  {run}")

    # Assemble task
    task = Task(
        id=f"debug-{uuid.uuid4().hex[:8]}",
        type="code_debug",
        user_goal=goal,
        inputs={
            "repo_path": str(repo_path),
            "run_command": run,
            "error_log": str(error_log) if error_log else None,
            "apply": apply,
            "dry_run": dry_run,
        },
        constraints=["minimal change", "do not refactor"],
        success_criteria=["locate root cause", "generate patch", "verify fix"],
        created_at=datetime.now(),
    )

    # Setup registries
    tools = ToolRegistry()
    tools.register(ListFilesTool())
    tools.register(ReadFileTool())
    tools.register(RunShellTool())
    tools.register(SearchCodeTool())
    tools.register(ApplyPatchTool())
    tools.register(GitDiffTool())

    verifiers = VerifierRegistry()
    verifiers.register(SchemaVerifier())
    verifiers.register(ToolResultVerifier())

    skill = CodeDebugSkill()
    for v in skill.get_verifiers():
        verifiers.register(v)

    skills = SkillRegistry()
    skills.register(skill)

    models = ModelRegistry()
    models.register(DummyModelClient())

    trace_dir = repo_path / ".small_agent" / "traces"
    events = JSONLEventStore(trace_dir)

    runtime = AgentRuntime(tools, verifiers, skills, models, events, SimpleRecoveryPolicy(), model)

    # Run
    console.print()
    result = runtime.run(task)

    # Render
    console.print()
    for i, sr in enumerate(result.state.step_runs):
        console.print(f"[dim]Step '{sr.step_id}' attempt {sr.attempt}: verification={sr.verification.passed if sr.verification else '?'}[/dim]")

    render_task_result(result.status, result.summary)

    # Show artifacts
    for a in result.artifacts:
        if a.type == "patch" and a.content:
            render_patch(a.content)

    if result.status == "completed":
        final = next((sr.model_output for sr in result.state.step_runs
                      if sr.step_id == "final_report" and sr.model_output), None)
        if final and final.get("parsed"):
            render_report(final["parsed"])
        console.print(f"\n[dim]Trace: {trace_dir / task.id}.jsonl[/dim]")


if __name__ == "__main__":
    app()
```

- [ ] **Step 3: Verify CLI works**

```bash
uv run small-agent --help
```

Expected: help text with `debug` command listed.

- [ ] **Step 4: Commit**

```bash
git add small_agent/apps/cli.py small_agent/apps/cli_render.py
git commit -m "feat(cli): add Typer debug command with Rich rendering — complete Phase 6"
```

---

## Phase 7: Tests + README

### Task 7.1: Create test fixture (simple_bug_project)

**Files:**
- Create: `tests/fixtures/simple_bug_project/main.py`

- [ ] **Step 1: Write buggy main.py**

```python
def add(a, b):
    return a + b

print(add(1))
```

- [ ] **Step 2: Commit**

```bash
git add tests/fixtures/simple_bug_project/main.py
git commit -m "test(fixtures): add simple_bug_project with TypeError bug"
```

---

### Task 7.2: Run full test suite + lint

**Files:**
- (none — verification only)

- [ ] **Step 1: Run all tests**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 2: Run lint**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run ruff check . --fix
```

Expected: no errors, or fix any auto-fixable issues.

- [ ] **Step 3: Smoke test the CLI with the fixture**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run small-agent debug tests/fixtures/simple_bug_project --run "python main.py"
```

Expected: CLI runs the full 10-step workflow to completion (with dummy model).

- [ ] **Step 4: Commit any lint fixes**

```bash
git add -A && git commit -m "chore: lint fixes after full test suite run"
```

---

### Task 7.3: Write README.md

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README**

```markdown
# small-agent

面向小模型的 Agent Runtime CLI。通过工作流约束、上下文管理、工具路由、验证闭环和状态管理，让小模型稳定执行多步骤、长上下文、可验证任务。

## 核心思想

> 小模型只做局部判断，系统负责流程、状态、上下文、工具和验证。

## 架构

```
apps/cli.py          ← CLI 入口，只做参数解析和 Rich 渲染
skills/code_debug/   ← 技能包：workflow.yaml + schemas + prompts + verifiers
adapters/            ← 实现 core 接口：models/、tools/、storage/
core/                ← 通用 Runtime，零领域知识
```

**关键边界**：
- `core/` 不依赖 `skills/`，不出现具体业务逻辑
- Runtime 只执行 Workflow，不关心任务类型
- 工具错误统一转 `ToolResult(ok=False)`，不抛异常

## 快速开始

```bash
# 安装
uv sync

# 运行调试
uv run small-agent debug ./my_project --run "python main.py"

# 带错误日志
uv run small-agent debug ./my_project --run "python main.py" --error-log error.log

# 仅诊断不修改
uv run small-agent debug ./my_project --run "python main.py" --dry-run --no-apply
```

## 目录结构

```
small_agent/
├── core/           # 通用 Runtime（14 个模块）
├── adapters/       # 模型、工具、存储实现
│   ├── models/     # DummyModelClient, OpenAICompatibleModelClient
│   ├── tools/      # ListFiles, ReadFile, RunShell, SearchCode, ApplyPatch, GitDiff
│   └── storage/    # JSONLEventStore
├── skills/         # 技能包（可扩展）
│   └── code_debug/ # 代码调试 Skill（10 步 workflow）
├── apps/           # CLI 入口
│   ├── cli.py      # Typer 命令
│   └── cli_render.py  # Rich 渲染
└── tests/          # 测试
```

## 如何新增 Skill

1. 在 `skills/` 下创建目录（如 `rag_qa/`）
2. 实现 `skill.py`（继承 `Skill`）
3. 提供 `workflow.yaml`、`schemas.py`、`prompts/`、可选的 `verifiers.py`
4. 在 CLI 中注册新命令，设置 task.type 为新类型

无需修改 `core/` 一行代码。

## 如何新增 Tool

1. 在 `adapters/tools/` 创建新文件
2. 继承 `Tool`，实现 `run(input, context) -> ToolResult`
3. 在 CLI 初始化时注册到 `ToolRegistry`

## 如何新增 Verifier

1. 继承 `Verifier`，实现 `verify() -> VerificationResult`
2. 通用 verifier 放 `core/verifier.py`
3. 领域 verifier 放 skill 目录
4. 注册到 `VerifierRegistry`

## MVP 限制

- **Model**: 仅 DummyModelClient（返回合成数据），OpenAI adapter 为骨架
- **Storage**: JSONL trace + 内存状态，无 SQLite
- **Skills**: 仅 code_debug，无多 skill 动态加载
- **Safety**: shell 基础危险命令拦截，不保证完整沙箱
- **Patch**: 依赖系统 `patch` 命令或简单行替换，不处理复杂 diff

## 开发

```bash
uv sync                    # 安装依赖
uv run pytest              # 运行测试
uv run ruff check .        # lint
uv run ruff format .       # 格式化
uv run small-agent --help  # CLI 帮助
```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with architecture, quickstart, extensibility guide"
```

---

### Task 7.4: Final E2E validation

**Files:**
- (none — verification only)

- [ ] **Step 1: Full test suite**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 2: CLI E2E smoke test**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run small-agent debug tests/fixtures/simple_bug_project --run "python main.py" 2>&1 | head -60
```

Expected: 10-step workflow executes, TaskResult shows `completed`.

- [ ] **Step 3: Ruff lint check**

```bash
cd /home/starry/Project/Monorepo/Scaffold_Agent && uv run ruff check .
```

Expected: no errors.

- [ ] **Step 4: Final commit**

```bash
git add -A && git commit -m "chore: final validation — all tests pass, lint clean"
```

---

## Self-Review Checklist

1. **Spec coverage**: All 7 phases covered. All data models, tools, verifiers, runtime, skill, CLI, tests, and README tasks present.
2. **No placeholders**: Every task has complete code. No TBD/TODO.
3. **Type consistency**: `Tool.build_input`, `Skill.get_output_schema`, `Verifier.verify(output_schema=...)` — names consistent across core definitions, runtime usage, and tests.
4. **Architecture boundaries**: `core/runtime.py` uses `skill.resolve(task.type)` — no `if task.type == "code_debug"`. CLI assembles registries but delegates to runtime.
