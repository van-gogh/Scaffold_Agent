你是一个资深 Python 架构师和 Agent Runtime 工程师。请帮助我从零实现一个面向小模型的 Agent Runtime CLI 项目。

项目目标不是做一个单一的代码调试脚本，而是实现一个可扩展的 Small Model Agent Runtime。第一个 MVP Skill 是 code_debug，即代码调试 Agent。后续这个 Runtime 应该能扩展到 RAG 问答、Repo QA、写作、研究、数据分析等任务。

请严格按照以下架构设计实现。

============================================================
一、项目定位
============================================================

项目名称暂定为 small-agent。

核心目标：

构建一个面向小模型的 Agent Runtime，通过以下机制弥补小模型能力不足、上下文短、工具调用不稳定、长任务容易跑偏等问题：

1. Workflow-first：使用明确工作流约束任务执行，而不是让小模型自由规划。
2. Step-based execution：把复杂任务拆成多个可验证的小步骤。
3. Typed state：用结构化状态承载长任务上下文。
4. Context management：每一步只给模型必要上下文，避免上下文爆炸。
5. Tool routing：工具调用由系统路由和校验，不完全交给模型自由决定。
6. Verification-first：每一步执行后必须验证。
7. Recovery policy：失败后根据失败类型进行可控恢复。
8. Skill pack architecture：Runtime 不绑定具体任务，具体能力由 Skill Pack 提供。

MVP 目标：

实现一个 CLI 形式的代码调试 Agent，支持：

small-agent debug <repo_path> --run "<command>"

例如：

small-agent debug ./demo_project --run "python main.py"

Agent 应该能够：

1. 运行用户提供的命令，收集报错。
2. 解析错误日志。
3. 构建仓库文件结构摘要。
4. 检索相关代码文件。
5. 生成候选根因。
6. 生成最小 patch。
7. 应用 patch。
8. 运行验证命令。
9. 失败时重试。
10. 输出最终报告，包括根因、修改内容、验证结果。

============================================================
二、技术栈要求
============================================================

使用：

- Python 3.11+
- uv 作为项目管理工具
- Typer 作为 CLI 框架
- Rich 作为终端渲染工具
- Pydantic v2 作为数据模型和结构化校验工具
- PyYAML 读取 workflow 配置
- pytest 作为测试框架
- Ruff 作为 lint / format 工具
- SQLite 或 JSONL 作为 MVP 阶段的状态和 trace 存储

暂时不要使用：

- LangChain
- AutoGen
- CrewAI
- FastAPI
- Textual
- Celery
- Redis
- Postgres
- Web UI
- 多 Agent 辩论系统

原因：当前阶段重点是实现稳定、清晰、可扩展的 Agent Runtime，而不是依赖重型 Agent 框架或复杂基础设施。

============================================================
三、目录结构
============================================================

请创建如下项目结构：

small_agent/
├── core/
│   ├── __init__.py
│   ├── runtime.py
│   ├── task.py
│   ├── workflow.py
│   ├── step.py
│   ├── state.py
│   ├── context.py
│   ├── tool.py
│   ├── verifier.py
│   ├── model.py
│   ├── skill.py
│   ├── registry.py
│   ├── recovery.py
│   ├── artifact.py
│   └── events.py
│
├── adapters/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── openai_compatible.py
│   │   └── dummy.py
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── filesystem.py
│   │   ├── shell.py
│   │   ├── search.py
│   │   ├── patch.py
│   │   └── git.py
│   │
│   └── storage/
│       ├── __init__.py
│       ├── jsonl_event_store.py
│       └── sqlite_state_store.py
│
├── skills/
│   ├── __init__.py
│   └── code_debug/
│       ├── __init__.py
│       ├── skill.py
│       ├── schemas.py
│       ├── verifiers.py
│       ├── workflow.yaml
│       └── prompts/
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
├── apps/
│   ├── __init__.py
│   ├── cli.py
│   └── cli_render.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── pyproject.toml
├── README.md
└── .gitignore

重要约束：

1. core 不允许依赖 skills。
2. core 不允许出现 code_debug、pytest、repo、traceback 等具体业务逻辑。
3. skills 可以依赖 core。
4. adapters 实现 core 中定义的接口。
5. apps 只负责 CLI 参数解析和结果渲染，不写业务逻辑。
6. Runtime 只执行 Workflow，不知道具体任务细节。
7. Code Debug 只是第一个 Skill，不是 Runtime 本体。

