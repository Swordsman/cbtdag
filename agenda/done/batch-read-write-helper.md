# A helper for multi-file read and multi-file write

**Status:** Done.
**Outcome:** Built as `skill/references/multiedit.py`. Ships with the skill.
Block-addressed batch read/write with atomic apply, scoped string-match
addressing, and the design from this item (granularity, idx:subidx, boundary
pairs). Documented in CLAUDE.md under "Multi-file edits".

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

## Type 0's addressing design, 2026-08-24

Verbatim, because the shape matters and a paraphrase would lose it.

> why not just allow for multiple methods of multiwrite? like actually, maybe we
> could use a hybridization of line based selection and bookmark based selection
> and string match selection, where you'd multiread a number of files, and you
> could specify your desired granularity style, as in, if you said
> "granularity:10" on the multiread, it'd start each multiread like:

```
--|multiread|idx:(which read we're currently on out of the full batch) of (number of reads in the batch)|path:(path to file from cwd)|file:(filename)|start:(starting line)|count:(number of lines included)|end:(ending line)|--

--|idx:(same as for the whole read chunk)|subidx:0|lines:(starting line + 0)-->(starting line + 9)|--
(10 lines)
--|idx:(same as for the whole read chunk)|subidx:1|lines:(starting line + 10)-->(starting line + 19)|--
(10 lines)
--|idx:(same as for the whole read chunk)|subidx:2|lines:(starting line + 20)-->(starting line + 29)|--
(10 lines)
(...etc.)

--|multiread|done|--
```

> and then you could specify which idx:subidx you want to target for a string
> match, and possibly even specify just a unique word or two or string within a
> granularity subidx block to say "I want my replacement string to start here"
> and specify a string within the same block or another block to say "I want my
> replacement string to end here", and you could choose whether you want the
> specified replacement string to overlap with the specified target string and
> remove it, or if you just want to use it as a boundary and not overwrite it

### Why the design is right

**Scoped string match beats whole-file string match.** Today an edit must quote
enough surrounding text to be unique in the entire file. Scoped to a ten-line
block, "the second `return None`" becomes addressable without quoting its
neighbourhood. That is the failure mode of every `old_string` edit, removed.

**`idx:subidx` survives intra-batch drift; line numbers do not.** Insert into
block 3 and every later line number moves, but block 7 still contains what block
7 contained. The addressing is stable across the batch it was issued in, which is
exactly the drift problem listed above.

**Boundary pairs remove the quote-the-whole-span tax.** Replacing forty lines
currently means reproducing all forty exactly. Start-marker plus end-marker
replaces a span without transcribing it — and the overlap/preserve flag is the
distinction between "replace including the markers" and "replace between them",
which is constantly needed and constantly conflated.

### What has to be decided before it is built

1. **Delimiter collision.** `--|` can occur in a file being read — this tool will
   be pointed at source code. Needs a rarer sentinel or an escape rule, or the
   parser can be confused by its own payload. Correctness issue, not cosmetic.
2. **Non-unique boundary within a block.** If the start string occurs twice in
   the block, the rule must be stated. Recommend erroring rather than
   first-match: a silent first-match is how a batch edits the wrong place and
   reports success.
3. **Header overhead.** At `granularity:10` the per-block header is roughly 60
   characters per 10 lines of payload. On the shipped reference set that is a
   real percentage. It may still pay for itself — one failed edit costs more than
   every header in a batch — but it should be measured rather than assumed, and
   granularity should stay per-read as designed.
4. **Blocks cut semantic units.** A fixed grid will bisect a function or a table.
   Cross-block spans are already in the design ("a string within the same block
   or another block"), so the implementation must handle spans from the start,
   not as an extension.
5. **Redundant header fields.** `start`, `count` and `end` are three values with
   two degrees of freedom. Whether `path` and `file` are directory-plus-basename
   or a duplication needs saying. Scaffolding is paid on every block.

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
