# PROGRESS TRACKING SCHEMA v1.0
# State Management for Contract-Based Task DAG (taskdagger) Execution

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document defines the JSON schema for tracking execution progress through a Contract-Based Task DAG (taskdagger). taskdagger is a successor to tdag that introduces two new first-class primitives:

- **Contracts** — typed interfaces on DAG edges with a maturity lifecycle (`provisional → frozen → broken`)
- **Chunks** — isolated subgraphs with boundary contracts that can be built and verified independently

The progress state tracks all three layers: tasks, contracts, and chunks.

**Key principles:**
- The DAG JSON is immutable (describes work). The progress state is mutable (tracks execution).
- Two readiness predicates coexist: `sequential_ready` (tdag compat) and `parallel_ready` (contract-first mode).
- Contract maturity gates task execution in parallel mode; task completion gates it in sequential mode.
- A task may specify which predicate governs it via `readiness_mode`.

**Backward compatibility:** DAGs with no contracts and no chunks degrade to tdag behavior automatically. All tasks default to `readiness_mode: sequential`.

═══════════════════════════════════════════════════════════════

## TASK STATUS ENUM

```
pending        → Task not yet started; not yet ready by either predicate
ready          → Eligible for execution (predicate satisfied)
in_progress    → Currently being executed
completed      → Successfully finished, outputs verified
failed         → Execution failed after retries exhausted
blocked        → Cannot proceed due to failed dependency or broken contract
skipped        → Manually skipped by operator (dependents still proceed)
waiting_human  → Paused, awaiting human input or approval
partial        → Some artifacts created, but task not fully complete
```

### Task State Machine

```
pending ──────────────────────────────────────────────────► blocked
   │     (dependency failed or contract broken)
   │
   ├──(sequential: all deps completed)──────────────────────► ready
   │
   └──(parallel: all edge contracts frozen)─────────────────► ready

ready ───────────────────────────────────────────────────────► in_progress
   │                                                           (execution starts)
   └──────────────────────────────────────────────────────────► waiting_human
                                                               (human gate)

in_progress ─────────────────────────────────────────────────► completed
   │                                                           (success)
   ├──────────────────────────────────────────────────────────► failed
   │                                                           (max retries)
   ├──────────────────────────────────────────────────────────► partial
   │                                                           (partial artifacts, then fail)
   └──────────────────────────────────────────────────────────► ready
                                                               (retry)

partial ──────────────────────────────────────────────────────► in_progress
                                                               (retry with partial context)

failed ───────────────────────────────────────────────────────► ready
                                                               (manual retry)

blocked ──────────────────────────────────────────────────────► ready
   │                                                           (blocker resolved)
   └──────────────────────────────────────────────────────────► skipped
                                                               (manual override)

waiting_human ────────────────────────────────────────────────► ready
   │                                                           (human action complete)
   └──────────────────────────────────────────────────────────► skipped

any ──────────────────────────────────────────────────────────► skipped
                                                               (manual skip)
```

═══════════════════════════════════════════════════════════════

## CONTRACT MATURITY ENUM

```
provisional  → Contract specified but not yet stable; consumers may draft, not finalize
frozen       → Interface locked; safe for parallel implementation against stub
broken       → Implementation revealed a spec error; dependents require rework
```

### Contract State Machine

```
provisional ──────────────────────────────────────────────────► frozen
   │                      (all fixtures pass + stub generated)
   │
   └──────────────────────────────────────────────────────────► broken
                          (consistency check fails or implementer
                           discovers spec error)

frozen ───────────────────────────────────────────────────────► broken
                          (integration verification reveals gap)

broken ───────────────────────────────────────────────────────► provisional
                          (contract renegotiated after breakage)
```

═══════════════════════════════════════════════════════════════

## CHUNK STATUS ENUM

```
pending      → Chunk not yet started; boundary contracts not yet frozen
building     → At least one member task is in_progress
verifying    → All member tasks completed; running composition check
verified     → Internal composition and boundary conformance passed
failed       → Composition or boundary conformance check failed
```

### Chunk State Machine

```
pending ──────────────────────────────────────────────────────► building
                          (first member task starts)

building ─────────────────────────────────────────────────────► verifying
   │                      (all members completed)
   │
   └──────────────────────────────────────────────────────────► failed
                          (a member task fails with no retry path)

verifying ────────────────────────────────────────────────────► verified
   │                      (internal_composition_passed AND
   │                       boundary_conformance_passed)
   │
   └──────────────────────────────────────────────────────────► failed
                          (either check fails)

failed ───────────────────────────────────────────────────────► building
                          (manual retry after rework)
```

═══════════════════════════════════════════════════════════════

## SCHEMA DEFINITION

### Root Object

```json
{
  "dag_id": "string — matches epic.id from DAG",
  "dag_file": "string — path to source DAG JSON",
  "schema_version": "string — e.g. 'taskdagger-1.0'",
  "started_at": "ISO 8601 timestamp",
  "updated_at": "ISO 8601 timestamp",
  "status": "in_progress | completed | failed | paused",
  "tasks": {
    "(task-id)": { "TaskState": "..." }
  },
  "contracts": {
    "(contract-id)": { "ContractState": "..." }
  },
  "chunks": {
    "(chunk-id)": { "ChunkState": "..." }
  },
  "metrics": { "Metrics": "..." },
  "execution_log": [ "ExecutionEvent", "..." ]
}
```

