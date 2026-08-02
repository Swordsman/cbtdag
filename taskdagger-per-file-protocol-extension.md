# Should Per-File Worker Isolation Be a First-Class taskdagger Concept?

**A critical re-examination of the earlier "semantic specialization" conclusion**

---

## 1. The Original Conclusion Was Wrong

In `per-file-analysis.md`, I concluded that per-file worker isolation "maps
cleanly onto taskdagger without requiring architectural extensions — it is a
semantic specialization." This was a defensive position that protected the
status quo at the cost of missing a genuine architectural insight.

**The core question**: Should taskdagger's contract model be *file-centric*
(contracts describe what a file exports/imports) rather than *edge-centric*
(contracts describe what crosses a task dependency)?

After re-examination: **The file-centric model is more fundamental.** It should
be the core, not a layer on top. The edge-centric model is a derived abstraction
that loses information.

---

## 2. The Argument for File-Centric Contracts

### 2.1 Files Are the Atomic Unit of Software

Every taskdagger task produces files and consumes files. The `output_artifacts` and
`input_artifacts` fields on every task are already file paths. But these fields
are metadata — they carry no contractual weight. The contract lives on the DAG
edge, not on the file.

This is a mismatch. In real software engineering:

- A `.h` file IS a contract (its declarations are the interface)
- A module's `__init__.py` exports IS a contract
- A TypeScript `.d.ts` file IS a contract
- A Protobuf `.proto` file IS a contract

By placing the contract on the edge rather than on the file, taskdagger forces every
consumer of a file to duplicate what that file exports. If three tasks all
import from `token-types.ts`, that file's interface is specified three times
(once per incoming edge contract) instead of once (on the file itself).

**File-centric contracts are more DRY.** They also prevent contract
inconsistencies — every consumer sees the same file-level contract, not a
task-specific re-description.

### 2.2 The Edge Model Loses Granularity

In the current taskdagger model, a task has a single set of `provides` contracts
and a single set of `requires` contracts. If a task produces two files with
very different interfaces (say, a public API module and an internal utility),
both share the same contract specification.

This forces either:
- One very broad contract covering both files (loses precision)
- Breaking the task into two tasks just to separate contracts (adds overhead)

**File-level contracts solve this naturally**: each file has its own contract.
A task that produces three files provides three independent contracts, one per
file. A task that imports from two files requires two independent contracts.

### 2.3 Lock Granularity Matches File Granularity

This is the io-shield insight. If contracts are file-level, then readiness is
also file-level:

```
parallel_ready(task T) ≡
    ∀ file F that T imports :
        contract[F].maturity == "frozen"
```

This is strictly more precise than the current:

```
parallel_ready(task T) ≡
    ∀ contract_id ∈ T.metadata.contracts.requires :
        contracts[contract_id].maturity == "frozen"
```

Because in the current model, if task T depends on task U (which produces files
F1 and F2), and T only needs F1, T still blocks until U's contract covering
BOTH files is frozen. With file-level contracts, T blocks only on F1's
contract.

**Result**: Finer-grained parallelism. Tasks can start sooner because they
aren't blocked on files they don't need.

### 2.4 Stubs Become File-Level Too

Currently, stubs are generated per-contract-ID. A stub is a synthetic
implementation that satisfies a contract. If the contract is file-level, the
stub IS a synthetic version of that file — a minimal file that exports the
right symbols with placeholder implementations.

This is much more natural than the current approach where a stub is an
abstract thing (a magic mock, a fixture file, a type definition) that the
agent must import from a special stub path. With file-level stubs:

- The stub IS a file at the real file path
- The consumer imports from the real path (no path translation)
- When the real implementation is ready, the stub is replaced atomically
- io-shield's lock/unlock mechanism naturally handles the replacement

This eliminates the entire "stub path translation" problem that the current
taskdagger spec wrestles with (see `claude_code_invocation_patterns.md` section on
stub usage patterns).

---

## 3. What Would Need to Change in the Spec

### 3.1 New Top-Level `files` Array

