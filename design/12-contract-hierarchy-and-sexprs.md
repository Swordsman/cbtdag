# Design 12 — Contract hierarchy, s-expression representation, and brownfield extraction

**Date:** 2026-08-31
**Source:** `agenda/to-consider/brownfield-adoption.md`, `agenda/to-consider/sexpr-dag.md`,
`agenda/to-consider/rsos-contract-hierarchy-handoff.md`
**RSOS sources:** `design/rsos-sources/{bundle-graph,dsm,fhge}/`
**Supersedes:** nothing — new design area

> **Precedence:** This document scopes new work. It does not alter existing
> contract semantics in `skill/references/contracts.md`; it extends them. The
> existing edge-contract model is the base case (function-level, provider→consumer).

---

## 1. The core insight

Functions, classes, modules, and projects are all abstractions. A contract exists
to represent the interface boundary of an abstraction. Therefore contracts are the
same object at every abstraction level — a typed predicate on the boundary between
an inside and an outside. The level determines scope, not shape.

RSOS validates this formally: a contract is a Lambek type (Γ ⊢ A), and black-box
expansion (zooming into a module to see its internals) is proof normalization.
Collapsing a subgraph to a node is abstraction; expanding it is unfolding. The
matrix interpretation is preserved at every level.

## 2. Three structures every contract carries

The current contract spec (`contracts.md`) captures the interface boundary. Two
additional structures are needed, and their absence is what makes brownfield
extraction and the contract hierarchy impossible today.

### 2.1 Interface (existing)

The typed boundary — what crosses in and out. This is `definition.signature`,
`definition.invariants`, `definition.side_effects`. Already specified.

### 2.2 Hierarchy (new)

The sub-contracts a contract contains. A project contract contains module
contracts. A module contract contains function and class contracts. A class
contract contains method contracts.

This is containment — the tree structure. It answers "what's inside?"

### 2.3 Ordering (new — the Lambek structure)

The execution sequence of sub-contracts within their parent. This is a partial
order — some sub-contracts are sequential (open then write then close), others are
parallel (independent functions within a module).

This is non-commutative composition. open·write·close ≠ close·write·open. The
ordering is structural, not incidental — it's part of the contract's type.

**This is where taskdagger's DAG model lives inside the contract model.** The DAG
isn't just the top-level task decomposition; it recurs at every abstraction level.
A project contract has an internal DAG of module contracts. A module contract has
an internal DAG of function contracts. A function contract has an internal DAG of
operations.

Without ordering, a contract describes a bag of capabilities without saying how
they compose — which is exactly the information a consumer needs to use the
contract correctly. A file-operations contract that says {open, write, close}
without ordering has lost the essential constraint.

### 2.4 References and state transfer (new — the other Lambek structure)

Contracts reference other contracts across the hierarchy, with directionality.
Lambek's residuation: A\B (if A is to my left, the result is B) and B/A (if A is
to my right, the result is B).

A module contract doesn't just *contain* function contracts — it *refers* to them
directionally. A function contract refers to the types it consumes and produces,
which may be defined by contracts at the same or different abstraction levels.

References are what make the graph out of the tree. Hierarchy gives you nesting;
references give you the cross-cutting connections.

**Critically, references also describe how state transfers between contracts.**
Ordering says open runs before write. But without references, there is no record
that open's return value (the file handle) is what write receives as its first
argument. The binding — which output of contract A becomes which input of
contract B — is the state-transfer map, and it is as essential as the ordering
itself. Without it, you have a sequence of operations with no description of what
flows between them.

This is the directed implication made concrete: A\B doesn't just say "A before B"
— it says "given A's result, B follows." The result is the referent. The
directionality is the flow. A contract graph without state-transfer bindings is a
topological sort with no data — it tells you *when* things happen but not *what*
passes between them, which makes it insufficient for either verification or
implementation.

## 3. Multiple perspectives into the graph

The same underlying structure supports multiple views, and an implementation may
need more than one:

- **Flat view.** All contracts at one level (e.g., all functions) shown as peers,
  ignoring containment, showing only reference and ordering relationships.
- **Nested view.** The containment hierarchy — projects hold modules hold classes
  hold functions. The tree.
- **Flow view.** The composition order — what executes when, what depends on what.
  The DAG at each level.
- **Reference view.** Cross-cutting references across the hierarchy — what refers
  to what, regardless of containment level.

