# Agenda dynamic indexing

**Source:** Session 2026-09-06, wash finding on branch-24 review.
**Priority:** low

## Problem

The agenda README's "Current state" section is a hand-maintained derivative of
`ls agenda/*/`. It contradicts its own rule 2 ("Status never goes in README.md")
and has gone stale at least once, actively misleading the next session.

## Proposal

1. Remove the "Current state" section from `agenda/README.md` entirely, or
   replace it with a generated-on-demand command.
2. Stale-claim detection (the useful signal staleness carries) becomes a
   mechanical check: items in `doing/` whose claim is older than the last commit
   touching them. A script, not a maintained document.
3. Counts, summaries, done-item inventories are queries, not state. Run them
   when needed.

## Why not just keep it maintained

The directory structure IS the dynamic index. The README summary is a cache with
no invalidation mechanism. Every session that touches agenda items must also
update the README, and the failure mode (forgetting to update) is silent and
misleading. The agenda system was designed so that `git mv` is the state change;
a summary that requires separate maintenance undermines that design.

## Outcome (done 2026-10-17)

Type 0, 2026-10-17: "the count should be dynamic, not stored in a text file.
it should be generated via a script as a report by looking at the agenda
items". Done as point 1 proposed: `scripts/agenda_report.py` prints counts and
open items on demand, and the "Current state" section of `agenda/README.md`
now points at it. Point 3 holds by construction.

Point 2 was narrowed. The report prints each `doing/` item's claim line and
flags a missing one; judging whether a claim is stale stays with the reader.
"A claim older than the last commit touching the item" describes ordinary
progress rather than a dead claim, so it was not adopted as the test.

Covered by `tests/test_agenda_report.py`.
