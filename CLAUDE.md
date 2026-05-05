# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目现状

当前处于设计阶段，尚未编写代码。技术方案参见 `Scaffold_Agent技术方案.md`，实现提示词参见 `claude_code提示词.md`。

## 项目定位

`small-agent` —— 面向小模型的 Agent Runtime CLI。核心思想：**小模型只做局部判断，系统负责流程、状态、上下文、工具和验证**。

MVP 是代码调试 Agent：`small-agent debug ./repo --run "python main.py"`。

## 技术栈

- Python 3.11+，`uv` 管理依赖
- Typer（CLI）、Rich（终端渲染）、Pydantic v2（数据模型）
- PyYAML（workflow 配置）、pytest（测试）、Ruff（lint/format）
- MVP 阶段状态/trace 存储用 SQLite 或 JSONL

**禁止引入**：LangChain、AutoGen、CrewAI、FastAPI、Textual、Celery、Redis、Postgres、Web UI。

## 架构分层（自上而下）

```
apps/cli.py          ← CLI 入口，只做参数解析和渲染，不写业务逻辑
skills/code_debug/   ← 技能包：workflow.yaml + schemas + prompts + verifier
adapters/            ← 实现 core 接口：models/、tools/、storage/
core/                ← 通用 Runtime：runtime → step → context → tool → verifier → recovery
```

**关键边界**：
1. `core/` 不允许依赖 `skills/`，不允许出现 code_debug、pytest、traceback 等具体业务逻辑
2. `core/` 不允许出现 `if task.type == "code_debug"` 等类型判断
3. `skills/` 可以依赖 `core/`
4. `adapters/` 实现 `core/` 中定义的接口
5. `apps/` 只负责 CLI，不写业务流程
6. Runtime 只执行 Workflow，不知道具体任务细节

## 构建 / 测试 / Lint 命令

```bash
uv sync                    # 安装依赖
uv run pytest              # 运行所有测试
uv run pytest tests/unit   # 仅单元测试
uv run ruff check .        # lint
uv run ruff format .       # 格式化
uv run small-agent debug ./fixture --run "python main.py"  # 运行
```

## 核心抽象

| 概念 | 文件 | 职责 |
|------|------|------|
| Task | `core/task.py` | 通用任务对象，不绑定具体任务类型 |
| Workflow + Step | `core/workflow.py` `core/step.py` | Step 是最小执行单元，Workflow 编排步骤 |
| TaskState | `core/state.py` | 小模型的外部记忆：步骤运行、证据、产物、失败记录 |
| Tool | `core/tool.py` | 工具协议：name + input_schema + run() → ToolResult |
| Verifier | `core/verifier.py` | 验证协议：verify() → VerificationResult（不允许模型自评） |
| ModelClient | `core/model.py` | 模型适配接口：generate(messages, schema) → ModelResponse |
| Skill | `core/skill.py` | 技能抽象：get_workflow() + get_verifiers() + get_prompt() |
| ContextBuilder | `core/context.py` | 为每个 Step 构造最小必要上下文，不全量塞入 |
| RecoveryPolicy | `core/recovery.py` | 失败分类恢复：schema 失败重生成、tool 失败换参数、多次失败降级 |
| Event/Trace | `core/events.py` | 每个关键节点写入事件（JSONL），用于调试和审计 |

## 编码约定

- 所有中间输出使用 Pydantic Schema / JSON，不允许自由文本
- 工具错误统一转成 `ToolResult(ok=False)`，不抛异常
- `run_shell` 必须有 timeout 和基础危险命令拦截
- 变量/函数保持短小，类型标注全覆盖
- 使用 `uv run` 而非直接调用 CLI
- 文档以中文为主，代码标识符以英文为主
