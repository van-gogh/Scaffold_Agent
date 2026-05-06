"""RunShell tool — execute shell commands with safety checks and timeout."""

import subprocess

from pydantic import BaseModel, Field

from small_agent.core.tool import Tool, ToolContext, ToolResult

DANGEROUS = ["rm -rf /", "mkfs.", "dd if=", "> /dev/sda", ":(){ :|:& };:"]


class RunShellInput(BaseModel):
    command: str
    timeout: int = Field(default=300, ge=1, le=600)
    cwd: str | None = None


class RunShellTool(Tool):
    name = "run_shell"
    description = "Run a shell command with timeout and safety checks."
    input_schema = RunShellInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = RunShellInput.model_validate(input.model_dump())
        cl = inp.command.lower().replace(" ", "")
        for p in DANGEROUS:
            if p.replace(" ", "") in cl:
                return ToolResult(ok=False, error="Blocked dangerous command pattern")
        cwd = inp.cwd or (str(context.working_dir) if context.working_dir else None)
        try:
            proc = subprocess.run(
                inp.command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=inp.timeout,
                cwd=cwd,
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                ok=False,
                error=f"Command timeout after {inp.timeout}s",
                data={"command": inp.command, "return_code": -1},
            )
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        return ToolResult(
            ok=proc.returncode == 0,
            data={
                "command": inp.command,
                "return_code": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
            },
            error=None if proc.returncode == 0 else f"Exit {proc.returncode}",
        )
