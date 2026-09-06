# littlewing — session history reference

Quick reference for AI sessions working in cbtdag. The tool lives in a sibling
repo (`Swordsman/flight-recorder`); this doc exists so you don't have to clone
and read its source to use it.

## What it does

littlewing archives Claude Code session JSONL logs to a central git repo
(`flight-recorder`), organized by project. It provides search, listing, and
conversation extraction across all archived sessions — cross-project memory
that survives session boundaries.

## How archival works

A `Stop` hook in `.claude/settings.json` fires `littlewing_hook.py` on session
end. The hook copies the session's JSONL from `~/.claude/projects/` to
`flight-recorder/raw/<project>/`. It locates flight-recorder via
`FLIGHT_RECORDER_ROOT` or hardcoded paths (`~/flight-recorder`,
`~/repos/flight-recorder`, etc.).

The hook is fail-open: exit 0 always, stdlib only, 5s timeout, no network.
If it can't find flight-recorder or can't write, it exits silently.

## CLI usage

All commands: `python3 <flight-recorder>/scripts/littlewing.py <command>`.
Session IDs accept unique prefixes (e.g. `73fb` for `73fb986c-...`).

**List sessions:**
```
littlewing list --project cbtdag
littlewing list --since 3d
littlewing list --after-session 73fb
```

**Extract conversation** (for context loading):
```
littlewing conversation 73fb --format markdown -o /tmp/session.md
```

The markdown format uses delta timestamps — first turn is absolute, subsequent
turns show `+Xm`, `+XhYmZs` offset from session start. This saves ~66% on
timestamp tokens and makes session pacing immediately visible.

**Search across sessions:**
```
littlewing search "multiedit" --project cbtdag
littlewing search "wash.*cycle" -n 5
```

**Generate digest** (metadata summary — tool counts, files touched):
```
littlewing digest 73fb --stdout
```

## When to use it

**Loading prior session context.** Extract the conversation as markdown and
read it. The dialogue-only format strips tool calls and reasoning, giving
focused context at minimal token cost.

**Finding where something was discussed.** Search across sessions for a term
or pattern. The search is regex, case-insensitive.

**Checking what happened in a session.** List shows duration, turn count, size,
and first message preview. Digest adds tool usage and files touched.

## Output formats

`plain` (text), `markdown` (delta timestamps), `json`, `jsonl` (pipeable),
`sexpr` (Hy-compatible), `mermaid` (sequence diagram). List with
`littlewing formats`.

## Where things live

| Path | What |
|---|---|
| `flight-recorder/raw/<project>/` | Raw JSONL session logs |
| `flight-recorder/digested/<project>/` | Markdown digest summaries |
| `flight-recorder/scripts/littlewing.py` | CLI |
| `flight-recorder/scripts/littlewing_hook.py` | Stop hook |
| `flight-recorder/scripts/formats/` | Output format plugins |
| `.claude/settings.json` (this repo) | Hook wiring |
