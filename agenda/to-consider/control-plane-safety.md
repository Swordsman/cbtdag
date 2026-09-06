# Control-plane safety: hook testing and rule 12

**Source:** Branch 24 (PR #24). 2026-09-01.
**Priority:** high (prevents session-bricking failures)

## What exists on branch 24

Two artifacts:

1. `tests/test_hook_safety.py` (176 lines): generic vaccine test that reads
   `.claude/settings.json`, discovers every hook command, and verifies each
   exits 0 under hostile conditions: empty stdin, malformed JSON, non-git
   working directory, 10-second timeout. Any future hook added to settings.json
   is automatically covered. This is the safeguard for the class of failure,
   not just the instance.

2. **Rule 12 concept** (in the branch's CLAUDE.md, not on master): "Control-plane
   code gets tested before it runs." Hooks are deployed the moment they're
   written; a crash in a UserPromptSubmit hook bricks the session with no
   recovery from inside it. The rule says: test non-ephemeral code before
   committing, not after.

## What happened

Branch 23 added `session_history.py` as a UserPromptSubmit hook. It crashed on
fresh environments (missing logs dir, non-git repo, etc.) and bricked the
session. Branch 24 investigated, built the generic test suite as the vaccine,
and proposed rule 12 to prevent the class of failure.

## Integration path

- Cherry-pick `test_hook_safety.py` from branch 24
- Consider adding rule 12 to CLAUDE.md (needs clean wording that fits the
  existing rule numbering; branch 24's version went through 2 rewrites)
- Run the test suite against current `.claude/settings.json`

## Branch reference

- `origin/claude/hook-hardlock-investigation-qi501v` (PR #24)

## Caveats (from wash)

- `test_hook_safety.py` only tests hooks committed to `.claude/settings.json`,
  not hooks a user adds to `settings.local.json`. Fine as a scope limitation
  but worth documenting.
- Rule 12 went through two rewrites on branch 24: first hook-specific, then
  broadened to "all non-ephemeral code." The broadened version is better but
  neither was vetted by Type 0. Needs clean wording before integration.
- Branch 24 wash finding A-7: a fail-open hook wrapper was discussed during
  that session but never built. The concept (a wrapper that catches exceptions
  and exits 0 so hooks can never brick a session) is worth considering as a
  companion to the test suite.
- Branch 24 wash finding A-34: the test files on branch 24 are branch-locked
  and won't reach master unless cherry-picked. This is true of all branch 24
  artifacts.
