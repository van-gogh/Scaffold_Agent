"""Filesystem tools: ListFiles and ReadFile."""
import os
from pathlib import Path

from pydantic import BaseModel, Field

from small_agent.core.tool import Tool, ToolContext, ToolResult

IGNORE = {".git","__pycache__",".venv","node_modules","dist","build",".pytest_cache",
          ".mypy_cache",".ruff_cache",".idea",".vscode",".DS_Store"}


class ListFilesInput(BaseModel):
    repo_path: str
    max_depth: int = Field(default=5, ge=1, le=20)


class ListFilesTool(Tool):
    name = "list_files"
    description = "List files in a directory, excluding common ignore patterns."
    input_schema = ListFilesInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ListFilesInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        wd = context.working_dir
        if wd is not None:
            try:
                root.relative_to(wd.resolve())
            except ValueError:
                return ToolResult(ok=False, error="Access denied: outside working directory")
        if not root.exists():
            return ToolResult(ok=False, error=f"Path does not exist: {root}")
        files: list[dict] = []
        for dirpath, dirnames, filenames in os.walk(root):
            rel = Path(dirpath).relative_to(root)
            if len(rel.parts) > inp.max_depth:
                dirnames.clear()
                continue
            dirnames[:] = [d for d in dirnames if d not in IGNORE]
            for fn in filenames:
                fp = Path(dirpath) / fn
                files.append(
                    {"path": str(fp.relative_to(root)),
                     "size": fp.stat().st_size, "is_file": True},
                )
        return ToolResult(ok=True, data={"files": files, "count": len(files)})


class ReadFileInput(BaseModel):
    file_path: str
    max_chars: int = Field(default=50000, ge=1, le=200000)
    start_line: int = Field(default=0, ge=0)


class ReadFileTool(Tool):
    name = "read_file"
    description = "Read a file's content, with character and path limits."
    input_schema = ReadFileInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = ReadFileInput.model_validate(input.model_dump())
        fp = Path(inp.file_path).resolve()
        wd = context.working_dir
        if wd is None:
            return ToolResult(
                ok=False,
                error="Working directory not set — cannot enforce path confinement",
            )
        try:
            fp.relative_to(wd.resolve())
        except ValueError:
            return ToolResult(ok=False, error="Access denied: outside working directory")
        if not fp.is_file():
            return ToolResult(ok=False, error=f"Not found: {fp}")
        try:
            content = fp.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            return ToolResult(ok=False, error=str(e))
        lines = content.splitlines()
        if inp.start_line > 0:
            lines = lines[inp.start_line:]
        text = "\n".join(lines)
        truncated = len(text) > inp.max_chars
        if truncated:
            text = text[:inp.max_chars]
        return ToolResult(ok=True, data={
            "file_path": str(fp), "content": text, "total_chars": len(content),
            "returned_chars": len(text), "truncated": truncated, "lines": len(lines),
        })
