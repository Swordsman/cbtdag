"""Regression tests for WO-15: CLI state machine bugs.

Covers:
  1. freeze-contract reverses break-contract (consumer unblocking)
  2. Chunk rollup via init cross-reference and complete
  3. ready --tier filtering
  4. verify-state detects contradictions
"""

import importlib.util
import json
import pytest
from pathlib import Path

_cli_path = Path(__file__).parent.parent / "taskdagger-cli.py"
_spec = importlib.util.spec_from_file_location("taskdagger_cli", _cli_path)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


# ============================================================
# Fixtures: minimal DAGs and states
# ============================================================

def make_dag(contracts=None, chunks=None, tasks=None):
    return {
        "epic": {"id": "test", "title": "Test DAG"},
        "metadata": {"total_tasks": len(tasks or [])},
        "tasks": tasks or [],
        "contracts": contracts or [],
        "chunks": chunks or [],
    }


def init_state(dag, dag_path, state_path, mode="parallel"):
    """Run cmd_init and return the resulting state."""
    cli.cmd_init(dag, None, state_path, dag_path, force=False, mode=mode)
    return cli.load_state(state_path)


# ============================================================
# Bug 1: Freeze does not reverse break
# ============================================================

class TestFreezeReverseBreak:
    """Breaking a contract blocks consumers; re-freezing must unblock them."""

    @pytest.fixture
    def setup(self, tmp_path):
        dag = make_dag(
            tasks=[
                {"id": "provider", "name": "Provider", "dependencies": []},
                {"id": "consumer-a", "name": "Consumer A",
                 "dependencies": ["provider"],
                 "contract_ids": ["c1"],
                 "readiness_mode": "parallel"},
                {"id": "consumer-b", "name": "Consumer B",
                 "dependencies": ["provider"],
                 "contract_ids": ["c1"],
                 "readiness_mode": "parallel"},
            ],
            contracts=[{
                "id": "c1",
                "parties": {"provider": "provider",
                             "consumers": ["consumer-a", "consumer-b"]},
                "fixtures": [{"input": {}, "expected_output": {}}, {"input": {}, "expected_error": {"type": "ValueError"}}],
            }],
        )

        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"

        state = init_state(dag, dag_path, state_path)

        # Freeze first
        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)

        return dag, state, state_path

    def test_break_blocks_consumers(self, setup):
        dag, state, state_path = setup
        cli.cmd_break_contract(dag, state, state_path, "c1", "found defect")
        state = cli.load_state(state_path)

        assert state["tasks"]["consumer-a"]["status"] == "blocked"
        assert state["tasks"]["consumer-a"]["blocked_by"] == "c1"
        assert state["tasks"]["consumer-b"]["status"] == "blocked"

    def test_refreeze_unblocks_consumers(self, setup):
        dag, state, state_path = setup

        # Break
        cli.cmd_break_contract(dag, state, state_path, "c1", "found defect")
        state = cli.load_state(state_path)
        assert state["tasks"]["consumer-a"]["status"] == "blocked"

        # Re-freeze
        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)

        assert state["tasks"]["consumer-a"]["status"] != "blocked"
        assert state["tasks"]["consumer-a"]["blocked_by"] is None
        assert state["tasks"]["consumer-a"]["blocked_reason"] is None
        assert state["tasks"]["consumer-b"]["status"] != "blocked"

    def test_refreeze_with_other_broken_stays_blocked(self, tmp_path):
        """Consumer depending on two contracts stays blocked if only one refreezes."""
        dag = make_dag(
            tasks=[
                {"id": "p1", "name": "P1", "dependencies": []},
                {"id": "p2", "name": "P2", "dependencies": []},
                {"id": "consumer", "name": "Consumer",
                 "dependencies": ["p1", "p2"],
                 "contract_ids": ["c1", "c2"],
                 "readiness_mode": "parallel"},
            ],
            contracts=[
                {"id": "c1",
                 "parties": {"provider": "p1", "consumers": ["consumer"]},
                 "fixtures": [{"input": {}, "expected_output": {}}, {"input": {}, "expected_error": {"type": "ValueError"}}]},
                {"id": "c2",
                 "parties": {"provider": "p2", "consumers": ["consumer"]},
                 "fixtures": [{"input": {}, "expected_output": {}}, {"input": {}, "expected_error": {"type": "ValueError"}}]},
            ],
        )

        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        # Freeze both
        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)
        cli.cmd_freeze_contract(dag, state, state_path, "c2")
        state = cli.load_state(state_path)

        # Break both
        cli.cmd_break_contract(dag, state, state_path, "c1", "defect 1")
        state = cli.load_state(state_path)
        cli.cmd_break_contract(dag, state, state_path, "c2", "defect 2")
        state = cli.load_state(state_path)

        # Re-freeze c1 only
        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)

        # Consumer should still be blocked (by c2)
        assert state["tasks"]["consumer"]["status"] == "blocked"
        assert state["tasks"]["consumer"]["blocked_by"] == "c2"

        # Now re-freeze c2
        cli.cmd_freeze_contract(dag, state, state_path, "c2")
        state = cli.load_state(state_path)

        assert state["tasks"]["consumer"]["status"] != "blocked"
        assert state["tasks"]["consumer"]["blocked_by"] is None

    def test_unblock_logged(self, setup):
        dag, state, state_path = setup

        cli.cmd_break_contract(dag, state, state_path, "c1", "defect")
        state = cli.load_state(state_path)
        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)

        unblock_events = [
            e for e in state["execution_log"]
            if e["event_type"] == "task_unblocked"
        ]
        assert len(unblock_events) >= 2


