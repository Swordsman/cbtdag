# Claude Code session log format

Reference for the JSONL files under `~/.claude/projects/`.

## File location and naming

Session logs live at `~/.claude/projects/<escaped-project-path>/<session-uuid>.jsonl`.
The project path has slashes replaced with dashes and a leading dash:
`/home/user/cbtdag` becomes `-home-user-cbtdag`.

Each line is one JSON object. Lines are appended in real time as the session runs.

## Conversation threading

Entries that participate in the conversation tree carry `uuid` and `parentUuid`.
The first user message has `parentUuid: null`. Each subsequent entry chains off
the previous via `parentUuid`, forming a singly-linked list (not a tree in
practice, despite the UUID naming). Attachments chain between the user message
and the first assistant response.

## Common fields

Most entries carry:
- `type` — the event type (see below)
- `sessionId` — session UUID, same as the filename stem
- `timestamp` — ISO 8601 with milliseconds, UTC
- `uuid` / `parentUuid` — conversation threading
- `version` — Claude Code CLI version (e.g. `"2.1.252"`)
- `cwd` — working directory at event time
- `gitBranch` — current git branch
- `entrypoint` — how the session was started (e.g. `"remote_mobile"`, `"cli"`)
- `userType` — always `"external"` in observed logs
- `isSidechain` — boolean, true for subagent activity
- `slug` — session slug (human-readable session identifier)

Not all entries have all fields. Lightweight event types (`queue-operation`,
`last-prompt`, `atis-latch`, `mode`) carry only a subset.

## Event types

### `user`

A user turn in the conversation. Two content shapes:

**Human message** — `message.content` is a string:
```json
{"type": "user", "message": {"role": "user", "content": "the user's text"},
 "origin": {"kind": "human"}, "promptSource": "sdk", ...}
```

**Tool result** — `message.content` is an array of tool_result blocks:
```json
{"type": "user", "message": {"role": "user", "content": [
  {"type": "tool_result", "tool_use_id": "toolu_...", "content": "...", "is_error": false}
]}, ...}
```

Tool result `content` can be a string or an array of `{"type": "text", "text": "..."}` blocks.

Additional user fields:
- `origin` — `{"kind": "human"}` for human input
- `promptId` — UUID for this prompt
- `promptSource` — `"sdk"`, `"user"`, etc.
- `permissionMode` — `"auto"`, `"default"`, etc.
- `isCompactSummary` — true on the user turn that carries the compaction summary
- `toolUseResult` — present on tool result turns, references the tool call
- `sourceToolAssistantUUID` — UUID of the assistant turn that made the tool call

### `assistant`

An assistant turn. `message` follows the Anthropic Messages API response format:

```json
{"type": "assistant", "message": {
  "model": "claude-opus-4-6",
  "id": "msg_...",
  "type": "message",
  "role": "assistant",
  "content": [...]
}, "effort": "max", "requestId": "req_...", ...}
```

Content blocks in `message.content`:
- `{"type": "thinking", "thinking": "..."}` — extended thinking
- `{"type": "text", "text": "..."}` — text output visible to user
- `{"type": "tool_use", "id": "toolu_...", "name": "Bash", "input": {...}, "caller": {"type": "direct"}}` — a tool call

Each content block is a separate assistant entry in the JSONL — a multi-block
response produces multiple lines, each chained via `parentUuid`.

Additional assistant fields:
- `effort` — inference effort level (`"max"`, `"high"`, etc.)
- `requestId` — API request ID
- `attributionMcpServer` / `attributionMcpTool` — present on MCP tool calls

### `system`

Harness-generated events. Discriminated by `subtype`:

**`stop_hook_summary`** — after hooks run at the end of a turn:
```json
{"subtype": "stop_hook_summary", "hookCount": 1, "hookErrors": [],
 "hookInfos": [{"command": "...", "durationMs": 56}],
 "hasOutput": false, "preventedContinuation": false, "stopReason": "", ...}
```

**`compact_boundary`** — marks where context compaction happened:
```json
{"subtype": "compact_boundary", "content": "Conversation compacted",
 "compactMetadata": {
   "trigger": "auto", "preTokens": 147040, "postTokens": 10247,
   "cumulativeDroppedTokens": 136793, "durationMs": 104899,
   "preCompactDiscoveredTools": [...]
 }, ...}
```

`compactMetadata` is the key datum for context window monitoring:
`preTokens` and `postTokens` show the before/after, and
`cumulativeDroppedTokens` tracks total information loss across the session.

### `attachment`

Injected context from the harness, chained between user and assistant turns.
Discriminated by `attachment.type`:

- `total_tokens_reminder` — `{"text": "<total_tokens>15000000 tokens left</total_tokens>"}`. Appears before every assistant turn. This is the primary context window budget signal.
- `task_reminder` — pending task list
- `skill_listing` — available skills
- `deferred_tools_delta` — tools added/removed (MCP connect/disconnect)
- `agent_listing_delta` — available agent types
- `mcp_instructions_delta` — MCP server instructions added/removed
- `auto_mode` — auto-mode configuration
- `file` — file content injected (e.g. from Read tool or conversation start)
- `edited_text_file` — file content after an edit, with a snippet
- `remote_session_change` — session URL, commit trailer, PR footer

### `queue-operation`

User prompt queuing. Always paired: `enqueue` when submitted, `dequeue` when processed.

```json
{"type": "queue-operation", "operation": "enqueue",
 "content": "the user's prompt text", ...}
```

Fields: `operation` (`"enqueue"` / `"dequeue"`), `content`, `sessionId`, `timestamp`.

### `last-prompt`

Bookkeeping — records the last prompt text and the leaf UUID of the conversation at that point.

```json
{"type": "last-prompt", "lastPrompt": "...", "leafUuid": "...", "sessionId": "..."}
```

### `atis-latch`

Session state marker. `atis` field is typically empty string.

```json
{"type": "atis-latch", "atis": "", "sessionId": "..."}
```

### `mode`

Session mode changes (e.g. normal, plan).

```json
{"type": "mode", "mode": "normal", "sessionId": "..."}
```

## Conversation flow pattern

A typical turn produces this sequence:
1. `queue-operation` (enqueue) — user submits prompt
2. `queue-operation` (dequeue) — prompt picked up
3. `user` — human message with `origin.kind: "human"`
4. `attachment` (multiple) — deferred_tools_delta, skill_listing, auto_mode, total_tokens_reminder
5. `assistant` (thinking) — extended thinking block
6. `assistant` (text) — text response
7. `assistant` (tool_use) — tool call
8. `user` (tool_result) — tool result fed back
9. `attachment` (total_tokens_reminder) — budget update
10. `assistant` (text/tool_use) — continues...
11. `system` (stop_hook_summary) — hooks run at turn end
12. `last-prompt` — bookkeeping

Steps 7-10 repeat for each tool call in the turn.

## Quirks

- Each assistant content block (thinking, text, tool_use) is a **separate JSONL line**, not one entry per turn. They chain via parentUuid.
- `total_tokens_reminder` attachments appear before almost every assistant line. They are the daemon's best real-time signal for context window budget.
- Tool result `content` has two shapes: a plain string, or an array of `{"type": "text", "text": "..."}` objects. Handle both.
- `compactMetadata` only appears on `compact_boundary` system events. There is no pre-compaction warning — only the boundary marker after it happens.
- The `isSidechain` field distinguishes subagent activity from the main conversation.
- `slug` is a generated human-readable session name (e.g. `"iterative-chasing-volcano"`).
