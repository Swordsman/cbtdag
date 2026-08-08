# Provenance — Dragonglass PoC after-action report

**Copied into this repo:** 2026-08-08
**Source repo:** `swordsman/dragonglass`
**Source commit:** `bc4ee36` ("Persist raw session and subagent transcripts")
**Source path:** `.after-action-reports/claude-cloud/2026-08-04-UTC-03-29/`
**Build reported:** 2026-08-04 03:29 UTC — taskdagger Phase 2, PoC tier, 31/31 tasks

## Why it is here

The findings are about **taskdagger**, not about Dragonglass, and this is where
the protocol is maintained. Every work order in `work_orders/` cites this corpus;
leaving the only copy in a consuming project made each of them depend on an
external repo.

## How it was nearly lost

These files were written to branch `claude/chat-session-tbfvxj` on 2026-08-04 and
2026-08-07 — **after that branch's PR #4 had already been merged** on 2026-08-03.
A merged PR does not track subsequent pushes, so the four commits reached no other
branch, were absent from `master`, and did not appear in fresh clones. They were
found only by searching `git log --all` for a path that was not in the working
tree.

Rescued 2026-08-08: fast-forwarded `dragonglass` master `9469fa2..bc4ee36`. The
full corpus, including transcripts, now lives on that master.

**The transferable rule:** a merged PR's branch cannot be reused for follow-up
work.

## What is here and what is not

Copied — the analytical layer, ~224 KB:

| File | Holds |
|---|---|
| `defect-shapes.md` | **The transferable payload.** 9 defect shapes with detectors; 5 mechanizable as assembly-time validators |
| `wash-analysis.md` | Measured wash behaviour: yields, cost, why the assembly wash missed what it missed, the safety gap |
| `failure-reports.json` | 15 event reports, `dg-001`–`dg-015`, contract defects classed documentary vs empirical |
| `wash-cycle-index.json`, `wash-cycles/*.json` | Per-cycle pass counts and slot yields; 5 raw records |
| `telemetry.json` | Per-worker model, mode, token spend, test counts |
| `session-report.json`, `completion-report.json` | Retrospective and completion metrics |
| `context.md` | **Vocabulary.** Defines executor / worker / pilot / drone. Read before the rest |
| `conventions-snapshot.json`, `environment.json` | The 18 `conv-*` conventions; harness and toolchain |
| `README.md` | The corpus's own index and headline findings |

**Not copied:**

- `transcripts/` — the executor session (4.2 MB) and 35 subagent transcripts
  (14 MB). Not this repo's to carry. They live at the source commit above, and
  they are the only place three things exist: verbatim DeepSeek exchanges inside
  the pilot transcripts, worker tool-call patterns (the only reason `dg-009` was
  observable), and the executor's 37 wash passes as composed. Several findings in
  `design/11` are cited to transcript **line numbers** and resolve only there.
- `provenance.json` — pins repo-local vs external files with hashes, using paths
  relative to the Dragonglass tree. It does not resolve from here. Read it at the
  source commit.

## Reading order

1. `context.md` — vocabulary, or the rest will be misread. Note in particular
   that a **drone** is an external model reached over the API, a **pilot** is a
   worker that drives one, and the drone pattern was *not* part of taskdagger.
2. `defect-shapes.md` — the shapes and their detectors.
3. `wash-analysis.md` — the wash measurements.
4. `design/11-dragonglass-execution-findings.md` in this repo — routes all of it
   into `work_orders/`.

## Two constraints this corpus places on its own reuse

Both from the AAR's closing guidance, and both bind WO-05:

- **Do not inject past findings into a wash context.** A wash aims away from what
  is already surfaced, so a retrieved corpus suppresses the sweep exactly where it
  was meant to sharpen it. Run accumulated knowledge as **checks before** the
  wash.
- **Harvest shapes and detectors, not findings.** A finding is project-specific;
  a shape generalises and usually compiles to a check.

## Status of the numbers

Two figures in this corpus are known to be wrong or unreliable, corrected in
`design/11` §2.1 and WO-11 — do not cite them without reading those:

- `wash-analysis.md` F2 attributes the executor's context size to "carrying worker
  reports of 60k–135k tokens each." A worker's context does not transfer to its
  parent; only its final report does. The figure is worker-*internal* spend.
- `telemetry.json` token totals measure final or reported spend, not cumulative
  billing, so they cannot price a wash that re-bills the full context every pass.
  The "worker wash is 5% of spend" conclusion inherits that undercount.
