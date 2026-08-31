# WO-19 — Session handoff: where next-session instructions live

**Status:** Done — 2026-08-25

**Outcome:** Session handoff section added to `executor.md` — seven conventions: single live-state location (directory-as-state recommended), README not status, declared assumptions, retirement on completion, precedence footers, artifacts must be reachable (AAR emission includes linking), cross-session references need resolvable targets. No new file needed; executor.md already owns phase transitions. Package check and 108 tests pass.

**Priority:** P2
**Source:** Operator direction; observed staleness in `dragonglass` and the
near-loss of the AAR

## Problem

taskdagger is built on disposable contexts — DAG assembly in a fresh session,
workers that see one work order, an executor that compacts and continues. Every
one of those transitions is a handoff, and **the protocol specifies none of it.**
There is no convention for where a fresh session reads its orientation, how it
detects that orientation is stale, or what happens to a handoff document once its
task is done.

The result is that handoff documents rot silently and a fresh session follows
them anyway.

## Evidence

**Stale instructions still phrased as instructions.** In `dragonglass`, four days
after a build that completed 31/31:

- `README.md` — *"**Status:** Pre-implementation. Design phase complete; cbtdag
  DAG assembled […] Ready for Phase 2 execution."*
- `design/NEXT-SESSION.md` — *"**What To Do:** cbtdag Phase 2: Execution. The DAG
  is assembled, seed-reconciled, and verified. Run the build."* followed by
  bootstrap commands.

Both are wrong and neither is detectably wrong. A fresh executor reading either
would re-run a finished build. Note `NEXT-SESSION.md` had already been superseded
once — it carries *"Supersedes: the 2026-07-26 handoff (whose task — DAG assembly
— is complete)"* — so the mechanism exists informally and was simply not applied
the second time.

**The document that mattered had no pointer.** The after-action report was the
most valuable artifact of the entire build and was reachable from nothing. It sat
on a branch whose PR had already merged, absent from `master` and from fresh
clones. It was found only by searching `git log --all` for a path not present in
the working tree. Nothing in `README.md`, `NEXT-SESSION.md`, or any handoff
mentioned it existed.

**And a live one points into a session nobody can open.** WO-17's specification is
"described in another session," with no session id, no export, and no pointer.
That is a handoff to a place the next reader cannot reach.

## Change

**`skill/references/` — handoff conventions**, either as a short section in
`executor.md` (it already owns phase transitions) or its own reference doc wired
into the `SKILL.md` routing table. It must state:

- **One live-state document per project**, named by convention, and it is the
  only place "what to do next" lives. Everything else is reference or history.
- **`README.md` is not a status document.** It describes what the project *is*.
  A `Status:` or `Next step:` line in a README acquires an expiry nobody watches.
- **A handoff declares its assumptions**: date, the commit or state it describes,
  and what it expects to still be true. A reader who finds one of those false
  treats the document as history and stops following it. This is the part that
  makes staleness *detectable* rather than merely present.
- **Retirement is part of finishing.** A completed handoff is marked completed in
  the document. Leaving a finished handoff phrased as an instruction is worse
  than deleting it.
- **Precedence footers** on any document superseding another, naming what it
  overrides. `design/08`–`11` in this repo are the working example.
- **Artifacts must be reachable from the live-state document.** An AAR, a wash
  record, a design note that nothing links to does not exist for the next
  session. If it is worth writing, it is worth one line in the handoff.

**Phase 4 emission should write the pointer.** WO-05 makes AAR emission a gate;
this work order adds that emitting one includes linking it from the live-state
document. That single line would have prevented the near-loss.

**Cross-session references need a resolvable target.** "Described in another
session" is not a pointer. If material lives in a session, the handoff records
the session id and where its transcript is persisted — which is what the
`.after-action-reports/<harness>/<UTC-timestamp>/` convention (WO-05) exists to
provide.

**Apply it here.** `CLAUDE.md` carries the policy and names `agenda/` as the
single live-state location, where **an item's directory is its state** —
`todo/`, `doing/`, `done/`, `blocked/`, `to-consider/`. That is the worked example
the reference doc should point at, and it is a stronger form than a status
document: moving the file *is* the state change, so no status field can disagree
with its own contents and no index can fall out of date. **Type 0 has confirmed the skill should recommend the directory form** rather
than a single handoff file, so specify that rather than leaving it open.

Its one real hazard is worth carrying across too: `doing/` silently accumulates
corpses when a session dies mid-item, so a claimed item records who claimed it
and when, and a stale claim is reclaimable. That is the same failure as the wash
cycle left at `state: "washing"` for six days.

## Acceptance

- Handoff conventions documented in `skill/`, wired into `SKILL.md` if a new file.
- The four properties are explicit: single live-state doc, declared assumptions,
  retirement on completion, precedence footers.
- AAR emission includes linking the report from the live-state document.
- Cross-session references require a resolvable target.
- `python3 scripts/package_skill.py --check` passes; bundle rebuilt if a shipped
  doc changes.

## Notes

Keep it to a page. This is a convention, not a system — the failure was that
nothing was written down, not that what was written was inadequate.

Out of scope but worth doing separately: `dragonglass`'s `README.md` and
`design/NEXT-SESSION.md` are both currently stale in exactly the way this work
order describes, and fixing them is a two-minute edit in that repo rather than
work on the protocol.
