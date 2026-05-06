"""ApplyPatch tool — apply unified diff patches to files."""

import subprocess
from pathlib import Path

from pydantic import BaseModel

from small_agent.core.tool import Tool, ToolContext, ToolResult


class ApplyPatchInput(BaseModel):
    repo_path: str
    patch_content: str
    target_file: str | None = None


class ApplyPatchTool(Tool):
    name = "apply_patch"
    description = "Apply a unified diff patch. Uses system patch command with simplified fallback."
    input_schema = ApplyPatchInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ApplyPatchInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not root.exists():
            return ToolResult(ok=False, error=f"Not found: {root}")
        patch = inp.patch_content
        if not any(m in patch for m in ["--- ", "+++ ", "@@ "]):
            return ToolResult(ok=False, error="Not a unified diff")
        try:
            proc = subprocess.run(
                ["patch", "-p1", "--dry-run", "--force"],
                input=patch,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(root),
            )
            if proc.returncode != 0:
                return ToolResult(
                    ok=False, error=f"Dry-run failed: {proc.stderr.strip()}"
                )
            proc = subprocess.run(
                ["patch", "-p1", "--force"],
                input=patch,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(root),
            )
            if proc.returncode != 0:
                return ToolResult(
                    ok=False, error=f"Apply failed: {proc.stderr.strip()}"
                )
            return ToolResult(
                ok=True,
                data={"stdout": proc.stdout.strip()},
                metadata={"patch_applied": True},
            )
        except FileNotFoundError:
            return self._simple(root, patch, inp.target_file)
        except Exception as e:
            return ToolResult(ok=False, error=str(e))

    def _simple(self, root, patch, target_file):
        lines = patch.splitlines()
        fname = target_file
        old, new = [], []
        for line in lines:
            if line.startswith("--- ") and not fname:
                fname = line[4:].split("\t")[0].replace("a/", "")
            elif line.startswith("+++ ") and not fname:
                fname = line[4:].split("\t")[0].replace("b/", "")
            elif line.startswith("-"):
                old.append(line[1:])
            elif line.startswith("+"):
                new.append(line[1:])
            elif line.startswith(" "):
                old.append(line[1:])
                new.append(line[1:])
        if not fname:
            return ToolResult(ok=False, error="Cannot determine target file")
        target = root / fname
        if not target.exists():
            return ToolResult(ok=False, error=f"File not found: {target}")
        content = target.read_text()
        ob = "\n".join(old)
        nb = "\n".join(new)
        if ob not in content:
            return ToolResult(
                ok=False, error="Old content not found — patch may not apply"
            )
        target.write_text(content.replace(ob, nb, 1))
        return ToolResult(
            ok=True,
            data={"applied_to": str(target)},
            metadata={"patch_applied": True},
        )
