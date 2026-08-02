---
name: evolution-by-contract
description: "Registry of swappable capability categories with frozen interfaces. Tracks abstract protocols, their canonical method signatures, known implementations, and validation suites. Consulted by taskdagger during the design phase to prevent interface drift across sessions and projects. Use when the design phase asks 'what category handles this?' or when selecting an implementation for a component."
version: 1.1.0
author: taskdagger seed
license: MIT
metadata:
  hermes:
    tags: [design, contracts, interfaces, registry, taskdagger, composition]
    category: software-development
    related_skills: [taskdagger]
    stability: evolving
---

# Evolution by Contract

Tracks swappable capability categories — abstract interfaces with frozen method signatures — so that every project built with taskdagger uses the same shapes for the same concepts.

**Core premise:** If two sessions define `DocumentStore` differently, their implementations can't compose. This registry prevents that by being the single source of truth for what each category *is*.

## When This Skill Activates

- taskdagger design phase: "this component needs search — what categories handle that?"
- Selecting an implementation: "we need a DocumentStore. What implementations exist and what are their tradeoffs?"
- Adding a new category: "this concept doesn't exist in the registry yet. Let's define it."
- Merging registries: "another project has categories we don't. Let's reconcile."

## How It Works

The registry (`registry.json`) is the data. The skill provides the tools to read, write, and validate against it.

```
taskdagger design phase
    ↓
"what category handles search?"
    ↓
consult registry → SearchProvider {search(), index(), reindex()}
    ↓
"what implementations exist?"
    ↓
→ FTS5Search (local, zero-config, SQLite-backed)
→ VectorSearch (semantic, needs embedding model)
→ HybridSearch (both, needs both backends)
    ↓
select, wire, validate
```

## Registry Schema

Each category entry:

```json
{
  "name": "SearchProvider",
  "layer": 2,
  "stability": "stable",
  "description": "Full-text or semantic search over document corpora",
  "abstract_methods": [
    {
      "name": "search",
      "signature": "(query: str, limit: int = 20) -> SearchResult",
      "description": "Execute a search query and return ranked results"
    }
  ],
  "known_implementations": [
    {
      "name": "FTS5Search",
      "language": "python",
      "description": "SQLite FTS5-backed full-text search. Zero config.",
      "tradeoffs": "Fast, no dependencies. No semantic understanding. CJK needs tokenizer."
    }
  ],
  "validate_suite": ["search_returns_searchresult", "empty_search_doesnt_crash"],
  "notes": "SearchResult must expose .items (list) and .total_count (int)."
}
```

## Core Operations

### 1. Lookup

Find a category by name or by capability need:

```
"we need full-text search" → search registry descriptions → SearchProvider
"we need request/response pipes" → search → Transport
```

**Query protocol:**
1. Search `registry.json` category `description` fields for keywords matching the capability need. FTS5 or simple substring match.
2. Filter by `layer` if the context implies a layer constraint (e.g., "we need storage" → filter to Layer 1).
3. Present matching categories with their stability tier and one-line summary.
4. If exactly one match, proceed to implementation selection. If multiple, ask the human to disambiguate. If zero, propose adding a new category (Operation 4).
5. Log the consultation: which need was queried, which category was selected, timestamp.

### 2. Select Implementation

Given a category, list known implementations with tradeoffs. The design phase picks one. If the project needs a new implementation, add it to the registry.

### 3. Validate Selection

Confirm that a selected implementation actually satisfies the category's abstract methods and passes the validation suite. Uses the wiring validator from `speaks_protocol.py`.

### 4. Add Category

When a genuinely new capability emerges that doesn't fit any existing category:
- Define abstract methods
- Assign a layer
- Set stability to "experimental"
- Add at least one known implementation
- Bump the registry version

### 5. Merge Registries

