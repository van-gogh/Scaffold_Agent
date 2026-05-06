"""Tests for tool implementations."""
from datetime import datetime

import pytest

from small_agent.adapters.tools.filesystem import (
    ListFilesInput,
    ListFilesTool,
    ReadFileInput,
    ReadFileTool,
)
from small_agent.adapters.tools.git import GitDiffInput, GitDiffTool
from small_agent.adapters.tools.patch import ApplyPatchInput, ApplyPatchTool
from small_agent.adapters.tools.search import SearchCodeInput, SearchCodeTool
from small_agent.adapters.tools.shell import RunShellInput, RunShellTool
from small_agent.core.state import TaskState
from small_agent.core.task import Task
from small_agent.core.tool import ToolContext, ToolResult


@pytest.fixture
def tmp_repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.py").write_text("print('hello')")
    (tmp_path / ".git").mkdir()
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "node_modules").mkdir()
    return tmp_path

@pytest.fixture
def ctx(tmp_repo):
    return ToolContext(
        task=Task(id="t1", type="test", user_goal="g", inputs={}, created_at=datetime.now()),
        state=TaskState(task_id="t1", status="running"),
        working_dir=tmp_repo,
    )


class TestListFilesTool:
    def test_excludes_ignored(self, tmp_repo, ctx):
        tool = ListFilesTool()
        r = tool.run(ListFilesInput(repo_path=str(tmp_repo)), ctx)
        assert r.ok
        files = [i["path"] for i in r.data["files"]]
        assert any("main.py" in f for f in files)
        assert not any(".git" in f for f in files)
        assert not any("__pycache__" in f for f in files)

    def test_max_depth(self, tmp_repo, ctx):
        (tmp_repo / "a/b").mkdir(parents=True)
        (tmp_repo / "a/b/c.py").write_text("x")
        (tmp_repo / "a/d.py").write_text("y")
        tool = ListFilesTool()
        r = tool.run(ListFilesInput(repo_path=str(tmp_repo), max_depth=1), ctx)
        files = [i["path"] for i in r.data["files"]]
        assert any("a" in f for f in files)
        assert not any("c.py" in f for f in files)

    def test_nonexistent_path(self, ctx):
        r = ListFilesTool().run(ListFilesInput(repo_path="/nonexistent/path/xyz"), ctx)
        assert not r.ok


class TestReadFileTool:
    def test_reads_file(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path=str(tmp_repo / "src/main.py")), ctx)
        assert r.ok
        assert "hello" in r.data["content"]

    def test_blocks_outside_repo(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path="/etc/passwd"), ctx)
        assert not r.ok

    def test_start_line(self, tmp_repo, ctx):
        (tmp_repo / "multi.py").write_text("line1\nline2\nline3\n")
        inp = ReadFileInput(file_path=str(tmp_repo / "multi.py"), start_line=1)
        r = ReadFileTool().run(inp, ctx)
        assert r.ok
        assert "line2" in r.data["content"]
        assert "line1" not in r.data["content"]

    def test_respects_max_chars(self, tmp_repo, ctx):
        (tmp_repo / "big.py").write_text("x" * 10000)
        inp = ReadFileInput(file_path=str(tmp_repo / "big.py"), max_chars=500)
        r = ReadFileTool().run(inp, ctx)
        assert r.ok
        assert len(r.data["content"]) <= 500
        assert r.data["truncated"] is True


class TestRunShellTool:
    def test_simple(self, ctx):
        r = RunShellTool().run(RunShellInput(command="echo hello"), ctx)
        assert r.ok and "hello" in r.data["stdout"]

    def test_failed_cmd(self, ctx):
        r = RunShellTool().run(RunShellInput(command="exit 1"), ctx)
        assert not r.ok and r.data["return_code"] == 1

    def test_blocks_dangerous(self, ctx):
        r = RunShellTool().run(RunShellInput(command="rm -rf /"), ctx)
        assert not r.ok and "dangerous" in r.error.lower()

    def test_timeout(self, ctx):
        r = RunShellTool().run(RunShellInput(command="sleep 10", timeout=1), ctx)
        assert not r.ok and "timeout" in r.error.lower()


class TestSearchCodeTool:
    def test_finds_match(self, tmp_repo, ctx):
        (tmp_repo / "u.py").write_text("def calc(a,b): return a+b\n")
        r = SearchCodeTool().run(SearchCodeInput(repo_path=str(tmp_repo), query="calc"), ctx)
        assert r.ok and len(r.data["matches"]) >= 1

    def test_max_results(self, tmp_repo, ctx):
        for i in range(10):
            (tmp_repo / f"f{i}.py").write_text(f"# m{i}\n")
        r = SearchCodeTool().run(
            SearchCodeInput(repo_path=str(tmp_repo), query="m", max_results=3), ctx
        )
        assert len(r.data["matches"]) <= 3

    def test_extension_filter(self, tmp_repo, ctx):
        (tmp_repo / "a.py").write_text("TODO")
        (tmp_repo / "b.txt").write_text("TODO")
        r = SearchCodeTool().run(
            SearchCodeInput(
                repo_path=str(tmp_repo), query="TODO", include_extensions=[".py"]
            ),
            ctx,
        )
        for m in r.data["matches"]:
            assert m["file_path"].endswith(".py")


class TestApplyPatchTool:
    def test_simple_patch(self, tmp_repo, ctx):
        (tmp_repo / "t.py").write_text("old\nkeep\n")
        patch = (
            "--- a/t.py\n+++ b/t.py\n@@ -1,2 +1,2 @@\n-old\n+new\n keep"
        )
        r = ApplyPatchTool().run(
            ApplyPatchInput(
                repo_path=str(tmp_repo),
                patch_content=patch,
                target_file="t.py",
            ),
            ctx,
        )
        assert r.ok
        assert "new" in (tmp_repo / "t.py").read_text()

    def test_rejects_garbage(self, tmp_repo, ctx):
        r = ApplyPatchTool().run(
            ApplyPatchInput(repo_path=str(tmp_repo), patch_content="not a patch"), ctx
        )
        assert not r.ok


class TestGitDiffTool:
    def test_handles_non_git(self, tmp_repo, ctx):
        r = GitDiffTool().run(GitDiffInput(repo_path=str(tmp_repo)), ctx)
        assert isinstance(r, ToolResult)  # must not crash
