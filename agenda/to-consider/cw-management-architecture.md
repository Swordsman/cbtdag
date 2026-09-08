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
result. Primary agent only sees the result. This is what `--enhance` does
for bridges: DeepSeek reads 76KB of raw conversation, runs the overlay
pyramid, produces ~5KB. The primary agent loads 5KB.

## Session bootstrap: semantic menu via winnow fold

The current model (generate a bridge, hope it's small enough, dump into CW)
is replaced by progressive disclosure from a semantic index.

### Winnow as the bridge format

The CW management architecture converges with winnow. The parallels are
direct:

| CW architecture concept | Winnow equivalent |
|---|---|
| L2/L3 semantic decomposition | 8 typed frames + atom set grouping |
| L4 importance graph | Fold tiers: fire/hot/warm/cold |
| Progressive disclosure levels | Resolution ladder (rung 0-5) |
| Semantic menu | Frontier digest (fire + hot working window) |
| Inference pipeline | Extractor (loose) + normalizer (strict) |
| Cross-arc linkage | merge.py on content-hash join keys |
| Aimpack container | `.wno` log ships as aimpack part |
| Embedding addressing (planned) | UEL anchor-relative embedding profiles (winnow v2) |

The fold IS the menu. Fire and hot tiers are what a fresh session sees
first. Warm nodes are stubs (you know they exist, can pull them in). Cold
is clustered by theme — see below.

### What winnow adds beyond the original architecture

- **Demotion invariant.** Nodes demote only when no fire/hot neighbor holds
  an edge to them. Clusters detach as units. Graph-structural answer to
  "what stays in the menu" — more principled than importance scores.
- **Signal policy.** Explicit about what never gets extracted (phatic content,
  filler, restatements, hedging-as-texture, meta-chatter). Menu is clean
  because noise never enters the graph.
- **Resolution ladder with cost tiers.** Rung 0-1 (fire/hot) is free.
  Rung 3 costs a fold replay. Rung 5 is an honest miss surfaced as a
  question. Progressive cost model for progressive disclosure.

### Resolution levels (on demand, not precomputed)

Key design choice: one conceptual object with traversal rules, not multiple
precomputed copies. Data exists once. S-expression pipeline defines how to
derive any view. Views generated on demand and cached.

- **Fire/hot (menu):** Concept inventory with one-line gists. Under 1K tokens.
- **Summary:** A paragraph per concept, ~100-200 tokens, synthesized from atoms.
- **Atoms:** L2 semantic atoms themselves, with source locations.
- **Raw:** L1-cleaned source passages.

## Reactive knowledge layer

Cold storage is not passive — it watches the conversation and self-promotes
when relevant. This extends the menu model from passive retrieval to active
institutional memory.

### Cold storage clustering

Winnow's cold tier ("everything else, count only") gains internal structure:
thematic clusters. A session that never asks about wash doesn't pay for it;
one that mentions "phase gate" gets offered the wash cluster.

### Trigger scripts

Each cold cluster (and potentially warm/hot nodes too) gets a small
s-expression trigger program:

```lisp
(trigger "chunk-gate-cluster"
  :on (or (match-term "chunk" "gate" "verification")
          (match-file "executor.md" "chunks.md")
          (match-tool-target "edit" "skill/references/executor.md"))
  :action (offer :summary "..." :detail-atoms 12))
```

Cheap to evaluate — pattern matching, not inference. But authored by
inference when the cluster was formed, so trigger conditions are
semantically meaningful.

### Three escalation levels

1. **Silent relevance.** Trigger fires, notes the match, does nothing yet.
   If the session keeps going in that direction, escalate.
2. **Offered context.** "You're discussing X — there are N nodes from prior
   sessions about this, including a decision that was later reversed.
   Want the summary?"
3. **Intercepted action.** Tool call recognized as hitting a known issue.
   "This file was refactored in session X — the function you're calling
   moved to Y. Here's the current location."

### Execution via hooks

Claude Code hooks fire on tool calls. A winnow-aware hook evaluates
trigger scripts against each tool call's arguments, each user message,
each file read. The hook is the execution mechanism; the trigger scripts
are the knowledge-derived policy.

### Evolutionary trigger development (rule 8 applied)

Triggers are discovered, not designed. The development loop:

1. Agent hits a problem that prior knowledge could have prevented.
2. Agent checks: is there a trigger for this?
3. No trigger → write one. Trigger exists but didn't fire → fix the match
   condition. Trigger fired but was ignored → escalate the action level.
4. Next session gets the improved trigger for free.

The most important triggers are the ones born from actual failures —
high-frequency problems produce battle-tested triggers. Speculative
triggers are noise.

Early triggers can be dumb. A keyword match that fires too often is better
than no trigger. False positives get refined; false negatives get caught.
Evolutionary pressure runs toward precision, driven by actual usage.

The agent writing the fix has the best possible context — it just
experienced the failure. That knowledge is live at the moment the fix is
written and expensive to reconstruct later. Same reason handoffs get
written before the session flips.

## Inference-only pipeline (no separate embedding model for production)

Decision: use inference (DeepSeek v4 Pro) for the entire production
pipeline — L0 through L3. No separate embedding model needed.

Rationale:
- Atom boundary detection is reading comprehension, not a research problem.
  DeepSeek v4 Pro (distillation of Opus 4.6 architecture) handles it
  natively.
- 1M token context window. After cleaning out tool calls (80%+ of token
  usage), a full session's dialogue is 30-50K tokens. Not a bottleneck.
- Inference produces better semantic groupings than vector proximity —
  it understands WHY two atoms belong together, not just that they're near
  each other in vector space.

### Embeddings as post-hoc addressing layer

Embeddings (e.g. all-MiniLM-L6-v2, 80MB, CPU, 384-dim) are for "gripping
the parts" — addressing, indexing, searching, comparing items in the
vocabulary after inference has produced the semantic compilation. Not part
of the production pipeline.

The embedding-as-addressing model:
- Similarity search: find everything related to a concept
- Clustering verification: are atoms in the right groups?
- Gap detection: vector space regions with no atoms = uncaptured topics
- Navigation: given a query, find the nearest concept set without inference

### Spectral fingerprinting (speculative)

For each atom's embedding vector: sort dimensions by magnitude, drop the
near-zero tail, describe the shape of the resulting curve.

- **Effective dimensionality:** how many dimensions carry signal
- **Decay curve:** steep cliff (narrow/technical) vs gradual slope (broad)
- Two independent similarity axes from one vector: concept-type (same shape)
  and concept-topic (same active dimensions)
- Compression: 384 floats → ~30 values (top-k indices + curve parameters)

Long-term direction: learn to read vectors natively. Look for affine
transforms that isolate load-bearing axes. Each generation of use may
reveal which dimensions map to which concepts.

## Container: aimpack

The aimpack holds:
- Raw data (conversation turns as MIME parts with metadata headers)
- Pipeline definition as s-expressions (how to derive each view level)
- Cached intermediates (performance optimization, not truth)
- Winnow `.wno` delta log as a part

One conceptual object with traversal rules. Data exists once. S-expression
pipeline defines derivation. Views generated on demand and cached.

## Layered semantic decomposition (reference)

### Layer 0: Raw
The conversation as it happened.

### Layer 1: Clean (preservation-grade, not reduction)
1:1 per message. Semantically lossless normalization.

**What it removes:**
- Typos where meaning is obvious and the typos carry no signal
- Verbosity that could be tighter at the same cadence, tone, and
  personality — compaction, not summarization
- Literal duplication (annotated: "repeated N times, deduplicated")

**What it preserves — because these ARE signal:**
- Emphasis, shouting, emotional register
- Profanity, anger, frustration (the raw expression, not a clinical
  substitute)
- Personality, voice, cadence
- Anything where the way something was said matters, not just what was said

**Bright line:** "user upset, coarse language, accusations" is
summarization — that's L2+ work. L1 keeps "WHAT THE FUCK, WHY WOULD YOU
FUCKING DO THAT" intact because the intensity IS the message. Fix a typo
in it, but the register stays. Summarization is signal loss; cleaning is
noise removal. The raw form (L0) is always accessible underneath.

### Layer 2: Semantic atoms
Atomic concepts as word-index spans from cleaned messages.

### Layer 3: Atom sets as vocabulary
Groups of atom instances referring to the same concept. The set IS the
concept. Overlap between sets is honest and expected.

Identity/ranking: frequency (how often), specificity (inverse set-membership
count), expansion (longer forms are better representatives).

### Layer 4: Importance (typed edge graph)
Context-dependent weighting over atoms. Different contexts weight
differently. This is where the bridge actually lives.

## Decisions made

1. **Centralized coordination via flight-recorder.** All persistent state
   (winnow logs, trigger registries, embedding indices) lives in
   flight-recorder/littlewing — one place for all repos and sessions.
   Fragmented per-repo knowledge pools would not share or learn from each
   other. littlewing is already the interface.

2. **L1 cleaning feeds winnow extraction.** L1 is preservation-grade
   cleaning (see Layer 1 definition above). Winnow extraction (L2/L3)
   operates on L1 output — it produces typed propositions and semantic
   graphs from cleaned content. The pipeline is sequential:
   L0 (raw) → L1 (clean) → winnow (L2/L3). The aimpack holds both:
   L1-cleaned turns as MIME parts, and the winnow delta log as another
   part.

3. **Winnow is the backbone, not the whole system.** The tight 8-frame,
   8-edge core is the semantic skeleton. The flesh includes: L1-cleaned
   content, trigger scripts, cold clustering, embedding addressing.
   Winnow handles the semantic graph; the rest handles everything around it.

4. **Inference-only production pipeline.** DeepSeek v4 Pro for all
   production (L0→L3). Embeddings for post-hoc addressing only.

5. **Orchestration at session start.** SessionStart hook calls a bootstrap
   script → finds latest winnow log in flight-recorder → runs fold.py →
   formats menu → injects into primary CW. Ordering requests handled by
   subagent reading the aimpack.

## Wash resolutions (session 996dd329)

- **L1 cleaning is inference (DeepSeek).** Autocorrect produces valid-but-wrong
  words; mechanical correction makes things worse. Same pipeline, same operator.
- **Annotations are narrator voice.** Structurally distinct from conversation
  turns. Inform atom comprehension without being atoms. No word-index collision.
- **Handoff is indexing, not trimming.** It points to where complete info lives,
  provides priorities and discovery instructions. The raw is still there.

## Open threads

1. Menu format — the sexpr shape for the frontier digest delivered to a new
   session. Winnow fold output format is the starting point.
2. Hook integration — how do trigger scripts connect to Claude Code's hook
   system? Tool-call hooks exist; may need turn-level hooks too.
3. Cold cluster formation — when/who clusters cold nodes and generates
   trigger scripts? Periodic maintenance pass by DeepSeek, or on-demand?
4. Scale — compaction/archival strategy for the winnow log across many
   sessions. Deliberate archival of obsolete nodes (superseded, retracted,
   completed), not lossy compaction.
5. Plugin availability in remote CCR sessions.
6. Aimpack skill version gap: loaded 1.0.0, repo at 1.1.0.
7. Atom granularity — winnow frames are propositions; the layered model's
   word-index spans are finer. Winnow frames likely subsume the word-span
   concept at the right practical granularity.

