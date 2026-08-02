# TASKDAGGER EXECUTOR SPECIFICATION v1.0
# Consuming and Processing Contract-Based Task DAGs

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document specifies how to build an **executor** that consumes Contract-Based Task DAG (taskdagger) JSON and coordinates three-phase execution through to completion.

taskdagger is the successor to tdag. The architectural shift is this: **contract freezing replaces dependency completion as the build readiness gate.** A task need not wait for its upstream implementations to finish — it need only wait for the interfaces on its incoming edges to be committed. This enables parallel speculative builds bounded and isolated by chunks.

**Scope boundaries:**
- **Orchestrator** (separate doc): Transforms project descriptions into taskdagger DAG JSON with contracts and chunk assignments
- **Executor** (this doc): Consumes DAG JSON and coordinates three-phase execution
- **Agent** (e.g., Claude Code): Performs the actual work on individual tasks

The executor is the middle layer. It does not plan the work and does not do the work. It manages three phases: contract compilation verification, parallel build, and integration verification.

**Relationship to tdag executor spec:**
This spec mirrors the depth and structure of `task_dag_executor_spec.md`. Everything in the tdag executor spec applies as a baseline. This document specifies the **delta**: what changes and what is added when contracts and chunks are introduced. taskdagger is a strict superset — a tdag DAG runs inside taskdagger without modification.

═══════════════════════════════════════════════════════════════

## THE CRITICAL DIFFERENCE FROM TDAG

### tdag readiness predicate

```
ready ≡ all dependencies completed
```

A task cannot start until every task it depends on has finished. This serializes work along dependency chains even when the only real dependency is an interface definition, not an implementation.

### taskdagger readiness predicates (two, not one)

```
parallel_ready   ≡ all edge contracts frozen
sequential_ready ≡ all dependencies completed  (tdag compat)
```

**parallel_ready** is the primary predicate in taskdagger's parallel build phase. A task whose incoming contracts are all frozen may begin implementation immediately — the upstream task implementing those contracts may still be in progress. The contract is the dependency, not the implementation.

**sequential_ready** is preserved for backward compatibility and for integration verification, where real outputs (not stubs) must be in hand.

A task's `readiness_mode` field selects which predicate governs it:
- `sequential` — uses `sequential_ready` only (tdag behavior)
- `parallel` — uses `parallel_ready` only (taskdagger parallel build)
- `hybrid` — requires both predicates to be true before starting

### The chunk gate (third gate)

Chunks add an additional gate between phases:

```
chunk_gate ≡ all upstream chunks verified (or frozen-stub available)
```

A consuming chunk cannot start its build phase until the producing chunk has either been verified (real outputs) or has published frozen boundary contract stubs. This is not a task-level gate — it is a chunk-level readiness condition evaluated by the chunk scheduler.

Together, the three gates orchestrate taskdagger's execution:

```
Phase 1: contract_gate    — all contracts validated and frozen
Phase 2: parallel_ready   — edge contracts frozen → task starts
         chunk_gate       — upstream chunks stubbed/verified → chunk starts
Phase 3: sequential_ready — all deps completed → integration verification runs
```

═══════════════════════════════════════════════════════════════

## TASKDAGGER-CLI: TOKEN-EFFICIENT DAG ACCESS

**CRITICAL**: Do NOT load full DAG JSON, full state JSON, or contract stubs into every agent context. Use `taskdagger-cli.py` for surgical access.

### Key Commands for Executors

```bash
# Query readiness
python taskdagger-cli.py --dag /path/to/dag.json parallel-ready
python taskdagger-cli.py --dag /path/to/dag.json sequential-ready
python taskdagger-cli.py --dag /path/to/dag.json chunk-status

# Contract inspection
python taskdagger-cli.py --dag /path/to/dag.json contract-status
python taskdagger-cli.py --dag /path/to/dag.json contract <contract-id>
python taskdagger-cli.py --dag /path/to/dag.json stub <contract-id>

# Task context (surgical — returns only what the agent needs)
python taskdagger-cli.py --dag /path/to/dag.json task <task-id>
python taskdagger-cli.py --dag /path/to/dag.json task-contracts <task-id>
python taskdagger-cli.py --dag /path/to/dag.json task-stubs <task-id>

# Chunk inspection
python taskdagger-cli.py --dag /path/to/dag.json chunk <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json chunk-members <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json chunk-boundary <chunk-id>

# Mutation: task lifecycle
python taskdagger-cli.py --dag /path/to/dag.json start <task-id>
python taskdagger-cli.py --dag /path/to/dag.json complete <task-id> "Summary"
python taskdagger-cli.py --dag /path/to/dag.json fail <task-id> "Error"

# Mutation: contract lifecycle
python taskdagger-cli.py --dag /path/to/dag.json freeze-contract <contract-id> [--stub-path PATH]
python taskdagger-cli.py --dag /path/to/dag.json break-contract <contract-id> "Reason"

# Mutation: chunk lifecycle
python taskdagger-cli.py --dag /path/to/dag.json verify-chunk <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json fail-chunk <chunk-id> "Reason"
python taskdagger-cli.py --dag /path/to/dag.json expose-outputs <chunk-id>
```

### Agent Invocation Pattern

```python
# GOOD: Surgical extraction — only what the agent needs for this task
import subprocess

def get_agent_context(dag_file: str, task_id: str) -> dict:
    def cli(*args):
        result = subprocess.run(
            ["python", "taskdagger-cli.py", "--dag", dag_file, *args],
            capture_output=True, text=True
        )
        return result.stdout

    return {
        "task": cli("task", task_id),
        "contracts_to_satisfy": cli("task-contracts", task_id),
        "stubs_for_deps": cli("task-stubs", task_id),
        "chunk_membership": cli("chunk", get_chunk_for_task(task_id))
    }

# BAD: Dumps full DAG into agent context — DO NOT DO THIS
context = f"Full DAG: {json.dumps(dag)}\nExecute: {task_id}"
```

### Environment Variable

```bash
export TASKDAGGER_FILE=/path/to/project/dag.json
python taskdagger-cli.py parallel-ready   # Just works
```

═══════════════════════════════════════════════════════════════

## PREREQUISITES

Before execution begins, the executor must have:

1. **Valid taskdagger DAG JSON** — Output from the orchestrator's chunking phase, verified for integrity
2. **Contracts section** — All contracts declared with maturity, fixtures, provider/consumer task links
3. **Chunks section** — Complete chunk assignments (every task in exactly one chunk), chunk boundary contracts declared
4. **State storage** — Persistent storage following `progress_tracking_schema.md`
5. **Agent access** — Ability to invoke the execution agent (Claude Code, API, etc.)
6. **Artifact storage** — File system or storage for task outputs and generated stubs
7. **taskdagger-cli.py** — CLI for token-efficient DAG access
8. **Operating mode** — One of `spec-only`, `validated`, `enforced` (see Operating Modes section)

═══════════════════════════════════════════════════════════════

## DAG VALIDATION (Required Before Any Execution)

The executor MUST validate the DAG before execution begins. Do not trust the orchestrator's validation.

### Structural Validation

```python
def validate_dag(dag: dict) -> list[str]:
    """Returns list of errors. Empty = valid."""
    errors = []

    task_ids = {t["id"] for t in dag["tasks"]}
    contract_ids = {c["id"] for c in dag.get("contracts", [])}
    chunk_ids = {ch["id"] for ch in dag.get("chunks", [])}

    # --- Task dependency references ---
    for task in dag["tasks"]:
        for dep_id in task.get("dependencies", []):
            if dep_id not in task_ids:
                errors.append(f"Task {task['id']}: depends on non-existent task {dep_id}")

    # --- Cycle detection ---
    if has_cycle(dag):
        errors.append("DAG contains circular dependencies")

    # --- Contract references from tasks ---
    for task in dag["tasks"]:
        for cid in task.get("contract_ids", []):
            if cid not in contract_ids:
                errors.append(f"Task {task['id']}: references unknown contract {cid}")

    # --- Contract provider/consumer consistency ---
    for contract in dag.get("contracts", []):
        cid = contract["id"]
        provider = contract.get("provider_task_id")
        if provider and provider not in task_ids:
            errors.append(f"Contract {cid}: provider task {provider} does not exist")
        for consumer in contract.get("consumer_task_ids", []):
            if consumer not in task_ids:
                errors.append(f"Contract {cid}: consumer task {consumer} does not exist")

    # --- Chunk membership completeness ---
    all_assigned = set()
    for chunk in dag.get("chunks", []):
        for member_id in chunk.get("member_task_ids", []):
            if member_id in all_assigned:
                errors.append(f"Task {member_id} assigned to more than one chunk")
            if member_id not in task_ids:
                errors.append(f"Chunk {chunk['id']}: member {member_id} does not exist")
            all_assigned.add(member_id)

    unassigned = task_ids - all_assigned
    # chunk_verification tasks are excluded from chunks by design
    verification_task_ids = {ch.get("verification_task") for ch in dag.get("chunks", [])}
    truly_unassigned = unassigned - verification_task_ids
    if truly_unassigned:
        errors.append(f"Tasks not assigned to any chunk: {sorted(truly_unassigned)}")

    # --- Chunk boundary contract classification ---
    for chunk in dag.get("chunks", []):
        member_set = set(chunk.get("member_task_ids", []))
        declared_boundary = set(chunk.get("boundary_contract_ids", []))
        declared_internal = set(chunk.get("internal_contracts", []))

        for contract in dag.get("contracts", []):
            cid = contract["id"]
            provider = contract.get("provider_task_id")
            consumers = set(contract.get("consumer_task_ids", []))

            if provider not in member_set and not consumers.intersection(member_set):
                continue  # Not relevant to this chunk

            actually_boundary = (
                (provider not in member_set and consumers.intersection(member_set)) or
                (provider in member_set and (consumers - member_set))
            )

            if actually_boundary and cid not in declared_boundary:
                errors.append(
                    f"Chunk {chunk['id']}: contract {cid} crosses boundary "
                    f"but not listed in boundary_contracts"
                )
            if not actually_boundary and cid in declared_boundary:
                errors.append(
                    f"Chunk {chunk['id']}: contract {cid} is internal "
                    f"but listed in boundary_contracts"
                )

    # --- Verification task must not be in members ---
    for chunk in dag.get("chunks", []):
        vt = chunk.get("verification_task")
        if vt and vt in set(chunk.get("member_task_ids", [])):
            errors.append(
                f"Chunk {chunk['id']}: verification_task {vt} must not be in members"
            )

    return errors
```

### Contract-Specific Validation

```python
def validate_contracts(dag: dict, mode: str) -> list[str]:
    """
    Validate contract content based on operating mode.
    mode: 'spec-only' | 'validated' | 'enforced'
    """
    errors = []

    for contract in dag.get("contracts", []):
        cid = contract["id"]

        # All modes: contract must have a type
        if "type" not in contract:
            errors.append(f"Contract {cid}: missing required field 'type'")

        # All modes: boundary contracts must have at least one fixture
        if contract.get("is_boundary_contract") and not contract.get("fixtures"):
            errors.append(
                f"Contract {cid}: boundary contracts require at least one fixture"
            )

        # validated + enforced: all frozen contracts must have fixtures_passed
        if mode in ("validated", "enforced"):
            if contract.get("maturity") == "frozen" and not contract.get("fixtures_passed"):
                errors.append(
                    f"Contract {cid}: marked frozen but fixtures_passed is false"
                )

        # enforced: all frozen contracts must have a stub_path
        if mode == "enforced":
            if contract.get("maturity") == "frozen" and not contract.get("stub_path"):
                errors.append(
                    f"Contract {cid}: enforced mode requires stub_path for frozen contracts"
                )

    return errors
```

