# TASKDAGGER CONTRACTS SPECIFICATION v1.0

**System:** Contract-Based Task DAG (taskdagger)
**Document:** Contract Schema, Maturity Lifecycle, and Executor Integration
**Status:** Design-phase authoritative spec

---

## 1. Overview

### 1.1 What This Document Covers

This specification defines the contract system in taskdagger: what contracts are, their complete schema,
the maturity lifecycle that gates parallel build, validation rules, executor integration, and the three
operating modes that control enforcement level.

Companion specs that this document assumes familiarity with:
- `chunks_spec.md` — chunk architecture, boundary vs. internal scope classification, chunk verification
- `progress_tracking_schema.md` — runtime state tracking for tasks, contracts, and chunks
- `taskdagger_orchestrator_v1_0.md` — how contracts are produced during the planning phase

### 1.2 The Role of Contracts in taskdagger

In tdag, a task becomes ready when its upstream dependencies are complete. This forces serial sequencing
at any point where one workstream depends on another: chunk B cannot start until chunk A is done.

In taskdagger, the readiness gate changes. A task becomes `parallel_ready` when the contracts on its
incoming edges are **frozen**. The upstream implementation may still be in flight. Both sides build to
the frozen contract simultaneously. The contract is the shared ground truth; neither side needs the
other's implementation to proceed.

This is not an optional annotation layer on top of tdag semantics. It is a structural inversion:

| System | Readiness gate |
|--------|----------------|
| tdag | Upstream task completed |
| taskdagger | Incoming edge contracts frozen |

Contracts must be first-class objects that directly control execution. If they do not gate readiness,
there is no benefit to having them — just annotation overhead with no parallel-build payoff.

### 1.3 Contracts vs. Artifacts vs. Edges

All three exist in taskdagger and serve different purposes:

- **Artifacts** describe *files and data objects* produced and consumed by tasks. They answer "what
  file?".
- **Edges** are directed dependency links between tasks. They answer "who depends on whom?".
- **Contracts** describe *shape, behavior, and invariants* at a boundary. They answer "what does A
  promise to give B, and what can B rely on?".

Every edge carries exactly one contract. A contract is not the edge itself — it is the specification
that lives on the edge and is evaluated independently of the implementation.

### 1.4 Relationship to tdag Contracts

tdag introduced contracts as optional edge annotations. The fields `verification_strategy` and
`blocking` existed; fixtures did not; contract maturity did not. Contracts had no effect on task
readiness in tdag — they were advisory.

taskdagger makes contracts mandatory, adds the `contract_maturity` lifecycle, and makes `frozen` maturity
the condition for `parallel_ready`. The schema is a strict superset of tdag's contract schema, with
the following additions:

- `contract_maturity` — the load-bearing new field
- `definition.side_effects` — required for parallelism analysis
- `fixtures` — required before a contract may be frozen
- `scope` — derived from chunk membership (internal vs. boundary)
- `stub` — optional stub generation metadata

---

## 2. Contract Schema

### 2.1 Root-Level Placement

Contracts live in a top-level `contracts` array in the DAG JSON alongside `tasks`, `chunks`, and
`edges`. They are not embedded in tasks or edges; they are referenced by ID.

```json
{
  "epic": { "...": "..." },
  "queues": [ "..." ],
  "chunks": [ "..." ],
  "tasks": [ "..." ],
  "edges": [ "..." ],
  "contracts": [
    {
      "id": "auth-token-interface",
      "name": "OAuth Token Store Interface",
      "...": "..."
    }
  ]
}
```

### 2.2 Full Field Reference

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | ✓ | Unique kebab-case identifier for the contract. Immutable once frozen. |
| `name` | string | ✓ | Human-readable name. Used in logs, validation reports, and UI. |
| `type` | enum | ✓ | `interface` \| `schema` \| `behavioral` — see Section 2.3. |
| `parties.provider` | task ID | ✓ | The task that produces the output this contract governs. |
| `parties.consumers` | task ID[] | ✓ | Tasks that consume this contract's output. One per directed edge from provider to each consumer. |
| `definition.language` | string | ✓ | Type language: `typescript`, `python`, `json-schema`, `natural`, or any other domain-appropriate choice. Language-agnostic domain notation is preferred at planning time. |
| `definition.description` | string | ✓ | What the contract guarantees, in prose. Should be sufficient for a builder to implement against without inspecting any other task. |
| `definition.signature` | string | optional | Code-level signature or schema literal in `definition.language`. Not required when `language` is `natural`. When present, must be consistent with `definition.description`. |
| `definition.invariants` | string[] | optional | Behavioral guarantees that must hold on every value crossing this edge. Examples: `"token is never empty"`, `"expires_at is always in the future at time of issue"`. |
| `definition.side_effects` | string[] | ✓ | List of side effects the provider commits to as part of satisfying this contract. Use `["none"]` explicitly when there are no side effects. Examples: `["writes to db table users"]`, `["registers route in router"]`. Required for parallelism analysis — if two contracts both write to the same resource, their providers cannot safely run in parallel. |
| `contract_maturity` | enum | ✓ | `provisional` \| `frozen` \| `broken` — see Section 3. The load-bearing new field. Controls `parallel_ready` computation for consumers. |
| `scope` | enum | derived | `internal` \| `boundary` — derived from chunk membership of provider and consumers; see Section 2.4. Not set manually; computed by the orchestrator during the chunking phase. |
| `fixtures` | array | ✓ when frozen | Array of fixture objects; see Section 2.5. At least one fixture required before a contract may transition to `frozen`. May be empty on `provisional` contracts. |
| `stub` | object | optional | `{ generated: bool, path?: string, language?: string }`. Records whether a stub has been generated from this contract for consumer use. Populated by the executor after freezing. |
| `verification_strategy` | enum | ✓ | `type_check` \| `schema_validation` \| `test_assertion` \| `human_review` — see Section 2.6. |
| `blocking` | boolean | ✓ | If true, consumers are blocked from executing until this contract is verified in the post-task verification step. Always true for boundary contracts in `enforced` mode. |

