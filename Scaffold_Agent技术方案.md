# Scaffold Agent：面向小模型的 Agent Runtime 技术方案

## 1. 项目背景

当前大模型 Agent 在复杂任务中表现较好，但通常依赖大参数模型、长上下文窗口和较高推理成本。在企业私有化、本地部署、低成本批量任务、边缘设备、内网代码库和私有知识库等场景中，小模型具有明显优势：

- 推理成本低
- 部署灵活
- 数据可控
- 响应速度可控
- 适合私有化和本地化场景

但小模型也存在明显短板：

- 推理能力弱
- 上下文窗口短
- 指令遵循能力弱
- 工具调用不稳定
- 长任务容易跑偏
- 容易幻觉
- 自我检查能力弱
- 多轮任务中状态容易丢失

因此，本项目的核心目标不是“让小模型变成大模型”，而是通过工程化 Agent Runtime 弥补小模型缺陷，让小模型稳定完成复杂任务。

项目定位：

> 构建一个面向小模型的 Agent Runtime，通过工作流约束、上下文管理、工具路由、验证闭环和状态管理，让小模型能够稳定执行多步骤、长上下文、可验证任务。

---

## 2. 核心设计思想

小模型不适合承担完全开放式的自主 Agent 角色。

传统 Agent 常见模式是：

```text
用户任务 → 模型自由规划 → 模型自由调用工具 → 模型自由判断是否完成
```

这种模式对强模型可行，但对小模型风险较高：

- 规划容易遗漏步骤
- 工具调用参数容易出错
- 中间状态容易丢失
- 失败后不容易恢复
- 容易出现无依据结论
- 任务越长越容易偏离目标

因此，本项目采用更适合小模型的模式：

```text
用户任务
  ↓
任务契约
  ↓
预定义工作流
  ↓
步骤级执行
  ↓
上下文构造
  ↓
工具调用
  ↓
结果验证
  ↓
状态更新
  ↓
失败恢复
  ↓
最终输出
```

核心原则：

> 小模型只做局部判断，系统负责流程、状态、上下文、工具和验证。

---

## 3. 小模型的主要问题与对应解决方案

| 小模型问题 | 具体表现 | 解决方案 |
|---|---|---|
| 推理能力弱 | 难以独立完成复杂规划 | 使用预定义 Workflow，而不是自由规划 |
| 上下文短 | 无法一次处理完整仓库、长文档或长历史 | 使用 Context Manager 动态构造每一步必要上下文 |
| 指令遵循弱 | 输出格式不稳定，容易遗漏要求 | 使用 Pydantic Schema 和结构化输出 |
| 工具调用不稳定 | 工具选择和参数容易出错 | 使用 Tool Router 和参数校验 |
| 长任务容易跑偏 | 多轮执行后忘记目标 | 使用 TaskState 保存外部状态 |
| 容易幻觉 | 输出无证据结论 | 使用 Evidence Store 和 Verifier |
| 自我检查能力弱 | 自称完成但实际失败 | 使用外部验证器、测试命令和规则校验 |
| 失败恢复能力差 | 一步失败后无法纠正 | 使用 Recovery Policy 分类恢复 |
| 多任务扩展困难 | 每类任务都要重写 Agent | 使用 Skill Pack 插件化扩展 |

---

## 4. 可用技术与不适合技术

### 4.1 推荐使用的技术

#### 4.1.1 Workflow-first：工作流约束

小模型不适合自由规划复杂任务，因此采用预定义工作流。

例如代码调试任务可以固定为：

```text
1. 收集报错
2. 解析错误
3. 构建仓库结构
4. 检索相关代码
5. 生成候选根因
6. 检查最高置信假设
7. 生成 patch
8. 应用 patch
9. 运行验证命令
10. 输出最终报告
```

使用原因：

- 降低模型规划难度
- 减少任务遗漏
- 便于验证每一步结果
- 便于失败恢复
- 便于产品化和解释