═══════════════════════════════════════════════════════════════

## THREE-PHASE EXECUTION MODEL

```
╔═══════════════════════════════════════════════════════════════╗
║  PHASE 1: CONTRACT COMPILATION VERIFICATION                   ║
║  ─────────────────────────────────────────────────────────── ║
║  Load DAG + contracts + chunks                                ║
║  Validate all contracts (rules from contracts_spec)           ║
║  Verify all boundary contracts are frozen                     ║
║  Generate stubs for frozen contracts (enforced mode only)     ║
║  Block any task whose required contracts are not frozen       ║
╠═══════════════════════════════════════════════════════════════╣
║  PHASE 2: PARALLEL BUILD                                      ║
║  ─────────────────────────────────────────────────────────── ║
║  Chunks execute in parallel (inter-chunk parallelism)         ║
║  Within a chunk: tasks with frozen contracts also run in      ║
║    parallel (intra-chunk parallelism)                         ║
║  Readiness gate: parallel_ready (contracts frozen)            ║
║  Agents receive task spec + frozen contracts + stubs          ║
║  On completion: update contract maturity if implementation    ║
║    deviates → triggers re-verification                        ║
╠═══════════════════════════════════════════════════════════════╣
║  PHASE 3: INTEGRATION VERIFICATION                            ║
║  ─────────────────────────────────────────────────────────── ║
║  After each chunk's members complete: run chunk_verification  ║
║  chunk_verification: internal composition + boundary          ║
║    conformance test (fixtures against real outputs)           ║
║  On chunk verified: expose real outputs to consuming chunks   ║
║  On chunk failed: mark failed; downstream chunks parked at    ║
║    Phase 2 boundary; notify human                             ║
╚═══════════════════════════════════════════════════════════════╝
```

### Phase 1 Detail: Contract Compilation Verification

Phase 1 is a blocking pre-flight. The executor does not dispatch any tasks until Phase 1 completes without errors.

**Steps:**

1. Load DAG JSON, state (or initialize fresh state), resource manifest
2. Run structural DAG validation (see DAG Validation section)
3. Run contract content validation per operating mode
4. For each boundary contract in the DAG:
   - Check maturity is `frozen`
   - If not frozen: record the contract as a blocker; do not start any chunk that consumes it
5. In `enforced` mode: generate stubs for all frozen contracts without an existing stub_path
6. In `validated` mode: generate documentation stubs (non-runnable interface descriptions)
7. In `spec-only` mode: skip stub generation; log a notice
8. Report Phase 1 result: proceed or blocked

If any boundary contract is `provisional` at Phase 1 entry, the affected consuming chunks are held in `pending` state. They will be released when the boundary contract transitions to `frozen`. This is not a hard stop — other chunks whose input boundary contracts are already frozen may begin Phase 2 immediately.

**Phase 1 state diagram:**

```
                 ┌─────────────────────┐
                 │   Phase 1 Entry     │
                 └──────────┬──────────┘
                            │
              ┌─────────────▼─────────────┐
              │   Validate DAG structure  │
              └─────────────┬─────────────┘
                            │ errors?
                 ┌──────────┴───────────┐
                 ▼ yes                  ▼ no
         ┌──────────────┐    ┌──────────────────────┐
         │  ABORT: fix  │    │  Validate contracts  │
         │  DAG errors  │    └──────────┬───────────┘
         └──────────────┘               │ errors?
                              ┌─────────┴──────────┐
                              ▼ yes                 ▼ no
                    ┌──────────────────┐  ┌──────────────────────┐
                    │  BLOCK: list     │  │  Check boundary      │
                    │  contract errors │  │  contracts frozen    │
                    └──────────────────┘  └──────────┬───────────┘
                                                      │
                                          ┌───────────▼───────────┐
                                          │  Generate stubs       │
                                          │  (mode-dependent)     │
                                          └───────────┬───────────┘
                                                      │
                                          ┌───────────▼───────────┐
                                          │  PHASE 1 COMPLETE     │
                                          │  Admit chunks to      │
                                          │  Phase 2              │
                                          └───────────────────────┘
```

### Phase 2 Detail: Parallel Build

Phase 2 is the main build loop. Multiple chunks may be in `building` state simultaneously.

**Chunk admission to Phase 2:**

A chunk transitions from `pending` to `building` when the `chunk_ready` condition is satisfied:
- All of the chunk's **input** boundary contracts are `frozen`
- All upstream chunks (those providing those boundary contracts) are in `building`, `verified`, or `failed` state with frozen stubs published

A chunk in `building` state means: the chunk boundary is committed (stubs available), and member tasks may be dispatched.

**Task dispatch within a building chunk:**

Within a building chunk, a task is dispatched when `parallel_ready` is satisfied:
- All contracts on the task's incoming edges are `frozen`
- The task's `readiness_mode` is `parallel` or `hybrid`
- The task's chunk is in `building` state

Multiple tasks within a chunk may be dispatched simultaneously if they do not share conflicting side-effects and their contracts are all frozen.

**Implementation drift during Phase 2:**

When a task completes, the executor checks whether the implementation matches its outbound contracts:
- If the implementation satisfies the contract: no action needed
- If the implementation deviates from a provisional contract: the contract should be updated and re-verified before being frozen
- If the implementation contradicts an already-frozen contract: this is contract breakage (see Error Handling)

### Phase 3 Detail: Integration Verification

Phase 3 is triggered automatically when all member tasks of a chunk complete.

**Trigger condition:**

```python
chunk_state["members_completed"] >= chunk_state["members_total"]
AND all internal contracts for this chunk have maturity in ("frozen", "broken")
AND all sub-chunks (if any) are in "verified" state
```

When triggered, the chunk transitions to `verifying` and the `chunk_verification` task is dispatched.

**What chunk_verification runs:**

1. **Internal composition test**: Verifies that member implementations compose correctly with each other. The internal contracts serve as oracles — the real implementations must satisfy what the contracts specified, not just what was stubbed. This catches implementation drift on contracts that were provisional during build.

2. **Boundary conformance test**: Runs contract fixtures against the real chunk outputs. The frozen boundary contract stubs become the test oracle. The real implementation must produce outputs that pass the same fixtures the stubs were built from. This is the definitive check that the chunk has delivered what it promised.

**Outcomes:**

- Both tests pass → chunk transitions to `verified`; executor calls `expose_chunk_outputs()`; consuming chunks receive notification that real outputs are available
- Either test fails → chunk transitions to `failed`; stubs remain in place for consumers; human notification issued

**The full three-phase flow for one chunk:**

```
Phase 1                 Phase 2                Phase 3
────────                ─────────              ────────

Boundary contracts  →   Member tasks      →   chunk_verification
frozen and stubs        dispatched             task runs:
generated               in parallel            - internal composition
                        against stubs          - boundary conformance
                                               ↓
                                         [pass] → verified
                                                   → expose outputs
                                         [fail] → failed
                                                   → notify human
```

═══════════════════════════════════════════════════════════════

## EXECUTION LOOP (DETAILED)

```python
async def execution_loop(dag: dict, state: dict, manifest: dict, mode: str) -> None:
    """
    Main taskdagger execution loop.
    Runs until all chunks are verified/failed or DAG is otherwise settled.
    """
    # Phase 1: Contract compilation verification
    phase1_ok = await run_phase1(dag, state, mode)
    if not phase1_ok:
        log("Phase 1 failed: aborting. Fix validation errors and retry.")
        return

    # Phase 2+3 loop
    while not is_dag_complete(dag, state):
        # Step a: Find parallel-ready tasks across all building chunks
        parallel_ready = get_parallel_ready_tasks(state, dag)

        # Step b: Find chunks that are now chunk_ready (can transition to building)
        newly_ready_chunks = get_chunk_ready_chunks(dag, state)
        for chunk_id in newly_ready_chunks:
            transition_chunk_to_building(state, chunk_id)

        # Step c: Select tasks (parallel, resource-aware)
        selected = select_tasks(parallel_ready, dag, state, manifest)

        # Step d: Invoke agents for selected tasks
        invocation_futures = []
        for task_id in selected:
            context = build_execution_context(task_id, dag, state, mode)
            future = invoke_agent_async(task_id, context, dag, state, manifest)
            invocation_futures.append(future)

        # Step e: Wait for any task to complete (or all, depending on strategy)
        completed_tasks = await asyncio.gather(*invocation_futures, return_exceptions=True)

        for task_id, result in zip(selected, completed_tasks):
            if isinstance(result, Exception):
                handle_task_exception(task_id, result, dag, state)
            else:
                on_task_complete(task_id, result, dag, state)

        # Step f: Check if any chunks are ready for verification
        for chunk_id, chunk_state in state["chunks"].items():
            if chunk_state["status"] == "verifying":
                await run_chunk_verification(chunk_id, dag, state, mode)

        # Step g: Check DAG completion condition
        if check_stall(dag, state):
            handle_stall(dag, state)
            break

    # Step 5: Final DAG integration check
    if all_chunks_verified(state):
        run_final_integration_check(dag, state, mode)

    generate_completion_report(dag, state)
```

### Step a: Finding Parallel-Ready Tasks

```python
def get_parallel_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are parallel_ready AND whose chunk is in building state.
    These are the tasks eligible for dispatch in the current loop iteration.
    """
    ready = []
    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue

        dag_task = task_map.get(task_id)
        if dag_task is None:
            continue

        # Check chunk is in building state
        chunk_id = task_state.get("chunk_id")
        if chunk_id:
            chunk = state["chunks"].get(chunk_id)
            if not chunk or chunk["status"] not in ("building",):
                continue  # Chunk not yet admitted to Phase 2

        # Check parallel_ready predicate
        mode = task_state.get("readiness_mode", "sequential")
        par_ready = _check_parallel_ready(task_id, dag_task, state)

        if mode == "parallel" and par_ready:
            ready.append(task_id)
        elif mode == "sequential" and _check_sequential_ready(task_id, dag_task, state):
            ready.append(task_id)
        elif mode == "hybrid" and par_ready and _check_sequential_ready(task_id, dag_task, state):
            ready.append(task_id)

    return ready
```

### Step b: Finding Chunk-Ready Chunks

```python
def get_chunk_ready_chunks(dag: dict, state: dict) -> list[str]:
    """
    Return chunk IDs that can transition from pending to building.

    A chunk is chunk_ready when:
    - All of its input boundary contracts are frozen (stubs available)
    - All upstream chunks (producers of those contracts) are verified or building
    """
    ready = []

    # Build a map: contract_id → chunk_id of the chunk that produces it
    producing_chunk = {}
    for chunk in dag.get("chunks", []):
        for cid in chunk.get("boundary_contracts", []):
            # Check if this chunk produces it (provider task is in this chunk's members)
            for contract in dag.get("contracts", []):
                if contract["id"] == cid and contract.get("provider_task_id") in set(chunk["member_task_ids"]):
                    producing_chunk[cid] = chunk["id"]

    for chunk in dag.get("chunks", []):
        chunk_id = chunk["id"]
        chunk_state = state["chunks"].get(chunk_id)
        if not chunk_state or chunk_state["status"] != "pending":
            continue

        # Check all input boundary contracts
        all_frozen = True
        for cid in chunk.get("boundary_contracts", []):
            contract_state = state["contracts"].get(cid)
            if not contract_state or contract_state["maturity"] != "frozen":
                all_frozen = False
                break

            # Check that the producing chunk is at least building
            producer_chunk_id = producing_chunk.get(cid)
            if producer_chunk_id:
                producer_state = state["chunks"].get(producer_chunk_id)
                if producer_state and producer_state["status"] == "pending":
                    all_frozen = False
                    break

        if all_frozen:
            ready.append(chunk_id)

    return ready
```

