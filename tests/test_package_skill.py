"""Tests for the packager: the reserved-term check and binary-file handling."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location(
    "package_skill", ROOT / "scripts" / "package_skill.py")
pkg = importlib.util.module_from_spec(_spec)
sys.modules["package_skill"] = pkg
_spec.loader.exec_module(pkg)

SKILL_MD = "---\nname: taskdagger\ndescription: test bundle\n---\n\n# Test\n"


def hits(tmp_path, name, text):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return pkg.reserved_term_hits(tmp_path, [Path(name)])


def test_reserved_term_in_text_is_found(tmp_path):
    assert hits(tmp_path, "a.md", "intro\nthe CHL companion\n") == [("a.md:2", "CHL")]


def test_reserved_term_in_a_file_name_is_found(tmp_path):
    assert hits(tmp_path, "references/design_suite_chl.md", "clean\n") == [
        ("references/design_suite_chl.md", "chl")]


def test_a_word_that_merely_contains_a_reserved_term_passes(tmp_path):
    assert hits(tmp_path, "a.md", "chloride, archly, CHLX\n") == []


def test_validate_refuses_a_bundle_with_a_reserved_term(tmp_path):
    (tmp_path / "SKILL.md").write_text(SKILL_MD + "See the CHL companion.\n")
    with pytest.raises(pkg.PackagingError, match="reserved term"):
        pkg.validate(tmp_path, pkg.collect(tmp_path))


def test_validate_tolerates_a_binary_file(tmp_path):
    (tmp_path / "SKILL.md").write_text(SKILL_MD)
    (tmp_path / "logo.bin").write_bytes(b"\xff\xfe\x00\x81")
    pkg.validate(tmp_path, pkg.collect(tmp_path))


def test_the_shipped_skill_contains_no_reserved_term():
    source = ROOT / "skill"
    assert pkg.reserved_term_hits(source, pkg.collect(source)) == []
