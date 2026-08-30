"""Tests for WO-01: freeze gate consistency checks.

Each of the four Dragonglass defect shapes is reconstructed as a minimal case
and must be rejected by the freeze gate. Valid contracts must still pass.
"""

import importlib.util
import json
import pytest
from pathlib import Path

_cli_path = Path(__file__).parent.parent / "taskdagger-cli.py"
_spec = importlib.util.spec_from_file_location("taskdagger_cli", _cli_path)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def make_dag(contracts=None, chunks=None, tasks=None, metadata=None):
    d = {
        "epic": {"id": "test", "title": "Test DAG"},
        "metadata": metadata or {"total_tasks": len(tasks or [])},
        "tasks": tasks or [],
        "contracts": contracts or [],
        "chunks": chunks or [],
    }
    return d


GOOD_FIXTURES = [
    {"input": {}, "expected_output": {}},
    {"input": {}, "expected_error": {"type": "ValueError"}},
]


# ============================================================
# Defect shape S2: Self-contradiction
# ============================================================

class TestSelfContradiction:
    """Invariant claims parity with another contract minus some fields,
    but the signature is missing fields the invariant implies."""

    def test_catches_missing_field(self):
        dag = make_dag(contracts=[
            {
                "id": "rest-note-get",
                "parties": {"provider": "svc", "consumers": ["reader"]},
                "definition": {
                    "signature": "{path, frontmatter, body, tags, modified_at, title, backlinks, created_at}",
                    "invariants": [],
                },
                "fixtures": GOOD_FIXTURES,
            },
            {
                "id": "mcp-read-note",
                "parties": {"provider": "svc", "consumers": ["reader"]},
                "definition": {
                    "signature": "{path, frontmatter, body, tags, modified_at}",
                    "invariants": [
                        "semantics identical to rest-note-get minus backlinks/created_at"
                    ],
                },
                "fixtures": GOOD_FIXTURES,
            },
        ])
        errors = cli.validate_freeze_gate(dag, "mcp-read-note")
        checks = [e["check"] for e in errors]
        assert "self_contradiction" in checks
        msg = next(e["message"] for e in errors if e["check"] == "self_contradiction")
        assert "title" in msg

    def test_passes_when_fields_match(self):
        dag = make_dag(contracts=[
            {
                "id": "rest-note-get",
                "parties": {"provider": "svc", "consumers": ["reader"]},
                "definition": {
                    "signature": "{path, body, tags, title, backlinks, created_at}",
                    "invariants": [],
                },
                "fixtures": GOOD_FIXTURES,
            },
            {
                "id": "mcp-read-note",
                "parties": {"provider": "svc", "consumers": ["reader"]},
                "definition": {
                    "signature": "{path, body, tags, title}",
                    "invariants": [
                        "semantics identical to rest-note-get minus backlinks/created_at"
                    ],
                },
                "fixtures": GOOD_FIXTURES,
            },
        ])
        errors = cli.validate_freeze_gate(dag, "mcp-read-note")
        checks = [e["check"] for e in errors]
        assert "self_contradiction" not in checks


# ============================================================
# Defect shape S3: ABC/signature agreement
# ============================================================

