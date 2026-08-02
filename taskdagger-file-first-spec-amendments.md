# TASKDAGGER FILE-FIRST SPEC AMENDMENTS

**Version:** taskdagger v1.1 (proposed)
**Status:** Draft spec amendment
**Supersedes:** taskdagger v1.0 edge-centric contract model

---

## Preamble

This document defines the amendments to the taskdagger specification to
introduce **file-first contracts** as a first-class concept. These
amendments are additive and backward-compatible: existing DAGs without
a `files[]` section continue to work under the edge-centric model.

---

## Table of Contents

1. [Rationale: The Missing Argument](#1-rationale-the-missing-argument)
2. [files[] Schema](#2-files-schema)
3. [File-Level Contract Format](#3-file-level-contract-format)
4. [File-Level Readiness Predicate](#4-file-level-readiness-predicate)
5. [Hash Verification](#5-hash-verification)
6. [Changes to taskdagger-cli.py](#6-changes-to-taskdagger-clipy)
7. [Changes to Progress Tracking Schema](#7-changes-to-progress-tracking-schema)
8. [Changes to After-Action Reports](#8-changes-to-after-action-reports)
9. [Changes to Resource Manifest](#9-changes-to-resource-manifest)
10. [Changes to Executor Spec](#10-changes-to-executor-spec)
11. [Changes to Orchestrator Spec](#11-changes-to-orchestrator-spec)
12. [Changes to Claude Code Invocation Patterns](#12-changes-to-claude-code-invocation-patterns)
13. [Migration Path](#13-migration-path)

---

## 1. Rationale: The Missing Argument

The analysis in `taskdagger-per-file-protocol-extension.md` made five
arguments for file-first contracts. A sixth argument was missed:

### 1.6 Token Efficiency for AI Builds (The Missing Argument)

**Per-file contexts are dramatically more efficient for LLM-based
build executors.** The reasoning:

**Current (edge-centric) model:**
- Each agent receives a task description that may span 10+ files
- The prompt includes: epic context, queue purpose, task description,
  N contracts (provides + requires), M artifacts, chunk metadata,
  prior outputs from K dependencies
- Token count per agent: 3,000–8,000 tokens (or more for complex tasks)
- LITTLE context reuse across agents: each task has unique shape

**Proposed (file-first) model:**
- Each agent receives a **single file's contract** + trunk context
- The agent loads only: (1) trunk/project description, (2) one file
  contract (exports + fixtures), (3) import stubs for dependencies
- Token count per agent: 800–2,000 tokens
- **Identical prompt structure across all workers** → maximum LLM
  cache hits (System Prompt caching, KV cache reuse)
- No cross-pollination between files → each agent's context is
  hermetically sealed
- Scaling: adding more agents does not increase per-agent context size

This is not a minor optimization. For large builds with 50+ files
executed by AI agents, the token savings from file-first contracts are
the difference between feasible and infeasible.

> **Example**: A 25-task PiscesDB Phase 2 build with 60 source files.
> Edge-centric: 25 agents × 5,000 tokens avg = 125,000 tokens of
> unique context loaded. File-first: 60 agents × 1,200 tokens avg =
> 72,000 tokens. That's 42% less total token consumption, AND each
> agent completes faster because its context is focused.

---

## 2. files[] Schema

### 2.1 Top-Level Addition

A new `files` array at the top level of the DAG JSON, alongside
`tasks`, `contracts`, `chunks`, and `edges`.

**Schema:**

```json
{
  "files": [
    {
      "id": "token-types",
      "path": "src/auth/token/types.ts",
      "description": "Core token type definitions and store interface",
      "file_type": "source",
      "exports": [
        {"symbol": "AuthToken", "kind": "interface"},
        {"symbol": "TokenStore", "kind": "interface"},
        {"symbol": "createToken", "kind": "function"},
        {"symbol": "TokenStatus", "kind": "type"}
      ],
      "imports": [
        {"module": "src/lib/crypto", "symbols": ["sha256", "randomBytes"]},
        {"module": "src/lib/errors", "symbols": ["AppError"]}
      ],
      "owner_task": "(auth).(token).(generate)",
      "consumers": [
        "(auth).(token).(validate)",
        "(api).(middleware).(auth-guard)",
        "(api).(routes).(user)"
      ],
      "contract_id": "contract:token-types",
      "stub_eligible": true,
      "stub_path": ".taskdagger/stubs/token-types.stub.ts",
      "generated": false,
      "binary": false,
      "hash_at_freeze": "sha256:a1b2c3d4..."
    }
  ]
}
```

### 2.2 Field Reference

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | ✓ | Unique kebab-case identifier for this file. Immutable once frozen. |
| `path` | string | ✓ | Filesystem path relative to project root. Canonical path for stubs and real implementations. |
| `description` | string | optional | Prose description of what this file provides. Used when `exports` is empty (e.g., binary files). |
| `file_type` | enum | optional | `source` \| `config` \| `schema` \| `test` \| `doc` \| `binary` \| `generated`. Default: `source`. |
| `exports` | SymbolDef[] | optional | Symbols this file exports. Each symbol: `{ symbol: string, kind: "type" \| "interface" \| "function" \| "class" \| "constant" \| "variable", description?: string }`. |
| `imports` | ImportDef[] | optional | Modules this file imports from. Each import: `{ module: string (file path or package name), symbols: string[] }`. |
| `owner_task` | task ID | ✓ | The task that creates or owns this file. Exactly one owner per file. |
| `consumers` | task ID[] | ✓ | Tasks that import symbols from this file. Used for readiness and blast radius analysis. |
| `contract_id` | contract ID | optional | The contract governing this file's interface. If absent, the file has no frozen interface. |
| `stub_eligible` | boolean | ✓ | Whether a stub can be generated for this file. True for source/schema files, false for binary/generated. |
| `stub_path` | string | optional | Path to the generated stub file. Populated by the stub generator when `stub_eligible` is true. |
| `generated` | boolean | ✓ | True if this file is produced by a build tool (compiled output, bundled JS). Generated files skip stub generation. |
| `binary` | boolean | ✓ | True if this file is binary (images, fonts, compiled binaries). Binary files have no exports. |
| `hash_at_freeze` | string | optional | SHA-256 hash of the file at the time its contract was frozen. Used for integrity verification. |

### 2.3 SymbolDef Object

```json
{
  "symbol": "AuthToken",
  "kind": "interface",
  "description": "OAuth token with expiry and refresh support"
}
```

### 2.4 ImportDef Object

```json
{
  "module": "src/lib/crypto",
  "symbols": ["sha256", "randomBytes"],
  "is_external": false
}
```

When `is_external` is true, the module is a package dependency, not a
project file. External imports are not tracked for readiness.

### 2.5 Invariants

1. Every file has exactly one `owner_task`.
2. Every `owner_task` and every `consumer` task ID must exist in the
   `tasks` array.
3. Every `contract_id` must exist in the `contracts` array.
4. No two files may share the same `path`.
5. No two files may share the same `id`.
6. A file with `generated: true` has `stub_eligible: false`.
7. A file with `binary: true` has `exports: []`.

---

## 3. File-Level Contract Format

### 3.1 New Fields on Contract Objects

Contracts gain two new fields: `file_id` (to link to a file) and an
alternative `signature.exports` format (to describe file-level
interfaces instead of task-level interfaces).

```json
{
  "contracts": [
    {
      "id": "contract:token-types",
      "name": "Token type definitions and store interface",
      "type": "interface",
      "file_id": "token-types",

      "parties": {
        "provider": "(auth).(token).(generate)",
        "consumers": [
          "(auth).(token).(validate)",
          "(api).(middleware).(auth-guard)",
          "(api).(routes).(user)"
        ]
      },

      "definition": {
        "language": "typescript",
        "description": "File token-types.ts exports AuthToken interface, TokenStore interface, and createToken factory function.",
        "signature": {
          "exports": [
            {
              "symbol": "AuthToken",
              "kind": "interface",
              "type": "{ token: string, expiresAt: number, refreshToken: string }"
            },
            {
              "symbol": "TokenStore",
              "kind": "interface",
              "type": "{ getValidToken(userId: string): Promise<string> }"
            },
            {
              "symbol": "createToken",
              "kind": "function",
              "signature": "(userId: string): Promise<AuthToken>"
            }
          ]
        },
        "invariants": [
          "token is never empty string",
          "expiresAt is always in the future at time of issue"
        ],
        "side_effects": [
          "writes to PISCES:node:* on token creation"
        ]
      },

      "maturity": "frozen",
      "scope": "boundary",
      "fixtures": [
        {
          "label": "happy-path-valid-token",
          "input": "createToken('user-1')",
          "expected_output": {
            "token": "eyJhbGci...",
            "expiresAt": 1715184000,
            "refreshToken": "1//abc123"
          }
        },
        {
          "label": "empty-user-id-error",
          "input": "createToken('')",
          "expected_error": { "code": "INVALID_USER_ID", "message": "User ID cannot be empty" }
        }
      ],

      "stub": {
        "generated": true,
        "path": ".taskdagger/stubs/token-types.stub.ts",
        "language": "typescript"
      },

      "verification_strategy": "test_assertion",
      "blocking": true
    }
  ]
}
```

### 3.2 `signature.exports` Format

The `signature.exports` array describes each exported symbol from the
file. This replaces the edge-centric `signature.output` and
`signature.input` fields when `file_id` is set.

Each entry has:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `symbol` | string | ✓ | The exported symbol name |
| `kind` | enum | ✓ | `type` \| `interface` \| `function` \| `class` \| `constant` \|
| `type` | string | optional | Type expression (for types and interfaces) |
| `signature` | string | optional | Function/class signature (for functions and classes) |
| `description` | string | optional | Prose description of what this symbol does |

### 3.3 Backward Compatibility

A contract can have EITHER the old `signature.output`/`signature.input`
format OR the new `signature.exports`/`file_id` format, but not both.

- Edge-centric: `signature: { output: "...", input: "..." }`
- File-centric: `signature: { exports: [...] }` + `file_id: "..."`

The executor detects which format is in use and applies the
appropriate readiness predicate (see §4).

### 3.4 File-Level Fixtures

Fixtures for file-level contracts describe file-level behaviors rather
than task-edge-level behaviors. A fixture `input` is a function call
or usage pattern against the file's exported API, and the
`expected_output` is the expected result.

```
Fixture: "happy-path-valid-token"
  Input:  createToken('user-1')
  Output: { token: "eyJhbGci...", expiresAt: 1715184000, refreshToken: "1//abc123" }
  → Tests that the file's createToken export works correctly

Fixture: "empty-user-id-error"
  Input:  createToken('')
  Error:  { code: "INVALID_USER_ID", message: "User ID cannot be empty" }
  → Tests that the file handles edge cases per its contract
```

---

## 4. File-Level Readiness Predicate

### 4.1 The Predicate

When a DAG has a `files[]` array, the `parallel_ready` predicate
switches from checking edge-level contracts to checking file-level
contracts:

```python
def _check_parallel_ready(task_id, dag_task, state, file_registry):
    """
    A task is parallel_ready when ALL contracts for files it imports
    are frozen. Files it does not import do not block it, even if
    they belong to the same upstream task.
    """
    # Get files this task consumes (imports)
    consumed_file_ids = []
    for f in file_registry:
        if task_id in f.get("consumers", []):
            consumed_file_ids.append(f["id"])

    if not consumed_file_ids:
        # File registry exists but task consumes no files
        # Fall back to dependency completion (sequential readiness)
        return _check_sequential_ready(task_id, dag_task, state)

    # Check each consumed file's contract maturity
    for file_id in consumed_file_ids:
        contract_id = _get_contract_id_for_file(file_id, file_registry)
        if contract_id and state["contracts"][contract_id]["maturity"] != "frozen":
            return False

    return True
```

### 4.2 Key Difference from Edge-Centric

**Edge-centric (current):**
```
Task A produces files F1, F2
Task B imports both F1 and F2
Task B's parallel_ready = contract(A→B) frozen
→ B blocks until BOTH F1 and F2's contract is frozen
```

**File-centric (proposed):**
```
Task A produces files F1, F2
Task B imports F1 only
Task C imports F2 only
B's parallel_ready = contract(F1) frozen
C's parallel_ready = contract(F2) frozen
→ B and C can proceed independently
```

The file-centric model is **strictly more precise**: it never blocks a
task on a file it doesn't need.

### 4.3 Chunk-Level Readiness

Chunk readiness is unaffected: a chunk transitions from `pending` to
`building` when all of its input file contracts (files produced by
other chunks that this chunk's tasks consume) are frozen. This is the
same logic as edge-centric boundary contracts, but derived from file
ownership and consumption rather than from explicitly declared
boundary contracts.

```python
def get_chunk_ready_chunks_file_first(dag, state, file_registry):
    """
    A chunk is chunk_ready when all of its input file contracts
    (files produced by other chunks, consumed by this chunk's tasks)
    are frozen.
    """
    chunk_ready = []

    for chunk in dag["chunks"]:
        chunk_id = chunk["id"]
        chunk_state = state["chunks"][chunk_id]
        if chunk_state["status"] != "pending":
            continue

        member_task_ids = set(chunk.get("members", []))

        # Find files consumed by this chunk's tasks that are
        # produced by tasks in other chunks
        input_file_contracts = []
        for f in file_registry:
            owner_chunk = _get_task_chunk(f["owner_task"], dag)
            if owner_chunk != chunk_id:
                # File is owned by another chunk
                for consumer in f.get("consumers", []):
                    if consumer in member_task_ids:
                        input_file_contracts.append(f["contract_id"])
                        break

        # All input file contracts must be frozen
        all_frozen = all(
            state["contracts"].get(cid, {}).get("maturity") == "frozen"
            for cid in input_file_contracts
            if cid
        )

        if all_frozen:
            chunk_ready.append(chunk_id)

    return chunk_ready
```

### 4.4 Quality Metric (Derived from Files)

The chunk quality metric is computed from file-level data instead of
contract-level data:

```
quality_metric = files_consumed_within_chunk / (files_consumed_within_chunk + files_consumed_across_chunks)
```

Where:
- `files_consumed_within_chunk` = files produced by one of this
  chunk's tasks and consumed by another of this chunk's tasks
- `files_consumed_across_chunks` = files produced by another chunk's
  tasks and consumed by this chunk's tasks (or vice versa)

This is equivalent to the current quality metric (which uses contracts
instead of files) but is derived from file ownership data that the DAG
already specifies.

---

## 5. Hash Verification

### 5.1 Design Rationale

The per-file worker model assigns exactly one worker per file. With 1:1
ownership, there is no contention — no file is ever written by two
workers simultaneously. This eliminates the need for runtime file
locking (io-shield, FileAccessLayer, queue mechanics).

Hash verification remains useful as a **post-completion integrity
check**, but it belongs in the **scheduler**, not in the taskdagger
protocol. The scheduler hashes each file after a worker completes and
compares against `hash_at_freeze` (if present) or records the hash for
downstream consumer readiness checks.

### 5.2 Scheduler Responsibilities

The scheduler (not taskdagger) handles:

1. **Post-completion hash** — SHA-256 the output file when a worker
   reports done. Store in the scheduler's state, not the DAG.
2. **Stub replacement detection** — compare the hash of the new file
   against the stub hash. If identical, the worker produced no real
   implementation (error).
3. **Consumer notification** — when a file's hash is recorded, mark
   it as ready for consumers. Consumers that import this file can now
   be dispatched.

```python
def on_worker_complete(file_id, file_path, scheduler_state):
    """Scheduler-level post-completion hook."""
    new_hash = sha256_file(file_path)
    stub_hash = scheduler_state["files"][file_id].get("stub_hash")

    if stub_hash and new_hash == stub_hash:
        raise BuildError(f"Worker for {file_id} produced unchanged stub")

    scheduler_state["files"][file_id]["hash"] = new_hash
    scheduler_state["files"][file_id]["status"] = "complete"

    for consumer_file_id in scheduler_state["files"][file_id]["consumers"]:
        check_ready(consumer_file_id, scheduler_state)
```

### 5.3 What This Replaces

The following are **not part of the taskdagger v1.1 spec**:

- `FileAccessLayer` (runtime locking abstraction)
- io-shield integration (file-level locking backend)
- Lock queuing, heartbeats, TTLs
- `locking_policy` field on files

These are unnecessary when each file has exactly one owner. If a future
use case requires multi-writer files, locking can be reintroduced as a
scheduler-level concern without changing the taskdagger protocol.

---

## 6. Changes to taskdagger-cli.py

### 6.1 New Commands

The CLI gains a `files` command group and file-level query/mutation
commands:

```bash
# Query commands:
python taskdagger-cli.py files                          # List all files
python taskdagger-cli.py file <file-id>                 # Show file details
python taskdagger-cli.py file-contract <file-id>        # Show file's contract
python taskdagger-cli.py file-status <file-id>          # Show hash/readiness status
python taskdagger-cli.py file-owners <file-id>          # Show tasks that own this file
python taskdagger-cli.py file-consumers <file-id>       # Show tasks consuming this file
python taskdagger-cli.py file-exports <file-id>         # Show exported symbols
python taskdagger-cli.py file-imports <file-id>         # Show imported modules
python taskdagger-cli.py task-files <task-id>           # Show files owned by a task
python taskdagger-cli.py chunk-files <chunk-id>         # Show files owned by chunk's tasks

# Mutation commands:
python taskdagger-cli.py freeze-file-contract <file-id> # Freeze a file's contract
python taskdagger-cli.py break-file-contract <file-id>  # Break a file's contract
python taskdagger-cli.py generate-file-stub <file-id>   # Generate stub for a file
```

### 6.2 Implementation: cmd_files

```python
def cmd_files(dag, state, verbose):
    """List all files with maturity, lock status, export count."""
    file_registry = dag.get("files", [])
    if not file_registry:
        print("No files in this DAG (edge-centric mode)")
        return

    print(f"Files ({len(file_registry)}):")
    for f in file_registry:
        fid = f["id"]
        contract_id = f.get("contract_id")
        maturity = "?"
        if contract_id and state and contract_id in state["contracts"]:
            maturity = state["contracts"][contract_id]["maturity"]

        stub_tag = " stub" if f.get("stub_generated") else ""
        exports = len(f.get("exports", []))

        mat_indicator = {"frozen": "❄", "provisional": "◌", "broken": "✗"}.get(maturity, "?")
        print(f"  {mat_indicator} [{maturity}] {fid}")
        print(f"      path={f['path']} exports={exports}{stub_tag}")

        if verbose:
            owner = f.get("owner_task", "?")
            consumers = f.get("consumers", [])
            print(f"      owner={owner}")
            print(f"      consumers={', '.join(consumers) if consumers else 'none'}")
            if contract_id:
                print(f"      contract={contract_id}")
```

### 6.3 Implementation: cmd_file

```python
def cmd_file(dag, state, file_id, verbose):
    """Show full file details."""
    file_registry = dag.get("files", [])
    file_obj = next((f for f in file_registry if f["id"] == file_id), None)
    if not file_obj:
        sys.exit(f"Error: File not found: {file_id}")

    print(f"ID: {file_id}")
    print(f"Path: {file_obj['path']}")
    print(f"Type: {file_obj.get('file_type', 'source')}")
    print(f"Owner Task: {file_obj['owner_task']}")
    print(f"Consumers ({len(file_obj.get('consumers', []))}): "
          f"{', '.join(file_obj['consumers'])}")
    print(f"Stub Eligible: {file_obj.get('stub_eligible', False)}")
    if file_obj.get("stub_path"):
        print(f"Stub Path: {file_obj['stub_path']}")
    if file_obj.get("contract_id"):
        print(f"Contract: {file_obj['contract_id']}")
        if state and file_obj["contract_id"] in state["contracts"]:
            cs = state["contracts"][file_obj["contract_id"]]
            print(f"  Maturity: {cs['maturity']}")
            if cs.get("frozen_at"):
                print(f"  Frozen At: {cs['frozen_at']}")

    exports = file_obj.get("exports", [])
    print(f"\nExports ({len(exports)}):")
    for ex in exports:
        print(f"  {ex.get('kind', '?')} {ex['symbol']}"
              f"{' — ' + ex.get('description', '') if ex.get('description') else ''}")

    imports = file_obj.get("imports", [])
    if imports:
        print(f"\nImports ({len(imports)}):")
        for imp in imports:
            ext = " [external]" if imp.get("is_external") else ""
            print(f"  from {imp['module']} import {', '.join(imp['symbols'])}{ext}")
```

---

## 7. Changes to Progress Tracking Schema

### 7.1 FileState Object

A new `files` section is added to the progress state, parallel to
`tasks`, `contracts`, and `chunks`:

```json
{
  "files": {
    "token-types": {
      "id": "token-types",
      "contract_maturity": "frozen",
      "stub_generated": true,
      "stub_path": ".taskdagger/stubs/token-types.stub.ts",
      "locked_by": null,
      "locked_at": null,
      "current_hash": "sha256:a1b2c3d4...",
      "last_verified_at": "2026-05-08T10:00:00Z",
      "verifications_passed": 5,
      "verifications_failed": 0,
      "edit_count": 3,
      "edit_history": [
        {
          "agent": "builder-1",
          "started_at": "2026-05-08T09:05:00Z",
          "completed_at": "2026-05-08T09:47:00Z",
          "hash_before": "sha256:0000...",
          "hash_after": "sha256:a1b2c3d4...",
          "status": "completed"
        }
      ]
    }
  }
}
```

### 7.2 FileState Schema

```json
{
  "id": "string — file ID from DAG",
  "contract_maturity": "provisional | frozen | broken",
  "stub_generated": false,
  "stub_path": "string | null",
  "locked_by": "string | null — agent name holding the lock",
  "locked_at": "ISO 8601 | null",
  "current_hash": "string | null — last known SHA-256 hash",
  "last_verified_at": "ISO 8601 | null",
  "verifications_passed": 0,
  "verifications_failed": 0,
  "edit_count": 0,
  "edit_history": [
    {
      "agent": "string",
      "started_at": "ISO 8601",
      "completed_at": "ISO 8601",
      "hash_before": "string | null",
      "hash_after": "string | null",
      "status": "in_progress | completed | failed"
    }
  ]
}
```

### 7.3 Initialization

When initializing state from a DAG with `files[]`:

```python
def initialize_file_state(dag):
    files_state = {}
    for f in dag.get("files", []):
        contract_id = f.get("contract_id")
        contract = None
        if contract_id:
            contract = next(
                (c for c in dag.get("contracts", []) if c["id"] == contract_id),
                None
            )
        files_state[f["id"]] = {
            "id": f["id"],
            "contract_maturity": contract["maturity"] if contract else "provisional",
            "stub_generated": False,
            "stub_path": f.get("stub_path"),
            "locked_by": None,
            "locked_at": None,
            "current_hash": f.get("hash_at_freeze"),
            "last_verified_at": None,
            "verifications_passed": 0,
            "verifications_failed": 0,
            "edit_count": 0,
            "edit_history": []
        }
    return files_state
```

### 7.4 Metrics Additions

The metrics object gains a `files` section:

```json
{
  "files": {
    "total": 0,
    "by_maturity": {
      "provisional": 0,
      "frozen": 0,
      "broken": 0
    },
    "locked_count": 0,
    "stubs_generated": 0,
    "verifications_passed": 0,
    "verifications_failed": 0
  }
}
```

### 7.5 Execution Event Additions

```python
# File events (new in taskdagger v1.1):
file_locked          — A file was locked by an agent
file_unlocked        — A file was unlocked (hash logged)
file_queued          — An agent queued for a locked file
file_verified        — A file passed hash verification
file_hash_mismatch   — A file failed hash verification
file_stub_generated  — A stub file was generated
```

---

## 8. Changes to After-Action Reports

### 8.1 File-Level Metrics

The completion report gains file-level metrics:

```json
{
  "file_metrics": {
    "total_files": 12,
    "files_with_frozen_contracts": 10,
    "files_with_broken_contracts": 1,
    "file_lock_contention": {
      "total_lock_attempts": 45,
      "successful_locks": 42,
      "queue_events": 3,
      "avg_queue_position": 1.3,
      "max_queue_depth": 2
    },
    "file_hash_verification": {
      "verifications_run": 42,
      "passed": 41,
      "failed": 1,
      "failures_by_file": [
        {
          "file_id": "scheduler-loop",
          "failure_count": 1,
          "detected_at": "2026-05-08T11:32:00Z",
          "resolution": "manual re-verify — false positive from build tool cache"
        }
      ]
    },
    "file_contract_accuracy": {
      "contracts_that_held": 10,
      "contracts_requiring_revision": 2,
      "revision_causes": [
        {
          "file_id": "token-types",
          "contract_id": "contract:token-types",
          "cause": "added refreshToken field after downstream chunk needed it",
          "discovered_at": "chunk_verification"
        }
      ]
    },
    "stub_accuracy": {
      "total_stubs_generated": 6,
      "stubs_that_matched": 5,
      "stubs_that_diverged": 1,
      "divergence_details": [
        {
          "file_id": "token-types",
          "contract_id": "contract:token-types",
          "divergence": "stub used integer expiry, real implementation used ISO 8601 string"
        }
      ]
    }
  }
}
```

---

## 9. Changes to Resource Manifest

### 9.1 File Verification Section

The resource manifest gains a `verification` section for scheduler-level
hash checking. No `file_access` or locking config is needed — the
per-file model eliminates contention by design.

```json
{
  "verification": {
    "hash_algorithm": "sha256",
    "on_completion": true,
    "stub_identity_check": true,
    "failure_action": "error"
  }
}
```

| Field | Description |
|-------|-------------|
| `hash_algorithm` | Hash function for file integrity. Default: `sha256`. |
| `on_completion` | Hash each file when its worker completes. Default: `true`. |
| `stub_identity_check` | Reject files identical to their stub (worker did nothing). Default: `true`. |
| `failure_action` | `error` (halt build) or `warn` (log and continue). Default: `error`. |

---

## 10. Changes to Executor Spec

### 10.1 File-First Phase 1

When `files[]` is present, Phase 1 (contract compilation verification)
adds file-level checks:

```python
def run_phase1_file_first(dag, state, mode):
    """Phase 1 with file-level validation."""
    errors = []

    # 1. Validate all file references
    file_registry = dag.get("files", [])
    task_ids = {t["id"] for t in dag["tasks"]}
    contract_ids = {c["id"] for c in dag.get("contracts", [])}

    for f in file_registry:
        if f["owner_task"] not in task_ids:
            errors.append(f"File {f['id']}: owner_task {f['owner_task']} not found")
        for consumer in f.get("consumers", []):
            if consumer not in task_ids:
                errors.append(f"File {f['id']}: consumer {consumer} not found")
        if f.get("contract_id") and f["contract_id"] not in contract_ids:
            errors.append(f"File {f['id']}: contract {f['contract_id']} not found")

    # 2. Validate no duplicate file paths
    paths = [f["path"] for f in file_registry]
    if len(paths) != len(set(paths)):
        errors.append("Duplicate file paths detected")

    # 3. Check boundary file contracts are frozen
    for chunk in dag.get("chunks", []):
        member_ids = set(chunk.get("members", []))
        input_files = [
            f for f in file_registry
            if f["owner_task"] not in member_ids
            and any(c in member_ids for c in f.get("consumers", []))
        ]
        for f in input_files:
            cid = f.get("contract_id")
            if cid:
                contract = next((c for c in dag["contracts"] if c["id"] == cid), {})
                if contract.get("maturity") != "frozen":
                    errors.append(
                        f"Chunk {chunk['id']}: input file {f['id']} contract "
                        f"{cid} is {contract.get('maturity', 'unknown')}, "
                        f"must be frozen"
                    )

    # 4. Generate stubs for all eligible files with frozen contracts
    if mode == "enforced":
        for f in file_registry:
            if f.get("stub_eligible") and not f.get("generated"):
                cid = f.get("contract_id")
                if cid and state["contracts"][cid]["maturity"] == "frozen":
                    if not state["files"][f["id"]]["stub_generated"]:
                        generate_file_stub(f, dag, state)
                        state["files"][f["id"]]["stub_generated"] = True

    if errors:
        return False, errors
    return True, []
```

### 10.2 File-Level Stub Generation

```python
def generate_file_stub(file_obj, dag, state):
    """
    Generate a stub file at the real file path.

    The stub exports the same symbols as the real file, but with
    placeholder implementations that return fixture data.
    """
    contract_id = file_obj["contract_id"]
    contract = next((c for c in dag["contracts"] if c["id"] == contract_id), {})
    fixtures = contract.get("fixtures", [])
    exports = file_obj.get("exports", [])

    stub_path = file_obj.get("stub_path", f".taskdagger/stubs/{file_obj['id']}.stub.ts")
    language = contract.get("definition", {}).get("language", "typescript")

    stub_content = generate_stub_content(exports, fixtures, language, file_obj["id"])
    os.makedirs(os.path.dirname(stub_path), exist_ok=True)
    with open(stub_path, "w") as f:
        f.write(stub_content)

    state["files"][file_obj["id"]]["stub_generated"] = True
    state["files"][file_obj["id"]]["stub_path"] = stub_path

    log(f"Generated stub for {file_obj['id']} at {stub_path}")
```

### 10.3 Agent Context (File-First)

The `build_execution_context` function produces a file-level prompt:

```python
def build_execution_context_file_first(task_id, dag, state, mode):
    """Build context for a single-file editing session."""
    task = get_task_by_id(dag, task_id)
    file_registry = dag.get("files", [])

    # Files this task owns (edits)
    owning_files = [f for f in file_registry if f["owner_task"] == task_id]

    # Files this task consumes (imports)
    consuming_files = [f for f in file_registry if task_id in f.get("consumers", [])]

    # Contracts for files this task produces
    provides_contracts = []
    for f in owning_files:
        if f.get("contract_id"):
            contract = get_contract_by_id(dag, f["contract_id"])
            provides_contracts.append(contract)

    # Stubs for files this task consumes
    requires_stubs = []
    for f in consuming_files:
        stub_entry = {
            "file_id": f["id"],
            "path": f["path"],
            "contract_id": f.get("contract_id"),
        }
        if mode == "enforced" and state["files"].get(f["id"], {}).get("stub_generated"):
            stub_entry["stub_path"] = state["files"][f["id"]]["stub_path"]
            stub_entry["runnable"] = True
        requires_stubs.append(stub_entry)

    return {
        "task_id": task_id,
        "task_name": task["name"],
        "files_to_edit": [f["path"] for f in owning_files],
        "contracts_to_satisfy": provides_contracts,
        "stubs_for_dependencies": requires_stubs,
        "operating_mode": mode,
        "epic": dag["epic"]
    }
```

---

## 11. Changes to Orchestrator Spec

### 11.1 File Decomposition Phase

A new Phase 4.5 is inserted between contract compilation and chunking:

**Phase 4.5: File Decomposition**

After contracts are drafted but before chunking, decompose each task's
`output_artifacts` into individual file entries:

1. For each task, enumerate `output_artifacts` → one file per artifact
2. For each file, identify `exports` from the task description
3. For each file, identify `imports` from `input_artifacts` references
4. Assign file ownership to the producing task
5. Assign consumer tasks by tracing artifact flow
6. Map each file to its contract (one contract per file, or per-file
   subset of the task-level contract)

This is automated when migrating from an existing DAG:

```python
def decompose_into_files(dag):
    """Derive files[] from existing tasks[].output_artifacts."""
    files = []
    for task in dag["tasks"]:
        for artifact in task.get("output_artifacts", []):
            file_id = artifact.replace("/", ".").replace("\\", ".")
            file_id = file_id.replace(".ts", "-ts").replace(".lisp", "-lisp")
            # ... sanitize to kebab-case

            files.append({
                "id": file_id,
                "path": artifact,
                "owner_task": task["id"],
                "consumers": _find_consumers(artifact, dag),
                "exports": _infer_exports(artifact, task),
                "stub_eligible": True,
                "generated": False,
                "binary": False
            })
    return files
```

---

## 12. Changes to Claude Code Invocation Patterns

### 12.1 File-First Prompt Pattern

The agent prompt shrinks dramatically:

```bash
claude -p "
You are editing ONE file: src/auth/token/types.ts

FILE CONTRACT (must satisfy):
  Exports:
    - interface AuthToken { token: string, expiresAt: number, refreshToken: string }
    - interface TokenStore { getValidToken(userId: string): Promise<string> }
    - function createToken(userId: string): Promise<AuthToken>

  Fixtures (must pass):
    - createToken('user-1').token is non-empty string
    - createToken('') throws INVALID_USER_ID

IMPORT STUBS (available, already compiled):
  - src/lib/crypto → exports: sha256, randomBytes
    Stub at: .taskdagger/stubs/crypto.stub.ts
  - src/lib/errors → exports: AppError
    Stub at: .taskdagger/stubs/errors.stub.ts

CHUNK: auth-chunk (building — 3/4 members done)

ACCEPTANCE CRITERIA:
- All interface exports are present and typed
- createToken handles empty user ID
- Tests pass against stubs

You are the sole owner of this file. Edit, verify, then report.
"
```

### 12.2 Token Savings Comparison

| Aspect | Edge-Centric | File-First | Savings |
|--------|-------------|------------|---------|
| Epic context | full | full | 0% |
| Task context | full description | truncated (file focus) | ~40% |
| Contracts | N contracts (provides + requires) | 1 file contract | ~60% |
| Artifacts | M artifacts | stub paths only | ~70% |
| Prior outputs | K dependency outputs | omitted (stubs) | 100% |
| Chunk context | full | truncated | ~50% |
| **Total tokens** | ~5,000 | ~1,200 | **~76%** |

---

## 13. Migration Path

### 13.1 Existing DAGs (No files[])

Full backward compatibility. The executor detects absence of `files[]`
and uses the edge-centric contract model unchanged.

### 13.2 Automatic Migration

The orchestrator can auto-generate `files[]` from an existing DAG:

```
python taskdagger-cli.py migrate-to-files \
  --dag ./dag.json \
  --output ./dag-with-files.json
```

This:
1. Creates one file entry per unique `output_artifacts` path
2. Infers exports from `outputs` and `acceptance_criteria` descriptions
3. Infers imports from `input_artifacts`
4. Maps each edge contract to the appropriate file
5. Preserves all existing task/chunk/contract data

### 13.3 Gradual Adoption

A project can adopt file-first contracts incrementally:
- Add `files[]` for one chunk only (other chunks stay edge-centric)
- The executor uses file-level readiness for tasks in file-first chunks
  and edge-level readiness for others
- Both models coexist in the same DAG

---

## Summary of Files Changed

| Spec File | Changes |
|-----------|---------|
| `contracts_spec.md` | Add `file_id` field, `signature.exports` format |
| `chunks_spec.md` | Add file-derived quality metric, file-based boundary detection |
| `progress_tracking_schema.md` | Add `FileState` object, file metrics, file events |
| `taskdagger_executor_spec.md` | Add file-first Phase 1, file-level stub generation, scheduler hash verification |
| `taskdagger_orchestrator_v1_0.md` | Add Phase 4.5 (file decomposition) |
| `resource_manifest_spec.md` | Add `verification` section (hash-based, no locking) |
| `after_action_report_spec.md` | Add file-level metrics |
| `claude_code_invocation_patterns.md` | Add file-first prompt pattern |
| `taskdagger-cli.py` | Add `files` command group |

---

*End of taskdagger-file-first-spec-amendments.md*
