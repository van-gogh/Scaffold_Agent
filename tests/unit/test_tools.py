"""Tests for tool implementations."""
import pytest
from pathlib import Path
from datetime import datetime
from small_agent.core.task import Task
from small_agent.core.state import TaskState
from small_agent.core.tool import ToolContext
from small_agent.adapters.tools.filesystem import ListFilesTool, ListFilesInput, ReadFileTool, ReadFileInput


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


class TestReadFileTool:
    def test_reads_file(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path=str(tmp_repo / "src/main.py")), ctx)
        assert r.ok
        assert "hello" in r.data["content"]

    def test_blocks_outside_repo(self, tmp_repo, ctx):
        r = ReadFileTool().run(ReadFileInput(file_path="/etc/passwd"), ctx)
        assert not r.ok

    def test_respects_max_chars(self, tmp_repo, ctx):
        (tmp_repo / "big.py").write_text("x" * 10000)
        r = ReadFileTool().run(ReadFileInput(file_path=str(tmp_repo / "big.py"), max_chars=500), ctx)
        assert r.ok
        assert len(r.data["content"]) <= 500
        assert r.data["truncated"] is True
