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
*Counts and item names verified 2026-08-30 against the directories themselves.
`tests/test_agenda_readme.py` fails if this section drifts from them again — it
was written because this section had gone stale on every bucket at once.*

**Doing (0)** — nothing claimed.

**Blocked (0)** — the directory does not currently exist. Create it when
something lands there.

**Todo (3)** — one live item and two demoted ones.

- `WO-17` **P1** — recursive contract decomposition via sub-agents. No longer
  blocked: the specification was recovered 2026-08-30. Design-phase recursion
  applied to each contract until every leaf is axiomatic, inline or delegated,
  terminated by an axiom test plus a depth bound. Lands in
  `skill/references/design_phase.md`. **This is the work.** The other two are
  parked below it.
- `WO-04` **P3** — wash cycle interruption, staleness and resume. An interrupted
  cycle stays `state: "washing"` forever and reads identically to a live one, so
  an open record is not evidence that a gate was passed.
- `WO-05` **P3** — consume wash records; trigger AARs at milestones. Records are
  written and never read; AARs are specified and never emitted.

**Both wash items were demoted on 2026-08-30 by Type 0**, on the grounds that the
wash has been refactored and they were written for the multi-pass method, which is
now retained only as a potential backup. Each file carries a dated scope note
saying what its refactor actually cost, verified against the code rather than
assumed — read that note, not just the priority. In short: WO-04's orphan record
is written by the same `cmd_start` path in both modes and so is not backup-only,
while WO-05's aggregate reader lost most of its subject and its AAR trigger never
depended on wash mode at all.

**Done (22)** — `ls agenda/done/` is the list, and each file records its own
outcome. WO-01 to WO-03, WO-06 to WO-16, WO-18 to WO-22, plus the batch
read/write helper (fulfilled by `multiedit.py`), the one-shot wash switch, and
the agenda index consistency pass that produced this section.
Read the file before assuming an item left nothing behind — several record
follow-on constraints, and WO-21's header records a specification Type 0
corrected in session.

**To consider (9)** — the problem is real, the shape is not settled. Do not
implement from a title.

- **Brownfield adoption.** taskdagger against a codebase that already exists. The
  largest of these and the one that unlocks dogfooding: extracted contracts are
  descriptive where frozen ones are prescriptive, so they need a maturity state
  that cannot be silently promoted.
- **The shipped documents are optimised for neither reader.** Peers in one
  reference directory sit in unrelated registers — `wash.md` is essentially an
  essay, `executor_impl.md` essentially a program, `state.md` essentially a
  table — and nothing says which form a reference document should take. The two
  readers are tangled inside each document, so separating them comes before any
  question of two versions.
- **S-expression DAGs**, optionally executable. Collides with WO-09 — the
  contract hash must be defined over the canonical form before that recipe is
  pinned, not after.
- **Modularity principle + a tracked file index.** The modularity half largely
  restates existing doctrine less precisely; the index half is new, and is the
  bridge between greenfield and brownfield.
- **Cross-session knowledgebase mechanism.** Intent settled, mechanism open; the
  obvious implementation is known to be wrong. WO-05 is its first concrete step.
- **A general repo-state convention + workspace setup check.** Generalises this
  directory beyond taskdagger. Blocked on two cheap decisions — the bucket set,
  and where the convention lives — both expensive to change later.
- **Work orders that cite the spec by section.** Possible now that WO-21 gave the
  spec addressable section numbers; whether it is worth doing turns on a
  worker-autonomy question, not a formatting one.
- **Prewash prompt redactions.** Four sentences dropped from the original prompt
  in `799d31c`, kept as remerge candidates if the shipped version underperforms.
  Prewash is multi-pass-only since the one-shot switch, which lowers the stakes.
- **Rename `taskdagger-cli.py` to an importable module name.** The hyphen forces
  every programmatic consumer through an `importlib` dance. Small, and it touches
  the symlink the packager validates.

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
