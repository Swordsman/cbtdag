# WO-17 — Recursive black-box decomposition to axioms (design phase)

**Status:** Done — 2026-08-30
**Outcome:** Implemented across design_phase.md (sourcing conversation, recursive decomposition step 4, prior-art-as-contracts in decision bullets, step renumbering 4→8, completion criteria), manifest.md (design.sources, design.recursion_depth_limit, design.decomposition_mode), CLAUDE.md (cognitive posture section including design posture). Bundle rebuilt. — Recursive black-box decomposition to axioms (design phase)

**Priority:** P1
**Source:** Operator direction, 2026-08-30.

## Problem

Design phase currently produces a flat design suite. Contracts extracted during
DAG assembly are treated as atomic — each is a boundary specification that a
single worker implements whole.

Two things are wrong with this.

**Complexity.** For systems beyond a certain size, a contract's scope exceeds
what a single worker can implement without further decomposition. The worker
breaks it into pieces internally, but that breakdown is invisible to the
protocol: unspecified, unverified, unrecorded, unavailable to anyone else.

**Isolation.** The design phase does not consider what already exists. A contract
whose functionality is already available — as a package, a public repo, a local
project, a well-known library — gets designed from scratch anyway, because
nothing in the protocol asks "has someone already built this?" A public GitHub
repo with clear interfaces is effectively a contract: it has interfaces,
invariants, and guarantees, and it abstracts functionality so that it can be used
without understanding how it works underneath. The design phase should treat
prior art as contracts and compose with them where appropriate, rather than
re-deriving what the ecosystem already provides.

## The method

Top-down recursive decomposition. Start with the project itself as a single
black-box contract — it has interfaces (what it exposes to users), invariants
(what it guarantees), and scope (what it does and does not do). Then decompose
layer by layer, keeping each layer as simple and abstract as it can be, until
every leaf is either an axiom (simple enough to build from scratch) or a
prior-art match (something that already exists and satisfies the contract).

### The starting point

The project is the first contract. The mission statement defines its external
interface; the spec describes what is inside the box. The design conversation
that produces these documents is already the first decomposition — it opens the
project-level black box and names its components.

What this work order adds is making that decomposition explicit, recursive, and
aware of prior art. Instead of stopping at the first layer of components and
handing each to a worker as a monolith, the design phase examines each component
contract and asks two questions:

1. Does something already exist that satisfies this contract?
2. If not, is this contract simple enough for a worker to implement directly?

If the answer to both is no, the contract gets its own sub-decomposition — treat
it as a project, produce a mini design suite, extract sub-contracts, and recurse.

### Prior art as contracts

Any complete, publicly offered project repo, package, or library is effectively
a contract. It has:
- **Interfaces** — its API, CLI, configuration surface
- **Invariants** — what it guarantees (correctness, performance, compatibility)
- **Scope** — what it does and explicitly does not do
- **Abstraction** — its functionality can be used without understanding the
  implementation

When a contract at any level of the decomposition maps to existing prior art,
that prior art can satisfy the contract — the decomposition branch terminates
there instead of descending to axioms. The user approves the match; once approved,
the contract is terminal and its implementation is "use this dependency."

This applies equally to:
- **Public packages** in language-specific registries (npm, PyPI, crates.io, etc.)
- **GitHub repositories** offered for public use
- **Local projects** the user has built before
- **Local components** from other parts of the same codebase
- **Well-known patterns** with established implementations

Reusability is the complement: components being designed should themselves be
shaped for potential reuse in future projects, where doing so costs nothing or
nearly nothing in the immediate design. This is a side-goal, not a constraint —
it should not distort the design to serve a hypothetical future.

### The sourcing conversation

At the start of the design phase, before decomposition begins, the AI asks what
sources the user is open to:

- External packages from registries
- Public GitHub repositories
- The user's own local projects and prior work
- Internet search (Reddit, blogs, documentation)
- Nothing — greenfield, build everything from scratch

This is not a checklist to recite. The AI asks in whatever form fits the
conversation, and the user's answer may be nuanced ("packages are fine for
utilities, but core logic from scratch" or "check what's on GitHub but ask me
before committing to anything").

The answer becomes a project-level setting. If the user says "search
proactively," the AI does so during the design conversation — surfacing
candidates as contracts are identified, rather than waiting until the design is
complete.

**Default policy.** A default sourcing stance is specifiable in the manifest
under `design.sources` for cases where the user is unavailable to answer, has
said they do not care about certain aspects, or the design conversation is
otherwise disrupted. The default is guidance, not a cage — the AI interprets it
in the context of the project and the user's stated intent.

### How decomposition works

Given a contract whose scope exceeds the axiom threshold and which has no
prior-art match:

1. **Sub-decompose.** Treat the contract as a project. Produce a mini design
   suite — mission (what this contract delivers), spec (the internal
   architecture), contracts (the sub-interfaces). The suite can be abbreviated:
   a contract whose internals fit in a few hundred lines needs only a spec and
   sub-contracts, not scenarios and walkthroughs.

2. **Check prior art.** Before recursing, check each sub-contract against
   available prior art (per the sourcing conversation). A match, approved by the
   user, terminates that branch.

3. **Recurse.** Sub-contracts that are neither axiomatic nor satisfied by prior
   art get their own sub-decomposition.

4. **Verify.** The parent contract's specification must be satisfiable by the
   composition of its sub-contracts (whether implemented from scratch or by prior
   art). This is a structural check: does the union of sub-contract interfaces
   cover every capability the parent promises?