---

### TaskState Object

```json
{
  "status": "pending | ready | in_progress | completed | failed | blocked | skipped | waiting_human | partial",
  "readiness_mode": "sequential | parallel | hybrid",
  "sequential_ready": false,
  "parallel_ready": false,
  "attempts": 0,
  "max_attempts": 3,
  "started_at": "ISO 8601 | null",
  "completed_at": "ISO 8601 | null",
  "duration_seconds": "number | null",
  "blocked_by": "task-id | contract-id | null",
  "blocked_reason": "dependency_failed | contract_broken | null",
  "error": "string | null",
  "error_history": [
    {
      "attempt": 1,
      "timestamp": "ISO 8601",
      "error": "string",
      "recoverable": true
    }
  ],
  "output_summary": "string | null — brief description of what was produced",
  "artifacts_verified": false,
  "notes": "string | null — human or agent notes",

  "// Partial completion fields (when status = 'partial')": "",
  "artifacts_completed": ["array of paths | null"],
  "artifacts_missing": ["array of paths | null"],
  "partial_completion_percentage": "number | null",

  "// Human gate fields (when status = 'waiting_human')": "",
  "human_gate_name": "string | null — which gate is blocking",
  "human_gate_instructions": ["array of steps | null"],
  "waiting_since": "ISO 8601 | null",

  "// Chunk membership": "",
  "chunk_id": "string | null — which chunk this task belongs to"
}
```

**Field notes:**

- `readiness_mode`:
  - `sequential` — task becomes `ready` when all dependencies are `completed` (tdag compat)
  - `parallel` — task becomes `ready` when all edge contracts are `frozen`
  - `hybrid` — task becomes `ready` when both `sequential_ready` AND `parallel_ready` are true
- `sequential_ready` / `parallel_ready` — computed predicate values; tracked separately so hybrid mode can inspect both
- `blocked_by` — references a task ID (if blocked by dependency failure) or contract ID (if blocked by contract breakage)
- `blocked_reason` — distinguishes the two blocking causes

---

### ContractState Object

```json
{
  "maturity": "provisional | frozen | broken",
  "is_boundary_contract": false,
  "frozen_at": "ISO 8601 | null",
  "broken_at": "ISO 8601 | null",
  "broken_reason": "string | null",
  "fixtures_passed": false,
  "stub_generated": false,
  "stub_path": "string | null",
  "provider_task_id": "string | null",
  "consumer_task_ids": ["array of task-ids"],
  "chunk_id": "string | null — which chunk this contract belongs to; null for cross-chunk contracts",
  "verification_history": [
    {
      "timestamp": "ISO 8601",
      "result": "passed | failed",
      "strategy": "test_assertion | schema_validation | manual",
      "details": "string"
    }
  ]
}
```

**Field notes:**

- `is_boundary_contract` — boolean; derived from `contract.scope == "boundary"` on the DAG object; true for boundary contracts (spanning chunk boundaries), false for internal; boundary contracts must be `frozen` before parallel chunk building can proceed
- `chunk_id` — null for inter-chunk contracts; set to the owning chunk for intra-chunk contracts
- `provider_task_id` — the task that produces the contract's interface (the implementer)
- `consumer_task_ids` — tasks that depend on this contract to proceed

---

### ChunkState Object

```json
{
  "status": "pending | building | verifying | verified | failed",
  "started_at": "ISO 8601 | null",
  "verified_at": "ISO 8601 | null",
  "failed_at": "ISO 8601 | null",
  "internal_composition_passed": false,
  "boundary_conformance_passed": false,
  "error": "string | null",
  "members_completed": 0,
  "members_total": 0,
  "outputs_exposed": false,
  "boundary_contract_ids": ["array of contract-ids that are boundary contracts for this chunk"],
  "member_task_ids": ["array of task-ids that belong to this chunk"]
}
```

**Field notes:**

- `internal_composition_passed` — all intra-chunk contracts verified against implementations
- `boundary_conformance_passed` — the chunk's exposed outputs conform to its boundary contracts
- `outputs_exposed` — true after outputs are made available to downstream chunks (set after `verified`)
- `boundary_contract_ids` — the set of contracts on the chunk's perimeter; all must be `frozen` before chunk building starts in parallel mode

---

### Metrics Object

```json
{
  "tasks": {
    "total": 0,
    "by_status": {
      "pending": 0,
      "ready": 0,
      "in_progress": 0,
      "completed": 0,
      "failed": 0,
      "blocked": 0,
      "skipped": 0,
      "waiting_human": 0,
      "partial": 0
    },
    "completion_percentage": 0.0,
    "estimated_remaining_tasks": 0,
    "critical_path_progress": {
      "total_tasks": 0,
      "completed": 0,
      "current_task": "string | null",
      "percentage": 0.0
    }
  },
  "contracts": {
    "total": 0,
    "by_maturity": {
      "provisional": 0,
      "frozen": 0,
      "broken": 0
    },
    "boundary_contracts_total": 0,
    "boundary_frozen_percentage": 0.0
  },
  "chunks": {
    "total": 0,
    "by_status": {
      "pending": 0,
      "building": 0,
      "verifying": 0,
      "verified": 0,
      "failed": 0
    },
    "verified_percentage": 0.0
  },
  "parallelism": {
    "mode": "sequential | parallel | hybrid",
    "sequential_ready_count": 0,
    "parallel_ready_count": 0,
    "max_theoretical_parallelism": 0,
    "current_parallel_tasks": 0,
    "max_observed_parallel": 0
  }
}
```

