# WO-13 — Orchestration failure modes

**Priority:** P2
**Source:** Dragonglass AAR `failure-reports.json` `dg-009`–`dg-015`,
`README.md` "Orchestration failure modes"

## Problem

Six of the AAR's fifteen event reports are about *running* the build rather than
about the code, and the AAR is explicit that they "exist only in this session's
memory — no tooling records them." They are ordinary mechanics of driving a
parallel build, none of them covered by `executor.md`, and each cost real budget
or nearly corrupted the build record.

## Evidence

Each is `dg-009`–`dg-015` in `failure-reports.json`.

**Dispatch briefs that name files without saying how to read them.** A brief
listing files got one tool call per file — **19 tool calls for a 17-file folder**.
Visible only from worker tool-call patterns in the transcripts, which is why the
AAR bothered persisting them.

**Marking started and dispatching are unbound.** They are separate actions with
nothing linking them. Twice the second was lost, leaving tasks sitting falsely
in-progress — state that every downstream gate reads as truth.

**Executor-authored logic is unreviewed.** The executor's own scheduling filter
had a bug that would have dispatched ~8 workers against modules that did not
exist. Nothing reviews executor code; workers get contracts, fixtures and
verification, and the process driving them gets none.

**A harness "failed" status is a process outcome, not a task outcome.** Of seven
workers killed by quota: one was **complete with 38 passing tests**, one was
30/32, one had produced nothing. Treating the harness status as the task status
would have discarded finished work and re-run it.

**Dead workers' leavings participate in repo-wide gates.** A killed worker's
partial file turned the whole frontend build red — a failure attributed to
whoever ran the build next, not to the worker that died.

**`dg-015`: verification probes carry the same error risk as the code.** The
executor twice wrote probes with wrong signatures and nearly reported correct
implementations as defective.

## Change

All in `skill/references/executor.md` unless noted; each is a short rule, not a
subsystem.

- **Brief construction.** A dispatch brief that names files must say how to read
  them. Type 0's own target, from the session transcript line 1783 — the agent
  "read 19 files in a row separately, **it could have concatenated all of those
  via bash into a single call, or at least a small handful, like maybe 3**." So
  the rule is concrete: concatenate via a shell call, then re-read individually
  only what needs close attention. Cross-reference from `work_order_template.md`.
- **Bind start to dispatch.** Marking a task started and dispatching its worker
  should be one action, or the executor should reconcile in-progress tasks
  against live workers before each wave. A task in-progress with no worker is a
  detectable, recoverable state.
- **Executor logic gets reviewed too.** Any scheduling, filtering or selection
  logic the executor writes for itself is build-critical and should be checked
  against the DAG before it drives a dispatch — at minimum, verify the task set
  it selects exists and matches expectations.
- **Harness status ≠ task status.** On any worker killed by the environment, test
  before re-dispatching, and resume from the transcript where work survived.
  State this next to the WO-06 durability protocol; they are the same incident
  seen from two sides.
- **Quarantine dead workers' output.** A killed worker's partial artifacts must
  not sit where repo-wide gates will collect them. Either move them aside or
  scope the gate.
- **Probes are not privileged.** A verification probe that fails against a task
  reporting green is a claim to check, not a defect to report; validate the probe
  against the contract's fixtures first. Shared with WO-12.

## Acceptance

- Each of the six has a stated rule in `executor.md`.
- Brief-construction guidance is cross-referenced from
  `work_order_template.md`.
- The harness-status rule sits with WO-06's durability protocol rather than in a
  separate section.
- `python3 scripts/package_skill.py --check` passes.

## Notes

Keep these terse. They are operational rules, and their value is that they exist
in a document the next executor reads — not that they are argued at length. The
AAR's own framing is the target register: one sentence of symptom, one of rule.

The batching item overlaps the `bbdbc-tool-batch` skill if that is available in
the executor's environment; prefer pointing at it over restating it.

## Outcome — DONE 2026-08-24

Shipped as one "Orchestration discipline" section in `executor.md` carrying all
six rules: brief construction, binding start to dispatch, reviewing the
executor's own scheduling logic, harness status not being task status,
quarantining a dead worker's output, and probes not being privileged over the
task they test.

Each is a rule rather than a mechanism, per the work order. Brief construction is
cross-referenced from `work_order_template.md`, which is where an executor is
actually writing one.

Note for whoever does WO-06: the harness-status rule is written to sit beside a
durability protocol that does not exist yet. When WO-06 lands, move it next to
that rather than leaving two separate accounts of the same incident. `--check`
passes.