### Step c: Task Selection

See Task Selection Strategies section below.

### Step d: Agent Invocation Context

See Agent Invocation Context section below.

### Step e: On Task Completion

```python
def on_task_complete(task_id: str, result: dict, dag: dict, state: dict) -> None:
    """
    Update state after a task completes.
    Check for contract drift. Update chunk member count.
    """
    output_summary = result.get("output_summary", "")
    mark_task_completed(state, task_id, dag, output_summary)

    # Check if implementation matches its outbound contracts
    contract_drift = result.get("contract_deviations", [])
    for deviation in contract_drift:
        contract_id = deviation["contract_id"]
        contract_state = state["contracts"].get(contract_id)
        if contract_state:
            if contract_state["maturity"] == "frozen":
                # Frozen contract contradicted: breakage
                mark_contract_broken(state, contract_id, deviation["reason"], dag)
            else:
                # Provisional contract updated: re-validate before freezing
                log_contract_drift(state, contract_id, deviation)

    # Update chunk member count; the schema's mark_task_completed handles chunk transition
    # to "verifying" when all members are done
```

### Step f: Chunk Verification

```python
async def run_chunk_verification(chunk_id: str, dag: dict, state: dict, mode: str) -> None:
    """
    Dispatch and await the chunk_verification task for a chunk in 'verifying' state.
    """
    chunk = next((ch for ch in dag["chunks"] if ch["id"] == chunk_id), None)
    if not chunk:
        return

    verification_task_id = chunk["verification_task"]
    context = build_verification_context(chunk_id, verification_task_id, dag, state, mode)

    result = await invoke_agent_async(verification_task_id, context, dag, state, manifest={})

    if result.get("internal_composition_passed") and result.get("boundary_conformance_passed"):
        mark_chunk_verified(state, chunk_id)
        expose_chunk_outputs(state, chunk_id)
        log(f"Chunk {chunk_id} verified. Outputs exposed to consumers.")
    else:
        state["chunks"][chunk_id]["status"] = "failed"
        state["chunks"][chunk_id]["failed_at"] = _now()
        reason = result.get("failure_reason", "Unknown verification failure")
        state["chunks"][chunk_id]["error"] = reason
        if not result.get("internal_composition_passed"):
            state["chunks"][chunk_id]["internal_composition_passed"] = False
        if not result.get("boundary_conformance_passed"):
            state["chunks"][chunk_id]["boundary_conformance_passed"] = False
        log_event(state, "chunk_failed", chunk_id=chunk_id, details=reason)
        notify_human(f"Chunk {chunk_id} failed verification: {reason}")
```

### Step g: Completion Check and Stall Detection

```python
def is_dag_complete(dag: dict, state: dict) -> bool:
    """
    DAG is complete when all chunks are in a terminal state (verified or failed)
    and no tasks are in_progress.
    """
    all_chunks_terminal = all(
        cs["status"] in ("verified", "failed")
        for cs in state["chunks"].values()
    )
    no_tasks_running = not any(
        ts["status"] == "in_progress"
        for ts in state["tasks"].values()
    )
    return all_chunks_terminal and no_tasks_running


def check_stall(dag: dict, state: dict) -> bool:
    """
    Detect execution stall: no tasks in_progress, some tasks pending,
    and no parallel_ready tasks found.
    """
    in_progress = any(ts["status"] == "in_progress" for ts in state["tasks"].values())
    pending = any(ts["status"] == "pending" for ts in state["tasks"].values())
    ready = get_parallel_ready_tasks(state, dag)
    return not in_progress and pending and not ready


def handle_stall(dag: dict, state: dict) -> None:
    """
    Execution is stalled. Log the cause and notify human.
    """
    blocked_tasks = [
        (tid, ts["blocked_by"], ts.get("blocked_reason"))
        for tid, ts in state["tasks"].items()
        if ts["status"] == "blocked"
    ]
    broken_contracts = [
        (cid, cs["broken_reason"])
        for cid, cs in state["contracts"].items()
        if cs["maturity"] == "broken"
    ]
    pending_chunks = [
        chunk_id for chunk_id, cs in state["chunks"].items()
        if cs["status"] == "pending"
    ]

    log(f"STALL DETECTED")
    log(f"  Blocked tasks: {blocked_tasks}")
    log(f"  Broken contracts: {broken_contracts}")
    log(f"  Chunks still pending: {pending_chunks}")
    notify_human(
        f"Execution stalled. {len(blocked_tasks)} tasks blocked. "
        f"{len(broken_contracts)} contracts broken. Human intervention required."
    )
```

═══════════════════════════════════════════════════════════════

## TASK STATE MACHINE

The taskdagger task state machine extends tdag's with two new transitions driven by the `parallel_ready` predicate and contract breakage.

```
                          ┌──────────┐
                          │ pending  │ ◄─────────────────────────────────────┐
                          └──────┬───┘                                       │
                                 │                                           │
             ┌───────────────────┼───────────────────┐                      │
             │                   │                   │                      │
             ▼                   ▼                   ▼                      │
     (sequential: all   (parallel: all edge   (contract broken:             │
      deps completed)    contracts frozen)     any incoming                  │
             │                   │             contract broken)             │
             │                   │                   │                      │
             ▼                   ▼                   ▼                      │
        ┌────────┐         ┌────────┐          ┌─────────┐                  │
        │ ready  │         │ ready  │          │ blocked │                  │
        └────┬───┘         └────┬───┘          └────┬────┘                  │
             │                 │                    │                       │
             │                 │      blocker       │ human                 │
             └────────┬────────┘      resolved ─────┘ override             │
                      │         or: manual skip → skipped                   │
                      ▼                                                     │
               ┌─────────────┐                                              │
               │ in_progress │                                              │
               └──────┬──────┘                                              │
                      │                                                     │
         ┌────────────┼──────────────────────┐                              │
         ▼            ▼                      ▼                              │
   ┌──────────┐  ┌──────────┐          ┌─────────┐                         │
   │completed │  │  failed  │          │ partial │ ─── retry ──────────────┘
   └──────────┘  └─────┬────┘          └─────────┘
                       │ retry?
                       ▼
                  ┌──────────┐
                  │  ready   │  (retry attempt)
                  └──────────┘

   Any state → waiting_human (human gate encountered)
   Any state → skipped (manual operator override)
```

**State definitions (full set):**

| Status | Meaning |
|--------|---------|
| `pending` | Not yet started; neither readiness predicate satisfied |
| `ready` | Eligible for execution; appropriate predicate satisfied |
| `in_progress` | Agent currently executing |
| `completed` | Successfully finished; outputs verified |
| `failed` | Exhausted retries; marked terminal |
| `blocked` | Cannot proceed: dependency failed or contract broken |
| `skipped` | Manually skipped; dependents still proceed |
| `waiting_human` | Paused; awaiting human input or approval |
| `partial` | Some artifacts produced; task not fully complete; recoverable |

═══════════════════════════════════════════════════════════════

## CHUNK STATE MACHINE

```
                     ┌──────────┐
                     │ pending  │ ◄───────────────────────────────┐
                     └─────┬────┘                                  │
                           │                                       │
                  all input boundary                               │
                  contracts frozen AND                             │
                  upstream chunks stubbed/verified                 │
                           │                                       │
                           ▼                                       │
                     ┌──────────┐                                  │
                     │ building │                                  │ chunk
                     └─────┬────┘                                  │ restarted
                           │                                       │ after
              ┌────────────┼──────────────────┐                    │ rework
              │            │                  │                    │
              ▼            ▼                  ▼                    │
    all members    member task fails   (stall: no tasks            │
    complete       unrecoverably        can make progress)         │
              │            │                  │                    │
              ▼            ▼                  ▼                    │
        ┌──────────┐  ┌──────────┐     [human intervention]       │
        │verifying │  │  failed  │──────────────────────────────── ┘
        └─────┬────┘  └──────────┘
              │
    ┌─────────┴──────────┐
    ▼                    ▼
 both tests          either test
 pass                fails
    │                    │
    ▼                    ▼
┌──────────┐         ┌──────────┐
│ verified │         │  failed  │
└──────────┘         └──────────┘
      │
      ▼
 expose_chunk_outputs()
 signal consuming chunks
```

**Chunk state definitions:**

| Status | Meaning |
|--------|---------|
| `pending` | Input boundary contracts not yet all frozen; chunk not yet admitted to Phase 2 |
| `building` | Chunk admitted; member tasks executing; internal contracts may be provisional |
| `verifying` | All members complete; `chunk_verification` task running |
| `verified` | Both tests passed; real outputs exposed to consumers |
| `failed` | Either a member task failed unrecoverably, or `chunk_verification` failed |

═══════════════════════════════════════════════════════════════

## TASK SELECTION STRATEGIES

When multiple tasks are parallel_ready, the executor must choose which to dispatch.

### Strategy 1: Sequential (Simplest)

Run one task at a time. Useful for resource-constrained environments, debugging, or spec-only mode where parallel execution is meaningless.

Selection order:
1. Critical path priority: tasks on the critical chunk (fewest subsequent chunks) first
2. FIFO within priority tier: first defined in DAG

```python
def select_tasks_sequential(ready_tasks: list[str], dag: dict, state: dict) -> list[str]:
    """Select at most one task."""
    if not ready_tasks:
        return []
    scored = [(critical_path_score(t, dag, state), t) for t in ready_tasks]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [scored[0][1]]
```

### Strategy 2: Parallel (Maximum Throughput)

Dispatch all parallel_ready tasks simultaneously. Best for the common case where agents run in separate processes or API calls.

```python
def select_tasks_parallel(ready_tasks: list[str], dag: dict, state: dict) -> list[str]:
    """Select all parallel-ready tasks."""
    return ready_tasks
```

Within the selection: tasks are parallelizable with each other if they do not write to the same output artifacts and do not share a contract where one is the provider and the other is the consumer (which would create a dynamic ordering dependency not captured in the DAG).

```python
def get_non_conflicting_tasks(ready_tasks: list[str], dag: dict) -> list[str]:
    """
    From ready tasks, return a subset where no two tasks conflict.
    Conflict: one task provides a contract the other consumes.
    """
    task_map = {t["id"]: t for t in dag["tasks"]}
    contract_providers = {}
    for contract in dag.get("contracts", []):
        contract_providers[contract["id"]] = contract.get("provider_task_id")

    selected = []
    selected_contract_providers = set()

    for task_id in ready_tasks:
        task = task_map.get(task_id, {})
        # Contracts this task consumes
        consumed = set(task.get("contract_ids", []))
        # Would any selected task be providing a contract this task consumes?
        conflict = any(
            contract_providers.get(cid) in {t for t in selected}
            for cid in consumed
        )
        if not conflict:
            selected.append(task_id)
            for cid in task.get("provides_contract_ids", []):
                selected_contract_providers.add(task_id)

    return selected
```

### Strategy 3: Resource-Aware

Respect rate limits, concurrency caps, and API constraints from the resource manifest.

