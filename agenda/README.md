# Agenda — the live state of this repo

**If you are a session starting work here, this directory is your orientation.**
`CLAUDE.md` holds durable facts about the repo; this holds what is actually
happening. Nothing else describes current state, and anything that appears to is
stale.

## How it works

**An item's directory is its state.** There is no status field to disagree with
its own file, and no index to fall out of date — moving the file *is* the state
change, and `git log --follow` gives you its history.

| Directory | Means | A session should |
|---|---|---|
| `todo/` | Specified and ready. Nobody has started. | Pick from here. Priority is in the file. |
| `doing/` | Claimed and in flight. | **Read before starting anything** — do not collide. See the claim rule below. |
| `done/` | Finished. Outcome recorded in the file. | Read to avoid redoing work; do not resurrect. |
| `blocked/` | Cannot proceed. The file names exactly what is needed and from whom. | Do not start. Raise the blocker with Type 0 if it is theirs. |
| `to-consider/` | Not yet a task. The problem is real; the shape is not settled. | Think, discuss, or leave alone. Do not implement from a title. |

Priority (P1/P2/P3) lives **inside** each file, not in the directory structure.
State and urgency are different axes — a P1 can be blocked and a P3 can be in
flight.

## Rules

1. **Move the file, don't annotate it.** Changing state means `git mv`. Editing a
   "Status:" line instead is how the previous system rotted.
2. **A `doing/` item names its claimant and date**, at the top of the file. This
   directory is the one that silently accumulates corpses — a session dies, its
   claim never clears, and the item is invisible to everyone afterwards. Exactly
   how the Dragonglass wash cycle sat at `state: "washing"` for six days.
3. **A stale claim is reclaimable.** If a `doing/` item's claim is old and no work
   is visible in the tree, move it back to `todo/` and say so in the file. Do not
   leave it parked out of politeness.
4. **`done/` records the outcome, not just the fact.** What changed, what was
   verified, and anything the next reader should know. A `done/` file that only
   says "done" has thrown away the reason it existed.
5. **`blocked/` states the blocker concretely** — what is missing, who has it,
   and what would unblock it. "Blocked" without that is just abandoned.
6. **Nothing is deleted.** Cancelled work goes to `done/` with the outcome
   recorded as cancelled and why. The record is the point.

## Current state

**Updated 2026-08-31.** Dogfooding round queued.

**Doing (0)** — nothing claimed.

**Blocked (0)**

**Todo (1)**

- `dogfood-v2-design-suite` — P1. Use taskdagger's brownfield protocol on
  itself. Phase 0 design suite for the next version. Key new feature:
  context-cache / session-bootstrap mechanism (every managed project produces a
  pre-computed context artifact for zero-exploration session startup). 9
  to-consider items plus the context-cache feature are the raw input.

**Done (24)** — 22 work orders plus 2 helpers

- `WO-01` freeze gate consistency. Six checks added to `freeze-contract` in CLI.
- `WO-02` external library contracts. Freeze requirement in `contracts.md`;
  `orchestrator.md` 4.6a covers verify-now vs provisional-pending-verification.
- `WO-03` precedence between conventions and contracts. Frozen contract wins;
  conventions govern where no contract speaks; labels constrain nothing.
- `WO-04` wash cycle interruption. **Shelved 2026-08-30** — one-shot prompt
  replaces multi-pass cycles; machine preserved as cold storage under `--multi-pass`.
- `WO-05` wash record consumption. **Shelved 2026-08-30** — same reason as WO-04.
  Two sub-items survive: AAR trigger gate, Dragonglass numbers as first data point.
- `WO-06` worker loss and executor durability. Checkpoint commits, unreported-worker
  recovery, compaction guidance in `executor.md`; ephemeral strategy in `state.md`;
  lost-worker detection in `distributed_execution.md`.
- `WO-07` test path allocation. Work order template carries `{test_artifact_path}`;
  `orchestrator.md` Phase 3.5 adds collision checking and scoping rule.
- `WO-08` runtime dependency closure gets an owner. Phase 1.5 is optional for
  planning and not optional before a build.
- `WO-09` contract hash reproducibility. Canonical form defined.
- `WO-10` sanctioned executor intervention. Four conjunctive conditions plus
  mandatory recording of executor authorship.
- `WO-11` wash budget, scope injection, washer identity, pool widening. All six
  defects addressed in `washing_machine.py`. Merged via PR #8, 2026-08-24.
- `WO-12` adversarial verification. No-peeking split between implementer and test
  author documented in `executor.md`, test-authoring brief in
  `work_order_template.md`, authorship distinction in `SKILL.md`.
