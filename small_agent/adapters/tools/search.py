"""SearchCode tool — search codebase for keywords using ripgrep or Python fallback."""

import shutil
import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from small_agent.core.tool import Tool, ToolContext, ToolResult

IGNORE = {
    ".git", "__pycache__", ".venv", "node_modules", "dist", "build",
    ".pytest_cache", ".mypy_cache",
}


class SearchCodeInput(BaseModel):
    repo_path: str
    query: str
    max_results: int = Field(default=20, ge=1, le=200)
    include_extensions: list[str] | None = None


class SearchCodeTool(Tool):
    name = "search_code"
    description = "Search code for a keyword, using ripgrep if available."
    input_schema = SearchCodeInput

    def run(self, input: BaseModel, context: ToolContext) -> ToolResult:
        inp = SearchCodeInput.model_validate(input.model_dump())
        root = Path(inp.repo_path).resolve()
        if not root.exists():
            return ToolResult(ok=False, error=f"Not found: {root}")
        if shutil.which("rg"):
            return self._rg(inp, root)
        return self._py(inp, root)

    def _rg(self, inp, root):
        args = [
            "rg", "--no-heading", "--line-number", "--color", "never", "-n",
            "--max-count", str(inp.max_results),
        ]
        if inp.include_extensions:
            for e in inp.include_extensions:
                args.extend(["--type-add", f"c:*{e}"])
                args.append("--type")
                args.append("c")
        args.extend([inp.query, str(root)])
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=30)
        except Exception:
            return ToolResult(ok=False, error="rg failed")
        matches = []
        for line in proc.stdout.strip().splitlines()[: inp.max_results]:
            p = line.split(":", 2)
            if len(p) >= 3:
                try:
                    rel = str(Path(p[0]).relative_to(root))
                except ValueError:
                    rel = p[0]
                matches.append(
                    {
                        "file_path": rel,
                        "line_number": int(p[1]),
                        "line_text": p[2].strip(),
                        "score": 1.0,
                    }
                )
        return ToolResult(
            ok=True,
            data={"matches": matches, "count": len(matches), "query": inp.query},
        )

    def _py(self, inp, root):
        exts = inp.include_extensions or [
            ".py", ".js", ".ts", ".rs", ".go", ".java", ".c", ".h", ".cpp",
            ".rb", ".sh", ".yaml", ".yml", ".toml", ".json", ".md", ".txt",
        ]
        matches = []
        ql = inp.query.lower()
        for ext in exts:
            for fp in root.rglob(f"*{ext}"):
                if set(fp.relative_to(root).parts) & IGNORE:
                    continue
                try:
                    for i, line in enumerate(
                        fp.read_text(errors="replace").splitlines(), 1
                    ):
                        if ql in line.lower():
                            matches.append(
                                {
                                    "file_path": str(fp.relative_to(root)),
                                    "line_number": i,
                                    "line_text": line.strip(),
                                    "score": 0.5 if inp.query not in line else 1.0,
                                }
                            )
                            if len(matches) >= inp.max_results:
                                break
                except Exception:
                    continue
                if len(matches) >= inp.max_results:
                    break
            if len(matches) >= inp.max_results:
                break
        return ToolResult(
            ok=True,
            data={"matches": matches, "count": len(matches), "query": inp.query},
        )
