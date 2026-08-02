# Mermaid Blueprint Export

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro)
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Design spec. A lightweight, text-based visualization mode for taskdagger blueprints. Complements the full interactive browser renderer. Implemented as a `MermaidSerializer` in the universal library's Serializer category.

---

## Rationale

The interactive blueprint (design/05) requires a browser, WebSocket connection, and a running Dragonglass instance. That's the right tool for active design sessions. But for sharing, embedding, and quick inspection, a Mermaid diagram is:

- **Text** — copy-paste into GitHub issues, READMEs, Slack, Notion, Obsidian, email
- **Ubiquitous** — renders natively on GitHub/GitLab, in Obsidian (built-in), in any markdown viewer, via `mermaid.live`
- **Cheap** — a few hundred bytes vs a browser tab
- **Version-controlled** — diffs cleanly in git, unlike a JSON state dump

It is not a replacement for the interactive blueprint. It is the static, portable, "let me send you a diagram" mode.

---

## Output Format

### Primary: Layered Graph

```mermaid
graph TB
    subgraph L5["Layer 5: Domain"]
        DS["DragonglassServer"]
        NS["NoteStore"]
        LI["LinkIndex"]
    end
    
    subgraph L4["Layer 4: Transport"]
        REST["RESTTransport"]
        MCP["MCPTransport"]
        WS["WSTransport"]
    end
    
    subgraph L3["Layer 3: Events & Sync"]
        EB["EventBus<br/>InProcessEventBus"]
        CD["ChangeDetector<br/>InotifyWatcher"]
        SE["SyncEngine"]
    end
    
    subgraph L2["Layer 2: Indexing"]
        SP["SearchProvider<br/>FTS5Search"]
        GI["GraphIndex<br/>SQLiteGraphIndex"]
    end
    
    subgraph L1["Layer 1: Storage"]
        DocS["DocumentStore<br/>SQLiteDocumentStore"]
        BS["BlobStore<br/>FilesystemBlobStore"]
    end
    
    subgraph L0["Layer 0: Primitives"]
        Ser["Serializer<br/>MarkdownSerializer"]
        Par["Parser<br/>YAMLParser"]
    end
    
    %% Category slots (abstract)
    DocS -.- NS
    GI -.- LI
    SP -.- DocS
    
    %% Data flow
    REST -->|"Request"| DS
    MCP -->|"ToolCall"| DS
    DS -->|"Note"| NS
    NS -->|"ChangeEvent"| EB
    NS -->|"Markdown"| Ser
    CD -->|"FileEvent"| EB
    EB -->|"ChangeEvent"| SE
    SE -->|"Reconcile"| NS
```

**Conventions:**

- **Subgraphs** = layers (L0–L5), named with the layer label
- **Solid rectangles** `[Name]` = concrete implementations. Include the implementation class name in the label when space permits: `SearchProvider<br/>FTS5Search`
- **Dashed edges** `-.-` = abstract category membership. "This implementation satisfies this category." Always labeled with the category name.
- **Solid arrows** `-->` = data flow with type labels: `|"Note"|`, `|"ChangeEvent"|`, `|"SearchQuery"|`
- **Layer subgraphs** use muted fill colors matching the layer scheme: L0=slate, L1=amber, L2=green, L3=blue, L4=purple, L5=red

### Alternate: Category-First View

Same data, organized by category containment rather than layer:

```mermaid
graph LR
    subgraph Cat_Doc["DocumentStore"]
        SQL["SQLiteDocumentStore"]
        Mem["MemoryDocumentStore"]
    end
    
    subgraph Cat_Trans["Transport"]
        REST["RESTTransport"]
        MCP["MCPTransport"]
        WS["WSTransport"]
        FUSE["FUSETransport"]
    end
    
    subgraph Cat_Search["SearchProvider"]
        FTS["FTS5Search"]
        Vec["VectorSearch"]
    end
    
    NoteStore["NoteStore"] -->|"implements"| Cat_Doc
    NoteStore -->|"wraps"| FTS
    DragonglassServer -->|"exposes"| REST
    DragonglassServer -->|"exposes"| MCP
```

Useful for showing the universal library's category implementations, or when the primary question is "what options do we have for SearchProvider?" rather than "how does data flow through the system?"

### Alternate: Contract-Freeze View

Highlights which edges are frozen contracts vs internal connections:

```mermaid
graph TB
    REST ==>|"FROZEN: REST API"| DS
    MCP ==>|"FROZEN: MCP Tools"| DS
    DS -->|"internal"| NS
    NS -->|"internal"| EB
```

Double-line arrows `==>` for frozen contracts, single arrows `-->` for internal connections. This is the view you share with another team to say "these are the edges you cannot change without talking to us."

---

## Serializer Interface

Implements the universal `Serializer` category:

```python
class MermaidBlueprintSerializer:
    """Produces Mermaid graph definitions from BlueprintState."""
    
    MODE_LAYERED = "layered"       # Graph TB, subgraphs = layers
    MODE_CATEGORY = "category"     # Graph LR, subgraphs = categories
    MODE_CONTRACTS = "contracts"   # Highlights frozen contract edges
    
    def serialize(self, state: BlueprintState, mode: str = MODE_LAYERED) -> str:
        """
        Returns a Mermaid graph definition string.
        
        The string is self-contained — paste it into any Mermaid renderer
        and it produces the diagram with no external dependencies.
        """
```

### Usage in taskdagger Pipeline

```
taskdagger design → BlueprintState → MermaidBlueprintSerializer → .md file in design/
```

During the design phase, every committed blueprint state gets an auto-generated Mermaid export written alongside it. The design doc includes the diagram inline. When the human shares the design doc, the diagram travels with it — no separate tool needed.

---

## What the Mermaid Export Does NOT Do

- No animation, no interaction, no zoom, no hover tooltips
- No side-by-side diff (use two separate exports and a visual diff tool)
- No proposal ghosting (the export is always a snapshot of a committed state)
- No real-time updates (it's static text — regenerate after each commit)
- No drill-down into component internals (too much detail for a single diagram; split into focused sub-diagrams if needed)

These are features of the interactive blueprint renderer (design/05), not the Mermaid export. The export is the portable summary, not the design environment.

---

## Implementation Notes

The serializer walks the BlueprintState's components and connections, groups them by layer (for the layered view) or by category (for the category view), and emits Mermaid syntax. The implementation is a single function — maybe 80 lines. It doesn't need to be hypergranular because Mermaid generation is a leaf operation: BlueprintState in, string out, no further composition.

Third-party Mermaid renderers vary slightly in what syntax they accept. The serializer targets the common denominator (GitHub-flavored Mermaid, which is what Obsidian, Notion, and `mermaid.live` all support). No advanced features (no `::: ` classDef syntax, no click handlers, no fontawesome icons). Plain, portable, renders everywhere.

---

> **Related:** `design/05-interactive-collaborative-blueprint.md` — the full interactive renderer this complements. `design/03-transport-congruity-and-hypergranular-composition.md` — the Serializer category this implements.
