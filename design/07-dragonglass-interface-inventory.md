# Dragonglass Interface Inventory & Tier Plan

**Created:** 2026-07-26
**Last modified:** 2026-08-02
**Revision:** 2 (content migrated; this file is now a pointer)
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro); rev 2 by Claude Code
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Migrated. This document's full content now lives in the Dragonglass repository as `design/01-interface-inventory.md` (github.com/swordsman/dragonglass). It was originally authored here because the Dragonglass design session ran inside the taskdagger project before Dragonglass had its own repository.

---

## Where It Went

| What | Where |
|---|---|
| The full interface inventory (98 items: Backend 38, Frontend 32, Glue 28; tiered PoC/MVP/Should/Nice/Thorough) | `dragonglass:design/01-interface-inventory.md` |
| The assembled DAG built from it (98 tasks, 63 contracts, 7 chunks) | `dragonglass:dag.json` + `dragonglass:work_orders/` |
| Assembly decisions and validation record | `dragonglass:dag-assembly-notes.md` |

The EBC category registry the inventory consults remains here at `references/seed__evolution-by-contract/registry.json` (also vendored into the Dragonglass repo at the same relative path, so its build is self-contained).

Per this directory's precedence rule, the copy in the Dragonglass repository is the live document; anything that conflicts with this stub supersedes it.
