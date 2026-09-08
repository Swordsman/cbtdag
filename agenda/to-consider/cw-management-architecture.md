# Context window management architecture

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