适用场景：

- 代码调试
- 文档问答
- 数据分析
- 报告生成
- 测试生成
- 代码审查

---

#### 4.1.2 Step-based Execution：步骤级执行

把复杂任务拆成多个小步骤，每个步骤只完成一个明确目标。

例如 `parse_error` 这一步只做错误解析，不做修复建议。

使用原因：

- 小模型更擅长短任务和局部判断
- 每一步输出可结构化
- 每一步可验证
- 出错后可以局部重试，而不是整体重来

---

#### 4.1.3 TaskState：外部状态管理

小模型不能可靠记住长任务历史，因此需要把任务状态保存在系统中。

TaskState 包括：

- 当前任务目标
- 当前执行步骤
- 已完成步骤
- 工具调用结果
- 已收集证据
- 候选假设
- 失败记录
- 产物记录
- 最终结果

使用原因：

- 解决上下文短问题
- 避免模型遗忘历史
- 支持任务恢复
- 支持 trace 和审计
- 支持后续分析和优化

---

#### 4.1.4 Context Manager：上下文管理

每次调用小模型时，只提供当前步骤所需的信息。

上下文分层：

```text
Task Context：用户目标、约束、成功标准
State Context：当前进度、已完成步骤、失败记录
Evidence Context：相关文件、日志、检索结果
Artifact Context：patch、diff、报告
Tool Context：当前步骤允许使用的工具
Memory Context：长期项目知识或用户偏好
```

使用原因：

- 控制 token 消耗
- 避免无关信息干扰模型
- 适配短上下文小模型
- 提高输出稳定性

---

#### 4.1.5 Structured Output：结构化输出

中间步骤尽量让模型输出 JSON，而不是自由文本。

例如错误解析输出：

```json
{
  "error_type": "TypeError",
  "error_message": "add() missing 1 required positional argument",
  "suspect_files": ["main.py"],
  "suspect_symbols": ["add"],
  "confidence": 0.92
}
```

使用原因：

- 便于程序解析
- 便于校验
- 便于重试
- 便于后续步骤使用
- 降低小模型自由发挥空间

推荐实现：

- Pydantic Schema
- JSON Schema
- 输出校验失败后自动重试
- 结构化字段缺失时自动修复

---

#### 4.1.6 Tool Router：工具路由

不让小模型直接控制底层工具调用，而是让模型表达意图，由系统负责工具映射和参数校验。

模型输出：

```json
{
  "intent": "search_code",
  "query": "TypeError add missing argument"
}
```

系统转换为真实工具调用：

```json
{
  "tool": "search_code",
  "args": {
    "repo_path": "./project",
    "query": "TypeError add missing argument",
    "max_results": 20
  }
}
```

使用原因：

- 降低工具调用错误率
- 保护系统安全
- 控制可用工具范围
- 便于审计和重试
- 避免模型直接拼接危险命令

---

#### 4.1.7 Verification-first：验证优先

Agent 每一步输出后都要验证。

不同任务对应不同验证方式：

| 任务类型 | 验证方式 |
|---|---|
| 代码修复 | 运行测试、执行命令、检查 patch 是否可应用 |
| RAG 问答 | 检查答案是否有证据支持 |
| 数据分析 | 检查代码是否执行成功，结果是否一致 |
| 写作任务 | 检查格式、字数、结构、约束是否满足 |
| 工具调用 | 检查参数 schema 和工具返回结果 |
| 最终报告 | 检查是否覆盖用户目标和成功标准 |

使用原因：

- 小模型自我检查不可靠
- 外部验证比模型反思更可靠
- 能显著降低幻觉和错误结果
- 有利于向甲方解释结果可信度

---

#### 4.1.8 Recovery Policy：失败恢复策略

小模型失败是正常现象，关键是系统要能恢复。

常见失败类型：

