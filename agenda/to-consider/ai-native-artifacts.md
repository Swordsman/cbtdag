# The shipped documents are optimised for neither reader

**Source:** Type 0, 2026-08-23.

> Also, we should apply the whole "human audience vs AI audience" concept (that we
> applied to the design docs just a session or two ago, earlier today) to
> taskdagger as well, I think: like, the majority of taskdagger is prose and the
> like, so it would make sense to have a version of each document that's intended
> for AI reading, and another version that's intended for humans, if they want to
> read it

And, correcting the first two recordings of this item, which both framed it as
prose being the human form:

> No, it's not optimized for humans *or* AI properly, it's an inconsistent
> suboptimal mix of both

## The diagnosis, measured

Not "prose, therefore human." Every shipped document interleaves prose, tables,
code fences and lists in whatever proportion its author reached for, and the
proportions are wildly inconsistent across documents that are peers in one
reference set.

Non-blank line counts by kind, `skill/` at 2026-08-23:

```
file                                    lines  prose  table  fence   list   hdr
aar.md                                    159     23      7     92      9     9
build_briefing.md                          30      4      7      0      7     3
chunks.md                                 103     14     24      3     20    11
contracts.md                               96      9     33     10     13     9
dependency_analysis.md                     39      5      5      0      8     7
design_phase.md                           290     60      8     18     92    22
design_suite_chl.md                       183     29      0     78     17    10
distributed_execution.md                   69     21      7      0     13     7
executor.md                               204     36      5     60     40    20
executor_impl.md                          173      1      0    149      0     8
manifest.md                               194     47     17     93      7     6
orchestrator.md                           239     43     16     64     33    22
parallelism.md                             28      5     10      0      0     4
state.md                                  164      4     63     56      4    12
wash.md                                   165     93     16      4      2    10
work_order_template.md                    213     19      0    133     28     9
worker_autonomy.md                         28      4      0      0     10     4
SKILL.md                                  141     24     40      3     28    11
```

Reproduce it: the script is in the session that wrote this file; re-derive by
classifying each non-blank line as fence / table / header / list / prose.

**The table is a 2026-08-23 snapshot and `wash.md` has since moved.** The
one-shot rewrite (`505bb3a`, 2026-08-30) took it from 165 lines to 213, so the
"93 prose to 4 fence" figure below is stale as a number. The finding is not: the
registers are still unrelated across the three extremes. Re-derive before
quoting a digit.

**Read the extremes.** `wash.md` is 93 prose lines against 4 fence lines —
essentially an essay. `executor_impl.md` is 1 prose line against 149 fence lines
— essentially a program. `state.md` is 4 prose against 63 table. These three sit
in the same directory, are loaded by the same agent in the same session, and are
in three unrelated registers. Nothing anywhere says which form a reference
document should take, so each one took the shape of whatever its author was
thinking in.

That is the actual defect. A human reading the set hits an essay, then a table
dump, then a wall of JSON. An agent gets the same whiplash with no signal that
the representational mode changed.

## What this makes the work

Not "add an AI version alongside the human one." The two concerns are currently
*tangled inside each document*, and the first job is to separate them:

- What is in a document for a human — motivation, rationale, the argument for
  why a rule exists, onboarding, intuition-building examples.
- What is in it for an agent — protocol steps, schemas, gates, decision rules,
  state tables.

Only after that split does "a version for each reader" mean anything, because
right now there is no version of either; there is one artifact serving both
badly, eighteen times, in eighteen different proportions.

**Consistency of register is a separate requirement from choice of register**,
and it may be the cheaper win. Even leaving the form as markdown, a rule saying
which kinds of content take which form — and applying it across all eighteen —
removes the whiplash without settling the harder question.

## Same complaint, one layer down

From the same message, on `dag.json`:

> It's designed for human convenience, not AI cognitive ergonomics, which means it
> totally goes against our design philosophy.

`sexpr-dag.md` is this item applied to the data layer. Decide the principle once.

## What already exists, and its polarity

`skill/references/design_suite_chl.md` specifies CHL companions as s-expression
nodes with adjacency matrices, and `design_suite_check.py` validates them —
dangling references, orphaned definitions, cycles, node/section correspondence.
So a formal, machine-navigable representation of a prose document is already
specified, shipped and checked.

Its polarity is the opposite of this proposal, on purpose:

> Companions are non-normative. Phase 1 reads the mission and the spec; a
> companion never introduces a mechanism, and nothing downstream is entitled to
> depend on one.

Adopting this principle flips that. WO-21 settled it the other way this morning,
so reread WO-21 before the flip rather than discovering the conflict after.


## Correction to the counts above, 2026-08-24

**The table is incomplete and undercounts the problem.** It was produced by
globbing `skill/references/*.md` plus `SKILL.md`, which silently omits the three
top-level documents — `skill/README.md`, `skill/contributing.md` and
`skill/resilience.md`. The bundle carries 25 files; the table accounts for 18.

Re-derive before relying on it, over `skill/**/*.md` rather than one directory.
The direction of the finding is unaffected — three more documents in three more
registers does not make the set more consistent — but the numbers are a floor,
not a measurement.

## Open questions

- **Does the split happen per document, or per kind of content?** Eighteen pairs
  is a lot of surface. It may be that three or four documents are genuinely
  human-facing and the rest are protocol.
- **Consistency first, or form first?** A register rule applied to the existing
  markdown is cheap and independently valuable. Changing the form is not.
- **Which direction is generated**, and is either generated at all.
- **Does the human artifact ship**, or live on `gh-pages` with the operator
  documentation — noting the wash constraint already keeps some human
  documentation deliberately out of agent reach.
- **Is the premise measurable?** That an agent reads a formal representation
  better or cheaper than prose is load-bearing under this and under
  `sexpr-dag.md`, and has not been tested. Same content, both forms, measure
  retrieval accuracy and token count.