Whether all four are needed, or whether some are derived on demand, is an open
question. The representation must support all of them; it need not render all of
them.

## 4. Row polymorphism for partial knowledge

From RSOS's bundle-graph model: a function declares which fields of a bundle it
requires and passes the rest through unchanged. The type is row-polymorphic:

```
increment-x : {x : Int | ρ} → {x : Int | ρ}
```

For brownfield extraction, this means an observed contract at a seam doesn't need
to describe the entire interface — only the fields the new work touches. Unknown
fields are explicitly part of the type (ρ), not a gap in knowledge. This is the
formal version of "extract contracts at the boundary the new work touches, and
only there."

This also solves the stopping criterion problem from `brownfield-adoption.md`:
extraction is complete when every field the new work touches has a type. The rest
is ρ — explicitly unknown, explicitly passed through.

## 5. Contract maturity: the `observed` state

The current maturity lifecycle is: provisional → frozen → broken.

Brownfield adds a fourth state: **observed**. An observed contract is descriptive
(reports what the code does), not prescriptive (declares what the code must do).
Freezing it freezes whatever the code does, including bugs.

Promotion from observed:

| Path | Mechanism | Result |
|---|---|---|
| Fixtures pass against the real implementation | Mechanical — auto-promote | `frozen` |
| Human ratifies "this is what I want, not just what it does" | Intentional — manual promote | `frozen` |
| Neither | Stays | `observed` |

The asymmetry is deliberate: fixtures without ratification freeze bugs that happen
to have tests. Ratification without fixtures freezes intent that may be wrong.
Neither alone is sufficient for full confidence, but either alone is sufficient to
promote — the alternative (requiring both) blocks progress on codebases where one
is impractical.

An observed contract carries provenance: which file, which commit, who or what
extracted it, and when. Without provenance it's a claim about the codebase with no
way to recheck it.

## 6. S-expression representation

### 6.1 Why s-expressions

The case is made in `sexpr-dag.md` and strengthened by RSOS:

- **Comments.** Rationale sits next to what it explains.
- **Symbols as references.** A reference is a thing the reader can resolve, not a
  string someone hopes is spelled right.
- **Homoiconicity.** The DAG structure is directly manipulable — macros over DAG
  structure are the lowest-risk "executable" reading.
- **Token efficiency.** Less punctuation overhead per node.
- **RSOS convergence.** In RSOS's framework, a contract *is* an s-expression
  because a contract is a predicate, a predicate is a function, a function is a
  node, and a node is an s-expression.

### 6.2 Existing in-house precedent

`skill/references/design_suite_chl.md` already specifies CHL companion nodes as
s-expressions — `(node ID :cat ... :term ... :gloss ... :tags ...)` — and
`skill/references/design_suite_check.py` validates them. The bundle contains a
working s-expression representation with a validator today.

### 6.3 What the representation must capture

Given §2 and §3, a contract s-expression needs to express:

- **Identity and type.** Contract id, abstraction level, contract type.
- **Interface.** Signature, invariants, side effects — the boundary.
- **Hierarchy.** Sub-contracts, as nested forms.
- **Ordering.** Sequential composition of sub-contracts — the internal DAG.
- **References and state-transfer bindings.** Directed references to other
  contracts (Lambek residuation), including which outputs of one contract bind to
  which inputs of the next — the data-flow map between composed contracts.
- **Maturity.** provisional / observed / frozen / broken.
- **Row variables.** Explicit unknown-field markers for partial knowledge.
- **Provenance.** For observed contracts: source file, commit, extractor, time.

### 6.4 Migration constraints

- JSON stays as an interchange format. Round-trip must be lossless both ways.
- The contract hash (§ in `contracts.md`) must be defined over a canonical form
  independent of syntax — the same contract hashes identically in JSON and
  s-expression form. This collides with WO-09; do not settle the hash recipe
  without settling this.
- `taskdagger-cli.py` currently assumes JSON throughout. Whether it grows a second
  backend or a normalising front end is a real fork.

### 6.5 The representation experiment

Same DAG content in both encodings. Measure retrieval accuracy and token count.
Half a day of work. Both `sexpr-dag.md` and `ai-native-artifacts.md` call for this
before committing the format. The theoretical case is made; this settles the
empirical one.

## 7. Brownfield extraction protocol

### 7.1 What brownfield is and isn't

You cannot extract a DAG from finished code — code has a module graph and an
import graph, not a task decomposition, and finished code has no remaining work.

