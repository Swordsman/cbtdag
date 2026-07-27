# design/ — cbtdag (taskdagger)

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1

> **Precedence rule:** Newer files take precedence over older files when they conflict.
> If file B's timestamp is newer than file A's, and both address the same topic,
> file B's claims supersede file A's. When in doubt, prefer fresher information
> and/or escalate to orchestrator/user.
>
> **Update policy:** Revisions and updates are primarily added as new files in this
> directory. Avoid rewriting old files unless the old content would be particularly
> confusing, misleading, or dangerous if left un-corrected.

---

## Documents

| # | File | Topic |
|---|---|---|
| 03 | `03-transport-congruity-and-hypergranular-composition.md` | Modular composition principles: transport congruity, hypergranularity, universal library vs domain implementations, swappable categories, abstraction dependency graph |
| 04 | `04-negative-attestation.md` | Supplementary pattern: declaring that a structurally-similar class explicitly does NOT satisfy a category interface. Activation threshold, mechanism, cross-environment congruity. |
| 05 | `05-interactive-collaborative-blueprint.md` | Design concept: live, collaborative system blueprint rendered in the browser, co-manipulated by human and AI in real time via MCP + WebSocket. Data model, MCP tools, WebSocket events, renderer behavior, cbtdag phase integration. |
| 06 | `06-mermaid-blueprint-export.md` | Lightweight Mermaid diagram export for blueprints. Three views: layered, category-first, contract-freeze. Portable, text-based, renders everywhere. Complements the interactive renderer. |
| 07 | `07-dragonglass-interface-inventory.md` | Dragonglass full interface spec: backend (38 items), frontend (32 items), glue (28 items). Tiered PoC/MVP/Should/Nice/Thorough. Universal library module selections. Ready for cbtdag DAG assembly.

*(Numbering starts at 03 because earlier design docs may exist as standalone spec files in the project root — those will be migrated or cross-referenced as needed.)*

## Companion Seed

`references/seed__evolution-by-contract/` — the Evolution by Contract capability category registry. Regenerable companion skill. Contains `SpeaksProtocol` base class, `registry.json` with 17 categories, validation framework. Consulted by cbtdag during design phase to prevent interface drift across projects.