# ============================================================
# Bug 2: Chunk rollup never increments
# ============================================================

class TestChunkRollup:
    """Task completion must roll up into the owning chunk."""

    @pytest.fixture
    def setup(self, tmp_path):
        dag = make_dag(
            tasks=[
                {"id": "t1", "name": "Task 1", "dependencies": []},
                {"id": "t2", "name": "Task 2", "dependencies": []},
                {"id": "t3", "name": "Task 3", "dependencies": []},
            ],
            chunks=[{
                "id": "chunk-a",
                "members": ["t1", "t2", "t3"],
                "boundary_contracts": [],
            }],
        )

        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        return dag, state, state_path

    def test_init_cross_references_chunk_id(self, setup):
        """Tasks listed as chunk members get chunk_id set during init."""
        dag, state, state_path = setup

        assert state["tasks"]["t1"]["chunk_id"] == "chunk-a"
        assert state["tasks"]["t2"]["chunk_id"] == "chunk-a"
        assert state["tasks"]["t3"]["chunk_id"] == "chunk-a"

    def test_complete_increments_rollup(self, setup):
        dag, state, state_path = setup

        cli.cmd_start(dag, state, state_path, "t1")
        state = cli.load_state(state_path)
        cli.cmd_complete(dag, state, state_path, "t1", "done")
        state = cli.load_state(state_path)

        assert state["chunks"]["chunk-a"]["members_completed"] == 1

    def test_all_complete_triggers_verifying(self, setup):
        dag, state, state_path = setup

        for tid in ["t1", "t2", "t3"]:
            cli.cmd_start(dag, state, state_path, tid)
            state = cli.load_state(state_path)
            cli.cmd_complete(dag, state, state_path, tid, f"{tid} done")
            state = cli.load_state(state_path)

        assert state["chunks"]["chunk-a"]["members_completed"] == 3
        assert state["chunks"]["chunk-a"]["status"] == "verifying"

    def test_explicit_chunk_id_not_overwritten(self, tmp_path):
        """If the DAG task already has chunk_id, init preserves it."""
        dag = make_dag(
            tasks=[
                {"id": "t1", "name": "Task 1", "dependencies": [],
                 "chunk_id": "chunk-a"},
            ],
            chunks=[{
                "id": "chunk-a",
                "members": ["t1"],
                "boundary_contracts": [],
            }],
        )

        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        assert state["tasks"]["t1"]["chunk_id"] == "chunk-a"


# ============================================================
# Bug 3: ready mixes tiers
# ============================================================

