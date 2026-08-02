# Transport Congruity & Hypergranular Composition

**Created:** 2026-07-26
**Last modified:** 2026-08-02
**Revision:** 2 (added Implementation section per design/09 wash item)
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro); rev 2 by Claude Code
**Session ID:** deepseek-v4-pro-2026-07-26

> **Context:** These principles emerged during the Dragonglass design conversation and apply universally to all projects planned via taskdagger. They extend taskdagger's core insight — contract freezing replaces dependency completion as the readiness gate — to module interface design. The goal is a reusable library of universal abstractions that compounds across projects.

---

## Core Insight

If you design every module boundary as a frozen contract — same signature, same shape, same semantics across categories — you get three compounding effects:

1. **Hypergranularity is free.** More pieces doesn't mean more complexity when every piece has the same interface shape. A ten-module pipeline is easier to reason about than a three-module monolith when every module fits the same mental model.

2. **Swappability is automatic.** If `RESTTransport` and `MCPTransport` and `FUSETransport` all implement the same abstract `Transport` interface, swapping one for another is one line of config. The rest of the system never knows.

3. **Future projects start further along.** Build `DocumentStore`, `GraphIndex`, `SearchProvider`, `SyncEngine` once — as universal interfaces with swappable concrete implementations. Every subsequent project imports them. The library is the compounding asset.

---

## The Hypergranular Rule

> Each module does exactly one kind of operation on exactly one kind of data, and exposes exactly one congruent interface.

**Litmus tests for correct granularity:**

- "Can I describe what this module does in four words?" — Yes → probably right. No → too coarse.
- "Does this module need to know about any other module to do its job?" — Yes → too coupled. No → right.
- "Could I test this module with nothing but its interface and a mock?" — Yes → right. No → too entangled.
- "If I swapped the backing implementation, would any other module notice?" — Yes → leaky abstraction. No → correct.

**Anti-pattern:** A module called `NoteStore` that also handles filesystem watching, wikilink parsing, and attachment resolution. That's four modules wearing a trenchcoat.

**Correct:** `NoteStore` implements `DocumentStore`. It knows how to store and retrieve notes. `WikilinkParser` extracts links from raw markdown. `LinkIndex` stores and queries the link graph. `ChangeDetector` watches the filesystem. They connect through `EventBus`, not through each other.

---

## Transport Congruity

Every "sequential data pipe" in any system reduces to the same abstract shape:

```
start() → accept structured request → route to handler → return structured response
```

All transports should implement the same abstract interface. This makes every transport swappable for every other transport.

### The Abstract Transport Interface

```
Transport:
    start(handler: RequestHandler) → None
    stop() → None
    handle(request: Request) → Response
```

Every concrete transport wraps this:

| Transport | Wire Format | Use Case |
|---|---|---|
| `RESTTransport` | HTTP | Browser, curl, any HTTP client |
| `MCPTransport` | Model Context Protocol | AI agents |
| `WSTransport` | WebSocket | Real-time bidirectional |
| `FUSETransport` | Filesystem operations | File-tool compatibility |
| `StdioTransport` | stdin/stdout | CLI pipe mode, Unix composability |
| `SocketTransport` | Unix domain socket | Local IPC, daemon architectures |

**Congruity is stronger than consistency.** Consistency means they follow similar conventions. Congruity means they satisfy the same contract — anything wired to one can be wired to another without adapter code.

**Why this matters for taskdagger:** during execution, a worker might be configured to talk to Dragonglass via MCP (on a server) or via REST (in a browser dev environment) or via FUSE (in a CI pipeline that only has file access). The worker doesn't know or care which transport it's using. One line of config changes it.

---

## Universal Library vs Domain Implementations

Every module falls into one of two categories.

### Universal (build once, use everywhere)

Abstract interfaces with swappable concrete implementations. No domain knowledge. Reusable across any project.

