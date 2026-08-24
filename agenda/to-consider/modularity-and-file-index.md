# Modularity as a stated principle, and a tracked index of every file

**Source:** Type 0, 2026-08-23. Two proposals, recorded together because the
second is the mechanism that would make the first checkable.

## The proposals

1. Architecture should be as modular as possible, at least during development.
2. Every file is tracked in an index saying what it is for and what it does.

## On (1) — taskdagger already answers this, more precisely

`skill/references/chunks.md:103` states the existing doctrine:

> **Why recursion resolves the granularity tension**: coarse, frozen top-level
> boundaries buy parallelism [...] Arbitrarily fine, *provisional* internal
> contracts inside those boundaries buy diagnosis and reuse without freezing
> ceremony [...] The expensive thing was never fine-grainedness — it was
> freezing. Freeze wide at the parent boundary; subdivide freely inside it.

That is a sharper claim than "as modular as possible": granularity is free,
*freezing* is what costs. Restating it as maximum modularity would lose the
distinction that makes it actionable, and "as X as possible" is an unbounded
absolute of the kind `CLAUDE.md` rule 6 warns against — nobody can tell when
they have complied.

**What is genuinely new in the proposal is the qualifier: "at least during
development."** That implies consolidation is permitted afterwards, which
taskdagger does not currently say anywhere. It raises a real question: if the
seams between modules are contracts, and you consolidate two modules after the
build, what happens to the contract that was the seam? Does it become an
internal invariant, get deleted, or stay as a documented boundary that no longer
has a file behind it? Deciding that is the substance here.

## On (2) — the file index is new, useful, and half-derivable

For a project taskdagger built, most of the index already exists: every task
declares its artifacts, so a per-file "what is this for" is a join over
`dag.json` plus the owning task's work order. What it will not cover is files no
task owns — config, fixtures, things added by hand.

For an existing project (see `brownfield-adoption.md`) the index is the opposite:
not derived output but the primary *input*, the thing you must construct before
anything else can be said about the codebase.

**That symmetry is the interesting part.** The same artifact is generated
downhill for greenfield and extracted uphill for brownfield, which makes it the
natural bridge between the two modes.

## Open questions

- **Generated or maintained?** A hand-maintained index rots — this repo's own
  `agenda/README.md` rule 1 exists because of exactly that. A generated one
  cannot describe intent. Likely answer: generated skeleton, required
  human-or-agent description per entry, and a validator that fails when a file
  in the tree has no index entry.
- **Where does it live?** In `dag.json`, beside it, or as its own artifact with
  its own contract?
- **What is a file, for indexing?** Per-file is the obvious unit and may be too
  fine for a large tree. Per-module with a file list under it may be the real
  unit.
- **Does it ship as protocol, or is it a repo convention here?** These are
  different decisions and the answer to one does not settle the other.
