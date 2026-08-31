# Tool call economics — why minimizing round trips is the primary constraint

## The mechanism

Every tool call is a separate inference call. Each inference call sends the
**entire context window** — every prior message, every prior tool result, all
reasoning, the full system prompt. The context window is not a cache that
persists between calls; it is re-transmitted in full every time.

## What the context window contains

Per turn, context grows by:

| Component | Typical size | Signal value |
|---|---|---|
| User + assistant message | ~50 tokens | High — the actual work |
| Reasoning/thinking | ~500 tokens | None to reader — carried in context anyway |
| Tool result (each) | ~500 tokens | Low — mostly structural overhead |

With 10 tool calls per turn, context grows ~5,550 tokens/turn. Of that, **50
tokens (0.9%) is actual message content.** The other 99% is reasoning and tool
results being re-sent on every subsequent inference call for the rest of the
session.

## The cost model

Context at turn N with C tool calls per turn, each returning R tokens:

    context(N) = N × (msg + reasoning + C × R)

Burn per turn = context(N) × (1 + C), because the initial inference plus each
tool call sends the full context.

**Total session burn** = sum over all turns of per-turn burn. This is a
triangular sum — it grows quadratically with turn count.

## Proof by computation

```python
def session_burn(turns, msg, reasoning, calls, result_per_call):
    context = 0
    total = 0
    for t in range(turns):
        context += msg + reasoning
        total += context  # initial inference
        for c in range(calls):
            total += context  # each tool call
            context += result_per_call
    return total, context
```

### Turn count alone (no tool calls)

Same final context (50,000 tokens). Only turn count differs.

| Scenario | Burn | Ratio |
|---|---|---|
| 50 turns × 1000 tok | 1,275,000 | 1× |
| 1000 turns × 50 tok | 25,025,000 | **20×** |

20× more turns = 20× the burn for the same information.

### Tool calls per turn (500-turn session)

Same work per turn (5,000 tokens of results). Only call count differs.

| Calls/turn × result | Burn | Ratio |
|---|---|---|
| 1 × 5000 | 1,385,275,000 | 1× |
| 2 × 2500 | 2,079,162,500 | 1.5× |
| 5 × 1000 | 4,160,825,000 | 3× |
| 10 × 500 | 7,630,262,500 | **5.5×** |
| 20 × 250 | 14,569,137,500 | **10.5×** |

Same results. Same final context. 10.5× the burn from splitting into 20 calls
instead of 1.

### Combined: tool tax on a full session

500 turns, 50 tok/message, 500 tok/reasoning, 10 calls × 500 tok result:

| Measure | Value |
|---|---|
| Burn without tools | 68,887,500 |
| Burn with 10 calls/turn | 7,630,262,500 |
| **Tool tax** | **110×** |
| Message signal in context | **0.9%** |

## Why this matters for session lifetime

Token quota is finite. Every unnecessary round trip shortens the session. A
session burning 110× on tool overhead hits quota in 1/110th the turns it could
have lasted. The difference between a session that completes a task and one that
burns out mid-work is often just how many tool calls were batched vs. scattered.

## The mitigation

**Batch operations into the fewest possible Bash calls.** multiedit exists for
this: read N files in one call, apply N edits in one call, grep/hash/wc without
a separate tool invocation. Every operation folded into an existing Bash call is
one fewer full-context round trip.

The ideal (not yet available) would eliminate tool-call round trips entirely —
the agent declares structured operations inline, a daemon executes them, and
results arrive as payload on the next user message. One inference call per turn
regardless of operation count. Until that exists, batching is the best available
mitigation within the current architecture.