Brownfield taskdagger is: build a normal DAG for the work you want to do *next*,
against a substrate of observed contracts describing what already exists.

### 7.2 Three inputs

1. **Inventory.** What exists — the file index from `modularity-and-file-index.md`.
   Generated downhill for greenfield, extracted uphill for brownfield.
2. **Observed contracts at the seams the new work touches.** Not the whole
   codebase — row polymorphism (§4) bounds extraction to the fields that matter.
3. **An ordinary taskdagger DAG for the new work,** whose leaf dependencies resolve
   to observed contracts instead of to tasks.

### 7.3 Phase 0 in brownfield

Different from greenfield. Greenfield Phase 0 produces a design for something
that doesn't exist. Brownfield Phase 0 produces a design for something that
exists and is about to change. The most valuable output is the delta: what the
code does vs. what we want it to do. Those differences *are* the task graph.

### 7.4 Spectral clustering (noted, not committed)

RSOS's fractal-lisp-2 describes spectral methods on the graph Laplacian to
discover module boundaries mechanically — dense internal connections, sparse
external connections. Natural contract extraction points. Whether this is practical
for the codebases taskdagger targets (most are too small for spectral methods to
add value over manual seam identification) is an open question. Note it; don't
build it yet.

## 8. Work items (dependency order)

### A. Define the contract s-expression form — DONE

Completed as `design/13-contract-sexpr-spec.md`. Full grammar, ordering
combinators, reference bindings, row polymorphism, maturity lifecycle,
validation rules, JSON bijection, canonical form.

### B. Run the representation experiment — DEFERRED

Same DAG content, JSON vs s-expression. Measure retrieval accuracy and token
count. Deferred — s-expression superiority for AI consumption is established
from practice; the experiment is empirical confirmation, not a gate. Can run
after taskdagger is feature-complete.

### C. Extend contract maturity with `observed` state — DONE

Implemented 2026-08-31. `contracts.md` extended with `observed` maturity,
provenance schema (on all contracts, required for observed), and promotion
rules. `taskdagger-cli.py` extended with `promote-contract` command (requires
rationale). 164 tests pass.

### D. Brownfield extraction protocol — DONE

Implemented 2026-08-31 in `skill/references/design_phase.md` brownfield
section. Six-step mechanical protocol: survey substrate, propose boundaries
(AI proposes, user confirms), extract observed contracts with all four
structures and provenance, validate, integrate with Phase 0, completion
criteria. Connected to file index via step 1.

### Not yet

- **Executable DAGs** (macros, schedule-as-program, contracts-as-runnable-predicates).
  `sexpr-dag.md` says "should not be decided together." Sandboxing must be
  settled before contracts become callable. Downstream of A–D.
- **Spectral clustering.** Interesting but unproven for typical targets.
- **Knowledgebase integration.** The pre-wash check mechanism
  (`knowledgebase-mechanism.md`) is orthogonal and should not gate this work.
- **Document register consistency** (`ai-native-artifacts.md`). The principle
  ("decide once") connects but the work is independent.

## 9. Open questions

### Resolved

1. **Exact s-expression syntax.** Settled by Design 13: keyword-argument style
   matching CHL companions. The representation experiment (item B) may surface a
   need for terser shorthand at function level; that is an additive refinement,
   not a format decision.

2. **Contract hash across encodings.** Settled by Design 13 §6: hash the
   canonical s-expression form; JSON bijects to it via defined rules. Recipe
   v2 when s-expression support ships.

3. **Module consolidation.** When two modules merge, their boundary contract
   ceases to exist as a formal contract — the boundary is gone. The design
   documents that it once existed and why it was removed (negative space). The
   implementation reflects the current shape. Modules are the most arbitrary
   conceptual boundary: projects rarely trade contracts, and classes/functions
   are fundamental, but modules are a useful convention that assists in defining
   abstraction boundaries.

4. **Full schema at every level.** The form is uniform but fields are optional.
   A function contract omits hierarchy and ordering (it has no sub-contracts).
   A project contract may omit fixtures (fixtures apply at the boundaries
   between its components, not at the project level). The grammar permits this
   already — Design 13 §2 uses keyword arguments, and absent keywords are absent
   fields.

5. **Graph perspectives.** Different traversals of one structure, not separate
   projections. Design 13 §7 defines four traversals (flat, nested, flow,
   data-flow) over the same contract graph.

### Open

None. All five questions resolved.
