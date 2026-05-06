# small-agent

面向小模型的 Agent Runtime CLI。通过工作流约束、上下文管理、工具路由、验证闭环和状态管理，让小模型稳定执行多步骤、长上下文、可验证任务。

## 核心思想

> 小模型只做局部判断，系统负责流程、状态、上下文、工具和验证。

## 架构

```
apps/cli.py          <- CLI 入口，只做参数解析和 Rich 渲染
skills/code_debug/   <- 技能包：workflow.yaml + schemas + prompts + verifiers
adapters/            <- 实现 core 接口：models/、tools/、storage/
core/                <- 通用 Runtime，零领域知识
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