| Category | Abstract Interface | Concrete Implementations |
|---|---|---|
| **Document Store** | `DocumentStore` — `get(id)`, `put(doc)`, `search(q)`, `list(filter)` | `SQLiteDocumentStore`, `MemoryDocumentStore`, (future: `PostgresDocumentStore`) |
| **Search Provider** | `SearchProvider` — `index(doc)`, `search(q, limit)`, `reindex()` | `FTS5Search`, `VectorSearch`, `HybridSearch(RRF)` |
| **Graph Index** | `GraphIndex` — `add_edge(src, dst, type)`, `backlinks(node)`, `subgraph(node, depth)` | `SQLiteGraphIndex`, `MemoryGraphIndex` |
| **Blob Store** | `BlobStore` — `put(key, bytes)`, `get(key)`, `delete(key)`, `list(prefix)` | `FilesystemBlobStore`, `MemoryBlobStore`, (future: `S3BlobStore`) |
| **Config Store** | `KVConfig` — `get(key)`, `set(key, value)`, `schema()` | `JSONFileKVConfig`, `EnvVarConfig` |
| **Event Bus** | `EventBus` — `publish(topic, payload)`, `subscribe(topic, handler)` | `InProcessEventBus`, (future: `RedisEventBus`) |
| **Sync Engine** | `SyncEngine` — `reconcile(store_a, store_b, strategy)` | (parameterized by `SyncStrategy`) |
| **Sync Strategy** | `SyncStrategy` — `resolve(conflict) → resolution` | `LastWriteWins`, `ThreeWayMerge`, `ManualConflict` |
| **Change Detector** | `ChangeDetector` — `watch(path)`, `on_change(callback)` | `MtimeDetector`, `InotifyWatcher`, `ContentHashDetector`, `PollingDetector` |
| **Cache** | `Cache` — `get(key)`, `set(key, value, ttl)`, `invalidate(key)` | `LRUCache`, `TTLCache`, `NoOpCache` |
| **Queue** | `Queue` — `enqueue(job)`, `dequeue()`, `ack(job)` | `InMemoryQueue`, `SQLiteQueue`, (future: `RedisQueue`) |
| **Serializer** | `Serializer` — `serialize(obj) → bytes`, `deserialize(bytes) → obj` | `JSONSerializer`, `YAMLSerializer`, `MarkdownSerializer`, `HTMLSerializer` |
| **Parser** | `Parser` — `parse(input) → AST` | `MarkdownParser`, `YAMLParser`, `WikilinkParser`, `CanvasJSONParser` |
| **Renderer** | `Renderer` — `render(ast) → DOM/HTML` | `MarkdownRenderer`, `CodeRenderer`, `DiagramRenderer`, `MathRenderer`, `GraphRenderer` |
| **Logger** | `Logger` — `log(level, message, context)` | `ConsoleLogger`, `StructuredLogger(JSON)`, `NoOpLogger` |
| **Metrics** | `Metrics` — `counter(name)`, `gauge(name, value)`, `histogram(name, value)` | `InMemoryMetrics`, `PrometheusMetrics` |

### Domain (build once per project)

Concrete types that implement universal interfaces with project-specific knowledge.

| Implementation | Implements | Domain Knowledge |
|---|---|---|
| `NoteStore` | `SQLiteDocumentStore` | What a note is: frontmatter parsing, wikilink extraction, tag indexing on write |
| `LinkIndex` | `SQLiteGraphIndex` | Wikilinks, embeds, and tags as edge types in a knowledge graph |
| `VaultFS` | (wraps filesystem) | `.obsidian/` directory layout, vault conventions, attachment resolution |
| `ConfigStore` | `JSONFileKVConfig` | `.obsidian/*.json` file schemas and validation |
| `VaultSyncBridge` | `SyncEngine(VaultFS, NoteStore)` | How vault filesystem state maps to database state and back |
| `SyncScheduler` | (uses `EventBus` + `SyncEngine`) | When reconciliation fires, debounce strategy, retry policy |
| `DragonglassServer` | (wires `Transport[]` → services) | Which transports expose which services, startup/shutdown order |