### 2.3 Contract Types

**`interface`**: Specifies a function, method, or callable signature. The provider exposes a callable
and the consumer invokes it. The signature field should contain the full signature in the declared
language. Invariants apply to the return values and any state mutations.

**`schema`**: Specifies the shape of a data record, message, or file format. The provider produces
data in this shape; the consumer reads it. The signature field should contain the schema or type
definition. Invariants apply to field values and cardinality constraints.

**`behavioral`**: Specifies a system-level behavior or guarantee that is not captured by a type
signature alone. Examples: "this endpoint is idempotent", "this worker processes at most one message
per user per minute". No signature field required. Invariants are the primary specification.

### 2.4 Scope: Internal vs. Boundary

Scope is derived, not set manually. The orchestrator computes it during the chunking phase based on
the chunk membership of the contract's provider and all consumers.

| Condition | Scope |
|---|---|
| Provider and all consumers are in the same chunk | `internal` |
| Provider and at least one consumer are in different chunks | `boundary` |

A contract is never split. If any consumer is outside the chunk, the contract is `boundary` for that
chunk, regardless of how many consumers are inside.

**Consequences of scope:**

- `internal` contracts may remain `provisional` during the chunk's build phase. They must be resolved
  before `chunk_verification` runs.
- `boundary` contracts must be `frozen` before any consuming chunk may begin building. This is the
  primary gate on parallel chunk execution.

Scope is relative to the chunk level being evaluated. The same contract may be `internal` at the
sub-chunk level and `boundary` at the parent chunk level (see `chunks_spec.md` Section 4).

The `scope` field in the runtime state (`ContractState.is_boundary_contract` in
`progress_tracking_schema.md`) mirrors this classification and is set at initialization.

### 2.5 Fixtures

Fixtures are concrete input/output examples that serve three purposes:

1. **Specification clarity**: A fixture makes ambiguous contracts precise. If the description says
   "returns a user record," the fixture shows exactly which fields.
2. **Freeze gate**: A contract cannot be frozen until it has at least one fixture. This prevents
   premature freezing of vague contracts.
3. **Verification oracle**: In `test_assertion` verification strategy, fixtures become the test cases
   run post-task to verify the implementation matches the contract.

**Fixture object schema:**

| Field | Type | Required | Description |
|---|---|---|---|
| `label` | string | ✓ | Short name for the fixture. E.g., `"happy-path-valid-user"`, `"error-missing-scope"`. |
| `input` | any | ✓ | The input value passed to the provider. Shape must be consistent with `definition.signature` if present. |
| `expected_output` | any | optional | The expected return value or produced artifact on success. Required for happy-path fixtures. |
| `expected_error` | object | optional | The expected error condition on failure. Should include at minimum an error code or type. Required for error-case fixtures. |

At least one fixture must be present before a contract may be frozen. A fixture set that covers only
happy paths is accepted for freezing but should be accompanied by a validation warning if error paths
are known to exist. The orchestrator should generate at least one happy-path and one error-case
fixture during contract compilation.

Fixtures generated automatically by the orchestrator (not verified by humans) should include a
top-level `auto_generated: true` flag to signal that they need human review before the contract is
treated as production-frozen.

### 2.6 Verification Strategy

The `verification_strategy` field specifies how the executor verifies that the provider's
implementation satisfies the contract after the provider task completes.

| Strategy | Description | Typical use |
|---|---|---|
| `type_check` | Run a language-level type checker against the provider's output artifacts. Verifies structural compatibility. | TypeScript, Python with type hints, schema-typed languages. |
| `schema_validation` | Validate provider output against a JSON Schema, Protobuf schema, or equivalent. | Data contracts, message schemas, REST response shapes. |
| `test_assertion` | Run the contract's fixtures as test assertions against the provider's actual implementation. The fixture `input` is passed; actual output is compared against `expected_output` or `expected_error`. | Interface contracts with fixture-driven test suites. |
| `human_review` | Pause execution. Present the contract, fixtures, and provider output to a human reviewer. Proceed only on explicit approval. | Behavioral contracts, contracts with subjective quality criteria, high-stakes boundary contracts. |

Verification strategy applies to the post-task verification step (Section 5.3). It does not affect
whether the contract can be frozen — freezing is a design-time decision based on fixture coverage
and sign-off.

### 2.7 Task Metadata Reference

Tasks reference contracts in `metadata.contracts`. The `provides` list contains contract IDs for
contracts where this task is the provider. The `requires` list contains contract IDs for contracts
where this task is a consumer.

```json
{
  "metadata": {
    "contracts": {
      "provides": ["auth-token-interface"],
      "requires": ["db-user-schema"]
    }
  }
}
```

These lists are validated against the `contracts` array by validation rules 5 and 6 (Section 4).

---

## 3. Contract Maturity Lifecycle

### 3.1 Maturity States

`contract_maturity` has three valid values:

| Value | Meaning |
|---|---|
| `provisional` | Contract is specified but not yet stable. Both sides may draft implementations against it, but consumers should not finalize builds based on it. Consumers with `readiness_mode: parallel` are not unblocked by a provisional contract. |
| `frozen` | Interface is locked. The contract will not change without explicit renegotiation. Consumers with `readiness_mode: parallel` are unblocked. Stubs may be generated. At least one fixture must be present. |
| `broken` | Implementation diverged from spec, or integration verification revealed a gap. Consumers that were building against this contract must be re-evaluated. Depending on whether the contract must be revised, stubs may need to be invalidated. |

