# A helper for multi-file read and multi-file write

**Source:** Type 0, 2026-08-24. "Maybe we should make a helper tool or a helper
script or skill or something for this which makes multi-read and multi-write easy
and straightforward, because that would have massive utility and value going
forward."

## The capability already exists ad hoc

Both halves are one call today. Reads:

```bash
for f in a.md b.md c.md; do echo "### $f"; cat "$f"; done
```

Writes: a single `python3 - <<'EOF'` heredoc applying every edit in one process.
This session used both repeatedly. So the question is not whether it is possible
— it is what the ad-hoc form keeps getting wrong.

## What is actually missing

- **Atomicity.** If edit 3 of 5 fails its `assert old in text`, edits 1 and 2
  have already written. The tree is left half-changed and the agent has to
  reconstruct what landed. Validate all, then apply, or roll back.
- **Dry run.** No way to see the full diff before committing to it.
- **Failure reporting.** A bare `assert` dies without naming which file, which
  pattern, or how near it came to matching. Near-miss context is most of the
  debugging value.
- **Intra-batch drift.** Two edits to one file: the second's anchor may have
  moved because the first inserted above it. Currently handled by hoping.
- **Boilerplate.** The same scaffolding is retyped every time, which is where
  the mistakes come from.

## The strong version — it consumes the work-order Files table

`CLAUDE.md` → "Writing work orders" now requires every work order to carry
repo-relative paths, line ranges, grep anchors, a short hash per file and the UTC
time measured. **That table is already a machine-readable input spec for exactly
this tool.**

A batch helper could take it directly:

1. Recompute each hash; report drift rather than proceeding blind.
2. On a match, use the line ranges. On a mismatch, resolve by the anchor and say
   so.
3. Apply all edits atomically.
4. Emit what changed, and what it could not locate.

That closes the loop the work-order rules opened: the rules make a session's
findings durable, and the helper makes them executable rather than re-read by
hand.

## Scope question — this is the fork

- **Repo tooling** (`scripts/`), used when building taskdagger. Cheapest, no
  bundle impact, no doctrine.
- **A separate skill**, usable anywhere. Widest utility, and it is genuinely
  general — nothing about it is taskdagger-specific.
- **Part of taskdagger's shipped bundle.** Arguable: taskdagger workers do
  multi-file edits against work orders constantly, and the work-order format is
  the input spec. But it also widens the skill from a decomposition protocol into
  a general editing tool, which is a different product.

Not the same decision as whether to build it. Build once, place deliberately.

## Note

Ordinary tool-call batching is separate and already covered by the
`bbdbc-tool-batch` skill. This item is specifically about the atomicity, drift
and reporting gaps above, which batching alone does not address.