============================================================
四、核心数据模型
============================================================

请使用 Pydantic v2 实现以下核心模型。

------------------------------------------------------------
1. Task
------------------------------------------------------------

文件：small_agent/core/task.py

Task 是通用任务对象，不绑定代码调试。

字段建议：

- id: str
- type: str
- user_goal: str
- inputs: dict[str, Any]
- constraints: list[str]
- success_criteria: list[str]
- metadata: dict[str, Any]
- created_at: datetime

示例：

{
  "type": "code_debug",
  "user_goal": "修复项目启动失败问题",
  "inputs": {
    "repo_path": "./demo_project",
    "run_command": "python main.py",
    "error_log": null
  },
  "constraints": [
    "优先最小修改",
    "不要大规模重构"
  ],
  "success_criteria": [
    "定位根因",
    "生成 patch",
    "验证命令执行成功"
  ]
}

------------------------------------------------------------
2. Workflow 和 Step
------------------------------------------------------------

文件：

small_agent/core/workflow.py
small_agent/core/step.py

Workflow 字段：

- id: str
- task_type: str
- description: str | None
- steps: list[Step]

Step 字段：

- id: str
- name: str
- goal: str
- prompt_template: str | None
- input_keys: list[str]
- output_schema: str | None
- allowed_tools: list[str]
- verifier: str | None
- max_retries: int
- on_failure: dict[str, Any]

Step 是最小执行单元。Runtime 按步骤执行 Workflow。

------------------------------------------------------------
3. TaskState
------------------------------------------------------------

文件：small_agent/core/state.py

TaskState 是小模型长任务的外部记忆。

字段：

- task_id: str
- status: Literal["created", "running", "failed", "completed"]
- current_step_id: str | None
- step_runs: list[StepRun]
- evidence: list[Evidence]
- artifacts: list[Artifact]
- hypotheses: list[Hypothesis]
- failures: list[FailureRecord]
- summary: str
- metadata: dict[str, Any]

StepRun 字段：

- step_id: str
- attempt: int
- input_context: dict[str, Any]
- model_output: dict[str, Any] | None
- tool_calls: list[ToolCall]
- tool_results: list[ToolResult]
- verification: VerificationResult | None
- started_at: datetime
- ended_at: datetime | None

Evidence 字段：

- id: str
- source_type: Literal["file", "shell", "search", "test", "user", "model"]
- source: str
- content: str
- relevance: float
- metadata: dict[str, Any]

Artifact 字段：

- id: str
- type: Literal["patch", "diff", "log", "report", "summary", "file"]
- path: str | None
- content: str | None
- metadata: dict[str, Any]

FailureRecord 字段：

- step_id: str
- attempt: int
- reason: str
- retryable: bool
- metadata: dict[str, Any]

------------------------------------------------------------
4. Tool
------------------------------------------------------------

文件：small_agent/core/tool.py

定义 Tool 协议或抽象基类：

- name: str
- description: str
- input_schema: type[BaseModel]
- output_schema: type[BaseModel] | None
- run(input: BaseModel, context: ToolContext) -> ToolResult

ToolContext 字段：

- task: Task
- state: TaskState
- working_dir: Path | None
- metadata: dict[str, Any]

ToolCall 字段：

- tool_name: str
- args: dict[str, Any]

ToolResult 字段：

- ok: bool
- data: dict[str, Any] | None
- error: str | None
- artifacts: list[str]
- metadata: dict[str, Any]

MVP 工具：

1. list_files
2. read_file
3. write_file，可选，默认谨慎使用
4. search_code
5. run_shell
6. apply_patch
7. git_diff

安全要求：

- run_shell 必须支持 timeout。
- run_shell 默认 cwd 为 repo_path。
- run_shell 不应该允许危险命令，例如 rm -rf /。
- apply_patch 应该先验证 patch 能否应用。
- 工具错误不能直接导致系统崩溃，必须转成 ToolResult(ok=False)。

------------------------------------------------------------
5. Verifier
------------------------------------------------------------

文件：small_agent/core/verifier.py

定义 Verifier 协议或抽象基类：

