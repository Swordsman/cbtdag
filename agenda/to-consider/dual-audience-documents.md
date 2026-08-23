# Human-audience and AI-audience versions of taskdagger's own documents

**Source:** Type 0, 2026-08-23 — apply to taskdagger the audience split WO-21
applied to the design suite.

## The precedent is real, and it is not "two versions of one document"

WO-21 shipped this, and the mechanism matters more than the split.
`skill/references/design_phase.md` states the reasoning:

> A single prose spec carries four different loads at once — stating what the
> project is and why, stating every decision in buildable detail, being checkable
> for internal consistency, and being readable by someone who did not write it.
> Optimising it for zero semantic loss and standalone reconstructability drives
> it toward dense precision, which serves mechanism and validation well and
> serves sanity-checking and onboarding badly.

So document 2 (design spec, dense, normative) and document 4 (walkthrough, "the
same mechanisms in plain language, same depth", non-normative) *are* the
audience split, already implemented.

**The anti-drift mechanism is the transferable part, and it is not
synchronisation.** From the same file:

> Documents 3–5 exist to catch what 1 and 2 got wrong; they never introduce
> mechanism, so nothing downstream is entitled to depend on them.

The human-facing rendering is explicitly forbidden from being a source of truth.
Drift between 2 and 4 is therefore *bounded*: a stale walkthrough misleads a
human reader, and cannot corrupt a build. Any version of this proposal that
produces two documents of equal authority instead doubles the drift surface, and
document disagreement is the failure class this repo's entire `CLAUDE.md`
orientation section exists to prevent.

## This repo already has the structure, undeclared — and it has already cost us

`CLAUDE.md`'s Layout table:

- root `*_spec.md`, `taskdagger_orchestrator_v1_0.md` — long-form source
  material, human-readable, does not ship.
- `skill/references/*.md` — condensed shipping versions, what agents actually
  read, normative.

That is a two-audience document set with **no declared normativity direction**.
The long-form is the ancestor; the condensed is authoritative. When they
disagree, nothing says which is right.

It cost something today: `taskdagger_executor_spec.md` documents the executor
side of the three operating modes in detail, and `skill/references/executor.md`
contains two mode strings in the entire file, one of which is the adjective in
"dag.json exists and is validated." The condensation dropped it and nothing
noticed. That is one instance of WO-20 and probably not the only one.

## Open questions

- **Which direction is normative?** WO-21 says the dense version is the source
  and the plain one derives. This repo currently has it backwards. Pick one and
  state it.
- **Generated or written?** Generated cannot drift but reads like a translation.
  Written reads better and rots. WO-21 chose written-plus-non-normative; that
  choice is available here too.
- **Where does the human version live?** In the bundle, in the repo, or on
  `gh-pages` beside the operator documentation. Note the wash-doctrine
  constraint: some human documentation is deliberately kept out of agent reach,
  so "human version" and "not shipped" are already entangled here.
- **Does this become protocol, or stay a repo convention?** If protocol, every
  taskdagger project emits both renderings of its own docs, and that is a real
  cost to impose on users.
