# small-agent：面向小模型的 Agent Runtime 设计文档

## 1. 项目定位

`small-agent` 是一个面向小模型的 Agent Runtime CLI，通过工程化机制弥补小模型推理能力弱、上下文短、工具调用不稳定、长任务易跑偏等问题。

**核心思想**：小模型只做局部判断，系统负责流程、状态、上下文、工具和验证。

**MVP**：代码调试 Agent，CLI 形式运行：`small-agent debug ./repo --run "python main.py"`

## 2. 核心机制

| 机制 | 说明 |
|------|------|
| Workflow-first | 用明确工作流约束任务执行，不让小模型自由规划 |
| Step-based execution | 复杂任务拆成多个可验证的小步骤 |
| Typed state | 结构化 TaskState 承载长任务上下文 |
| Context management | 每步只给必要上下文，避免上下文爆炸 |
| Tool routing | 工具调用由系统路由和参数校验，不完全交给模型 |
| Verification-first | 每步执行后必须验证，不允许模型自评 |
| Recovery policy | 失败后根据失败类型进行可控恢复 |
| Skill pack | Runtime 不绑定具体任务，能力由 Skill Pack 提供 |

## 3. 技术栈

- Python 3.11+，`uv` 管理依赖
- Typer（CLI）、Rich（终端渲染）、Pydantic v2（数据模型）
- PyYAML（workflow 配置）、pytest（测试）、Ruff（lint/format）
- MVP 阶段：JSONL 存 trace，内存 + JSON 存状态

**禁止引入**：LangChain、AutoGen、CrewAI、FastAPI、Textual、Celery、Redis、Postgres、Web UI

## 4. 目录结构

```
small_agent/
├── core/                    # 通用 Runtime，零领域知识
│   ├── __init__.py
│   ├── runtime.py           # AgentRuntime 主循环
│   ├── task.py              # Task 模型
│   ├── workflow.py          # Workflow 模型 + YAML loader
│   ├── step.py              # Step 模型
│   ├── state.py             # TaskState / StepRun / Evidence / Artifact
│   ├── context.py           # ContextBuilder + ContextProvider
│   ├── tool.py              # Tool 协议 + ToolContext / ToolResult
│   ├── verifier.py          # Verifier 协议 + VerificationResult
│   ├── model.py             # ModelClient 接口 + Message / ModelResponse
│   ├── skill.py             # Skill 抽象
│   ├── registry.py          # Tool/Verifier/Skill/Model 注册中心
│   ├── recovery.py          # RecoveryPolicy
│   ├── artifact.py          # Artifact 模型（供 state 引用）
│   └── events.py            # Event 模型 + EventStore
│
├── adapters/                # 实现 core 接口
│   ├── models/
│   │   ├── openai_compatible.py   # OpenAI-compatible API adapter
│   │   └── dummy.py              # Dummy 模型（测试用）
│   ├── tools/
│   │   ├── filesystem.py    # ListFiles / ReadFile
│   │   ├── shell.py         # RunShell
│   │   ├── search.py        # SearchCode
│   │   ├── patch.py         # ApplyPatch
│   │   └── git.py          # GitDiff
│   └── storage/
│       ├── jsonl_event_store.py   # JSONL trace 存储
│       └── sqlite_state_store.py  # SQLite 骨架（Phase 2+）
│
├── skills/                   # 技能包（可扩展）
│   └── code_debug/
│       ├── skill.py         # CodeDebugSkill
│       ├── schemas.py       # Pydantic schemas（ParsedError, PatchProposal...）
│       ├── verifiers.py     # 领域 Verifier（CommandSuccess 等）
│       ├── workflow.yaml    # 工作流定义
│       └── prompts/         # 每步对应的 prompt 模板
│           ├── collect_runtime_error.md
│           ├── parse_error.md
│           ├── build_repo_map.md
│           ├── retrieve_context.md
│           ├── generate_hypotheses.md
│           ├── inspect_hypothesis.md
│           ├── propose_patch.md
│           ├── verify_fix.md
│           └── final_report.md
│
├── apps/                     # CLI 入口
│   ├── cli.py               # Typer 命令定义
│   └── cli_render.py        # Rich 渲染
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│       └── simple_bug_project/   # 测试用 Python bug 项目
│
├── pyproject.toml
├── README.md
└── .gitignore
```

## 5. 架构分层与边界

```
┌─────────────────────────────────────────────┐
│  apps/cli.py          ← 参数解析 + 渲染     │
├─────────────────────────────────────────────┤
│  skills/code_debug/   ← 领域知识 + 流程定义 │
├─────────────────────────────────────────────┤
│  adapters/            ← 实现 core 接口      │
├─────────────────────────────────────────────┤
│  core/                ← 通用 Runtime        │
└─────────────────────────────────────────────┘
```

**硬性规则**：

