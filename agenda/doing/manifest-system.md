# Manifest system — .tdagger/manifest/

**Raised:** 2026-09-01 (dogfood session — Type 0 identified the need)
**Claimed:** 2026-09-01 session `claude/dogfood-investigation-7f5uej`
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

**Entries are stubs.** All 139 have correct identity (hash, type, lines) but
TODO summaries, empty connections, empty tags. One exemplar entry exists:
`skill/references/taskd_ZXhlY3V0b3IubWQ.hy` (executor.md) with full schema.

## Remaining

- Populate skeleton entries with real summaries and connections (incremental,
  as files are touched in normal workflow)
- Wire multiedit to update manifest on file operations (the symmetry goal)
- Add manifest to the skill bundle (protocol doc + tooling)

## Partially addresses

- `agenda/to-consider/modularity-and-file-index.md` — proposal (2) is this
- `agenda/to-consider/knowledgebase-mechanism.md` — manifest is substrate
