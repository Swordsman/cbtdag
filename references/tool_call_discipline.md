# Tool call discipline

**DO:** Batch all file reads and writes through `multiedit.py` — one Bash call
for N reads, one for N edits. Use its `grep`/`hash`/`wc` subcommands instead of
separate tool invocations. Stage all edits before a single `apply()`.

**DON'T:** Use the built-in Read, Edit, Write tools or Bash file I/O (`cat`,
`sed`, `echo >`, heredocs). Don't scatter operations across separate tool calls
when they can be combined.

**WHY:** Every tool call is a full inference round trip re-sending the entire
context window. Context grows each turn; total session burn is the cumulative sum
of context sent across all calls — a triangular sum that grows **quadratically**
with turn count. Measured on a 500-turn session:

- 10 tool calls/turn: **110×** burn vs. tool-free baseline
- Batching 20 calls into 1: **10.5×** savings over unbatched
- Message content is **0.9%** of context; 99% is overhead being re-sent

Token quota is finite. Unnecessary round trips shorten the session — a 110× tool
tax means burning out in 1/110th the turns. The difference between completing a
task and running out of context is often just how many operations were batched.

**Secondary benefit:** The built-in Edit tool also requires a prior Read-tool call
per file, creating invisible coupling between reads and writes. Multiedit has no
such precondition — it reads, edits, and writes atomically in one pipeline.

**Full explanation with cost model and computed proof:**
`references/tool_call_economics.md`