---

## The Abstraction Dependency Graph

Universals form a layered DAG. Domain implementations sit on top.

```
Layer 0: Primitives
    Serializer, Parser, Logger, Metrics, Cache
    (No dependencies — pure functions or simple state)

Layer 1: Storage
    DocumentStore, BlobStore, KVConfig, Queue
    (May depend on Layer 0 for serialization and logging)

Layer 2: Indexing
    SearchProvider, GraphIndex
    (Depends on DocumentStore for data, Serializer for output)

Layer 3: Events & Sync
    EventBus, ChangeDetector, SyncEngine, SyncStrategy
    (Depends on Transport for cross-process, Layer 1 for storage)

Layer 4: Transport
    Transport ← RESTTransport | MCPTransport | WSTransport | FUSETransport | StdioTransport | SocketTransport
    (Depends on Serializer for wire format, Logger for observability)

Layer 5: Domain (project-specific)
    NoteStore, LinkIndex, VaultFS, VaultSyncBridge, DragonglassServer
    (Depends on Layers 0-4)
```

**Rule:** A module at layer N may depend on anything in layers 0 through N-1. It may never depend on anything at layer N (peers) or N+1 (higher layers). This keeps the dependency graph a DAG, which is what makes contract freezing work — you freeze the interface of a lower-layer module, and everything above it can build in parallel.

---

## Applying This to taskdagger Itself

taskdagger's own architecture should follow these principles:

- **Work orders** are serialized via a `Serializer` (currently markdown, but the format is swappable)
- **Worker communication** goes through a `Transport` (currently filesystem + `delegate_task`, could be MCP or HTTP)
- **Contract definitions** are stored in a `DocumentStore` (currently markdown files, could be a database)
- **Task state** is tracked via `KVConfig` or an `EventBus` (currently the orchestrator's in-memory state)
- **After-action reports** are rendered through a `Renderer` (currently markdown, could be HTML dashboards)

Anywhere taskdagger currently hardcodes a format or protocol, it should instead accept a configured implementation of the corresponding universal interface. This is what makes taskdagger portable across execution environments — local filesystem, distributed workers, CI pipelines, agent swarms.

---

## Litmus Tests for Future Modules

When designing any new module for any project, ask:

1. **Category fit:** Does this module belong to an existing swappable category? If not, is there a new category emerging that at least two modules would implement?

2. **Congruity:** If this is a new implementation of an existing category, does it satisfy the exact same interface as all other implementations? Could you swap them with one line of config?

3. **Universal vs domain:** Does this module know about the specific project, or is it generic infrastructure? If generic, it belongs in the universal library. If specific, it implements a universal interface with domain knowledge.

4. **Layer placement:** What layer does this module occupy? Does it only depend on lower layers? If it depends on a peer, the category boundaries are wrong.

5. **Hypergranularity:** Can you describe it in four words? Can you test it with only mocks? If it does two things, split it.

6. **Contract freeze readiness:** Could another team build against this module's interface without seeing the implementation? If yes, it's correctly abstracted. If they'd need to know internal details, the abstraction leaks.

---

## Implementation

Categories are defined as Python classes inheriting from `SpeaksProtocol(ABC)` — see `design/04-negative-attestation.md` for the pattern and `references/seed__evolution-by-contract/speaks_protocol.py` for the implementation. Every category in the universal library is a `SpeaksProtocol` subclass. The authoritative catalog of categories, their abstract methods, and known implementations is `references/seed__evolution-by-contract/registry.json`.

---

> **Precedence:** This document extends taskdagger's core methodology (contract freezing, DAG decomposition, work order packaging) with interface design principles that apply during the design phase — before DAG assembly begins. These principles should be applied to every project planned via taskdagger.
