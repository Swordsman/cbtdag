# Dragonglass Interface Inventory & Tier Plan

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro)
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Design spec. Ready for cbtdag DAG assembly (Phase 2) in a subsequent session. Dragonglass is a browser-based, Obsidian-compatible knowledge base with a SQLite backend, designed for human+agent shared memory. The Obsidian-compatible core is the priority; blueprint features are post-MVP and may be split into a separate project if they don't slot in cleanly.

---

## Architecture Overview

Three layers: Backend (the engine), Frontend (the browser UI), and Glue (the pipes between them and the project infrastructure). Backend and Frontend are independent build pools gated by the REST API contract.

```
Browser (Frontend) ←→ REST API ←→ Backend (SQLite + vault sync) ←→ Filesystem vault
AI Agent ←→ MCP Server ←→ Backend (same store, different protocol)
```

The Backend exposes two protocols over the same underlying store: REST for browsers/humans, MCP for agents. Both speak to the same `NoteStore`, `LinkIndex`, and `SearchProvider`.

---

## Component Split

### Backend (`dragonglass-core`)

Owns the database, sync layer, API server, MCP server. The authority on vault state.

| # | Interface | Tier |
|---|---|---|
| B1 | SQLite schema — notes | PoC |
| B2 | SQLite schema — tags (normalized) | MVP |
| B3 | SQLite schema — links (wikilink/embed/tag edges) | MVP |
| B4 | FTS5 full-text index | MVP |
| B5 | WAL mode — concurrent read/write | PoC |
| B6 | Revision history per note | Should |
| B7 | `.md` + YAML frontmatter parser/serializer | PoC |
| B8 | `[[wikilinks]]` parser — basic | PoC |
| B9 | `[[wikilinks]]` parser — aliased, heading, block | MVP |
| B10 | `![[embeds]]` resolution | MVP |
| B11 | `.obsidian/` config reader/writer | MVP |
| B12 | `.obsidian/themes/` manifest parser | MVP |
| B13 | `.canvas` format parser/serializer | Nice |
| B14 | Tag parser (`#tag`, `#nested/tag`, frontmatter `tags:`) | MVP |
| B15 | Attachment/asset path resolution | MVP |
| B16 | `GET /api/notes` — list, paginate, filter by tag/date | PoC |
| B17 | `GET /api/notes/{path}` — full note, parsed frontmatter, backlinks | PoC |
| B18 | `PUT /api/notes/{path}` — create/update body + frontmatter | PoC |
| B19 | `DELETE /api/notes/{path}` | MVP |
| B20 | `GET /api/search?q=...` — FTS5, result snippets | PoC |
| B21 | `GET /api/graph` — nodes + edges for D3 | MVP |
| B22 | `GET /api/tags` — all tags with counts | MVP |
| B23 | `GET /api/backlinks/{path}` | MVP |
| B24 | MCP: `search_notes(query, limit)` | MVP |
| B25 | MCP: `read_note(path)` | MVP |
| B26 | MCP: `write_note(path, content, frontmatter)` | MVP |
| B27 | MCP: `list_directory(path)` | MVP |
| B28 | MCP: `get_backlinks(path)` | MVP |
| B29 | MCP: `get_tags()` | MVP |
| B30 | MCP: `batch_write(notes[])` | Should |
| B31 | MCP: `get_graph()` | MVP |
| B32 | Agent attribution on writes (`agent_author`, `modified_by`) | Should |
| B33 | `agent:*` frontmatter namespace | Should |
| B34 | Note advisory locks | Nice |
| B35 | Config file (`dragonglass.toml`) | MVP |
| B36 | Environment variable overrides | MVP |
| B37 | Headless mode (API + MCP only, no frontend served) | Should |
| B38 | SQLite backup/dump | Should |

### Frontend (`dragonglass-ui`)

Browser application. Speaks only REST API. Knows nothing about SQLite, filesystem syncing, or vault formats — receives parsed JSON and sends markdown strings.

