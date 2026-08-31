# Design 13 — Contract S-Expression Specification

**Date:** 2026-08-31
**Depends on:** Design 12 (scoping), `skill/references/contracts.md` (existing schema),
`skill/references/design_suite_chl.md` (s-expression precedent)
**RSOS sources:** `design/rsos-sources/{bundle-graph,fhge}/`

> **Precedence:** Extends `contracts.md`. The existing JSON contract schema remains
> valid; this spec defines a parallel s-expression representation with lossless
> bidirectional mapping. Where field semantics differ (§2 adds new fields), both
> representations carry them.

---

## 1. Design principles

**One form at every abstraction level.** A contract on a function boundary and a
contract on a project boundary use the same s-expression grammar. The level
determines which fields are populated, not which grammar is used.

**Interface + hierarchy + ordering + references.** Every contract carries four
structures (Design 12 §2). The s-expression form makes all four explicit and
navigable. Omitting any of the four is a lossy representation — the spec
requires all four to be expressible, though any may be empty.

**Symbols over strings.** A reference to another contract is a symbol the reader
can resolve, not a string someone hopes is spelled right. Dangling symbols are
structural errors, catchable by the same machinery that validates CHL companions.

**Row variables for partial knowledge.** An observed contract extracted from
existing code need not describe the full interface. Unknown fields are part of
the type, not a gap in it.

**Round-trip with JSON.** The s-expression form and the JSON form are
interconvertible without loss. The contract hash is defined over a canonical
normal form independent of syntax.

---

## 2. The contract form

### 2.1 Grammar

```
CONTRACT    := (contract ID FIELD*)

ID          := symbol                        ;; unique kebab-case identifier

FIELD       := :level LEVEL
            |  :type TYPE
            |  :maturity MATURITY
            |  :interface INTERFACE
            |  :hierarchy HIERARCHY
            |  :ordering ORDERING
            |  :references REFERENCES
            |  :provenance PROVENANCE
            |  :fixtures FIXTURE*
            |  :verification STRATEGY
            |  :meta META-FIELD*

LEVEL       := function | method | class | module | project
               ;; determines scope, not shape

TYPE        := interface | schema | behavioral
               ;; same as contracts.md

MATURITY    := observed | provisional | frozen | broken
               ;; observed is new (Design 12 §5)

INTERFACE   := (interface IFIELD*)
IFIELD      := :signature SEXPR
            |  :invariants (SEXPR*)
            |  :side-effects (SEXPR*)
            |  :row-var symbol              ;; the ρ in {x : Int | ρ}
            |  :description STRING

HIERARCHY   := (contains CONTRACT*)
               ;; sub-contracts, nested. May be empty.

ORDERING    := (sequence STEP*)
               ;; the internal DAG of sub-contract execution
STEP        := symbol                       ;; reference to a sub-contract ID
            |  (par STEP*)                  ;; parallel group
            |  (seq STEP*)                  ;; sequential group (explicit)
            |  (gate CONDITION STEP*)       ;; conditional execution

REFERENCES  := (refs BINDING*)
BINDING     := (bind SOURCE-PORT TARGET-PORT)
               ;; state-transfer: which output of one sub-contract
               ;; becomes which input of the next
SOURCE-PORT := (from CONTRACT-ID PORT-NAME)
TARGET-PORT := (to CONTRACT-ID PORT-NAME)

PROVENANCE  := (provenance PFIELD*)
               ;; required when maturity = observed
PFIELD      := :source-file STRING
            |  :commit STRING
            |  :extractor STRING           ;; who/what extracted this
            |  :extracted-at STRING        ;; ISO 8601
            |  :confidence FLOAT           ;; 0.0–1.0, extractor's self-assessment

FIXTURE     := (fixture LABEL FFIELD*)
FFIELD      := :input SEXPR
            |  :expected-output SEXPR
            |  :expected-error SEXPR
            |  :notes STRING

STRATEGY    := type-check | schema-validation | test-assertion | human-review

META-FIELD  := :name STRING
            |  :parties (PARTIES)
            |  :scope SCOPE
            |  :blocking BOOL
            |  :hash STRING
            |  :hash-recipe-version INT
PARTIES     := (parties :provider symbol :consumers (symbol*))
SCOPE       := internal | boundary | derived
```