**Metric computation notes:**

- `tasks.completion_percentage` = `completed / total * 100`
- `contracts.boundary_frozen_percentage` = `(frozen boundary contracts / total boundary contracts) * 100`
- `chunks.verified_percentage` = `verified / total * 100`
- `parallelism.mode` — reflects the dominant readiness mode of the DAG (set at initialization from DAG metadata, or inferred from the distribution of `readiness_mode` values across tasks)
- `parallelism.max_theoretical_parallelism` — count of tasks that have no shared contracts with any other currently-eligible task (set to 0 if not computed)

---

### ExecutionEvent Object

```json
{
  "timestamp": "ISO 8601",
  "event_type": "string — see Event Types below",
  "task_id": "string | null",
  "contract_id": "string | null",
  "chunk_id": "string | null",
  "details": "string"
}
```

### Event Types

**Task events (inherited from tdag):**
```
execution_started       — DAG execution begins
task_started            — A task transitions to in_progress
task_completed          — A task transitions to completed
task_failed             — A task exhausts retries and transitions to failed
task_retried            — A task is retried after a failed attempt
task_blocked            — A task transitions to blocked
task_skipped            — A task is manually skipped
task_waiting_human      — A task transitions to waiting_human
execution_paused        — Full execution paused by operator
execution_resumed       — Full execution resumed
execution_completed     — All tasks settled (completed/failed/skipped)
```

**Contract events (new in taskdagger):**
```
contract_frozen         — A contract transitions from provisional to frozen
contract_broken         — A contract transitions to broken (broken_reason logged in details)
contract_verified       — A contract passes a verification run (not yet frozen)
```

**Chunk events (new in taskdagger):**
```
chunk_build_started     — A chunk transitions from pending to building
chunk_verifying         — A chunk transitions from building to verifying
chunk_verified          — A chunk transitions to verified (both checks passed)
chunk_failed            — A chunk transitions to failed
outputs_exposed         — A verified chunk's outputs are made available to downstream chunks
```

═══════════════════════════════════════════════════════════════

## INITIALIZATION

When starting execution, initialize state from DAG. The DAG is expected to carry:
- `dag["tasks"]` — list of task objects with `id`, `dependencies`, `readiness_mode`, `contract_ids`, `chunk_id`
- `dag["contracts"]` — list of contract objects with `id`, `parties`, `scope`, `chunk_id`
- `dag["chunks"]` — list of chunk objects with `id`, `members`, `boundary_contracts`

```python
def initialize_state(dag: dict, dag_file: str = None) -> dict:
    """Create initial progress state from a taskdagger DAG."""
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()

    # --- Tasks ---
    # Identify root tasks: no dependencies at all
    task_deps = {t["id"]: t.get("dependencies", []) for t in dag["tasks"]}
    root_tasks = {tid for tid, deps in task_deps.items() if not deps}

    tasks = {}
    for task in dag["tasks"]:
        tid = task["id"]
        mode = task.get("readiness_mode", "sequential")
        initial_status = "ready" if tid in root_tasks else "pending"
        tasks[tid] = {
            "status": initial_status,
            "readiness_mode": mode,
            "sequential_ready": tid in root_tasks,
            "parallel_ready": False,  # No contracts frozen yet
            "attempts": 0,
            "max_attempts": task.get("max_attempts", 3),
            "started_at": None,
            "completed_at": None,
            "duration_seconds": None,
            "blocked_by": None,
            "blocked_reason": None,
            "error": None,
            "error_history": [],
            "output_summary": None,
            "artifacts_verified": False,
            "notes": None,
            "chunk_id": task.get("chunk_id", None)
        }

    # --- Contracts ---
    # All contracts start provisional; boundary contracts flagged from DAG
    contracts = {}
    for contract in dag.get("contracts", []):
        cid = contract["id"]
        contracts[cid] = {
            "maturity": "provisional",
            "is_boundary_contract": contract.get("is_boundary_contract", False),
            "frozen_at": None,
            "broken_at": None,
            "broken_reason": None,
            "fixtures_passed": False,
            "stub_generated": False,
            "stub_path": None,
            "provider_task_id": contract.get("provider_task_id", None),
            "consumer_task_ids": contract.get("consumer_task_ids", []),
            "chunk_id": contract.get("chunk_id", None),
            "verification_history": []
        }

    # --- Chunks ---
    # All chunks start pending
    chunks = {}
    for chunk in dag.get("chunks", []):
        cid = chunk["id"]
        member_ids = chunk.get("members", [])
        chunks[cid] = {
            "status": "pending",
            "started_at": None,
            "verified_at": None,
            "failed_at": None,
            "internal_composition_passed": False,
            "boundary_conformance_passed": False,
            "error": None,
            "members_completed": 0,
            "members_total": len(member_ids),
            "outputs_exposed": False,
            "boundary_contract_ids": chunk.get("boundary_contracts", []),
            "member_task_ids": member_ids
        }

    state = {
        "dag_id": dag["epic"]["id"],
        "dag_file": dag_file,
        "schema_version": "taskdagger-1.0",
        "started_at": now,
        "updated_at": now,
        "status": "in_progress",
        "tasks": tasks,
        "contracts": contracts,
        "chunks": chunks,
        "metrics": {},
        "execution_log": [{
            "timestamp": now,
            "event_type": "execution_started",
            "task_id": None,
            "contract_id": None,
            "chunk_id": None,
            "details": (
                f"Beginning DAG execution with {len(tasks)} tasks, "
                f"{len(contracts)} contracts, {len(chunks)} chunks"
            )
        }]
    }

    state["metrics"] = calculate_metrics(state)
    return state
```

