# Flight-recorder self-management awareness

Priority: P3

## Problem

Sessions working in flight-recorder may not know it's designed to be
self-managing. If a session hits a permission block or hook friction
(like the git history-rewrite hook), it should know that flight-recorder
is meant to handle its own housekeeping — archiving, overlay generation,
cache management — without manual intervention.

## Proposal

Add a note to cbtdag's CLAUDE.md (in the flight-recorder connection
section, item 7) or to flight-recorder's own CLAUDE.md stating that
flight-recorder is a self-managing repo and sessions should treat it
accordingly.
