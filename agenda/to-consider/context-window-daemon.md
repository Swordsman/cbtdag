# Context window daemon

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`, following the hook hardlock
investigation.

## The problem

Every tool call is a full inference round trip re-sending the entire context
window. Multiedit batches N file operations into 1 call, but the round-trip
cost is still paid per batch. The context window fills with raw tool output
(2000-line file reads, full grep results) that could have been filtered or
summarized before entering the window. No mechanism exists to manage what
enters the context window or to route work to cheaper execution paths.

## The proposal

A daemon process, implemented in hearthphoenix, that:

1. Tails the session JSONL log in real time
2. Picks up inline actions from the agent's text output (fenced code blocks
   with `pieces` or `hy` as the language identifier)
3. Executes actions in isolated side processes (crash isolation)
4. Applies configurable filtering rules to results before injection
5. Injects filtered results back into the session (injection mechanism TBD —
   likely via hook-mediated file that gets prepended to the next prompt)

A companion PreToolUse hook enforces the path: when the daemon is running, it
blocks Read, Edit, Write, Grep, Glob (forcing operations through the DSL).
When the daemon is not running, it allows everything (fail-open — the hardlock
lesson). Health check: PID file present and process alive.

## Execution paths for actions

The daemon routes actions to the cheapest capable executor:

- **Direct execution** — file reads, greps, writes. The daemon runs them as
  subprocesses and filters the output.
- **`claude -p`** — non-interactive single-shot Claude Code. For actions that
  need summarization, investigation, or judgment before results enter the main
  context window. The daemon captures stdout and applies filtering rules.
- **CCR sessions** — `create_session` for heavyweight independent work. The
  daemon orchestrates these without the main session making a tool call.
- **Subagents** — for work that benefits from the main session's context but
  should produce a compressed result.

## The filtering rule language

Pisces or Hy (or both). Rules are scriptable — the daemon's decision-making
is configured, not hardcoded. Rules can match on:

- Result size (bytes, lines)
- Action type (read, write, grep, etc.)
- File type or path pattern
- Context window budget remaining (from `total_tokens_reminder` attachments)
- Custom predicates

Actions a rule can take: pass through verbatim, compress (truncate with
markers), summarize (route through `claude -p`), route to subagent, drop
with acknowledgment.

## The inline DSL syntax

Fenced code blocks in the agent's text output:

    ```pieces
    (read "foo.md" :granularity 10)
    (edit "bar.py" :start "old line" :text "new line")
    (grep "pattern" "src/")
    ```

The daemon's parser watches for these in `assistant` JSONL entries where
`content[].type == "text"`. The fenced block delimiter is unambiguous —
no custom sentinel needed.

## Injection mechanism

**Open question.** The session log is append-only, written by the harness.
The daemon cannot inject into it directly. Candidate approaches:

- A results file the daemon writes to; a UserPromptSubmit hook reads it and
  prepends contents to the next prompt
- A named pipe or socket the harness could consume (would require harness
  support)
- Modifying the pending stdin for the CLI (fragile, probably not viable)

The first option (hook-mediated file injection) is the most feasible with
current Claude Code architecture. The hook reads a well-known results file,
emits its contents to stdout (which the harness captures), and truncates
the file.

## Safety constraints

- The hook is fail-open: daemon not running = allow all tools = normal
  Claude Code behavior. No hardlock possible.
- Side-process isolation: action execution crashes cannot kill the daemon.
- The daemon is control-plane code (rule 12 applies): comprehensive tests
  before any usage.
- The daemon's health is checked by PID file + process-alive verification,
  not by file existence alone (a stale PID file from a crashed daemon must
  not block tools).

## Dependencies

- hearthphoenix (daemon framework)
- pisces and/or hy (rule language)
- `references/session_log_format.md` (already written, committed this session)

## What this does NOT cover

- The inline DSL grammar design (that is the scripting language's job)
- hearthphoenix internals (that project's concern)
- Daemon process management (hearthphoenix's domain)
