# One-shot wash as primary method

**Priority:** n/a (direct instruction from Type 0)
**Status:** Done
**Completed:** 2026-08-30

## What was done

Made the one-shot context window wash the default wash method. The one-shot
prompt exploits autoregressive token generation: each successive token evaluates
the full context window, so by item 80 the model has implicitly scanned items
1-79 and repetition is low-probability. This replaces the multi-pass cycle as
the default while keeping multi-pass available via `--multi-pass`.

## Changes

- `skill/references/wash.md`: Rewritten. One-shot is primary, multi-pass is
  optional backup under `--multi-pass`.
- `skill/references/washing_machine.py`: Added `ONESHOT_PROMPT` constant,
  `compose_oneshot()` function, `--multi-pass` flag. `cmd_start()` defaults to
  oneshot mode. `cmd_load()` closes oneshot cycles on first load. `cmd_prewash()`
  guards against oneshot mode (prewash is subsumed). `cmd_status()` shows the
  oneshot prompt when cycle is open.
- `CLAUDE.md`: Removed WO-17 outstanding block (spec now exists). Added vaccine
  for multiedit cross-block failure mode.
- `dist/taskdagger.skill`: Rebuilt.

## Outcome

One-shot is now the default. A `start` without `--multi-pass` emits the one-shot
prompt and closes on the first `load`. Multi-pass machinery is fully preserved
under the flag.