| 失败类型 | 恢复策略 |
|---|---|
| 输出 JSON 格式错误 | 重新要求结构化输出 |
| 工具调用失败 | 修正参数或更换工具 |
| 检索结果为空 | 改写 query 或扩大检索范围 |
| patch 应用失败 | 重新生成 patch |
| 测试失败 | 把失败日志加入上下文后重试 |
| 证据不足 | 回到检索步骤补充证据 |
| 多次失败 | 降级输出诊断报告 |

使用原因：

- 提升长任务完成率
- 避免一步失败导致整体失败
- 提高系统稳定性
- 方便产品级落地

---

#### 4.1.9 Evidence Store：证据管理

所有关键结论都应该绑定证据。

代码调试中的证据包括：

- 报错日志
- 相关代码片段
- 搜索结果
- 测试输出
- git diff
- 工具返回结果

RAG 问答中的证据包括：

- 文档片段
- 检索来源
- 引用位置
- 原始数据

使用原因：

- 降低幻觉
- 便于审计
- 便于向甲方解释结果来源
- 便于最终报告生成

---

#### 4.1.10 Skill Pack：插件化能力包

Runtime 不绑定具体任务，具体任务由 Skill Pack 提供。

架构：

```text
Small Agent Runtime
├── Workflow Engine
├── State Store
├── Context Manager
├── Tool Router
├── Verifier System
└── Trace System

Skill Packs
├── code_debug
├── repo_qa
├── rag_qa
├── writing
├── research
└── data_analysis
```

每个 Skill Pack 包含：

- workflow.yaml
- prompt templates
- output schemas
- context providers
- domain verifiers
- skill metadata

使用原因：

- MVP 可以从代码调试开始
- 后续可以扩展到其他任务
- Runtime 不需要重写
- 便于产品模块化交付

---

#### 4.1.11 Trace / Observability：可观测性

Agent 每一步都应该记录事件：

```text
task.created
workflow.selected
step.started
context.built
model.called
tool.called
verifier.passed
verifier.failed
step.retried
artifact.created
task.completed
task.failed
```

使用原因：

- 便于调试 Agent 行为
- 便于分析小模型失败原因
- 便于优化 prompt 和 workflow
- 便于向客户展示执行过程
- 便于安全审计

---

#### 4.1.12 Big Model Fallback：大模型兜底

系统默认使用小模型执行任务，但可以在关键失败点调用更强模型兜底。

推荐策略：

```text
默认：小模型执行
结构化输出失败多次：中模型兜底
patch 多次失败：大模型兜底
复杂规划任务：大模型可选介入
最终总结：小模型执行
```

注意：

大模型不应该作为常驻执行者，而应该作为：

- 兜底者
- 裁判
- 教师
- 复杂步骤处理器

使用原因：

- 保持低成本
- 提升极端场景可靠性
- 收集失败样本后反哺小模型 workflow 和 prompt

---

### 4.2 不推荐使用或需要谨慎使用的技术

#### 4.2.1 自由规划式 Agent

不推荐模式：

```text
用户任务 → 模型自己规划 → 模型自己执行 → 模型自己判断完成
```

不推荐原因：

- 小模型规划能力不足
- 容易遗漏关键步骤
- 多轮后容易跑偏
- 失败后难恢复
- 不利于产品级稳定性

替代方案：

使用预定义 Workflow，让小模型只选择局部动作或填充结构化结果。

---

#### 4.2.2 多 Agent 自由辩论

不推荐模式：

```text
多个小模型 Agent 互相讨论、互相批判、投票决策
```

不推荐原因：

- 多个弱模型互相讨论不一定变强
- 容易放大错误
- 成本和延迟上升
- 难以验证中间结论
- 可控性较差

替代方案：

使用受限 Micro-Agent 或多角色流水线：

```text
Planner：只选 workflow
Retriever：只改写 query
Executor：只执行当前步骤
Verifier：只做规则校验
Composer：只做最终表达
```

这不是开放式多智能体，而是工程化分工。

