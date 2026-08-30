# Agenda index consistency, and the file-creation gap in multiedit

**Priority:** n/a (maintenance, found while surveying remaining work)
**Status:** Done
**Completed:** 2026-08-30

## What prompted it

A survey of what was left. Three defects turned up before any of the remaining
work orders could be read straight.

## What was wrong

**1. `agenda/todo/WO-17` held two documents.** Commit `505bb3a` wrote the
recovered 186-line specification and left the 117-line placeholder appended below
it, so the file's second half still said

> **Status:** **INCOMPLETE — source material not in this repo.** Read §1 before
> planning any work against this.

and told its reader that the first action was to recover a source session that
had already been recovered. This is exactly the case `CLAUDE.md`'s "retire, don't
abandon" rule names: a finished handoff still phrased as an instruction is worse
than no handoff, because the next session follows it.

**2. `agenda/README.md`'s Current state section was stale on every bucket.** It
claimed 8 todo items against 3, 12 done against 21, 8 to-consider against 9, and
a `blocked/` directory that does not exist — and it still listed WO-17 as blocked
on a missing specification. Its suggested starting order led with WO-01 + WO-02,
both closed.

**3. `multiedit.py` could not create a file.** WO-22 promoted it to "a complete
file-operations CLI" with `mv`, `cp`, `rm`, `mkdir`, `grep`, `hash` and `wc`, but
every write path needs the file to already exist — `edit` reads before it writes.
Creating a file therefore had no route through the mandatory tool, which is the
one situation where reaching for the built-in Write tool looks reasonable.

## What was done

- **WO-17** — placeholder removed, replaced by a `## History` section recording
  what it superseded and where to find it (`git log --follow`, commit `505bb3a`).
  Two things worth keeping were folded upward first: the `design/05` "infinite
  zoom" row into the Files table, and the CHL distinction into Notes.
- **`agenda/README.md`** — Current state rewritten against the directories.
- **`multiedit.py`** — added `new PATH [--force]`, body from stdin, parents
  created, refuses to clobber without `--force`. Four tests in
  `tests/test_multiedit.py`. Documented in `CLAUDE.md` session-start item 3 and
  the CLI reference.
- **`CLAUDE.md` wash section** — "only consecutive genuinely-empty passes
  terminate a cycle" is multi-pass-specific since the one-shot switch, and now
  says so. One-shot closes on the first `load`; the machine still owns closure,
  which is the property both modes protect.
- **`agenda/to-consider/ai-native-artifacts.md`** — its measured line-count table
  is a 2026-08-23 snapshot and `wash.md` went 165 → 213 lines in `505bb3a`, so
  the "93 prose to 4 fence" figure is stale as a number. Noted in place; the
  finding it supports still holds.

## The safeguard

`tests/test_agenda_readme.py`. The README's Current state is an index over the
directories — the exact construct `agenda/` was designed to eliminate — so it
will rot again unless something checks it. The test asserts:

- the declared count for each bucket matches that directory's `.md` count
  (a missing directory counts as 0);
- every item in `todo/` and `blocked/` is named in the section, since those are
  the buckets a session acts on;
- `to-consider/` has one bullet per file, which catches a swap that a count
  alone would miss;
- the root `README.md` carries no `Status:` or `Next step:` line.

Verified to bite: adding an unlisted item to a copy of `agenda/todo/` fails two
of them with the file name in the message.

## Left for Type 0

One question raised in session and not decided: whether the README should
enumerate `done/` at all, or point at `ls` and keep only the synthesis. The
enumeration is the half most likely to rot.

## Answered in session — the wash work orders

Type 0, same session:

> the wash orders are less important, now, we refactored the wash and those work
> orders are for the old method which is now retained just as a potential backup
> method

WO-04 and WO-05 demoted P2 to P3, each with a dated scope note verified against
`washing_machine.py` rather than assumed. The two did not fare alike, which is
why the notes exist rather than a bare priority change:

- **WO-04 is barely touched.** `cmd_start` writes `"state": "washing"` and sets
  the `CURRENT.*` pointer for both modes, so a one-shot cycle that dies before
  `load` leaves the same orphan record. Only the resume-the-accumulator
  acceptance criterion is multi-pass semantics.
- **WO-05 splits.** Pass counts, yield shapes and restatement frequency are
  degenerate in one-shot, which closes on the first `load` — that is most of its
  reader. Slot C drainage survives (slots are mode-independent), and the AAR
  trigger is a gate in `executor.md` that never depended on wash mode.