### 2.2 Minimal examples

**Function-level contract** — the simplest case, equivalent to the current JSON
schema. No hierarchy, no ordering, no sub-contracts.

```lisp
(contract increment-x-api
  :level    function
  :type     interface
  :maturity frozen
  :interface (interface
    :signature (-> (bundle :x Int | ρ)
                   (bundle :x Int | ρ))
    :invariants ("output :x = input :x + 1"
                 "all fields except :x preserved")
    :side-effects (none)
    :row-var ρ)
  :fixtures
    (fixture "happy path"
      :input (:x 5 :y "hello")
      :expected-output (:x 6 :y "hello"))
    (fixture "error: non-integer"
      :input (:x "not-a-number")
      :expected-error (:type type-error :field :x))
  :verification type-check
  :meta
    :name "Increment X"
    :parties (parties :provider task-impl-x :consumers (task-use-x task-use-x2))
    :blocking t)
```

**Module-level contract** — contains function contracts, has internal ordering
and state-transfer bindings.

```lisp
(contract file-operations
  :level    module
  :type     behavioral
  :maturity frozen
  :interface (interface
    :signature (-> (bundle :path String :content Bytes | ρ)
                   (bundle :bytes-written Int :path String | ρ))
    :invariants ("file at :path contains :content after completion"
                 "partial writes are not visible to other consumers")
    :side-effects (filesystem-write))

  :hierarchy (contains
    (contract file-open
      :level    function
      :type     interface
      :maturity frozen
      :interface (interface
        :signature (-> (bundle :path String :mode Keyword | ρ)
                       (bundle :handle FileHandle :path String | ρ))
        :side-effects (filesystem-open)))

    (contract file-write
      :level    function
      :type     interface
      :maturity frozen
      :interface (interface
        :signature (-> (bundle :handle FileHandle :content Bytes | ρ)
                       (bundle :handle FileHandle :bytes-written Int | ρ))
        :side-effects (filesystem-write)))

    (contract file-close
      :level    function
      :type     interface
      :maturity frozen
      :interface (interface
        :signature (-> (bundle :handle FileHandle | ρ)
                       (bundle :closed Bool | ρ))
        :side-effects (filesystem-close))))

  :ordering (sequence
    (seq file-open file-write file-close))

  :references (refs
    (bind (from file-open :handle) (to file-write :handle))
    (bind (from file-open :handle) (to file-close :handle))
    (bind (from file-write :bytes-written) (to file-operations :bytes-written)))

  :verification test-assertion
  :meta
    :name "File Operations"
    :parties (parties :provider fs-module :consumers (data-export logging))
    :blocking t)
```

**Observed contract** — extracted from existing code, brownfield scenario.
Carries provenance and row variable for partial knowledge.

```lisp
(contract observed-user-service
  :level    module
  :type     interface
  :maturity observed
  :interface (interface
    :signature (-> (bundle :user-id Int | ρ)
                   (bundle :user Record :status Keyword | ρ))
    :invariants ("returns :status :not-found when user-id has no record")
    :side-effects (database-read)
    :row-var ρ
    :description "Observed behavior of UserService.get_user(). Fields beyond
                  :user-id on input and :user/:status on output are unknown —
                  carried as ρ.")
  :provenance (provenance
    :source-file "src/services/user_service.py"
    :commit "a1b2c3d"
    :extractor "claude/brownfield-extract-session-42"
    :extracted-at "2026-08-31T14:30:00Z"
    :confidence 0.85)
  :verification human-review
  :meta
    :name "UserService.get_user"
    :blocking nil)
```

**Project-level contract** — contains module contracts, has its own ordering DAG.