```python
def select_tasks_resource_aware(
    ready_tasks: list[str], dag: dict, state: dict, manifest: dict
) -> list[str]:
    """Select tasks respecting resource constraints."""
    max_concurrent = manifest.get("execution", {}).get("max_concurrent_tasks", 4)
    currently_running = sum(
        1 for ts in state["tasks"].values() if ts["status"] == "in_progress"
    )
    slots_available = max_concurrent - currently_running

    if slots_available <= 0:
        return []

    candidates = get_non_conflicting_tasks(ready_tasks, dag)

    # Apply rate limits per resource type
    api_rate_limits = manifest.get("rate_limits", {})
    filtered = []
    for task_id in candidates:
        task = next((t for t in dag["tasks"] if t["id"] == task_id), {})
        resource_tags = task.get("metadata", {}).get("resource_tags", [])
        within_limits = all(
            check_rate_limit(tag, api_rate_limits, state)
            for tag in resource_tags
        )
        if within_limits:
            filtered.append(task_id)

    return filtered[:slots_available]
```

### Strategy 4: Chunk-First (Critical Path)

Prioritize tasks on chunks that are on the critical path. This minimizes the total wall-clock time by ensuring the slowest chain of chunks gets resources first.

```python
def select_tasks_chunk_first(
    ready_tasks: list[str], dag: dict, state: dict, manifest: dict
) -> list[str]:
    """Prioritize tasks from the critical-path chunk."""
    # Score chunks by: sum of estimated task durations from this chunk to DAG completion
    chunk_scores = compute_chunk_critical_path_scores(dag, state)

    def task_score(task_id: str) -> int:
        task_state = state["tasks"].get(task_id, {})
        chunk_id = task_state.get("chunk_id")
        return chunk_scores.get(chunk_id, 0)

    sorted_tasks = sorted(ready_tasks, key=task_score, reverse=True)
    return select_tasks_resource_aware(sorted_tasks, dag, state, manifest)
```

**Strategy selection summary:**

| Strategy | When to use |
|----------|------------|
| Sequential | Debugging, spec-only mode, resource-constrained |
| Parallel | Standard parallel build; no concurrency caps |
| Resource-aware | Production; API rate limits; cost management |
| Chunk-first | Large DAGs where critical path matters; deadline-sensitive |

═══════════════════════════════════════════════════════════════

## AGENT INVOCATION CONTEXT

What to include in the prompt sent to the agent for a task. The goal is to give the agent exactly what it needs — not more, not less.

### Building the Execution Context

```python
def build_execution_context(
    task_id: str, dag: dict, state: dict, mode: str
) -> dict:
    """
    Construct the context dict passed to the agent for task_id.
    Uses taskdagger-cli.py for surgical extraction wherever possible.
    """
    task = get_task_by_id(dag, task_id)
    task_state = state["tasks"][task_id]
    chunk_id = task_state.get("chunk_id")

    # What contracts this task must satisfy (provides)
    outbound_contracts = get_contracts_provided_by(task_id, dag, state)

    # What stubs this task may consume (requires)
    inbound_stubs = get_stubs_for_task(task_id, dag, state, mode)

    # Chunk context
    chunk_context = None
    if chunk_id:
        chunk = get_chunk_by_id(dag, chunk_id)
        chunk_context = {
            "id": chunk_id,
            "name": chunk["name"],
            "boundary_contracts": chunk.get("boundary_contracts", []),
            "member_count": len(chunk.get("member_task_ids", [])),
            "members_completed": state["chunks"][chunk_id]["members_completed"]
        }

    # Prior task outputs (sequential mode and hybrid: real outputs available)
    prior_outputs = {}
    for dep_id in task.get("dependencies", []):
        dep_state = state["tasks"].get(dep_id, {})
        if dep_state.get("status") == "completed" and dep_state.get("output_summary"):
            prior_outputs[dep_id] = dep_state["output_summary"]

    return {
        "task_id": task_id,
        "epic": dag["epic"],
        "task": {
            "name": task["name"],
            "description": task["description"],
            "acceptance_criteria": task.get("acceptance_criteria", []),
            "input_artifacts": task.get("input_artifacts", []),
            "output_artifacts": task.get("output_artifacts", []),
            "readiness_mode": task_state.get("readiness_mode", "sequential")
        },
        "contracts_to_satisfy": outbound_contracts,
        "stubs_for_dependencies": inbound_stubs,
        "chunk_membership": chunk_context,
        "prior_outputs": prior_outputs,
        "operating_mode": mode,
        "attempt_number": task_state.get("attempts", 0) + 1,
        "partial_context": build_partial_context(task_id, task, state)
    }


def get_contracts_provided_by(task_id: str, dag: dict, state: dict) -> list[dict]:
    """Return frozen contracts whose provider is task_id."""
    result = []
    for contract in dag.get("contracts", []):
        if contract.get("provider_task_id") == task_id:
            cs = state["contracts"].get(contract["id"], {})
            result.append({
                "id": contract["id"],
                "type": contract.get("type"),
                "maturity": cs.get("maturity", "provisional"),
                "is_boundary_contract": contract.get("is_boundary_contract", False),
                "fixtures": contract.get("fixtures", []),
                "description": contract.get("description", ""),
                "stub_path": cs.get("stub_path")
            })
    return result


def get_stubs_for_task(task_id: str, dag: dict, state: dict, mode: str) -> list[dict]:
    """
    Return stubs for contracts the task consumes.
    In enforced mode: runnable stubs (stub_path provided).
    In validated mode: documentation stubs (contract description only).
    In spec-only mode: contract descriptions, no stubs generated.
    """
    result = []
    task = get_task_by_id(dag, task_id)
    for cid in task.get("contract_ids", []):
        contract = get_contract_by_id(dag, cid)
        if not contract:
            continue
        # Only include stubs for contracts this task consumes (not provides)
        if contract.get("provider_task_id") == task_id:
            continue
        cs = state["contracts"].get(cid, {})
        stub_entry = {
            "id": cid,
            "type": contract.get("type"),
            "maturity": cs.get("maturity"),
            "description": contract.get("description", ""),
            "fixtures": contract.get("fixtures", [])
        }
        if mode == "enforced" and cs.get("stub_path"):
            stub_entry["stub_path"] = cs["stub_path"]
            stub_entry["runnable"] = True
        elif mode == "validated":
            stub_entry["runnable"] = False
            stub_entry["stub_note"] = "Documentation stub. Treat contract description as oracle."
        else:  # spec-only
            stub_entry["runnable"] = False
            stub_entry["stub_note"] = "Spec-only mode: no stubs generated. Follow contract by convention."
        result.append(stub_entry)
    return result
```

### Prompt Structure for Agent

The executor assembles context into a structured prompt. The exact format depends on the agent (Claude Code, API, etc.) but must include:

```
TASK: {task_id} — {task_name}
DESCRIPTION: {task_description}

ACCEPTANCE CRITERIA:
{- criterion 1}
{- criterion 2}
...

CONTRACTS YOU MUST SATISFY (provides):
Contract: {contract_id}
  Type: {type}
  Is boundary contract: {yes/no}
  Fixtures you must pass:
    {fixture_1}: {description}
    {fixture_2}: {description}

CONTRACTS YOUR DEPENDENCIES PROVIDE (stubs):
Contract: {contract_id}  [maturity: frozen]
  Type: {type}
  Description: {description}
  {Stub path: path/to/stub.py  ← enforced mode only}
  Fixtures available:
    {fixture_1}: {description}

CHUNK CONTEXT:
  Chunk: {chunk_id} ({chunk_name})
  Boundary contracts: {list}
  Members: {N} total, {K} completed

OUTPUT ARTIFACTS EXPECTED:
{- path/to/artifact1}
{- path/to/artifact2}

OPERATING MODE: {spec-only | validated | enforced}
  spec-only: satisfy contracts by convention; no stubs; executor is advisory
  validated: contracts statically validated; stubs are documentation guides
  enforced: runnable stubs provided; fixture tests will be run mechanically

PRIOR OUTPUTS FROM DEPENDENCIES:
  {dep_task_id}: {output_summary}
```

### Building the Verification Context

The `chunk_verification` task requires a different context structure:

```python
def build_verification_context(
    chunk_id: str, verification_task_id: str, dag: dict, state: dict, mode: str
) -> dict:
    """Context for chunk_verification task."""
    chunk = get_chunk_by_id(dag, chunk_id)
    chunk_state = state["chunks"][chunk_id]

    # Gather member task outputs
    member_outputs = {}
    for member_id in chunk.get("member_task_ids", []):
        ts = state["tasks"].get(member_id, {})
        member_outputs[member_id] = {
            "status": ts.get("status"),
            "output_summary": ts.get("output_summary"),
            "artifacts": ts.get("artifacts_completed", [])
        }

    # Internal contracts to verify composition
    internal_contracts = []
    for cid in chunk.get("internal_contracts", []):
        contract = get_contract_by_id(dag, cid)
        cs = state["contracts"].get(cid, {})
        if contract:
            internal_contracts.append({
                "id": cid,
                "provider_task_id": contract.get("provider_task_id"),
                "consumer_task_ids": contract.get("consumer_task_ids", []),
                "maturity": cs.get("maturity"),
                "fixtures": contract.get("fixtures", []),
                "stub_path": cs.get("stub_path")
            })

    # Boundary contracts for conformance test
    boundary_contracts = []
    for cid in chunk.get("boundary_contracts", []):
        contract = get_contract_by_id(dag, cid)
        cs = state["contracts"].get(cid, {})
        if contract:
            boundary_contracts.append({
                "id": cid,
                "type": contract.get("type"),
                "fixtures": contract.get("fixtures", []),
                "stub_path": cs.get("stub_path"),
                "maturity": cs.get("maturity")
            })

    return {
        "verification_task_id": verification_task_id,
        "chunk_id": chunk_id,
        "chunk_name": chunk["name"],
        "member_outputs": member_outputs,
        "internal_contracts": internal_contracts,
        "boundary_contracts": boundary_contracts,
        "operating_mode": mode,
        "tests_to_run": {
            "internal_composition": True,
            "boundary_conformance": True
        }
    }
```

═══════════════════════════════════════════════════════════════

## ERROR HANDLING

### Failure Modes

| Failure Type | Detection | Scope | Response |
|---|---|---|---|
| Task timeout | No response within limit | Task | Retry up to max_attempts |
| Missing output artifacts | Artifacts not created | Task | Retry with feedback |
| Acceptance criteria not met | Verification fails | Task | Retry with criterion detail |
| Contract breakage (frozen contradicted) | Implementation deviates | Contract + consumers | Mark broken; cascade blocks; halt downstream chunks; notify human |
| Contract drift (provisional updated) | Implementation deviates | Contract | Re-validate before freezing |
| Chunk internal composition failure | chunk_verification test 1 | Chunk | Mark failed; notify human; downstream unaffected |
| Chunk boundary conformance failure | chunk_verification test 2 | Chunk + consumers | Mark failed; assess whether boundary contract needs re-freeze |
| Agent refusal | "I can't do this" | Task | Decompose further or escalate |
| External dependency unavailable | Health check | Task | Wait and retry; fallback per manifest |
| DAG cycle detected | Structural validation | DAG | Abort; fix DAG |
| Chunk mis-chunked (quality < 0.5) | Quality metric warning | DAG | Continue with warning; optionally re-chunk |

### Task Failure and Retry

