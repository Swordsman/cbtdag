# WO-04 — Wash cycle interruption, staleness and resume

**Priority:** P2
**Status:** Shelved 2026-08-30
**Reason:** Washing machine put on ice. The one-shot prompt replaces the
multi-pass cycle as the primary wash method; the machine is preserved as cold
storage under `--multi-pass`. Staleness, interruption and resume are
machine-specific problems that do not arise when the wash is a single generation.
**Source:** `design/11-dragonglass-execution-findings.md` F2


## Problem

A wash cycle that is interrupted stays open forever. Nothing detects a stale
cycle, nothing resumes one, and nothing lets a fresh session formally abandon
one. `wash.md` documents concurrent cycles (`TASKDAGGER_WASH_ID`) but is silent
on interruption — which is the failure that actually occurred.

## Evidence

`dragonglass:.taskdagger/wash/executor-20260802T204729Z-executor.json`, still on
disk six days later:

- `state: "washing"` — never closed
- 37 passes, last at `21:14:23Z`, ~27 minutes after start
- `CURRENT.executor-scaffold-poc` still points at it

A session-quota event killed the session mid-cycle. The record holds 43 slot A
findings, 21 B and 33 C, and reads identically to a cycle still in progress.

The consequence is not only the orphan. An interrupted cycle and a productive
cycle are indistinguishable from the record, so a fresh executor cannot tell
whether the phase gate was ever satisfied — and the findings in that record
(including three frozen-contract defects) were recoverable only because a human
went looking days later.

## Change

In `skill/references/washing_machine.py`:

- **Staleness.** On `start` or `load`, if the scope's `CURRENT.*` points at a
  cycle whose last pass is older than a threshold, say so and require an explicit
  choice: resume it, or abandon it with a recorded reason. Do not silently start
  a new cycle over an open one, and do not silently adopt an old one.
- **Terminal states.** A cycle should be able to end as `abandoned` (with reason
  and timestamp) as well as closed. `state: "washing"` on a record nobody is
  washing is a lie the format currently cannot avoid telling.
- **Resume.** Reloading an interrupted cycle should restore the accumulated
  finding set, since that set is what the next pass aims away from. A resumed
  cycle that starts from an empty accumulator is a new cycle wearing an old id.

In `skill/references/wash.md`, add interruption to the Records section: cycles
survive the session, an interrupted one must be resumed or abandoned explicitly,
and an open record is not evidence that a gate was passed.

## Acceptance

- An interrupted cycle is detectable and cannot be silently ignored or silently
  adopted.
- `abandoned` is a recordable terminal state carrying a reason.
- A resumed cycle re-composes questions against the full prior finding set.
- The Dragonglass record above can be loaded and resolved either way without
  hand-editing JSON.
- `python3 -m pytest tests/` and `python3 scripts/package_skill.py --check` pass.

## Notes — read before touching this file

**Do not leak the termination criterion.** Per `CLAUDE.md`: the agent being
washed never decides when the wash ends, the manifest key and `--confidence` flag
are opaque deliberately, and a non-closing empty pass must stay worded exactly
like any other continuing pass. Every surface added here is agent-visible.

Two specific hazards in this change:

- A staleness prompt that reports pass counts, yield trends, or how close a cycle
  was to closing hands the washed agent the criterion. Say a cycle is open and how
  old it is. Nothing else.
- An `abandoned` state must not be reachable by the washed agent's own judgement.
  Abandonment is an operator act, in the same class as `TASKDAGGER_WASH_OVERRIDE`
  — which `wash.md` already marks "not yours to set."

`_assert_well_formed` guards the phrasing rules in `compose_question`. If it
fails after this change, fix the caller; do not relax the assertion.
