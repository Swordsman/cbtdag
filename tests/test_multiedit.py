"""Tests for the batch read/write prototype."""

import string
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill" / "references"))

from multiedit import (  # noqa: E402
    MultiEdit,
    MultiEditError,
    SENTINEL_CHARSET,
    begins_no_line,
    longest_run,
    shortest_absent_line_prefix,
    shortest_absent_token,
)


# ------------------------------------------------------------------ sentinel

def test_longest_run():
    assert longest_run("aaabaa", "a") == 3
    assert longest_run("abc", "z") == 0
    assert longest_run("", "a") == 0


def test_absent_single_character_wins():
    token = shortest_absent_token("hello world")
    assert len(token) == 1
    assert token not in "hello world"


def test_falls_back_to_repeats_when_every_character_present():
    text = SENTINEL_CHARSET          # each character exactly once, no runs
    token = shortest_absent_token(text)
    assert token not in text
    assert len(token) == 2           # every longest run is 1, so 2 suffices


def test_picks_the_shortest_available_repeat():
    # '~' appears in a run of 3; '@' only ever singly. The minimum is '@@'.
    text = SENTINEL_CHARSET + "~~~" + "@ @ @"
    token = shortest_absent_token(text)
    assert token not in text
    assert len(token) == 2


def test_adversarial_input_still_yields_an_absent_token():
    # Long runs of every character: forces the ceiling / random fallback.
    text = "".join(c * 12 for c in SENTINEL_CHARSET)
    token = shortest_absent_token(text)
    assert token not in text


def test_token_is_absent_for_a_spread_of_real_inputs():
    for text in ["", "a", "\n\n\n", "x" * 5000, string.printable * 20]:
        assert shortest_absent_token(text) not in text


# --------------------------------------------------------- line-prefix form

def test_midline_occurrences_do_not_disqualify_a_character():
    # 'Z' is all over the text but never starts a line, so it is still legal.
    text = "aZZZb\ncZd\neZf"
    token = shortest_absent_line_prefix(text)
    assert begins_no_line(text, token)
    assert len(token) == 1


def test_line_prefix_form_beats_substring_form_on_the_same_input():
    text = "\n".join(c + SENTINEL_CHARSET for c in "abc")
    assert len(shortest_absent_line_prefix(text)) <= len(shortest_absent_token(text))


def test_repeat_uses_the_longest_line_initial_run():
    # '#' starts a line with a run of 3; every other charset member starts one too.
    text = "\n".join(c for c in SENTINEL_CHARSET) + "\n###heading"
    token = shortest_absent_line_prefix(text)
    assert begins_no_line(text, token)


def test_line_prefix_adversarial_input_still_resolves():
    text = "\n".join(c * 12 + " tail" for c in SENTINEL_CHARSET)
    token = shortest_absent_line_prefix(text)
    assert begins_no_line(text, token)


def test_line_prefix_handles_empty_and_blank_input():
    for text in ["", "\n\n\n", "\n"]:
        assert begins_no_line(text, shortest_absent_line_prefix(text))


def test_begins_no_line_is_exact():
    assert begins_no_line("abc\ndef", "x")
    assert not begins_no_line("abc\ndef", "d")
    assert begins_no_line("abc\ndef", "b")      # mid-line only


# ---------------------------------------------------------------------- read

@pytest.fixture
def tree(tmp_path):
    a = tmp_path / "a.txt"
    a.write_text("\n".join(f"line {i:02d}" for i in range(1, 26)) + "\n")
    b = tmp_path / "b.txt"
    b.write_text("alpha\nbeta\ngamma\n")
    return a, b


def test_read_reports_every_block(tree):
    a, b = tree
    m = MultiEdit(granularity=10)
    out = m.read(str(a), str(b))
    assert out.count("|subidx:") == 3 + 1      # 25 lines -> 3 blocks; 3 lines -> 1
    assert "|multiread|done|" in out
    assert "|file:a.txt|" in out and "|file:b.txt|" in out
    assert "count:25" in out and "count:3" in out


def test_read_sentinel_begins_no_line_of_the_payload(tree):
    a, b = tree
    m = MultiEdit(granularity=10)
    m.read(str(a), str(b))
    assert begins_no_line(a.read_text(), m.sentinel)
    assert begins_no_line(b.read_text(), m.sentinel)


