# design/ — taskdagger (taskdagger)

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
| 05 | `05-interactive-collaborative-blueprint.md` | Design concept: live, collaborative system blueprint rendered in the browser, co-manipulated by human and AI in real time via MCP + WebSocket. Data model, MCP tools, WebSocket events, renderer behavior, taskdagger phase integration. |
| 06 | `06-mermaid-blueprint-export.md` | Lightweight Mermaid diagram export for blueprints. Three views: layered, category-first, contract-freeze. Portable, text-based, renders everywhere. Complements the interactive renderer. |
| 07 | `07-dragonglass-interface-inventory.md` | **Pointer stub.** Content migrated to the Dragonglass repo (`dragonglass:design/01-interface-inventory.md`) when Dragonglass got its own repository. |
| 08 | `08-open-questions-and-deferred.md` | Items surfaced during context-window wash: validate/health_check rationale, stability tier governance, friction audit remainders, companion skill operational gaps. Applied 2026-08-02 — see doc 10. |
| 09 | `09-wash-pass-2.md` | Wash pass 2 yield: doc cross-reference gaps, companion skill query protocol, batch wiring validator. Applied 2026-08-02 — see doc 10. |
| 10 | `10-wash-patch-application-and-dragonglass-reconciliation.md` | Record of applying the 08/09 patches to the seed and design docs; Dragonglass seed reconciliation outcome (registry diff verdict, G2 contract renegotiation, seed vendoring, wiring_validator bug fix). |

*(Numbering starts at 03 because earlier design docs may exist as standalone spec files in the project root — those will be migrated or cross-referenced as needed.)*

## Companion Seed

`references/seed__evolution-by-contract/` — the Evolution by Contract capability category registry. Regenerable companion skill. Contains `SpeaksProtocol` base class, `registry.json` with 17 categories, validation framework. Consulted by taskdagger during design phase to prevent interface drift across projects.