### 3.2 Maturity State Machine

```
provisional ──────────────────────────────────────────────────► frozen
                (fixtures present + sign-off by both parties
                 + cross-contract consistency check passes)

provisional ──────────────────────────────────────────────────► broken
                (consistency check fails, or implementer
                 discovers spec error during build)

frozen ────────────────────────────────────────────────────────► broken
                (post-task verification fails: implementation
                 contradicts frozen spec, or chunk boundary
                 conformance test fails)

broken ────────────────────────────────────────────────────────► provisional
                (contract renegotiated: parties revise the spec,
                 re-run fixtures, re-freeze)
```

Note: there is no direct `broken → frozen` transition. A broken contract must be renegotiated
(reverted to `provisional`) before it can be re-frozen. This ensures that the revision is reviewed,
new fixtures are attached, and the cross-contract consistency check runs again before either party
builds against it.

### 3.3 What "Frozen" Means

A `frozen` contract is a commitment, not a prediction. Once frozen:

- **The spec is immutable.** Neither party may unilaterally change the signature, invariants, or
  fixture expected values.
- **Stubs may be generated.** Consumers may build against a synthetic implementation derived solely
  from the contract, without waiting for the provider's real implementation.
- **`parallel_ready` is unblocked.** Consumer tasks with `readiness_mode: parallel` whose only
  unresolved contracts are now frozen may begin execution.
- **Renegotiation requires explicit action.** Unfreezing a contract moves it to a `renegotiating`
  intermediate state (tracked in the progress state as `provisional` with a note), notifies
  both endpoint tasks, and requires a fresh fixture-pass + sign-off cycle before re-freezing.

### 3.4 Freeze Preconditions

A contract is eligible to freeze when all of the following are true:

1. `definition.signature` (if present) is complete — no "TBD" or placeholder values.
2. `definition.description` is sufficiently precise that a builder could implement against it.
3. `definition.side_effects` is declared (either a non-empty list or `["none"]`).
4. At least one fixture is present in the `fixtures` array.
5. The contract passes the cross-contract consistency check (see Section 4, rule 4).
6. Both the provider task and all consumer tasks have been reviewed — no recorded objections.

In practice, the orchestrator marks freeze candidates and surfaces them for human sign-off. In
`enforced` mode, sign-off is required before the freeze transition is accepted. In `validated` mode,
sign-off is advisory.

### 3.5 Breaking: Detection and Cascade

A frozen contract may be broken in two ways:

**Post-task verification (automatic):** After the provider task completes, the executor runs the
`verification_strategy` against the provider's actual outputs. If the outputs do not conform to the
frozen contract — wrong types, missing fields, invariants violated, fixtures failing — the executor
marks the contract `broken`.

**Chunk boundary conformance test (automatic):** During `chunk_verification`, the verification task
runs the provider chunk's real outputs against the frozen boundary contract fixtures. If the real
outputs do not pass the same fixtures the consuming chunk was building against, the contract is
marked `broken`.

**Human judgment (manual):** A human reviewer or integration test may discover a semantic gap —
the types match but the semantics are wrong. A human operator marks the contract `broken` directly
with an explanation.

**Cascade on break:**

1. The executor marks `contract_maturity: broken`.
2. All consumer tasks in `pending` or `ready` state with `readiness_mode: parallel` or `hybrid` are
   moved to `blocked`. Their `blocked_by` field is set to the broken contract ID.
3. If any consumer tasks are `in_progress`, the executor emits a `contract_broken` event. Whether
   in-progress work is halted depends on the `blocking` field: if `blocking: true`, in-progress
   consumers should be interrupted; if `blocking: false`, they may complete but will be flagged for
   re-verification.
4. If the broken contract is a boundary contract, the consuming chunks are halted. Their chunk state
   moves to `pending` and their stubs are invalidated. Downstream chunks that built against the
   now-broken stub are flagged for re-verification.
5. Notification is surfaced to the human operator.

Recovery path: the provider or both parties renegotiate the contract (revise spec, update fixtures,
re-run consistency check), the contract transitions back to `provisional`, and the freeze process
repeats. Once re-frozen, blocked consumers are re-evaluated for `parallel_ready`.

---

## 4. Validation Rules

These nine rules are run by the executor pre-execution (after DAG ingestion) and by the orchestrator
during planning. All rules must pass before execution may begin in `validated` or `enforced` mode.
In `spec-only` mode, failures are reported as warnings.

**Rule 1: Unique contract IDs**

All contract IDs in the `contracts` array must be unique within the DAG. No two contracts may share
an ID, regardless of whether they govern different edges.

*Failure:* Reject DAG ingestion. Cannot proceed — reference ambiguity is undefined behavior.

---

**Rule 2: Provider task exists**

For each contract, `parties.provider` must be a task ID that exists in the `tasks` array.

*Failure:* Mark contract invalid. Block any consumer tasks that reference this contract.

---

**Rule 3: All consumer tasks exist**

For each contract, every entry in `parties.consumers` must be a task ID that exists in the `tasks`
array.

*Failure:* Mark contract invalid. The non-existent consumer task is an unresolvable reference.

---

**Rule 4: Fixture inputs consistent with signature**

For each contract where `definition.signature` is present, the `input` field of every fixture must
be structurally compatible with the declared input type in the signature.

This is a best-effort check at planning time (signatures are often domain-language prose, not
machine-checkable types). The executor performs a stronger check at test_assertion time using actual
code. The planning-phase check verifies that field names are consistent and no fixture references
fields absent from the signature.

*Failure:* Flag the fixture as inconsistent. Block freeze transition until resolved.

---

**Rule 5: Task `provides` matches contract provider**

