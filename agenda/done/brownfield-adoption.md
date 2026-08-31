# taskdagger against an existing codebase

**Source:** Type 0, 2026-08-23. "Could we take an existing project and create
design docs, a dag.json and work orders out of it? Would we consider the work
that's already been done as virtual contracts?"

**Why it matters, in Type 0's framing:** without it, taskdagger is limited to
one-shotting everything, and most people who would want it have something that
already exists.

## The epistemic problem with "virtual contracts"

A taskdagger contract is **prescriptive**. Its authority comes from being agreed
before anyone built against it — that is the entire reason freezing is safe and
the entire reason parallelism is safe.

A contract extracted from existing code is **descriptive**. It reports what the
code does. The code might be wrong, and an extracted contract cannot tell the
difference between intended behaviour and a bug that nobody has hit yet.

Freezing a descriptive contract freezes the bug into an immutable interface that
every future consumer must now honour. **This is WO-02's failure shape exactly** —
a contract written from expectation rather than observation, frozen before anyone
checked — arriving from the opposite direction.

So an extracted contract needs a maturity state of its own, distinct from
`provisional` and `frozen`, that **cannot be silently promoted**. Promotion
should require either human ratification or fixtures that pass against the real
implementation.

## The reframe that makes it tractable

**You cannot extract a DAG from code.** Code has a module graph and an import
graph; it does not have a task decomposition, and finished code has no remaining
work. A DAG is a plan for work that has not happened.

So brownfield taskdagger is not "reconstruct the DAG that would have built this."
It is:

> Build a normal DAG for the work you want to do **next**, against a substrate of
> observed contracts describing what already exists.

That needs three things, and only the third is a full DAG:

1. An inventory of what exists — see `modularity-and-file-index.md`; the index is
   the input here rather than derived output.
2. Observed contracts **only at the boundaries the new work touches**. Extracting
   the whole codebase is unbounded and mostly wasted; extracting the seam you are
   about to build against is bounded and immediately useful.
3. An ordinary taskdagger DAG for the new work, whose leaf dependencies resolve
   to observed contracts instead of to tasks.

## This is also the dogfooding path

Type 0 raised applying taskdagger to itself, contingent on this. The reframe
above makes it concrete and honest: not pretending taskdagger was built with
taskdagger, but taking the 19 remaining work orders as the work, extracting
observed contracts for `skill/references/*.md`, `taskdagger-cli.py` and
`washing_machine.py`, and running a real DAG over the remainder.

It is also the only measured evidence taskdagger could get about itself since
Dragonglass.

## Open questions

- **What promotes `observed` to `frozen`?** Ratification, passing fixtures, or
  both. This is the load-bearing decision.
- **What does Phase 0 produce when the design already exists as code?** A
  reconstruction of the design that was, or a statement of the design going
  forward? They differ wherever the code is wrong, and that difference is
  probably the most valuable output of the whole exercise.
- **What happens when observed behaviour contradicts the reconstructed mission
  statement?** That is a finding, not an error — say where it goes.
- **How much extraction is enough?** Needs a stopping criterion, and it should
  not be the extracting agent's own judgement. Same principle the wash is built
  on.
- **Does an observed contract carry provenance?** Which file, which commit, who
  or what extracted it, and when — otherwise it is a claim about the codebase
  with no way to recheck it.

## Outcome — 2026-08-31

**Resolved.** All five open questions answered by `design/12-contract-hierarchy-and-sexprs.md`
and `design/13-contract-sexpr-spec.md`:

- Observed→frozen promotion: fixtures pass (auto) or human ratification (manual)
- Phase 0 in brownfield: integrated into `skill/references/design_phase.md`
- Observed contradicting mission: a finding, tracked with provenance
- How much extraction: row polymorphism — extract only at the boundary the new work touches
- Provenance: mandatory on observed contracts (Design 13 §5)

Remaining implementation captured as work items C-D in Design 12 §8.

## Session notes — 2026-08-31 (RSOS integration discussion)

**Key finding: the RSOS bundle-graph model already specifies the contract
hierarchy that brownfield adoption needs.** See `agenda/to-consider/rsos-contract-hierarchy-handoff.md`
for the full synthesis. Summary:

- Contracts segment naturally by abstraction level (function/module/project)
  because they are all the same object — a typed predicate on an interface
  boundary — scoped differently.
- Row polymorphism (bundles carrying fields the function doesn't touch) maps to
  partial knowledge in brownfield: an observed contract only describes the fields
  the new work touches. Unknown fields pass through.
- Spectral clustering (fractal-lisp-2) can mechanically discover module
  boundaries in existing code — the seams where coupling is lowest are the
  natural contract extraction points.
- The s-expression representation question and the brownfield question are now
  the same decision: contracts *are* s-expressions in RSOS.
- Proposed promotion model: fixtures pass → auto-promote to frozen; human
  ratifies → promote to frozen; neither → stays observed.