```json
{
  "files": [
    {
      "id": "token-types",
      "path": "src/auth/token/types.ts",
      "exports": [
        {"symbol": "AuthToken", "kind": "type"},
        {"symbol": "TokenStore", "kind": "interface"},
        {"symbol": "createToken", "kind": "function"}
      ],
      "owner_task": "(auth).(token).(generate)",
      "consumers": [
        "(auth).(token).(validate)",
        "(api).(middleware).(auth-guard)"
      ],
      "contract_id": "contract:token-types",
      "stub_eligible": true
    }
  ]
}
```

### 3.2 Contracts Attached to Files, Not Edges

Currently: `contracts` array, each with `from`/`to` task IDs, representing
what crosses a DAG edge.

Proposed change: Contracts are attached to files. A contract describes what a
file exports, not what crosses an edge.

```json
{
  "contracts": [
    {
      "id": "contract:token-types",
      "file_id": "token-types",
      "type": "interface",
      "description": "Token type definitions and store interface",
      "signature": {
        "exports": [
          {"name": "AuthToken", "type": "interface { token: string, expiresAt: number, refreshToken: string }"},
          {"name": "TokenStore", "type": "interface { getValidToken(userId: string): Promise<string> }"},
          {"name": "createToken", "type": "(userId: string): Promise<AuthToken>"}
        ]
      },
      "invariants": [
        "token is never empty string",
        "expiresAt is always in the future at time of issue"
      ],
      "fixtures": [
        {
          "label": "valid-token-happy-path",
          "assert": "createToken('user-1').token is non-empty string",
          "expected": true
        }
      ],
      "maturity": "frozen",
      "scope": "file"
    }
  ]
}
```

Edges still exist (they describe task dependencies), but they no longer carry
contracts. Instead, an edge implicitly means: "the consumer needs the files
that the producer owns."

### 3.3 File-Level Readiness Predicate

The readiness check changes from contract-on-edge to contract-on-file:

```python
def _check_parallel_ready(task_id, dag_task, state, file_registry):
    """
    A task is parallel_ready when ALL contracts for files it imports
    are frozen. Files it does not import do not block it, even if they
    belong to the same upstream task.
    """
    imported_files = get_imported_files(task_id, file_registry)
    for file_id in imported_files:
        contract_id = file_registry[file_id]["contract_id"]
        if state["contracts"][contract_id]["maturity"] != "frozen":
            return False
    return True
```

### 3.4 File Ownership Replaces Task-level `provides`/`requires`

Currently, task metadata has `contracts: { provides: [...], requires: [...] }`.
With file-level contracts, this becomes:

```json
{
  "metadata": {
    "files": {
      "owns": ["token-types", "token-store-impl"],
      "imports": ["crypto-utils", "db-schema"]
    }
  }
}
```

The `owns` list means: this task creates these files. The file's contract is
the task's interface to the world. The `imports` list means: this task reads
these files; their contracts must be frozen before this task can start.

### 3.5 Chunk Model Changes

Chunks still exist, but their relationship to files changes.

Currently: Chunks group tasks. Contracts span chunks (boundary) or stay within
chunks (internal).

Proposed: Chunks group tasks, which implies they own certain files. A chunk's
boundary contracts are the contracts of files that cross chunk lines — files
produced by a task in chunk A and consumed by a task in chunk B.

This is equivalent to the current model but derived from file ownership rather
than from contract scope annotations. The quality metric still works:

```
quality_metric = files_consumed_within_chunk / (files_consumed_within_chunk + files_consumed_across_chunks)
```

### 3.6 Sub-Chunks and Files

Sub-chunks inherit their parent's files. A sub-chunk's boundary contracts are
the files it exports that are consumed by tasks outside the sub-chunk but
inside the parent. Same logic as today, but derived from file-level data.

---

## 4. Would This Subsume or Conflict with Chunks?

### 4.1 It Does Not Subsume Chunks

Files are a finer granularity than tasks (one task produces multiple files).
Chunks are a coarser granularity than tasks (one chunk contains multiple
tasks). These are different levels of abstraction:

```
Chunks  →  coarsest  (parallel build units)
Tasks   →  medium    (units of work)
Files   →  finest    (units of interface and locking)
```

All three coexist. Chunks define the build schedule. Tasks define the work
breakdown. Files define the interface contracts and locking boundaries.

