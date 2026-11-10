# Rename the CHL companion to structural companion

**Priority:** P1
**Done:** 2026-10-17
**Describes the repo as of:** `9ef9b06` plus the commit that adds this file.
**Source:** Type 0, 2026-10-17: the name was "a ... horrendous conflation,
that's just begging for trouble", then "sure you can rename it".

## Why

The fifth design-suite document shipped as the "CHL companion", named for the
Curry-Howard-Lambek correspondence. CHL is Type 0's everyday name for that
correspondence itself, so every "CHL" was ambiguous between the theory and a
taskdagger file type. It cost several rounds of confusion in one session before
the cause was found.

## What changed

- **Name.** "Structural companion", the phrase the docs already used to
  describe the document. "Dependency map" was proposed first and dropped:
  dependency is core vocabulary here (Phase 1.5 dependency analysis, the
  dependency graph), so it would have repeated the collision.
- **Reference doc.** `skill/references/design_suite_chl.md` is now
  `skill/references/design_suite_companion.md`. The sentence explaining the old
  name is gone; the note on the two constraints taken from Lambek stays.
- **File suffix.** `<document>_chl_v<version>.md` is now
  `<document>_companion_v<version>.md`, read from `COMPANION_SUFFIX` in
  `design_suite_check.py`. When a companion is missing, the defect now names
  any file whose stem starts with the document's name but fills no suite role,
  so a suite written under the old suffix is pointed at its own files.
- **Text.** `SKILL.md`, `design_phase.md`, `orchestrator.md`, the checker's
  docstring and messages, the tests, the live agenda items and `CLAUDE.md`.

## Safeguard

- `RESERVED_TERMS` in `scripts/package_skill.py`. A reserved term anywhere in
  the bundle, as a word in the text or part of a file name, refuses the build.
  `chl` is the first entry. `tests/test_package_skill.py` covers the check and
  asserts that the shipped tree is clean.
- `CLAUDE.md`, "Editing the skill": name a thing for what it does, not where the
  idea came from, and not a term already in use; add any collision found to
  `RESERVED_TERMS`.

## Verified

- `pytest tests/`: 217 passed, 3 failed. The same 3 fail on the untouched tree:
  they are the `Stop:*` cases in `test_hook_safety.py`, which look for
  `/home/user/flight-recorder/scripts/littlewing_hook.py`, a path that does not
  exist in this container. The 8 new tests all pass.
- `python3 scripts/package_skill.py --check`: passed, with the reserved-term
  check active.
- Case-insensitive grep for `chl`: nothing under `skill/`. The remaining hits
  are the tests that exercise the old suffix, the `RESERVED_TERMS` entry, the
  history in `CLAUDE.md`, the hand-written state summary in
  `agenda/README.md`, which a separate change replaces with a generated report,
  and the measurement row named below.

## Not changed

Historical records keep the old name, because they describe what was true when
they were written: `agenda/done/WO-17`, `WO-21` and
`rsos-contract-hierarchy-handoff`, `design/12`, `design/13`, the Dragonglass
AAR, and the measurement row for `design_suite_chl.md` in
`agenda/to-consider/ai-native-artifacts.md`.

Design suites in other projects still use the `_chl` suffix. Renaming their
files is the migration, and the checker names them when it reports the missing
companion. The copy of this skill in the sync-swords plugin is updated
separately and was not checked here.

> **Precedence:** This record supersedes the name "CHL companion" and the
> `_chl` suffix wherever earlier documents use them.
