"""Recovery policy — handles step failures."""
from small_agent.core.state import FailureRecord, TaskState
from small_agent.core.step import Step
from small_agent.core.task import Task


class RecoveryPolicy:
    def recover(
        self, task: Task, step: Step, state: TaskState, failure: FailureRecord
    ) -> TaskState:
        raise NotImplementedError


class SimpleRecoveryPolicy(RecoveryPolicy):
    def recover(
        self, task: Task, step: Step, state: TaskState, failure: FailureRecord
    ) -> TaskState:
        state.failures.append(failure)
        if failure.retryable:
            state.metadata.setdefault("recovery_hints", []).append(
                f"Step {step.id} attempt {failure.attempt}: {failure.reason}")
        else:
            state.status = "failed"
            state.summary = (
                f"Failed at step '{step.id}' after "
                f"{failure.attempt} attempts: {failure.reason}"
            )
        return state