class TestABCSignatureAgreement:
    """isinstance attestation to a category whose abstract methods
    the signature does not cover."""

    def test_catches_missing_abc_method(self, tmp_path):
        registry = {
            "categories": [{
                "name": "DocumentStore",
                "abstract_methods": [
                    {"name": "get", "signature": "(id) -> doc", "description": ""},
                    {"name": "put", "signature": "(doc) -> id", "description": ""},
                    {"name": "search", "signature": "(q) -> list", "description": ""},
                ],
            }],
        }
        reg_path = tmp_path / "registry.json"
        reg_path.write_text(json.dumps(registry))

        dag = make_dag(
            contracts=[{
                "id": "store-notes",
                "parties": {"provider": "svc", "consumers": ["app"]},
                "definition": {
                    "signature": "def get(id) -> Note\ndef put(note) -> str",
                    "invariants": ["isinstance attestation to DocumentStore"],
                },
                "fixtures": GOOD_FIXTURES,
            }],
            metadata={"total_tasks": 0, "registry_path": str(reg_path)},
        )
        errors = cli.validate_freeze_gate(dag, "store-notes")
        checks = [e["check"] for e in errors]
        assert "abc_signature_agreement" in checks
        msg = next(e["message"] for e in errors if e["check"] == "abc_signature_agreement")
        assert "search" in msg

    def test_passes_when_all_methods_present(self, tmp_path):
        registry = {
            "categories": [{
                "name": "DocumentStore",
                "abstract_methods": [
                    {"name": "get", "signature": "", "description": ""},
                    {"name": "put", "signature": "", "description": ""},
                ],
            }],
        }
        reg_path = tmp_path / "registry.json"
        reg_path.write_text(json.dumps(registry))

        dag = make_dag(
            contracts=[{
                "id": "store-notes",
                "parties": {"provider": "svc", "consumers": ["app"]},
                "definition": {
                    "signature": "def get(id) -> Note\ndef put(note) -> str",
                    "invariants": ["isinstance attestation to DocumentStore"],
                },
                "fixtures": GOOD_FIXTURES,
            }],
            metadata={"total_tasks": 0, "registry_path": str(reg_path)},
        )
        errors = cli.validate_freeze_gate(dag, "store-notes")
        checks = [e["check"] for e in errors]
        assert "abc_signature_agreement" not in checks

    def test_degrades_gracefully_without_registry(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        dag = make_dag(contracts=[{
            "id": "store-notes",
            "parties": {"provider": "svc", "consumers": ["app"]},
            "definition": {
                "signature": "def get(id) -> Note",
                "invariants": ["isinstance attestation to DocumentStore"],
            },
            "fixtures": GOOD_FIXTURES,
        }])
        errors = cli.validate_freeze_gate(dag, "store-notes")
        checks = [e["check"] for e in errors]
        assert "abc_signature_agreement" not in checks


# ============================================================
# Defect shape S1: Invariant field backing
# ============================================================

class TestInvariantFieldBacking:
    """Invariant references a field that no signature along the data path carries."""

    def test_catches_unbacked_field(self):
        dag = make_dag(
            tasks=[
                {"id": "parser", "name": "Parser", "dependencies": []},
                {"id": "store", "name": "Store", "dependencies": ["parser"]},
            ],
            contracts=[
                {
                    "id": "parse-fm",
                    "parties": {"provider": "parser", "consumers": ["store"]},
                    "definition": {
                        "signature": "{title, tags}",
                        "invariants": [
                            "re-emitting `raw_frontmatter` makes the round-trip byte-identical"
                        ],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
                {
                    "id": "sync-db",
                    "parties": {"provider": "store", "consumers": []},
                    "definition": {
                        "signature": "{title, tags}",
                        "invariants": [],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
            ],
        )
        errors = cli.validate_freeze_gate(dag, "parse-fm")
        checks = [e["check"] for e in errors]
        assert "invariant_field_backing" in checks
        msg = next(e["message"] for e in errors if e["check"] == "invariant_field_backing")
        assert "raw_frontmatter" in msg

    def test_passes_when_field_in_signature(self):
        dag = make_dag(
            tasks=[
                {"id": "parser", "name": "Parser", "dependencies": []},
                {"id": "store", "name": "Store", "dependencies": ["parser"]},
            ],
            contracts=[
                {
                    "id": "parse-fm",
                    "parties": {"provider": "parser", "consumers": ["store"]},
                    "definition": {
                        "signature": "{title, tags, raw_frontmatter}",
                        "invariants": [
                            "re-emitting `raw_frontmatter` makes the round-trip byte-identical"
                        ],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
                {
                    "id": "sync-db",
                    "parties": {"provider": "store", "consumers": []},
                    "definition": {
                        "signature": "{title, tags, raw_frontmatter}",
                        "invariants": [],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
            ],
        )
        errors = cli.validate_freeze_gate(dag, "parse-fm")
        checks = [e["check"] for e in errors]
        assert "invariant_field_backing" not in checks


# ============================================================
# Defect shape dg-005: Filter subset
# ============================================================

class TestFilterSubset:
    """A contract's output passes through a downstream filter whose
    allowlist does not include all emitted fields/attributes."""

    def test_catches_stripped_attribute(self):
        dag = make_dag(
            tasks=[
                {"id": "renderer", "name": "Renderer", "dependencies": []},
                {"id": "sanitizer", "name": "Sanitizer", "dependencies": ["renderer"]},
            ],
            contracts=[
                {
                    "id": "wikilink-render",
                    "parties": {"provider": "renderer", "consumers": ["sanitizer"]},
                    "definition": {
                        "signature": "{html}",
                        "invariants": [
                            "emits `<a data-href>` for wikilinks, producing `data_href`"
                        ],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
                {
                    "id": "md-render",
                    "parties": {"provider": "sanitizer", "consumers": []},
                    "definition": {
                        "signature": "{html}",
                        "invariants": [
                            "sanitizer allowlist is {class, id, title, lang, dir}"
                        ],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
            ],
        )
        errors = cli.validate_freeze_gate(dag, "wikilink-render")
        checks = [e["check"] for e in errors]
        assert "filter_subset" in checks

    def test_passes_when_allowlist_covers_output(self):
        dag = make_dag(
            tasks=[
                {"id": "renderer", "name": "Renderer", "dependencies": []},
                {"id": "sanitizer", "name": "Sanitizer", "dependencies": ["renderer"]},
            ],
            contracts=[
                {
                    "id": "wikilink-render",
                    "parties": {"provider": "renderer", "consumers": ["sanitizer"]},
                    "definition": {
                        "signature": "{html}",
                        "invariants": [],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
                {
                    "id": "md-render",
                    "parties": {"provider": "sanitizer", "consumers": []},
                    "definition": {
                        "signature": "{html}",
                        "invariants": [
                            "sanitizer allowlist is {class, id, title, html}"
                        ],
                    },
                    "fixtures": GOOD_FIXTURES,
                },
            ],
        )
        errors = cli.validate_freeze_gate(dag, "wikilink-render")
        checks = [e["check"] for e in errors]
        assert "filter_subset" not in checks


# ============================================================
# Fixture presence and well-formedness
# ============================================================

class TestFixtureChecks:

    def test_rejects_missing_happy_path(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": [{"input": {}, "expected_error": {"type": "ValueError"}}],
        }])
        errors = cli.validate_freeze_gate(dag, "c1")
        msgs = [e["message"] for e in errors]
        assert any("no happy-path" in m for m in msgs)

    def test_rejects_missing_error_case(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": [{"input": {}, "expected_output": {}}],
        }])
        errors = cli.validate_freeze_gate(dag, "c1")
        msgs = [e["message"] for e in errors]
        assert any("no error-case" in m for m in msgs)

    def test_rejects_fixture_with_neither(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": [
                {"input": {}, "expected_output": {}},
                {"input": {}, "expected_error": {"type": "ValueError"}},
                {"input": {}},
            ],
        }])
        errors = cli.validate_freeze_gate(dag, "c1")
        msgs = [e["message"] for e in errors]
        assert any("neither expected_output nor expected_error" in m for m in msgs)

    def test_passes_valid_fixtures(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": GOOD_FIXTURES,
        }])
        errors = cli.validate_freeze_gate(dag, "c1")
        assert errors == []


# ============================================================
# --explain path
# ============================================================

class TestExplainFlag:

    def test_explain_adds_detail(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": [],
        }])
        errors = cli.validate_freeze_gate(dag, "c1", explain=True)
        assert all("detail" in e for e in errors)

    def test_no_explain_omits_detail(self):
        dag = make_dag(contracts=[{
            "id": "c1",
            "parties": {"provider": "p", "consumers": ["c"]},
            "fixtures": [],
        }])
        errors = cli.validate_freeze_gate(dag, "c1", explain=False)
        assert not any("detail" in e for e in errors)


# ============================================================
# Integration: cmd_freeze_contract rejects on gate failure
# ============================================================

class TestFreezeCommandGate:

    def test_freeze_rejected_on_gate_failure(self, tmp_path):
        dag = make_dag(
            tasks=[{"id": "p", "name": "P", "dependencies": []}],
            contracts=[{
                "id": "c1",
                "parties": {"provider": "p", "consumers": []},
                "fixtures": [{"input": {}, "expected_output": {}}],
            }],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        cli.cmd_init(dag, None, state_path, dag_path, force=False, mode="parallel")
        state = cli.load_state(state_path)

        with pytest.raises(SystemExit):
            cli.cmd_freeze_contract(dag, state, state_path, "c1")

        state = cli.load_state(state_path)
        assert state["contracts"]["c1"]["maturity"] != "frozen"

    def test_freeze_succeeds_with_valid_contract(self, tmp_path):
        dag = make_dag(
            tasks=[{"id": "p", "name": "P", "dependencies": []}],
            contracts=[{
                "id": "c1",
                "parties": {"provider": "p", "consumers": []},
                "definition": {"signature": "{x}", "invariants": []},
                "fixtures": GOOD_FIXTURES,
            }],
        )
        dag_path = tmp_path / "dag.json"
        dag_path.write_text(json.dumps(dag))
        state_path = tmp_path / "dag-progress.json"
        cli.cmd_init(dag, None, state_path, dag_path, force=False, mode="parallel")
        state = cli.load_state(state_path)

        cli.cmd_freeze_contract(dag, state, state_path, "c1")
        state = cli.load_state(state_path)
        assert state["contracts"]["c1"]["maturity"] == "frozen"