═══════════════════════════════════════════════════════════════

## QUERY FUNCTIONS

### Get Ready Tasks (both predicates)

```python
def get_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are ready under either predicate.
    Respects each task's readiness_mode.
    """
    ready = []

    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue

        dag_task = task_map[task_id]
        mode = task_state.get("readiness_mode", "sequential")

        seq_ready = _check_sequential_ready(task_id, dag_task, state)
        par_ready = _check_parallel_ready(task_id, dag_task, state)

        # Update tracked predicate values
        task_state["sequential_ready"] = seq_ready
        task_state["parallel_ready"] = par_ready

        if mode == "sequential" and seq_ready:
            ready.append(task_id)
        elif mode == "parallel" and par_ready:
            ready.append(task_id)
        elif mode == "hybrid" and seq_ready and par_ready:
            ready.append(task_id)

    return ready


def _check_sequential_ready(task_id: str, dag_task: dict, state: dict) -> bool:
    """True if all dependency tasks are completed."""
    return all(
        state["tasks"][dep]["status"] == "completed"
        for dep in dag_task.get("dependencies", [])
    )


def _check_parallel_ready(task_id: str, dag_task: dict, state: dict) -> bool:
    """True if all edge contracts (on incoming edges) are frozen."""
    contract_ids = dag_task.get("contract_ids", [])
    if not contract_ids:
        # No contracts → falls back to sequential readiness
        return _check_sequential_ready(task_id, dag_task, state)
    return all(
        state["contracts"][cid]["maturity"] == "frozen"
        for cid in contract_ids
        if cid in state["contracts"]
    )
```

---

### Get Parallel-Ready Tasks

```python
def get_parallel_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are parallel_ready regardless of readiness_mode.
    Useful for reporting maximum available parallelism.
    """
    ready = []
    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue
        dag_task = task_map[task_id]
        if _check_parallel_ready(task_id, dag_task, state):
            ready.append(task_id)

    return ready
```

---

### Get Verified Chunks

```python
def get_verified_chunks(state: dict) -> list[str]:
    """Return chunk IDs whose status is verified."""
    return [
        cid for cid, cs in state["chunks"].items()
        if cs["status"] == "verified"
    ]
```

---

### Get Blocked Tasks

```python
def get_blocked_tasks(state: dict) -> list[dict]:
    """Return tasks that are blocked and what's blocking them."""
    return [
        {
            "task_id": tid,
            "blocked_by": ts["blocked_by"],
            "blocked_reason": ts.get("blocked_reason")
        }
        for tid, ts in state["tasks"].items()
        if ts["status"] == "blocked"
    ]
```

---

### Get Broken Contracts

```python
def get_broken_contracts(state: dict) -> list[dict]:
    """Return contracts that are broken and why."""
    return [
        {
            "contract_id": cid,
            "broken_at": cs["broken_at"],
            "broken_reason": cs["broken_reason"]
        }
        for cid, cs in state["contracts"].items()
        if cs["maturity"] == "broken"
    ]
```

═══════════════════════════════════════════════════════════════

## UPDATE OPERATIONS

### Mark Task Started

```python
def mark_task_started(state: dict, task_id: str) -> None:
    task = state["tasks"][task_id]
    now = _now()
    task["status"] = "in_progress"
    task["started_at"] = now
    task["attempts"] += 1

    # Transition owning chunk to building if still pending
    if task.get("chunk_id"):
        chunk = state["chunks"].get(task["chunk_id"])
        if chunk and chunk["status"] == "pending":
            chunk["status"] = "building"
            chunk["started_at"] = now
            _log(state, "chunk_build_started", chunk_id=task["chunk_id"],
                 details=f"Chunk building started via task {task_id}")

    _log(state, "task_started", task_id=task_id,
         details=f"Starting attempt {task['attempts']}")
    recalculate_metrics(state)
```

---

### Mark Task Completed

```python
def mark_task_completed(state: dict, task_id: str, dag: dict,
                        output_summary: str = None) -> None:
    task = state["tasks"][task_id]
    now = _now()

    task["status"] = "completed"
    task["completed_at"] = now
    task["artifacts_verified"] = True
    task["output_summary"] = output_summary

    if task["started_at"]:
        task["duration_seconds"] = _elapsed(task["started_at"], now)

    _log(state, "task_completed", task_id=task_id,
         details=output_summary or "Task completed successfully")

    # Update chunk member count; check if chunk is ready to verify
    if task.get("chunk_id"):
        chunk = state["chunks"].get(task["chunk_id"])
        if chunk:
            chunk["members_completed"] += 1
            if chunk["members_completed"] >= chunk["members_total"]:
                chunk["status"] = "verifying"
                _log(state, "chunk_verifying", chunk_id=task["chunk_id"],
                     details=f"All {chunk['members_total']} members completed; running verification")

    # Propagate readiness to dependents
    _update_ready_status(state, task_id, dag)
    recalculate_metrics(state)
```

