# WO-08 — Environment provisioning needs an owner

**Priority:** P2
**Source:** `design/11-dragonglass-execution-findings.md` F8, F9

## Problem

Workers need a runnable environment — installed dependencies, an interpreter that
can import them — and no task owns providing it. The gap surfaces late, as
workers failing at import or racing each other over a shared manifest file, and
the executor ends up filling it by hand.

## Evidence

Two gaps the Dragonglass executor filled because no task's artifact list covered
them (`dag-assembly-notes.md` §9.6):

**Frontend runtime dependencies.** `ui/package.json` declared none, though the
stack requires CodeMirror 6 and a markdown-it pipeline. The file is the sole
artifact of a *completed* task, so `editor.core` and `render.markdown-html` would
each have had to edit another task's artifact concurrently — corrupting the
lockfile or dropping one another's dependency. The executor added the
dependencies before Wave 3 dispatch.

**Python environment.** From wash pass 0, the cycle's very first finding:

> Backend workers have no runtime dependencies available. pytest is a
> uv-isolated tool that cannot import fastapi/mcp/yaml/click, and G2's venv was
> created in the scratchpad OUTSIDE the repo, so it is not reproducible for any
> other worker.

Without it, workers "either fail at import or silently skip coverage" — the
second being worse, since a task reports green having tested nothing.

**The upstream cause**, from wash pass 24: Phase 1.5 (dependency analysis) was
never run for this DAG, and the CLI reports no dependency hints. `SKILL.md` marks
1.5 "Optional — skip if user doesn't need it." Skipping it left nobody
responsible for the dependency closure.

## Change

**`skill/SKILL.md`** — soften the "optional" framing on Phase 1.5. It is
skippable for planning-only use; it is not skippable before a real build, because
its output is the dependency closure someone must own. State that distinction in
the routing table.

**`skill/references/dependency_analysis.md`** — the phase should emit an explicit
list of runtime dependencies per pool, and name the task that will declare them.
Recommending libraries without assigning ownership of their declaration is the
half-measure that produced this.

**`skill/references/orchestrator.md`** — scaffold contracts should enumerate the
runtime dependency closure as a deliverable, not just the file that would hold
it. `ui/package.json` existing but empty satisfied its contract and left the
project unbuildable.

**`skill/references/executor.md`** — before dispatching the first wave into a
pool, confirm a worker in that pool can actually import its dependencies and run
its test command. This is a one-command pre-flight and it converts a late,
confusing failure into an early, obvious one.

## Acceptance

- The Phase 1.5 routing entry distinguishes planning-only from pre-build.
- `dependency_analysis.md` requires naming the owning task for each dependency
  set.
- `orchestrator.md` states that scaffold contracts own the dependency closure.
- `executor.md` has the pre-dispatch environment check.
- `python3 scripts/package_skill.py --check` passes.

## Notes

Resist specifying tooling. Whether a project uses a venv, uv, a lockfile or a
container is a project decision; the protocol's concern is only that some task
owns it and that the executor verifies it before dispatch.

The silent-skip failure is the one to emphasise. A missing dependency that
crashes is self-reporting; a test runner that skips the suite and exits zero
produces a task reporting success with no coverage, which then passes chunk
verification.

## Outcome — DONE 2026-08-24

Shipped across four files. `SKILL.md` distinguishes planning-only from pre-build
in both the phase table and the reference routing row. `dependency_analysis.md`
makes the runtime dependency closure the one non-advisory output and requires
naming the task that will declare it. `orchestrator.md` gains 4.8: a scaffold
contract owns the closure, not the file that would hold it. `executor.md` adds
the pre-dispatch import-and-test-command check to its prerequisites.

The silent-skip failure is called out explicitly, per the work order's Notes: a
missing dependency that crashes is self-reporting, but a test runner that finds
no suite and exits zero produces a task reporting success with no coverage.
Tooling is left unspecified deliberately. `--check` passes.
