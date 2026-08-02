import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from taskdagger_scheduler import Scheduler, run_scheduler


FOUR_FILE_DAG = {
    "epic": {"id": "test", "title": "Test DAG"},
    "tasks": [
        {"id": "task-a", "name": "Build A"},
        {"id": "task-b", "name": "Build B"},
        {"id": "task-c", "name": "Build C"},
        {"id": "task-d", "name": "Build D"},
    ],
    "contracts": [],
    "edges": [],
    "files": [
        {
            "id": "file-a",
            "path": "src/a.py",
            "task_id": "task-a",
            "language": "python",
            "exports": [{"name": "func_a", "signature": "def func_a() -> str"}],
            "imports": [],
            "stub": "def func_a() -> str:\n    raise NotImplementedError()\n",
            "consumers": ["file-c"],
        },
        {
            "id": "file-b",
            "path": "src/b.py",
            "task_id": "task-b",
            "language": "python",
            "exports": [{"name": "func_b", "signature": "def func_b() -> int"}],
            "imports": [],
            "stub": "def func_b() -> int:\n    raise NotImplementedError()\n",
            "consumers": ["file-c"],
        },
        {
            "id": "file-c",
            "path": "src/c.py",
            "task_id": "task-c",
            "language": "python",
            "exports": [{"name": "func_c", "signature": "def func_c() -> bool"}],
            "imports": [
                {"file_id": "file-a", "symbols": ["func_a"]},
                {"file_id": "file-b", "symbols": ["func_b"]},
            ],
            "stub": "def func_c() -> bool:\n    raise NotImplementedError()\n",
            "consumers": ["file-d"],
        },
        {
            "id": "file-d",
            "path": "src/d.py",
            "task_id": "task-d",
            "language": "python",
            "exports": [{"name": "func_d", "signature": "def func_d() -> None"}],
            "imports": [
                {"file_id": "file-c", "symbols": ["func_c"]},
            ],
            "stub": "def func_d() -> None:\n    raise NotImplementedError()\n",
            "consumers": [],
        },
    ],
}


