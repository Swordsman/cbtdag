# Context window management architecture

Priority: P1 — foundational design for how sessions work

## Core principle

One primary agent per session — user-facing, conversational, intellectual
collaboration. Its CW is the scarce resource: content loaded into it is
permanent. Compaction is unpredictable, handled by cheap models, with no
control or visibility — it's a disease, not a cure. The goal: make the
primary CW so efficient it never hits compaction at all.

Subagents are disposable, cheap, renewable. Everything that can be
outsourced should be.

## Key rule: the primary agent never self-trims

Somebody must read content to decide whether it belongs in the primary CW.
That somebody must NOT be the primary agent — once content enters its CW,
it's permanent. The only ejection is compaction, which we're trying to
eliminate.

Pattern: subagent reads full content, compresses/filters, produces small
result. Primary agent only sees the result.

## Session bootstrap: semantic menu, not document dump

The current model (generate a bridge, hope it's small enough, dump into CW)
is replaced by progressive disclosure from a semantic index.

### The menu

A new session receives a **semantic menu** — the concept vocabulary with
canonical exemplars, ranked by relevance. A few hundred tokens total
regardless of how many prior sessions exist. "Here are the 15 things from
the last 4 sessions."

The session scans the menu, decides what's relevant to the current task,
and **orders** just those items at whatever resolution it needs.

### Resolution levels (on demand, not precomputed)

- **L3 (synthesis):** "What did we decide?" — one-line per arc
- **L2 (bridge):** "Why did we decide that?" — reasoning and context
- **L1 (tighten):** "What exactly was said?" — exact words, minimized
- **L0 (raw):** Complete record

Each level is generated on demand by a pipeline, cached once generated.
The session only loads what it asked for. CW cost of bootstrapping is
fixed and tiny — the menu size, not the history size.

## Layered semantic decomposition

The conversation data has a layered structure, each derived from the one
below:

### Layer 0: Raw
The conversation as it happened.

### Layer 1: Clean
1:1 per message. Typo-corrected, token-minimized, semantically lossless.
Normalization, not reduction. No semantic excisions.

### Layer 2: Semantic atoms
Decompose cleaned messages into atomic concepts. Each atom is a span of
word indexes from a cleaned message. Words are whitespace-separated from
the cleaned text and numerically indexed per message.

Example: message 5 = "the primary agent should never self-trim"
Atom instance: message 5, words [1,2] = "primary agent"

### Layer 3: Atom sets as vocabulary
Group atom instances that refer to the same concept into sets. The set IS
the concept — no arbitrary label imposed. All instances in a set are
interchangeable labels for the same thing.

Overlap between sets is honest and expected — a word that participates in
multiple concepts genuinely does. Forcing exclusivity would distort the
semantics. Better to include a word in multiple sets than force it to
"choose a side."

**Identity/ranking within sets.** Three computable metrics for selecting
the canonical exemplar (the set's handle for search/sort/display):
- **Frequency** — how often this atom form appears across the conversation
- **Specificity** — inverse of how many sets this atom participates in
  (high specificity = more discriminating)
- **Expansion** — longer, more explicit forms tend to be better
  representatives ("context window management" over "CW")

High frequency + high specificity + high expansion → best canonical
exemplar. The exemplar is the address, not an imposed label — the set
remains the definition.

### Layer 4: Importance (typed edge graph)
Importance is subjective/contextual — what matters depends on who's asking
and why. This layer is a typed edge graph over atoms. Different contexts
weight differently. This is where the "bridge" actually lives: importance
relative to the incoming session's needs.

## Cross-arc linkage

A conversation is a collection of arcs (topic threads), each with its own
pyramid. The fully reduced conversation is just the arc labels collected.

Cross-arc linkage falls out naturally: if atom instances from arc A and
arc B land in the same set, they're linked. No separate cross-referencing
step needed. Cross-conversation linkage works the same way.

## Container: aimpack

The aimpack holds:
- Raw data (conversation turns as MIME parts with metadata headers)
- Pipeline definition as s-expressions (how to derive each view level)
- Cached intermediates (performance optimization, not truth)

Key design choice: **one conceptual object with traversal rules, not
multiple precomputed copies.** The data exists once. The s-expression
pipeline defines how to derive any view. Views are generated on demand
and cached. If raw data changes, caches invalidate and re-derive from
source.

The s-expression DSL (pipeline, infer, exec) naturally represents the
transformation chain: L0 → clean → atoms → sets → importance.

## Aimpack format fit

- MIME multipart/mixed — each turn is a file part with metadata headers
- Per-part headers: Role, Turn, Timestamp (structure in envelope, not content)
- s-expression instructions part carries the pipeline definition
- Diff lifecycle allows incremental append of cached views without rewrite
- Content-derived boundaries
- Serialization overhead (3KB on 76KB) is not waste — it's navigability

### Aimpack status
Loaded skill is 1.0.0 content. Repo (Swordsman/aimpack) at 1.1.0.
Self-sync plugin (sync_swords_plugin) created with winnow + aimpack + wash
but plugins not visible in remote CCR sessions.

## Open threads

1. Atom set construction requires inference — which word clusters co-refer.
   One-time subagent job per conversation, durable because cleaned text
   doesn't change.
2. How to get the plugin working in remote sessions?
3. Cross-conversation atom set merging — when sets from different sessions
   refer to the same concept.
4. What granularity for atoms? Word-level may be too fine for some concepts;
   phrase-level extraction might be needed.
5. The importance layer needs a concrete design — what are the edge types?
6. Naming: the "dialog markdown" (raw conversation extract) needs a term.


Priority: P1 — this is the foundational design principle for how sessions work

## Core principle

One primary agent per session. The primary agent is the user-facing agent —
it talks to the user, collaborates intellectually/conversationally. Its CW
is the scarce resource: content loaded into it is permanent (compaction is
unpredictable, handled by cheap models, no control, no visibility — agents
have deleted repos from bad compaction calls). The goal is to make the
primary agent's CW so efficient it never hits compaction at all.

Everything that can be outsourced, should be. Subagents are disposable,
cheap, and renewable — three qualities the primary CW does not share.

## Key rule: the primary agent never self-trims

Somebody needs to read content to decide whether it's appropriate for the
primary CW. That somebody must NOT be the primary agent, because once
content enters its CW, it's tattooed there permanently. The only ejection
mechanism is compaction, which is itself a disease we're trying to cure.

Pattern: subagent reads the full content, compresses/filters, produces a
small result. Primary agent only ever sees the result.

This is what --enhance does for bridges: DeepSeek (a subagent) reads 76KB
of raw conversation, runs the overlay pyramid, produces 5KB. The primary
agent loads 5KB. The old approach (read the tail) had the primary agent
making its own trimming decision, which is backwards.

## Bridge serialization format

### Current state

Verbatim bridge is essentially a passthrough: 76KB raw dialogue + 3KB of
markdown formatting = 79KB bridge. No compression, no value beyond
serialization. The 3KB of serialization (turn markers, timestamps,
structure) is NOT overhead — it's important for making the conversation
machine-readable and navigable.

### Proposed direction: aimpack/MIME

Lightweight MIME with markdown payloads. Each turn becomes a MIME part
with metadata headers (Role, Turn, Timestamp), body is markdown content.
Structure lives in the envelope, not inline with content.

Advantages:
- Aimpack already exists and has tooling in the ecosystem
- Typed boundaries with per-part metadata
- s-expression capabilities would be useful for bridging/condensing views
- The pyramid levels (L1 tighten, L2 bridge, L3 synthesis) are structured
  transforms — compositions that s-expressions naturally represent
- Processing overhead is irrelevant since bridges are consumed by pipelines
  (subagent/DeepSeek), not fed raw into primary CW

Considerations:
- aimpack might need a lightweight/mini mode, or might be sufficient as-is
- The "extra" MIME overhead doesn't matter because content is processed/
  extracted, not fed through raw
- Need to evaluate 1.1.0 features (verify, content-derived boundaries,
  dedup) for applicability

## Aimpack skill status

Loaded skill is 1.0.0 content. Repo (Swordsman/aimpack) is at 1.1.0.
Missing: verify, set-instructions, set-readme, dedup, content-derived
boundaries, expanded excludes.

A self-synchronizing plugin was created with winnow, aimpack, and wash
bundled together, but plugins are not visible in remote CCR sessions
(no /plugin command available). Need to resolve plugin availability
in cloud environments.

## Open threads from this discussion

1. Should bridges use aimpack format instead of ad-hoc markdown?
2. Do we need aimpack mini/lightweight, or is full aimpack fine?
3. How to get the plugin (winnow + aimpack + wash) working in remote sessions?
4. s-expression representation for pyramid overlay levels
5. Cross-conversation pyramid extension (parked from previous session)