- name: str
- verify(task, step, state, model_output, tool_result) -> VerificationResult

VerificationResult 字段：

- passed: bool
- score: float
- reason: str
- retryable: bool
- feedback: str | None
- metadata: dict[str, Any]

MVP Verifier：

1. SchemaVerifier
2. ToolResultVerifier
3. PatchAppliesVerifier
4. CommandSuccessVerifier
5. FinalReportVerifier

原则：

- Verifier 决定当前 Step 是否可信。
- 不要让 LLM 自己说“我验证通过了”。
- 能通过工具验证的地方必须通过工具验证。

------------------------------------------------------------
6. ModelClient
------------------------------------------------------------

文件：small_agent/core/model.py

定义模型适配接口：

ModelClient.generate(
    messages: list[Message],
    response_schema: type[BaseModel] | None = None,
    temperature: float = 0.0,
    max_tokens: int | None = None,
) -> ModelResponse

Message 字段：

- role: Literal["system", "user", "assistant"]
- content: str

ModelResponse 字段：

- text: str
- parsed: dict[str, Any] | None
- raw: dict[str, Any] | None
- usage: dict[str, Any] | None
- finish_reason: str | None

实现两个 adapter：

1. DummyModelClient：用于测试，不调用真实模型。
2. OpenAICompatibleModelClient：兼容 OpenAI-style API，包括本地 vLLM、Ollama OpenAI endpoint、LM Studio 等。

注意：

- Runtime 只依赖 ModelClient 接口。
- 不要在 Runtime 中写死具体模型供应商。

------------------------------------------------------------
7. Skill
------------------------------------------------------------

文件：small_agent/core/skill.py

定义 Skill 抽象：

- name: str
- task_types: list[str]
- get_workflow(task: Task) -> Workflow
- get_context_providers() -> list[ContextProvider]
- get_verifiers() -> list[Verifier]
- get_prompt(step: Step) -> str | None

CodeDebugSkill 实现在：

small_agent/skills/code_debug/skill.py

------------------------------------------------------------
8. ContextBuilder 和 ContextProvider
------------------------------------------------------------

文件：small_agent/core/context.py

ContextBuilder 负责为每个 Step 构造最小必要上下文。

PromptContext 字段：

- messages: list[Message]
- raw_context: dict[str, Any]
- token_budget: int | None

ContextProvider 抽象：

- name: str
- provide(task, step, state) -> dict[str, Any]

原则：

1. 每个 Step 只获得必要上下文。
2. 不要把所有历史一股脑塞给模型。
3. 上下文来源包括：
   - Task Context
   - State Context
   - Evidence Context
   - Artifact Context
   - Tool Context
   - Skill-specific Context

MVP 可以先做简单 ContextBuilder，但接口要保留。

------------------------------------------------------------
9. Registry
------------------------------------------------------------

文件：small_agent/core/registry.py

实现：

- ToolRegistry
- VerifierRegistry
- SkillRegistry
- ModelRegistry

Runtime 启动时注册所有工具、验证器、模型和 Skill。

------------------------------------------------------------
10. RecoveryPolicy
------------------------------------------------------------

文件：small_agent/core/recovery.py

定义：

RecoveryPolicy.recover(task, step, state, failure) -> TaskState

MVP 策略：

- Schema 校验失败：要求模型重新输出结构化结果。
- Tool 调用失败：把工具错误加入 Evidence。
- Patch 应用失败：回到 propose_patch。
- 验证命令失败：把失败日志加入 Evidence，回到 propose_patch 或 inspect_hypothesis。
- 超过最大重试次数：任务失败，但输出诊断报告。

可以先实现 SimpleRecoveryPolicy，不需要过度复杂。

------------------------------------------------------------
11. Event / Trace
------------------------------------------------------------

文件：small_agent/core/events.py

每个关键节点都写入事件：

- task.created
- workflow.selected
- step.started
- context.built
- model.called
- tool.called
- verifier.passed
- verifier.failed
- step.retried
- artifact.created
- task.completed
- task.failed

Event 字段：

- id: str
- task_id: str
- type: str
- timestamp: datetime
- payload: dict[str, Any]

MVP 可以用 JSONL 文件记录 trace。

============================================================
五、AgentRuntime 主循环
============================================================

