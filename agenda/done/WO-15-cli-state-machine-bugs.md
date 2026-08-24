# WO-15 — CLI state machine bugs

**Outcome: fixed 2026-08-24.**

## What happened

All three defects fixed in `taskdagger-cli.py`; `verify-state` command added.

| Bug | Fix |
|---|---|
| Freeze does not reverse break | `cmd_freeze_contract` now walks consumers blocked by the re-frozen contract, clears `blocked_by`/`blocked_reason`, checks for other broken contracts before unblocking, and calls `update_ready_status`. Unblock events logged. |
| Chunk rollup never increments | `cmd_init` cross-references chunk membership onto tasks: for each chunk member, sets `chunk_id` on the task state even if the DAG task entry omits it. The existing rollup in `cmd_complete` then fires correctly. |
| `ready` mixes tiers | `cmd_ready` accepts `--tier` to filter by task tier, and always shows the tier tag in output. Case-insensitive matching. |

`verify-state` detects four contradiction types: tasks blocked on frozen
contracts, chunk rollup disagreeing with member status, orphan chunk members
(task listed in chunk but `chunk_id` wrong), and in-progress tasks with no start
record.

16 regression tests in `tests/test_cli.py`. Full suite (108 tests) and
`--check` pass. Bundle rebuilt.

---

**Priority:** P1
**Source:** Dragonglass AAR `session-report.json` → `observations.unexpected_issues`

## Problem

Three defects in `taskdagger-cli.py`'s state handling, all found during the build,
none previously recorded here. Two are outright bugs that corrupted the build
record; the third silently invites out-of-scope work. All three were worked
around by hand.

## Evidence

Verbatim from the executor's session report:

> - `freeze-contract` does not reverse `break-contract`: **16 tasks stayed pinned
>   at blocked/contract_broken** after both contracts were re-frozen.
> - Chunk member rollup never incremented; **chunk state read 0/3 while all 3
>   members were completed.**
> - CLI `ready` output mixes tiers, offering post-PoC tasks that have no work
>   orders.

**1. Freeze does not reverse break.** Renegotiation is a first-class operation —
`contracts.md` documents `provisional → frozen → broken` and back — and the
executor performed it correctly on `contract-store-notes` and
`contract-mcp-read-note`. Both re-froze. Sixteen consuming tasks nonetheless
stayed pinned at `blocked`/`contract_broken`, because breaking a contract
propagates to consumers and re-freezing does not un-propagate. The recovery path
that is supposed to exist therefore does not complete, and the build state says
16 tasks are blocked by a contract that is currently frozen and valid.

**2. Chunk rollup never increments.** The executor's own wash pass 8 caught this
independently: all three `glue-scaffold-poc` tasks read `completed`, while the
chunk record read `status: pending`, `members_completed: 0 of 3`. Every chunk-level
gate reads that record — `chunk-verify`, `expose-outputs`, and the consuming-chunk
gate that releases downstream chunks. The executor had been driving off task-level
state and its own wave plan while the chunk layer silently recorded nothing.

Its note on why that compounds: *"any chunk gate I run against it will be
operating on false input"* — and the same omission repeats for every remaining
chunk unless `chunk-start` is added to the dispatch routine. Whether the root
cause is a missing `chunk-start` call or a rollup that never fires needs
determining; the executor suspected the former, but a completion that does not
roll up into its chunk is a bug either way.

**3. `ready` mixes tiers.** After G2 completed, the ready list offered
`backend.platform.obsidian-config`, `backend.parse.canvas`,
`backend.platform.config-file`, `frontend.theme.css-vars`, `glue.docs.changelog`
and `glue.docs.templates` — all post-PoC, none with work orders. Dispatching from
that list unfiltered breaches an explicit scope instruction and spends budget on
tasks nobody has specified.

## Change

**Freeze/break symmetry.** `freeze-contract` must clear the consumer-side state
that `break-contract` set. Determine whether consumers are recomputed from
contract state or carry their own pinned flags; if the latter, re-freezing has to
walk the same consumer set that breaking did. Add a regression test that breaks a
contract with N consumers, re-freezes it, and asserts all N return to their prior
readiness.

**Chunk rollup.** A task completion must roll up into its chunk's
`members_completed`, or `chunk-start` must be required and its absence must be an
error rather than silence. Whichever is chosen, make the inconsistent state
unrepresentable: a chunk reading `0/3` while all three members read `completed`
should be impossible, or at minimum reported loudly by `chunk-status`.

**Tier filtering.** `ready` should filter by tier, or accept a tier argument, or
at least mark each entry's tier so an executor can see what it is being offered.
The safest default is to surface only tasks that have work orders, since that is
the concrete signal that a task is in scope.

**Add a state consistency check.** A `verify-state` subcommand that reports
contradictions — tasks blocked on frozen contracts, chunks whose rollup disagrees
with their members, tasks in progress with no dispatch record (WO-13). Every one
of these was found by a human noticing, and each is trivially detectable.

## Acceptance

- Break-then-refreeze returns all consumers to their prior readiness; regression
  test covers it.
- Task completion and chunk rollup cannot disagree, or the disagreement is
  reported.
- `ready` no longer silently offers out-of-tier tasks.
- `verify-state` reports the three contradictions above.
- `python3 -m pytest tests/` and `python3 scripts/package_skill.py --check` pass.

## Notes

These are the highest-confidence items in this directory: three specific,
reproducible defects with known symptoms, in code this repo owns, needing no
judgement calls about doctrine.

The freeze/break asymmetry is the worst of the three. Renegotiation is the
documented escape hatch from a bad frozen contract, and it currently leaves the
build in a state that requires manual repair — which means the protocol's answer
to its own most expensive failure mode does not actually work end to end.
