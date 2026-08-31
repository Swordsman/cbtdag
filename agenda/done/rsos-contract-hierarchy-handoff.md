# RSOS ↔ taskdagger contract hierarchy — session handoff

**Date:** 2026-08-31
**Session:** `claude/current-status-review-0val5t`
**Commit at time of writing:** `8df8886` (CLAUDE.md multiedit shorthand update)
**Continues from:** Discussion of brownfield adoption + representation cluster (items #1 and #2 from the to-consider triage)

## Context

Type 0 proposed segmenting contracts by abstraction level — functions, classes,
modules, projects — noting these are all abstractions, which is what contracts
exist to represent. Then shared the RSOS v0.2.3 aimpack (2MB, ~30K lines) for
cross-pollination. The aimpack was not committed to this repo; it was uploaded
as a session attachment. See the RSOS repo for the source material.

## What was read from the aimpack

1. **Bundle-graph model transcript** (`sources/bundle-graph/bundle-graph-model-transcript.txt`) — the full derivation from functions-as-matrices through graphs, bundles, row polymorphism, contracts, delay nodes, snapshots, path tracing, to the unified framework document. ~2600 lines read in full.

2. **Fractal-lisp-2 implementation spec** (`sources/bundle-graph/fractal-lisp-2-implementation-spec.txt`) — working Common Lisp: scheduler, nodes with contracts (pre/post predicates), routing, delay nodes, shared memory, snapshots, Brzozowski path tracing. Key sections read: node structure, contracts (§7), spectral clustering for module discovery. ~4150 lines, selectively read.

3. **FHGE spec** (`sources/fhge/fhge-spec-v0.1.md`) — read in full (~350 lines). Node = Lisp function = matrix isomorph = proof term. Lambek types, semiring-polymorphic execution, fractal black-box expansion as proof normalization.

4. **DSM design spec** (`sources/dsm/dsm-design-specification.md`) — read in full (~200 lines). Discrete symbolic mind: typed nodes, pass-through for unknown types, belief revision (innocent→suspect→guilty→jailed), analogy as structure-preserving mapping.

5. **DSM manifesto** (`sources/dsm/dsm-manifesto.md`) — first 80 lines. Core principles summary.

**Not read:** fractal-lisp-1 (reasoning traces, 5500 lines), DSM transcripts (5250 lines), NDR subpackage, Scythe subpackage, Zen sources, RSOS unified docs, handoff document, scenarios.

## The synthesis

### Contracts are the same object at every abstraction level

Across all three RSOS specs (bundle-graph, FHGE, DSM), the same pattern appears:

| Level | What it is | Contract form |
|---|---|---|
| Function | A node in the graph | Predicate on input/output bundles (pre/post) |
| Module (black box) | A subgraph collapsed to a single node | Boundary contract: the composite of internal contracts, visible only at the boundary ports |
| System/project | The full graph | External interface contract derived from composition |

The mechanics at every level are identical: hide internal complexity, expose a typed interface, compose with other boxes, preserve meaning. Freezing, verifying, observing, and promoting work the same way because the *thing being contracted* is always the same: a typed interface between an inside and an outside.

FHGE makes this formally precise: a contract is a Lambek type (`Γ ⊢ A`), and black-box expansion is proof normalization. Collapsing a subgraph into a node is abstraction; expanding it is unfolding. The matrix interpretation is preserved at every level.

### Row polymorphism solves partial knowledge in brownfield

Bundle-graph's key innovation for taskdagger: a function declares which fields of a bundle it requires and passes the rest through unchanged. The type is row-polymorphic:

```
increment-x : {x : Int | ρ} → {x : Int | ρ}
```

For brownfield extraction, this means an observed contract at a seam doesn't need to describe the entire interface — only the fields the new work touches. Unknown fields are explicitly part of the type (`ρ`), not a gap in knowledge. This is the formal version of "extract contracts at the boundary the new work touches, and only there."

### Spectral clustering discovers contract boundaries mechanically

Fractal-lisp-2 describes using spectral methods on the graph Laplacian to discover:
- subgraphs that behave as reusable modules (dense internal connections, sparse external)
- interfaces and contract boundaries (the sparse external connections)
- candidate black boxes that can be abstracted and named

For brownfield: you don't manually decide where to extract contracts. The module structure of existing code reveals them — the seams where coupling is lowest are the natural extraction points. This gives a mechanical answer to "how much extraction is enough."

### The s-expression question is answered by RSOS

RSOS already commits to s-expressions as the representation for contracts, graphs, and computation. CHL companions in taskdagger are already s-expressions. The question isn't whether s-expressions are better; it's that in RSOS's framework, a contract *is* an s-expression because a contract is a predicate, a predicate is a function, a function is a node, and a node is an s-expression.

The half-day experiment (same DAG, both encodings, measure retrieval accuracy and token count) mentioned in `sexpr-dag.md` is still worth running, but the theoretical case is settled by RSOS's own architecture.

### Proposed promotion model for observed contracts

Three exits from `observed` status:

1. **Fixtures pass** → auto-promote to `frozen`. The contract is mechanically verified against the real implementation. This is the bottom-up path — most natural at function level where contracts are testable predicates.

2. **Human ratifies** → promote to `frozen`. The human asserts "this is what I want, not just what the code does." This is the top-down path — most natural at module/project level where intent matters.

3. **Neither** → stays `observed`. Anything built against it inherits the uncertainty.

This is asymmetric on purpose: fixtures without ratification freeze bugs that happen to have tests; ratification without fixtures freezes intent that may be wrong. Neither alone is sufficient.

### Phase 0 in brownfield is different from greenfield

Greenfield Phase 0 produces a design for something that doesn't exist. Brownfield Phase 0 produces a design for something that exists and is about to change. The most valuable output is the delta: what the code does vs. what we want it to do. Those differences *are* the task graph.

## Proposed next steps (not started)

1. **Define what a taskdagger contract looks like as a typed s-expression.** Function/module/project hierarchy, row-polymorphic bundle types. This unifies the brownfield and s-expression items.

2. **The brownfield extraction question becomes mechanical:** given existing code, extract the bundle type at the seam the new work touches.

3. **Run the representation experiment** from `sexpr-dag.md`: same DAG content in JSON and s-expression form, measure retrieval accuracy and token count. Half a day of work. Settles the empirical question even though the theoretical case is already made.

4. **Document consistency (ai-native-artifacts.md)** is independent of both and can proceed in parallel: apply a register rule across all shipped documents without committing to dual versions.

## What was not resolved

- Exact s-expression syntax for taskdagger contracts (the RSOS model uses Common Lisp forms; taskdagger may want something lighter)
- Whether the spectral clustering idea is practical for the kinds of codebases taskdagger targets (most will be too small for spectral methods to add value over manual seam identification)
- How the RSOS bundle model maps to taskdagger's existing `dag.json` structure — is it a replacement or a layer on top?
- The `design/08` action items (EBC seed) — still need a keep-or-retire decision from Type 0
- The dependency manifest gap (no `requirements.txt` or equivalent)

## Outcome — 2026-08-31

**Resolved.** Handoff fully consumed by `design/12-contract-hierarchy-and-sexprs.md`
(scoping) and `design/13-contract-sexpr-spec.md` (full specification). All proposed
next steps from this document are now either specified (items 1-2) or captured as
work items A-D in Design 12 §8 (items 3-4).

## Agenda state at session end

- **Moved:** nothing (discussion session, no implementation)
- **Touched:** `brownfield-adoption.md` (added session notes pointing here)
- **Created:** this file (`rsos-contract-hierarchy-handoff.md`)
- **Left in consistent state:** yes — everything in `to-consider/` where it belongs
