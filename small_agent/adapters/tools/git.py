"""GitDiff tool — get git diff of the working tree."""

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
        wd = context.working_dir
        if wd is not None:
            try:
                root.relative_to(wd.resolve())
            except ValueError:
                return ToolResult(ok=False, error="Access denied: outside working directory")
        if not (root / ".git").exists():
            return ToolResult(ok=False, error="Not a git repository")
        try:
            proc = subprocess.run(
                ["git", "diff"],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(root),
            )
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        return ToolResult(
            ok=True,
            data={"diff": proc.stdout, "has_changes": bool(proc.stdout.strip())},
        )
