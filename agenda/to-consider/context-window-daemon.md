# Context window daemon

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`, following the hook hardlock
investigation.

**No emdashes.** Use commas, semicolons, colons, parens, or line breaks.

## The problem

Every tool call is a full inference round trip re-sending the entire context
window. Multiedit batches N operations into 1 call, but the round-trip cost
is still paid per batch. The context window fills with raw tool output
(2000-line file reads, full grep results) that could be filtered or
summarized before entering the window. No mechanism manages what enters the
context window or routes work to cheaper execution paths.

## The proposal

A daemon process, implemented in hearthphoenix, that:

1. Tails the session JSONL log in real time
2. Picks up inline actions from fenced code blocks (`pieces` or `hy` as the
   language identifier) in the agent's text output
3. Executes actions in isolated side processes (crash isolation)
4. Applies configurable filtering rules to results before injection
5. Injects filtered results back into the session (mechanism TBD, likely via
   hook-mediated file prepended to the next prompt)

A companion PreToolUse hook enforces the path: when the daemon is running, it
blocks Read, Edit, Write, Grep, Glob (forcing operations through the DSL).
When the daemon is not running, it allows everything (fail-open, per the
hardlock lesson). Health check: PID file present and process alive.

## Execution paths

The daemon routes actions to the cheapest capable executor:

- **Direct execution**: file reads, greps, writes. Run as subprocesses,
  filter the output.
- **`claude -p`**: non-interactive single-shot Claude Code. For actions
  needing summarization or judgment before results enter the main context.
  Captures stdout and applies filtering rules.
- **CCR sessions**: `create_session` for heavyweight independent work.
  Orchestrated by the daemon without the main session making a tool call.
- **Subagents**: for work benefiting from the main session's context but
  producing a compressed result.

## Filtering rule language

Pisces or Hy (or both). Rules are scriptable; the daemon's decision-making
is configured, not hardcoded. Rules match on:

- Result size (bytes, lines)
- Action type (read, write, grep, etc.)
- File type or path pattern
- Context window budget remaining (from `total_tokens_reminder` attachments)
- Custom predicates

Available actions: pass through verbatim, compress (truncate with markers),
summarize (route through `claude -p`), route to subagent, drop with
acknowledgment.

## Inline DSL syntax

Fenced code blocks in the agent's text output:

    ```pieces
    (read "foo.md" :granularity 10)
    (edit "bar.py" :start "old line" :text "new line")
    (grep "pattern" "src/")
    ```

The daemon's parser watches `assistant` JSONL entries where
`content[].type == "text"`. The fenced block delimiter is unambiguous;
no custom sentinel needed.

## Injection mechanism

**Open question.** The session log is append-only, written by the harness.
The daemon cannot inject directly. Candidate approaches:

- A results file the daemon writes to; a UserPromptSubmit hook reads and
  prepends contents to the next prompt
- A named pipe or socket (would require harness support)
- Modifying pending stdin for the CLI (fragile, probably not viable)

The first option (hook-mediated file injection) is most feasible with current
architecture. The hook reads a well-known results file, emits contents to
stdout (captured by the harness), and truncates the file.

**Warning (wash finding C-9):** this injection mechanism is the same
hook-mediated pattern that bricked sessions on branch 23. A crash or hang in
the injection hook has the same failure mode. If this path is pursued, the hook
must be covered by the generic hook safety tests (`test_hook_safety.py` from
the control-plane-safety item) before deployment.

## Safety constraints

- Fail-open hook: daemon not running = allow all tools = normal behavior.
  No hardlock possible.
- Side-process isolation: action execution crashes cannot kill the daemon.
- Control-plane code (rule 12 applies): comprehensive tests before usage.
- Health checked by PID file + process-alive, not file existence alone
  (a stale PID file from a crashed daemon must not block tools).

## Dependencies

- hearthphoenix (daemon framework)
- pisces and/or hy (rule language)
- `references/session_log_format.md` (committed this session)

## Out of scope

- Inline DSL grammar design (the scripting language's job)
- hearthphoenix internals (that project's concern)
- Daemon process management (hearthphoenix's domain)

