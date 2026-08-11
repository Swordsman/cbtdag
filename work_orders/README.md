# Work Orders — taskdagger protocol changes

Actionable items derived from the Dragonglass PoC build (2026-08-04, 31/31 tasks,
first taskdagger build to run on drone agents and the first to emit a real
after-action report). Reasoning and routing are in
`design/11-dragonglass-execution-findings.md`; the **primary source is the
Dragonglass AAR**, vendored at `references/aar__dragonglass-poc-20260804/` — read
its `PROVENANCE.md` first, which flags two figures in the corpus that are wrong.

These are briefs for work on **this** repo, not taskdagger work orders in the
protocol sense — there is no `dag.json` here and they carry no contracts. Each is
self-contained: problem, evidence, files to change, acceptance.

## The three additions named this round

Operator direction, and the reason this round exists. Everything else in the
table below is defect repair; these three are protocol additions.

1. **Drones** — WO-16. Promote the pilot/drone pattern from experiment to
   protocol. It is what made the Dragonglass build completable.
2. **The wash machine** — WO-11 (closure bug, token budget, visibility) and
   WO-04 (interruption and resume).
3. **Recursive black-box planning down to axioms, in the design phase** —
   WO-17. **Specification missing**; described in another session and not
   recovered. The work order reserves the slot and must not be implemented from
   its title.

| # | Work order | Priority | Source |
|---|---|---|---|
| WO-17 | [Recursive black-box design to axioms](WO-17-recursive-blackbox-design-to-axioms.md) | **P1 — blocked** | operator; source session not recovered |
| WO-14 | [Rescue and preserve the AAR corpus](WO-14-preserve-aar-corpus.md) | ~~P1~~ **DONE 2026-08-08** | stranded commits |
| WO-16 | [Promote the drone/pilot pattern into taskdagger](WO-16-promote-drone-pilot-pattern.md) | **P1** | operator direction; `context.md` |
| WO-15 | [CLI state machine bugs](WO-15-cli-state-machine-bugs.md) | **P1** | `session-report.json` |
| WO-18 | [Integration must gate completion](WO-18-integration-must-gate-completion.md) | **P1** | verified: no gate can see rendering |
| WO-11 | [Wash: closure bug, token budget, visibility](WO-11-wash-budget-scope-visibility.md) | **P1** | `wash-analysis.md` F1/F2/F5 |
| WO-01 | [Freeze gate checks contract consistency](WO-01-freeze-gate-consistency.md) | P1 | S1–S5, `dg-001`–`dg-003`, `dg-008` |
| WO-02 | [External-library contracts verified before freezing](WO-02-external-library-contracts.md) | P1 | S6, `dg-004`, `dg-006` |
| WO-03 | [Convention / contract precedence](WO-03-convention-contract-precedence.md) | P1 | S3 scoping note |
| WO-06 | [Worker loss and executor durability](WO-06-worker-loss-durability.md) | P1 | `dg-012`, `dg-013` |
| WO-12 | [Adversarial verification](WO-12-adversarial-verification.md) | P1 | AAR finding 3; S7, S8 |
| WO-04 | [Wash cycle interruption and resume](WO-04-wash-cycle-interruption.md) | P2 | orphaned executor record |
| WO-05 | [Consume wash records; trigger AARs](WO-05-wash-record-consumption.md) | P2 | `wash-analysis.md` F4 |
| WO-07 | [Test-path allocation; scaffold test scope](WO-07-test-path-allocation.md) | P2 | S4, S5, `dg-008` |
| WO-08 | [Environment provisioning ownership](WO-08-environment-provisioning.md) | P2 | `dg-005` |
| WO-13 | [Orchestration failure modes](WO-13-orchestration-failure-modes.md) | P2 | `dg-009`–`dg-015` |
| WO-19 | [Session handoff policy](WO-19-session-handoff-policy.md) | P2 | operator; stale handoffs observed |
| WO-09 | [Contract hash reproducibility](WO-09-contract-hash-reproducibility.md) | P3 | assembly notes §9.5 |
| WO-10 | [Sanctioned executor intervention path](WO-10-executor-intervention-escape-hatch.md) | P3 | `dg-011` |

## The split that organises all of this

Of six contract defects, **three were documentary** (catchable by reading the DAG)
and **three were empirical** (only discoverable by executing something). The
documentary half becomes assembly-time validators (WO-01) — strictly better than
sweeping for them. The empirical half becomes freeze-time probes and worker
instructions (WO-02) — the one mechanism this build demonstrated works. The wash
then stops being asked to do either job, which is what lets it be scoped and
budgeted (WO-11).

## Sequencing

~~WO-14 first~~ — **done 2026-08-08**; the corpus is rescued and vendored, so
everything below now cites a source in this repo.

1. **WO-11 first.** The wash is the subsystem that burned the quota three times,
   and defect 0a (the importance qualifier dropped whenever `dwindling`) applies
   to every cycle unconditionally.
2. **WO-15 alongside it** — three specific, reproducible CLI bugs in code this
   repo owns, needing no doctrine judgement. Cheapest real wins available.
3. **WO-01 and WO-02 together** — they overlap at the freeze gate. WO-01 adds
   checks over the contract as written; WO-02 adds the one that requires reaching
   outside it.
4. WO-05 before the next real build, since it is what makes the *next* corpus
   readable.

**Blocked:** WO-17 needs its specification from Type 0 before anything can be
planned against it.

## Before and after

`python3 scripts/package_skill.py --check` passes on the current tree; run it
after any edit under `skill/`.

After finishing any of these, rebuild and commit the bundle via the
`skill-packaging` skill. `skill/` edits are not shipped until
`dist/taskdagger.skill` is rebuilt, and that file is this repo's deliverable.

## Two rules from the AAR that constrain this work

- **Do not inject past findings into a wash context.** A wash aims away from what
  is already surfaced, so a retrieved corpus would suppress the sweep exactly
  where it was meant to sharpen it. Run accumulated knowledge as checks *before*
  the wash.
- **Harvest shapes and detectors, not findings.** A finding is project-specific;
  a shape generalises and usually compiles to a check.