| # | Interface | Tier |
|---|---|---|
| F1 | CodeMirror 6 editor with markdown support | PoC |
| F2 | Live preview mode | PoC |
| F3 | Source mode (raw markdown) | MVP |
| F4 | Wikilink autocomplete (`[[` triggers search) | MVP |
| F5 | Tag autocomplete (`#` triggers search) | Should |
| F6 | Properties/frontmatter editing UI | MVP |
| F7 | Slash commands (`/` command palette) | Should |
| F8 | Command palette (`Cmd+P` actions) | MVP |
| F9 | Markdown → HTML (CommonMark + GFM) | PoC |
| F10 | Callouts / admonitions (`> [!note]`) | PoC |
| F11 | Code block syntax highlighting | Should |
| F12 | Mermaid diagram rendering | MVP |
| F13 | Math / LaTeX rendering | Should |
| F14 | Wikilink rendering (clickable links) | PoC |
| F15 | `![[embed]]` rendering (images, transclusion) | Should |
| F16 | Backlinks panel | PoC |
| F17 | Outgoing links panel | Should |
| F18 | Local graph (D3, current note's connections) | MVP |
| F19 | Global graph (all notes, zoomable) | MVP |
| F20 | File explorer (folder tree) | PoC |
| F21 | Tag pane | MVP |
| F22 | Outline (headings from parsed note) | MVP |
| F23 | Quick switcher (`Cmd+O` file search) | MVP |
| F24 | Tab system (multiple open notes) | MVP |
| F25 | Split panes | Should |
| F26 | Full-text search UI | MVP |
| F27 | Tag-filtered search UI | MVP |
| F28 | Regex search toggle | Should |
| F29 | CSS variable system (Obsidian theme compatible) | MVP |
| F30 | Theme loader | MVP |
| F31 | CSS snippet support | Should |
| F32 | Font, accent color, UI density preferences | Should |

### Glue (`dragonglass`)

Transport abstractions, filesystem sync, project infrastructure. The pipes and the scaffolding.

| # | Interface | Tier |
|---|---|---|
| G1 | Project directory structure | PoC |
| G2 | Python package scaffold | PoC |
| G3 | Frontend build pipeline (bundler, static assets) | PoC |
| G4 | Single `dragonglass serve` command | PoC |
| G5 | Dev mode (hot reload, auto-restart) | MVP |
| G6 | Backend unit/integration tests | MVP |
| G7 | Frontend tests (Jest/Vitest) | Should |
| G8 | End-to-end tests (agent writes → human sees) | Should |
| G9 | CI pipeline (lint, test, build) | Should |
| G10 | Docker / container image | Should |
| G11 | Documentation (README, CONTRIBUTING, ARCHITECTURE) | MVP |
| G12 | API documentation (OpenAPI spec) | Should |
| G13 | MCP tool documentation | Should |
| G14 | Changelog, versioning policy | Nice |
| G15 | PR template, issue templates | Nice |
| G16 | Benchmark suite | Thorough |
| G17 | Migration tooling (schema versions) | Thorough |
| G18 | Release automation | Thorough |
| G19 | DB → vault serialization | PoC |
| G20 | Vault → DB ingestion | PoC |
| G21 | Sync scheduler (polling interval, inotify, debounce) | MVP |
| G22 | Import existing Obsidian vault | MVP |
| G23 | Export to vault directory | Should |
| G24 | Export to static HTML | Should |
| G25 | `POST /api/upload` — file attachment | MVP |
| G26 | `GET /assets/{path}` — serve attachments | MVP |
| G27 | MCP protocol bridge | MVP |
| G28 | WSL → Windows browser launch | Should |

### Universal Library Modules Used

Dragonglass implements these categories from the Evolution by Contract registry:

| Category | Implementation | Layer |
|---|---|---|
| Transport | RESTTransport, MCPTransport (future: WSTransport, FUSETransport) | 4 |
| DocumentStore | SQLiteDocumentStore | 1 |
| SearchProvider | FTS5Search (future: HybridSearch) | 2 |
| GraphIndex | SQLiteGraphIndex | 2 |
| BlobStore | FilesystemBlobStore | 1 |
| KVConfig | JSONFileKVConfig + EnvVarConfig (stacked) | 1 |
| EventBus | InProcessEventBus | 3 |
| SyncEngine | BidirectionalSync with LastWriteWins strategy | 3 |
| ChangeDetector | InotifyWatcher / PollingDetector (per-platform) | 3 |
| Cache | LRUCache (frontmatter parse cache), TTLCache (search results) | 0 |
| Serializer | MarkdownSerializer, JSONSerializer, YAMLSerializer | 0 |
| Parser | MarkdownParser, YAMLParser, WikilinkParser | 0 |
| Renderer | GraphRenderer (D3), MermaidBlueprintSerializer (Mermaid export) | 0 |
| Logger | ConsoleLogger (dev), StructuredLogger (prod) | 0 |

---

## Tier Definitions

| Tier | Criterion |
|---|---|
| **PoC** | "Does this idea even work?" Single human + single agent sharing one vault via SQLite. Basic editor, backlinks, file tree. |
| **MVP** | "Someone would actually use this." Vault-compatible — open the same directory in Obsidian Desktop and everything works. Graph view, MCP server, themes, search. |
| **Should** | "This is what makes it better than raw Obsidian for agent use." Concurrent writes, batch ingest, agent attribution, FUSE mount, headless mode, exports. |
| **Nice** | "Polish and power-user features." Regex search, Canvas support, math rendering, PR templates. |
| **Thorough** | "We want the ecosystem to embrace us." Full plugin data preservation, benchmarks, migration tooling, release automation. |

---

## PoC Summary (Minimum Viable Build)

**Backend:** SQLite with WAL mode. NoteStore backed by SQLiteDocumentStore. Basic REST API: list notes, get note, put note, search. Basic MCP: search, read, write. DB ↔ vault sync (write .md files from DB, ingest changes from filesystem). `.md` + YAML frontmatter parsing. Basic `[[wikilinks]]` parsing.

**Frontend:** CodeMirror 6 editor with live preview and markdown rendering. Wikilinks rendered as clickable links. Backlinks panel. File explorer. Full-text search. Callout/admonition rendering.

**Glue:** Single `dragonglass serve` command. Python package scaffold. Frontend build pipeline. DB → vault serialization, vault → DB ingestion.

**What PoC proves:** Concurrent writes work. Agent and human share the same vault without corruption. The Obsidian compatibility layer parses and round-trips correctly.

---

## Deferred to Post-MVP

- Full interactive collaborative blueprint (design/05). May be split into its own project.
- Mermaid blueprint export (design/06). Lightweight enough to slot in earlier if useful during design phase.
- FUSE mount. Valuable but niche — Should tier, not MVP.
- Canvas support. Parsing `.canvas` is MVP-reading; full write support is Nice.
- Plugin data preservation (`.obsidian/community-plugins.json`). Thorough tier.
- Multi-user / auth. Not in scope for initial releases.

---

## Open Questions (for Next Session)

1. **Blueprint as separate project?** The interactive blueprint (design/05) may not slot cleanly into Dragonglass's core. Decision: build Dragonglass core first, evaluate blueprint fit after MVP.
2. **`.canvas` as blueprint format?** The blueprint data model is a superset of `.canvas`. Export to `.canvas` for Obsidian viewing is lossy but useful. Authoritative format is `BlueprintState`.
3. **Layer count configurability.** Layers 0–5 are the default. Projects can override. Not needed for Dragonglass (fits the default perfectly) but should be supported in the universal library.
4. **Runtime health checks.** Spec'd but not in PoC tier. Add when the EventBus and dashboard are in place (post-MVP).

---

> **Next Step:** cbtdag Phase 2 — DAG Assembly. Parse this document into typed contracts on every backend/frontend edge (the REST API), group into parallel build chunks, freeze the contracts, generate work orders.