For each contract, the task listed as `parties.provider` must include this contract's ID in its
`metadata.contracts.provides` list. The relationship must be symmetric: if a contract says task A is
the provider, task A must declare it provides that contract.

*Failure:* Warn. The asymmetry suggests either the task metadata or the contract parties field was
edited without updating the other. Both must agree.

---

**Rule 6: Task `requires` matches contract consumers**

For each contract, every task listed in `parties.consumers` must include this contract's ID in its
`metadata.contracts.requires` list. The relationship must be symmetric.

*Failure:* Warn. Same reasoning as Rule 5.

---

**Rule 7: Frozen contracts have at least one fixture**

Any contract with `contract_maturity: frozen` must have at least one entry in its `fixtures` array.
An empty `fixtures` list on a frozen contract is a validation error.

*Failure:* Mark the contract as invalid. Demote maturity to `provisional` if in `enforced` mode.
In `validated` mode, flag and require resolution before build starts.

---

**Rule 8: Boundary contracts are frozen before consuming chunks start**

For each chunk, all contracts in `boundary_contracts` that are consumed by that chunk (i.e., contracts
whose provider is in an upstream chunk) must have `contract_maturity: frozen` before the chunk is
allowed to enter `building` state.

This rule is enforced at runtime by the executor's scheduler (chunk readiness check) and validated
statically by the orchestrator before emitting `validated` or `enforced` output.

*Failure (static):* Flag as blocking issue. In `enforced` mode, block output until resolved. In
`validated` mode, report and require acknowledgment.

*Failure (runtime):* Prevent chunk from transitioning to `building`. Log which boundary contract
is blocking and why.

---

**Rule 9: Side effects declared for all contracts**

Every contract must have a `definition.side_effects` array that is either non-empty (listing actual
side effects) or explicitly set to `["none"]`. An absent or null `side_effects` field is a validation
error.

The side effects field is required because it feeds parallelism analysis: two provider tasks that
both write to the same resource cannot safely run in parallel even if their contracts are both frozen.

*Failure:* Flag the contract. In `enforced` mode, block freeze transition until side effects are
declared.

---

### 4.1 Validation Report Format

The orchestrator emits a validation report before the JSON output in `validated` and `enforced` modes.
For each rule, the report records: pass/warn/fail, the contracts or tasks affected, and a resolution
path for any failure.

```
Rule 1 (Unique IDs): PASS — 24 contracts, all IDs unique
Rule 2 (Provider exists): PASS
Rule 3 (Consumer exists): PASS
Rule 4 (Fixture/signature consistency): WARN — contract "email-fetch-schema" fixture "empty-inbox"
         references field "messages" not in signature. Resolution: add field to signature or rename.
Rule 5 (provides symmetry): PASS
Rule 6 (requires symmetry): PASS
Rule 7 (frozen have fixtures): PASS
Rule 8 (boundary frozen before chunk start): FAIL (BLOCKING)
         Contract "api-auth-boundary" is boundary for chunk "api-layer" but maturity is provisional.
         Resolution: freeze "api-auth-boundary" or defer chunk "api-layer" start.
Rule 9 (side_effects declared): WARN — contract "classifier-result-schema" missing side_effects.
         Resolution: add side_effects field (use ["none"] if no side effects).
```

---

## 5. Executor Integration

### 5.1 Overview of Executor Responsibilities

The executor is responsible for:

1. **Pre-execution validation**: Run all 9 rules after DAG ingestion.
2. **Chunk readiness gate (Phase 2 gate)**: Evaluate `parallel_ready` for each task.
3. **Post-task verification**: Run `verification_strategy` against fixtures after each task completes.
4. **Broken contract cascade**: Propagate `blocked` status and halt downstream chunks when a contract
   breaks.
5. **Stub management**: Generate and publish stubs for frozen contracts; invalidate stubs when
   contracts break.

### 5.2 Pre-Execution Validation

On DAG ingestion, before any task is dispatched:

```
1. Run all 9 validation rules.
2. For each contract with blocking: true and a validation failure:
   → Mark all consumer tasks as blocked.
   → Record blocked_by: <contract_id>, blocked_reason: "contract_broken"
3. Report results. In enforced mode: halt if any rule 1–3, 7, or 8 failures exist.
   In validated mode: report and proceed with acknowledged failures.
   In spec-only mode: report as warnings only.
4. Initialize ContractState for all contracts:
   → maturity: provisional (or as declared in DAG)
   → is_boundary_contract: derived from chunk membership
   → fixtures_passed: false
   → stub_generated: false
```

### 5.3 The Phase 2 Gate: `parallel_ready`

`parallel_ready` is a computed predicate on each task. It becomes true when all contracts in the
task's `metadata.contracts.requires` list have `contract_maturity: frozen`.

```
parallel_ready(task T) ≡
    ∀ contract_id ∈ T.metadata.contracts.requires :
        contracts[contract_id].contract_maturity == "frozen"
```

For tasks with no required contracts (`requires` is empty), `parallel_ready` falls back to
`sequential_ready` (all dependency tasks completed). This preserves backward compatibility with tdag
DAGs that have no contracts.

The executor re-evaluates `parallel_ready` for all consumer tasks whenever a contract is frozen. If
a consumer becomes `parallel_ready` as a result, it is moved from `pending` to `ready` and admitted
to the execution queue.

Tasks respect their `readiness_mode`:
- `sequential`: advances on `sequential_ready` only
- `parallel`: advances on `parallel_ready` only
- `hybrid`: requires both `sequential_ready` and `parallel_ready`

### 5.4 Post-Task Verification

After a provider task transitions to `completed`, the executor runs the contract's
`verification_strategy` against each contract in the task's `provides` list:

**`type_check`**
Run the language-level type checker against the provider's output artifacts. The contract's
`definition.signature` is the oracle. Pass if the outputs structurally conform. Failure marks the
contract `broken`.

