# WO-04 — Wash cycle interruption, staleness and resume

**Status:** Cancelled 2026-08-30. Not done — the target no longer exists.
**Source:** `design/11-dragonglass-execution-findings.md` F2

## Why cancelled

`washing_machine.py` is shelved (`agenda/done/shelve-washing-machine.md`) and
`wash.md` is now the whole protocol. This work order is entirely about the
machine's cycle state: staleness detection on `CURRENT.*`, an `abandoned`
terminal state, resuming an accumulated finding set. None of those objects exist
any more. There is no cycle, no pointer, no `state` field to strand.

The underlying failure — an interrupted sweep leaving a record that reads as
finished — did not survive either, but not because it was fixed. A sweep is now
one generation followed by one file write. Interrupted means no record, which is
visibly nothing rather than a lie.

What replaced the concern: `items_emitted` in the record format. It does not
detect interruption; it detects a sweep that was never emitted, which is the
failure this repo actually hit. Different guarantee, weaker, and on trust.

Original specification below. Do not implement it.

## Scope after the one-shot refactor — 2026-08-30

Type 0: *the wash orders are less important now, we refactored the wash and those
work orders are for the old method which is now retained just as a potential
backup method.*

Correct on urgency, and one part of this work order is unaffected in a way worth
stating before anyone treats it as backup-path-only. Verified against
`skill/references/washing_machine.py` at `c84c39941bdd`,
2026-08-30T09:59:15Z — recompute with `sha256sum <path> | cut -c1-12`; a
different hash means relocate by the anchors below.

**Survives unchanged.** `cmd_start` (line 718, anchor `def cmd_start`) writes
`"state": "washing"` at line 730 and sets the `CURRENT.*` pointer for **both**
modes — the mode field at line 724 changes nothing about it. A one-shot cycle
whose session dies before `load` therefore leaves exactly the orphan record this
work order is about. Staleness detection, an `abandoned` terminal state, and
resume all still apply, and one-shot arrives at that state after one generation
rather than thirty-seven passes, so it is reachable *sooner*.

**Backup-path-only now.** The acceptance criterion "a resumed cycle re-composes
questions against the full prior finding set" is multi-pass semantics. One-shot
closes on the first `load` (line 871, anchor `cycle.get("mode") == "oneshot"`),
so there is no accumulator to restore and nothing to aim the next pass away from.
Drop that criterion, or scope it to `--multi-pass`.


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