class TestReadyTierFiltering:
    """ready should filter or mark by tier."""

    @pytest.fixture
    def setup(self, tmp_path):
        dag = make_dag(
            tasks=[
                {"id": "poc-1", "name": "PoC Task", "dependencies": [],
                 "tier": "poc"},
                {"id": "poc-2", "name": "PoC Task 2", "dependencies": [],
                 "tier": "poc"},
                {"id": "post-poc-1", "name": "Post-PoC Task", "dependencies": [],
                 "tier": "post-poc"},
            ],
        )

        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path, mode="sequential")

        return dag, state, state_path

    def test_ready_no_tier_shows_all(self, setup, capsys):
        dag, state, state_path = setup
        cli.cmd_ready(dag, state, verbose=False)
        out = capsys.readouterr().out
        assert "poc-1" in out
        assert "post-poc-1" in out

    def test_ready_tier_filters(self, setup, capsys):
        dag, state, state_path = setup
        cli.cmd_ready(dag, state, verbose=False, tier="poc")
        out = capsys.readouterr().out
        assert "poc-1" in out
        assert "poc-2" in out
        assert "post-poc-1" not in out

    def test_ready_shows_tier_tag(self, setup, capsys):
        dag, state, state_path = setup
        cli.cmd_ready(dag, state, verbose=False)
        out = capsys.readouterr().out
        assert "[poc]" in out
        assert "[post-poc]" in out

    def test_ready_tier_case_insensitive(self, setup, capsys):
        dag, state, state_path = setup
        cli.cmd_ready(dag, state, verbose=False, tier="POC")
        out = capsys.readouterr().out
        assert "poc-1" in out
        assert "post-poc-1" not in out


# ============================================================
# verify-state
# ============================================================

class TestVerifyState:

    def test_clean_state_passes(self, tmp_path):
        dag = make_dag(
            tasks=[{"id": "t1", "name": "T1", "dependencies": []}],
            chunks=[{"id": "ch1", "members": ["t1"], "boundary_contracts": []}],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        # Should not raise
        cli.cmd_verify_state(dag, state, verbose=False)

    def test_detects_blocked_on_frozen(self, tmp_path):
        """A task blocked by a frozen contract is a contradiction."""
        dag = make_dag(
            tasks=[
                {"id": "p", "name": "P", "dependencies": []},
                {"id": "c", "name": "C", "dependencies": ["p"],
                 "contract_ids": ["c1"], "readiness_mode": "parallel"},
            ],
            contracts=[{
                "id": "c1",
                "parties": {"provider": "p", "consumers": ["c"]},
                "fixtures": [{"input": {}, "expected_output": {}}, {"input": {}, "expected_error": {"type": "ValueError"}}],
            }],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        # Manually corrupt: freeze the contract but leave consumer blocked
        state["contracts"]["c1"]["maturity"] = "frozen"
        state["tasks"]["c"]["status"] = "blocked"
        state["tasks"]["c"]["blocked_by"] = "c1"
        state["tasks"]["c"]["blocked_reason"] = "contract_broken"
        cli.save_state(state, state_path)

        with pytest.raises(SystemExit):
            cli.cmd_verify_state(dag, state, verbose=False)

    def test_detects_rollup_mismatch(self, tmp_path):
        dag = make_dag(
            tasks=[
                {"id": "t1", "name": "T1", "dependencies": []},
                {"id": "t2", "name": "T2", "dependencies": []},
            ],
            chunks=[{"id": "ch1", "members": ["t1", "t2"],
                     "boundary_contracts": []}],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        # Complete t1 but leave chunk rollup at 0
        state["tasks"]["t1"]["status"] = "completed"
        state["chunks"]["ch1"]["members_completed"] = 0
        cli.save_state(state, state_path)

        with pytest.raises(SystemExit):
            cli.cmd_verify_state(dag, state, verbose=False)

    def test_detects_orphan_member(self, tmp_path):
        dag = make_dag(
            tasks=[{"id": "t1", "name": "T1", "dependencies": []}],
            chunks=[{"id": "ch1", "members": ["t1"],
                     "boundary_contracts": []}],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        state = init_state(dag, dag_path, state_path)

        # Corrupt: remove the chunk_id
        state["tasks"]["t1"]["chunk_id"] = None
        cli.save_state(state, state_path)

        with pytest.raises(SystemExit):
            cli.cmd_verify_state(dag, state, verbose=False)
