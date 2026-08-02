# Contract-Based Task DAG (taskdagger)

**Turn project descriptions into parallel-ready task graphs with frozen interface contracts.**

═══════════════════════════════════════════════════════════════

## The 30-Second Version

1. Describe your project to an AI with the orchestrator spec loaded
2. Get a contract-annotated, chunk-partitioned task DAG (JSON)
3. Run it — all chunks build in parallel against frozen contracts and auto-generated stubs

**That's it.** The AI will guide you through the details.

═══════════════════════════════════════════════════════════════

## What taskdagger Is

taskdagger is the successor to tdag. The central architectural shift:

> **Contract freezing replaces dependency completion as the build readiness gate.**

In tdag, a task is ready when its upstream tasks are done. In taskdagger, a task is ready when the contracts on its incoming edges are frozen — the upstream implementation may still be in flight. Two implementers can build toward each other simultaneously, as long as they first agree on the interface.

This turns sequential build chains into parallel build pools.

═══════════════════════════════════════════════════════════════

## Mental Model

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   ORCHESTRATOR  │────▶│    EXECUTOR     │────▶│     AGENT       │
│   (planning)    │     │  (coordination) │     │  (actual work)  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       │
        ▼                       ▼                       ▼
    dag.json              state.json              your code
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
             manifest.json          reports/*.json
             (constraints)            (learnings)
```

**Orchestrator**: You describe a project → it produces a contract-annotated task graph
**Executor**: Walks the graph, manages chunk phases, tracks state, handles failures
**Agent** (Claude Code): Does the actual implementation work, one task at a time
**Manifest**: Mode settings, concurrency limits, stub paths, drift policy
**Reports**: After-action data including contract accuracy metrics

═══════════════════════════════════════════════════════════════

## Three-Phase Execution

### Phase 1 — Plan (sequential, cheap)

The orchestrator runs once, producing the DAG:

1. Decompose the project into tasks and dependency edges
2. Compile contracts on every edge (type signature, invariants, side effects)
3. Partition tasks into chunks (default: one queue = one chunk)
4. Attach fixtures to contracts (happy-path + error-case examples)
5. Freeze boundary contracts (the interfaces between chunks)

Output: a single `dag.json` with full contract and chunk annotations.

### Phase 2 — Build (parallel)

All chunks whose boundary contracts are frozen may start simultaneously:

- Each chunk receives frozen boundary contract definitions and auto-generated stubs
- Stubs are runnable implementations of frozen contracts — implementers can test against their dependencies without waiting for real upstream code
- Internal contracts (within a chunk) may remain provisional during build
- Chunk isolation contains blast radius: internal failures are invisible to consumers until chunk verification runs

### Phase 3 — Verify (per-chunk, then whole-DAG)

- Each chunk runs a `chunk_verification` task before exposing any outputs
- Verification confirms internal composition and boundary contract satisfaction
- Integration verification composes verified chunks and runs cross-chunk checks
- A failed chunk does not invalidate consuming chunks that built against its frozen boundary stubs; only the boundary contract failure event propagates

═══════════════════════════════════════════════════════════════

## Key Concepts

### Contracts

A contract lives on a DAG edge (A → B). It specifies:
- **Type signature**: what A produces and what B receives
- **Invariants**: properties that must hold on the output
- **Side effects**: what A is allowed to do outside its return value
- **Fixtures**: executable golden examples (required before freezing)

**Maturity lifecycle**: `provisional` → `frozen` → (if renegotiated) → `broken`

A frozen contract is immutable. It can only change through explicit renegotiation, which re-triggers validation. Frozen = safe to build against in parallel.

### Fixtures

Executable examples attached to a contract. Required before a contract can be frozen. A contract must have at least one happy-path fixture and one error-case fixture.

Fixtures serve dual purpose:
- **Parallelism unlock**: a contract with fixtures can be validated and frozen
- **Verification oracle**: fixtures are re-run during chunk verification to confirm the implementation satisfies the contract

### Chunks

A chunk is a connected subgraph of the DAG assigned to one builder (agent, team, or session). Chunks:

- Have **boundary contracts**: the frozen interfaces to other chunks
- Have **internal contracts**: interfaces between member tasks, may stay provisional during build
- Run a **`chunk_verification` task** before exposing outputs
- Gate downstream consumers: a consuming chunk waits until the producing chunk is either verified (real outputs) or has published frozen boundary stubs

**Quality metric**: internal contracts / (internal + boundary contracts). Higher = more self-contained chunk.

### Stubs

Auto-generated runnable implementations of frozen contracts. Stubs let parallel implementers test against their dependencies without waiting for real upstream implementations. Generated from the contract type signature and fixtures.

### Readiness Predicates

taskdagger has two readiness predicates, selectable per task:

| Predicate | Condition | Use |
|-----------|-----------|-----|
| `parallel_ready` | all incoming contracts frozen | parallel build (default) |
| `sequential_ready` | all upstream tasks completed | integration verification, tdag compat |

A task's `readiness_mode` field selects which applies: `parallel`, `sequential`, or `hybrid` (both required).

═══════════════════════════════════════════════════════════════

## Operating Modes

taskdagger supports three operating modes, set in the resource manifest:

| Mode | What It Does | When to Use |
|------|-------------|-------------|
| `spec-only` | Contracts are advisory; agents honor by convention | AI-only workflows, no CLI required |
| `validated` | CLI validates contracts and chunks statically before execution | Light tooling, catches structure errors early |
| `enforced` | Full stub generation, fixture testing, automated chunk verification gates | Full parallel builds, maximum isolation |

Start with `spec-only` if you just want the planning artifact. Move to `enforced` when you want runtime guarantees.

═══════════════════════════════════════════════════════════════

## Quick Start

### Option A: Project Description

1. Upload `taskdagger_orchestrator_v1_0.md` to your AI conversation
2. Paste or describe your project in the same message
3. The orchestrator will ask 2–3 clarifying questions, then produce a contract-annotated DAG

### Option B: Interactive Walkthrough

1. Upload `taskdagger_orchestrator_v1_0.md` alone
2. The orchestrator will ask: "Ready — want to walk through your project step by step?"
3. Answer phase by phase; the orchestrator guides contract compilation and chunk partitioning

### Option C: Migrate from tdag

1. Upload `taskdagger_orchestrator_v1_0.md` together with your tdag DAG JSON
2. Say: "Migrate this to taskdagger"
3. The orchestrator adds contracts to all edges, derives chunks from the queue hierarchy, freezes what it can, and marks what remains provisional

taskdagger can also run unmodified tdag DAGs directly in sequential compatibility mode.

### Running the DAG (CLI)

```bash
# Query what is ready to build
python taskdagger-cli.py --dag dag.json parallel-ready
python taskdagger-cli.py --dag dag.json chunk-status

# Inspect a contract or its stub
python taskdagger-cli.py --dag dag.json contract <contract-id>
python taskdagger-cli.py --dag dag.json stub <contract-id>

# Get surgical context for one task (do not load full DAG into agent context)
python taskdagger-cli.py --dag dag.json task-contracts <task-id>
python taskdagger-cli.py --dag dag.json task-stubs <task-id>

# Record task lifecycle
python taskdagger-cli.py --dag dag.json start <task-id>
python taskdagger-cli.py --dag dag.json complete <task-id> "Summary"
```

**Critical**: do not load full DAG JSON into every agent context. Use `taskdagger-cli.py` for surgical access.

### Iterating

After receiving the DAG, you can refine it:
- "Break down `(api).(auth)` further"
- "Freeze the contract between `(store).(schema)` and `(api).(crud)`"
- "Re-chunk by subsystem instead of queue"

The orchestrator updates and re-outputs the DAG.

═══════════════════════════════════════════════════════════════

## Files in This System

| File | What It Does |
|------|--------------|
| `taskdagger_orchestrator_v1_0.md` | **Start here.** Upload this + your project description to an AI. |
| `taskdagger_executor_spec.md` | How to build/run the executor that consumes and coordinates the DAG |
| `contracts_spec.md` | Full contract schema, maturity lifecycle, fixtures, and stub generation |
| `chunks_spec.md` | Chunk partitioning, boundary contracts, verification, blast radius analysis |
| `progress_tracking_schema.md` | Three-layer state schema (tasks + contracts + chunks) |
| `resource_manifest_spec.md` | Runtime config: mode, concurrency, stub paths, drift policy |
| `claude_code_invocation_patterns.md` | Prompt construction patterns for AI agents executing tasks |
| `dependency_analysis_phase.md` | Library recommendations including contract and stub tooling |
| `after_action_report_spec.md` | Execution learnings including contract accuracy metrics |
| `taskdagger-cli.py` | Token-efficient CLI for DAG queries, contract/chunk status, mutations |

═══════════════════════════════════════════════════════════════

## Relationship to tdag

taskdagger is a structural successor, not a patch.

| | tdag | taskdagger |
|--|------|--------|
| Readiness gate | dependency completion | contract freezing |
| Parallelism unit | individual tasks (in-order) | chunks (simultaneous) |
| Interface spec | implicit (task description) | explicit (typed contracts with fixtures) |
| Failure isolation | retries at task level | blast radius bounded by chunk |
| Stub support | none | auto-generated from frozen contracts |
| tdag compat | — | sequential mode, direct migration |

The dependency graph still exists in taskdagger — it governs within-chunk sequencing and integration verification. It is no longer the primary execution gate.

═══════════════════════════════════════════════════════════════

## Common Questions

**Q: How is this different from just running tasks in parallel?**
A: Raw parallelism is unsafe without agreed interfaces. taskdagger freezes the interface first, then generates stubs so both sides can build independently. If the interface turns out wrong, you catch it at chunk verification, not after both sides are fully implemented.

**Q: How detailed should my project description be?**
A: Start with whatever you have. The AI will ask clarifying questions if it needs more. A paragraph is fine; a detailed spec works too. Say "proceed with reasonable assumptions" to skip the question loop.

**Q: What if a chunk fails?**
A: The failure stays inside the chunk. Consuming chunks that built against the frozen boundary stubs continue unaffected. The failed chunk re-runs internally. Only a boundary contract failure event propagates outward.

**Q: Can I modify the DAG after it's generated?**
A: Yes. Contracts in `provisional` state can be revised. Frozen contracts require explicit renegotiation. Tell the orchestrator what to change and it will update the DAG and re-evaluate what needs re-freezing.

**Q: Do I need all the spec files?**
A: Only `taskdagger_orchestrator_v1_0.md` is required to generate a DAG. The executor spec and CLI are for building the runtime. For pure planning use cases, `spec-only` mode works without any tooling.