def test_read_sentinel_begins_no_line_of_real_shipped_docs():
    root = Path(__file__).resolve().parents[1] / "skill" / "references"
    docs = sorted(str(p) for p in root.glob("*.md"))
    m = MultiEdit(granularity=20)
    m.read(*docs)
    for d in docs:
        assert begins_no_line(Path(d).read_text(), m.sentinel), d


def test_block_line_ranges_are_contiguous_and_cover_the_file(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    blocks = [m.blocks[(0, i)] for i in range(3)]
    assert [(x.start_line, x.end_line) for x in blocks] == [(1, 10), (11, 20), (21, 25)]


def test_granularity_of_one_gives_a_block_per_line(tree):
    _, b = tree
    m = MultiEdit(granularity=1)
    m.read(str(b))
    assert len(m.blocks) == 3


def test_granularity_must_be_positive(tree):
    a, _ = tree
    with pytest.raises(MultiEditError):
        MultiEdit(granularity=0).read(str(a))


# --------------------------------------------------------------------- write

def test_consume_replaces_the_markers_too(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 02", text="REPLACED")
    m.apply()
    assert "REPLACED" in a.read_text()
    assert "line 02\n" not in a.read_text()


def test_span_between_markers_consume(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 02", end="line 04", text="X")
    m.apply()
    body = m.files[str(a)]
    assert "line 01\nX\nline 05" in body


def test_span_between_markers_preserve(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 02", end="line 04", text="\nMIDDLE\n", mode="preserve")
    m.apply()
    assert "line 02\nMIDDLE\nline 04" in a.read_text()


def test_end_marker_may_live_in_a_later_block(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 03", end="line 22", text="COLLAPSED")
    m.apply()
    text = a.read_text()
    assert "line 02\nCOLLAPSED\nline 23" in text


def test_end_subidx_scopes_the_end_search(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    with pytest.raises(MultiEditError, match="not found"):
        m.edit(0, 0, start="line 03", end="line 22", end_subidx=1)


def test_several_edits_to_one_file_apply_together(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 01", text="FIRST")
    m.edit(0, 2, start="line 25", text="LAST")
    m.apply()
    text = a.read_text()
    assert text.startswith("FIRST") and text.rstrip().endswith("LAST")


def test_edits_across_files_apply_together(tree):
    a, b = tree
    m = MultiEdit(granularity=10)
    m.read(str(a), str(b))
    m.edit(0, 0, start="line 01", text="A!")
    m.edit(1, 0, start="beta", text="B!")
    assert m.apply() == {str(a): 1, str(b): 1}
    assert "A!" in a.read_text() and "B!" in b.read_text()


# -------------------------------------------------------------------- errors

def test_ambiguous_start_marker_is_refused_not_guessed(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    with pytest.raises(MultiEditError, match="occurs 10 times"):
        m.edit(0, 0, start="line", text="X")


def test_missing_start_marker_names_the_block(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    with pytest.raises(MultiEditError, match="idx:0 subidx:1"):
        m.edit(0, 1, start="line 02", text="X")


def test_unknown_block_is_refused(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    with pytest.raises(MultiEditError, match="read\\(\\) it first"):
        m.edit(0, 99, start="line 01", text="X")


def test_bad_mode_is_refused(tree):
    a, _ = tree
    m = MultiEdit(granularity=10)
    m.read(str(a))
    with pytest.raises(MultiEditError, match="mode must be"):
        m.edit(0, 0, start="line 01", text="X", mode="clobber")


def test_overlapping_edits_write_nothing(tree):
    a, _ = tree
    before = a.read_text()
    m = MultiEdit(granularity=10)
    m.read(str(a))
    m.edit(0, 0, start="line 02", end="line 05", text="X")
    m.edit(0, 0, start="line 03", end="line 06", text="Y")
    with pytest.raises(MultiEditError, match="overlap"):
        m.apply()
    assert a.read_text() == before


def test_a_failed_batch_leaves_the_tree_untouched(tree):
    a, b = tree
    before_a, before_b = a.read_text(), b.read_text()
    m = MultiEdit(granularity=10)
    m.read(str(a), str(b))
    m.edit(0, 0, start="line 01", text="A!")
    with pytest.raises(MultiEditError):
        m.edit(1, 0, start="nonexistent", text="B!")
    assert a.read_text() == before_a
    assert b.read_text() == before_b