```lisp
(contract web-application
  :level    project
  :type     behavioral
  :maturity provisional
  :interface (interface
    :signature (-> (bundle :request HTTPRequest | ρ)
                   (bundle :response HTTPResponse | ρ))
    :invariants ("all requests receive a response within timeout"
                 "authentication failures return 401, not 500")
    :side-effects (network-io database-io filesystem-io))

  :hierarchy (contains
    (contract auth-module ...)
    (contract routing-module ...)
    (contract data-module ...)
    (contract rendering-module ...))

  :ordering (sequence
    auth-module
    routing-module
    (par data-module rendering-module))

  :references (refs
    (bind (from auth-module :user-context) (to routing-module :user-context))
    (bind (from auth-module :user-context) (to data-module :user-context))
    (bind (from routing-module :handler) (to data-module :query))
    (bind (from data-module :result) (to rendering-module :data))
    (bind (from rendering-module :html) (to web-application :response)))

  :meta
    :name "Web Application"
    :parties (parties :provider web-team :consumers (api-consumers end-users)))
```

### 2.3 The ordering sublanguage

Ordering describes the internal DAG of sub-contract execution within a parent
contract. It is a partial order expressed as a composition of three combinators:

| Form | Meaning |
|---|---|
| `(seq A B C)` | A then B then C. Non-commutative — order is structural. |
| `(par A B C)` | A, B, C execute in parallel. Commutative within the group. |
| `(gate COND A B)` | A and B execute only if COND holds. |
| bare symbol | A single sub-contract reference. |

These nest freely:

```lisp
(sequence
  init
  (par
    (seq parse validate)
    (seq load-config check-env))
  (gate (:feature-flag :caching)
    setup-cache)
  execute
  cleanup)
```

This reads: run init, then parse→validate and load-config→check-env in parallel,
then conditionally setup-cache, then execute, then cleanup.

**Relationship to the existing DAG.** The ordering within a contract is the same
structure as taskdagger's task DAG, at a different granularity. A project-level
contract's ordering *is* the top-level DAG. A module-level contract's ordering is
the sub-DAG within that module's chunk. The recursion is the point — the DAG
recurs at every abstraction level because ordering recurs at every abstraction
level.

### 2.4 The reference/binding sublanguage

References describe how state transfers between composed sub-contracts. Each
binding names an output port of one sub-contract and an input port of another.

```lisp
(refs
  (bind (from open :handle) (to write :handle))
  (bind (from open :handle) (to close :handle))
  (bind (from write :bytes-written) (to report :bytes-written)))
```

**Port names are bundle field names.** A port `:handle` on contract `open` means
the `:handle` field in `open`'s output bundle. A port `:handle` on contract
`write` means the `:handle` field in `write`'s input bundle. The binding says:
the value that `open` produces as `:handle` is the value that `write` receives as
`:handle`.

**Unbound ports pass through via row polymorphism.** Fields not named in any
binding are carried by the row variable ρ. A consumer that doesn't bind a
specific field simply doesn't touch it — the field persists in the bundle
unchanged.

**Bindings are directed.** `(from A :x)` to `(to B :y)` means A's output field
`:x` becomes B's input field `:y`. If the field names differ, the binding is a
rename. If they're the same, the binding is a pass-through of a specific named
field (as opposed to the implicit pass-through of unnamed fields via ρ).

**Fan-out and fan-in.** One output port may bind to multiple consumers (fan-out).
Multiple output ports may bind to one input port only if a merge strategy is
declared — this is a design error otherwise, since two values arriving at the
same input is ambiguous.

### 2.5 Row polymorphism

The row variable ρ in a contract's signature explicitly represents unknown fields.

```
(-> (bundle :x Int | ρ) (bundle :x Int | ρ))
```

This says: the function requires a bundle with at least an `:x` field of type
`Int`, and produces a bundle with at least an `:x` field of type `Int`. All other
fields — whatever they are — pass through unchanged.