1. `core/` 不允许依赖 `skills/`
2. `core/` 不允许出现 `code_debug`、`pytest`、`traceback` 等具体业务逻辑
3. `core/` 不允许出现 `if task.type == "code_debug"` 等类型判断
4. `skills/` 可以依赖 `core/`
5. `adapters/` 实现 `core/` 中定义的接口
6. `apps/` 只负责 CLI 参数解析和结果渲染，不写业务逻辑
7. Runtime 只执行 Workflow，不知道具体任务细节

## 6. 核心数据模型

### 6.1 Task（`core/task.py`）

通用任务对象，不绑定具体任务类型。

```python
class Task(BaseModel):
    id: str
    type: str
    user_goal: str
    inputs: dict[str, Any]
    constraints: list[str] = []
    success_criteria: list[str] = []
    metadata: dict[str, Any] = {}
    created_at: datetime
```

### 6.2 Workflow + Step（`core/workflow.py`、`core/step.py`）

Step 是最小执行单元，Workflow 编排步骤。通过 YAML 文件定义，PyYAML 加载后转为 Pydantic 模型。

```python
class Step(BaseModel):
    id: str
    name: str
    goal: str
    prompt_template: str | None = None
    input_keys: list[str] = []
    output_schema: str | None = None
    allowed_tools: list[str] = []
    verifier: str | None = None
    max_retries: int = 1
    on_failure: dict[str, Any] = {}

class Workflow(BaseModel):
    id: str
    task_type: str
    description: str | None = None
    steps: list[Step]
```

### 6.3 TaskState（`core/state.py`）

小模型长任务的外部记忆。

```python
class TaskState(BaseModel):
    task_id: str
    status: Literal["created", "running", "failed", "completed"]
    current_step_id: str | None = None
    step_runs: list[StepRun] = []
    evidence: list[Evidence] = []
    artifacts: list[Artifact] = []
    hypotheses: list[Hypothesis] = []
    failures: list[FailureRecord] = []
    summary: str = ""
    metadata: dict[str, Any] = {}
```

### 6.4 Tool（`core/tool.py`）

工具协议，所有工具实现此接口。

```python
class Tool(ABC):
    name: str
    description: str
    input_schema: type[BaseModel]
    output_schema: type[BaseModel] | None = None

    @abstractmethod
    def run(self, input: BaseModel, context: ToolContext) -> ToolResult: ...

class ToolResult(BaseModel):
    ok: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    artifacts: list[str] = []
    metadata: dict[str, Any] = {}
```

### 6.5 Verifier（`core/verifier.py`）

验证协议，决定当前 Step 是否可信。**不允许模型自评**，能做工具验证的地方必须用工具验证。

```python
class Verifier(ABC):
    name: str

    @abstractmethod
    def verify(self, task, step, state, model_output, tool_results) -> VerificationResult: ...

class VerificationResult(BaseModel):
    passed: bool
    score: float = 1.0
    reason: str = ""
    retryable: bool = True
    feedback: str | None = None
    metadata: dict[str, Any] = {}
```

### 6.6 ModelClient（`core/model.py`）

模型适配接口，Runtime 只依赖此接口，不绑定具体模型供应商。

```python
class ModelClient(ABC):
    @abstractmethod
    def generate(
        self,
        messages: list[Message],
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> ModelResponse: ...
```

### 6.7 Skill（`core/skill.py`）

Skill 抽象，封装任务领域知识。

```python
class Skill(ABC):
    name: str
    task_types: list[str]

    @abstractmethod
    def get_workflow(self, task: Task) -> Workflow: ...
    @abstractmethod
    def get_context_providers(self) -> list[ContextProvider]: ...
    @abstractmethod
    def get_verifiers(self) -> list[Verifier]: ...
    @abstractmethod
    def get_prompt(self, step: Step) -> str | None: ...
```

## 7. AgentRuntime 主循环

文件：`core/runtime.py`

```
AgentRuntime.run(task) → TaskResult
  1. 根据 task.type 从 SkillRegistry 解析 Skill
  2. 从 Skill 获取 Workflow
  3. 创建 TaskState(status=running)
  4. for each step in workflow.steps:
       for attempt in 1..step.max_retries+1:
         a. 构造上下文 (ContextBuilder)
         b. 调用模型 (ModelClient.generate)
         c. 解析模型输出 (response_schema.model_validate_json)
         d. 执行工具调用 (ToolRegistry → tool.run)
         e. 调用 verifier (VerifierRegistry → verify)
         f. 写入 state (step_run)
         g. 写入 trace (EventStore)
         h. 如果 verifier 通过 → break, 进入下一步
         i. 如果失败且 retryable → RecoveryPolicy.recover
         j. 如果失败且不可恢复 → 返回 TaskResult(status=failed)
  5. 全部 Step 通过 → TaskResult(status=completed)
```

**TaskResult**：

```python
class TaskResult(BaseModel):
    task_id: str
    status: Literal["completed", "failed"]
    summary: str = ""
    state: TaskState
    artifacts: list[Artifact] = []
    metadata: dict[str, Any] = {}
```

## 8. Code Debug Skill

### 8.1 Workflow（10 步）

