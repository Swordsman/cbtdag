# Manifest system — .tdagger/manifest/

**Raised:** 2026-09-01 (dogfood session — Type 0 identified the need)
**Claimed:** unclaimed (reclaimed 2026-09-06 — prior session ended, claim stale per agenda rule 3)
**Priority:** P1 — prerequisite for efficient cross-session work

## What

Executable .hy manifest mirroring repo structure under `.tdagger/manifest/`.
One `taskd_<b64>.hy` entry per tracked file. Each entry stores identity
(hash, mtime, type, line count), purpose, structure index, connections
(consumes/consumed-by/related), invariants, conventions, tags, notes.

## Status

**Infrastructure complete.** Root `__init__.hy` with CLI (status/fresh/stale/
json/entry/version/help), `generate_entries.hy` skeleton generator, 18
`__init__.hy` directory files, 139 skeleton entries. Staleness checker works:
`hy .tdagger/manifest/__init__.hy status` reports all 139 entries.

**15 entries populated** (as of 2026-09-01) with full content: structure index,
connections with binding rationale, invariants, tags, notes. Written only from
files whose full text was in context — no summaries from memory.

Populated entries:
- `CLAUDE.md`
- `agenda/to-consider/knowledgebase-mechanism.md`
- `agenda/to-consider/modularity-and-file-index.md`
- `agenda/to-consider/repo-state-convention.md`
- `skill/README.md`, `skill/contributing.md`, `skill/resilience.md`
- `skill/references/executor.md` (exemplar), `executor_impl.md`,
  `design_suite_companion.md`, `parallelism.md`, `build_briefing.md`,
  `worker_autonomy.md`, `drone_execution.md`, `dependency_analysis.md`,
  `distributed_execution.md`, `aar.md`

**124 entries remain as skeletons** with TODO summaries, empty connections.

## Remaining

- Populate skeleton entries with real summaries and connections (incremental,
  as files are touched in normal workflow)
- Wire multiedit to update manifest on file operations (the symmetry goal)
- Add manifest to the skill bundle (protocol doc + tooling)

## Partially addresses

- `agenda/to-consider/modularity-and-file-index.md` — proposal (2) is this
- `agenda/to-consider/knowledgebase-mechanism.md` — manifest is substrate
