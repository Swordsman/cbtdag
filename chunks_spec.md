# taskdagger Chunks Specification

**System:** Contract-Based Task DAG (taskdagger)
**Document:** Chunk Architecture Specification
**Status:** Design-phase authoritative spec

---

## 1. Background and Motivation

### 1.1 What taskdagger Is

taskdagger is the successor to tdag. The central architectural shift: **contract freezing** replaces dependency completion as the build readiness gate.

In tdag, a task becomes ready when its upstream tasks are done. In taskdagger, a task becomes ready when the contracts it consumes are frozen — the upstream implementation may still be in flight. This decouples interface from implementation and enables parallel speculative builds.

### 1.2 Why Chunks

Contract freezing creates parallel build opportunity, but raw parallelism across individual tasks introduces a coordination problem: if any task's implementation drifts from its frozen contract, every downstream task that built against that contract may need to re-verify or rework.

**Chunks** bound that blast radius.

A chunk is a connected subgraph of the task DAG with an explicit boundary contract surface. Downstream chunks build against the chunk's **frozen boundary stubs**, not the chunk's live implementation. Internal churning — tasks failing, contracts being revised, implementations reworking — stays inside the chunk boundary and is invisible to consumers until the chunk passes verification.

The outcome: build proceeds chunk-by-chunk in parallel. If a chunk fails, only that chunk's work is wasted. Consuming chunks were building against the frozen boundary stub and continue unaffected until the chunk either recovers (re-runs verification) or is declared failed (consuming chunks must then respond to boundary contract failure, a narrowly defined event).

### 1.3 What This Document Covers

This spec defines:
- The chunk concept and schema
- Sub-chunk recursion
- Contract scope classification (internal vs. boundary)
- The `chunk_verification` task type
- Chunk execution states and transitions
- The chunking phase in the orchestrator
- Executor integration
- Failure modes and blast radius analysis
- The quality metric
- Granularity guidance

---

## 2. Chunk Concept

### 2.1 Definition

A **chunk** is a connected subgraph of the task DAG satisfying:

1. **Bounded boundary surface.** The set of contracts that cross the chunk boundary (consumed from outside or exposed outside) is small and explicit.
2. **Internal contracts.** Contracts between member tasks that do not cross the boundary are internal — they can remain provisional during build.
3. **Verified as a unit.** A `chunk_verification` task verifies that the chunk composes correctly internally and satisfies its boundary contracts before any outputs are exposed to consuming chunks.

Chunks do not change which tasks exist or what they do. Chunks are a grouping and sequencing layer imposed on the existing DAG.

### 2.2 What Chunks Are Not

- Chunks are not modules or packages in the language sense. They are DAG subgraphs.
- Chunks are not phases. Multiple chunks can be in flight simultaneously.
- Chunks are not just organizational labels. They carry execution semantics (boundary stub exposure, verification gating).

---

## 3. Chunk Schema

### 3.1 Full Schema

```json
{
  "id": "auth-chunk",
  "name": "Authentication",
  "members": [
    "(auth).(oauth).(setup)",
    "(auth).(oauth).(state)",
    "(auth).(token).(refresh)",
    "(auth).(token).(validate)"
  ],
  "boundary_contracts": ["auth-token-interface", "auth-session-interface"],
  "internal_contracts": ["oauth-state-internal", "token-store-internal"],
  "sub_chunks": [],
  "verification_task": "(auth).chunk_verification",
  "quality_metric": 0.50
}
```

### 3.2 Field Reference

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Stable identifier for the chunk. Kebab-case. Must be unique across the DAG. |
| `name` | string | yes | Human-readable label. Used in logs, UI, orchestrator output. |
| `members` | string[] | yes | tdag-style task IDs of all tasks in this chunk. Must form a connected subgraph. All members must belong to exactly one chunk. |
| `boundary_contracts` | string[] | yes | Contract IDs that cross chunk lines — either consumed from an upstream chunk or exposed to a downstream chunk. Must be frozen before consuming chunks start build. May be empty only for root chunks with no external consumers. |
| `internal_contracts` | string[] | yes | Contract IDs whose provider and all consumers are within this chunk. May remain provisional during build. Must all be resolved before `chunk_verification` runs. |
| `sub_chunks` | Chunk[] | no | Nested chunk definitions. See Section 4 for sub-chunk recursion. Empty list if no sub-chunking. |
| `verification_task` | string | yes | Task ID of the `chunk_verification` task for this chunk. Must not be listed in `members` — it is a meta-task outside the member set. |
| `quality_metric` | float | yes | Ratio of internal contracts to total contracts: `internal / (internal + boundary)`. Range [0.0, 1.0]. Computed; warn if < 0.5. |