**For brownfield extraction**, ρ is the formal answer to "how much extraction is
enough." You extract types for the fields your new work touches. Everything else
is ρ. Extraction is complete when every field the new work references has a type.

**For composition**, row variables unify. If contract A produces `{:x Int | ρ}`
and contract B consumes `{:x Int :y String | σ}`, the composition requires that
ρ contain at least `:y String` — the row variable narrows as information flows
through the chain.

**For verification**, a frozen contract with a row variable is a weaker guarantee
than one without. The invariants hold over the named fields; the row variable
fields are unconstrained. This is correct and intentional for brownfield — you
verify what you know, and ρ marks what you don't.

---

## 3. Maturity lifecycle with `observed`

### 3.1 Extended lifecycle

```
                 ┌─── fixtures pass ──→ frozen
                 │
observed ──→ provisional ──→ frozen ──→ broken
  │              │    ↑         │         │
  │              │    └─────────┘         │
  │              └── check fails ─→ broken ┘
  │                                    │
  └── human ratifies ──→ frozen        │
                                       │
                     renegotiated ←─────┘
                         │
                         ↓
                     provisional
```

### 3.2 Transition table

| From | Condition | To |
|---|---|---|
| `observed` | Fixtures pass against real implementation | `frozen` |
| `observed` | Human ratifies intent | `frozen` |
| `observed` | Human promotes to provisional for rework | `provisional` |
| `observed` | Extraction found to be wrong | *(discard and re-extract)* |
| `provisional` | Fixtures pass + stub generated + parties agree | `frozen` |
| `provisional` | Consistency check fails or spec error | `broken` |
| `frozen` | Integration verification reveals gap | `broken` |
| `broken` | Renegotiated | `provisional` |

### 3.3 Observed contract rules

An observed contract:
- **Must carry provenance** (§2.1 PROVENANCE). A contract without provenance is a
  claim about code with no way to recheck it.
- **Cannot gate parallel execution.** Observed contracts are descriptive, not
  prescriptive. They inform the DAG but do not freeze boundaries. A consuming
  task may start work against an observed contract, but that work inherits the
  observed contract's uncertainty — if the observation was wrong, the consumer's
  implementation may be wrong.
- **Carries a confidence score.** The extractor's self-assessment of how complete
  and accurate the observation is. This is informational, not a gate — a 0.95
  observed contract is still observed.
- **Freezing an observed contract without ratification or fixtures freezes bugs.**
  The promotion paths exist to prevent this. Direct observed→frozen transitions
  require at least one of: passing fixtures, human ratification. Never both
  absent.

### 3.4 Provenance schema

```lisp
(provenance
  :source-file "path/to/file.py"         ;; repo-relative path
  :commit "a1b2c3d4e5f6"                 ;; commit hash at extraction time
  :extractor "agent-session-id"          ;; who/what performed the extraction
  :extracted-at "2026-08-31T14:30:00Z"   ;; when
  :confidence 0.85)                      ;; 0.0–1.0
```

All fields required when maturity is `observed`. The commit + source-file pair
is the recheck handle — re-extract from the same file at the same commit and
compare. If the file has changed (different commit), the observation may be stale.

---

## 4. Mapping to JSON

### 4.1 Bijection rules

The mapping is mechanical and lossless in both directions.

| S-expression | JSON |
|---|---|
| `(contract id ...)` | `{ "id": "id", ... }` |
| `:field value` | `"field": value` |
| `(contains ...)` | `"sub_contracts": [...]` |
| `(sequence ...)` | `"ordering": { "type": "seq", "steps": [...] }` |
| `(par ...)` | `{ "type": "par", "steps": [...] }` |
| `(seq ...)` | `{ "type": "seq", "steps": [...] }` |
| `(gate cond ...)` | `{ "type": "gate", "condition": cond, "steps": [...] }` |
| `(refs (bind ...))` | `"bindings": [{ "from": {...}, "to": {...} }]` |
| `(bundle :x Int \| ρ)` | `{ "fields": {"x": "Int"}, "row_var": "ρ" }` |
| symbol | string |
| keyword | string (strip leading colon) |

