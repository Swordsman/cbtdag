# Session handoff — ee26da12

Written 2026-09-07 from live context, before session end.

## What was done

This session implemented the resolution pyramid architecture for littlewing's
semantic overlay system in flight-recorder, and persisted operational rules
to CLAUDE.md in cbtdag.

### flight-recorder (pushed to main)

**`scripts/overlays.py`** — full rewrite. Replaced flat map-reduce with
hierarchical pyramid:
- Level 1: per-turn tightening. 1:1 transform, `[TURN N] [ROLE]:` format,
  never merges turns. Large sessions chunk via `chunking.py` with global
  turn numbering preserved across chunks.
- Level 2: cross-connecting bridges over groups of tightened turns. Groups
  by conceptual thread, not fixed count. Produces `## [Topic]` sections.
- Level 3+: bridges of bridges, recursive `_generate_synthesis()`.

Six registered overlay types: `l1_tighten`, `l2_bridge`, `summary` (full
pyramid), `bridge` (L2, used by `--enhance`), `decisions` (extraction from
L1 output), `pyramid` (all levels concatenated).

System prompts are stable string constants: `_SYSTEM_L1_TIGHTEN`,
`_SYSTEM_L2_BRIDGE`, `_SYSTEM_L3_SYNTHESIS`, `_SYSTEM_DECISIONS`. Never
interpolated with variable data — cache hits depend on byte-identical prefix.

**Tested on real data:**
| Session | Raw | L1 | L2 | L3 |
|---|---|---|---|---|
| 73fb (36 turns) | ~16KB | 9.5KB | 6.9KB | 4.6KB |
| 23f1 (94 turns, chunked) | ~70KB | 36.5KB | 14.7KB | 9.1KB |

All cached under `overlays/cbtdag/<session-prefix>/`. Overlays dir is
gitignored (regenerable derived data).

Other flight-recorder files (`chunking.py`, `llm.py`, `littlewing.py`,
`littlewing_hook.py`) were written in earlier sessions and not modified
this session.

### cbtdag (pushed to branch claude/little-wing-flight-recorder-hook-l9xiaj)

**`references/littlewing.md`** — updated overlay section to document pyramid
architecture, all six types, chunking.py in layout table, model default
corrected to deepseek-v4-pro.

**`CLAUDE.md`** — two additions:
1. Rule 12 in Operating rules: long-running batch jobs run backgrounded
   with incremental commits when implementation not fully vetted and proven.
2. "Before ending a session" section: handoff while context is hot, agenda
   readback, commit and push. Session-start item 5 updated to point there.

**`agenda/to-consider/multiedit-hash-tracking.md`** — proposal for automatic
hash tracking in multiedit to eliminate redundant re-reads.

## Decisions made

1. **Pyramid over map-reduce.** The original overlays.py used flat
   map-reduce (chunk → summarize each → synthesize). Type 0 explicitly
   rejected this: each turn should be tightened individually first (1:1),
   then bridges built over groups, then synthesized upward. The pyramid
   preserves turn structure at L1 and builds abstraction incrementally.

2. **L1 output format.** `[TURN N] [ROLE]: content` with blank-line
   separators. Turn numbers are global (not per-chunk) for large sessions.

3. **Bridge overlay = L2.** The `--enhance` flag on `littlewing bridge`
   now runs L1+L2 (two LLM passes, not one). Heavier than the old
   single-pass, but produces better output. May want a lighter "quick
   bridge" option eventually.

4. **Rule 12 wording.** "Batch jobs" (not "inference jobs") and "vetted
   and proven" (not just "vetted"). Per Type 0's correction.

## Open threads

1. **Cross-conversation pyramid extension.** Type 0 mentioned extending
   the pyramid across conversations (not just within one). Parked — solidify
   single-session first.

2. **Hash tracking for multiedit.** Proposal in
   `agenda/to-consider/multiedit-hash-tracking.md`. Would eliminate
   redundant re-reads by remembering hashes on read/write.

3. **Enhanced bridge weight.** `--enhance` now runs two LLM passes (L1+L2)
   instead of one. For the common session-start use case, this may be
   heavier than needed. Consider a "quick" mode that skips L1 and bridges
   raw turns directly.

4. **PR #27** is open as draft on cbtdag. Contains littlewing reference
   doc updates and CLAUDE.md rule additions.

5. **Agenda todo/ unchanged.** `dogfood-v2-design-suite` (P1) and
   `manifest-system` still in `todo/`. No agenda items were moved this
   session — the overlay work lives in flight-recorder.

## File hashes (staleness check)

Compute with `sha256sum <path> | cut -c1-12`. If hash matches, line
ranges and quoted text below are good. If not, relocate by grep anchor.

These are the files this session touched or depends on:

- `scripts/overlays.py` (flight-recorder) — `f318ca74e01e` — the rewrite
- `scripts/chunking.py` (flight-recorder) — `0ee8761ae4cd` — unchanged this session
- `scripts/llm.py` (flight-recorder) — `493d9feb9cf3` — unchanged this session
- `scripts/littlewing.py` (flight-recorder) — `5c93118c3399` — unchanged this session
- `references/littlewing.md` (cbtdag) — `b707e8974f7e` — updated overlay docs
- `CLAUDE.md` (cbtdag) — `bac91345817b` — rule 12 + session-end section
