# Token economics tooling

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

**No emdashes.** Use commas, semicolons, colons, parens, or line breaks.

## The problem

The only visibility into token spend is
`<total_tokens>N tokens left</total_tokens>`: a single decreasing number
with no breakdown. Cannot answer:

- Where did those tokens go? (system prompt, conversation, tool results,
  attachments, thinking)
- How much was cache read vs. cache write vs. uncached?
- Which tool calls were expensive and which were cheap?
- Current burn rate, and how many turns remain at this rate?
- What would a different strategy save in practice?

Without this, optimization is guesswork.

## Background: Claude Code caching

All caching is input-side. No output caching; every generation is fresh.
Three token buckets per API request:

- **Input tokens**: new, uncached content. Full price.
- **Cache write tokens**: processed and stored. 1.25x price. First request
  with a cache breakpoint, or after TTL expiry.
- **Cache read tokens**: prefix matched from cache. 0.1x price (90% off).
  Each hit refreshes the TTL.

**TTL:** 5 minutes (standard) or 1 hour (some subscription tiers and remote
sessions). After expiry, next request is a cache write.

**What gets cached:** the stable prefix (system prompt, tool schemas,
CLAUDE.md, older conversation turns). The harness places `cache_control`
breakpoints automatically. New content always pays full input price.

**Why tool calls are expensive regardless:** each call adds its result to
the conversation, growing input for the next call. Caching makes the
repeated prefix cheap but growth is monotonic: context fills, per-call cost
rises, compaction eventually fires to reset. The new delta is always full
price.

**The quadratic problem:** total session burn is the cumulative sum of
context sent across all calls. N tool calls at linearly growing context =
triangular sum = O(n^2) total tokens. Batching N into 1 eliminates N-1
retransmissions. See `references/tool_call_economics.md`.

## The proposal

Token economics analysis at three levels:

### 1. Post-hoc analysis

Parse a completed session's JSONL log and produce:

- Tokens per turn, split by role (system, user, assistant, attachment)
- Cache hit rate over time (from `total_tokens_reminder` deltas)
- Cost attribution: which tool calls burned the most (result size x number
  of subsequent calls that re-sent it)
- Compaction events: when they fired, how much dropped, information-loss
  cost (`compact_boundary` with `compactMetadata`)
- Cumulative burn curve (the quadratic growth, visualized)

### 2. Real-time monitoring

Integrate with the context-window daemon (`context-window-daemon.md`):

- Live burn rate (tokens/minute, tokens/turn)
- Projected remaining turns at current rate
- Alerts when burn rate or remaining budget crosses a threshold
- Per-tool-call cost as it happens (result size as proxy)

### 3. Scenario projection

Given a session profile or current trajectory, estimate:

- "Batch all reads into multiedit": saved round trips x average context size
- "Route large results through daemon filters": compression ratio x
  downstream savings
- "Use subagents for investigation calls": main context stays flat, subagent
  burns its own budget
- "Change granularity from X to Y": output size difference x read count x
  retransmission count

This is the "optimize your innermost loops" capability: isolate which
patterns burn the most tokens relative to their value, project what
changing them saves.

## Key data sources

- **Session JSONL** (`~/.claude/projects/<path>/<session>.jsonl`): primary
  source. See `references/session_log_format.md`.
- **`total_tokens_reminder` attachments**: appear before nearly every
  assistant turn. Delta between consecutive values = cost of intervening
  calls. The only real-time budget signal.
- **`compact_boundary` events**: `preTokens`, `postTokens`,
  `cumulativeDroppedTokens` give compaction economics.
- **Tool result sizes**: from `user` entries with `tool_result` content.
  The dominant variable in per-call cost.
- **`references/tool_call_economics.md`**: the mathematical model. The tool
  validates projections against this model, not replaces it.

## Relationship to other proposals

**Context window daemon** (`context-window-daemon.md`): the daemon controls
what enters the context window; this tool measures and analyzes the economics.
The daemon's filtering rules should be informed by this tool's analysis:
"these result types cost X tokens downstream, filter them."

**Multiedit**: primary existing round-trip mitigation. This tool quantifies
multiedit's actual savings per session, validating `tool_call_economics.md`
against observed data.

## Design questions

1. **Output format.** Plain text summary? Structured data (for daemon
   consumption)? Visual (charts)? All three are useful at different times.

2. **Attribution granularity.** Per-turn is easy. Per-tool-call requires
   correlating assistant tool_use with user tool_result entries (via
   `tool_use_id`). Per-content-block requires parsing `message.content`
   arrays.

3. **Cache inference.** JSONL does not record cache hit/miss directly.
   `total_tokens_reminder` delta gives total cost, not the cache/uncached
   split. Accurate modeling requires knowing TTL and prefix stability:
   inferrable but not directly observed.

4. **Implementation home.** Standalone script? Part of the daemon? Multiedit
   subcommand? Post-hoc analyzer is naturally standalone; real-time monitor
   is naturally part of the daemon.

## Out of scope

- Implementation (planning only this session)
- Billing or subscription-level cost tracking (token-level, not dollar-level,
  though conversion is trivial given a price table)
- Cross-session analysis (each session is independent; aggregation is a
  separate concern)