---

#### 4.2.3 长 Chain-of-Thought 依赖

不推荐让小模型在长文本中自由推理。

不推荐原因：

- 小模型长推理稳定性差
- 容易前后矛盾
- 难以程序化验证
- 占用上下文
- 不利于审计

替代方案：

把推理外部化：

```text
复杂推理 → 多个显式步骤
隐式判断 → 结构化字段
自我检查 → 外部 Verifier
长历史 → TaskState
开放动作 → 有限动作集合
```

---

#### 4.2.4 把完整上下文一次性塞给模型

不推荐模式：

```text
把完整仓库、完整文档、完整聊天历史全部塞进 prompt
```

不推荐原因：

- 小模型上下文短
- 无关信息干扰判断
- 成本增加
- 输出更不稳定
- 容易遗漏真正关键片段

替代方案：

使用 Context Manager：

- 动态检索
- chunk expansion
- 摘要压缩
- 当前 Step 最小上下文
- Evidence Store

---

#### 4.2.5 完全依赖模型自我反思

不推荐模式：

```text
请你检查自己的答案是否正确
请你反思一下哪里有问题
```

不推荐原因：

- 小模型自我评价不可靠
- 容易对错误答案给出自信判断
- 无法替代真实测试和规则校验

替代方案：

使用外部验证：

- 单元测试
- 命令执行
- schema 校验
- 引用校验
- patch 应用检查
- 格式检查
- 约束检查

---

#### 4.2.6 一开始使用重型 Agent 框架

需要谨慎使用：

- LangChain
- AutoGen
- CrewAI
- 复杂多 Agent 框架

谨慎原因：

- 框架抽象可能与本项目目标不一致
- 早期容易被框架牵着走
- 不利于掌控核心 Runtime
- 小模型场景需要更强约束和验证闭环
- 通用框架通常默认模型能力较强

替代方案：

自研轻量 Runtime，核心抽象包括：

- Task
- Workflow
- Step
- State
- Tool
- Verifier
- Skill
- ContextProvider
- RecoveryPolicy

---

#### 4.2.7 动态生成 Workflow

早期不推荐让小模型动态生成完整工作流。

不推荐原因：

- 小模型生成流程不稳定
- 工作流质量不可控
- 难以验证和复用
- 产品化解释困难

替代方案：

MVP 使用固定 Workflow。后续可以让模型在多个 Workflow 中选择，而不是从零生成 Workflow。

---

#### 4.2.8 过早建设复杂 UI 或分布式系统

MVP 阶段不建议优先做：

- Web UI
- 复杂 TUI
- 分布式任务队列
- 多租户权限系统
- 云端控制台
- 复杂插件市场

不推荐原因：

- 会分散核心验证目标
- Runtime 抽象还未稳定
- UI 不能解决小模型能力问题
- 早期最重要的是任务闭环和验证机制

替代方案：

先做 CLI：

```bash
small-agent debug ./repo --run "python main.py"
```

CLI 足够验证核心能力，也便于开发者使用。

---

## 5. 系统总体架构

```text
User Request
   ↓
Task Contract
   ↓
Workflow Selector
   ↓
Workflow Engine
   ↓
Step Executor
   ↓
Context Builder
   ↓
Model Adapter
   ↓
Tool Router
   ↓
Verifier
   ↓
State Store / Artifact Store
   ↓
Recovery Policy
   ↓
Final Composer
```

核心链路：

```text
Task → Workflow → Step → Context → Model Output → Tool Action → Tool Result → Verification → State Update
```

---

## 6. Runtime 与 Skill Pack 分层

### 6.1 Runtime 层

Runtime 是通用执行框架，不关心具体业务任务。

包含：

- AgentRuntime
- WorkflowEngine
- StepExecutor
- TaskState
- ContextBuilder
- ToolRouter
- VerifierSystem
- RecoveryPolicy
- EventStore
- ModelAdapter
- Registry