- `WO-13` six orchestration rules in `executor.md`.
- `WO-14` rescue and preserve the AAR corpus. Both halves complete 2026-08-08.
- `WO-15` three CLI state-machine bugs. Freeze/break symmetry, chunk rollup
  cross-reference, tier filtering on `ready`. `verify-state` command added.
  16 regression tests.
- `WO-16` drone/pilot pattern. `drone_execution.md` added to the bundle; wired
  into `SKILL.md`, `work_order_template.md`, `manifest.md`, `executor.md`.
- `WO-17` recursive black-box decomposition to axioms. Done 2026-08-30. Integrated
  into `design_phase.md`, `manifest.md`, `CLAUDE.md`.
- `WO-18` integration must gate completion. Integration gate in `executor.md`,
  per-pool verification in `chunks.md`, integration placement in `orchestrator.md`,
  `verification_coverage` in `aar.md`.
- `WO-19` session handoff policy. Seven conventions added to `executor.md`.
- `WO-20` chunk gate in spec-only mode. Chose option 3 (frozen boundary contracts
  satisfy the gate). Done 2026-08-25.
- `WO-21` multi-document design suite. Shipped 2026-08-23. Phase 0 now produces
  six documents; `design_suite_chl.md` and `design_suite_check.py` are new in the
  bundle. The companion doc is `design_suite_companion.md` since 2026-10-17.
- `WO-22` multiedit full CLI. Done 2026-08-30. `mv/cp/rm/mkdir`, `grep/hash/wc`,
  conditional routing.
- `batch-read-write-helper` — built as `skill/references/multiedit.py`.
- `oneshot-wash-primary` — one-shot is now default, multi-pass available via flag.

**To consider (9)** — five added 2026-08-23/24 from Type 0 direction

- **The shipped documents are optimised for neither reader.** Measured: `wash.md`
  is 93 prose lines to 4 of code, `executor_impl.md` is 1 to 149, `state.md` is 4
  prose to 63 table — peers in one directory, three unrelated registers, no rule
  saying which form a document takes. The two readers' content is tangled inside
  each document, so separating them comes before any question of two versions.
  The s-expression item is the same complaint in the data layer.
- **Modularity principle + a tracked file index.** The modularity half largely
  restates existing doctrine less precisely; the index half is new, and is the
  bridge between greenfield and brownfield.
- **Cross-session knowledgebase mechanism.** Intent settled, mechanism open; the
  obvious implementation is known to be wrong.
- **A general repo-state convention + workspace setup check.** Generalises this
  directory beyond taskdagger. Blocked on two cheap decisions — the bucket set,
  and where the convention lives — both expensive to change later.
- **Work orders that cite the spec by section.** Now possible because WO-21 gave the
  spec addressable section numbers; whether it is worth doing turns on a
  worker-autonomy question, not a formatting one.
- **Prewash redactions.** Redactions from the original wash prompt committed in
  `799d31c`. Candidates for remerge if the shipped version underperforms.
- **Rename CLI importable.** `taskdagger-cli.py` has a hyphen, making it
  unimportable via normal Python import.
- **Repo exploration findings (2026-08-30).** Verified inconsistencies and
  recommended actions from a systematic repo audit. Several fixed same-session;
  design/08 action items and dependency manifest gap remain open.

## Where the rest lives

| | |
|---|---|
| Reasoning behind every item | `design/11-dragonglass-execution-findings.md` |
| Evidence | `references/aar__dragonglass-poc-20260804/` — read its `PROVENANCE.md` first; it flags two figures in the corpus that are wrong |
| Durable repo facts | `CLAUDE.md` |

## The organising split

Of the six contract defects the Dragonglass build produced, **three were
documentary** (catchable by reading the DAG) and **three were empirical** (only
discoverable by executing something). The documentary half becomes assembly-time
validators (WO-01); the empirical half becomes freeze-time probes and worker
instructions (WO-02). **The wash owns neither** — which is precisely what lets it
be scoped and budgeted (WO-11).

## Two constraints on all of this

From the AAR, and they bind WO-05 and the knowledgebase item especially:

- **Do not inject past findings into a wash context.** A wash aims away from what
  is already surfaced, so a retrieved corpus suppresses the sweep exactly where it
  was meant to sharpen it. Run accumulated knowledge as **checks before** the wash.
- **Harvest shapes and detectors, not findings.** A finding is project-specific; a
  shape generalises and usually compiles to a check.

## Housekeeping

`python3 scripts/package_skill.py --check` passes on the current tree; run it after
any edit under `skill/`. Several items here change shipped content — after those,
rebuild and commit the bundle via the `skill-packaging` skill, because `skill/`
edits are not shipped until `dist/taskdagger.skill` is rebuilt.
