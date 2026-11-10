"""Tests for the design-suite validator shipped with the skill."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location(
    "design_suite_check", ROOT / "skill" / "references" / "design_suite_check.py")
dsc = importlib.util.module_from_spec(_spec)
sys.modules["design_suite_check"] = dsc
_spec.loader.exec_module(dsc)


PROSE = """# {name}

## 1. Overview

Text.

### 1.1 Parser

Text.

### 1.2 Writer

Text.
"""

NODES = """```
(node 1
  :cat thesis
  :term {p}-system
  :gloss "defines {p}-system for clarity"
  :tags (durable))

(node 1.1
  :cat component
  :term {p}-parser
  :gloss "provides parsing via tokenizer"
  :tags (internal))

(node 1.2
  :cat component
  :term {p}-writer
  :gloss "provides emission to disk"
  :tags (root internal))
```

```
;; §1 edges (sparse):
;; 1.1 ← 1
;; 1.2 ← 1.1
```
"""

WALK_NODES = """```
(node 1
  :cat thesis
  :term plain-system
  :gloss "defines plain-system for clarity"
  :tags (durable)
  :corresponds-to 1
  :validates "thesis-matches-spec")

(node 1.1
  :cat component
  :term plain-parser
  :gloss "provides parsing via tokenizer"
  :tags (internal)
  :corresponds-to 1.1
  :validates "mechanism-matches-spec")

(node 1.2
  :cat component
  :term plain-writer
  :gloss "provides emission to disk"
  :tags (root internal)
  :corresponds-to 1.2
  :validates "mechanism-matches-spec")
```