When two instances of the registry have diverged:
- Same category, same interface, different implementations → adopt both
- Same category, different interface → conflict (flag for human resolution)
- New category not present locally → adopt
- Category present locally, deleted remotely → flag (don't auto-delete)

## Stability Tier Governance

- **Stable:** Interface frozen. Breaking changes require major version bump + migration guide. Only the registry maintainer can promote a category to stable, and only after it has been `evolving` for at least one full project lifecycle.
- **Evolving:** New methods may be added. Existing methods will not be removed or have their signatures changed without a migration path. Consumers should pin to a minor version.
- **Experimental:** Interface may change or be removed. No migration guarantees. Consumers accept the risk.

## Supported Categories (Initial Seed)

| Category | Layer | Stability | Abstract Methods |
|---|---|---|---|
| Transport | 4 | stable | `start(handler)`, `stop()`, `handle(request) → Response` |
| DocumentStore | 1 | stable | `get(id)`, `put(doc)`, `search(query, limit)`, `list(filter)` |
| SearchProvider | 2 | stable | `index(doc)`, `search(query, limit)`, `reindex()` |
| GraphIndex | 2 | stable | `add_edge(src, dst, type)`, `backlinks(node)`, `subgraph(node, depth)` |
| BlobStore | 1 | stable | `put(key, bytes)`, `get(key)`, `delete(key)`, `list(prefix)` |
| KVConfig | 1 | stable | `get(key)`, `set(key, value)`, `schema()` |
| EventBus | 3 | stable | `publish(topic, payload)`, `subscribe(topic, handler)` |
| SyncEngine | 3 | evolving | `reconcile(store_a, store_b, strategy)` |
| SyncStrategy | 3 | stable | `resolve(conflict) → resolution` |
| ChangeDetector | 3 | stable | `watch(path)`, `on_change(callback)` |
| Cache | 0 | stable | `get(key)`, `set(key, value, ttl)`, `invalidate(key)` |
| Queue | 1 | evolving | `enqueue(job)`, `dequeue()`, `ack(job)` |
| Serializer | 0 | stable | `serialize(obj) → bytes`, `deserialize(bytes) → obj` |
| Parser | 0 | stable | `parse(input) → AST` |
| Renderer | 0 | evolving | `render(ast) → DOM/HTML` |
| Logger | 0 | stable | `log(level, message, context)` |
| Metrics | 0 | evolving | `counter(name)`, `gauge(name, value)`, `histogram(name, value)` |

Full method signatures, known implementations, and validation suites are in `registry.json`.

## SpeaksProtocol Base Class

`speaks_protocol.py` provides the foundation for all category interfaces:

- `SpeaksProtocol(ABC)` — base class with `validate()`, `health_check()`, `reject()`, `is_rejected()`
- `ValidationReport` — named check results with pass/fail/error
- `HealthReport` — operational status and diagnostics
- `wiring_validator(component, expected_type)` — startup validation
- `batch_wiring_validator(components)` — validate many components at once; collects all errors into one `WiringError`

Every category in the registry has a corresponding class that inherits from `SpeaksProtocol`.

### Validate vs Health Check

`validate()` and `health_check()` are deliberately separate:

- `validate()` = structural: "am I correctly built?" (abstract methods implemented, round-trip tests pass). Runs once at wiring time. Failure is fatal (`WiringError`).
- `health_check()` = operational: "am I currently functioning?" (disk space, connection health, index freshness). Runs periodically; results publish to the EventBus. Degradation is reported but not fatal.

**Guidance for implementers:** put anything checkable without external state in `validate()` — type conformance, method signatures, self-contained round-trips. Put anything that depends on external state in `health_check()` — disk usage, network connectivity, cache hit rates, sync lag.

## Regeneration from Seed

If this skill is not installed, taskdagger's design phase can regenerate it from the seed at `taskdagger/references/seed__evolution-by-contract/`. The seed contains:

- This SKILL.md
- `registry.json` — the initial category catalog
- `speaks_protocol.py` — the base class framework and wiring validators
- `SEED_MANIFEST.md` — regeneration and merge instructions

The regenerated skill starts with the seed's registry (17 categories, all known implementations). Categories added through use after regeneration are not in the seed — they exist only in the live skill. The seed is the bootstrap, not the authority.

## Dependencies

- Python 3.11+ (for `abc` and structural pattern matching)
- No external packages beyond stdlib

## Seed Reference

See `taskdagger/references/seed__evolution-by-contract/` for regeneration instructions.