**`schema_validation`**
Validate the provider's output against the contract's schema (JSON Schema, Protobuf, etc.). Pass if
validation succeeds against a sample from `expected_output` fixture values. Failure marks the
contract `broken`.

**`test_assertion`**
For each fixture in the contract's `fixtures` array:
- Invoke the provider's implementation with `fixture.input`.
- Compare actual output to `fixture.expected_output` (for success cases) or `fixture.expected_error`
  (for error cases).
- All fixtures must pass. Any fixture failure marks the contract `broken`.

**`human_review`**
Pause execution. Emit a `waiting_human` event on the contract. Present the contract spec, fixtures,
and provider's actual output to a human reviewer. On approval, mark the contract verified. On
rejection, mark `broken` with the reviewer's reason.

**On verification pass**: Update `ContractState.verification_history` with a passed entry.
If the contract is `frozen`, no maturity change. If the contract is `provisional`, this is one input
toward the freeze decision but does not automatically freeze.

**On verification fail**: Transition `contract_maturity` to `broken`. Trigger cascade (Section 3.5).

### 5.5 Stub Management

When a contract transitions to `frozen`:

1. The executor generates a stub if the `stub` field is absent or `stub.generated: false`.
2. A stub is a synthetic implementation derived solely from the frozen contract:
   - For `interface` contracts: a function that accepts the contracted input type and returns the
     `expected_output` of the first happy-path fixture (or raises the `expected_error` if the input
     matches an error-case fixture).
   - For `schema` contracts: a sample document conforming to the schema, populated from the first
     happy-path fixture's `expected_output`.
   - For `behavioral` contracts: documented stubs are not generated; the stub field records that no
     code stub applies.
3. The stub is written to the path specified in `stub.path` (or a default path derived from the
   contract ID).
4. The stub is published to a stub registry accessible to all consuming chunks.
5. `ContractState.stub_generated` is set to true; `stub_path` is recorded.

When a contract transitions to `broken`:
1. The existing stub is marked invalidated in the stub registry.
2. Consuming chunks that were building against this stub are flagged.
3. The stub file is retained (not deleted) but tagged as `[INVALIDATED]` in the registry until the
   contract is re-frozen.

When a contract is re-frozen after renegotiation:
1. A new stub is generated from the updated fixtures.
2. The new stub version replaces the old one in the registry.
3. Consuming chunks that built against the old version are flagged for re-verification.

### 5.6 Broken Contract Cascade

When a contract is marked `broken`, the executor runs the following cascade:

```python
def cascade_broken_contract(state, contract_id, dag):
    contract = state["contracts"][contract_id]
    consumers = contract.get("parties", {}).get("consumers", [])

    # Block pending/ready consumers whose readiness depended on this contract
    for task_id in consumers:
        task = state["tasks"][task_id]
        if task["status"] in ("pending", "ready"):
            mode = task.get("readiness_mode", "sequential")
            if mode in ("parallel", "hybrid"):
                task["status"] = "blocked"
                task["blocked_by"] = contract_id
                task["blocked_reason"] = "contract_broken"
                log_event(state, "task_blocked", task_id=task_id,
                          details=f"Blocked by broken contract {contract_id}")

    # If boundary contract: halt consuming chunks
    if contract["is_boundary_contract"]:
        for chunk_id, chunk in state["chunks"].items():
            if contract_id in chunk["boundary_contract_ids"]:
                if chunk["status"] in ("pending", "building"):
                    chunk["status"] = "pending"  # reset to pending
                    invalidate_stubs_for_chunk(state, chunk_id, contract_id)
                    log_event(state, "chunk_halted", chunk_id=chunk_id,
                              details=f"Boundary contract {contract_id} broken; chunk reset to pending")

    # Notify operator
    emit_notification(f"CONTRACT BROKEN: {contract_id}. "
                      f"Provider: {contract.get('parties', {}).get('provider')}. "
                      f"Consumers blocked: {consumers}. "
                      f"Human intervention required.")
```

