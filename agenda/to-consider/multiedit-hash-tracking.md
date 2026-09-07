# Automatic hash tracking in multiedit

**Priority:** P2
**Context:** Session ee26da12, rule 9 (inference is for what cannot be computed)

## Problem

Sessions re-read files they just wrote to "verify" them, burning tokens on
full-file reads that serve no purpose beyond paranoia. The pattern:
read → write → read-again-to-check is 2x the necessary reads.

## Proposal

multiedit should track file hashes automatically on every read and write.
The `hash` subcommand already exists. Extend it:

1. On every `read` and `apply`, record `{path: hash}` in a session-local
   tracking file (e.g. `.multiedit_hashes`).
2. Add a `--check` flag to `read` that compares the current hash against
   the last recorded one. If unchanged, print "unchanged since last
   read/write" and skip the content output.
3. Add a `stale` subcommand: `./multiedit stale path1 path2` that reports
   which files have changed since last seen.

This turns "has this file changed?" from a full-file read into a stat+hash,
saving the entire content retransmission through the context window.

## Design notes

- Hash tracking is per-session, not persistent across sessions
- The tracking file lives in a temp location, not in the repo
- Work order hashes (sha256, 12-char) use the same algorithm
- multiedit already computes hashes; this just remembers them
