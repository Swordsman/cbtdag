"""The agenda README's Current state section must match the directories.

`agenda/` is this repo's only live-state location, and its README carries a
hand-written summary of what sits in each bucket. That summary is an index over
the directories -- exactly the thing the directory-is-the-state design was meant
to remove -- and on 2026-08-30 it was found stale on every bucket at once: it
claimed 8 todo items against 3 real ones, 12 done against 21, a `blocked/`
directory that did not exist, and a WO-17 specification that had been recovered
days earlier.

Refreshing the README was half the fix. This is the other half.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENDA = ROOT / "agenda"
README = AGENDA / "README.md"

# README label -> directory name
BUCKETS = {
    "Doing": "doing",
    "Blocked": "blocked",
    "Todo": "todo",
    "Done": "done",
    "To consider": "to-consider",
}


def _current_state() -> str:
    body = README.read_text(encoding="utf-8")
    start = body.index("## Current state")
    end = body.index("## Where the rest lives", start)
    return body[start:end]


def _items(bucket_dir: str) -> list[str]:
    d = AGENDA / bucket_dir
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.iterdir() if p.suffix == ".md")


def _declared_count(section: str, label: str) -> int:
    m = re.search(r"\*\*" + re.escape(label) + r" \((\d+)\)\*\*", section)
    assert m, f"Current state declares no count for {label!r}"
    return int(m.group(1))


@pytest.mark.parametrize("label,bucket", sorted(BUCKETS.items()))
def test_declared_count_matches_directory(label, bucket):
    declared = _declared_count(_current_state(), label)
    actual = len(_items(bucket))
    assert declared == actual, (
        f"agenda/README.md says {label} ({declared}); agenda/{bucket}/ holds "
        f"{actual}. Moving a file is the state change -- update the README in "
        f"the same commit."
    )


@pytest.mark.parametrize("bucket", ["todo", "blocked"])
def test_actionable_items_are_named(bucket):
    """A session picks work from todo/ and must not start blocked/ work.

    An item missing from the README is invisible to a session that reads the
    README and stops there, which is the documented entry path.
    """
    section = _current_state()
    for name in _items(bucket):
        wo = re.match(r"(WO-\d+)", name)
        needle = wo.group(1) if wo else name[: -len(".md")]
        assert needle in section, (
            f"agenda/{bucket}/{name} is not named in the README's Current state"
        )


def test_to_consider_has_a_bullet_per_item():
    """Counting alone would miss a swap -- one item added, one removed."""
    section = _current_state()
    block = section[section.index("**To consider ("):]
    bullets = [line for line in block.splitlines() if line.startswith("- **")]
    assert len(bullets) == len(_items("to-consider"))


def test_status_stays_out_of_the_project_readme():
    """CLAUDE.md: status never goes in README.md. It acquires an expiry date."""
    root_readme = ROOT / "README.md"
    if not root_readme.exists():
        pytest.skip("no root README.md")
    text = root_readme.read_text(encoding="utf-8")
    for marker in ("Status:", "Next step:"):
        assert marker not in text, (
            f"README.md carries a {marker!r} line; live state belongs in "
            f"agenda/ only"
        )