Runtime 不应该包含：

- 代码调试业务逻辑
- RAG 业务逻辑
- 写作业务逻辑
- 具体框架判断
- 具体语言判断

---

### 6.2 Skill Pack 层

Skill Pack 封装具体任务能力。

例如 code_debug Skill 包含：

- workflow.yaml
- prompts
- schemas
- context providers
- domain verifiers
- skill metadata

未来可以新增：

```text
skills/
├── code_debug/
├── repo_qa/
├── rag_qa/
├── writing/
├── research/
└── data_analysis/
```

新增 Skill 不应修改 Runtime 主流程。

---

## 7. MVP：代码调试 Agent

选择代码调试作为 MVP 的原因：

1. 代码调试有明确成功标准。
2. 可以通过运行命令和测试验证结果。
3. 小模型可以借助工具补足能力。
4. 企业私有代码库场景有实际需求。
5. 适合验证 Runtime 的工作流、状态、工具、验证闭环。

MVP 输入：

```text
repo_path
run_command
error_log，可选
user_goal
```

示例：

```bash
small-agent debug ./project --run "python main.py"
```

MVP 输出：

```text
错误类型
相关文件
候选根因
最终根因
修改 patch
验证命令
验证结果
最终报告
```

MVP Workflow：

```text
1. collect_runtime_error
2. parse_error
3. build_repo_map
4. retrieve_context
5. generate_hypotheses
6. inspect_hypothesis
7. propose_patch
8. apply_patch
9. verify_fix
10. final_report
```

---

## 8. 为什么这套方案适合小模型

### 8.1 降低推理难度

通过固定 Workflow，把复杂任务拆成小步骤，小模型每次只做一个局部判断。

### 8.2 降低上下文压力

Context Manager 每一步只提供必要上下文，避免把完整历史、完整仓库或完整文档塞给模型。

### 8.3 降低工具调用风险

Tool Router 负责工具选择、参数校验、权限控制和错误处理，模型不直接控制底层系统能力。

### 8.4 提升结果可信度

Verifier 使用测试、规则、schema、引用等外部机制验证结果，而不是依赖模型自我判断。

### 8.5 支持失败恢复

Recovery Policy 能把失败分类处理，而不是一步失败导致整个任务失败。

### 8.6 支持产品化解释

Trace、Evidence 和 Artifact 让每一步都有记录，可以向领导和客户解释：

- Agent 做了什么
- 为什么这么做
- 使用了哪些证据
- 哪一步验证通过
- 哪一步失败并如何恢复

---

## 9. 与传统 Agent 的区别

| 维度 | 传统自由 Agent | 本项目 Small Model Agent Runtime |
|---|---|---|
| 任务规划 | 模型自由规划 | Workflow 约束 |
| 执行单元 | 模型自由决定 | Step 固定执行 |
| 上下文 | 全量塞入或简单拼接 | Context Manager 动态构造 |
| 工具调用 | 模型直接调用 | Tool Router 校验和路由 |
| 状态管理 | 依赖对话历史 | TaskState 外部状态 |
| 验证方式 | 模型自我判断 | 外部 Verifier |
| 失败恢复 | 临时重试 | Recovery Policy |
| 扩展方式 | 新写 Agent | 新增 Skill Pack |
| 小模型适配 | 较弱 | 专门优化 |
| 产品可解释性 | 较弱 | Trace + Evidence + Artifact |

---

## 10. 对领导和甲方的讲解口径

### 10.1 一句话说明

我们不是简单调用一个小模型，而是构建了一套面向小模型的 Agent Runtime，通过流程约束、上下文管理、工具调用和验证闭环，让小模型稳定完成复杂任务。

---

### 10.2 为什么不用纯大模型

纯大模型方案虽然效果强，但存在：

- 成本高
- 数据出域风险
- 私有化部署困难
- 长期调用费用不可控
- 对企业内网场景不友好