文件：small_agent/core/runtime.py

实现 AgentRuntime.run(task: Task) -> TaskResult

主循环逻辑：

1. 根据 task.type 解析 Skill。
2. 从 Skill 获取 Workflow。
3. 创建 TaskState。
4. 依次执行 Workflow.steps。
5. 每个 Step 最多重试 step.max_retries 次。
6. StepExecutor 负责：
   - 构造上下文
   - 调用模型
   - 解析模型输出
   - 执行工具调用
   - 调用 verifier
   - 写入 state
   - 写入 trace
7. 如果 verifier 通过，进入下一步。
8. 如果失败且 retryable，调用 RecoveryPolicy。
9. 如果失败且不可恢复，结束任务并输出失败结果。
10. 全部 Step 通过后输出 TaskResult。

TaskResult 字段：

- task_id: str
- status: Literal["completed", "failed"]
- summary: str
- state: TaskState
- artifacts: list[Artifact]
- metadata: dict[str, Any]

重要要求：

Runtime 不允许出现任何 code_debug 相关逻辑。

============================================================
六、Code Debug Skill 设计
============================================================

路径：small_agent/skills/code_debug/

------------------------------------------------------------
1. workflow.yaml
------------------------------------------------------------

请实现以下步骤：

id: code_debug_v1
task_type: code_debug
description: Debug a local code repository using a verification-first workflow.

steps:

1. collect_runtime_error
   goal: If error_log is not provided, run the command to collect stdout and stderr.
   allowed_tools: [run_shell]
   verifier: tool_result
   max_retries: 1

2. parse_error
   goal: Parse runtime error into structured error information.
   allowed_tools: []
   verifier: schema
   max_retries: 2

3. build_repo_map
   goal: Build a lightweight repository map including languages, important config files, source files, and test files.
   allowed_tools: [list_files, read_file]
   verifier: schema
   max_retries: 1

4. retrieve_context
   goal: Retrieve code snippets relevant to the parsed error and suspected symbols.
   allowed_tools: [search_code, read_file]
   verifier: tool_result
   max_retries: 2

5. generate_hypotheses
   goal: Generate 1 to 3 ranked root-cause hypotheses grounded in evidence.
   allowed_tools: []
   verifier: schema
   max_retries: 2

6. inspect_hypothesis
   goal: Inspect the top hypothesis and decide whether there is enough evidence to patch.
   allowed_tools: [read_file, search_code]
   verifier: schema
   max_retries: 2

7. propose_patch
   goal: Propose a minimal unified diff patch.
   allowed_tools: []
   verifier: schema
   max_retries: 2

8. apply_patch
   goal: Apply the proposed patch.
   allowed_tools: [apply_patch]
   verifier: patch_applies
   max_retries: 2

9. verify_fix
   goal: Run the original command or verification command to check whether the issue is fixed.
   allowed_tools: [run_shell]
   verifier: command_success
   max_retries: 1

10. final_report
   goal: Produce a final report with root cause, changed files, patch summary, verification result, and next steps.
   allowed_tools: [git_diff]
   verifier: schema
   max_retries: 1

------------------------------------------------------------
2. schemas.py
------------------------------------------------------------

定义以下 Pydantic schema：

ParsedError:

- error_type: str
- error_message: str
- stack_trace: list[str]
- suspect_files: list[str]
- suspect_symbols: list[str]
- confidence: float

RepoMap:

- root: str
- languages: list[str]
- frameworks: list[str]
- important_files: list[str]
- source_files: list[str]
- test_files: list[str]
- config_files: list[str]
- notes: str

RetrievedContext:

- evidence_ids: list[str]
- relevant_files: list[str]
- summary: str
- missing_context: list[str]

DebugHypothesis:

- title: str
- explanation: str
- evidence_ids: list[str]
- suspect_files: list[str]
- confidence: float
- next_actions: list[str]

DebugHypotheses:

- hypotheses: list[DebugHypothesis]

HypothesisInspection:

- hypothesis_title: str
- enough_evidence: bool
- required_files: list[str]
- patch_strategy: str
- risk_level: Literal["low", "medium", "high"]
- reason: str

PatchProposal:

- summary: str
- rationale: str
- files_changed: list[str]
- unified_diff: str
- risk_level: Literal["low", "medium", "high"]
- verification_command: str

