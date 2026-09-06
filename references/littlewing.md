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

## Context bridge (session-start)

The `bridge` command generates a context bridge from the most recent prior
session — the user/assistant conversation as markdown, written to a file for
size appraisal before reading.

```
littlewing bridge --project cbtdag -o /tmp/bridge.md
```

Output (to stdout):
```
bridge: /tmp/bridge.md
session: 73fb986c  2026-09-06 13:31 UTC  7h22m
size: 17634 bytes  296 lines  36 turns (8u/28a)
```

**Size guidelines:** Under ~20KB, read it all. Over ~50KB, read just the tail
(last ~200 lines). The bridge gives continuity with the previous session's
decisions, findings, and open threads.

Use `--exclude <id>` to skip the current session if it has already been
archived (e.g. `--exclude ee26da12`). Without `--project`, it defaults to
the basename of the current working directory.

## When to use it

**Session start.** Run `bridge` to load the previous session's context. This
is the primary use case — it replaces the user having to re-explain what was
done last time.

**Loading a specific session.** Use `conversation` with a session ID when you
need a particular session rather than the most recent.

**Finding where something was discussed.** Search across sessions for a term
or pattern. The search is regex, case-insensitive.

**Checking what happened in a session.** List shows duration, turn count, size,
and first message preview. Digest adds tool usage and files touched.

## Semantic overlays

Overlays are LLM-derived cached views of raw session data — a third resolution
layer alongside raw JSONL and mechanical digests. Generated via DeepSeek (proxy
injected) or any litellm-supported provider.

**Enhanced bridge** (semantic compression of the context bridge):
```
littlewing bridge --project cbtdag --enhance
```

Typically 5-10x smaller than the verbatim markdown — 3KB vs 17KB for a 7-hour
session. Falls back to verbatim if the LLM backend is unavailable.

**Generate overlays directly:**
```
littlewing overlay --list-types
littlewing overlay 23f1 --project cbtdag -t summary --stdout
littlewing overlay 73fb -t decisions --force
```

Built-in types: `summary` (decisions, findings, open threads), `bridge`
(compressed context), `decisions` (structured registry). Cached in
`overlays/<project>/<session-prefix>/`, regenerable with `--force`.

Model selection via `LITTLEWING_MODEL` env var (default: `deepseek/deepseek-chat`).

## Output formats

`plain` (text), `markdown` (delta timestamps), `json`, `jsonl` (pipeable),
`sexpr` (Hy-compatible), `mermaid` (sequence diagram). List with
`littlewing formats`.

## Where things live

| Path | What |
|---|---|
| `flight-recorder/raw/<project>/` | Raw JSONL session logs |
| `flight-recorder/digested/<project>/` | Markdown digest summaries |
| `flight-recorder/overlays/<project>/` | LLM-derived semantic overlays (gitignored) |
| `flight-recorder/scripts/littlewing.py` | CLI |
| `flight-recorder/scripts/littlewing_hook.py` | Stop hook |
| `flight-recorder/scripts/llm.py` | LLM adapter (DeepSeek/litellm) |
| `flight-recorder/scripts/overlays.py` | Overlay system |
| `flight-recorder/scripts/formats/` | Output format plugins |
| `.claude/settings.json` (this repo) | Hook wiring |