本方案优先使用小模型，并在必要时支持大模型兜底，实现成本和可靠性的平衡。

---

### 10.3 为什么小模型也能做复杂任务

不是让小模型独立完成所有推理，而是把复杂任务拆成多个小任务：

```text
复杂任务 → 工作流拆解 → 小步骤执行 → 工具增强 → 外部验证 → 状态管理
```

小模型只负责它擅长的局部判断，系统负责整体流程控制。

---

### 10.4 为什么结果可信

因为系统不依赖模型自己判断是否完成，而是通过：

- 测试命令
- schema 校验
- 工具执行结果
- 证据引用
- patch 校验
- 失败重试
- trace 记录

来验证结果。

---

### 10.5 为什么可扩展

底层 Runtime 与具体任务解耦。

代码调试只是第一个 Skill，后续可以扩展：

- 文档问答
- 知识库检索
- 代码库问答
- 测试生成
- 报告生成
- 数据分析
- 研究总结

新增任务主要是新增 Skill Pack，而不是重写系统。

---

## 11. 技术路线

### Phase 1：代码调试 MVP

目标：

- 打通本地代码调试闭环
- 实现 CLI
- 实现 Workflow、State、Tool、Verifier
- 支持运行命令、分析错误、生成 patch、验证修复

### Phase 2：上下文系统增强

目标：

- 文件摘要
- repo map
- chunk 检索
- 邻近上下文扩展
- 历史步骤压缩

### Phase 3：Skill Pack 扩展

目标：

- repo_qa
- rag_qa
- writing
- research
- data_analysis

### Phase 4：模型策略增强

目标：

- 本地小模型优先
- API 模型可选
- 大模型兜底
- 失败样本收集
- prompt 和 workflow 优化

### Phase 5：产品化增强

目标：

- 更完整 trace 展示
- 企业内网部署
- 权限控制
- 项目级记忆
- 团队协作能力
- 可视化报告

---

## 12. 关键风险与应对

| 风险 | 应对 |
|---|---|
| 小模型输出不稳定 | 结构化输出 + Schema 校验 + 重试 |
| 小模型推理弱 | Workflow 拆解 + 局部任务 |
| 上下文不足 | Context Manager + 检索 + 摘要 |
| 工具调用错误 | Tool Router + 参数校验 |
| 结果不可信 | Verifier + Evidence Store |
| 长任务失败 | TaskState + Recovery Policy |
| 业务扩展困难 | Runtime / Skill Pack 分离 |
| 早期过度设计 | 先做 CLI + code_debug MVP |
| 后期推翻重写 | 第一版就固定核心抽象边界 |

---

## 13. 项目价值

### 13.1 对研发团队

- 降低小模型 Agent 开发门槛
- 统一 Agent Runtime 架构
- 支持可验证、可恢复的任务执行
- 便于接入私有代码库和内部工具

### 13.2 对企业客户

- 降低模型调用成本
- 支持本地化和私有化部署
- 结果过程可审计
- 能与内部工具链结合
- 可扩展到多个业务场景

### 13.3 对产品化

- 技术故事清晰
- MVP 场景明确
- 扩展路径明确
- 可解释性强
- 适合做企业级 Agent 平台底座

---

## 14. 总结

小模型的能力短板不能只靠 prompt 解决，必须通过系统架构解决。

本项目采用：

```text
Workflow 约束
+ Step 级执行
+ TaskState 状态管理
+ Context Manager 上下文控制
+ Tool Router 工具路由
+ Verifier 验证闭环
+ Recovery Policy 失败恢复
+ Skill Pack 插件化扩展
```

最终目标是：

> 让小模型稳定做大任务。

代码调试 Agent 是第一个 MVP，用于验证完整闭环。后续可以在同一 Runtime 上扩展 RAG、Repo QA、写作、研究、数据分析等多个 Skill，实现一个面向小模型的通用 Agent Runtime。