```
;; §1 edges (sparse):
;; 1.1 ← 1
;; 1.2 ← 1.1
```
"""


@pytest.fixture
def suite(tmp_path):
    """A minimal design suite that validates clean."""
    for name in dsc.DOCUMENTS:
        (tmp_path / f"{name}_v0.1.0.md").write_text(PROSE.format(name=name))
        body = WALK_NODES if name == "walkthrough" else NODES.format(
            p="mission" if name == "mission" else "spec")
        (tmp_path / f"{name}_companion_v0.1.0.md").write_text(f"# {name} companion\n\n{body}")
    return tmp_path


def kinds(defects):
    return sorted({d.kind for d in defects})


def run(path, **kw):
    return dsc.run(path, **kw)[0]


def test_clean_suite_has_no_defects(suite):
    assert run(suite) == []


def test_summary_counts_nodes_and_edges(suite):
    _, summaries = dsc.run(suite)
    assert summaries["spec"]["nodes"] == 3
    assert summaries["spec"]["edges"] == 2
    assert summaries["spec"]["forward"] == 0


def test_missing_companion_is_reported(suite):
    (suite / "scenarios_companion_v0.1.0.md").unlink()
    assert "missing" in kinds(run(suite))


def test_missing_companion_names_files_under_an_old_suffix(suite):
    (suite / "spec_companion_v0.1.0.md").rename(suite / "spec_chl_v0.1.0.md")
    assert any("spec_chl_v0.1.0.md" in str(d) for d in run(suite) if d.kind == "missing")


def test_mixed_versions_are_reported(suite):
    (suite / "spec_v0.1.0.md").rename(suite / "spec_v0.2.0.md")
    assert "version" in kinds(run(suite))


def test_unsafe_reference_when_dependency_undefined(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(";; 1.2 ← 1.1", ";; 1.2 ← 9.9"))
    defects = run(suite)
    assert "unsafe" in kinds(defects)
    assert any("9.9" in str(d) for d in defects)


def test_orphan_when_nothing_depends_on_a_node(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(":tags (root internal)", ":tags (internal)"))
    assert "orphan" in kinds(run(suite))


def test_cycle_is_detected(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(";; 1.2 ← 1.1", ";; 1.2 ← 1.1\n;; 1 ← ↗1.2"))
    defects = run(suite)
    assert "cycle" in kinds(defects)


def test_forward_dependency_must_be_marked(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(";; 1.1 ← 1", ";; 1.1 ← 1, 1.2"))
    defects = run(suite)
    assert "unmarked-forward" in kinds(defects)


def test_marked_forward_dependency_is_accepted(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(";; 1.1 ← 1", ";; 1.1 ← 1, ↗1.2"))
    assert "unmarked-forward" not in kinds(run(suite))


def test_duplicate_edge_is_reported(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(";; 1.2 ← 1.1", ";; 1.2 ← 1.1\n;; 1.2 ← 1.1"))
    assert "duplicate-edge" in kinds(run(suite))


def test_section_without_a_node_is_a_coverage_gap(suite):
    path = suite / "spec_v0.1.0.md"
    path.write_text(path.read_text() + "\n### 1.3 Loader\n\nText.\n")
    defects = run(suite)
    assert "coverage" in kinds(defects)
    assert any("1.3" in str(d) for d in defects)


def test_node_without_a_section_is_a_coverage_gap(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace("(node 1.2", "(node 7.4"))
    defects = run(suite)
    assert any("7.4" in str(d) for d in defects)


def test_walkthrough_must_cover_every_spec_node(suite):
    path = suite / "walkthrough_companion_v0.1.0.md"
    path.write_text(path.read_text().replace(":corresponds-to 1.2", ":corresponds-to 1.1"))
    defects = run(suite)
    assert any("not covered by the walkthrough" in str(d) for d in defects)


def test_walkthrough_node_needs_validates(suite):
    path = suite / "walkthrough_companion_v0.1.0.md"
    path.write_text(path.read_text().replace('  :validates "mechanism-matches-spec")', "  )", 1))
    assert any(":validates" in str(d) for d in run(suite))


def test_scenarios_may_not_introduce_mechanisms(suite):
    path = suite / "scenarios_companion_v0.1.0.md"
    path.write_text(path.read_text().replace("spec-parser", "invented-parser"))
    assert "scope" in kinds(run(suite))


def test_stale_text_grep(suite):
    assert "stale" in kinds(run(suite, stale=["Parser"]))
    assert run(suite, stale=["nonexistent-term"]) == []


def test_empty_directory_is_reported(tmp_path):
    assert "missing" in kinds(run(tmp_path))


# --- gloss grammar ---------------------------------------------------------

@pytest.mark.parametrize("gloss", [
    "enables checkpointing via effect-boundary when interpreter-state-serializable",
    "constrains dispatch to after-committed-checkpoint",
    "defines safepoint",
    "maps node-id to section-number within companion-scope",
])
def test_valid_glosses(gloss):
    assert dsc.check_gloss(gloss) is None


@pytest.mark.parametrize("gloss,fragment", [
    ("constrains dispatch — only-after-committed-checkpoint", "QUALIFIER keyword"),
    ("wobbles dispatch to somewhere", "not a VERB"),
    ("enables", "no OBJECT"),
    ("enables Checkpointing", "not a hyphenated lowercase symbol"),
    ("enables checkpointing via", "no operand"),
    ("enables checkpointing sideways thing", "QUALIFIER keyword"),
    ("", "missing gloss"),
])
def test_invalid_glosses(gloss, fragment):
    problem = dsc.check_gloss(gloss)
    assert problem is not None and fragment in problem


def test_bad_category_and_tag_are_reported(suite):
    path = suite / "spec_companion_v0.1.0.md"
    text = path.read_text().replace(":cat thesis", ":cat wibble").replace(":tags (durable)", ":tags (sturdy)")
    path.write_text(text)
    defects = run(suite)
    assert "grammar" in kinds(defects)
    assert any("wibble" in str(d) for d in defects)
    assert any("sturdy" in str(d) for d in defects)


def test_duplicate_term_is_reported(suite):
    path = suite / "spec_companion_v0.1.0.md"
    path.write_text(path.read_text().replace("spec-writer", "spec-parser"))
    assert any("more than one node" in str(d) for d in run(suite))


# --- adjacency matrices ----------------------------------------------------

MATRIX = """```
;;         1    1.1  1.2
;;  1      -
;;  1.1    ●    -
;;  1.2    .    ●    -
```
"""


def test_matrix_edges_are_parsed(suite):
    path = suite / "spec_companion_v0.1.0.md"
    text = path.read_text()
    text = text[:text.index("```\n;; §1 edges")] + MATRIX
    path.write_text(text)
    defects = run(suite)
    assert defects == [], [str(d) for d in defects]
    _, summaries = dsc.run(suite)
    assert summaries["spec"]["edges"] == 2


def test_matrix_forward_mark_is_honoured():
    defects = []
    edges = dsc.parse_edges(
        ";;         1    1.1\n;;  1      -    ↗\n", defects, "x")
    assert defects == []
    assert edges == [("1", "1.1", dsc.FORWARD, 2)]


def test_main_exits_nonzero_on_defects(suite, capsys):
    (suite / "spec_companion_v0.1.0.md").unlink()
    assert dsc.main([str(suite)]) == 1
    assert "missing" in capsys.readouterr().out


def test_main_exits_zero_when_clean(suite, capsys):
    assert dsc.main([str(suite)]) == 0
    assert "clean" in capsys.readouterr().out


def test_main_rejects_a_non_directory(tmp_path, capsys):
    assert dsc.main([str(tmp_path / "nope")]) == 2