### 4.2 It Does Not Conflict with Chunks

The chunk model is about execution semantics (which groups of tasks run
together and verify together). The file model is about interface semantics
(what each file promises and what actions are safe to perform on it).

These are orthogonal concerns:

| Concern | Chunks address | Files address |
|---------|---------------|---------------|
| Parallel build units | Which tasks build together | Which files can be edited concurrently |
| Interface contracts | Which contracts are boundary vs internal | What each file exports/imports |
| Verification | Chunk-level composition tests | File-level hash verification |
| Stubs | Stubs for cross-chunk contracts | Minimal files at real paths |
| Locking | Chunk-level resource allocation | Per-file io-shield locks |

### 4.3 Potential Tension: Two Grouping Mechanisms

The tension is that both chunks and files provide a grouping mechanism. A task
belongs to a chunk AND owns files. If a task's files are consumed by tasks in
many different chunks, the chunk doesn't actually bound the blast radius at
the file level.

Example:
- Task A (chunk X) produces file F1 and file F2
- Task B (chunk Y) consumes F1 — this is a boundary contract
- Task C (chunk Y) consumes F2 — also a boundary contract

But what if Task B and C are in different chunks? F1 crosses chunk boundary
X→Y, F2 crosses X→Z. Now chunk X has two boundary contracts, and they're to
different downstream chunks. This is exactly the same as the current model —
no new tension.

What if Task A produces 10 files, each consumed by a different chunk? Chunk X's
quality metric drops, same as today. The file model doesn't make this worse.

**Verdict**: No fundamental conflict. File-level contracts are a refinement
within the existing chunk model, not a replacement.

---

## 5. io-shield as a Runtime Primitive

### 5.1 Current Integration (External Tool)

Today, io-shield is called by agents or the executor as an external CLI tool:

```
io-shield lock builder src/auth/token/types.ts
# ... edit file ...
io-shield unlock builder src/auth/token/types.ts
io-shield verify builder src/auth/token/types.ts
```

The executor doesn't know about io-shield. If it's used, it's because the
agent or a wrapper script calls it.

### 5.2 Proposed Integration (Runtime Primitive)

If file-level contracts are first-class, io-shield becomes a **runtime stub
for the executor's file access layer**:

```python
class FileAccessLayer:
    """Runtime layer for file-level operations. Abstracts io-shield."""
    
    def lock(self, agent_name: str, file_path: str, ttl: int = 1800) -> bool:
        """Acquire exclusive write lock on a file."""
        result = subprocess.run(
            ["io-shield", "lock", agent_name, file_path],
            capture_output=True, text=True
        )
        return result.returncode == 0
    
    def unlock(self, agent_name: str, file_path: str) -> bool:
        """Release lock and log hash."""
        result = subprocess.run(
            ["io-shield", "unlock", agent_name, file_path],
            capture_output=True, text=True
        )
        return result.returncode == 0
    
    def queue(self, agent_name: str, file_path: str) -> int:
        """Join wait queue for a locked file. Returns position."""
        result = subprocess.run(
            ["io-shield", "queue", agent_name, file_path],
            capture_output=True, text=True
        )
        return parse_position(result.stdout)
    
    def verify(self, agent_name: str, file_path: str) -> bool:
        """Verify file hash matches last logged hash."""
        result = subprocess.run(
            ["io-shield", "verify", agent_name, file_path],
            capture_output=True, text=True
        )
        return result.returncode == 0
    
    def heartbeat(self, agent_name: str, file_path: str) -> bool:
        """Renew lock to prevent TTL expiry."""
        result = subprocess.run(
            ["io-shield", "heartbeat", agent_name, file_path],
            capture_output=True, text=True
        )
        return result.returncode == 0
```

The executor invokes this layer as part of its pre/post task hooks:

```python
def on_task_start(task_id, dag, state):
    """Before dispatching a task, lock all files it owns."""
    file_registry = dag.get("files", [])
    owning_files = [f for f in file_registry if f["owner_task"] == task_id]
    for f in owning_files:
        file_access.lock(agent_name, f["path"])

def on_task_complete(task_id, dag, state):
    """After task completes, unlock all files, verify hashes."""
    file_registry = dag.get("files", [])
    owning_files = [f for f in file_registry if f["owner_task"] == task_id]
    for f in owning_files:
        file_access.verify(agent_name, f["path"])
        file_access.unlock(agent_name, f["path"])
```

