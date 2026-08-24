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

**Blocked (1)** — needs Type 0

- `WO-17` recursive black-box design to axioms. **Specification missing**; it was
  described in a session that was not recovered. `CLAUDE.md` nags about this every
  session. Do not implement it from its title.

**Doing (0)** — nothing claimed.

**Done (6)** — four closed 2026-08-24, all doc-only, applied as one batch

- `WO-03` precedence between conventions and contracts. Frozen contract wins;
  conventions govern where no contract speaks; labels constrain nothing.
- `WO-08` runtime dependency closure gets an owner. Phase 1.5 is optional for
  planning and not optional before a build.
- `WO-10` sanctioned executor intervention. Four conjunctive conditions plus
  mandatory recording of executor authorship.
- `WO-13` six orchestration rules in `executor.md`. See its outcome note before
  starting WO-06 — the harness-status rule expects WO-06's durability protocol
  to sit beside it.
- `WO-14` rescue and preserve the AAR corpus. Both halves complete 2026-08-08.
- `WO-21` multi-document design suite. Shipped 2026-08-23. Phase 0 now produces
  six documents; `design_suite_chl.md` and `design_suite_check.py` are new in the
  bundle. Type 0 corrected the specification in session — read the done file's
  header before assuming the work order below it is current.

**To consider (8)** — five added 2026-08-23/24 from Type 0 direction

- **Brownfield adoption.** Running taskdagger against a codebase that already
  exists. The largest of these and the one that unlocks dogfooding: extracted
  contracts are descriptive where frozen ones are prescriptive, so they need a
  maturity state that cannot be silently promoted.
- **S-expression DAGs**, optionally executable. Collides with WO-09 — the
  contract hash must be defined over the canonical form before that recipe is
  pinned, not after.
- **The shipped documents are optimised for neither reader.** Measured: `wash.md`
  is 93 prose lines to 4 of code, `executor_impl.md` is 1 to 149, `state.md` is 4
  prose to 63 table — peers in one directory, three unrelated registers, no rule
  saying which form a document takes. The two readers' content is tangled inside
  each document, so separating them comes before any question of two versions.
  The s-expression item is the same complaint in the data layer.
- **Modularity principle + a tracked file index.** The modularity half largely
  restates existing doctrine less precisely; the index half is new, and is the
  bridge between greenfield and brownfield.
- **A batch read/write helper.** Both halves already work as one-call idioms; what
  is missing is atomicity, dry-run, drift detection and failure reporting. The
  strong version consumes the work-order Files table directly — hashes, ranges,
  anchors — which makes a work order executable rather than hand-read.
- Cross-session knowledgebase mechanism. Intent settled, mechanism open; the
  obvious implementation is known to be wrong.
- A general repo-state convention + workspace setup check. Generalises this
  directory beyond taskdagger. Blocked on two cheap decisions — the bucket set,
  and where the convention lives — both expensive to change later.
- Work orders that cite the spec by section. Now possible because WO-21 gave the
  spec addressable section numbers; whether it is worth doing turns on a
  worker-autonomy question, not a formatting one.

**Todo (14)** — start here. Suggested order:

1. **WO-11** — the wash. Burned the quota three times, and defect 0a (the
   importance qualifier dropped whenever `dwindling`) applies to every cycle
   unconditionally.
2. **WO-15** — three specific, reproducible CLI bugs in code this repo owns. No
   doctrine judgement needed; cheapest real wins available.
3. **WO-01 + WO-02 together** — they overlap at the freeze gate. WO-01 checks the
   contract as written; WO-02 adds the one check that requires reaching outside
   it.
4. **WO-05** before the next real build — it is what makes the *next* corpus
   readable.

The rest are prioritised in-file. WO-16 (drones) and WO-04 (wash interruption) are
the other two P1s carrying operator direction. WO-20 asks a doctrine question the
Dragonglass build side-stepped and the completion report flagged: whether
`spec-only` mode waives the chunk gate.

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