---

### Mark Task Failed

```python
def mark_task_failed(state: dict, task_id: str, error: str, dag: dict) -> None:
    task = state["tasks"][task_id]
    now = _now()

    task["error_history"].append({
        "attempt": task["attempts"],
        "timestamp": now,
        "error": error,
        "recoverable": task["attempts"] < task["max_attempts"]
    })

    if task["attempts"] >= task["max_attempts"]:
        task["status"] = "failed"
        task["error"] = error
        _propagate_blocked_status(state, task_id, dag)
        _log(state, "task_failed", task_id=task_id,
             details=f"Failed after {task['attempts']} attempts: {error}")

        # Fail owning chunk if no retry path
        if task.get("chunk_id"):
            chunk = state["chunks"].get(task["chunk_id"])
            if chunk and chunk["status"] in ("building", "verifying"):
                chunk["status"] = "failed"
                chunk["failed_at"] = now
                chunk["error"] = f"Member task {task_id} failed: {error}"
                _log(state, "chunk_failed", chunk_id=task["chunk_id"],
                     details=chunk["error"])
    else:
        task["status"] = "ready"
        _log(state, "task_retried", task_id=task_id,
             details=f"Attempt {task['attempts']} failed, will retry: {error}")

    state["updated_at"] = now
    recalculate_metrics(state)
```

---

### Mark Contract Frozen

```python
def mark_contract_frozen(state: dict, contract_id: str, stub_path: str = None) -> None:
    contract = state["contracts"][contract_id]
    now = _now()

    contract["maturity"] = "frozen"
    contract["frozen_at"] = now
    if stub_path:
        contract["stub_generated"] = True
        contract["stub_path"] = stub_path

    contract["verification_history"].append({
        "timestamp": now,
        "result": "passed",
        "strategy": "fixture_validation",
        "details": "Contract frozen after fixtures passed"
    })

    _log(state, "contract_frozen", contract_id=contract_id,
         details=f"Contract {contract_id} frozen. Stub: {stub_path or 'none'}")

    # Re-evaluate parallel_ready for all consumer tasks
    for task_id in contract.get("consumer_task_ids", []):
        task_state = state["tasks"].get(task_id)
        if task_state:
            # parallel_ready is re-evaluated lazily in get_ready_tasks;
            # mark as potentially eligible here so callers know to re-query
            task_state["parallel_ready"] = False  # will be recomputed

    recalculate_metrics(state)
```

---

### Mark Contract Broken

```python
def mark_contract_broken(state: dict, contract_id: str, reason: str, dag: dict) -> None:
    contract = state["contracts"][contract_id]
    now = _now()

    contract["maturity"] = "broken"
    contract["broken_at"] = now
    contract["broken_reason"] = reason

    contract["verification_history"].append({
        "timestamp": now,
        "result": "failed",
        "strategy": "integration_verification",
        "details": reason
    })

    _log(state, "contract_broken", contract_id=contract_id,
         details=f"Contract {contract_id} broken: {reason}")

    # Block all consumer tasks that are pending or ready (parallel mode)
    for task_id in contract.get("consumer_task_ids", []):
        task_state = state["tasks"].get(task_id)
        if task_state and task_state["status"] in ("pending", "ready"):
            mode = task_state.get("readiness_mode", "sequential")
            if mode in ("parallel", "hybrid"):
                task_state["status"] = "blocked"
                task_state["blocked_by"] = contract_id
                task_state["blocked_reason"] = "contract_broken"
                _log(state, "task_blocked", task_id=task_id,
                     details=f"Blocked by broken contract {contract_id}")

    recalculate_metrics(state)
```

---

### Mark Chunk Verified

```python
def mark_chunk_verified(state: dict, chunk_id: str) -> None:
    chunk = state["chunks"][chunk_id]
    now = _now()

    chunk["status"] = "verified"
    chunk["verified_at"] = now
    chunk["internal_composition_passed"] = True
    chunk["boundary_conformance_passed"] = True

    _log(state, "chunk_verified", chunk_id=chunk_id,
         details=f"Chunk {chunk_id} verified: composition and boundary conformance passed")
    recalculate_metrics(state)


def expose_chunk_outputs(state: dict, chunk_id: str) -> None:
    chunk = state["chunks"][chunk_id]
    now = _now()

    if chunk["status"] != "verified":
        raise ValueError(f"Cannot expose outputs of unverified chunk {chunk_id}")

    chunk["outputs_exposed"] = True
    _log(state, "outputs_exposed", chunk_id=chunk_id,
         details=f"Chunk {chunk_id} outputs exposed to downstream consumers")

    state["updated_at"] = now
    recalculate_metrics(state)
```

---

### Recalculate Metrics