```python
MAX_RETRIES_DEFAULT = 3
RETRY_BACKOFF_SECONDS = [30, 120, 300]  # per attempt index

def handle_task_failure(
    task_id: str, error: str, dag: dict, state: dict, working_dir: str
) -> str:
    """
    Handle a task failure.
    Returns: 'retry' | 'failed' | 'escalate'
    """
    task_state = state["tasks"][task_id]
    attempts = task_state.get("attempts", 0)
    max_attempts = task_state.get("max_attempts", MAX_RETRIES_DEFAULT)

    # Check for partial completion
    task = get_task_by_id(dag, task_id)
    partial = check_partial_completion(task, working_dir)
    if partial["is_partial"]:
        task_state["status"] = "partial"
        task_state["artifacts_completed"] = partial["artifacts_completed"]
        task_state["artifacts_missing"] = partial["artifacts_missing"]
        task_state["partial_completion_percentage"] = partial["completion_percentage"]
        # Don't propagate failure yet — task is recoverable
        return "retry"

    # Analyze error type
    error_lower = error.lower()
    if "rate limit" in error_lower or "429" in error_lower:
        return "retry"
    if "contract" in error_lower and "cannot satisfy" in error_lower:
        return "escalate"  # Needs human; task cannot meet its contract obligations
    if "don't understand" in error_lower or "clarif" in error_lower:
        return "escalate"

    if attempts >= max_attempts:
        return "failed"

    return "retry"
```

### Contract Breakage (Critical Path)

Contract breakage occurs when an implementation contradicts a frozen contract. This is the most serious failure mode because it may invalidate work that downstream tasks have already done.

```python
def handle_contract_breakage(
    contract_id: str, reason: str, dag: dict, state: dict
) -> None:
    """
    Mark a frozen contract as broken.
    Block all downstream tasks (parallel mode) that relied on this contract.
    Halt consuming chunks at their Phase 2 boundary.
    Notify human.
    """
    mark_contract_broken(state, contract_id, reason, dag)

    contract = get_contract_by_id(dag, contract_id)
    is_boundary = contract.get("is_boundary_contract", False)

    # Which chunks consume this contract?
    affected_chunk_ids = set()
    for task_id in contract.get("consumer_task_ids", []):
        ts = state["tasks"].get(task_id, {})
        if ts.get("chunk_id"):
            affected_chunk_ids.add(ts["chunk_id"])

    if is_boundary:
        # Boundary contract broken: consuming chunks may need to stop or re-verify
        for chunk_id in affected_chunk_ids:
            cs = state["chunks"].get(chunk_id, {})
            if cs.get("status") == "building":
                # Stubs consumed by this chunk are now invalid
                # Chunk cannot proceed to verification — it was building against a broken interface
                cs["status"] = "failed"
                cs["error"] = f"Input boundary contract {contract_id} broken: {reason}"
                cs["failed_at"] = _now()
                log_event(state, "chunk_failed", chunk_id=chunk_id,
                          details=cs["error"])
        notify_human(
            f"BOUNDARY CONTRACT BROKEN: {contract_id}\n"
            f"Reason: {reason}\n"
            f"Affected chunks: {sorted(affected_chunk_ids)}\n"
            f"Human action required: fix implementation or re-freeze contract with revised spec."
        )
    else:
        # Internal contract broken: contained within a chunk
        for chunk_id in affected_chunk_ids:
            cs = state["chunks"].get(chunk_id, {})
            if cs.get("status") in ("building", "verifying"):
                cs["status"] = "failed"
                cs["error"] = f"Internal contract {contract_id} broken: {reason}"
                cs["failed_at"] = _now()
                log_event(state, "chunk_failed", chunk_id=chunk_id,
                          details=cs["error"])
        notify_human(
            f"INTERNAL CONTRACT BROKEN: {contract_id}\n"
            f"Reason: {reason}\n"
            f"Affected chunks: {sorted(affected_chunk_ids)}\n"
            f"Blast radius: internal to those chunks. Downstream chunks unaffected."
        )
```

### Failure Propagation

When a task fails terminally (exhausted retries), its failure propagates:

1. Mark the task `failed`
2. Mark all downstream tasks that are `pending` or `ready` as `blocked` (with `blocked_by` = failed task ID)
3. If the failed task's chunk is in `building` state: mark the chunk `failed`
4. If the chunk is marked `failed`: consuming chunks whose `chunk_ready` condition included this chunk being in `verified` or `building` state are re-evaluated — they may remain `pending` (if they were waiting on this chunk's real outputs) or continue building (if they had frozen stubs and weren't depending on real outputs yet)

```python
def propagate_task_failure(failed_task_id: str, dag: dict, state: dict) -> None:
    """Cascade blocked status to all downstream tasks."""
    for task in dag["tasks"]:
        tid = task["id"]
        if failed_task_id in task.get("dependencies", []):
            ts = state["tasks"].get(tid)
            if ts and ts["status"] in ("pending", "ready"):
                ts["status"] = "blocked"
                ts["blocked_by"] = failed_task_id
                ts["blocked_reason"] = "dependency_failed"
                log_event(state, "task_blocked", task_id=tid,
                          details=f"Blocked by failed task {failed_task_id}")
                # Recurse
                propagate_task_failure(tid, dag, state)
```

### Chunk Verification Failure (Contained)

When `chunk_verification` fails:

1. Mark the chunk `failed`
2. Log which test failed (internal composition or boundary conformance)
3. Downstream chunks are **not** automatically failed — they were building against frozen stubs, which remain valid
4. Notify human with specific failure detail
5. Human decides: fix member implementations and re-run verification, or re-freeze the boundary contract (which would invalidate downstream stubs)

```python
def handle_chunk_verification_failure(
    chunk_id: str, failure_result: dict, dag: dict, state: dict
) -> None:
    chunk_state = state["chunks"][chunk_id]
    chunk_state["status"] = "failed"
    chunk_state["failed_at"] = _now()
    chunk_state["internal_composition_passed"] = failure_result.get(
        "internal_composition_passed", False
    )
    chunk_state["boundary_conformance_passed"] = failure_result.get(
        "boundary_conformance_passed", False
    )
    chunk_state["error"] = failure_result.get("failure_reason", "Verification failed")

    log_event(state, "chunk_failed", chunk_id=chunk_id, details=chunk_state["error"])

    failed_test = []
    if not chunk_state["internal_composition_passed"]:
        failed_test.append("internal composition")
    if not chunk_state["boundary_conformance_passed"]:
        failed_test.append("boundary conformance")

    notify_human(
        f"CHUNK VERIFICATION FAILED: {chunk_id}\n"
        f"Failed tests: {', '.join(failed_test)}\n"
        f"Detail: {chunk_state['error']}\n"
        f"Downstream chunks: unaffected (still building against frozen stubs).\n"
        f"Options:\n"
        f"  1. Fix member implementations and retry chunk verification.\n"
        f"  2. If boundary contract cannot be satisfied: re-freeze with revised spec.\n"
        f"     (This will invalidate downstream stubs and require re-verification.)"
    )
```

### Recovery Options

| Situation | Option | Command |
|---|---|---|
| Task failed, retry needed | Force retry | `taskdagger-cli.py retry-task <task-id>` |
| Task failed, skip acceptable | Manual skip | `taskdagger-cli.py skip <task-id> "reason"` |
| Human will complete the task manually | Mark complete | `taskdagger-cli.py complete <task-id> "done manually"` |
| Contract broken, impl can be fixed | Fix impl, retry task | Fix code, then retry |
| Contract broken, spec needs revision | Re-negotiate and re-freeze | `taskdagger-cli.py freeze-contract <id> --stub-path new_stub.py` |
| Chunk verification failed, fix and retry | Restart chunk | `taskdagger-cli.py restart-chunk <chunk-id>` |
| DAG structurally wrong | Abort, fix orchestrator output | Re-run orchestrator |

═══════════════════════════════════════════════════════════════

## HUMAN-IN-THE-LOOP

### Detection

Tasks requiring human input are identified by:

```python
def needs_human_input(task: dict) -> bool:
    return task.get("metadata", {}).get("requires_human_input", False)

def has_human_gate(task: dict, manifest: dict) -> bool:
    task_tags = task.get("metadata", {}).get("tags", [])
    for gate_name, gate in manifest.get("human_gates", {}).items():
        if gate.get("before_task_pattern") and fnmatch.fnmatch(task["id"], gate["before_task_pattern"]):
            return True
        for tag in gate.get("tags", []):
            if tag in task_tags:
                return True
    return False
```

### Human Input Protocol

Three protocols, configured in the executor:

**Protocol 1: Interactive Terminal (default for CLI executors)**

```python
def handle_human_task_interactive(task: dict, state: dict) -> None:
    """Block execution and prompt in terminal."""
    print(f"\n{'='*60}")
    print(f"HUMAN INPUT REQUIRED")
    print(f"{'='*60}")
    print(f"Task:    {task['id']}")
    print(f"Name:    {task['name']}")
    print(f"Chunk:   {state['tasks'][task['id']].get('chunk_id', 'none')}")
    print(f"Needs:   {task.get('metadata', {}).get('notes', 'Human action required')}")
    print(f"{'='*60}")

    input("\nPress ENTER when you have completed the required action...")
    notes = input("Notes (optional): ")

    mark_task_completed(state, task["id"], {}, notes or "Human completed")
```

**Protocol 2: Pending Queue (for async/daemon executors)**

```python
def handle_human_task_queued(task: dict, state: dict) -> None:
    """Add to pending queue; continue other work."""
    pending_file = ".taskdagger/pending_human_tasks.json"
    pending = load_json(pending_file) if os.path.exists(pending_file) else []
    pending.append({
        "task_id": task["id"],
        "name": task["name"],
        "chunk_id": state["tasks"][task["id"]].get("chunk_id"),
        "description": task["description"],
        "what_needed": task.get("metadata", {}).get("notes"),
        "added_at": _now()
    })
    save_json(pending_file, pending)
    state["tasks"][task["id"]]["status"] = "waiting_human"
    state["tasks"][task["id"]]["waiting_since"] = _now()
    log_event(state, "task_waiting_human", task_id=task["id"],
              details="Added to pending queue")
    send_notification(f"Human input needed: {task['name']} in chunk {state['tasks'][task['id']].get('chunk_id')}")
```

**Protocol 3: Batch Presentation (collect all, present once)**

```python
def collect_and_present_human_tasks(dag: dict, state: dict) -> None:
    """Collect all waiting_human tasks and present together."""
    human_tasks = [
        task for task in dag["tasks"]
        if state["tasks"][task["id"]]["status"] in ("ready", "waiting_human")
        and needs_human_input(task)
    ]
    if not human_tasks:
        return

    print(f"\n{'='*60}")
    print(f"HUMAN TASKS BATCH ({len(human_tasks)} tasks)")
    print(f"{'='*60}")
    for i, task in enumerate(human_tasks, 1):
        chunk_id = state["tasks"][task["id"]].get("chunk_id", "none")
        print(f"\n[{i}] {task['id']}  (chunk: {chunk_id})")
        print(f"    {task['name']}")
        print(f"    Needs: {task.get('metadata', {}).get('notes', 'Human action')}")

    completed_input = input("\nCompleted task numbers (e.g. '1,3') or 'all': ")
    if completed_input.lower() == "all":
        indices = range(len(human_tasks))
    else:
        indices = [int(x.strip()) - 1 for x in completed_input.split(",")]

    for i in indices:
        task_id = human_tasks[i]["id"]
        mark_task_completed(state, task_id, dag, "Human completed (batch)")
```

