#!/usr/bin/env python3
"""Block irreversible git operations before they run.

CLAUDE.md operating rule 3 forbids force-push, amend-after-push, `reset
--hard` and any other history rewrite without an explicit ask. Rule 8 says to
prefer a mechanical safeguard where one exists, because a written rule is
enforced by the same judgment that just failed. This is that safeguard.

Wired as a PreToolUse hook on Bash. Exit 2 blocks the call and returns the
reason to the model, so a refusal has to be reported rather than silently
succeeding.

The override is `TASKDAGGER_GIT_OVERRIDE`, following the same convention as
`TASKDAGGER_WASH_OVERRIDE`: it exists so a human can override the machine, and
an agent setting it for itself is the self-certification the design removes.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

OVERRIDE = "TASKDAGGER_GIT_OVERRIDE"


def run(args: list[str]) -> str:
    """Best-effort git query; empty string on any failure."""
    try:
        out = subprocess.run(
            args, capture_output=True, text=True, timeout=5, cwd=os.getcwd()
        )
        return out.stdout.strip()
    except Exception:
        return ""


def head_is_pushed() -> bool:
    """True when HEAD already exists on a remote branch.

    Amending before a push is ordinary work. Amending after one rewrites
    history someone else may have fetched, which is what rule 3 is about.
    Unknown state counts as pushed: refusing a safe amend costs a turn,
    allowing an unsafe one costs the branch.
    """
    return bool(run(["git", "branch", "-r", "--contains", "HEAD"]))


def git_segments(command: str) -> list[str]:
    """Split on shell separators, keeping only segments that invoke git."""
    parts = re.split(r"&&|\|\||[;|\n]", command)
    return [p.strip() for p in parts if re.search(r"\bgit\b", p)]


def find_violation(command: str) -> str | None:
    for seg in git_segments(command):
        if re.search(r"\bpush\b", seg):
            if re.search(r"--force-with-lease|--force\b|(?<!\w)-f(?!\w)", seg):
                return "force-push (`git push --force` / `-f` / `--force-with-lease`)"
            if re.search(r"--delete\b|\s:\S", seg):
                return "remote branch deletion (`git push --delete`)"

        if re.search(r"\breset\b", seg) and re.search(r"--hard\b", seg):
            return "`git reset --hard`"

        if re.search(r"\bfilter-branch\b|\bfilter-repo\b", seg):
            return "history rewrite (`filter-branch` / `filter-repo`)"

        if re.search(r"\bcommit\b", seg) and re.search(r"--amend\b", seg):
            if head_is_pushed():
                return "amend of an already-pushed commit (`git commit --amend`)"

        if re.search(r"\brebase\b", seg) and not re.search(r"--abort|--quit|--continue", seg):
            if head_is_pushed():
                return "rebase of already-pushed commits (`git rebase`)"

    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    if payload.get("tool_name") != "Bash":
        return 0

    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command:
        return 0

    if os.environ.get(OVERRIDE):
        return 0

    violation = find_violation(command)
    if not violation:
        return 0

    print(
        f"BLOCKED — {violation}.\n\n"
        "CLAUDE.md operating rule 3: no irreversible git operations without an "
        "explicit ask. This is enforced here rather than left to judgement.\n\n"
        "Report the block to Type 0 and let them decide. Do not restructure the "
        f"command to evade this check. {OVERRIDE} is theirs to set, not yours — "
        "setting it for yourself is exactly the self-certification this removes.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
