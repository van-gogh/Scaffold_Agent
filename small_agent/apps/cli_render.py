"""Rich terminal rendering for the small-agent CLI."""
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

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
    status_text = "passed" if passed else "retrying"
    console.print(
        f"  [{color}]Step '{step_name}' {status_text} (attempt {attempt})[/{color}]"
    )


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
