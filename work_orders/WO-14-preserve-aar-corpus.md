# WO-14 — Rescue and preserve the Dragonglass AAR corpus

**Priority:** P1 — do this first; everything else here depends on the source
surviving
**Source:** `design/11-dragonglass-execution-findings.md` §1

## Problem

taskdagger's only real body of evidence about itself lives in a consuming
project, on a branch whose pull request was merged before the evidence was
written, so the commits are stranded — not on `master`, not reachable from any
other branch, not in any open PR.

## Evidence

```
dragonglass @ origin/claude/chat-session-tbfvxj
  bc4ee36  2026-08-07 00:58  Persist raw session and subagent transcripts
  b840a0e  2026-08-07 00:56  Log orchestration and verification failure modes
  5d990f1  2026-08-04 06:55  Make the after-action report self-contained
  aa91842  2026-08-04 03:34  Add after-action reports for the PoC build session
```

PR #4 from that branch merged **2026-08-03 15:47** (`0862614`). All four AAR
commits were pushed to the same branch *after* the merge. A merged PR does not
track subsequent pushes, so none of this reached `master`; a fresh clone of the
project does not contain it, which is how it went unnoticed.

Contents at risk: `defect-shapes.md` (9 shapes with detectors — the transferable
payload), `wash-analysis.md` (the only measured data on wash cost and behaviour),
`failure-reports.json` (15 event reports, `dg-001`–`dg-015`),
`wash-cycle-index.json` and the raw cycle records, `telemetry.json`, plus 18M of
executor and worker transcripts.

Every work order in this directory cites it.

## Change

**Rescue it in the consuming project first.** The four commits need to reach a
branch that will survive — a fresh branch off current `master` with the AAR
directory cherry-picked, and a new PR. Do not push further work to
`claude/chat-session-tbfvxj`; its PR is merged and cannot track new commits. This
half belongs to whoever owns the Dragonglass repo and is recorded here because
this is where the dependency is.

**Copy the analytical layer into this repo.** The findings are about taskdagger,
not about Dragonglass, and they belong where the protocol is maintained. Suggested
`references/aar__dragonglass-poc-20260804/`:

- `defect-shapes.md`, `wash-analysis.md`, `README.md`, `context.md`
- `failure-reports.json`, `wash-cycle-index.json`, `telemetry.json`
- `wash-cycles/*.json` — five records, ~100 KB, the entire measured corpus

**Leave the transcripts where they are.** 18M of raw session data is not this
repo's to carry, and `provenance.json` already pins what everything derives from.
Reference them by commit.

**Mind the packaging rules.** Anything under `references/` here is working
material and is never packaged — confirm against `scripts/package_skill.py`,
which reads only `skill/`. Keep it text-only regardless. Update the layout table
in `CLAUDE.md` with the new directory and its never-packaged status.

**Record the provenance.** Note the source commit, that it was rescued from a
stranded branch, and the date. A copied corpus with no pointer back is the next
thing to go stale.

## Acceptance

- The four commits exist on a branch with an open or merged PR in the Dragonglass
  repo, reachable from `master`.
- The analytical layer is present in this repo with provenance recorded.
- `CLAUDE.md`'s layout table covers the new directory.
- `python3 scripts/package_skill.py --check` passes and the bundle is unchanged
  — nothing copied here may alter what ships.

## Notes

The failure that stranded these commits is worth recording somewhere durable:
**a merged PR's branch cannot be reused for follow-up work.** Later sessions kept
pushing to a branch whose PR was already closed, and four commits of the most
valuable output of the entire build went nowhere. That is a process rule, not a
taskdagger rule, but it is the reason this work order exists.

Do not copy `provenance.json` without checking it — it pins repo-local versus
external files with hashes, and those paths will not resolve the same way from
this repo.
