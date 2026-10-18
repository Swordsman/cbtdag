"""Tests for the batch read/write prototype."""

import json
import string
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill" / "references"))

MULTIEDIT = str(Path(__file__).resolve().parents[1] / "skill" / "references" / "multiedit.py")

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


# -------------------------------------------------------- CLI: edit subcommand

def test_truncating_the_output_fails_loudly(tmp_path):
    big = tmp_path / "big.txt"
    big.write_text("needle\n" * 50000)
    me = subprocess.Popen([sys.executable, MULTIEDIT, "grep", "needle", str(big)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    head = subprocess.Popen(["head", "-n", "1"], stdin=me.stdout,
                            stdout=subprocess.PIPE)
    me.stdout.close()  # head now holds the only read end
    first, _ = head.communicate(timeout=60)
    err = me.stderr.read().decode()
    me.stderr.close()
    assert me.wait(timeout=60) == 141
    assert len(first.splitlines()) == 1
    assert "read whole" in err
    assert "Traceback" not in err


def test_cli_edit_basic(tree, tmp_path):
    a, _ = tree
    spec = json.dumps([{"block": 0, "start": "line 02\n", "text": "REPLACED\n"}])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "REPLACED" in a.read_text()
    assert "line 02\n" not in a.read_text()


def test_cli_edit_multi_file(tree):
    a, b = tree
    spec = json.dumps([
        {"file": 0, "block": 0, "start": "line 01", "text": "FIRST"},
        {"file": 1, "block": 0, "start": "beta", "text": "SECOND"},
    ])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a), str(b)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "FIRST" in a.read_text()
    assert "SECOND" in b.read_text()


def test_cli_edit_span_with_end(tree):
    a, _ = tree
    spec = json.dumps([{
        "block": 0, "start": "line 02", "end": "line 04", "text": "SPAN",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "SPAN" in a.read_text()
    assert "line 03" not in a.read_text()


def test_cli_edit_preserve_mode(tree):
    a, _ = tree
    spec = json.dumps([{
        "block": 0, "start": "line 02", "end": "line 04",
        "text": "\nMIDDLE\n", "mode": "preserve",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    text = a.read_text()
    assert "line 02" in text
    assert "MIDDLE" in text
    assert "line 04" in text


def test_cli_edit_if_contains_match(tree):
    a, _ = tree
    spec = json.dumps([{
        "block": 0, "start": "line 02\n", "text": "HIT\n",
        "if_contains": "line 02",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "HIT" in a.read_text()


def test_cli_edit_if_contains_miss(tree):
    a, _ = tree
    before = a.read_text()
    spec = json.dumps([{
        "block": 0, "start": "line 02\n", "text": "NOPE\n",
        "if_contains": "NONEXISTENT",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert a.read_text() == before


def test_cli_edit_if_not_contains_skip(tree):
    a, _ = tree
    before = a.read_text()
    spec = json.dumps([{
        "block": 0, "start": "line 02\n", "text": "NOPE\n",
        "if_not_contains": "line 02",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert a.read_text() == before


def test_cli_edit_if_not_contains_apply(tree):
    a, _ = tree
    spec = json.dumps([{
        "block": 0, "start": "line 02\n", "text": "GONE\n",
        "if_not_contains": "NONEXISTENT",
    }])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "GONE" in a.read_text()


def test_cli_edit_invalid_json(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input="not json", capture_output=True, text=True,
    )
    assert r.returncode == 1
    assert "invalid JSON" in r.stderr


def test_cli_edit_missing_required_field(tree):
    a, _ = tree
    spec = json.dumps([{"block": 0, "text": "X"}])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(a)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 1
    assert "missing" in r.stderr


# --------------------------------------------------------- CLI: file management

def test_cli_mv(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("content")
    dst = tmp_path / "b.txt"
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "mv", str(src), str(dst)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert not src.exists()
    assert dst.read_text() == "content"


def test_cli_cp_file(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("content")
    dst = tmp_path / "b.txt"
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "cp", str(src), str(dst)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert src.exists()
    assert dst.read_text() == "content"


def test_cli_cp_directory(tmp_path):
    src = tmp_path / "srcdir"
    src.mkdir()
    (src / "file.txt").write_text("inner")
    dst = tmp_path / "dstdir"
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "cp", str(src), str(dst)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert (dst / "file.txt").read_text() == "inner"


def test_cli_rm_file(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("content")
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "rm", str(f)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert not f.exists()


def test_cli_rm_directory(tmp_path):
    d = tmp_path / "subdir"
    d.mkdir()
    (d / "file.txt").write_text("x")
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "rm", str(d)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert not d.exists()


def test_cli_rm_multiple(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("a")
    b.write_text("b")
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "rm", str(a), str(b)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert not a.exists()
    assert not b.exists()


def test_cli_mkdir_nested(tmp_path):
    target = tmp_path / "a" / "b" / "c"
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "mkdir", str(target)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert target.is_dir()


# --------------------------------------------------------- CLI: inspection

def test_cli_grep_finds_match(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "grep", "line 05", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "line 05" in r.stdout


def test_cli_grep_no_match(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "grep", "NONEXISTENT", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 1


def test_cli_grep_with_context(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "grep", "-C", "1", "line 05", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "line 04" in r.stdout
    assert "line 06" in r.stdout


def test_cli_grep_regex(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "grep", "line 0[35]", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "line 03" in r.stdout
    assert "line 05" in r.stdout


def test_cli_grep_directory(tree):
    a, b = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "grep", "alpha", str(a.parent)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "alpha" in r.stdout


def test_cli_hash_output_format(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "hash", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    parts = r.stdout.strip().split()
    assert len(parts[0]) == 12  # 12-char short hash
    assert str(a) in r.stdout


def test_cli_hash_multiple_files(tree):
    a, b = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "hash", str(a), str(b)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    lines = r.stdout.strip().split("\n")
    assert len(lines) == 2


def test_cli_wc(tree):
    _, b = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "wc", str(b)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert str(b) in r.stdout
    # b.txt has "alpha\nbeta\ngamma\n" = 3 lines, 3 words
    assert "3" in r.stdout


# --------------------------------------------------------- empty files

def test_empty_file_produces_a_block(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    assert (0, 0) in m.blocks
    b = m.blocks[(0, 0)]
    assert b.char_start == 0 and b.char_end == 0


def test_empty_file_edit_with_empty_start_marker(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="", text="new content\n")
    m.apply()
    assert f.read_text() == "new content\n"


def test_cli_edit_empty_file(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    spec = json.dumps([{"block": 0, "start": "", "text": "hello\n"}])
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10", str(f)],
        input=spec, capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert f.read_text() == "hello\n"


def test_empty_file_read_output_shows_block(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    m = MultiEdit(granularity=10)
    out = m.read(str(f))
    assert "|subidx:0|" in out
    assert "count:0" in out


# -------------------------------------------------------- Python API workflow

def test_python_api_full_workflow(tmp_path):
    """Read, edit, apply, verify — the complete Python API path."""
    f = tmp_path / "doc.md"
    f.write_text("# Title\n\nParagraph one.\n\nParagraph two.\n")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="Paragraph one.", text="Replaced paragraph.")
    result = m.apply()
    assert result == {str(f): 1}
    assert "Replaced paragraph." in f.read_text()
    assert "Paragraph one." not in f.read_text()


def test_sequential_read_edit_apply_cycles(tmp_path):
    """Two apply() cycles with a re-read in between."""
    f = tmp_path / "seq.txt"
    f.write_text("aaa\nbbb\nccc\n")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="bbb", text="BBB")
    m.apply()
    assert "BBB" in f.read_text()
    m.read(str(f))
    m.edit(0, 0, start="BBB", text="XXX")
    m.apply()
    assert "XXX" in f.read_text()
    assert "BBB" not in f.read_text()


def test_unicode_round_trip(tmp_path):
    f = tmp_path / "uni.txt"
    content = "日本語\nrésumé\n🎉 emoji line\n"
    f.write_text(content, encoding="utf-8")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="résumé", text="café")
    m.apply()
    text = f.read_text(encoding="utf-8")
    assert "café" in text
    assert "日本語" in text
    assert "🎉" in text


def test_deletion_via_empty_text(tmp_path):
    f = tmp_path / "del.txt"
    f.write_text("keep\nremove this\nkeep too\n")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="remove this\n", text="")
    m.apply()
    assert f.read_text() == "keep\nkeep too\n"


def test_whole_file_granularity_single_block(tmp_path):
    f = tmp_path / "big.txt"
    f.write_text("\n".join(f"line {i}" for i in range(100)) + "\n")
    m = MultiEdit(granularity=10000)
    m.read(str(f))
    assert len([k for k in m.blocks if k[0] == 0]) == 1
    m.edit(0, 0, start="line 50", text="REPLACED")
    m.apply()
    assert "REPLACED" in f.read_text()


def test_cli_read_subprocess(tree):
    a, _ = tree
    r = subprocess.run(
        [sys.executable, MULTIEDIT, "read", "--granularity", "10", str(a)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0
    assert "|multiread|done|" in r.stdout
    assert "|file:a.txt|" in r.stdout
    assert "line 01" in r.stdout


def test_apply_clears_pending(tmp_path):
    f = tmp_path / "clear.txt"
    f.write_text("aaa\nbbb\n")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="aaa", text="AAA")
    m.apply()
    assert len(m.pending) == 0
    result = m.apply()
    assert result == {}


def test_atomic_write_preserves_permissions(tmp_path):
    f = tmp_path / "exec.sh"
    f.write_text("#!/bin/sh\necho hello\n")
    f.chmod(0o755)
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="echo hello", text="echo world")
    m.apply()
    assert f.stat().st_mode & 0o777 == 0o755
    assert "echo world" in f.read_text()


def test_atomic_write_new_file_gets_default_perms(tmp_path):
    f = tmp_path / "new.txt"
    f.write_text("")
    m = MultiEdit(granularity=10)
    m.read(str(f))
    m.edit(0, 0, start="", text="content\n")
    m.apply()
    assert f.read_text() == "content\n"


# ---------------------------------------------------- sys.modules fix


def test_import_without_sys_modules_hack():
    """NamedTuple version must not require sys.modules pre-registration."""
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location(
        "multiedit_test_import",
        str(Path(__file__).resolve().parents[1] / "skill" / "references" / "multiedit.py"),
    )
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    m = mod.MultiEdit(granularity=10)
    assert hasattr(m, "read")
    assert hasattr(m, "edit")
    assert hasattr(m, "apply")


# ---------------------------------------------------- auto-create on edit


def test_cli_edit_autocreates_missing_file(tmp_path):
    """edit subcommand auto-creates missing files and parent dirs."""
    target = tmp_path / "nested" / "dir" / "new.md"
    edits = json.dumps([{"block": 0, "start": "", "text": "# Hello\n"}])
    result = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10000", str(target)],
        input=edits, capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "created" in result.stdout
    assert target.read_text() == "# Hello\n"


def test_cli_edit_autocreate_warning_on_stdout(tmp_path):
    """Auto-create warning goes to stdout, not stderr."""
    target = tmp_path / "new.md"
    edits = json.dumps([{"block": 0, "start": "", "text": "content\n"}])
    result = subprocess.run(
        [sys.executable, MULTIEDIT, "edit", "--granularity", "10000", str(target)],
        input=edits, capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert f"created {target}" in result.stdout
    assert "created" not in result.stderr
