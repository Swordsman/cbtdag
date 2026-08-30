# WO-17 — Recursive contract decomposition via sub-agents (design phase)

**Priority:** P1
**Source:** Operator direction, recovered 2026-08-30. The concept was originally
described in a different session; this specification is derived from the
operator's summary of it.

## Problem

Design phase (Phase 0) currently produces a flat design suite — mission, spec,
scenarios, walkthrough, companions. Contracts are extracted from the spec during
DAG assembly (Phase 1) and treated as atomic: each contract is a boundary
specification that a single worker implements.

For systems beyond a certain complexity, a contract's scope exceeds what a single
worker can implement without further decomposition. The decomposition currently
happens ad hoc inside the worker — the worker reads the contract, mentally breaks
it into pieces, and builds them. That internal breakdown is invisible to the
protocol: it is not specified, not verified, not recorded, and not available to
any other agent.

The execution phase already has recursion: `chunks.md` specifies nested chunks
executed as sub-DAGs, with frozen boundary contracts as the recursion invariant.
But this recursion operates on an already-assembled DAG — it decomposes the
*build*, not the *design*. A contract that arrives at a worker as a monolith was
designed as a monolith, and execution-phase recursion cannot retroactively give
it internal structure.

## The method

Recursive application of taskdagger's own decomposition protocol to each
contract, during the design phase, until every leaf contract is simple enough to
implement without further breakdown.

### How it works

Given a contract whose scope exceeds the axiom threshold (see §Termination
below):

1. **Sub-decompose.** Treat the contract as a project. Produce a mini design
   suite for it — mission (what this contract delivers), spec (the internal
   architecture), contracts (the sub-interfaces). The design suite can be
   abbreviated: a contract whose internals fit in a few hundred lines does not
   need scenarios and walkthroughs, only a spec and sub-contracts.

2. **Recurse.** Each sub-contract is itself evaluated against the axiom
   threshold. Those that exceed it get their own sub-decomposition. Those that
   do not are terminal — axiomatic contracts that a worker can implement
   directly.

3. **Verify.** The parent contract's specification must be satisfiable by the
   composition of its sub-contracts. This is a structural check: does the union
   of sub-contract interfaces cover every capability the parent promises? The
   main thread (or the operator) verifies this, not the sub-agent that produced
   the decomposition.

### Two modes of operation

**Inline.** The main design thread handles each contract's sub-decomposition
sequentially, with conceptual separation — one contract at a time, each
producing its own mini design suite before moving to the next. Simpler, lower
coordination cost, works well when the contract count is manageable.

**Delegated.** Sub-agents each receive one contract and produce its
sub-decomposition independently. The main thread supplies guidance and verifies
each result. Higher throughput on large contract sets, but requires a
verification protocol: the main thread must check that sub-agent decompositions
are consistent with each other and with the parent design.

The choice between modes is a project-level decision recorded in the manifest.
Both modes produce the same artifacts; they differ only in who does the work and
how much is parallel.

### What it emits

At each level of recursion:

- A **sub-spec** for the contract: its internal architecture and mechanisms.
- **Sub-contracts** at its internal boundaries: the interfaces between the
  components it decomposes into.
- An **axiom inventory**: the terminal contracts that need no further
  decomposition, with a brief statement of why each is terminal.

The recursive structure feeds directly into DAG assembly: the sub-contracts
become tasks with their own chunks, and the axiom inventory maps to leaf tasks
that workers receive.

## Termination

**What is an axiom.** A contract is axiomatic — terminal, needing no further
decomposition — when a competent worker can implement it from the contract
specification alone, without needing to internally decompose it into
sub-problems. This is a judgment call, and it has two operational tests:

- **Single-responsibility.** The contract describes one thing, not several things
  composed. If it says "do X and also Y," it is not axiomatic.
- **Bounded scope.** A worker receiving this contract can hold the entire problem
  in working memory and produce a correct implementation without needing to plan
  an internal architecture. If it needs its own architecture, it is not
  axiomatic.

**What stops runaway recursion.** Three mechanisms, in order of precedence:

1. **The axiom test above.** Most contracts reach it within one or two levels of
   recursion. The design phase produces contracts at a natural granularity;
   sub-decomposition is refining, not pulverizing.

2. **A depth bound.** Configurable in the manifest
   (`design.recursion_depth_limit`, default 3). Hitting it is diagnostic — a
   contract that needs four levels of decomposition is probably misspecified at
   the parent level. The bound stops the recursion and flags for human review
   rather than silently continuing.

