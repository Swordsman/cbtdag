"""Tests for the agenda state report."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location(
    "agenda_report", ROOT / "scripts" / "agenda_report.py")
ar = importlib.util.module_from_spec(_spec)
sys.modules["agenda_report"] = ar
_spec.loader.exec_module(ar)


def item(root, state, name, body):
    path = root / state / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def test_counts_and_lists_come_from_the_directories(tmp_path):
    item(tmp_path, "todo", "a", "# Alpha\n\n**Priority:** P1\n")
    item(tmp_path, "todo", "b", "# Beta\n")
    item(tmp_path, "done", "c", "# Gamma\n")
    out = ar.report(tmp_path)
    assert "todo (2)" in out
    assert "  a: Alpha  [P1]" in out and "  b: Beta" in out
    assert "done (1)" in out and "Gamma" not in out
    assert "  c: Gamma" in ar.report(tmp_path, list_done=True)


def test_a_doing_item_without_a_claim_is_flagged(tmp_path):
    item(tmp_path, "doing", "x", "# Work in flight\n")
    assert "claim: MISSING" in ar.report(tmp_path)


def test_the_real_agenda_reports_every_state():
    out = ar.report(ROOT / "agenda")
    for state in ar.STATES:
        assert f"{state} (" in out
