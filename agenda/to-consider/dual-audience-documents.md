# Human-audience and AI-audience versions of taskdagger's own documents

**Source:** Type 0, 2026-08-23 — apply to taskdagger the audience split WO-21
applied to the design suite. "The majority of taskdagger is prose and the like,
so it would make sense to have a version of each document that's intended for AI
reading, and another version that's intended for humans, if they want to read it."

## What the precedent actually is

The split is **prose document versus CHL structural companion** — not two prose
renderings at different densities. `skill/references/design_suite_chl.md`:

> Prose has no handle finer than "the whole document." You cannot point at
> statement 3.5.1 of a design spec, ask what it depends on, and get an answer —
> you can only re-read. The companion gives every significant statement an
> address, a type, and a dependency edge, which turns questions that previously
> needed a careful reader into questions a script answers the same way every time.

A companion is s-expression nodes — `(node ID :cat ... :term ... :gloss ... :tags ...)`
— plus adjacency matrices for the dependency edges, with node IDs matching the
source document's section numbering so the two are navigable side by side.

**Drift is handled mechanically, not by convention.** A companion is written
after its source and re-validated whenever the source changes, and
`design_suite_check.py` computes the integrity report — dangling references,
orphaned definitions, cycles, unresolved forward references, node/section
correspondence. Four counts, all pass/fail. So the objection that two versions
double the drift surface does not apply here: the second version is checked
against the first by a script.

## The one real question

In the design suite the agent reads the **prose**. `design_suite_chl.md` closes:

> Companions are non-normative. Phase 1 reads the mission and the spec; a
> companion never introduces a mechanism, and nothing downstream is entitled to
> depend on one.

Type 0's proposal is the other arrangement: the companion is *what the AI reads*.
That inverts the assignment, and it does not survive the word "non-normative" —
whatever agents actually consume is what governs their behaviour, whatever the
document says about itself. So the proposal needs one of:

- **Companion is normative, prose derives from it.** Honest about what governs.
  Costs the prose its status as source of truth, and prose is where nuance that
  resists formalisation currently lives.
- **Companion is an index, not a substitute.** The agent reads it to locate, then
  reads the prose passage it points at. Preserves the existing assignment and is
  the smaller change — and it is close to what the work-order locating rules in
  `CLAUDE.md` already do by hand.
- **Both normative, checked against each other.** The checker already exists.
  Most expensive, and needs a stated tie-breaker for the case the checker cannot
  see: agreement in structure but divergence in meaning.

## Note the convergence with `sexpr-dag.md`

The companion format is already s-expressions, already in the shipped bundle,
already validated by a shipped script. **The dual-audience proposal and the
s-expression DAG proposal are the same idea applied to two artifacts.** Anything
decided here about reader-facing formal representation should be decided with
that item, not separately.

## Where this repo already stands

`CLAUDE.md`'s Layout table describes root `*_spec.md` as long-form source and
`skill/references/*.md` as condensed shipping versions. That is a two-document
structure with no declared normativity direction and no checker — a different
and worse arrangement than the CHL one, since nothing detects divergence.

It has already cost something: `taskdagger_executor_spec.md` documents the
executor side of all three operating modes, and `skill/references/executor.md`
contains two mode strings in the whole file, one of which is the adjective in
"dag.json exists and is validated." The condensation dropped it and nothing
noticed. That is one instance of WO-20 and probably not the only one.

## Open questions

- Which of the three arrangements above.
- Which documents get companions — all of `skill/references/`, or the ones
  agents actually load most.
- Does this ship as protocol (every taskdagger project emits companions for its
  own docs) or stay a convention for this repo.
- Does the companion cost less to read than the prose it indexes? The premise is
  that it does. It is measurable and has not been measured.
