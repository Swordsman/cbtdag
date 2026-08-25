# WO-06 — Worker loss and executor durability protocol

**Priority:** P1
**Source:** `design/11-dragonglass-execution-findings.md` F3, F12

> **Outcome (2026-08-25).** Durability section added to `executor.md` (checkpoint
> commits, unreported-worker recovery, never-mark-complete, compaction). Ephemeral
> environment strategy added to `state.md`. Lost-worker detection via dispatch
> records added to `distributed_execution.md`. Packager validates; 108 tests pass.

## Problem

Workers die mid-flight. Sessions hit quota, containers are reclaimed, harnesses
restart. taskdagger has no protocol for it: nothing says what the executor should
do with the output of a worker that never reported, how to record work that
exists but is unverified, or how a fresh executor session recovers.

The Dragonglass executor invented a good protocol under pressure. It is not
written down anywhere, so the next executor invents it again or loses the work.

## Evidence

At least two session-quota events killed workers mid-flight. From `1526f94`:

> Durability commit only — not a completion report. None of these tasks have
> reported, none are marked complete, and none have been executor-verified.
> Committed because the container is ephemeral and a session-quota event has
> already killed workers mid-flight once.
>
> In flight: mcp read_note / write_note / list_directory, the shared write
> service, live-preview, properties-ui, vault-to-db.
>
> Treat as work in progress. Each will be re-committed properly, with
> independent verification, when its worker reports.

And `288686b`, distinguishing two states within one commit — one task
"substantively complete but unverified by the executor", another an "in-flight
snapshot only… Committed for durability, NOT as working code."

That is a durability checkpoint with an explicit non-completion claim, a manifest
of what is in flight, and a per-artifact confidence level. It is the right
protocol and it exists only as prose in two commit messages.

**The compounding problem.** The executor is the one long-lived role, so it is
the one role that compacts — and compaction degrades. Transcript forensics across
~27 compaction summaries found progressive degradation, one summary assessed as
"actively hostile to coherent continuation," each written over the last. The
implicit answer is that state lives on disk rather than in context, but:

- `dag-progress.json` is deliberately **not** committed — rejected in the wash as
  "mutates on every task transition (98 tasks × start/complete) and is fully
  regenerable… 60+ noise diffs."
- The wash record died with the session (see WO-04).

So the executor's durable state is regenerable-but-uncommitted, and its
in-context state is degrading. Neither `state.md` nor `executor.md` acknowledges
the tension.

## Change

**`skill/references/executor.md`** — add a durability section:

- **Checkpoint commits.** When workers are in flight and the environment is
  ephemeral, commit their output for durability. The commit message must state
  that it is not a completion report, list what is in flight, and give per-artifact
  status (substantively complete but unverified / in-flight snapshot, not working
  code). Nothing is marked complete in executor state on a checkpoint.
- **Recovering an unreported worker.** The artifact exists; the report does not.
  Re-dispatch against the same work order rather than adopting the output — the
  work order is a `.md` and an empty folder, and re-running is cheaper than
  verifying someone else's half-finished work. Where re-dispatch is wasteful,
  the executor verifies independently and records the artifact as
  executor-verified rather than worker-reported.
- **Never mark complete what was not reported.** The distinction between "code
  is on disk" and "task is done" is the one thing a checkpoint must not blur.

**`skill/references/state.md`** — resolve the `dag-progress.json` question
explicitly. State that it is regenerable, that committing it is noise, and what
the executor should do instead when the container is ephemeral: either commit it
on session boundaries only, or reconstruct via `init` plus the freeze loop and
re-derive completion from the commit history. Pick one and say so; the current
silence is what forced an ad-hoc call.

**`skill/references/distributed_execution.md`** — the external-worker case has
the same failure with less visibility, since the executor cannot see the worker's
container at all. Say what a dispatch record must contain for a lost worker to be
detectable.

**Compaction.** Add a short note to `executor.md`: the executor should re-read
its state from disk after any compaction rather than trusting carried context,
and should treat a compaction summary's claims about build state as unverified.
This is cheap and it is the one mitigation that does not depend on the harness.

## Acceptance

- The checkpoint-commit protocol is documented with the required message
  elements, close enough to `1526f94` that following it reproduces that commit's
  clarity.
- `state.md` gives a single answer on `dag-progress.json` durability.
- The unreported-worker recovery path is stated, including that re-dispatch is
  usually correct.
- `python3 scripts/package_skill.py --check` passes.

## Notes

Do not turn this into a general crash-recovery framework. The evidence supports
three specific things — checkpoint honestly, re-dispatch rather than adopt, never
mark unreported work complete — and each is a paragraph.

The compaction item is worth keeping narrow for the same reason. taskdagger
cannot fix compaction; it can only stop depending on context surviving it.
