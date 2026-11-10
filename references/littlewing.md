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

**Size guidelines:** Under ~200KB, read it all. Over ~200KB, regenerate with `--enhance`
(the overlay pyramid compresses it), as CLAUDE.md says. The bridge gives continuity with the previous session's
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

Overlays are LLM-derived cached views of raw session data, built as a
resolution pyramid:

    Level 0  — raw turns (the JSONL source, not generated)
    Level 1  — per-turn tightening: 1:1 transform, same turn count,
               noise stripped, signal preserved. Never merges turns.
    Level 2  — cross-connecting bridges: narrative links over groups
               of tightened turns, produced from temporal+size chunks.
    Level 3+ — bridges of bridges, recursively synthesized upward.

Each level is a complete alternative view at a different resolution.
Generated via DeepSeek v4-pro (proxy injected, thinking enabled, no
max_tokens) or any litellm-supported provider. System prompts are
stable constants for DeepSeek prefix cache hits.

**Enhanced bridge** (semantic compression of the context bridge):
```
littlewing bridge --project cbtdag --enhance
```

Falls back to verbatim markdown if the LLM backend is unavailable.

**Generate overlays directly:**
```
littlewing overlay --list-types
littlewing overlay 23f1 --project cbtdag -t l1_tighten --stdout
littlewing overlay 73fb -t l2_bridge --force
littlewing overlay 23f1 -t pyramid --stdout
```

Built-in types:
- `l1_tighten` — per-turn tightening (1:1 transform)
- `l2_bridge` — cross-connecting bridges over turn groups
- `summary` — full pyramid: tighten, bridge, synthesize
- `bridge` — Level 2 bridges (used by `--enhance`)
- `decisions` — decision registry extracted from L1 output
- `pyramid` — all levels concatenated

Cached in `overlays/<project>/<session-prefix>/`, regenerable with `--force`.
Model selection via `LITTLEWING_MODEL` env var (default: `deepseek/deepseek-v4-pro`).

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
| `flight-recorder/scripts/overlays.py` | Resolution pyramid overlay system |
| `flight-recorder/scripts/chunking.py` | Temporal+size turn grouping |
| `flight-recorder/scripts/formats/` | Output format plugins |
| `.claude/settings.json` (this repo) | Hook wiring |