FinalDebugReport:

- root_cause: str
- changed_files: list[str]
- patch_summary: str
- verification_command: str
- verification_passed: bool
- verification_output_summary: str
- remaining_risks: list[str]
- next_steps: list[str]

------------------------------------------------------------
3. prompts
------------------------------------------------------------

每个 Step 对应一个 prompt 文件。

Prompt 设计原则：

1. 明确当前 Step 目标。
2. 明确禁止事项。
3. 明确输入上下文。
4. 明确输出 schema。
5. 要求模型只完成当前步骤，不要提前做后续步骤。
6. 对小模型友好，句子短，动作明确，输出结构化。

示例 parse_error.md：

# Role

You are a precise debugging assistant.

# Current Step

Parse the runtime error into structured information.

# Rules

- Do not propose a fix.
- Do not modify files.
- Do not guess unrelated causes.
- Only extract information supported by the error log.
- If a field is unknown, use an empty list or a low confidence score.

# Inputs

User goal:
{{ task.user_goal }}

Error log:
{{ error_log }}

# Required Output

Return a JSON object matching this schema:

{{ output_schema }}

------------------------------------------------------------
4. verifiers.py
------------------------------------------------------------

Code Debug Skill 可以定义领域相关 verifier，例如：

- PatchAppliesVerifier
- CommandSuccessVerifier
- FinalDebugReportVerifier

但通用 verifier 应该放 core 或 adapters 中。

============================================================
七、CLI 设计
============================================================

文件：small_agent/apps/cli.py

使用 Typer。

支持命令：

1. small-agent debug <repo_path> --run "<command>"

参数：

- repo_path: Path
- --run: str，必填
- --goal: str，可选，默认 "Fix the runtime error with minimal changes."
- --error-log: Path，可选
- --model: str，可选，默认 dummy 或配置中的模型
- --max-retries: int，可选
- --dry-run: bool，可选，默认 False
- --apply: bool，可选，默认 True

示例：

small-agent debug ./demo --run "python main.py"

CLI 职责：

1. 解析参数。
2. 构造 Task。
3. 初始化 Runtime。
4. 调用 runtime.run(task)。
5. 使用 Rich 渲染进度和结果。

CLI 不允许包含具体调试业务逻辑。

文件：small_agent/apps/cli_render.py

使用 Rich 渲染：

- Step 进度
- Verifier 结果
- Tool 调用摘要
- 最终报告
- Patch diff

============================================================
八、工具实现要求
============================================================

------------------------------------------------------------
1. filesystem.py
------------------------------------------------------------

实现：

- ListFilesTool
- ReadFileTool
- WriteFileTool，可选

ListFilesTool：

- 输入 repo_path
- 支持 ignore patterns：
  - .git
  - __pycache__
  - .venv
  - node_modules
  - dist
  - build
  - .pytest_cache
  - .mypy_cache

ReadFileTool：

- 限制最大读取字符数。
- 支持按行范围读取。
- 防止读取 repo_path 外部文件。

------------------------------------------------------------
2. shell.py
------------------------------------------------------------

实现 RunShellTool。

要求：

- 支持 cwd。
- 支持 timeout。
- 捕获 stdout、stderr、return_code。
- 返回 ToolResult，不直接抛异常。
- 做基础危险命令拦截。

------------------------------------------------------------
3. search.py
------------------------------------------------------------

实现 SearchCodeTool。

MVP 可以使用 Python 自带文件遍历 + 简单关键词搜索。

如果系统安装了 ripgrep，可优先使用 rg。

输入：

- repo_path
- query
- max_results
- include_extensions，可选

输出：

- matches: list，包括 file_path、line_number、line_text、score

------------------------------------------------------------
4. patch.py
------------------------------------------------------------

实现 ApplyPatchTool。

MVP 可以支持 unified diff。

要求：

- 先校验 patch。
- 应用失败要返回失败原因。
- 应用前后可以记录 artifact。
- 不要静默覆盖文件。

------------------------------------------------------------
5. git.py
------------------------------------------------------------

实现 GitDiffTool。

返回当前 repo 的 git diff。如果不是 git repo，应返回 ok=False 或空 diff，但不要崩溃。

============================================================
九、测试要求
============================================================