| # | Step | Tools | Verifier | Retries |
|---|------|-------|----------|---------|
| 1 | collect_runtime_error | run_shell | tool_result | 1 |
| 2 | parse_error | — | schema | 2 |
| 3 | build_repo_map | list_files, read_file | schema | 1 |
| 4 | retrieve_context | search_code, read_file | tool_result | 2 |
| 5 | generate_hypotheses | — | schema | 2 |
| 6 | inspect_hypothesis | read_file, search_code | schema | 2 |
| 7 | propose_patch | — | schema | 2 |
| 8 | apply_patch | apply_patch | patch_applies | 2 |
| 9 | verify_fix | run_shell | command_success | 1 |
| 10 | final_report | git_diff | schema | 1 |

### 8.2 Pydantic Schemas

- `ParsedError`：结构化错误信息
- `RepoMap`：仓库文件结构摘要
- `RetrievedContext`：检索到的相关代码
- `DebugHypothesis` / `DebugHypotheses`：候选根因
- `HypothesisInspection`：根因审查结果
- `PatchProposal`：最小 patch
- `FinalDebugReport`：最终报告

### 8.3 Verifiers

- `SchemaVerifier`：校验模型输出符合 Pydantic schema
- `ToolResultVerifier`：校验工具调用全部 ok
- `PatchAppliesVerifier`：校验 patch 成功应用
- `CommandSuccessVerifier`：校验验证命令 return_code == 0

## 9. CLI 设计

```
small-agent debug <repo_path> --run "<command>"
```

参数：

- `repo_path`：Path，必填
- `--run`：str，必填，要执行的命令
- `--goal`：str，可选，默认 "Fix the runtime error with minimal changes."
- `--error-log`：Path，可选，已有错误日志
- `--model`：str，可选，默认 "dummy"
- `--max-retries`：int，可选
- `--dry-run`：bool，可选
- `--apply`：bool，可选，默认 True

CLI 只做参数解析 + Rich 渲染，不写调试业务逻辑。

## 10. 安全要求

- `run_shell` 必须支持 timeout（默认 300 秒）
- `run_shell` 默认 cwd 为 repo_path
- `run_shell` 基础危险命令拦截（`rm -rf /`、`mkfs` 等）
- `apply_patch` 先校验 patch 能否应用再实际应用
- 工具错误不抛异常，统一转 `ToolResult(ok=False)`
- `ReadFileTool` 限制最大字符数，防止读取 repo_path 外部文件

## 11. MVP 验收标准

1. `small-agent debug ./demo_project --run "python main.py"` 可安装运行
2. Runtime 使用通用 Workflow 执行步骤（不出现 `if task.type == "code_debug"`）
3. 所有 Step 执行结果记录到 TaskState
4. 所有关键事件写入 JSONL trace
5. Code Debug Skill 通过 `workflow.yaml` 定义流程
6. CLI 展示：当前 Step、工具调用结果、验证结果、最终报告
7. 后续新增 `rag_qa` skill 无需修改 `core/`
8. `pytest` 全部通过
9. README 包含：项目定位、架构图、快速开始、目录结构、如何新增 Skill/Tool/Verifier、MVP 限制

## 12. 测试范围

1. Task / Workflow / Step Pydantic 模型测试
2. Workflow YAML 加载测试
3. Registry 注册和解析测试
4. ToolResult / VerificationResult 测试
5. ListFilesTool 忽略目录测试
6. ReadFileTool 防止越界读取测试
7. RunShellTool 成功和失败测试
8. SearchCodeTool 能找到匹配代码测试
9. AgentRuntime + DummyModelClient 最小 Workflow 端到端测试
10. CLI smoke test

测试 fixture：`tests/fixtures/simple_bug_project`，包含 `main.py`（`def add(a,b): return a+b; print(add(1))`），运行报 TypeError。

## 13. MVP 不做

- 真实模型集成（OpenAI adapter 只建骨架，DummyModelClient 足够验证 Runtime）
- SQLite 状态存储（JSONL trace + 内存 TaskState + JSON 落盘）
- WriteFileTool（规格书标记为可选）
- 多 Skill 动态加载（只注册 code_debug，Registry 接口支持扩展）
- 多 Agent 辩论、Web UI、FastAPI 等

## 14. 实现阶段

| Phase | 内容 | 产出 |
|-------|------|------|
| 1 | 项目骨架 + 核心模型 | pyproject.toml, 全部 core 模型, Registry, YAML loader |
| 2 | 工具系统 | Tool 接口, 5 个工具实现 |
| 3 | 模型接口 | ModelClient, DummyModelClient, OpenAI skeleton |
| 4 | Runtime 主循环 | AgentRuntime, StepExecutor, ContextBuilder, Verifier, Recovery, EventStore |
| 5 | Code Debug Skill | workflow.yaml, schemas, prompts, verifiers, skill.py |
| 6 | CLI | Typer debug 命令, Rich 渲染 |
| 7 | 测试 + README | pytest, fixture, 使用说明, 架构说明 |