3. **The operator.** In delegated mode, the main thread sees every decomposition
   and can halt recursion at any point. In inline mode, the operator can
   intervene at any step. A contract the protocol wants to decompose further but
   the operator considers axiomatic is axiomatic — the operator outranks the
   test.

## Relation to existing protocol

**Execution-phase recursion (`chunks.md`).** Complementary, not competing. Design
recursion produces a deeper DAG; execution recursion runs it. A project that uses
design recursion will naturally produce chunks with sub-chunks, and the existing
execution-phase machinery handles those without modification.

**Hypergranularity (`design/03`).** This is the method that produces the
hypergranular structure. Doc 03 argues for fine composition with swappable
categories; this work order specifies how that composition is arrived at.
Hypergranularity is the property; recursive decomposition is the operation.

**The black-box doctrine.** Design-phase recursion operates *within* a contract —
it opens the box to decompose it. Execution-phase black-box isolation operates
*between* contracts — workers see their own contract and nothing else. These are
different uses of "black box" at different phases. The design phase opens boxes
to structure them; the execution phase closes them to isolate workers. There is
no conflict, but the terminology must be kept clear.

**The wash.** Each level of recursion is a design activity and is subject to the
design-phase wash gate if `wash.design` is enabled. For inline mode, this is one
wash per contract decomposition (likely abbreviated — a sub-spec that fits in a
few hundred lines does not need the full cycle). For delegated mode, each
sub-agent washes its own decomposition, and the main thread washes the
composition of all sub-decompositions at the parent level.

## Acceptance

- The method is documented in `skill/references/design_phase.md`, integrated
  into the Phase 0 protocol as an optional step after the design suite is
  complete, applied to contracts whose scope exceeds the axiom threshold.
- The termination criterion (axiom test) is explicit, does not depend on an
  agent judging its own completion, and has a depth bound.
- Inline and delegated modes are both described with their trade-offs.
- The emitted artifacts (sub-specs, sub-contracts, axiom inventory) are defined
  and their relationship to DAG assembly is specified.
- Integration with, not duplication of, the existing execution-phase recursion
  in `chunks.md` and the hypergranularity framework in `design/03`.
- `python3 scripts/package_skill.py --check` passes, and the bundle is rebuilt
  via the `skill-packaging` skill if a shipped doc is added or changed.

## Files

| File | Why |
|---|---|
| `skill/references/design_phase.md` | Where the method is documented. Currently the smallest phase doc. |
| `skill/references/chunks.md` | Execution-phase recursion — complementary, must not be duplicated. |
| `skill/references/manifest.md` | Where `design.recursion_depth_limit` is configured. |
| `design/03-transport-congruity-and-hypergranular-composition.md` | Hypergranularity — the property this method produces. |
| `skill/references/design_suite_chl.md` | CHL companions — may need a note on companion generation for sub-specs. |

## Notes

The earlier placeholder's §3 questions are answered here:

- **What is an axiom?** Single-responsibility + bounded-scope, with two
  operational tests.
- **What stops runaway recursion?** Axiom test, depth bound, operator override.
- **How does it relate to hypergranularity?** This is the method; that is the
  property.
- **What does it emit?** Sub-specs, sub-contracts, axiom inventory.
- **Where does the black-box boundary sit?** Design opens boxes; execution
  closes them. Different phases, different meanings, no conflict.
- **Does it change the wash?** Each recursion level is subject to the design
  wash gate, scoped to that level's artifacts.


**Priority:** P1
**Status:** **INCOMPLETE — source material not in this repo.** Read §1 before
planning any work against this.
**Source:** Operator direction. The substantive description was produced in a
different session and is not present here or in the Dragonglass AAR.

## 1. What is missing, and why this file exists anyway

The operator has named this as one of three protocol additions this round,
alongside drones (WO-16) and the wash fixes (WO-11, WO-04). The concept:

> Recursive black box planning down to axioms during the design phase.

That sentence is the entire specification currently available. The reasoning,
mechanics, stopping criteria and worked examples were described in another
session and have not been recovered.

This work order therefore **reserves the slot and records where it belongs**. It
must not be implemented from the sentence above — that would mean inventing
doctrine and attributing it to the operator, which is the failure mode that
produced four wrong claims elsewhere in this round of work. `axiom` currently
appears nowhere in this repository.

**First action for whoever picks this up: recover the source session.** Until
then this is a placeholder.