请至少实现以下测试：

1. Task / Workflow / Step Pydantic 模型测试。
2. Workflow YAML 加载测试。
3. Registry 注册和解析测试。
4. ToolResult / VerificationResult 测试。
5. ListFilesTool 忽略目录测试。
6. ReadFileTool 防止越界读取测试。
7. RunShellTool 成功和失败测试。
8. SearchCodeTool 能找到匹配代码测试。
9. AgentRuntime 能使用 DummyModelClient 跑通一个最小 Workflow 测试。
10. CLI smoke test。

创建 tests/fixtures/simple_bug_project，里面包含一个简单 Python bug，例如：

main.py:

def add(a, b):
    return a + b

print(add(1))

运行 python main.py 会报 TypeError。

Agent 的测试可以先不要求真实模型修复，只要求 Runtime 执行路径、状态记录、trace 记录正确。

============================================================
十、开发阶段
============================================================

请按阶段实现，不要一次性写复杂功能。

Phase 1：项目骨架和核心模型
- pyproject.toml
- core 数据模型
- registry
- workflow yaml loader

Phase 2：工具系统
- Tool 接口
- filesystem tools
- shell tool
- search tool
- patch tool
- git diff tool

Phase 3：模型接口和 DummyModel
- ModelClient
- DummyModelClient
- OpenAICompatibleModelClient 骨架

Phase 4：Runtime 主循环
- AgentRuntime
- StepExecutor
- ContextBuilder
- Verifier
- RecoveryPolicy
- EventStore

Phase 5：Code Debug Skill
- workflow.yaml
- schemas.py
- prompts
- verifiers
- skill.py

Phase 6：CLI
- Typer command
- Rich rendering
- debug 命令

Phase 7：测试和 README
- pytest
- fixture
- 使用说明
- 架构说明

============================================================
十一、编码风格
============================================================

要求：

1. 使用类型标注。
2. 使用 Pydantic v2。
3. 避免全局可变状态。
4. 避免把业务逻辑写进 CLI。
5. 避免把 code_debug 逻辑写进 core。
6. 函数保持短小。
7. 错误统一转成结构化结果。
8. 关键对象要有 docstring。
9. 测试优先覆盖核心抽象。
10. 代码必须能通过 ruff 和 pytest。

============================================================
十二、重要架构边界
============================================================

必须遵守：

1. Runtime 不关心具体任务类型。
2. Skill Pack 封装任务领域知识。
3. Workflow 控制任务流程。
4. Step 是最小执行单元。
5. Tool 是外部能力。
6. Verifier 决定结果是否可信。
7. State 是长任务记忆。
8. ContextBuilder 控制小模型输入。
9. RecoveryPolicy 处理失败。
10. Trace 记录所有关键事件。

禁止：

1. 禁止写一个 debug_agent.py 把所有逻辑塞进去。
2. 禁止在 CLI command 里写主要业务流程。
3. 禁止 Runtime 中出现 if task.type == "code_debug"。
4. 禁止 StepExecutor 中写死 pytest、python main.py、traceback 等业务逻辑。
5. 禁止工具直接抛异常导致主流程崩溃。
6. 禁止让模型自由输出无结构长文本作为中间结果。
7. 禁止没有验证就认为步骤成功。

============================================================
十三、MVP 验收标准
============================================================

最终需要满足：

1. 可以安装并运行 CLI：
   small-agent debug ./demo_project --run "python main.py"

2. Runtime 使用通用 Workflow 执行步骤。

3. 所有 Step 执行结果都记录到 TaskState。

4. 所有关键事件写入 JSONL trace。

5. Code Debug Skill 通过 workflow.yaml 定义流程。

6. CLI 能展示：
   - 当前 Step
   - 工具调用结果
   - 验证结果
   - 最终报告

7. 项目结构清晰，后续可以新增 rag_qa skill，而无需修改 core runtime。

8. pytest 能通过。

9. README 中必须包含：
   - 项目定位
   - 架构图
   - 快速开始
   - 目录结构
   - 如何新增 Skill
   - 如何新增 Tool
   - 如何新增 Verifier
   - 当前 MVP 限制

请先生成完整项目骨架和核心抽象，再逐步补齐实现。不要为了快速完成 MVP 牺牲架构边界。