### Two modes of operation

**Inline.** The main design thread handles each contract's sub-decomposition
sequentially. Simpler, lower coordination cost, works well when the contract
count is manageable.

**Delegated.** Sub-agents each receive one contract and produce its
sub-decomposition independently. The main thread supplies guidance and verifies
consistency. Higher throughput on large contract sets, but requires the main
thread to check that sub-agent decompositions are consistent with each other and
with the parent design.

The choice is a project-level decision recorded in the manifest.

### What it emits

At each level of recursion:

- A **sub-spec** for the contract: its internal architecture and mechanisms.
- **Sub-contracts** at its internal boundaries.
- An **axiom inventory**: terminal contracts simple enough to implement directly,
  with a brief statement of why each is terminal.
- A **prior-art inventory**: terminal contracts satisfied by existing
  implementations, naming the dependency and what it provides.

The recursive structure feeds directly into DAG assembly: sub-contracts become
tasks with their own chunks, axioms map to leaf tasks that workers receive, and
prior-art matches map to integration tasks (wire up the dependency rather than
build from scratch).

## Termination

A contract is terminal — needs no further decomposition — when it meets any of
these conditions:

**Axiomatic.** A competent worker can implement it from the contract
specification alone, without internally decomposing it into sub-problems. Two
operational tests:
- *Single-responsibility.* It describes one thing, not several things composed.
- *Bounded scope.* A worker can hold the entire problem in working memory and
  produce a correct implementation without planning an internal architecture.

**Satisfied by prior art.** An existing implementation — a package, a repo, a
local component — matches the contract's interfaces and invariants, and the user
has approved its use. The contract is terminal; its implementation is the
dependency.

**What stops runaway recursion.** Three mechanisms, in order of precedence:

1. **The tests above.** Most contracts reach one within one or two levels.
2. **A depth bound.** Configurable in the manifest
   (`design.recursion_depth_limit`, default 3). Hitting it is diagnostic — a
   contract that needs four levels is probably misspecified at the parent level.
3. **The operator.** Can halt recursion at any point. A contract the protocol
   wants to decompose further but the operator considers terminal is terminal.

## The AI's role

The protocol describes what the AI needs to accomplish and why, not a procedure
to follow step by step. If a procedural process would suffice for the
decomposition, a procedural process would be used instead of an AI. The AI is
present to act in the capacity of a competent human colleague — exercising
judgment about where to decompose, when to stop, what prior art fits, and how to
shape components for reuse.

**When the user is unavailable.** Two baselines:

1. Intelligently align with the underlying intent of the instructions already
   given — the mission, the spec, the sourcing preferences, the stated
   constraints. These are not a flowchart to execute; they are evidence of what
   the user cares about, and the AI's job is to serve that intent.

2. Be intelligent. Make the call a competent colleague would make in the same
   situation with the same information. Do not defer a decision the context
   already answers, and do not make a decision the context does not support.

The manifest's `design.sources` default policy and
`design.recursion_depth_limit` provide guardrails for the mechanical edge cases.
Everything else is judgment.

## Relation to existing protocol

**Execution-phase recursion (`chunks.md`).** Complementary. Design recursion
produces a deeper DAG; execution recursion runs it. A project that uses design
recursion will naturally produce chunks with sub-chunks, and the existing
machinery handles those without modification.

**Hypergranularity (`design/03`).** This is the method that produces the
hypergranular structure. Doc 03 argues for fine composition with swappable
categories; this work order specifies how that composition is arrived at.

**The black-box doctrine.** Design-phase recursion operates *within* a contract —
it opens the box to decompose it. Execution-phase black-box isolation operates
*between* contracts — workers see their own contract and nothing else. Different
phases, different uses of "black box," no conflict.

**The wash.** Each level of recursion is a design activity and is subject to the
design-phase wash gate if `wash.design` is on. For inline mode, one wash per
contract decomposition (likely abbreviated for small sub-specs). For delegated
mode, each sub-agent washes its own decomposition, and the main thread washes
the composition at the parent level.

## Acceptance

- The method is documented in `skill/references/design_phase.md`, integrated
  into the Phase 0 protocol.
- Prior art as contracts is described, with the sourcing conversation and default
  policy.
- The termination criterion (axiom test + prior-art satisfaction) is explicit and
  has a depth bound.
- Inline and delegated modes are both described.
- The emitted artifacts (sub-specs, sub-contracts, axiom inventory, prior-art
  inventory) are defined and their relationship to DAG assembly is specified.
- `design.sources` is documented in `manifest.md`.
- Integration with, not duplication of, the existing execution-phase recursion
  in `chunks.md` and the hypergranularity framework in `design/03`.
- `python3 scripts/package_skill.py --check` passes, and the bundle is rebuilt
  via the `skill-packaging` skill if a shipped doc is added or changed.

## Files

| File | Why |
|---|---|
| `skill/references/design_phase.md` | Where the method is documented. The sourcing conversation and decomposition protocol go here. |
| `skill/references/manifest.md` | Where `design.sources` and `design.recursion_depth_limit` are configured. |
| `skill/references/chunks.md` | Execution-phase recursion — complementary, must not be duplicated. |
| `design/03-transport-congruity-and-hypergranular-composition.md` | Hypergranularity — the property this method produces. |
| `skill/references/design_suite_chl.md` | CHL companions — may need a note on companion generation for sub-specs. |