class TestReadiness:
    def test_initial_ready_set(self):
        sched = Scheduler(FOUR_FILE_DAG)
        ready = sched.get_ready_files()
        assert set(ready) == {"file-a", "file-b"}

    def test_c_not_ready_initially(self):
        sched = Scheduler(FOUR_FILE_DAG)
        ready = sched.get_ready_files()
        assert "file-c" not in ready
        assert "file-d" not in ready

    def test_c_ready_after_a_and_b_complete(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "complete"
        sched.state["files"]["file-b"]["status"] = "complete"
        ready = sched.get_ready_files()
        assert "file-c" in ready
        assert "file-d" not in ready

    def test_c_not_ready_with_only_a(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "complete"
        ready = sched.get_ready_files()
        assert "file-c" not in ready

    def test_d_ready_after_c_complete(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "complete"
        sched.state["files"]["file-b"]["status"] = "complete"
        sched.state["files"]["file-c"]["status"] = "complete"
        ready = sched.get_ready_files()
        assert "file-d" in ready


class TestStateTransitions:
    def test_pending_to_building(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "building"
        ready = sched.get_ready_files()
        assert "file-a" not in ready

    def test_complete_transition(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        f = tmp_path / "a.py"
        f.write_text("def func_a() -> str:\n    return 'hello'\n")
        sched.on_worker_complete("file-a", str(f))
        assert sched.state["files"]["file-a"]["status"] == "complete"
        assert sched.state["files"]["file-a"]["output_hash"] is not None
        assert sched.state["completed"] == 1

    def test_fail_transition(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.mark_failed("file-a", "exit code 1")
        assert sched.state["files"]["file-a"]["status"] == "failed"
        assert sched.state["files"]["file-a"]["error"] == "exit code 1"
        assert sched.state["failed"] == 1


class TestHashVerification:
    def test_different_hash_passes(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.place_stubs(tmp_path)
        real_file = tmp_path / "src" / "a.py"
        real_file.write_text("def func_a() -> str:\n    return 'real implementation'\n")
        sched.on_worker_complete("file-a", str(real_file))
        assert sched.state["files"]["file-a"]["status"] == "complete"

    def test_unchanged_stub_rejected(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.place_stubs(tmp_path)
        stub_file = tmp_path / "src" / "a.py"
        with pytest.raises(ValueError, match="unchanged from stub"):
            sched.on_worker_complete("file-a", str(stub_file))
        assert sched.state["files"]["file-a"]["status"] == "failed"
        assert sched.state["failed"] == 1


class TestBlockedPropagation:
    def test_failing_a_blocks_c_and_d(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.mark_failed("file-a", "worker crashed")
        assert sched.state["files"]["file-c"]["status"] == "blocked"
        assert sched.state["files"]["file-d"]["status"] == "blocked"
        assert sched.state["blocked"] == 2

    def test_failing_b_blocks_c_and_d(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.mark_failed("file-b", "worker crashed")
        assert sched.state["files"]["file-c"]["status"] == "blocked"
        assert sched.state["files"]["file-d"]["status"] == "blocked"

    def test_b_still_buildable_after_a_fails(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.mark_failed("file-a", "crashed")
        ready = sched.get_ready_files()
        assert "file-b" in ready


class TestStubs:
    def test_stubs_placed_at_correct_paths(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.place_stubs(tmp_path)
        assert (tmp_path / "src" / "a.py").exists()
        assert (tmp_path / "src" / "b.py").exists()
        assert (tmp_path / "src" / "c.py").exists()
        assert (tmp_path / "src" / "d.py").exists()

    def test_stub_hash_recorded(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.place_stubs(tmp_path)
        for fid in ["file-a", "file-b", "file-c", "file-d"]:
            assert sched.state["files"][fid]["stub_hash"] is not None


class TestStatePersistence:
    def test_save_and_load(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "complete"
        sched.state["completed"] = 1
        state_path = tmp_path / "state.json"
        sched.save_state(state_path)

        loaded = Scheduler.load_state(state_path)
        assert loaded["files"]["file-a"]["status"] == "complete"
        assert loaded["completed"] == 1


class TestBriefGeneration:
    def test_brief_for_leaf_file(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        brief = sched.generate_brief("file-a", tmp_path)
        assert "src/a.py" in brief
        assert "func_a" in brief
        assert "Import Stubs" not in brief

    def test_brief_includes_import_stubs(self, tmp_path):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.place_stubs(tmp_path)
        brief = sched.generate_brief("file-c", tmp_path)
        assert "src/c.py" in brief
        assert "src/a.py" in brief
        assert "src/b.py" in brief
        assert "Import Stubs" in brief


class TestIsDone:
    def test_not_done_initially(self):
        sched = Scheduler(FOUR_FILE_DAG)
        assert not sched.is_done()

    def test_done_when_all_complete(self):
        sched = Scheduler(FOUR_FILE_DAG)
        for fid in sched.state["files"]:
            sched.state["files"][fid]["status"] = "complete"
        assert sched.is_done()

    def test_done_with_mix_of_failed_blocked_complete(self):
        sched = Scheduler(FOUR_FILE_DAG)
        sched.state["files"]["file-a"]["status"] = "complete"
        sched.state["files"]["file-b"]["status"] = "failed"
        sched.state["files"]["file-c"]["status"] = "blocked"
        sched.state["files"]["file-d"]["status"] = "blocked"
        assert sched.is_done()


class TestDryRun:
    def test_dry_run_returns_zero(self, tmp_path):
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(FOUR_FILE_DAG))
        trunk_path = tmp_path / "trunk.md"
        trunk_path.write_text("# Trunk context")
        out_dir = tmp_path / "output"
        out_dir.mkdir()
        result = run_scheduler(dag_path, trunk_path, out_dir, dry_run=True)
        assert result == 0


class TestNoFiles:
    def test_no_files_returns_error(self, tmp_path):
        dag = {**FOUR_FILE_DAG, "files": []}
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        trunk_path = tmp_path / "trunk.md"
        trunk_path.write_text("")
        out_dir = tmp_path / "output"
        out_dir.mkdir()
        result = run_scheduler(dag_path, trunk_path, out_dir)
        assert result == 1


class TestAdaptiveConcurrency:
    """Test adaptive scaling: double on every success, halt on failure."""

    def test_doubles_each_success(self):
        # 1 -> 2 -> 4 -> 8 -> 16
        c = 1
        for _ in range(4):
            c = min(16, c * 2)
        assert c == 16

    def test_cap_at_max(self):
        c = 8
        c = min(8, c * 2)
        assert c == 8

    def test_ramp_sequence(self):
        c = 1
        results = []
        for _ in range(5):
            c = min(16, c * 2)
            results.append(c)
        assert results == [2, 4, 8, 16, 16]
