"""CLI entry point — parameter parsing only, no business logic."""
import uuid
from datetime import datetime
from pathlib import Path

import typer

from small_agent.adapters.models.dummy import DummyModelClient
from small_agent.adapters.storage.jsonl_event_store import JSONLEventStore
from small_agent.adapters.tools.filesystem import ListFilesTool, ReadFileTool
from small_agent.adapters.tools.git import GitDiffTool
from small_agent.adapters.tools.patch import ApplyPatchTool
from small_agent.adapters.tools.search import SearchCodeTool
from small_agent.adapters.tools.shell import RunShellTool
from small_agent.apps.cli_render import (
    console,
    render_patch,
    render_report,
    render_task_result,
)
from small_agent.core.recovery import SimpleRecoveryPolicy
from small_agent.core.registry import (
    ModelRegistry,
    SkillRegistry,
    ToolRegistry,
    VerifierRegistry,
)
from small_agent.core.runtime import AgentRuntime
from small_agent.core.task import Task
from small_agent.core.verifier import SchemaVerifier, ToolResultVerifier
from small_agent.skills.code_debug.skill import CodeDebugSkill

app = typer.Typer(help="small-agent: Small-model Agent Runtime CLI")


@app.callback(invoke_without_command=True)
def main():
    """small-agent: Small-model Agent Runtime CLI. Use `debug` command to debug repos."""


@app.command(name="debug")
def debug(
    repo_path: Path = typer.Argument(..., help="Path to the repository to debug"),
    run: str = typer.Option(..., "--run", help="Command to run (e.g. 'python main.py')"),
    goal: str = typer.Option("Fix the runtime error with minimal changes.", "--goal"),
    error_log: Path | None = typer.Option(None, "--error-log"),
    model: str = typer.Option("dummy", "--model"),
    max_retries: int | None = typer.Option(None, "--max-retries"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    apply: bool = typer.Option(True, "--apply"),
):
    """Debug a repository by running a command, diagnosing errors, and proposing a fix."""
    repo_path = repo_path.resolve()
    if not repo_path.exists():
        console.print(f"[red]Error: path '{repo_path}' does not exist.[/red]")
        raise typer.Exit(code=1)

    console.print("[bold]small-agent debug[/bold]")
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

    runtime = AgentRuntime(
        tools, verifiers, skills, models, events, SimpleRecoveryPolicy(), model
    )

    # Run
    console.print()
    result = runtime.run(task)

    # Render
    console.print()
    for _i, sr in enumerate(result.state.step_runs):
        verif = sr.verification.passed if sr.verification else "?"
        console.print(
            f"[dim]Step '{sr.step_id}' attempt {sr.attempt}: "
            f"verification={verif}[/dim]"
        )

    render_task_result(result.status, result.summary)

    # Show artifacts
    for a in result.artifacts:
        if a.type == "patch" and a.content:
            render_patch(a.content)

    if result.status == "completed":
        final = next(
            (
                sr.model_output
                for sr in result.state.step_runs
                if sr.step_id == "final_report" and sr.model_output
            ),
            None,
        )
        if final and final.get("parsed"):
            render_report(final["parsed"])

        console.print(f"\n[dim]Trace: {trace_dir / task.id}.jsonl[/dim]")


if __name__ == "__main__":
    app()
