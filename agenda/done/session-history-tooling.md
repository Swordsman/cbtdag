# Session history tooling

**Source:** Branches 23 and 24 (PRs #23, #24). 2026-09-01.
**Priority:** medium
**Outcome:** Integrated 2026-09-06. Cherry-picked from branch 24, all tests pass.

## What exists on branch 24

Three artifacts, all worth carrying forward:

1. `scripts/session_history.py` (631 lines): SQLite-backed CLI that ingests
   Claude Code JSONL session logs from `~/.claude/projects/`, correlates with
   git history, provides 8 query commands (search, why, commit, sessions,
   replay, files, tools, stats). Tested against a live session log.

2. `tests/test_session_history.py` (356 lines): test suite covering ingestion,
   querying, malformed input, missing directories, empty logs.

3. `references/session_log_format.md` (197 lines): documents the structure of
   `~/.claude/projects/` JSONL logs, event types, conversation threading,
   content block shapes, quirks. Foundation for any session analysis tooling.

## What NOT to carry

The `UserPromptSubmit` hook in `.claude/settings.json` that auto-runs ingest.
This is what bricked sessions (the hardlock that branch 24 investigated). The
tool itself is fine; the hook deployment is what failed.

## Integration path

- Cherry-pick `session_history.py` and `test_session_history.py` from branch 24
- Cherry-pick `session_log_format.md` into `references/`
- Do NOT add the hook; run ingest manually or design a safe invocation path
- Run test suite to verify in current environment

## Branch references

- `origin/claude/hook-hardlock-investigation-qi501v` (PR #24)
- `origin/claude/initial-investigation-eqd2gi` (PR #23, original source)

## Caveats (from wash)

- `session_log_format.md` was written from one session's observation, not
  official documentation. The JSONL format could change between Claude Code
  versions. The reference has no versioning or staleness check. If carried
  forward, stamp it with the CLI version it was observed against.
- `session_history.py` uses SQLite FTS5 for full-text search. FTS5 is not
  guaranteed compiled into sqlite3 on all platforms. The test suite should
  verify FTS5 availability or the tool should degrade gracefully without it.
- Branch 24 wash finding A-10: `session_log_format.md` is not routed in
  `skill/SKILL.md`. If it ships with the skill, it needs routing; if it stays
  in `references/` as repo-only, it doesn't.