### Human Notification for Chunk Events

Contract breakage and chunk verification failures must always produce human notifications, regardless of protocol:

```python
def notify_human(message: str) -> None:
    """
    Send human notification. Implementation depends on environment.
    At minimum: print to stderr and write to .taskdagger/notifications.log.
    """
    import sys
    print(f"\n[HUMAN ACTION REQUIRED] {message}", file=sys.stderr)
    with open(".taskdagger/notifications.log", "a") as f:
        f.write(f"[{_now()}] {message}\n{'─'*60}\n")
```

═══════════════════════════════════════════════════════════════

## OPERATING MODES

The executor operates in one of three modes selected at invocation. The mode affects stub generation, contract enforcement, and verification automation.

### Mode 1: spec-only

The executor is advisory. Contracts are checked by convention, not mechanically enforced.

- No stub generation
- Contracts are shown to agents as documentation (description + fixtures as examples)
- Acceptance criteria are verified by agent self-report or human review
- `chunk_verification` task is still dispatched but its scope is advisory (no automated fixture runs)
- Parallel readiness still computed; the executor still parallelizes where contracts are marked frozen manually by the operator

**Use case**: Early-stage projects where contracts are being drafted, or teams preferring human-review verification.

```python
MODE_SPEC_ONLY = "spec-only"
# In this mode:
# - parallel_ready computed from contract maturity (still useful)
# - stubs = contract descriptions only
# - chunk_verification = advisory checklist, not automated test run
# - human judgment gates all verification steps
```

### Mode 2: validated

The executor validates contracts statically. Stubs are documentation stubs (non-runnable).

- Contracts validated against their type schema before being marked frozen
- Stubs generated as structured documentation (not runnable code)
- `chunk_verification` runs static consistency checks (no fixture test execution)
- Parallel readiness fully computed and enforced
- Boundary contract drift detected via schema comparison

**Use case**: Teams who want executor-enforced parallelism gates but are not yet generating runnable stubs.

```python
MODE_VALIDATED = "validated"
# In this mode:
# - Contract type schemas validated at freeze time
# - Stubs = structured documentation with type signatures
# - chunk_verification = structural consistency + schema conformance
# - Fixture test execution: optional (agent may run fixtures manually)
```

### Mode 3: enforced

Full automation. Executor generates runnable stubs; fixture tests run mechanically; `chunk_verification` is automated.

- Runnable stubs generated for all frozen contracts (language/type dependent)
- `chunk_verification` automatically executes: internal composition tests run as code, boundary conformance tests execute contract fixtures against real outputs
- Parallel readiness gates are strict: no task may start if any incoming contract lacks a stub
- Contract breakage detection is automated: executor runs fixture tests against completed task outputs

**Use case**: Production builds where mechanical verification is the norm.

```python
MODE_ENFORCED = "enforced"
# In this mode:
# - Stub generator invoked for each frozen contract
# - chunk_verification = automated test execution
# - Fixture test runner invoked after each task completes
# - Contract breakage detected and reported without human action being the first step
```

### Mode Selection

```python
def select_mode(config: dict, dag: dict) -> str:
    # Explicit config wins
    if "execution_mode" in config:
        return config["execution_mode"]
    # DAG metadata preference
    dag_mode = dag.get("metadata", {}).get("preferred_execution_mode")
    if dag_mode:
        return dag_mode
    # Default: validated
    return MODE_VALIDATED
```

### Stub Generation (enforced mode)

```python
def generate_stub(contract: dict, dag: dict, output_dir: str) -> str:
    """
    Generate a runnable stub for a frozen contract.
    Returns path to generated stub file.
    Language/format depends on contract type.
    """
    contract_type = contract.get("type", "generic")
    cid = contract["id"]
    stub_filename = f"{cid.replace('-', '_')}_stub"

    if contract_type == "function":
        stub_path = os.path.join(output_dir, f"{stub_filename}.py")
        stub_content = generate_function_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "http-api":
        stub_path = os.path.join(output_dir, f"{stub_filename}.json")
        stub_content = generate_openapi_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "data-schema":
        stub_path = os.path.join(output_dir, f"{stub_filename}.json")
        stub_content = generate_schema_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "event":
        stub_path = os.path.join(output_dir, f"{stub_filename}.py")
        stub_content = generate_event_stub(contract)
        write_file(stub_path, stub_content)

    else:
        # Generic: render fixtures as example I/O pairs
        stub_path = os.path.join(output_dir, f"{stub_filename}.txt")
        stub_content = render_fixture_examples(contract)
        write_file(stub_path, stub_content)

    return stub_path
```

═══════════════════════════════════════════════════════════════

## BACKWARD COMPATIBILITY: RUNNING TDAG DAGS

taskdagger can run a tdag DAG JSON natively in sequential mode. No migration required.

### Automatic tdag Detection

```python
def is_tdag_dag(dag: dict) -> bool:
    """Return True if this is a legacy tdag DAG (no contracts, no chunks)."""
    return (
        not dag.get("contracts") and
        not dag.get("chunks") and
        dag.get("schema_version", "").startswith("tdag")
    )
```

### tdag Compatibility Mode

When a tdag DAG is detected:
- All tasks default to `readiness_mode: sequential`
- No contract gates (no contracts exist)
- No chunk gates (no chunks exist)
- Execution proceeds as in the tdag executor spec: `ready ≡ all dependencies completed`
- Phase 1 is trivial (no contracts to validate)
- Phase 3 is trivial (no chunks to verify)
- The executor runs the tdag main loop

```python
async def execution_loop_tdag_compat(dag: dict, state: dict, manifest: dict) -> None:
    """tdag compatibility loop: sequential readiness only."""
    while not is_dag_complete_tdag(dag, state):
        ready = [
            task_id for task_id, ts in state["tasks"].items()
            if ts["status"] == "pending" and
            all(state["tasks"][dep]["status"] == "completed"
                for dep in get_task_by_id(dag, task_id).get("dependencies", []))
        ]
        if not ready:
            if any(ts["status"] == "pending" for ts in state["tasks"].values()):
                handle_stall(dag, state)
            break
        selected = select_tasks_sequential(ready, dag, state)
        for task_id in selected:
            context = build_execution_context_tdag(task_id, dag, state)
            result = await invoke_agent_async(task_id, context, dag, state, manifest)
            on_task_complete_tdag(task_id, result, dag, state)
```

### Migration Path

To migrate a tdag DAG to taskdagger:

```bash
# Pass tdag DAG through taskdagger orchestrator to add contracts and chunks
python taskdagger-cli.py migrate \
  --tdag-file ./old_project/task-dag.json \
  --output ./new_project/dag.json \
  --mode draft  # Generates provisional contracts from task descriptions
```

The migrator:
1. Copies all tasks and dependencies
2. Infers provisional contracts from task `input_artifacts` and `output_artifacts`
3. Applies default chunking (semantic hierarchy: queue → chunk)
4. Computes quality metrics for each chunk
5. Generates warnings for chunks with quality_metric < 0.5
6. Outputs a taskdagger DAG with all contracts marked `provisional`

The human then reviews and freezes contracts before running Phase 1.

═══════════════════════════════════════════════════════════════

## RESUME AND CHECKPOINT

### State Persistence

Save state atomically after every task completion, failure, and chunk state transition:

```python
def save_state(state: dict, state_file: str) -> None:
    """Atomic save via rename."""
    temp_path = state_file + ".tmp"
    with open(temp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.rename(temp_path, state_file)  # Atomic on POSIX

# Save frequency requirements:
# - After every task_completed, task_failed, task_retried
# - After every contract_frozen, contract_broken
# - After every chunk state transition
# - After every human gate interaction
# Never save in the middle of a state transition
```

### Resume from Checkpoint

```python
def resume_execution(dag_file: str, state_file: str, mode: str) -> None:
    dag = load_json(dag_file)

    if os.path.exists(state_file):
        state = load_json(state_file)
        # Validate state schema version matches
        if state.get("schema_version") != "taskdagger-1.0":
            raise ValueError(f"Schema mismatch: {state.get('schema_version')} != taskdagger-1.0")
        log(f"Resuming: {count_by_status(state, 'completed')} tasks done, "
            f"{count_by_status(state, 'in_progress')} were in-progress (will be reset)")
        # Tasks that were in_progress when the executor crashed need to be reset
        for task_id, ts in state["tasks"].items():
            if ts["status"] == "in_progress":
                ts["status"] = "ready"  # Will be re-dispatched
                log(f"Reset in-progress task {task_id} to ready for retry")
    else:
        state = initialize_state(dag, dag_file)

    run_execution_loop(dag, state, mode)
```

### Checkpoint Invariants

1. State file is always consistent: task statuses are never mid-transition at checkpoint boundaries
2. Contract maturity is preserved: a frozen contract remains frozen across resume
3. Chunk states are preserved: a `verified` chunk remains `verified`
4. Execution log is append-only: checkpoint never truncates the log
5. In-progress tasks at crash time are reset to `ready` (safe to re-execute; agents are expected to be idempotent or detect and skip already-done work)

### Partial Completion Handling

If a task partially completed before crashing, the retry context tells the agent what was already done:

```python
def build_partial_context(task_id: str, task: dict, state: dict) -> dict | None:
    ts = state["tasks"].get(task_id, {})
    if ts.get("status") != "partial":
        return None
    return {
        "is_partial_retry": True,
        "artifacts_already_completed": ts.get("artifacts_completed", []),
        "artifacts_still_needed": ts.get("artifacts_missing", []),
        "completion_percentage": ts.get("partial_completion_percentage", 0),
        "instruction": (
            "DO NOT recreate artifacts already completed. "
            "Continue from where the previous attempt stopped. "
            "Only create the artifacts listed in 'artifacts_still_needed'."
        )
    }
```

═══════════════════════════════════════════════════════════════

## COMPLETION CONDITIONS

### Primary Completion: All Chunks Verified

```python
def all_chunks_verified(state: dict) -> bool:
    """True if every chunk is in 'verified' state."""
    return all(
        cs["status"] == "verified"
        for cs in state["chunks"].values()
    )
```

### Partial Completion: Some Chunks Failed

```python
def is_dag_complete(dag: dict, state: dict) -> bool:
    """
    True when all chunks are in a terminal state (verified or failed)
    and no tasks are in_progress or ready.
    """
    all_chunks_terminal = all(
        cs["status"] in ("verified", "failed")
        for cs in state["chunks"].values()
    )
    no_active_tasks = not any(
        ts["status"] in ("in_progress", "ready")
        for ts in state["tasks"].values()
    )
    return all_chunks_terminal and no_active_tasks
```

### Final DAG Integration Check

After all chunks are verified, the executor runs a final DAG-level integration check:

```python
async def run_final_integration_check(dag: dict, state: dict, mode: str) -> None:
    """
    Run end-to-end integration verification after all chunks are verified.
    This is the 'sequential_ready' phase for tasks that required real outputs
    from all chunks before they could run.
    """
    # Find tasks with readiness_mode = 'sequential' that are still pending
    # (these were waiting for all dependencies to complete, not just contracts to freeze)
    integration_tasks = [
        task_id for task_id, ts in state["tasks"].items()
        if ts["status"] == "pending" and
           ts.get("readiness_mode", "sequential") == "sequential" and
           _check_sequential_ready(task_id, get_task_by_id(dag, task_id), state)
    ]

    for task_id in integration_tasks:
        context = build_execution_context(task_id, dag, state, mode)
        result = await invoke_agent_async(task_id, context, dag, state, manifest={})
        on_task_complete(task_id, result, dag, state)
```