### 3.3 Invariants

- Every task in the DAG belongs to exactly one chunk (no task is unassigned; no task is in two chunks).
- `members` must form a connected subgraph under the dependency relation. Disconnected sets of tasks must be split into separate chunks.
- `verification_task` must not appear in `members`.
- `boundary_contracts` ∪ `internal_contracts` must equal the complete set of contracts whose provider or any consumer is a member of this chunk.
- `quality_metric` is derived: `len(internal_contracts) / (len(internal_contracts) + len(boundary_contracts))`. It is stored for fast access but must match the contract lists.

---

## 4. Sub-Chunk Recursion

### 4.1 Purpose

Chunks can contain sub-chunks. This supports hierarchical decomposition: a large chunk may itself be chunked internally, with its own internal verification gates before the parent chunk's `chunk_verification` runs.

Sub-chunking is optional. A leaf chunk has `sub_chunks: []`.

### 4.2 Semantics

Sub-chunks are strictly nested: every member task of a sub-chunk is also a member of the parent chunk. Sub-chunk boundary contracts are internal contracts from the parent chunk's perspective — they do not cross the parent's outer boundary.

The parent chunk's `chunk_verification` depends on all sub-chunks reaching `verified` state (or `verified_stub` if the sub-chunk executor supports stub-only verification). Sub-chunks run their own verification tasks internally.

### 4.3 Recursion Depth

Sub-chunking may recurse. In practice, two levels (chunk → sub-chunk) covers the common case driven by the tdag `(queue).(subsystem).(component)` hierarchy. Three or more levels are permitted but should be justified — deep nesting increases coordination overhead.

### 4.4 Schema for Sub-Chunk

Sub-chunks use the same schema as top-level chunks. The `boundary_contracts` of a sub-chunk are the contracts crossing sub-chunk lines within the parent chunk. They appear as `internal_contracts` at the parent level.

```json
{
  "id": "auth-chunk",
  "name": "Authentication",
  "members": [
    "(auth).(oauth).(setup)",
    "(auth).(oauth).(state)",
    "(auth).(token).(refresh)",
    "(auth).(token).(validate)"
  ],
  "boundary_contracts": ["auth-token-interface", "auth-session-interface"],
  "internal_contracts": [
    "oauth-state-internal",
    "token-store-internal",
    "oauth-to-token-handoff"
  ],
  "sub_chunks": [
    {
      "id": "auth-oauth-subchunk",
      "name": "OAuth Flow",
      "members": ["(auth).(oauth).(setup)", "(auth).(oauth).(state)"],
      "boundary_contracts": ["oauth-to-token-handoff"],
      "internal_contracts": ["oauth-state-internal"],
      "sub_chunks": [],
      "verification_task": "(auth).(oauth).chunk_verification",
      "quality_metric": 0.50
    },
    {
      "id": "auth-token-subchunk",
      "name": "Token Management",
      "members": ["(auth).(token).(refresh)", "(auth).(token).(validate)"],
      "boundary_contracts": ["auth-token-interface", "auth-session-interface", "oauth-to-token-handoff"],
      "internal_contracts": ["token-store-internal"],
      "sub_chunks": [],
      "verification_task": "(auth).(token).chunk_verification",
      "quality_metric": 0.25
    }
  ],
  "verification_task": "(auth).chunk_verification",
  "quality_metric": 0.60
}
```

Note: `oauth-to-token-handoff` is a boundary contract at the sub-chunk level but an internal contract at the parent chunk level. This is correct: contract scope is always relative to the chunk being evaluated.

---

## 5. Contract Scope Classification

### 5.1 Scope is Chunk-Relative

A contract's scope — `internal` or `boundary` — is not a property of the contract itself. It is derived from the chunk membership of the contract's provider and consumers.

