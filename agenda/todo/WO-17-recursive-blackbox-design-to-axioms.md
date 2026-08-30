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
| `design/05-interactive-collaborative-blueprint.md` | "Collapse/expand" section: "Infinite zoom — the hypergranular structure is navigable all the way down." The same recursion described for the blueprint UI rather than as a design method. |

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

**Do not conflate this with the CHL companion.** `design_suite_chl.md`
decomposes a *finished prose document* into addressable nodes and stops when
every significant statement has one. WO-17 decomposes a *system* during design
and stops at the axiom test. Different questions; the shipped companion answers
neither of WO-17's.

## History

This work order replaced a placeholder that reserved the slot from 2026-08-08
while the source material was unrecovered. The specification above supersedes it
in full and the placeholder's open questions are answered in Notes above; the
placeholder text is in `git log --follow` on this path, recovered 2026-08-30 in
commit `505bb3a`.