### Completion Report

```python
def generate_completion_report(dag: dict, state: dict) -> dict:
    chunks_verified = sum(1 for cs in state["chunks"].values() if cs["status"] == "verified")
    chunks_failed = sum(1 for cs in state["chunks"].values() if cs["status"] == "failed")

    return {
        "dag_id": state["dag_id"],
        "started_at": state["started_at"],
        "completed_at": _now(),
        "total_duration_seconds": _elapsed(state["started_at"], _now()),
        "outcome": "success" if chunks_failed == 0 else "partial" if chunks_verified > 0 else "failed",
        "tasks": {
            "total": len(state["tasks"]),
            "completed": count_by_status(state, "completed"),
            "failed": count_by_status(state, "failed"),
            "skipped": count_by_status(state, "skipped"),
            "blocked": count_by_status(state, "blocked")
        },
        "contracts": {
            "total": len(state["contracts"]),
            "frozen": sum(1 for cs in state["contracts"].values() if cs["maturity"] == "frozen"),
            "broken": sum(1 for cs in state["contracts"].values() if cs["maturity"] == "broken")
        },
        "chunks": {
            "total": len(state["chunks"]),
            "verified": chunks_verified,
            "failed": chunks_failed,
            "verified_percentage": round(chunks_verified / len(state["chunks"]) * 100, 1)
                                   if state["chunks"] else 0
        },
        "parallelism": {
            "max_observed_parallel": state["metrics"]["parallelism"]["max_observed_parallel"],
            "mode_used": state["metrics"]["parallelism"]["mode"]
        },
        "artifacts_produced": collect_all_artifacts(dag, state),
        "broken_contracts": [
            {"id": cid, "reason": cs["broken_reason"]}
            for cid, cs in state["contracts"].items()
            if cs["maturity"] == "broken"
        ],
        "failed_chunks": [
            {"id": chunk_id, "error": cs["error"]}
            for chunk_id, cs in state["chunks"].items()
            if cs["status"] == "failed"
        ]
    }
```

═══════════════════════════════════════════════════════════════

## EXTERNAL SERVICE HEALTH CHECKS

Same health check infrastructure as the tdag executor spec, extended for taskdagger.

### Pre-Execution Check

Before dispatching any task, run pre-flight checks:

```python
async def pre_flight_checks(task_id: str, dag: dict, state: dict, manifest: dict) -> bool:
    """
    Run all pre-flight checks for a task.
    Returns True if the task may proceed, False if it should be deferred.
    """
    task = get_task_by_id(dag, task_id)

    # 1. Secrets check
    secrets_ok, missing = verify_secrets(task, manifest)
    if not secrets_ok:
        log(f"Task {task_id}: missing secrets {missing}")
        return False

    # 2. Rate limit check
    rate_ok, msg = check_rate_limits(task, manifest)
    if not rate_ok:
        log(f"Task {task_id}: rate limited — {msg}")
        return False

    # 3. External service health
    all_healthy, results = await verify_services_for_task(task, manifest)
    if not all_healthy:
        unhealthy = [r for r in results if not r["healthy"]]
        action = await handle_unhealthy_services(task, unhealthy, state)
        if action == "fail":
            return False
        if action == "wait":
            return False

    # 4. Contract stubs available (enforced mode)
    mode = state.get("operating_mode", "validated")
    if mode == "enforced":
        stubs_ok = verify_stubs_available(task_id, dag, state)
        if not stubs_ok:
            log(f"Task {task_id}: missing stubs in enforced mode")
            return False

    # 5. Human gate check
    if has_human_gate(task, manifest):
        handle_human_gate(task, manifest, state)
        return False  # Will be re-evaluated after human acts

    return True
```

### Contract Stub Availability Check (enforced mode)

```python
def verify_stubs_available(task_id: str, dag: dict, state: dict) -> bool:
    """
    In enforced mode: all incoming contracts must have stub_path set and file must exist.
    """
    task = get_task_by_id(dag, task_id)
    for cid in task.get("contract_ids", []):
        contract = get_contract_by_id(dag, cid)
        if not contract:
            continue
        if contract.get("provider_task_id") == task_id:
            continue  # This task provides the contract, doesn't consume it
        cs = state["contracts"].get(cid, {})
        stub_path = cs.get("stub_path")
        if not stub_path or not os.path.exists(stub_path):
            return False
    return True
```

═══════════════════════════════════════════════════════════════

## WORKED EXECUTION TRACES

### Trace 1: Two-Chunk Auth → API Pipeline

**Setup:**

```
auth-chunk:  members = [(auth).(token).(generate), (auth).(token).(validate), (auth).(session).(create)]
             boundary_contracts = ["auth-token-interface"]
             internal_contracts = ["token-internal", "session-internal"]
             verification_task = "(auth).chunk_verification"

api-chunk:   members = [(api).(middleware).(auth-guard), (api).(routes).(user)]
             boundary_contracts = ["auth-token-interface", "api-response-interface"]
             internal_contracts = ["route-handler-internal"]
             verification_task = "(api).chunk_verification"
```

**Timeline:**

```
T=0:00   Phase 1 begins
         Validate DAG structure: OK
         Validate contracts: OK
         Check boundary contracts:
           auth-token-interface: frozen ✓ (stub at ./stubs/auth_token_stub.py)
           api-response-interface: frozen ✓ (stub at ./stubs/api_response_stub.py)
         Generate internal stubs (enforced mode):
           token-internal: stub generated
           session-internal: stub generated
           route-handler-internal: stub generated
         Phase 1 complete.

T=0:01   Phase 2 begins.
         chunk_ready check:
           auth-chunk: no input boundary contracts → chunk_ready immediately
           api-chunk: consumes auth-token-interface → frozen ✓ → chunk_ready immediately
         Both chunks transition pending → building.

T=0:01   parallel_ready check:
           (auth).(token).(generate): no incoming contracts → sequential fallback → deps empty → ready
           (auth).(token).(validate): consumes auth-token-interface → frozen → parallel_ready ✓
           (auth).(session).(create): consumes auth-token-interface → frozen → parallel_ready ✓
           (api).(middleware).(auth-guard): consumes auth-token-interface → frozen → parallel_ready ✓
           (api).(routes).(user): consumes route-handler-internal → not yet frozen → NOT ready

         Dispatch all 4 parallel-ready tasks simultaneously.

T=0:05   (auth).(token).(generate) completes.
         Output: generateToken() implemented. Exports TypedTokenResult.
         Chunk auth-chunk: members_completed = 1 / 3.

T=0:09   (auth).(middleware).(auth-guard) completes.
         Output: auth middleware built against auth-token-interface stub.
         Executor runs fixture tests on output (enforced mode):
           auth-token-interface fixtures: all 3 pass ✓
         Chunk api-chunk: members_completed = 1 / 2.

         route-handler-internal: task (api).(middleware).(auth-guard) is provider.
         Freeze route-handler-internal now that its provider has completed.
         → (api).(routes).(user): parallel_ready ✓
         Dispatch (api).(routes).(user).

T=0:11   (auth).(token).(validate) completes.
         Output: validateToken() against stub. All fixtures pass.
         Chunk auth-chunk: members_completed = 2 / 3.

T=0:14   (auth).(session).(create) completes.
         Output: createSession() conforming to session-record boundary stub.
         Chunk auth-chunk: members_completed = 3 / 3.
         → auth-chunk transitions building → verifying.
         → Dispatch (auth).chunk_verification.

T=0:16   (api).(routes).(user) completes.
         Chunk api-chunk: members_completed = 2 / 2.
         → api-chunk transitions building → verifying.
         → Dispatch (api).chunk_verification.

T=0:19   (auth).chunk_verification runs:
         Internal composition test:
           token-internal: generateToken → validateToken composition tested ✓
           session-internal: validateToken → createSession tested ✓
         Boundary conformance test:
           auth-token-interface fixtures run against real generateToken output ✓
         Both pass. auth-chunk → verified.
         expose_chunk_outputs(auth-chunk).
         → Real auth outputs now available to consumers.

T=0:21   (api).chunk_verification runs:
         Internal composition test:
           route-handler-internal: auth-guard → routes/user composition tested ✓
         Boundary conformance test:
           api-response-interface fixtures run against real routes/user output ✓
           auth-token-interface fixtures run against real auth-guard integration ✓
         Both pass. api-chunk → verified.
         expose_chunk_outputs(api-chunk).

T=0:21   All chunks verified. Final integration check:
         No sequential-mode tasks pending. DAG complete.

T=0:21   Completion report generated.
         Outcome: success
         Chunks verified: 2/2 (100%)
         Tasks completed: 6/6 (verification tasks counted separately)
         Max observed parallelism: 4 tasks simultaneously
```

---

### Trace 2: Contract Breakage Mid-Build

**Setup:** Same two-chunk pipeline. At T=0:05, (auth).(token).(generate) completes but its output does not conform to the frozen `auth-token-interface` contract.

```
T=0:05   (auth).(token).(generate) completes.
         Executor runs fixture tests on output (enforced mode):
           auth-token-interface fixture 1: FAIL
           Reason: token.expiry_seconds field missing; contract specifies expiry_at (ISO 8601).

         CONTRACT BREAKAGE DETECTED: auth-token-interface (frozen → broken)
         auth-token-interface is a boundary contract.

         Affected consuming chunks: api-chunk
         api-chunk is in 'building' state (tasks in progress against stubs).

         api-chunk transitions building → failed.
         Reason: "Input boundary contract auth-token-interface broken."

         Block all pending tasks in api-chunk:
           (api).(routes).(user): pending → blocked by auth-token-interface

         Tasks already in_progress in api-chunk:
           (api).(middleware).(auth-guard): still running against the old stub.
           When it completes: its output may be correct per old stub but the
           real contract has changed. Mark for re-verification.

         NOTIFY HUMAN:
         ═══════════════════════════════════════════════════════
         BOUNDARY CONTRACT BROKEN: auth-token-interface
         Reason: token.expiry_seconds field missing; contract specifies expiry_at
         Affected chunks: api-chunk (now failed)
         Options:
           1. Fix implementation: change generateToken to use expiry_at (ISO 8601).
              Then retry task (auth).(token).(generate).
              auth-token-interface remains frozen. api-chunk can restart.
           2. Revise contract: re-freeze auth-token-interface with expiry_seconds field.
              api-chunk stubs are invalidated. Re-stub and restart api-chunk build.
         ═══════════════════════════════════════════════════════

T=0:06   Human chooses option 1: fix implementation.
         $ taskdagger-cli.py retry-task "(auth).(token).(generate)"
         auth-token-interface: broken → provisional (renegotiation)
         auth-chunk: members_completed = 0 → member tasks re-queued
         api-chunk: failed → pending (awaiting auth-token-interface re-freeze)

T=0:07   Agent retries (auth).(token).(generate) with failure context.
         (Auth-guard task completes; its output marked pending re-verification.)

T=0:11   (auth).(token).(generate) completes (fixed).
         Executor runs fixture tests:
           auth-token-interface fixture 1: PASS ✓
           auth-token-interface fixture 2: PASS ✓
           auth-token-interface fixture 3: PASS ✓
         auth-token-interface: provisional → frozen (re-frozen with same spec).
         api-chunk: pending → building (re-admitted).

         ... execution continues as Trace 1 from this point.
```

---

