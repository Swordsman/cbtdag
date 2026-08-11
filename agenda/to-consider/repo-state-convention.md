# A general repo-state convention + workspace setup check

**Raised:** 2026-08-08 (Type 0)
**State:** to-consider — the idea is good; scope and bucket design need settling
**Not taskdagger.** See "Where this belongs" below.

## The proposal

A standard state-tracking directory (the `agenda/` form built in this repo) plus a
script that runs when a repo is opened as a cloud workspace, which:

- verifies `CLAUDE.md` carries the standard session instructions;
- tells the session to survey what documentation exists and where — handoffs,
  design docs, and the like;
- **bootstraps the tracking directory if absent**, populating it from existing
  handoffs plus git history, reading the surrounding context and intent at the
  time those handoffs were written;
- checks whether the repo's actual state matches what any out-of-system handoff
  documents claim;
- records its own failures and observations in dedicated buckets.

## What is clearly right

- **Directory-as-state generalises.** It is not taskdagger-specific. Any repo
  worked by disposable sessions has the same problem.
- **Bootstrap-from-history is the strongest part.** Most repos will never have
  this structure, and reconstructing it is exactly the tedious survey work a
  session is good at.
- **Checking tree state against handoff claims** is the automation of the failure
  that motivated all of this — `dragonglass/README.md` advertising
  "Pre-implementation" four days after a finished build, with nothing detecting it.

## Objection: do not mix state buckets with content-type buckets

The proposal adds `meta-fails/`, `important-warnings/`, `advice/`, `failures/`,
`meta-ideas/` alongside the state buckets. This breaks the invariant the system
runs on.

**The value is a single axis: location = completion state.** An item in `advice/`
has no state — acted on? ignored? still true? — so you need a status field again,
which is the thing directory-as-state exists to remove.

Two orthogonal axes, kept separate:

| Axis | Values | Encoded by |
|---|---|---|
| State | todo / doing / done / blocked / to-consider | directory |
| Kind | warning, failure, advisory, meta, … | filename prefix or frontmatter |

So: an advisory needing action is a `todo/` item tagged `advisory`. `meta-ideas/`
is `to-consider/` tagged `meta`. Failure *logs* are not work items at all — they
are history, and belong in a sibling directory that is explicitly **not**
state-tracked.

**`important-warnings/` specifically should not exist.** A warning in a
subdirectory is a warning nobody reads. That is the WO-14 lesson exactly: the AAR
was the most valuable artifact of the build and was invisible because nothing
pointed at it. Warnings belong at the top of the entry point — loud, like the
WO-17 block in `CLAUDE.md` — or they do not belong anywhere.

## Hazard: bootstrap manufacturing confident state

Reconstruction from commit history is the best idea here and the most dangerous.
An agent inferring state from commit messages will produce authoritative-looking
claims it never verified. This session is the case study: four confident wrong
inferences from secondary sources, each caught by Type 0 rather than by anything
structural.

Bounds:

- Anything inferred lands in **`to-consider/`, marked inferred**, with what it was
  inferred from.
- **Never `done/`.** A wrong `done/` entry means work is silently skipped — the
  worst available failure for this system.
- Never `todo/` either, until a human confirms. Reconstruction *proposes*.
- Record the evidence per item, so the next reader can check rather than inherit.

## Division of labour: script mechanical, agent judgmental

A script can check: does the tracking directory exist, does `CLAUDE.md` carry the
block, are there stale claims in `doing/`, do referenced paths resolve, is
anything in `done/` still referenced as pending elsewhere.

A script cannot check whether a handoff's claims match reality. That needs an
agent reading the tree. So the script does the structural pass and **emits a list
of things needing judgment** rather than attempting them.

Refinement of one stated assumption: *"the directory is accurate so long as
nothing is in `doing/`"* is slightly too strong. An empty `doing/` means no
**known** in-flight work; it does not prove `todo/` matches the tree, since work
can happen without anyone moving a file. Worth a validator, not an assumption.

## Where this belongs

**Not in taskdagger.** taskdagger is contract-based build decomposition; this is
repo-state hygiene, useful in every repo including ones that never run a DAG.
Folding it in makes taskdagger heavier and makes the convention unusable
elsewhere.

Suggested shape: its own small skill plus a setup script, with taskdagger
*recommending* it (WO-19 already asks whether the skill should recommend the
directory form over a single handoff file — Type 0 has since confirmed it should).

## Open questions

- **Bucket set.** Is `to-consider/` plus tags enough, or is there a real state
  the five current buckets miss?
- **Where do non-item logs live** — sibling directory, or out of the tracking
  system entirely?
- **What does the script do on non-conformance** — fail the setup, warn, or
  silently file a `to-consider/` item?
- **Cross-repo consistency.** If several repos adopt this, does the convention
  live in one place, and how does a repo declare which version it follows?
- **Interaction with the harness.** "Runs on workspace open" is environment
  specific; what is the fallback when nothing runs it?

## What would move this to `todo/`

A decision on the bucket set and on where the convention lives. The script is
straightforward once those are fixed; both are cheap to decide and expensive to
change afterwards.