```python
def recalculate_metrics(state: dict) -> None:
    tasks = state["tasks"]
    contracts = state["contracts"]
    chunks = state["chunks"]

    # Task counts
    task_by_status = {}
    for ts in tasks.values():
        task_by_status[ts["status"]] = task_by_status.get(ts["status"], 0) + 1
    total_tasks = len(tasks)
    completed_tasks = task_by_status.get("completed", 0)

    # Contract counts
    contract_by_maturity = {"provisional": 0, "frozen": 0, "broken": 0}
    boundary_total = 0
    boundary_frozen = 0
    for cs in contracts.values():
        contract_by_maturity[cs["maturity"]] = contract_by_maturity.get(cs["maturity"], 0) + 1
        if cs.get("is_boundary_contract"):
            boundary_total += 1
            if cs["maturity"] == "frozen":
                boundary_frozen += 1

    # Chunk counts
    chunk_by_status = {}
    for cs in chunks.values():
        chunk_by_status[cs["status"]] = chunk_by_status.get(cs["status"], 0) + 1
    total_chunks = len(chunks)
    verified_chunks = chunk_by_status.get("verified", 0)

    # Parallelism counts
    par_ready = sum(1 for ts in tasks.values() if ts.get("parallel_ready") and ts["status"] == "pending")
    seq_ready = sum(1 for ts in tasks.values() if ts.get("sequential_ready") and ts["status"] == "pending")

    state["metrics"] = {
        "tasks": {
            "total": total_tasks,
            "by_status": task_by_status,
            "completion_percentage": round(completed_tasks / total_tasks * 100, 1) if total_tasks else 0.0,
            "estimated_remaining_tasks": total_tasks - completed_tasks
        },
        "contracts": {
            "total": len(contracts),
            "by_maturity": contract_by_maturity,
            "boundary_contracts_total": boundary_total,
            "boundary_frozen_percentage": round(boundary_frozen / boundary_total * 100, 1) if boundary_total else 0.0
        },
        "chunks": {
            "total": total_chunks,
            "by_status": chunk_by_status,
            "verified_percentage": round(verified_chunks / total_chunks * 100, 1) if total_chunks else 0.0
        },
        "parallelism": {
            "mode": state["metrics"].get("parallelism", {}).get("mode", "sequential"),
            "sequential_ready_count": seq_ready,
            "parallel_ready_count": par_ready,
            "max_theoretical_parallelism": 0,
            "current_parallel_tasks": task_by_status.get("in_progress", 0),
            "max_observed_parallel": max(
                state["metrics"].get("parallelism", {}).get("max_observed_parallel", 0),
                task_by_status.get("in_progress", 0)
            )
        }
    }
    state["updated_at"] = _now()
```

═══════════════════════════════════════════════════════════════

## PERSISTENCE

### Save State

```python
def save_state(state: dict, filepath: str) -> None:
    """Atomically save state to file."""
    import os, json
    temp_path = filepath + ".tmp"
    with open(temp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.rename(temp_path, filepath)  # Atomic on POSIX
```

### Load State

```python
def load_state(filepath: str) -> dict:
    """Load state from file."""
    import json
    with open(filepath) as f:
        return json.load(f)
```

### Resume from Checkpoint

On resume, call `get_ready_tasks(state, dag)` to compute readiness from the saved state. Do not re-initialize; preserved `sequential_ready` / `parallel_ready` values and `verification_history` entries survive across checkpoint boundaries. Re-evaluate predicate values lazily as tasks are dispatched.

═══════════════════════════════════════════════════════════════

## WORKED EXAMPLE: FULL STATE JSON

Scenario: a three-chunk auth service DAG with 6 tasks, 4 contracts (2 boundary), mid-execution snapshot where the auth-token chunk is verified and the downstream notification chunk is building.

