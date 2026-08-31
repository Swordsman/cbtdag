# WO-07 — Work orders allocate test paths; scaffold tests stay in scope

**Status:** Done — 2026-08-25

**Outcome:** Work order template carries `{test_artifact_path}` allocated by executor, plus test scoping rule (assert own artifacts, not the repository). `orchestrator.md` Phase 3.5 adds test path allocation with collision checking and the scoping rule, with G1/G2 as worked example. Phase 6 validation table adds artifact collision check. Generation process step 4a allocates the test path. Package check and 108 tests pass.

**Priority:** P2
**Source:** `design/11-dragonglass-execution-findings.md` F7

## Problem

Two related defects in how work orders handle tests.

1. A task is required to deliver tests but its artifact list contains no test
   file, so full compliance is impossible as written and the worker picks a path.
2. A scaffold task's tests assert over the whole repository, so they fail the
   moment any later task writes a file — a landmine planted under every task that
   follows.

`SKILL.md` is emphatic that "tests are part of implementation, never a separate
task." The work order template does not follow through: it never allocates the
path the tests go to.

## Evidence

**Unallocated test paths** (`dag-assembly-notes.md` §8.1):

| Task | Artifacts listed | What happened |
|---|---|---|
| `glue.scaffold.project-structure` (G1) | `.gitignore`, `README.md`, `src/dragonglass/__init__.py` | Wrote its suite to `tests/test_scaffold.py` — **a declared artifact of G2**. The executor relocated 133 tests to `tests/test_repo_layout.py` before dispatching G2. |
| `glue.scaffold.frontend-build` (G3) | `ui/{package.json,vite.config.ts,index.html,tsconfig.json}` | Executor reserved `ui/tests/build-pipeline.test.ts` at dispatch. |

Two workers writing to one file is the collision the artifact list exists to
prevent, and it happened because the list was incomplete.

**Over-scoped scaffold tests** (§9.7, wash passes 26–28):
`test_repo_layout.py::test_src_manifest_matches_exactly` globbed every file under
`src/` and asserted equality against an exact 12-file manifest. It would have
failed on the first file any of the 15 backend tasks wrote. Two further landmines
of the same class sat at lines 467 and 475 — repo-wide `rglob` scans asserting no
`.dragonglass` directory and no `index.db` existed anywhere.

The wash caught all three. The fix — assert the superset (scaffold files still
present) and the boundary (nothing under `src/` outside the frozen package
directories) — is what the frozen contract actually implied.

## Change

**`skill/references/work_order_template.md`:**

- Every work order carries an explicit test artifact path, allocated by the
  executor at generation time from the same namespace as the task's other
  artifacts. A task that must deliver tests and has no test path is malformed.
- Add a scoping rule: **a task's tests assert over the task's own artifacts.** A
  test that scans a directory other tasks will write into is asserting about the
  future, and it will be wrong. Where a task genuinely owns a repo-wide invariant
  (a layout contract does), it asserts the invariant — a superset check, a
  boundary check — not an exact manifest.

**`skill/references/orchestrator.md`:** when compiling artifact lists, allocate
test paths alongside implementation paths and check for collisions across tasks.
The G1/G2 collision is statically detectable — two tasks claiming one path.

Optionally add an artifact-collision check to `taskdagger-cli.py` at `init`.
Cheap, and it catches this class before dispatch rather than at Wave 3.

## Acceptance

- The template requires a test artifact path and says who allocates it.
- The scoping rule is stated with the exact-manifest case as the worked example.
- `orchestrator.md` covers test-path allocation and collision checking.
- If the CLI check is added: two tasks claiming one artifact path is reported at
  `init`, verified against a reconstruction of the G1/G2 case.
- `python3 scripts/package_skill.py --check` passes.

## Notes

The scoping rule matters more than the allocation rule. An unallocated path
produces a collision the executor notices; an over-scoped assertion produces a
failure attributed to whichever innocent task tripped it, twenty tasks later.
Frame it that way in the template.

Note also that the artifact attributed to G1 is now partly executor-authored
(§9.4, see WO-10) — a replay of `contract-scaffold-repo-layout` should treat it
as such.
