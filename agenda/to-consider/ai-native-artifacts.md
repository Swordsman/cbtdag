# AI-native artifacts, with human renderings as the optional export

**Source:** Type 0, 2026-08-23.

> Also, we should apply the whole "human audience vs AI audience" concept (that we
> applied to the design docs just a session or two ago, earlier today) to
> taskdagger as well, I think: like, the majority of taskdagger is prose and the
> like, so it would make sense to have a version of each document that's intended
> for AI reading, and another version that's intended for humans, if they want to
> read it

## The principle

taskdagger ships prose. Prose is a human format. taskdagger is consumed almost
entirely by agents. So the thing being shipped as the artifact is the human
rendering, and the AI-native version does not exist.

The proposal inverts that: **the AI-native form is the artifact; the human
version is a derived export for whoever wants one.** "If they want to read it" is
the whole of the human version's status.

## It is the same complaint as the JSON one, one layer up

From the same message, on `dag.json`:

> It's designed for human convenience, not AI cognitive ergonomics, which means it
> totally goes against our design philosophy.

Prose is that problem in the documentation layer; JSON is that problem in the
data layer. `sexpr-dag.md` is not a neighbouring item — it is this principle
applied to the other artifact. Decide them together, or better, decide the
principle once and let both fall out of it.

## What this repo already has, and its polarity

The machinery exists. `skill/references/design_suite_chl.md` specifies CHL
companions as s-expression nodes — `(node ID :cat ... :term ... :gloss ... :tags ...)`
— with adjacency matrices for dependency edges and node IDs matching the source
document's section numbering. `skill/references/design_suite_check.py` validates
them: dangling references, orphaned definitions, cycles, unresolved forward
references, node/section correspondence.

**Its polarity is the opposite of this proposal, deliberately.** The same file:

> Companions are non-normative. Phase 1 reads the mission and the spec; a
> companion never introduces a mechanism, and nothing downstream is entitled to
> depend on one.

So the design suite treats prose as the source and the formal companion as a
validator. Under this principle that flips: the formal version is what agents
read, and prose becomes the export. **That is a consequence to work through, not
an objection** — but it does mean adopting the principle re-decides something
WO-21 settled a different way this morning, and WO-21 should be reread before the
flip rather than after.

## Open questions

- **What is the AI-native form for a reference document?** CHL companions are the
  obvious candidate and are already specified and validated. Whether they carry a
  whole protocol document as well as they carry a design spec is untested.
- **Which direction is generated?** Formal-from-prose is what exists today.
  Prose-from-formal is what this principle implies, and nobody has tried it.
- **Does the human export ship in the bundle**, live in the repo, or sit on
  `gh-pages` with the operator documentation.
- **Does this become protocol** — every taskdagger project emits both forms of its
  own documents — or is it how this repo builds taskdagger.
- **Is the premise measurable?** That an agent reads the formal form better, or
  cheaper, than the prose. It is the load-bearing assumption under both this and
  the s-expression DAG, it is a half-day experiment, and it has not been run.