### 4.2 Canonical form for hashing

The contract hash must be identical regardless of whether the contract was
authored in s-expression or JSON form.

**Canonical form:** normalize to a sorted s-expression.

1. Extract the hash-bearing fields: `:interface` (signature, invariants,
   side-effects), `:fixtures` (input, expected-output, expected-error only).
2. Sort invariants and side-effects lexicographically.
3. Sort fixtures by their canonical serialization.
4. Serialize as a deterministic s-expression with sorted keyword arguments,
   consistent whitespace, and no comments.
5. SHA-256 of the UTF-8 encoding. Truncate to 16 hex chars for display.

This extends the existing hash recipe (contracts.md) to cover the new fields.
The `hash-recipe-version` increments to 2.

### 4.3 Backward compatibility

A JSON contract with no `sub_contracts`, `ordering`, `bindings`, or `row_var`
fields maps to an s-expression contract with empty `:hierarchy`, `:ordering`,
`:references`, and no `:row-var`. The existing JSON schema is a valid subset.

A contract authored in the existing JSON schema round-trips through s-expression
form and back to identical JSON, because the new fields default to empty/absent.

---

## 5. Integration with existing taskdagger components

### 5.1 Contracts and chunks

The chunk is the execution boundary; the contract is the specification boundary.
A chunk's `boundary_contracts` are the contracts whose endpoints span chunk
boundaries. A chunk's `internal_contracts` are those whose endpoints are both
within the chunk.

With the hierarchy, this relationship becomes recursive. A project-level contract
contains module-level contracts. The project's chunks correspond to its
module-level sub-contracts. Each chunk's internal ordering is the ordering within
the corresponding module contract.

### 5.2 Contracts and the DAG

The top-level ordering of a project contract *is* the task DAG. The task DAG in
`dag.json` and the project contract's `(sequence ...)` describe the same
structure. The s-expression form makes this identity explicit rather than implied.

For a project with an existing `dag.json`, the project contract's ordering is
derived from the DAG. For a new project authored in s-expression form, the
ordering *is* the DAG — no separate `dag.json` is needed.

### 5.3 Contracts and the state machine

The state machine (`state.md`) tracks maturity transitions. The `observed` state
adds one new row to `contracts` in the state JSON:

```json
"contracts": {
  "contract_id": {
    "maturity": "observed|provisional|frozen|broken",
    "observed_at": "ISO 8601 | null",
    "provenance": { ... } | null,
    ...existing fields...
  }
}
```

### 5.4 Contracts and the CLI

`taskdagger-cli.py` gains:

| Command | Description |
|---|---|
| `contract-to-sexpr <id>` | Convert a JSON contract to s-expression form |
| `contract-from-sexpr <file>` | Parse an s-expression contract into JSON |
| `contract-validate <file>` | Validate an s-expression contract (symbol resolution, ordering consistency, binding completeness) |
| `contract-extract <source-file>` | Extract an observed contract from source code (brownfield) |
| `contract-promote <id> --via fixtures\|ratification` | Promote an observed contract |

### 5.5 Contracts and the wash

The wash reads contracts during Phase 0 verification. S-expression contracts are
navigable by the same machinery that reads CHL companions — symbols resolve,
references validate, ordering is explicit. This is a strict improvement over
reading JSON contracts, where references are strings and ordering is implicit.

---

## 6. Graph perspectives

The same contract structure supports multiple views. Each is a traversal of one
underlying structure, not a separate projection.

### 6.1 Flat view

Show all contracts at one level, ignoring containment. For a project, this shows
all function contracts as peers with their reference/ordering edges.

**Traversal:** collect all contracts at the target level from the full hierarchy.
Show only the `:references` bindings between them, and the `:ordering` edges
implied by the parent contracts' orderings.