```json
{
  "dag_id": "auth-service-v2",
  "dag_file": "./auth_service_dag.json",
  "schema_version": "taskdagger-1.0",
  "started_at": "2026-05-08T09:00:00Z",
  "updated_at": "2026-05-08T11:47:00Z",
  "status": "in_progress",

  "tasks": {
    "(auth).(token).(generate)": {
      "status": "completed",
      "readiness_mode": "sequential",
      "sequential_ready": true,
      "parallel_ready": false,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T09:47:00Z",
      "duration_seconds": 2520,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "generateToken(userId) implemented. Exports typed TokenResult.",
      "artifacts_verified": true,
      "notes": null,
      "chunk_id": "auth-token-chunk"
    },
    "(auth).(token).(validate)": {
      "status": "completed",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T10:10:00Z",
      "duration_seconds": 3900,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "validateToken(token) implemented against generateToken stub. All fixtures pass.",
      "artifacts_verified": true,
      "notes": "Implemented in parallel with generate task using frozen auth-token-interface contract.",
      "chunk_id": "auth-token-chunk"
    },
    "(auth).(session).(create)": {
      "status": "completed",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T10:30:00Z",
      "duration_seconds": 5100,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "createSession() built against token stub. SessionRecord schema conforms to boundary contract.",
      "artifacts_verified": true,
      "notes": null,
      "chunk_id": "auth-token-chunk"
    },
    "(notify).(email).(send-welcome)": {
      "status": "in_progress",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T11:00:00Z",
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": null,
      "chunk_id": "notify-chunk"
    },
    "(notify).(audit).(log-event)": {
      "status": "pending",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 0,
      "max_attempts": 3,
      "started_at": null,
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": null,
      "chunk_id": "notify-chunk"
    },
    "(integration).(verify).(end-to-end)": {
      "status": "pending",
      "readiness_mode": "sequential",
      "sequential_ready": false,
      "parallel_ready": false,
      "attempts": 0,
      "max_attempts": 3,
      "started_at": null,
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": "Integration verification task: runs after notify-chunk verified.",
      "chunk_id": null
    }
  },

  "contracts": {
    "auth-token-interface": {
      "maturity": "frozen",
      "is_boundary_contract": false,
      "frozen_at": "2026-05-08T09:00:30Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/auth_token_stub.py",
      "provider_task_id": "(auth).(token).(generate)",
      "consumer_task_ids": ["(auth).(token).(validate)"],
      "chunk_id": "auth-token-chunk",
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:00:30Z",
          "result": "passed",
          "strategy": "fixture_validation",
          "details": "All 3 fixtures passed. Stub generated at ./stubs/auth_token_stub.py"
        }
      ]
    },
    "session-record-boundary": {
      "maturity": "frozen",
      "is_boundary_contract": true,
      "frozen_at": "2026-05-08T09:01:00Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/session_record_stub.py",
      "provider_task_id": "(auth).(session).(create)",
      "consumer_task_ids": [
        "(notify).(email).(send-welcome)",
        "(notify).(audit).(log-event)"
      ],
      "chunk_id": null,
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:01:00Z",
          "result": "passed",
          "strategy": "schema_validation",
          "details": "SessionRecord schema validated. Boundary contract frozen."
        }
      ]
    },
    "email-service-interface": {
      "maturity": "frozen",
      "is_boundary_contract": false,
      "frozen_at": "2026-05-08T09:01:30Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/email_service_stub.py",
      "provider_task_id": "(notify).(email).(send-welcome)",
      "consumer_task_ids": ["(integration).(verify).(end-to-end)"],
      "chunk_id": "notify-chunk",
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:01:30Z",
          "result": "passed",
          "strategy": "fixture_validation",
          "details": "2 fixtures passed."
        }
      ]
    },
    "audit-log-boundary": {
      "maturity": "provisional",
      "is_boundary_contract": true,
      "frozen_at": null,
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": false,
      "stub_generated": false,
      "stub_path": null,
      "provider_task_id": "(notify).(audit).(log-event)",
      "consumer_task_ids": ["(integration).(verify).(end-to-end)"],
      "chunk_id": null,
      "verification_history": []
    }
  },

  "chunks": {
    "auth-token-chunk": {
      "status": "verified",
      "started_at": "2026-05-08T09:05:00Z",
      "verified_at": "2026-05-08T10:45:00Z",
      "failed_at": null,
      "internal_composition_passed": true,
      "boundary_conformance_passed": true,
      "error": null,
      "members_completed": 3,
      "members_total": 3,
      "outputs_exposed": true,
      "boundary_contract_ids": ["session-record-boundary"],
      "member_task_ids": [
        "(auth).(token).(generate)",
        "(auth).(token).(validate)",
        "(auth).(session).(create)"
      ]
    },
    "notify-chunk": {
      "status": "building",
      "started_at": "2026-05-08T11:00:00Z",
      "verified_at": null,
      "failed_at": null,
      "internal_composition_passed": false,
      "boundary_conformance_passed": false,
      "error": null,
      "members_completed": 0,
      "members_total": 2,
      "outputs_exposed": false,
      "boundary_contract_ids": ["audit-log-boundary"],
      "member_task_ids": [
        "(notify).(email).(send-welcome)",
        "(notify).(audit).(log-event)"
      ]
    }
  },

  "metrics": {
    "tasks": {
      "total": 6,
      "by_status": {
        "completed": 3,
        "in_progress": 1,
        "pending": 2
      },
      "completion_percentage": 50.0,
      "estimated_remaining_tasks": 3
    },
    "contracts": {
      "total": 4,
      "by_maturity": {
        "provisional": 1,
        "frozen": 3,
        "broken": 0
      },
      "boundary_contracts_total": 2,
      "boundary_frozen_percentage": 50.0
    },
    "chunks": {
      "total": 2,
      "by_status": {
        "verified": 1,
        "building": 1
      },
      "verified_percentage": 50.0
    },
    "parallelism": {
      "mode": "parallel",
      "sequential_ready_count": 0,
      "parallel_ready_count": 1,
      "max_theoretical_parallelism": 2,
      "current_parallel_tasks": 1,
      "max_observed_parallel": 3
    }
  },

  "execution_log": [
    {
      "timestamp": "2026-05-08T09:00:00Z",
      "event_type": "execution_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": null,
      "details": "Beginning DAG execution with 6 tasks, 4 contracts, 2 chunks"
    },
    {
      "timestamp": "2026-05-08T09:00:30Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "auth-token-interface",
      "chunk_id": null,
      "details": "Contract auth-token-interface frozen. Stub: ./stubs/auth_token_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:01:00Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "session-record-boundary",
      "chunk_id": null,
      "details": "Contract session-record-boundary frozen. Stub: ./stubs/session_record_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:01:30Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "email-service-interface",
      "chunk_id": null,
      "details": "Contract email-service-interface frozen. Stub: ./stubs/email_service_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(token).(generate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "chunk_build_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk building started via task (auth).(token).(generate)"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(token).(validate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: auth-token-interface frozen)"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(session).(create)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: session-record-boundary frozen)"
    },
    {
      "timestamp": "2026-05-08T09:47:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(token).(generate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "generateToken(userId) implemented. Exports typed TokenResult."
    },
    {
      "timestamp": "2026-05-08T10:10:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(token).(validate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "validateToken(token) implemented. All fixtures pass."
    },
    {
      "timestamp": "2026-05-08T10:30:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(session).(create)",
      "contract_id": null,
      "chunk_id": null,
      "details": "createSession() built. SessionRecord conforms to boundary contract."
    },
    {
      "timestamp": "2026-05-08T10:30:00Z",
      "event_type": "chunk_verifying",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "All 3 members completed; running verification"
    },
    {
      "timestamp": "2026-05-08T10:45:00Z",
      "event_type": "chunk_verified",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk auth-token-chunk verified: composition and boundary conformance passed"
    },
    {
      "timestamp": "2026-05-08T10:46:00Z",
      "event_type": "outputs_exposed",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk auth-token-chunk outputs exposed to downstream consumers"
    },
    {
      "timestamp": "2026-05-08T11:00:00Z",
      "event_type": "task_started",
      "task_id": "(notify).(email).(send-welcome)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: session-record-boundary frozen)"
    },
    {
      "timestamp": "2026-05-08T11:00:00Z",
      "event_type": "chunk_build_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "notify-chunk",
      "details": "Chunk building started via task (notify).(email).(send-welcome)"
    }
  ]
}
```