The key distinction: io-shield is no longer an optional external tool that
agents must remember to call. It's the **default file access mechanism** that
the executor uses to ensure mutual exclusion on file writes.

### 5.3 io-shield as a Pluggable Backend

Making file-level operations a runtime primitive doesn't mean io-shield is
hardcoded. The `FileAccessLayer` can have multiple backends:

```python
class FileAccessLayer:
    def __init__(self, backend="io-shield"):
        if backend == "io-shield":
            self.impl = IOShieldBackend()
        elif backend == "noop":
            self.impl = NoopBackend()  # No locking (spec-only mode)
        elif backend == "git-lock":
            self.impl = GitLockBackend()  # Git LFS-style locks
    
    def lock(self, agent, path):
        return self.impl.lock(agent, path)
```

This keeps the protocol backend-agnostic while standardizing the behavior.

---

## 6. Schema Changes: Minimal Delta

### 6.1 Additions to the DAG Schema

```
files[]          — NEW top-level array (optional)
  file.id        — unique file identifier
  file.path      — filesystem path relative to project root
  file.exports   — list of exported symbols (types, functions, interfaces)
  file.owner_task — task ID that produces this file
  file.consumers — list of task IDs that import this file
  file.contract_id — contract ID governing this file's interface
  file.stub_eligible — boolean, can a stub be generated for this file

contracts[].file_id — NEW field linking contract to file (optional)
contracts[].signature.exports — NEW field describing file-level exports

tasks[].metadata.files — REPLACES tasks[].metadata.contracts
  task.owns    — list of file IDs this task produces
  task.imports — list of file IDs this task consumes
```

### 6.2 No Breaking Changes

The file-level fields are **additive**. Existing edge-level contracts still
work. A project can use either model or both:

- **Edge-only** (current default): contracts describe task→task interfaces,
  no files array needed
- **File-only** (new): contracts describe file interfaces, edges exist for
  dependency ordering only
- **Hybrid** (both): contracts on edges for coarse-grained interfaces, file
  contracts for fine-grained interfaces

### 6.3 Migration Path

Existing DAGs migrate automatically: the orchestrator infers file contracts
from each task's `output_artifacts` and `input_artifacts`. Each artifact path
becomes a file entry. Each edge's contract is split into file-level contracts
based on which artifacts cross which edges.

---

## 7. Backward Compatibility and Graceful Degradation

### 7.1 Projects That Don't Use File-Level Contracts

If a project has no `files` array, the executor falls back to the current
edge-based contract model. No behavior changes. No migration needed.

### 7.2 Projects That Use File-Level Contracts Selectively

A project can declare files for some tasks and not others. The executor uses
file-level readiness for tasks that have `metadata.files.imports` and
edge-level readiness for tasks that don't. Both models coexist.

### 7.3 Projects That Don't Use io-shield

If file-level contracts are used but no io-shield backend is configured, the
`FileAccessLayer` uses the `noop` backend — no locking occurs. Contracts are
still honored (readiness checks still happen), but concurrent file access is
not prevented. This is acceptable for `spec-only` mode.

---

## 8. Edge Cases and Risks

### 8.1 Files Produced by Multiple Tasks

What if two tasks produce the same file? This is disallowed — every file has
exactly one `owner_task`. If two tasks need to write to the same file, they
should be merged into one task, or one task should produce the file and the
other should patch it (with explicit coordination).

### 8.2 Files Consumed Before They Exist