### 6.2 Nested view

Show the containment hierarchy — which contracts contain which.

**Traversal:** walk the `:hierarchy` tree. Each `(contains ...)` is one level of
nesting.

### 6.3 Flow view

Show the execution order — what runs when, what depends on what.

**Traversal:** walk the `:ordering` at each level. `(seq ...)` is a chain.
`(par ...)` is a fork. `(gate ...)` is a conditional branch.

### 6.4 Data-flow view

Show how state transfers between contracts — what outputs feed what inputs.

**Traversal:** walk the `:references` bindings. Each `(bind (from ...) (to ...))`
is a directed edge carrying a named value.

---

## 7. Validation rules

A valid contract s-expression must pass:

1. **Symbol resolution.** Every contract ID referenced in `:ordering` or
   `:references` must be defined in `:hierarchy` (or be the parent contract
   itself for upward bindings). No dangling symbols.

2. **Ordering consistency.** Every sub-contract in `:hierarchy` appears exactly
   once in `:ordering` (unless ordering is empty, meaning no execution semantics
   — the contract is purely structural).

3. **Binding completeness.** Every `(from ...)` names a port that exists in the
   source contract's output signature. Every `(to ...)` names a port that exists
   in the target contract's input signature. Port names are bundle field names.

4. **Maturity constraints.** An `observed` contract must have `:provenance`. A
   `frozen` contract must have `:fixtures` (≥1 happy-path, ≥1 error-case) unless
   it was promoted via human ratification (in which case `:fixtures` may be
   empty but `:provenance` must record the ratification).

5. **Level consistency.** A contract's sub-contracts must be at a finer
   granularity level: project > module > class > method/function. A function
   contract cannot contain a module contract.

6. **Row variable scope.** A `:row-var` declared in a parent contract's interface
   is in scope for all sub-contracts. Sub-contracts may narrow ρ (add known
   fields) but never widen it (remove known fields from a parent's named set).

7. **No circular ordering.** The `(seq ...)` and `(par ...)` combinators define
   a DAG. Cycles are structural errors.

8. **Binding direction.** Every binding must be consistent with the ordering — a
   binding from A to B requires that A precedes or is parallel with B in the
   ordering. A binding from B to A when A precedes B is a backward reference and
   a structural error (it implies time travel).

These rules are mechanically checkable. `contract-validate` implements them.
`design_suite_check.py` already implements rules 1 and 7 for CHL companions;
the contract validator extends the same machinery.

---

## 8. Resolved and open questions

### Resolved

**Level taxonomy completeness.** The five levels (function, method, class, module,
project) compose to cover all cases. A "service" is a project-level contract. A
"package" is a module-level contract. Adding levels violates YAGNI and the
principle that level determines scope, not shape.

**Fixture format.** Inline for small fixtures (as shown in §2.2). External file
reference for large ones: `(fixture-file "path/to/fixture.json")`. Same
pattern as CHL companions switching between inline matrices and edge lists.

**Fan-in merge strategy.** Conflict-is-error by default — two values arriving at
the same input port with no declared merge form is a structural error. Explicit
merge required: `(merge-into TARGET-PORT :strategy union|concat|pick-latest)`.
Loud failure over silent poison.

**Gate conditions.** The `(gate COND ...)` condition references contract maturity
states and manifest keys. Evaluable at DAG construction time, not runtime — the
DAG is a plan, not a program. The deferred "executable DAG" work may revisit
this, but for now:

```lisp
(gate (:maturity cache-module frozen) setup-cache)
(gate (:manifest :feature-flags :caching) setup-cache)
(gate (:all (:maturity X frozen) (:manifest :flag Y)) Z)
```

Conditions compose with `:all` (and) and `:any` (or).

### Open

1. **Exact syntax weight.** The keyword-argument style matches CHL companions
   but may be verbose for function-level contracts (the majority). The
   representation experiment (Design 12, work item B) settles whether a terser
   shorthand is needed.
