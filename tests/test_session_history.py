"""Tests for scripts/session_history.py.

These exist because session_history.py runs as a UserPromptSubmit hook —
code that gates the interaction loop. A crash here bricks the session
with no way to recover from inside it. Every failure surface that a
fresh environment could hit gets tested before the hook is committed.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import session_history as sh


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_db(tmp_path):
    """In-memory-like DB at a temp path."""
    db_path = str(tmp_path / "test.db")
    db = sh.init_db(db_path)
    yield db
    db.close()


@pytest.fixture
def sample_jsonl(tmp_path):
    """A minimal valid JSONL session log."""
    lines = [
        {"type": "queue-operation", "sessionId": "sess-001",
         "timestamp": "2026-09-01T00:00:00Z", "content": "hello world"},
        {"type": "assistant", "sessionId": "sess-001",
         "timestamp": "2026-09-01T00:00:01Z", "gitBranch": "main",
         "message": {"model": "opus-5", "content": [
             {"type": "text", "text": "Hi there."},
             {"type": "tool_use", "name": "Read", "id": "tu-1",
              "input": {"file_path": "/foo/bar.py"}},
         ]}},
        {"type": "user", "sessionId": "sess-001",
         "timestamp": "2026-09-01T00:00:02Z",
         "message": {"content": [
             {"type": "tool_result", "tool_use_id": "tu-1",
              "content": [{"type": "text", "text": "file contents here"}]},
         ]}},
    ]
    p = tmp_path / "projects" / "test-project"
    p.mkdir(parents=True)
    f = p / "session.jsonl"
    f.write_text("\n".join(json.dumps(e) for e in lines) + "\n")
    return tmp_path


# ---------------------------------------------------------------------------
# THE HARDLOCK TESTS — these catch the bug that bricked the session
# ---------------------------------------------------------------------------

class TestHookSafety:
    """Failure modes that occur when running as a UserPromptSubmit hook
    in a fresh environment."""

    def test_ingest_nonexistent_logs_directory(self, tmp_db, tmp_path):
        """The exact bug: ~/.claude/projects/ doesn't exist in CCR."""
        missing = str(tmp_path / "does" / "not" / "exist")
        result = sh.ingest_all(tmp_db, missing, quiet=True)
        assert result == 0

    def test_ingest_empty_logs_directory(self, tmp_db, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        result = sh.ingest_all(tmp_db, str(empty), quiet=True)
        assert result == 0

    def test_correlate_nonexistent_repo(self, tmp_db, tmp_path):
        missing = str(tmp_path / "no-repo")
        result = sh.correlate_commits(tmp_db, missing)
        assert result == 0

    def test_correlate_non_git_directory(self, tmp_db, tmp_path):
        not_git = tmp_path / "not-git"
        not_git.mkdir()
        result = sh.correlate_commits(tmp_db, str(not_git))
        assert result == 0

    def test_cli_exit_code_missing_logs(self, tmp_path):
        """The integration test: run the actual CLI the hook runs,
        against a missing logs dir, and verify exit 0."""
        script = str(Path(__file__).resolve().parent.parent / "scripts" / "session_history.py")
        db = str(tmp_path / "test.db")
        logs = str(tmp_path / "nonexistent")
        result = subprocess.run(
            [sys.executable, script, "--db", db, "--logs", logs, "-q", "ingest",
             "--repo", str(tmp_path)],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"

    def test_cli_exit_code_empty_logs(self, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        script = str(Path(__file__).resolve().parent.parent / "scripts" / "session_history.py")
        db = str(tmp_path / "test.db")
        result = subprocess.run(
            [sys.executable, script, "--db", db, "--logs", str(empty), "-q", "ingest",
             "--repo", str(tmp_path)],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"

    def test_cli_no_subcommand_exit_code(self, tmp_path):
        script = str(Path(__file__).resolve().parent.parent / "scripts" / "session_history.py")
        result = subprocess.run(
            [sys.executable, script, "--db", str(tmp_path / "test.db")],
            capture_output=True, text=True, timeout=10,
        )
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# Ingestion — valid data
# ---------------------------------------------------------------------------

class TestIngestSession:

    def test_ingest_valid_jsonl(self, tmp_db, sample_jsonl):
        jsonl = sample_jsonl / "projects" / "test-project" / "session.jsonl"
        n = sh.ingest_session(tmp_db, jsonl)
        assert n == 3

        sessions = tmp_db.execute("SELECT * FROM sessions").fetchall()
        assert len(sessions) == 1
        assert sessions[0][0] == "sess-001"

        turns = tmp_db.execute("SELECT * FROM turns ORDER BY turn_index").fetchall()
        assert len(turns) == 3

    def test_ingest_records_file_operations(self, tmp_db, sample_jsonl):
        jsonl = sample_jsonl / "projects" / "test-project" / "session.jsonl"
        sh.ingest_session(tmp_db, jsonl)
        ops = tmp_db.execute("SELECT operation, file_path FROM file_operations").fetchall()
        assert ("read", "/foo/bar.py") in ops

    def test_ingest_incremental(self, tmp_db, sample_jsonl):
        jsonl = sample_jsonl / "projects" / "test-project" / "session.jsonl"
        n1 = sh.ingest_session(tmp_db, jsonl)
        assert n1 == 3
        n2 = sh.ingest_session(tmp_db, jsonl)
        assert n2 == 0

    def test_ingest_incremental_appended(self, tmp_db, sample_jsonl):
        jsonl = sample_jsonl / "projects" / "test-project" / "session.jsonl"
        sh.ingest_session(tmp_db, jsonl)
        with open(jsonl, "a") as f:
            f.write(json.dumps({
                "type": "assistant", "sessionId": "sess-001",
                "timestamp": "2026-09-01T00:00:03Z",
                "message": {"content": [{"type": "text", "text": "more"}]},
            }) + "\n")
        n = sh.ingest_session(tmp_db, jsonl)
        assert n == 1

    def test_ingest_all_walks_subdirectories(self, tmp_db, sample_jsonl):
        n = sh.ingest_all(tmp_db, str(sample_jsonl / "projects"), quiet=True)
        assert n == 3

    def test_ingest_all_skips_subagents(self, tmp_db, tmp_path):
        d = tmp_path / "projects" / "subagents"
        d.mkdir(parents=True)
        (d / "agent.jsonl").write_text(
            json.dumps({"type": "system", "timestamp": "2026-09-01T00:00:00Z"}) + "\n"
        )
        n = sh.ingest_all(tmp_db, str(tmp_path / "projects"), quiet=True)
        assert n == 0


# ---------------------------------------------------------------------------
# Ingestion — malformed / hostile data
# ---------------------------------------------------------------------------

class TestIngestRobustness:

    def test_malformed_json_lines(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "bad.jsonl"
        f.write_text("not json\n{bad json\n\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 0

    def test_mixed_valid_invalid_lines(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "mixed.jsonl"
        lines = [
            "garbage",
            json.dumps({"type": "queue-operation", "sessionId": "s1",
                         "timestamp": "2026-09-01T00:00:00Z", "content": "hi"}),
            "{truncated",
        ]
        f.write_text("\n".join(lines) + "\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 1

    def test_empty_jsonl_file(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        (d / "empty.jsonl").write_text("")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 0

    def test_unknown_event_types(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "unknown.jsonl"
        f.write_text(json.dumps({
            "type": "alien-event", "sessionId": "s2",
            "timestamp": "2026-09-01T00:00:00Z",
        }) + "\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 0

    def test_missing_fields_in_events(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "sparse.jsonl"
        f.write_text(json.dumps({"type": "assistant"}) + "\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 1

    def test_assistant_with_non_dict_content_blocks(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "nondict.jsonl"
        f.write_text(json.dumps({
            "type": "assistant", "sessionId": "s3",
            "timestamp": "2026-09-01T00:00:00Z",
            "message": {"content": ["just a string", 42, None]},
        }) + "\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 1

    def test_tool_result_with_string_content(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        f = d / "strresult.jsonl"
        f.write_text(json.dumps({
            "type": "user", "sessionId": "s4",
            "timestamp": "2026-09-01T00:00:00Z",
            "message": {"content": [
                {"type": "tool_result", "tool_use_id": "tu-x",
                 "content": ["raw string result"]},
            ]},
        }) + "\n")
        n = sh.ingest_all(tmp_db, str(d), quiet=True)
        assert n == 1

    def test_very_large_tool_result_truncated(self, tmp_db, tmp_path):
        d = tmp_path / "logs"
        d.mkdir()
        big = "x" * 20000
        f = d / "big.jsonl"
        f.write_text(json.dumps({
            "type": "user", "sessionId": "s5",
            "timestamp": "2026-09-01T00:00:00Z",
            "message": {"content": [
                {"type": "tool_result", "tool_use_id": "tu-y",
                 "content": [{"type": "text", "text": big}]},
            ]},
        }) + "\n")
        sh.ingest_all(tmp_db, str(d), quiet=True)
        stored = tmp_db.execute(
            "SELECT content FROM content_blocks WHERE block_type='tool_result'"
        ).fetchone()[0]
        assert len(stored) < 20000
        assert "truncated" in stored


# ---------------------------------------------------------------------------
# extract_file_ops
# ---------------------------------------------------------------------------

class TestExtractFileOps:

    def test_none_input(self):
        assert sh.extract_file_ops("Read", None) == []

    def test_empty_dict(self):
        assert sh.extract_file_ops("Read", {}) == []

    def test_string_json_input(self):
        ops = sh.extract_file_ops("Read", '{"file_path": "/tmp/x.py"}')
        assert ops == [("read", "/tmp/x.py")]

    def test_invalid_string_input(self):
        assert sh.extract_file_ops("Read", "not json") == []

    def test_read(self):
        assert sh.extract_file_ops("Read", {"file_path": "/a/b.py"}) == [("read", "/a/b.py")]

    def test_edit(self):
        assert sh.extract_file_ops("Edit", {"file_path": "/a/b.py"}) == [("edit", "/a/b.py")]

    def test_write(self):
        assert sh.extract_file_ops("Write", {"file_path": "/a/b.py"}) == [("write", "/a/b.py")]

    def test_glob(self):
        assert sh.extract_file_ops("Glob", {"pattern": "**/*.md"}) == [("glob", "**/*.md")]

    def test_grep(self):
        assert sh.extract_file_ops("Grep", {"pattern": "foo"}) == [("grep", "foo")]

    def test_bash_multiedit_read(self):
        ops = sh.extract_file_ops("Bash", {"command": "./multiedit read --granularity 10 foo.md"})
        assert ("read", "foo.md") in ops

    def test_bash_git_commit(self):
        ops = sh.extract_file_ops("Bash", {"command": "git commit -m 'test'"})
        assert ops[0][0] == "git_commit"

    def test_unknown_tool(self):
        assert sh.extract_file_ops("UnknownTool", {"anything": "whatever"}) == []


# ---------------------------------------------------------------------------
# DB init
# ---------------------------------------------------------------------------

class TestInitDb:

    def test_creates_tables(self, tmp_path):
        db = sh.init_db(str(tmp_path / "new.db"))
        tables = [r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        db.close()
        for expected in ["sessions", "turns", "content_blocks", "file_operations", "git_commits"]:
            assert expected in tables

    def test_idempotent(self, tmp_path):
        p = str(tmp_path / "idem.db")
        db1 = sh.init_db(p)
        db1.close()
        db2 = sh.init_db(p)
        tables = [r[0] for r in db2.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        db2.close()
        assert "sessions" in tables