The same contract ID may be `internal` at one chunk level and `boundary` at another (as shown in the sub-chunk example above).

### 5.2 Classification Rules

Given a chunk C with member set M:

| Condition | Classification |
|---|---|
| Provider ∈ M AND all consumers ∈ M | `internal` |
| Provider ∈ M AND at least one consumer ∉ M | `boundary` (exposed) |
| Provider ∉ M AND at least one consumer ∈ M | `boundary` (consumed) |

A contract is never split — if any consumer is outside the chunk, the contract is boundary regardless of how many consumers are inside.

### 5.3 Freezing Rules by Scope

**Internal contracts** may remain provisional during the chunk's build phase. They must be resolved (frozen or superseded) before `chunk_verification` runs.

**Boundary contracts** must be frozen before any consuming chunk begins its build phase. Freezing a boundary contract is the signal from the producing chunk that its interface is committed, even if implementation is still in progress.

Boundary contract freezing does not require chunk verification to have run. It is a deliberate, early commitment: the chunk author (or orchestrator) freezes the boundary contract as soon as the interface design is stable, enabling consuming chunks to proceed.

### 5.4 Stubs

When a boundary contract is frozen but the producing chunk is not yet verified, consuming chunks build against a **stub**: the frozen contract specification, with synthetic fixtures or mock implementations if the contract type supports them. The stub is not the real output — it is a build target derived from the contract alone.

When the producing chunk reaches `verified`, its real outputs replace the stubs for subsequent downstream operations (integration runs, end-to-end tests, deployment). Downstream chunks that have already built and verified against stubs may need re-verification if the contract type mandates it (see Section 9.2).

---

## 6. The `chunk_verification` Task Type

### 6.1 Overview

`chunk_verification` is a new first-class task type in taskdagger. Every chunk has exactly one `chunk_verification` task. It is not a member of the chunk — it is a meta-task that sits outside the member set and depends on the chunk being built.

### 6.2 Dependencies

The `chunk_verification` task depends on:
- All member tasks reaching real completion (not contract-only completion). Specifically: all members must have produced their implementation outputs, not merely frozen their contracts.
- All internal contracts being resolved (frozen or superseded).
- All sub-chunks (if any) reaching `verified` state.

It does **not** depend on consuming chunks or on the producing chunk's upstream chunks beyond what the members themselves require.

### 6.3 What Verification Runs

The `chunk_verification` task runs two tests:

**Internal composition test.** Verifies that member implementations compose correctly with each other — that the internal contracts are satisfied by the real implementations, not just by the contract specifications. This catches implementation drift on internal contracts.

**Boundary conformance test.** Runs contract fixtures against the real chunk outputs to verify that the boundary contracts are satisfied. The chunk's frozen boundary contract stubs become the test oracle: the real implementation must produce outputs that pass the same fixtures the stubs were built from.

If either test fails, the chunk moves to `failed` state. No outputs are exposed to consuming chunks.

### 6.4 Task ID Convention

The `verification_task` field holds a full tdag-style task ID. Convention:

- Top-level chunk: `(queue).chunk_verification`
- Sub-chunk: `(queue).(subsystem).chunk_verification`

The executor registers this as a task in the DAG alongside member tasks. It appears in logs and state tracking.

### 6.5 Chunk Verified State

When both tests pass, the executor transitions the chunk to `verified` and exposes real outputs to consuming chunks. Consuming chunks that were building against stubs receive a signal that real outputs are available. Whether they re-run against real outputs depends on the downstream chunk's verification policy (typically: re-run boundary conformance against real outputs at their own verification time).

---

## 7. Chunk Execution States

### 7.1 State Enumeration

| State | Description |
|---|---|
| `pending` | Chunk's input boundary contracts are not yet all frozen, or upstream chunks are not yet verified or stubbed. Chunk has not started build. |
| `building` | Chunk's input boundary contracts are frozen. Member tasks are executing. Internal contracts may be provisional. |
| `verifying` | All member implementations are complete and all internal contracts are resolved. `chunk_verification` task is running. |
| `verified` | `chunk_verification` task passed both tests. Real outputs exposed to consumers. |
| `failed` | `chunk_verification` task failed, or a member task failed in a way that prevents verification from running. |