The cascade does not automatically propagate further than the direct consumers. If a consumer chunk
is halted, its downstream chunks are not immediately affected (they were building against the
consumer chunk's own frozen boundary contracts, which may not have changed). A second cascade occurs
only if the boundary contract revision changes the consumer chunk's own exposed boundary contracts.

### 5.7 Parallelism Analysis

The executor uses `definition.side_effects` to detect unsafe parallelism:

```python
def check_parallel_safety(task_ids_to_run, dag_contracts):
    """
    Given a set of tasks about to be dispatched in parallel,
    check whether any two of their provided contracts declare
    conflicting side effects.
    """
    side_effect_map = {}  # resource → [task_id, ...]
    conflicts = []

    for task_id in task_ids_to_run:
        task_contracts = get_provided_contracts(task_id, dag_contracts)
        for contract in task_contracts:
            for effect in contract["definition"]["side_effects"]:
                if effect == "none":
                    continue
                if effect in side_effect_map:
                    conflicts.append({
                        "resource": effect,
                        "task_a": side_effect_map[effect],
                        "task_b": task_id
                    })
                else:
                    side_effect_map[effect] = task_id

    return conflicts
```

If conflicts are found, the executor serializes the conflicting tasks (runs them sequentially) and
logs a warning. In `enforced` mode, this analysis runs before every parallel dispatch batch.

---

## 6. Operating Modes

taskdagger supports three operating modes. The mode is set in `epic.mode` and may be overridden at
invocation time by the executor.

### 6.1 `spec-only`

Contracts are advisory. The contract schema is fully populated in the DAG JSON, but no enforcement
occurs at runtime.

- Validation rules are checked and reported but do not block execution.
- `parallel_ready` predicate is computed but does not gate task dispatch — all tasks are dispatched
  in dependency order (tdag behavior).
- Stubs are not generated.
- Post-task verification is not run.
- Broken contracts do not block consumers.
- `contract_maturity` fields are present for reference but have no runtime effect.

**Use for**: Early planning, team alignment, requirements review. The DAG represents a design
target, not an enforced build protocol.

### 6.2 `validated` (default)

The full contract schema is validated statically. Execution proceeds trust-based — the executor
trusts that implementers will honor contracts, but does not mechanically verify or gate.

- All 9 validation rules are run. Failures produce a report with resolution paths.
- Blocking issues (Rule 8: unfrozen boundary contracts) are flagged and require acknowledgment
  before execution begins.
- `parallel_ready` is computed and gates task dispatch. Tasks with `readiness_mode: parallel` wait
  for contracts to be frozen.
- Stubs are generated for frozen contracts when requested by consuming chunks.
- Post-task verification is run for `human_review` strategy contracts. Other strategies are
  reported but not mechanically executed.
- If a contract is marked `broken` (by human judgment or integration failure), the cascade runs.

**Use for**: Design review gate before build starts, projects where agents are trusted to build to
spec without mechanical enforcement, mixed human/agent teams.

### 6.3 `enforced`

Full mechanical enforcement. Stub generation is automatic. Fixture tests run at every verification
point. Gates are enforced as hard blockers, not advisories.

- All 9 validation rules must pass before execution begins. Rule failures in `enforced` mode halt
  the executor until resolved.
- Boundary contracts with `provisional` maturity block DAG ingestion.
- `parallel_ready` gates task dispatch (same as `validated`).
- Stubs are automatically generated for every frozen contract and published to the stub registry.
- Post-task verification runs for all contracts using their declared `verification_strategy`.
  Verification failure triggers the broken-contract cascade.
- `chunk_verification` tasks are auto-generated (if not already declared) and auto-scheduled.
  Chunks cannot expose outputs without passing chunk verification.
- The side_effects parallelism analysis runs before every parallel batch.
- Any contract with `blocking: true` that fails post-task verification halts all downstream tasks,
  not just direct consumers.
- Stub invalidation is automatic on contract break; consuming chunks are halted.

**Use for**: Production build handoff, CI gates, autonomous agent build pipelines where human
oversight between steps is not feasible.

---

## 7. Worked Examples

### 7.1 Happy Path: Frozen Boundary Contract

**Scenario**: The `auth` chunk exposes an `auth-token-interface` contract consumed by the `api`
chunk. Both chunks are building in parallel; `api` is building against the frozen stub.

```json
{
  "id": "auth-token-interface",
  "name": "OAuth Token Store Interface",
  "type": "interface",
  "parties": {
    "provider": "(auth).(token).(generate)",
    "consumers": [
      "(api).(middleware).(auth-guard)",
      "(api).(middleware).(rate-limit)"
    ]
  },
  "definition": {
    "language": "typescript",
    "description": "The token store exposes getValidToken() which returns a non-expired access token for the current user, refreshing automatically if within 60 seconds of expiry. Never returns an expired token. Always returns a string or throws AuthError.",
    "signature": "interface TokenStore { getValidToken(userId: string): Promise<string>; refreshToken(userId: string): Promise<void>; }",
    "invariants": [
      "getValidToken never returns an expired token",
      "getValidToken never returns an empty string",
      "refreshToken completes before getValidToken is called again for the same userId"
    ],
    "side_effects": [
      "reads from token-store table",
      "writes to token-store table on refresh"
    ]
  },
  "contract_maturity": "frozen",
  "scope": "boundary",
  "fixtures": [
    {
      "label": "valid-active-token",
      "input": { "userId": "user-123" },
      "expected_output": "ya29.a0AfH6SMBx..."
    },
    {
      "label": "expired-token-triggers-refresh",
      "input": { "userId": "user-456" },
      "expected_output": "ya29.a0AfH6SMBz..."
    },
    {
      "label": "unknown-user-throws",
      "input": { "userId": "nonexistent" },
      "expected_error": { "code": "AUTH_USER_NOT_FOUND", "message": "No token record for userId: nonexistent" }
    }
  ],
  "stub": {
    "generated": true,
    "path": "./stubs/auth/token-store.stub.ts",
    "language": "typescript"
  },
  "verification_strategy": "test_assertion",
  "blocking": true
}
```

**Runtime trace**:

1. Orchestrator freezes `auth-token-interface` during contract compilation phase.
2. Executor initializes: `ContractState.maturity = frozen`, `is_boundary_contract = true`.
3. Executor generates stub at `./stubs/auth/token-store.stub.ts`.
4. `(api).(middleware).(auth-guard)` and `(api).(middleware).(rate-limit)` have `parallel_ready = true`.
   Both are admitted to the `api-chunk` build queue without waiting for `(auth).(token).(generate)` to
   complete.
5. `auth-chunk` and `api-chunk` both enter `building` state in parallel.
6. `(auth).(token).(generate)` completes. Executor runs `test_assertion` verification:
   - Invokes real implementation with `{ userId: "user-123" }` → returns `"ya29.a0AfH6SMBx..."` ✓
   - Invokes with `{ userId: "nonexistent" }` → throws `AUTH_USER_NOT_FOUND` ✓
   - All 3 fixtures pass. Contract remains `frozen`.
7. `auth-chunk` verifies → real outputs replace stubs in registry.
8. `api-chunk` completes → its `chunk_verification` task runs boundary conformance against real
   `auth-token-interface` outputs → passes → `api-chunk` verified.

### 7.2 Provisional Internal Contract

**Scenario**: Within the `auth` chunk, the `(auth).(oauth).(setup)` task produces an intermediate
state that `(auth).(token).(generate)` consumes. This contract is internal to the chunk and may
remain provisional during the build phase.

```json
{
  "id": "oauth-state-internal",
  "name": "OAuth Session State Handoff",
  "type": "schema",
  "parties": {
    "provider": "(auth).(oauth).(setup)",
    "consumers": [
      "(auth).(token).(generate)"
    ]
  },
  "definition": {
    "language": "natural",
    "description": "The OAuth setup task produces a session state record containing the authorization code, PKCE verifier, and redirect URI. The token generation task consumes this to exchange for access and refresh tokens.",
    "signature": null,
    "invariants": [
      "authorization_code is a single-use value; consuming it invalidates it",
      "code_verifier must match the challenge sent in the authorization request"
    ],
    "side_effects": [
      "writes OAuth session record to session-store (TTL: 10 minutes)"
    ]
  },
  "contract_maturity": "provisional",
  "scope": "internal",
  "fixtures": [],
  "stub": null,
  "verification_strategy": "human_review",
  "blocking": false
}
```

**Notes on this contract:**

- `contract_maturity: provisional` is valid here because `oauth-state-internal` is an `internal`
  contract. The `auth` chunk's internal contracts may remain provisional during the build phase.
- `fixtures` is empty — valid for a provisional contract, but this contract cannot be frozen until
  at least one fixture is added.
- `blocking: false` — consumers are not blocked if this contract fails verification; the task may
  complete and the contract issue is flagged for review. Appropriate for an internal handoff that the
  chunk team owns.
- `verification_strategy: human_review` — the chunk team will review the handoff manually before
  `chunk_verification` runs.
- Before `chunk_verification` can run, this contract must be resolved: either frozen (fixture added,
  human sign-off given) or explicitly superseded by renegotiation.

### 7.3 Broken Contract Cascade

**Scenario**: The `data-store` chunk exposes a `user-record-boundary` contract consumed by the `api`
chunk. After `(data-store).(schema).(user-model)` completes, post-task verification fails because
the implementation uses `user_id` as an integer, but the frozen contract declared it as a string.

**Initial state (frozen)**:

```json
{
  "id": "user-record-boundary",
  "name": "User Record Boundary Schema",
  "type": "schema",
  "parties": {
    "provider": "(data-store).(schema).(user-model)",
    "consumers": [
      "(api).(crud).(user-endpoints)",
      "(api).(auth).(session-guard)"
    ]
  },
  "definition": {
    "language": "json-schema",
    "description": "The canonical user record shape exposed to the API layer. user_id is a string UUID.",
    "signature": "{ user_id: string (UUID), email: string, display_name: string, created_at: timestamp, roles: string[] }",
    "invariants": [
      "user_id is a UUID v4 string, never an integer",
      "email is a valid email address",
      "roles is non-empty"
    ],
    "side_effects": ["none"]
  },
  "contract_maturity": "frozen",
  "scope": "boundary",
  "fixtures": [
    {
      "label": "valid-user-record",
      "input": { "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890" },
      "expected_output": {
        "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "email": "user@example.com",
        "display_name": "Example User",
        "created_at": "2026-05-08T09:00:00Z",
        "roles": ["user"]
      }
    },
    {
      "label": "missing-user-error",
      "input": { "user_id": "00000000-0000-0000-0000-000000000000" },
      "expected_error": { "code": "USER_NOT_FOUND", "message": "No user with ID: 00000000-0000-0000-0000-000000000000" }
    }
  ],
  "stub": {
    "generated": true,
    "path": "./stubs/data-store/user-record.stub.json",
    "language": "json-schema"
  },
  "verification_strategy": "schema_validation",
  "blocking": true
}
```

**Post-task verification failure**:

`(data-store).(schema).(user-model)` completes. Executor runs `schema_validation`:
- Actual output: `{ "user_id": 42, "email": "user@example.com", ... }` — `user_id` is integer, not
  string UUID.
- Fixture `valid-user-record` fails: `user_id` type mismatch.
- Executor marks `contract_maturity: broken`.

**Cascade**:

```
contract_broken event: user-record-boundary
  broken_reason: "user_id field is integer in implementation; contract requires UUID string"
  broken_at: 2026-05-08T11:32:00Z

task_blocked: (api).(crud).(user-endpoints)
  blocked_by: user-record-boundary
  blocked_reason: contract_broken

task_blocked: (api).(auth).(session-guard)
  blocked_by: user-record-boundary
  blocked_reason: contract_broken

chunk_halted: api-chunk
  reason: boundary contract user-record-boundary broken; chunk reset to pending
  stubs invalidated: ./stubs/data-store/user-record.stub.json marked [INVALIDATED]
```

**Resolution path**:

Two options are presented to the human operator:

*Option A — Fix implementation*: Change `(data-store).(schema).(user-model)` to produce UUID
strings. Re-run the task. Post-task verification re-runs. If it passes, the contract stays `frozen`.
`api-chunk` unblocks and resumes. Blast radius: `data-store-chunk` only.

*Option B — Revise contract*: Both parties agree to allow integer `user_id`. Contract is moved to
`provisional`, signature updated (`user_id: integer`), fixtures updated, new sign-off obtained,
re-frozen. `api-chunk` receives new stub. Consumer tasks may need rework if they were building
string-based UUID handling. Blast radius: `data-store-chunk` + `api-chunk` (rework extent depends
on how `user_id` was used).

**State after Option A resolution**:

```json
{
  "id": "user-record-boundary",
  "contract_maturity": "frozen",
  "verification_history": [
    {
      "timestamp": "2026-05-08T11:32:00Z",
      "result": "failed",
      "strategy": "schema_validation",
      "details": "user_id field is integer in implementation; contract requires UUID string"
    },
    {
      "timestamp": "2026-05-08T12:15:00Z",
      "result": "passed",
      "strategy": "schema_validation",
      "details": "Implementation corrected. All fixtures pass. Contract remains frozen."
    }
  ]
}
```

`api-chunk` unblocks. `(api).(crud).(user-endpoints)` and `(api).(auth).(session-guard)` return
to `ready`. Build resumes.

---

## 8. Maturity Transitions: Reference Summary

```
┌─────────────────────────────────────────────────────────────┐
│                   CONTRACT MATURITY STATES                  │
│                                                             │
│  provisional ──────────────────────────────► frozen         │
│     │           Preconditions:                   │          │
│     │           1. signature complete             │          │
│     │           2. description precise            │          │
│     │           3. side_effects declared          │          │
│     │           4. ≥1 fixture present             │          │
│     │           5. consistency check passes       │          │
│     │           6. both parties reviewed          │          │
│     │                                             │          │
│     │                                             ▼          │
│     └──────────────────────────────────────► broken         │
│                 Triggers:                        │          │
│                 - consistency check fails        │          │
│                 - implementer finds spec error   │          │
│                 - post-task verification fails   │          │
│                 - chunk boundary conformance     │          │
│                   test fails                     │          │
│                 - human operator judgment        │          │
│                                                  │          │
│                                                  ▼          │
│                                            provisional       │
│                              (renegotiation complete;        │
│                               restarts the freeze cycle)    │
└─────────────────────────────────────────────────────────────┘
```

**Key constraint**: There is no `broken → frozen` transition. A broken contract must be renegotiated
before it may be re-frozen. This ensures every freeze is backed by a complete fresh review cycle.

**Key constraint**: A frozen contract with zero fixtures is a validation error (Rule 7). Fixtures
are not optional on frozen contracts.

**Key constraint**: A boundary contract that is not frozen blocks consuming chunk start (Rule 8).
This cannot be waived in `enforced` mode.

---

## 9. Interaction with Chunks and the Orchestrator

### 9.1 Contract Compilation Phase (Orchestrator)

The orchestrator produces contracts during Phase 4 of decomposition (see `taskdagger_orchestrator_v1_0.md`
Section Phase 4). Key steps:

1. **Enumerate edges**: every directed task dependency edge receives exactly one contract ID.
2. **Specify contracts**: for each contract, fill all required fields including `side_effects`.
3. **Add fixtures**: at least one happy-path and one error-case per contract.
4. **Mark provisional**: all contracts start `provisional`.
5. **Cross-contract consistency check**: verify type compatibility across adjacent contracts.
6. **Identify freeze candidates**: contracts meeting all preconditions are marked for freeze.
7. **Classify scope**: after chunking, classify each contract as `internal` or `boundary`.
8. **Require boundary freezing**: any boundary contract that is not freeze-ready is a blocking issue.

### 9.2 Integration with Chunk Verification

During `chunk_verification`, the verification task runs two tests:

**Internal composition test**: verifies that all `internal_contracts` of the chunk are satisfied by
the real implementations of member tasks, not just by the contract specifications. If an internal
contract has `verification_strategy: test_assertion`, fixtures are run against the real
implementation here (not at individual task completion time).

**Boundary conformance test**: runs the fixtures of each boundary contract that the chunk exposes
against the chunk's real implementation. The frozen boundary stub served as the build target; the
real implementation must now pass the same fixtures.

If either test fails, the chunk moves to `failed`. No boundary contracts of this chunk are newly
exposed to consumers (they remain frozen from before — their spec has not changed — but the real
outputs have not been validated).

### 9.3 Scope Classification Reference

This table summarizes scope classification for the common cases:

| Provider chunk | Consumer chunk | Scope at provider chunk level |
|---|---|---|
| A | A | `internal` |
| A | B | `boundary` |
| A | A and B | `boundary` (any cross-chunk consumer makes it boundary) |
| A (sub) | A (sub) | `internal` at sub-chunk; `internal` at parent if all consumers in parent |
| A (sub) | A (other sub) | `boundary` at sub-chunk; `internal` at parent chunk |
| A (sub) | B | `boundary` at sub-chunk; `boundary` at parent chunk |

---

## 10. Field Constraints Summary

Quick reference for implementers:

| Field | Allowed values | Notes |
|---|---|---|
| `type` | `interface`, `schema`, `behavioral` | |
| `definition.language` | `typescript`, `python`, `json-schema`, `natural`, any string | Domain-language notation recommended at planning time |
| `definition.side_effects` | Non-empty string array OR `["none"]` | Must not be absent or null |
| `contract_maturity` | `provisional`, `frozen`, `broken` | See state machine, Section 3.2 |
| `scope` | `internal`, `boundary` | Derived; not set manually |
| `verification_strategy` | `type_check`, `schema_validation`, `test_assertion`, `human_review` | |
| `blocking` | `true`, `false` | Always `true` for boundary contracts in `enforced` mode |
| `fixtures` | Array; empty allowed for `provisional`; ≥1 required for `frozen` | Each fixture: `label` + `input` required; one of `expected_output` or `expected_error` required |
| `stub.generated` | `true`, `false` | |
| `stub.language` | Any string | Same options as `definition.language` |

---

## 11. Companion Documents

| Document | Purpose |
|---|---|
| `taskdagger_orchestrator_v1_0.md` | Planning: produces contracts during decomposition |
| `chunks_spec.md` | Chunk architecture: scope classification, boundary stub mechanism, chunk verification |
| `progress_tracking_schema.md` | Runtime state: `ContractState`, `ChunkState`, update operations |
| `tdag/contracts_spec.md` | Predecessor: contracts as optional tdag adjuncts (no maturity, no fixtures) |

---

*End of contracts_spec.md*