A file's contract can be frozen before the file exists (that's the point of
stubs). But what about hash verification? If the file doesn't exist yet,
io-shield `verify` will fail. The executor handles this by skipping hash
verification for non-existent files (they'll be verified on first write).

### 8.3 Generated Files

Some files are generated by build tools (compiled output, bundled JS, CSS).
These should not have file-level contracts because their interface is derived
from their source files. The `contract_id` field is optional — generated files
can be listed in `files[]` without contracts.

### 8.4 Binary Files

Binary files (images, fonts, compiled binaries) don't have exports in the
symbol sense. They should have `type: "binary"` in their file entry and are
excluded from stub generation.

### 8.5 File Dependency Cycles

A file cannot depend on itself (directly or transitively through imports).
This is equivalent to the current cycle restriction on tasks, but enforced at
the file level. The cycle detection algorithm needs to check the file import
graph in addition to the task dependency graph.

---

## 9. Addressing the Original "Rejected Approaches" Section

The taskdagger spec has a prominent "Rejected Approaches" section that explicitly
rejects several ideas. Let me check whether file-first contracts would
contradict any of these:

### ❌ REJECTED: Contracts as Optional Adjuncts to tdag

> Make contracts optional annotations on edges with no effect on readiness.

This rejection is about contracts not gating readiness. File-first contracts
DO gate readiness (the readiness predicate checks file contract maturity).
**No conflict.**

### ❌ REJECTED: Contracts as Code (Schema-First)

> Embed TypeScript interfaces, JSON Schema, or Protobuf in the DAG JSON.

File-first contracts use domain-language type signatures (same as the current
spec), not code. The `signature.exports` field uses the same language-agnostic
domain notation. **No conflict.**

### ❌ REJECTED: One Chunk Per Task

> Every task is its own chunk, maximizing granularity.

File-first contracts don't affect chunking at all. They're a refinement of
contracts, not chunks. **No conflict.**

### ❌ REJECTED: Automatic Contract Freezing

> Auto-freeze contracts that pass consistency checks without human review.

File-first contracts still require the same freeze preconditions (fixtures,
consistency checks, sign-off). **No conflict.**

### ❌ REJECTED: Numeric Contract IDs

> Use numeric IDs for contracts.

File-first contracts use file-path-based IDs (e.g., `contract:token-types`),
which are human-readable and self-documenting. **No conflict.**

### ❌ REJECTED: Merging Chunks and Queues into One Concept

> Queues *are* chunks — remove the separate `chunks` array.

File-first contracts keep chunks separate. **No conflict.**

### ❌ REJECTED: Requiring All Contracts Frozen Before Any Chunk Begins

> All contracts must be frozen before any chunk can start.

File-first contracts follow the same scope rules: boundary contracts must be
frozen before consuming chunks start; internal contracts can remain
provisional. **No conflict.**

### ❌ REJECTED: Embedding Resource Constraints in Contract Schema

> Don't put rate limits, secrets, or human gates in contracts.

This is the most relevant rejection. io-shield's lock/unlock/heartbeat/verify
operations are fundamentally about resource constraints (exclusive access to
a file). Is file locking a "resource constraint" that should be kept out of
the core schema?

**Answer**: File locking is different from API rate limits and secrets because
it is a **coordination primitive** directly tied to the contract model. Rate
limits are deployment-specific (production has stricter limits than
development). File locking is invariant: a file cannot be safely written by
two agents simultaneously regardless of environment. File locking is a
semantic necessity for correctness, not a resource optimization.

However, *which* locking backend is used IS deployment-specific (io-shield
in production, noop in development). The schema should specify the *policy*
(exclusive write access required) not the *implementation* (io-shield).

**Resolution**: The core schema gains a `locking_policy` field on files
(`none` | `exclusive` | `shared`). The executor maps this to a backend. The
io-shield backend is one possible implementation, not baked into the schema.

---

## 10. The Revised Architecture

### Where File-Level Concepts Belong

```
┌─────────────────────────────────────────────────────────────────┐
│                   TASKDAGGER CORE PROTOCOL                           │
├─────────────────────────────────────────────────────────────────┤
│  tasks[]        — Units of work                                  │
│  contracts[]    — Interface specifications (file-level or edge)  │
│  chunks[]       — Parallel build units                           │
│  files[]        — File registry (NEW, optional)                  │
│  edges[]        — Task dependency graph                          │
│  artifacts[]    — File metadata                                  │
├─────────────────────────────────────────────────────────────────┤
│                   RUNTIME LAYER                                   │
├─────────────────────────────────────────────────────────────────┤
│  FileAccessLayer — Lock/unlock/verify/queue operations           │
│    ├─ io-shield backend (default for production)                 │
│    ├─ git-lock backend (alternative for git-centric projects)    │
│    └─ noop backend (default for spec-only/development)           │
│                                                                  │
│  ChunkScheduler  — Chunk state machine, concurrency limiting     │
│                                                                  │
│  FixtureRunner   — Contract fixture test execution              │
└─────────────────────────────────────────────────────────────────┘
```

### What Changes in Each Spec Document

| Spec | Change |
|------|--------|
| `contracts_spec.md` | Add `file_id` field to contracts. Allow `signature.exports` format. |
| `chunks_spec.md` | No change — chunk model is unchanged. |
| `progress_tracking_schema.md` | Add `FileState` object (parallel to `TaskState`, `ContractState`, `ChunkState`). Add `file_access` metrics. |
| `taskdagger_executor_spec.md` | Add `FileAccessLayer` section. Add file locking to pre/post task hooks. Add file hash verification to chunk verification. |
| `resource_manifest_spec.md` | Add `file_access.backend` configuration. Add `file_access.backends.io_shield` settings (TTL, heartbeat interval). |
| `taskdagger-cli.py` | Add `files` command group. Add `file <file-id>`, `file-contract <file-id>`, `file-lock <file-id>`, `file-status`. |
| `after_action_report_spec.md` | Add file-level metrics (file lock contention, file hash verification failures, file contract accuracy). |
| `claude_code_invocation_patterns.md` | Add file-level prompt patterns. The agent sees file contracts instead of edge contracts. |

---

## 11. Conclusion

### The Honest Assessment

**The file-first model SHOULD be a first-class concept in the taskdagger protocol,
not a semantic specialization layered on top.**

The reasons:

1. **Files are the natural unit of interface.** Every software project has
   files. Every file has an interface (its exports). Placing contracts on
   files rather than edges aligns taskdagger with how software actually works.

2. **File-level readiness is strictly more precise.** A task waiting on an
   upstream task that produces five files shouldn't block on all five if it
   only needs one. File-level contracts enable this precision.

3. **Stubs at file paths eliminate path translation.** The current stub
   model requires consumers to import from special stub paths, then switch
   to real paths later. File-level stubs ARE at the real paths — no
   translation needed.

4. **File locking is a coordination primitive, not a resource constraint.**
   Unlike rate limits or secrets, file locking is invariant across
   environments and directly tied to correctness. It belongs in the core
   protocol as a policy, though the backend implementation is pluggable.

5. **The delta to the schema is minimal.** Adding a `files[]` array with
   `owner_task`, `consumers`, and `contract_id` fields is a small addition.
   No breaking changes. Full backward compatibility.

6. **No conflict with the chunk model.** Files, tasks, and chunks are
   different levels of abstraction that coexist naturally. Files don't
   subsume chunks or conflict with them.

### What I Got Wrong in per-file-analysis.md

| Wrong Claim | Correction |
|-------------|------------|
| "Maps naturally as a semantic specialization" | It maps naturally as a core concept. The semantic specialization framing undersells its generality. |
| "Does not need architectural extension" | It needs a small architectural extension (the `files[]` array and file-level readiness). But the extension is minimal and backward-compatible. |
| "io-shield is an external tool layered on top" | io-shield should be a default backend for the runtime's file access layer. Its operations (lock/unlock/verify/queue/heartbeat) define the interface that any file access backend must implement. |
| "File contracts are internal contracts within the chunk" | This was correct for chunk-internal files but missed the larger point: file-level contracts should replace edge-level contracts entirely, not be nested within them. |

### Summary

```
Before (edge-centric):                   After (file-centric):
─────────────────────────                ────────────────────────

Task A ──contract──▶ Task B              Task A owns file F1
  produces file F1                         F1 has contract C1
  produces file F2                       Task B imports F1
                                           B's readiness checks C1
Task B ──consumes F1,F2 ──▶
  readiness checks contract on
  edge A→B (covers both F1,F2)           io-shield locks F1 during
                                           Task A execution
io-shield is optional, external           io-shield is default runtime
```

The file-first model is simpler, more precise, and more aligned with how
software is actually built. It should be added to the core protocol as an
optional but first-class concept, with full backward compatibility and a
pluggable file access backend (io-shield being the default for production).