## 2. Where it lands — adjacent material that already exists

The concept is not free-floating; several existing documents circle it. Anyone
recovering the source should read these first, because the work will be to
integrate rather than to add.

| Document | Relevance |
|---|---|
| `design/03-transport-congruity-and-hypergranular-composition.md` | Hypergranularity, swappable categories, the abstraction dependency graph. The nearest existing framework. |
| `design/05-interactive-collaborative-blueprint.md` §"Collapse/expand" | "Zoom into a component to see its internal composition… **Infinite zoom — the hypergranular structure is navigable all the way down.**" This is recursive black-box decomposition, described for the blueprint UI rather than as a design method. |
| `skill/references/design_phase.md` | Phase 0, where this would apply. Currently the smallest of the phase docs. |
| `skill/references/chunks.md`, `wash.md` | taskdagger already recurses at **execution** time — "a nested chunk executed as a sub-DAG is a full recursive taskdagger project," washing at its own phase boundaries, with the frozen boundary contract as the recursion invariant. |

That last row is the important one. **The recursion primitive already exists in
the protocol; it just lives in the wrong phase for this.** Execution-phase
recursion bottoms out at a frozen boundary contract. Design-phase recursion would
have to bottom out at something else — presumably the "axioms" — and defining that
stopping criterion is likely the substance of the missing material.

## 3. Questions the recovered material needs to answer

Recorded so the recovery has a target, not as claims about what it says.

- **What is an axiom here?** What property makes a decomposition terminal —
  irreducibility, being a known primitive, mapping to an existing category in the
  EBC registry, something else?
- **What stops runaway recursion?** Design phase has no equivalent of the frozen
  boundary contract, and this round has already shown what an unbounded loop
  costs (WO-11). A depth bound, a cost bound, or a structural criterion?
- **How does it relate to hypergranularity?** Doc 03 argues for very fine
  composition. Is this the method that produces that structure, or a different
  axis?
- **What does it emit?** A deeper design spec, a pre-decomposed DAG, an
  axiom/primitive inventory feeding contract compilation?
- **Where does the black-box boundary sit?** The existing "let black boxes be
  black" doctrine is about *executor/worker isolation at build time*. Applying
  the same words to design-time decomposition risks conflating two different
  ideas under one phrase — worth deciding deliberately rather than by reuse of
  the term.
- **Does it change the wash?** Design-phase wash is on by default. A recursive
  design process has more phase boundaries than a flat one, and per WO-11 each
  wash is expensive.

## 4. Acceptance — provisional

Cannot be finalised until §1 is resolved. At minimum the finished work will need:

- The method documented in `skill/references/design_phase.md`, or in a new
  reference doc wired into the `SKILL.md` routing table (both required —
  `--check` verifies they agree).
- An explicit termination criterion, and a bound that does not depend on an agent
  judging its own completion — the same principle the wash subsystem is built on.
- Integration with, not duplication of, doc 03's hypergranularity framework and
  the existing execution-phase recursion in `chunks.md`.
- `python3 scripts/package_skill.py --check` passing, and the bundle rebuilt via
  the `skill-packaging` skill if a shipped doc is added or changed.

## Update — 2026-08-23

WO-21 (multi-document design suite) is implemented and shipped, including the CHL
structural companion. **This does not resolve WO-17 and must not be read as
resolving it.**

The adjacency WO-21 §5 flagged is now concrete rather than hypothetical, so state
it precisely for whoever recovers the source material. The CHL companion
decomposes a *finished prose document* into addressable nodes and validates the
reference and dependency structure between them — it runs after writing, and its
stopping point is simply "every significant statement has a node." WO-17, from
its one sentence, is a *method for decomposing a system* during design, and its
stopping point is the thing nobody has specified: what makes a decomposition
terminal.

Those are different questions, and the shipped companion answers neither of
WO-17's. `skill/references/design_suite_chl.md` and
`skill/references/design_suite_check.py` are where the CHL work lives if the
recovered material turns out to touch it.

`axiom` still appears nowhere in this repository outside `agenda/` and
`CLAUDE.md`.

## Notes

Do not merge this into WO-16 or WO-11. The operator named three separate
additions; this is the third and it is the only one whose specification is
missing.

If the source session cannot be recovered, the honest path is to have the
operator describe it fresh rather than reconstruct it from this file. A
reconstruction would carry the authority of a work order without the substance of
one, and this directory already documents what happens when a summary outlives
its basis.