═══════════════════════════════════════════════════════════════

## JSON SCHEMA (VALIDATION)

For tools that support JSON Schema validation:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["dag_id", "schema_version", "started_at", "status", "tasks", "contracts", "chunks", "metrics"],
  "properties": {
    "dag_id": {"type": "string"},
    "dag_file": {"type": ["string", "null"]},
    "schema_version": {"type": "string", "pattern": "^taskdagger-"},
    "started_at": {"type": "string", "format": "date-time"},
    "updated_at": {"type": "string", "format": "date-time"},
    "status": {"enum": ["in_progress", "completed", "failed", "paused"]},
    "tasks": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["status", "readiness_mode", "attempts"],
        "properties": {
          "status": {"enum": ["pending", "ready", "in_progress", "completed", "failed", "blocked", "skipped", "waiting_human", "partial"]},
          "readiness_mode": {"enum": ["sequential", "parallel", "hybrid"]},
          "sequential_ready": {"type": "boolean"},
          "parallel_ready": {"type": "boolean"},
          "attempts": {"type": "integer", "minimum": 0},
          "max_attempts": {"type": "integer", "minimum": 1},
          "started_at": {"type": ["string", "null"], "format": "date-time"},
          "completed_at": {"type": ["string", "null"], "format": "date-time"},
          "duration_seconds": {"type": ["number", "null"]},
          "blocked_by": {"type": ["string", "null"]},
          "blocked_reason": {"enum": ["dependency_failed", "contract_broken", null]},
          "error": {"type": ["string", "null"]},
          "error_history": {"type": "array"},
          "output_summary": {"type": ["string", "null"]},
          "artifacts_verified": {"type": "boolean"},
          "notes": {"type": ["string", "null"]},
          "chunk_id": {"type": ["string", "null"]}
        }
      }
    },
    "contracts": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["maturity", "is_boundary_contract"],
        "properties": {
          "maturity": {"enum": ["provisional", "frozen", "broken"]},
          "is_boundary_contract": {"type": "boolean"},
          "frozen_at": {"type": ["string", "null"], "format": "date-time"},
          "broken_at": {"type": ["string", "null"], "format": "date-time"},
          "broken_reason": {"type": ["string", "null"]},
          "fixtures_passed": {"type": "boolean"},
          "stub_generated": {"type": "boolean"},
          "stub_path": {"type": ["string", "null"]},
          "provider_task_id": {"type": ["string", "null"]},
          "consumer_task_ids": {"type": "array", "items": {"type": "string"}},
          "chunk_id": {"type": ["string", "null"]},
          "verification_history": {"type": "array"}
        }
      }
    },
    "chunks": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["status", "members_total"],
        "properties": {
          "status": {"enum": ["pending", "building", "verifying", "verified", "failed"]},
          "started_at": {"type": ["string", "null"], "format": "date-time"},
          "verified_at": {"type": ["string", "null"], "format": "date-time"},
          "failed_at": {"type": ["string", "null"], "format": "date-time"},
          "internal_composition_passed": {"type": "boolean"},
          "boundary_conformance_passed": {"type": "boolean"},
          "error": {"type": ["string", "null"]},
          "members_completed": {"type": "integer", "minimum": 0},
          "members_total": {"type": "integer", "minimum": 0},
          "outputs_exposed": {"type": "boolean"},
          "boundary_contract_ids": {"type": "array", "items": {"type": "string"}},
          "member_task_ids": {"type": "array", "items": {"type": "string"}}
        }
      }
    },
    "metrics": {"type": "object"},
    "execution_log": {"type": "array"}
  }
}
```

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `task_dag_orchestrator_v1_3.md` (tdag) | Planning: project → DAG JSON |
| `task_dag_executor_spec.md` (tdag) | Execution: orchestrating task flow |
| `progress_tracking_schema.md` (tdag) | Predecessor schema: task-layer only |
| `progress_tracking_schema.md` (taskdagger) | This document |
| `contracts_spec.md` | Contract definition: fixtures, signatures, stubs |
| `after_action_report_spec.md` | Learning: retrospective analysis |
| `resource_manifest_spec.md` | Configuration: runtime constraints |
| `contract-parallel-analysis.md` | Design rationale for contract-first parallelism |

═══════════════════════════════════════════════════════════════
