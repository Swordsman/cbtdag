# WO-10 — Sanctioned executor intervention path

**Priority:** P3
**Source:** `design/11-dragonglass-execution-findings.md` F10

## Problem

`worker_autonomy` doctrine is strict and correct: the executor never does a
worker's job, and intervention requires the user's permission first. But it
addresses the case where the executor is *tempted* to intervene on work in
progress. It does not address the case that actually arose — a completed task's
artifact is defective, it blocks dispatch of the next wave, and its worker is
gone.

With no sanctioned path, the choice is violate-the-doctrine-and-record, or
leave-the-build-blocked. The Dragonglass executor chose the first and disclosed
it. That is the right outcome from a doctrine that should not have forced the
choice.

## Evidence

`dag-assembly-notes.md` §9.4, recorded at Type 0's direction:

> The executor edited this file twice — relocating it from
> `tests/test_scaffold.py` (G2's declared artifact) and relaxing an over-scoped
> assertion — without first seeking permission, which `worker_autonomy` doctrine
> requires. Both edits were correct on the merits and are retained, but the
> artifact attributed to `glue.scaffold.project-structure` is partly
> executor-authored, and any replay of `contract-scaffold-repo-layout` should
> treat it as such.

Both edits were unblocking, not improvements: the file sat on another task's
declared path, and its assertions would have failed every subsequent task
(WO-07). Neither could be delegated — G1 was complete and its worker gone, and
re-dispatching G1 to move a file is not proportionate.

The same session also filled two scaffold gaps no task owned (§9.6, WO-08), which
is the same shape: necessary, correct, outside any worker's remit, and outside
the doctrine's vocabulary.

## Change

**`skill/references/worker_autonomy.md`** — add a narrow, explicit exception.
The executor may edit a completed task's artifact without prior permission when
**all** of the following hold:

- the task is complete and its worker is not available;
- the defect blocks dispatch or verification of other tasks;
- the fix is mechanical — relocating a file, correcting scope, removing a
  collision — and does not implement any part of the task's contract;
- re-dispatching the owning task would be disproportionate.

Anything failing one of these is the existing path: ask first.

**Recording is mandatory and is what makes the exception safe.** Every such edit
records what was changed, why, and that the artifact is now partly
executor-authored — because replay assumes an artifact was produced by a worker
fulfilling a contract, and this one was not. Dragonglass's §9.4 entry is the
model; it names the file, both edits, the doctrine it departed from, and the
consequence for replay.

**`skill/references/executor.md`** — cross-reference from the point where the
executor is unblocking a wave, since that is where the situation arises.

## Acceptance

- The exception is stated with all four conditions and is visibly narrow.
- The recording requirement is stated as part of the exception, not as advice.
- The replay consequence — artifact is partly executor-authored — is explicit.
- `executor.md` cross-references it.
- `python3 scripts/package_skill.py --check` passes.

## Notes

The risk in writing this is that it erodes the doctrine it is amending. Keep the
conditions conjunctive and keep "does not implement any part of the task's
contract" load-bearing — that clause is what separates unblocking from
doing-the-worker's-job, and without it the exception swallows the rule.

`worker_autonomy.md` is 2.9 KB and its brevity is a feature. Aim for a short
subsection, not a doubling.

## Outcome — DONE 2026-08-24

Shipped. `worker_autonomy.md` gains "Sanctioned intervention: unblocking, not
doing the job" — four conjunctive conditions, with condition 3 (the fix
implements no part of the task's contract) flagged in the text as the
load-bearing one, since without it the exception swallows the doctrine.

Recording is stated as part of the exception rather than as advice, including
the replay consequence: the artifact is partly executor-authored, so the
fulfillment is not a clean cache entry. `executor.md` cross-references it from
the Critical rules paragraph that prohibits intervention, so the exception is
found at the moment of temptation rather than after.

Kept to a short subsection, per the work order. `--check` passes.
