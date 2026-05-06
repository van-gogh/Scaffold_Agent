"""AgentRuntime — the main execution loop. Fully generic, zero domain knowledge."""
import json
import uuid
from datetime import UTC, datetime

from small_agent.core.context import ContextBuilder
from small_agent.core.events import Event, EventStore
from small_agent.core.model import Message
from small_agent.core.recovery import RecoveryPolicy
from small_agent.core.registry import ModelRegistry, SkillRegistry, ToolRegistry, VerifierRegistry
from small_agent.core.state import FailureRecord, StepRun, TaskState
from small_agent.core.task import Task
from small_agent.core.tool import ToolContext, ToolResult
from small_agent.core.verifier import VerificationResult


class TaskResult:
    def __init__(self, task_id, status, summary="", state=None, artifacts=None, metadata=None):
        self.task_id = task_id
        self.status = status
        self.summary = summary
        self.state = state
        self.artifacts = artifacts or []
        self.metadata = metadata or {}


class AgentRuntime:
    """Generic agent runtime. Executes Workflow steps: context->model->tools->verify->record."""

    def __init__(
        self,
        tool_registry: ToolRegistry,
        verifier_registry: VerifierRegistry,
        skill_registry: SkillRegistry,
        model_registry: ModelRegistry,
        event_store: EventStore,
        recovery_policy: RecoveryPolicy,
        default_model: str = "dummy",
    ):
        self.tools = tool_registry
        self.verifiers = verifier_registry
        self.skills = skill_registry
        self.models = model_registry
        self.events = event_store
        self.recovery = recovery_policy
        self.default_model = default_model
        self.context_builder = ContextBuilder()

    def run(self, task: Task) -> TaskResult:
        model = self.models.get(self.default_model)
        if model is None:
            return TaskResult(task.id, "failed", f"Model '{self.default_model}' not found")

        skill = self.skills.resolve(task.type)
        if skill is None:
            return TaskResult(task.id, "failed", f"No skill for '{task.type}'")

        for provider in skill.get_context_providers():
            self.context_builder.register(provider)

        workflow = skill.get_workflow(task)
        state = TaskState(task_id=task.id, status="running")
        self._emit(Event(id=_eid(), task_id=task.id, type="task.created"))
        self._emit(
            Event(
                id=_eid(),
                task_id=task.id,
                type="workflow.selected",
                payload={"workflow_id": workflow.id},
            )
        )

        for step in workflow.steps:
            state.current_step_id = step.id
            step_success = False

            for attempt in range(1, step.max_retries + 2):
                self._emit(
                    Event(
                        id=_eid(),
                        task_id=task.id,
                        type="step.started",
                        payload={"step_id": step.id, "attempt": attempt},
                    )
                )
                step_run = StepRun(
                    step_id=step.id,
                    attempt=attempt,
                    started_at=datetime.now(UTC),
                )

                try:
                    step_success, step_run = self._execute(
                        task, step, state, model, skill, step_run
                    )
                except Exception as exc:
                    step_success = False
                    step_run.tool_results.append(
                        ToolResult(ok=False, error=f"Exception: {exc}")
                    )

                step_run.ended_at = datetime.now(UTC)
                state.step_runs.append(step_run)

                if step_success:
                    break

                failure = FailureRecord(
                    step_id=step.id,
                    attempt=attempt,
                    reason=step_run.verification.reason
                    if step_run.verification
                    else "unknown",
                    retryable=step_run.verification.retryable
                    if step_run.verification
                    else True,
                )
                self._emit(
                    Event(
                        id=_eid(),
                        task_id=task.id,
                        type="step.failed",
                        payload={"step_id": step.id, "attempt": attempt},
                    )
                )

                if attempt <= step.max_retries and failure.retryable:
                    self._emit(
                        Event(
                            id=_eid(),
                            task_id=task.id,
                            type="step.retried",
                            payload={"step_id": step.id},
                        )
                    )
                    state = self.recovery.recover(task, step, state, failure)
                else:
                    state = self.recovery.recover(task, step, state, failure)
                    self._emit(
                        Event(id=_eid(), task_id=task.id, type="task.failed")
                    )
                    return TaskResult(
                        task.id,
                        "failed",
                        summary=state.summary or "Failed",
                        state=state,
                    )

        state.status = "completed"
        state.summary = f"Completed: {task.user_goal}"
        self._emit(Event(id=_eid(), task_id=task.id, type="task.completed"))
        return TaskResult(
            task.id,
            "completed",
            summary=state.summary,
            state=state,
            artifacts=state.artifacts,
        )

    def _execute(self, task, step, state, model, skill, step_run):
        # Context
        prompt = skill.get_prompt(step)
        ctx = self.context_builder.build(task, step, state, prompt)
        step_run.input_context = ctx.raw_context
        self._emit(Event(id=_eid(), task_id=task.id, type="context.built"))

        # Schema
        output_schema = (
            skill.get_output_schema(step.output_schema)
            if step.output_schema
            else None
        )

        # Model call
        msgs = (
            ctx.messages
            if ctx.messages
            else [Message(role="user", content=prompt or step.goal)]
        )
        resp = model.generate(messages=msgs, response_schema=output_schema)
        step_run.model_output = {"text": resp.text, "parsed": resp.parsed}
        self._emit(
            Event(
                id=_eid(),
                task_id=task.id,
                type="model.called",
                payload={"finish_reason": resp.finish_reason},
            )
        )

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
            step_run.verification = VerificationResult(
                passed=False,
                reason=f"Verifier not found: {step.verifier}",
            )
            return False, step_run

        verification = verifier.verify(
            task,
            step,
            state,
            parsed if parsed is not None else step_run.model_output,
            step_run.tool_results,
            output_schema,
        )
        step_run.verification = verification
        self._emit(
            Event(
                id=_eid(),
                task_id=task.id,
                type=f"verifier.{'passed' if verification.passed else 'failed'}",
            )
        )
        return verification.passed, step_run

    def _run_tools(self, task, state, step, model_response, parsed_output):
        results = []
        tctx = ToolContext(
            task=task,
            state=state,
            working_dir=task.inputs.get("repo_path"),
        )
        for name in step.allowed_tools:
            tool = self.tools.get(name)
            if tool is None:
                results.append(ToolResult(ok=False, error=f"Tool not found: {name}"))
                continue
            self._emit(
                Event(
                    id=_eid(),
                    task_id=task.id,
                    type="tool.called",
                    payload={"tool": name},
                )
            )
            inp = tool.build_input(
                task.inputs,
                parsed_output if parsed_output is not None else model_response,
            )
            if inp is None:
                results.append(
                    ToolResult(ok=False, error=f"Could not build input for {name}")
                )
                continue
            results.append(tool.run(inp, tctx))
        return results

    def _emit(self, event):
        try:
            self.events.write(event)
        except Exception:
            pass


def _eid():
    return uuid.uuid4().hex[:12]
