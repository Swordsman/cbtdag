# WO-20 — Does `spec-only` mode waive the chunk gate?

**Priority:** P2
**Source:** AAR `completion-report.json` → `stub_accuracy`; executor wash pass 15

## Problem

`executor.md` states the chunk gate unconditionally. The Dragonglass build ran its
entire frontend pool outside it, on a defensible reading, and nobody can say
whether that was legitimate. The doctrine does not address the mode that makes the
question arise.

## Evidence

`executor.md`, quoted by the executor at wash pass 15:

> A consuming chunk cannot start Phase 2 until producing chunks have either: been
> verified (real outputs available), **OR** published frozen boundary contract
> stubs (stub-based build). This is a chunk-level gate, not task-level.

But `spec-only` mode **emits no stubs by construction**. So in that mode the second
branch is unreachable, and a consuming chunk can only start after its producer is
*verified* — which serialises exactly the parallelism the protocol exists to
unlock.

What actually happened, from the executor's own account:

> `frontend-poc` consumes `backend-poc`'s frozen REST contracts. `backend-poc`
> will not be verified until Wave 6, and I explicitly decided against generating
> stubs. `frontend-poc` therefore satisfies **NEITHER** branch, yet my plan starts
> it in Wave 3. […] Either spec-only mode waives the gate (plausible — that mode
> makes contracts advisory and emits no stubs, so the stub branch is unreachable by
> construction) or I am knowingly running ungated, and those have different
> consequences for what chunk verification can claim at the end.

And in `completion-report.json`:

> `stubs_generated: 0` — "spec-only mode emits no stubs. Parallel readiness was
> contract-mediated by **executor judgement**, which is formally outside
> `executor.md`'s chunk gate."

So the build's headline achievement — backend and frontend pools running
concurrently through waves 3–6, with the frontend never reading backend source —
rests on a reading of the doctrine that the doctrine does not authorise.

Note this is not a hypothetical worry the executor raised and dismissed. It
reached the completion report as a recorded caveat on what chunk verification can
claim.

## Change

Decide, and write it down. `skill/references/chunks.md` and
`skill/references/executor.md` must agree on one of:

- **`spec-only` waives the chunk gate.** Frozen contracts are the readiness
  signal; verification gates *output exposure*, not *start*. If so, say what chunk
  verification can still claim at the end, since it no longer had a gate upstream
  of it.
- **The gate holds in every mode**, and `spec-only` therefore serialises chunks
  unless stubs are generated. If so, say that plainly — it is a significant cost
  and people choosing `spec-only` should know they are choosing it.
- **A third branch exists for `spec-only`** — e.g. frozen boundary contracts alone
  satisfy the gate when no stub mechanism exists. This is closest to what was
  actually done and is probably the right answer, but it needs to be written
  rather than inferred.

Whichever is chosen, `executor.md`'s gate statement stops being unconditional and
names the mode it assumes.

## Acceptance

- One answer, stated in both `chunks.md` and `executor.md`, with no daylight
  between them.
- If the gate is waived or relaxed in `spec-only`, the consequence for what chunk
  verification and the completion report may claim is explicit.
- `python3 scripts/package_skill.py --check` passes; bundle rebuilt (this changes
  shipped docs).

## Notes

The executor's framing is the right one and worth preserving: the two readings
"have different consequences for what chunk verification can claim at the end."
This is not a process technicality — it determines whether a completion report is
asserting something it verified or something it assumed.

Related but distinct: WO-18 covers integration verification not gating completion
at all. This one is about the *chunk-level* gate that sits earlier and was
side-stepped on a reading nobody has ratified.

## Outcome

**Completed 2026-08-25.** Chose option 3 (frozen boundary contracts satisfy the gate in spec-only mode).

Changes:
- `executor.md` chunk gate: added third branch for spec-only mode with verification-claim consequences
- `chunks.md`: added "Chunk readiness gate" section documenting all three branches
- Both docs agree: the completion report must record which chunks entered Phase 2 on contract specification alone
