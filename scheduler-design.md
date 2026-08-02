# Parallel File Scheduler Design

## What It Is

A Python CLI that orchestrates parallel ds-flash workers against a taskdagger v1.1 DAG with `files[]`. One worker per file, 1:1 ownership, no locking.

## Interface

```
taskdagger-scheduler <dag.json> <trunk.mimepack.md> <output-dir> [--max-parallel N] [--model flash]
```

## Data Flow

```
taskdagger JSON (with files[])
    │
    ├─ files[] → dependency graph (file imports other files)
    ├─ contracts[] → frozen interfaces
    └─ stubs embedded in each file entry
         │
         ▼
   Place stubs at real paths in output-dir
         │
         ▼
   ┌─ LOOP ──────────────────────────────┐
   │  Find ready files (all imports done) │
   │  Spawn ds-flash per ready file       │
   │  Wait for completions                │
   │  Hash check (reject unchanged stubs) │
   │  Update state, cascade readiness     │
   │  Repeat until done or failed         │
   └──────────────────────────────────────┘
```

## Scheduler State

```python
{
  "files": {
    "<file_id>": {
      "status": "pending|building|complete|failed",
      "worker_pid": null,
      "stub_hash": "<sha256 of initial stub>",
      "output_hash": null,
      "started_at": null,
      "completed_at": null,
      "error": null
    }
  },
  "completed": 0,
  "failed": 0,
  "total": N
}
```

Persisted to `<output-dir>/.scheduler-state.json` after every state change (crash recovery).

## Worker Invocation

Each worker gets:
```bash
ds --session <output-dir>/.sessions/<file_id>.jsonl \
   --context <trunk.mimepack.md> \
   --context <output-dir>/.briefs/<file_id>.md \
   -m flash --persist off --max-turns 200 \
   --out <output-dir>/.output/<file_id>.out \
   --think-out <output-dir>/.output/<file_id>.think \
   --usage-out <output-dir>/.output/<file_id>.usage \
   "Implement <file_path> according to the contract below. Write ONLY this file."
```

The per-file brief (`<file_id>.md`) contains:
- The file's contract (exports, fixtures, expected behavior)
- Import stubs for all dependencies (the actual current content of imported files)
- The target file path

## Readiness Predicate

A file is **ready** when:
1. Status is `pending`
2. All files in its `imports[]` have status `complete`

Initial ready set = files with empty imports[] (leaf files, typically stubs-only or no deps).

## Hash Verification

On worker completion:
1. Compute sha256 of the output file
2. Compare against `stub_hash`
3. If identical → mark failed ("worker produced unchanged stub")
4. If different → mark complete, store `output_hash`
5. For each consumer of this file: check if newly ready

## Concurrency

- `--max-parallel` defaults to 4
- Workers managed via `subprocess.Popen` (not asyncio — ds is a subprocess, not a coroutine)
- Main loop polls for completed workers every 2 seconds
- On worker exit code != 0 → mark failed, continue other workers

## Error Handling

- Single file failure does NOT abort the build
- Files that depend on a failed file are marked `blocked` (not `failed`)
- Build completes when: all files complete, or all remaining files are blocked/failed
- Final report shows: completed, failed, blocked counts + error details

## Output Structure

```
output-dir/
├── <actual source files at real paths>
├── .scheduler-state.json
├── .sessions/<file_id>.jsonl
├── .briefs/<file_id>.md
└── .output/<file_id>.{out,think,usage}
```

## Not In Scope

- io-shield / file locking (1:1 ownership eliminates contention)
- Contract verification (scheduler trusts hash check; semantic verification is a future layer)
- Retry logic (fail fast; user can re-run with state recovery)
- Integration with taskdagger-cli.py state (scheduler manages its own state file; can emit taskdagger state transitions later)