### 7.2 State Transitions

```
pending → building      when: all input boundary contracts frozen AND
                               all upstream chunks are verified or stubbed

building → verifying    when: all member tasks complete (real implementation outputs produced)
                               AND all internal contracts resolved

verifying → verified    when: chunk_verification passes (both internal composition
                               and boundary conformance tests pass)

verifying → failed      when: chunk_verification fails either test

building → failed       when: a member task fails unrecoverably
                               (prevents verification from being attempted)

failed → building       when: chunk is restarted after failure (member tasks
                               re-queued; stubs remain in place for consumers)
```

There is no transition from `verified` back to `building` during a single build run. If a boundary contract is revised after verification (requiring re-freeze), the chunk is reset to `pending` and the consuming chunks' input stubs are invalidated.

### 7.3 Executor Readiness Conditions

**`chunk_ready`** (chunk may begin building):
- All of the chunk's `boundary_contracts` on the input side are frozen.
- All upstream chunks (those producing boundary contracts this chunk consumes) are in `verified` OR `building` state with frozen boundary contracts (stubs available).

**`chunk_verified`** (chunk's outputs exposed):
- Chunk is in `verified` state.
- `chunk_verification` task has passed both tests.

---

## 8. Chunking Phase

### 8.1 Where It Fits

The chunking phase runs in the orchestrator after the task DAG is constructed and before execution begins. It is a planning step, not an execution step.

### 8.2 Default Strategy: Semantic Hierarchy

tdag task IDs encode hierarchy: `(queue).(subsystem).(component)`.

Default chunk assignment:
- **Chunk = queue.** All tasks sharing a queue prefix form one chunk.
- **Sub-chunk = subsystem.** Within a chunk, tasks sharing a subsystem prefix form a sub-chunk.

This default is applied first. The orchestrator computes `quality_metric` for each chunk under this assignment.

### 8.3 Graph Topology Override: Min-Cut

When the semantic hierarchy produces chunks with `quality_metric < 0.5` (too many boundary contracts relative to internal contracts), the orchestrator optionally runs a min-cut heuristic.

**Min-cut weighting:** Each contract crossing a potential cut is weighted by:
- Number of crossing contracts (minimize)
- Contract complexity (prefer cuts on simpler contracts — lower type complexity, fewer fields, fewer consumers)

The min-cut produces an alternative chunking. The orchestrator presents both the hierarchy-based and topology-based chunking to the user during clarification, with quality metrics for each option.

Min-cut is a heuristic, not a guarantee. The user may reject it. Its output is an input to explicit override, not an automatic decision.

### 8.4 Explicit User Override

During orchestrator clarification, the user may:
- Reassign tasks to different chunks.
- Split a chunk into multiple chunks.
- Merge chunks.
- Accept or reject min-cut suggestions.

Overrides are recorded in the DAG specification alongside the final chunk assignments.

### 8.5 Chunking Phase Output

The chunking phase produces:
- A complete chunk assignment for every task in the DAG (no task unassigned).
- `quality_metric` per chunk.
- Warnings for any chunk with `quality_metric < 0.5`.
- The `chunk_verification` task ID for each chunk (auto-generated per convention if not supplied).
- Frozen boundary contract stubs for each chunk's output boundary contracts (stub generation may be deferred to when the chunk enters `building` state, but the contract IDs are committed at chunking time).

### 8.6 Warnings

The orchestrator emits a warning (not a hard stop) when:
- Any chunk has `quality_metric < 0.5`.
- Any chunk has fewer than 3 member tasks (verification overhead may dominate — consider merging).
- Any chunk has more than 10 member tasks (blast radius concern — consider splitting).
- The DAG has more boundary contracts than internal contracts in aggregate (systemic chunking issue — likely the hierarchy does not match the dependency structure).

---

## 9. Failure Modes and Blast Radius

### 9.1 Failure Mode 1: Chunk-Internal Failure

**What happens:** A member task fails, or internal composition test fails during verification.

**Scope:** That chunk only. The chunk moves to `failed` state.

**Impact on consumers:** None immediately. Consuming chunks were building against the frozen boundary stub. The stub is still valid (it was frozen before the failure). Consuming chunks continue building.

**Recovery:** The failed chunk's tasks are re-queued. When a new verification pass succeeds, the chunk reaches `verified` and exposes real outputs. Consuming chunks that have already verified against stubs may need re-verification (see boundary conformance policy).

**Blast radius:** Single chunk. This is the target failure mode — the reason chunks exist.

### 9.2 Failure Mode 2: Boundary Contract Drift

**What happens:** The chunk's implementation cannot satisfy its frozen boundary contract. The boundary conformance test fails.

**Scope:** The producing chunk fails verification. The frozen boundary contract may need revision.

**Impact on consumers:** If the boundary contract must be re-frozen (revised interface), consuming chunks' stubs are invalidated. They must:
1. Receive the new frozen boundary contract.
2. Re-verify their own boundary conformance (their implementations built against the old stub may need rework).

Consuming chunks' implementations may or may not need rework depending on the nature of the contract revision. The executor signals affected consuming chunks and re-evaluates their `building` state.

**Blast radius:** Producing chunk + consuming chunks (re-verification required; rework may or may not be needed).

**Detection:** Boundary contract drift is caught by the boundary conformance test in `chunk_verification`. It cannot propagate silently — consuming chunks always see the frozen stub, not the drifted implementation.

### 9.3 Failure Mode 3: Mis-Chunked DAG

**What happens:** The chunk decomposition has too many boundary contracts — tasks that heavily interact are in different chunks. This is not a runtime failure but a design failure caught at chunking time by quality metrics.

**Scope:** System-wide build efficiency degrades. Failures in one chunk propagate more widely than expected because "internal" interactions are actually crossing chunk boundaries.

**Detection:** `quality_metric < 0.5` on many chunks; high aggregate boundary contract count; repeated boundary contract drift failures.

**Recovery:** Re-chunk the DAG. Run min-cut heuristic; present to user for override. This requires restarting the chunking phase, not the full build — tasks that have already reached `verified` may be preserved depending on whether their chunk boundaries change.

**Blast radius:** Potentially system-wide. Caught early by quality metric warnings before build starts. The quality metric is the primary defense against this failure mode.

---

## 10. Quality Metric

### 10.1 Definition

```
quality_metric = len(internal_contracts) / (len(internal_contracts) + len(boundary_contracts))
```

Range: [0.0, 1.0].

- 1.0: all contracts are internal. Chunk is maximally isolated. No boundary surface.
- 0.0: all contracts cross chunk boundaries. Chunk has no internal interactions — may not be a meaningful chunk (consider whether it should be merged with adjacent chunks).
- 0.5: equal internal and boundary contracts. Borderline. Worth examining but not automatically bad.

### 10.2 Warning Threshold

Warn if `quality_metric < 0.5`. Do not automatically reject or re-chunk. The warning prompts human review and optionally triggers the min-cut heuristic.

### 10.3 Aggregate Quality

The orchestrator also computes aggregate quality across the full DAG:

```
aggregate_quality = total_internal_contracts / (total_internal_contracts + total_boundary_contracts)
```

A low aggregate quality indicates a structural mismatch between chunk boundaries and DAG dependency structure, regardless of individual chunk metrics.

### 10.4 Edge Cases

- A chunk with zero internal contracts has `quality_metric = 0.0`. This is valid (a single-task chunk that purely exposes a boundary contract) but should be scrutinized for merge opportunities.
- A root chunk with no input boundary contracts and a leaf chunk with no output boundary contracts are expected edge cases — they are not penalized by the quality metric.

---

## 11. Granularity Guidance

**Target range: 3–10 member tasks per chunk.**

| Size | Assessment |
|---|---|
| 1–2 tasks | Verification overhead dominates. Consider merging into an adjacent chunk unless isolation is critical. |
| 3–10 tasks | Typical. Good balance of isolation and verification cost. |
| 11–20 tasks | Acceptable if the task set is cohesive and the quality metric is high. Monitor blast radius. |
| 20+ tasks | High blast radius. Strong signal to split. The verification task becomes complex and brittle. |

These are guidelines, not hard limits. A highly cohesive 15-task subsystem with a clean boundary surface is better as one chunk than split into two chunks with a high boundary contract count between them.

The quality metric is the primary signal. Granularity is a secondary heuristic.

---

## 12. Executor Integration

### 12.1 Chunk-Aware Scheduling

The executor maintains chunk state alongside task state. Chunk state is not derived on demand — it is tracked explicitly and updated on task completion events.

The executor's scheduler checks `chunk_ready` before admitting any task from a chunk to the build queue. Tasks within a `building` chunk are scheduled according to their own dependency order.

### 12.2 Boundary Stub Publication

When a chunk's output boundary contracts are frozen (which may happen before the chunk starts building, during the chunking phase, or early in the build phase), the executor publishes the stubs to a stub registry accessible to consuming chunks.

Stubs are versioned by contract freeze event. If a contract is re-frozen (revised), the stub registry records both versions. Consuming chunks that built against the old version are flagged for re-verification.

### 12.3 Verification Task Scheduling

The executor schedules the `chunk_verification` task when the chunk transitions to `verifying`. This is done automatically — no manual dependency declaration is needed beyond the `verification_task` field in the chunk schema.

The `chunk_verification` task runs in the same executor context as member tasks. It may run on any available worker.

### 12.4 Output Exposure

When the `chunk_verification` task completes successfully, the executor:
1. Transitions the chunk to `verified`.
2. Updates the output registry: replaces stub references with real output references for all downstream tasks that consume this chunk's boundary contracts.
3. Signals consuming chunks whose `chunk_ready` condition may now be satisfied.

When the `chunk_verification` task fails, the executor:
1. Transitions the chunk to `failed`.
2. Does not update the output registry. Stubs remain in place.
3. Logs the failure with the specific test that failed (internal composition or boundary conformance).

### 12.5 Parallelism

Multiple chunks may be in `building` state simultaneously. The executor does not serialize chunks. The only ordering constraint is the `chunk_ready` condition: a chunk cannot begin building until its input boundary contracts are frozen and stubs are available.

Within a chunk, tasks are parallelized according to their own dependency order, same as in tdag.

---

## 13. Worked Examples

### 13.1 Two-Chunk Linear Pipeline

A simple pipeline: an `auth` chunk produces a token interface consumed by an `api` chunk.

**Chunk definitions:**

```json
[
  {
    "id": "auth-chunk",
    "name": "Authentication",
    "members": [
      "(auth).(oauth).(setup)",
      "(auth).(oauth).(callback)",
      "(auth).(token).(issue)",
      "(auth).(token).(store)"
    ],
    "boundary_contracts": ["auth-token-interface"],
    "internal_contracts": [
      "oauth-callback-state",
      "token-issue-internal",
      "token-store-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(auth).chunk_verification",
    "quality_metric": 0.75
  },
  {
    "id": "api-chunk",
    "name": "API Layer",
    "members": [
      "(api).(middleware).(auth-guard)",
      "(api).(middleware).(rate-limit)",
      "(api).(routes).(user)",
      "(api).(routes).(admin)"
    ],
    "boundary_contracts": ["auth-token-interface", "api-response-interface"],
    "internal_contracts": [
      "rate-limit-state",
      "route-handler-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(api).chunk_verification",
    "quality_metric": 0.50
  }
]
```

**Execution trace:**

1. Chunking phase: `auth-chunk` quality_metric = 0.75 (pass); `api-chunk` quality_metric = 0.50 (borderline, no warning).
2. `auth-token-interface` frozen during chunking phase (boundary contract committed).
3. `api-chunk` enters `pending`. `auth-chunk` enters `building` immediately (no input boundary contracts).
4. `api-chunk` transitions to `building` as soon as `auth-token-interface` is frozen and `auth-chunk` is in `building` with stub published.
5. Both chunks build in parallel. `api-chunk` builds against stub of `auth-token-interface`.
6. `auth-chunk` completes all members → enters `verifying` → `(auth).chunk_verification` runs → passes → `verified`. Real token implementation published.
7. `api-chunk` completes all members → enters `verifying` → `(api).chunk_verification` runs boundary conformance against real `auth-chunk` outputs → passes → `verified`.

### 13.2 Three-Chunk Fan-Out

A data ingestion chunk produces two boundary contracts consumed by independent processing chunks.

```json
[
  {
    "id": "ingest-chunk",
    "name": "Data Ingestion",
    "members": [
      "(ingest).(source).(fetch)",
      "(ingest).(source).(validate)",
      "(ingest).(transform).(normalize)",
      "(ingest).(transform).(enrich)"
    ],
    "boundary_contracts": [
      "normalized-record-interface",
      "enriched-record-interface"
    ],
    "internal_contracts": [
      "raw-fetch-internal",
      "validation-state-internal",
      "normalize-enrich-handoff"
    ],
    "sub_chunks": [],
    "verification_task": "(ingest).chunk_verification",
    "quality_metric": 0.60
  },
  {
    "id": "analytics-chunk",
    "name": "Analytics Processing",
    "members": [
      "(analytics).(aggregate).(daily)",
      "(analytics).(aggregate).(weekly)",
      "(analytics).(report).(generate)"
    ],
    "boundary_contracts": [
      "normalized-record-interface",
      "analytics-report-interface"
    ],
    "internal_contracts": [
      "daily-weekly-handoff"
    ],
    "sub_chunks": [],
    "verification_task": "(analytics).chunk_verification",
    "quality_metric": 0.33
  },
  {
    "id": "ml-chunk",
    "name": "ML Pipeline",
    "members": [
      "(ml).(features).(extract)",
      "(ml).(train).(fit)",
      "(ml).(train).(evaluate)",
      "(ml).(serve).(export)"
    ],
    "boundary_contracts": [
      "enriched-record-interface",
      "ml-model-interface"
    ],
    "internal_contracts": [
      "feature-vector-internal",
      "fit-evaluate-handoff",
      "model-export-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(ml).chunk_verification",
    "quality_metric": 0.60
  }
]
```

Note: `analytics-chunk` quality_metric = 0.33 triggers a warning. The orchestrator would suggest examining whether `daily-weekly-handoff` and `normalized-record-interface` can be restructured to move more contracts internal to analytics.

**Parallelism:** Once `ingest-chunk` freezes both boundary contracts, `analytics-chunk` and `ml-chunk` both enter `building` simultaneously. They build in parallel, each against their respective stubs. `ingest-chunk` verification runs independently of both.

### 13.3 Failure Scenario: Boundary Contract Drift

Continuing the two-chunk linear pipeline from 13.1:

1. `auth-chunk` is in `verifying`.
2. `(auth).chunk_verification` runs boundary conformance test.
3. The real token implementation produces tokens with a different expiry field name than the frozen `auth-token-interface` specifies.
4. Boundary conformance test fails. `auth-chunk` → `failed`.
5. `api-chunk` is still in `building`, working against the old frozen stub. It has not been affected yet.
6. Orchestrator alerts: boundary contract drift on `auth-token-interface`.
7. Options:
   - Fix the implementation to match the frozen contract (no downstream impact). `auth-chunk` re-runs verification.
   - Revise and re-freeze `auth-token-interface` (stub changes). `api-chunk` stubs are invalidated; `api-chunk` may need rework depending on how it used the changed field.
8. If option A: `api-chunk` continues unmodified. Blast radius = `auth-chunk` only.
9. If option B: `api-chunk` transitions to `pending`, receives new stub, re-enters `building` if no rework needed or requires task rework if the field change is material.

---

## 14. Relationship to tdag

| Concept | tdag | taskdagger |
|---|---|---|
| Build readiness gate | Upstream task complete | Upstream contract frozen |
| Parallelism unit | Individual task | Chunk |
| Failure isolation | None (any failure may cascade) | Chunk boundary (consuming chunks isolated by stubs) |
| Verification | Task-level outputs | Chunk-level composition + boundary conformance |
| Grouping | Informal (ID hierarchy only) | Formal chunk with execution semantics |
| Contract scope | Implicit | Explicit (internal / boundary classification) |

Chunks are not present in tdag. The `chunk_verification` task type, chunk states, and boundary stub mechanism are all new to taskdagger. The tdag `(queue).(subsystem).(component)` ID hierarchy is preserved and used as the default chunking heuristic, but it carries execution semantics it did not have in tdag.

---

*End of chunks_spec.md*