### Trace 3: Three-Chunk Fan-Out with Sub-Chunks

**Setup:**

```
ingest-chunk  → analytics-chunk
             → ml-chunk
```

```
T=0:00   Phase 1.
         Boundary contracts:
           normalized-record-interface: frozen ✓
           enriched-record-interface: frozen ✓
           analytics-report-interface: frozen ✓
           ml-model-interface: frozen ✓
         All frozen. Phase 1 complete.

T=0:01   chunk_ready:
           ingest-chunk: no inputs → building immediately
           analytics-chunk: consumes normalized-record-interface → frozen → building
           ml-chunk: consumes enriched-record-interface → frozen → building

         All three chunks enter building simultaneously.
         parallel_ready tasks dispatched across all three chunks.

         [ingest tasks execute]
         [analytics tasks build against normalized-record-interface stub]
         [ml tasks build against enriched-record-interface stub]

T=0:30   ingest-chunk: all members complete → verifying.
         chunk_verification runs: internal + boundary conformance.
         PASS. ingest-chunk → verified.
         expose_chunk_outputs(ingest-chunk).
         Signal: real ingest outputs now available.

T=0:35   analytics-chunk: all members complete → verifying.
         chunk_verification runs:
           Internal composition: PASS
           Boundary conformance: analytics-chunk runs its boundary conformance
           against REAL ingest outputs (now available). PASS.
         analytics-chunk → verified.

T=0:40   ml-chunk: all members complete → verifying.
         chunk_verification runs:
           Boundary conformance: ml-chunk runs against real ingest outputs. PASS.
         ml-chunk → verified.

T=0:40   All chunks verified. Final integration check (no sequential tasks).
         Complete.
```

**Note:** analytics-chunk and ml-chunk's `chunk_verification` tasks ran their boundary conformance against **real** ingest outputs because `ingest-chunk` had already reached `verified` and exposed outputs before the downstream verifications ran. If ingest-chunk had still been `building` when analytics ran verification, it would have used stubs. The downstream verification policy is: use real outputs if available; fall back to stubs if producing chunk not yet verified.

---

### Trace 4: Sub-Chunk Verification Gate

```
auth-chunk (parent)
  ├── auth-oauth-subchunk:  members = [setup, callback]
  │     verification_task = (auth).(oauth).chunk_verification
  └── auth-token-subchunk:  members = [refresh, validate]
        verification_task = (auth).(token).chunk_verification
```

```
T=0:01   auth-chunk: building (parent chunk).
         Both sub-chunks: building (admitted together).

T=0:08   auth-oauth-subchunk: all members complete → verifying.
         (auth).(oauth).chunk_verification runs. PASS.
         auth-oauth-subchunk → verified.
         oauth-to-token-handoff contract (boundary at sub-chunk level) stubs upgraded
         to real outputs. auth-token-subchunk receives signal.

T=0:12   auth-token-subchunk: all members complete → verifying.
         (auth).(token).chunk_verification runs.
         Internal composition: uses real oauth-to-token-handoff outputs ✓
         Boundary conformance: tests against auth-token-interface stubs ✓
         PASS. auth-token-subchunk → verified.

T=0:14   Parent auth-chunk: all sub-chunks verified.
         (auth).chunk_verification (parent) runs.
         Internal composition: full chunk-level composition test ✓
         Boundary conformance: auth-token-interface tested against real implementation ✓
         PASS. auth-chunk → verified. expose_chunk_outputs.
```

═══════════════════════════════════════════════════════════════

## DRY RUN AND OPERATIONAL COMMANDS

### Dry Run: Preview What Would Execute

```python
def dry_run(dag: dict, state: dict) -> dict:
    """
    Show what would execute next without running anything.
    Includes both parallel_ready tasks and chunk_ready chunks.
    """
    parallel_ready = get_parallel_ready_tasks(state, dag)
    chunk_ready = get_chunk_ready_chunks(dag, state)
    sequential_ready = [
        task_id for task_id, ts in state["tasks"].items()
        if ts["status"] == "pending" and
        _check_sequential_ready(task_id, get_task_by_id(dag, task_id), state) and
        not _check_parallel_ready(task_id, get_task_by_id(dag, task_id), state)
    ]

    return {
        "parallel_ready_tasks": [
            {
                "task_id": t,
                "name": get_task_by_id(dag, t)["name"],
                "chunk_id": state["tasks"][t].get("chunk_id"),
                "readiness_mode": state["tasks"][t].get("readiness_mode")
            }
            for t in parallel_ready
        ],
        "chunk_ready_chunks": [
            {
                "chunk_id": ch,
                "member_count": state["chunks"][ch]["members_total"],
                "boundary_contracts": state["chunks"][ch]["boundary_contract_ids"]
            }
            for ch in chunk_ready
        ],
        "sequential_only_ready_tasks": sequential_ready,
        "blocked_tasks": [
            {"task_id": tid, "blocked_by": ts["blocked_by"], "reason": ts.get("blocked_reason")}
            for tid, ts in state["tasks"].items()
            if ts["status"] == "blocked"
        ],
        "broken_contracts": [
            {"id": cid, "reason": cs["broken_reason"]}
            for cid, cs in state["contracts"].items()
            if cs["maturity"] == "broken"
        ]
    }
```

### Skip Task

```python
def skip_task(state: dict, dag: dict, task_id: str, reason: str) -> None:
    """
    Mark task as skipped. Dependents still proceed (skip treated as complete
    for dependency purposes). WARNING: skipped tasks do not produce outputs;
    dependent tasks that need those outputs will likely fail or require manual intervention.
    """
    ts = state["tasks"][task_id]
    if ts["status"] not in ("pending", "ready", "failed", "blocked", "waiting_human"):
        raise ValueError(f"Cannot skip task in status: {ts['status']}")

    ts["status"] = "skipped"
    ts["notes"] = f"Skipped: {reason}"
    ts["completed_at"] = _now()
    log_event(state, "task_skipped", task_id=task_id, details=reason)
    _update_ready_status(state, task_id, dag)
    recalculate_metrics(state)
    print(f"Skipped: {task_id}")
    print(f"WARNING: dependents will proceed without this task's outputs.")
```

### Force Retry

```python
def force_retry(state: dict, dag: dict, task_id: str, reset_attempts: bool = False) -> None:
    """Force a failed or blocked task back to ready status."""
    ts = state["tasks"][task_id]
    allowed = ("failed", "blocked", "partial")
    if ts["status"] not in allowed:
        raise ValueError(f"Cannot retry task with status: {ts['status']}. Allowed: {allowed}")

    ts["status"] = "ready"
    ts["error"] = None
    ts["blocked_by"] = None
    ts["blocked_reason"] = None
    if reset_attempts:
        ts["attempts"] = 0

    # Unblock any downstream tasks blocked by this one
    for task in dag["tasks"]:
        dep_ts = state["tasks"][task["id"]]
        if dep_ts.get("blocked_by") == task_id:
            dep_ts["status"] = "pending"
            dep_ts["blocked_by"] = None
            dep_ts["blocked_reason"] = None

    log_event(state, "task_retried", task_id=task_id,
              details=f"Manual retry. Reset attempts: {reset_attempts}")
    recalculate_metrics(state)
```

### Restart Chunk

```python
def restart_chunk(state: dict, dag: dict, chunk_id: str) -> None:
    """
    Restart a failed chunk: reset all member tasks to pending,
    re-evaluate their parallel_ready status.
    The chunk's boundary contract stubs remain in place — consumers are unaffected.
    """
    cs = state["chunks"][chunk_id]
    if cs["status"] != "failed":
        raise ValueError(f"Can only restart failed chunks. Current status: {cs['status']}")

    cs["status"] = "building"
    cs["members_completed"] = 0
    cs["internal_composition_passed"] = False
    cs["boundary_conformance_passed"] = False
    cs["error"] = None
    cs["failed_at"] = None

    chunk = get_chunk_by_id(dag, chunk_id)
    for member_id in chunk.get("member_task_ids", []):
        ts = state["tasks"].get(member_id)
        if ts and ts["status"] in ("failed", "blocked"):
            ts["status"] = "pending"
            ts["error"] = None
            ts["blocked_by"] = None

    log_event(state, "chunk_build_started", chunk_id=chunk_id,
              details="Chunk manually restarted after failure")
    recalculate_metrics(state)
```

═══════════════════════════════════════════════════════════════

## IMPLEMENTATION CHECKLIST

### Minimum Viable Executor

- [ ] Load and validate DAG JSON (structural + contract validation)
- [ ] Initialize state for all tasks, contracts, and chunks
- [ ] Phase 1: verify all boundary contracts frozen; generate stubs (mode-dependent)
- [ ] Identify parallel_ready tasks
- [ ] Identify chunk_ready chunks; transition them to `building`
- [ ] Build execution context (task spec + frozen contracts + stubs)
- [ ] Invoke agent with context
- [ ] Verify task outputs against acceptance criteria and contract fixtures
- [ ] Update state on task completion/failure
- [ ] Detect when a chunk is ready for verification; dispatch chunk_verification
- [ ] Handle chunk verification result (verified → expose outputs; failed → notify human)
- [ ] Persist state after each transition
- [ ] Detect DAG completion condition
- [ ] Handle basic retries (up to max_attempts)
- [ ] tdag compatibility mode (no contracts/chunks: sequential readiness)

### Enhanced Executor

- [ ] Parallel task dispatch across all ready tasks (inter-chunk and intra-chunk)
- [ ] Resource-aware task selection (rate limits, concurrency caps)
- [ ] Chunk-first (critical path) selection strategy
- [ ] Human-in-the-loop handling (all three protocols)
- [ ] Contract breakage detection (fixture tests post-task-completion)
- [ ] Contract breakage cascade (block consumers, notify human)
- [ ] Sub-chunk verification gate (sub-chunks must verify before parent chunk verifies)
- [ ] Partial completion tracking and retry context
- [ ] Failure propagation (blocked status cascade)
- [ ] Stall detection and human notification
- [ ] Final DAG integration check (sequential tasks after all chunks verified)
- [ ] Resume from checkpoint
- [ ] Completion report generation
- [ ] Dry run mode
- [ ] Operational commands: skip, retry, restart-chunk

### Full Production Executor

- [ ] External service health checks pre-flight
- [ ] Rate limit tracking per resource type
- [ ] Stub registry with versioning (contract re-freeze invalidates consumers)
- [ ] Automated stub generation by contract type (function, API, schema, event)
- [ ] Automated chunk verification (no human needed for fixture runs)
- [ ] After-action report (retrospective analysis)
- [ ] taskdagger-cli.py with all commands
- [ ] Migration tool: tdag DAG → taskdagger DAG

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|---|---|
| `task_dag_executor_spec.md` (tdag) | Predecessor executor spec; structural reference for this document |
| `contracts_spec.md` | Contract definition: fixtures, signatures, stubs, maturity lifecycle |
| `chunks_spec.md` | Chunk architecture: sub-chunks, quality metrics, verification |
| `progress_tracking_schema.md` | Three-layer state schema (tasks + contracts + chunks) |
| `taskdagger-cli.py` | CLI Tool: token-efficient surgical DAG access |
| `after_action_report_spec.md` | Learning: retrospective analysis and knowledge capture |
| `resource_manifest_spec.md` | Configuration: rate limits, secrets, human gates |
| `contract-parallel-analysis.md` | Design rationale: why contracts replace deps as readiness gate |

═══════════════════════════════════════════════════════════════
