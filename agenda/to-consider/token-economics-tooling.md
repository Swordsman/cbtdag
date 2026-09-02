# Token economics tooling

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

## The problem

The only visibility into token spend is `<total_tokens>N tokens left</total_tokens>`
— a single decreasing number with no breakdown. There is no way to answer:

- Where did those tokens go? (system prompt vs. conversation vs. tool results
  vs. attachments vs. thinking)
- How much was cache read vs. cache write vs. uncached?
- Which tool calls were expensive and which were cheap?
- What is the current burn rate, and how many turns remain at this rate?
- What would a particular strategy (more batching, fewer reads, different
  granularity) save in practice?

Without this, optimizing token usage is guesswork.

## Background: how Claude Code caching works

All caching is on the input side. There is no output caching — every generation
is fresh. Three token buckets per API request:

- **Input tokens** — new, uncached content. Full price.
- **Cache write tokens** — content processed AND stored in cache. 1.25x price.
  First request with a cache breakpoint, or after TTL expiry.
- **Cache read tokens** — prefix matched from cache. 0.1x price (90% discount).
  Each hit refreshes the TTL.

**TTL:** 5 minutes (standard) or 1 hour (some subscription tiers and remote
sessions). After expiry, the next request is a cache write again.

**What gets cached:** the stable prefix — system prompt, tool schemas, CLAUDE.md,
older conversation turns. The harness places `cache_control` breakpoints
automatically. New content (latest tool result, latest assistant text) always
pays full input price.

**Why tool calls are expensive regardless of caching:** each call adds its result
to the conversation, growing the input for the next call. Caching makes the
*repeated prefix* cheap but the *growth* is monotonic — context fills, per-call
cost rises, and eventually compaction fires to reset. The new delta each call
adds is always full price.

**The quadratic problem:** total session burn is the cumulative sum of context
sent across all calls. Context grows each turn. N tool calls at linearly growing
context = triangular sum = O(n²) total tokens. Batching N operations into 1 call
eliminates N−1 full-context retransmissions. See `references/tool_call_economics.md`
for the computed proof.

## The proposal

A tool (or tool suite) for token economics analysis, operating at three levels:

### 1. Post-hoc analysis

Parse a completed session's JSONL log and produce a breakdown:

- Tokens per turn, split by role (system, user, assistant, attachment)
- Cache hit rate over time (derived from `total_tokens_reminder` deltas)
- Cost attribution: which tool calls burned the most tokens (tool result size ×
  number of subsequent calls that re-sent it)
- Compaction events: when they fired, how much was dropped, what the
  information-loss cost was (`compact_boundary` → `compactMetadata`)
- Cumulative burn curve — the quadratic growth visualized

### 2. Real-time monitoring

Integrate with the context-window daemon (see `context-window-daemon.md`):

- Live burn rate (tokens/minute, tokens/turn)
- Projected remaining turns at current rate
- Alerts when burn rate exceeds a threshold or remaining budget drops below
  a horizon (e.g. "at this rate, ~12 turns left")
- Per-tool-call cost as it happens (tool result size as a proxy)

### 3. Scenario projection

Given a session profile (or the current session's trajectory), estimate:

- "What if we batched all reads into multiedit?" — compute saved round trips ×
  average context size at each point
- "What if we routed large results through the daemon's filter?" — estimate
  compression ratio × downstream savings
- "What if we used subagents for these N investigation calls?" — context stays
  flat in the main session, subagent burns its own budget
- "What if granularity were X instead of Y?" — read output size difference ×
  number of reads × subsequent retransmission count

This is the "optimize your innermost loops" capability — isolate which patterns
are burning the most tokens relative to their value, and project what changing
them would save.

## Key data sources

- **Session JSONL** (`~/.claude/projects/<path>/<session>.jsonl`) — the primary
  source. See `references/session_log_format.md` for structure.
- **`total_tokens_reminder` attachments** — appear before nearly every assistant
  turn. The delta between consecutive values is the cost of the intervening
  calls. This is the only real-time budget signal.
- **`compact_boundary` events** — `preTokens`, `postTokens`,
  `cumulativeDroppedTokens` give compaction economics.
- **Tool result sizes** — measurable from `user` entries with `tool_result`
  content. The dominant variable in per-call cost.
- **`references/tool_call_economics.md`** — the mathematical model. The tool
  should validate its projections against this model, not replace it.

## Relationship to other proposals

- **Context window daemon** (`context-window-daemon.md`): the daemon controls
  what enters the context window; this tool measures and analyzes the economics.
  The daemon's filtering rules should be *informed by* this tool's analysis —
  "these result types cost X tokens downstream, filter them" is a finding this
  tool produces and the daemon acts on.
- **Multiedit**: the primary existing mitigation for round-trip cost. This tool
  quantifies multiedit's actual savings per session, validating the model in
  `tool_call_economics.md` against observed data.

## Design questions

1. **Output format.** Plain text summary? Structured data (for the daemon to
   consume)? Visual (charts)? All three are useful at different times.

2. **Attribution granularity.** Per-turn is easy. Per-tool-call requires
   correlating assistant tool_use entries with their user tool_result entries
   (via `tool_use_id`). Per-content-block (how much of a turn was thinking vs.
   text vs. tool calls) requires parsing `message.content` arrays.

3. **Cache inference.** The JSONL does not record cache hit/miss directly. The
   `total_tokens_reminder` delta between calls gives total cost, but not the
   cache/uncached split. Accurate cache modeling requires knowing the TTL and
   the prefix stability — inferrable but not directly observed.

4. **Implementation home.** Standalone script? Part of the daemon? A multiedit
   subcommand? The post-hoc analyzer is naturally standalone; the real-time
   monitor is naturally part of the daemon.

## What this does NOT cover

- Implementation (planning only this session)
- Billing or subscription-level cost tracking (this is token-level, not
  dollar-level, though conversion is trivial given a price table)
- Cross-session analysis (each session is independent; aggregation is a
  separate concern)

