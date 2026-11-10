#!/usr/bin/env python3
"""Print the agenda's current state, computed from agenda/ on every run.

An item's directory is its state, so the state is never written down anywhere:
this script reads the directories and reports what they hold. Nothing is
cached, so the report cannot go stale.

Usage:
    python3 scripts/agenda_report.py          # counts, plus every open item
    python3 scripts/agenda_report.py --all    # done items listed too
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

AGENDA = Path(__file__).resolve().parent.parent / "agenda"

# Reading order: what needs attention first.
STATES = ("doing", "blocked", "todo", "to-consider", "done")


def field(text: str, name: str) -> str:
    """The value of the first `**Name:** value` line, or ''."""
    marker = f"**{name}:**"
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(marker):
            return line[len(marker):].strip()
    return ""


def title(text: str, fallback: str) -> str:
    """The first top-level heading, or the fallback."""
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def items(agenda: Path, state: str) -> list[dict[str, str]]:
    rows = []
    for path in sorted((agenda / state).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        rows.append({"name": path.stem, "title": title(text, path.stem),
                     "priority": field(text, "Priority"),
                     "claimed": field(text, "Claimed")})
    return rows


def report(agenda: Path, list_done: bool = False) -> str:
    lines = []
    for state in STATES:
        rows = items(agenda, state)
        lines.append(f"{state} ({len(rows)})")
        if state == "done" and not list_done:
            continue
        for row in rows:
            notes = [row["priority"]] if row["priority"] else []
            if state == "doing":
                notes.append("claim: " + (row["claimed"] or "MISSING"))
            suffix = f"  [{'; '.join(notes)}]" if notes else ""
            lines.append(f"  {row['name']}: {row['title']}{suffix}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Report the agenda's current state.")
    ap.add_argument("--all", action="store_true", help="list done items too")
    args = ap.parse_args(argv)
    print(report(AGENDA, list_done=args.all))
    return 0


if __name__ == "__main__":
    sys.exit(main())
