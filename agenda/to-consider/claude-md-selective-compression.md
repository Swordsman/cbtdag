# CLAUDE.md selective compression

**Source:** Branch 24 (PR #24). 2026-09-02.
**Priority:** low (token savings, no functional change)

## What branch 24 did

Compressed CLAUDE.md from 744 to 614 lines. Mostly mechanical: emdash removal,
prose tightening, deduplication between session-start items 3 and 6.

## What was damaging (do NOT carry)

- Session-start item 2 rewritten from specific rule-challenge framing to vague
  motivational language ("you are an LLM, a probabilistic model"). The original
  names Rule 10 as evidence; the rewrite loses that anchor entirely.
- Rule 8 expanded with cognitive-autopsy language Type 0 didn't ask for
- "Code > prose" communication rule removed (it's not redundant)
- Glob/Grep exception removed from multiedit rule (multiedit grep doesn't
  replace cross-repo search). **Trap for future sessions:** a session reading
  the compressed version will think `./multiedit grep` replaces the Glob and
  Grep tools. It does not; it lacks recursive type filtering, cross-directory
  search, and the output modes those tools provide.
- Lost provenance examples (dragonglass README ref, WO-11 references)
- Nudges rule rewritten 4 times in sequence

## Also on branch 24 but not filed elsewhere

- "Never open a message with 'Fair.'" Type 0 preference, committed to
  branch 24's CLAUDE.md but never reached master. Capture or discard.
- Nudges rule softened from "No nudges" to "No frivolous or arbitrary nudges"
  through 4 commits of iteration. Type 0 participated in that iteration, so
  the softened version has more authority than master's current wording, but
  it lives only on the dead branch.

## What was fine (safe to carry)

- Emdash-to-punctuation replacements throughout (mechanical, no signal loss)
- Layout table entries tightened (kept all info, fewer words)
- Packaging section reformatted for readability
- Wash subsystem section trimmed redundant phrases
- Multi-file edits section: minor tightening
- "This session" references changed to "a prior session" (genuinely clearer)

## Integration path

If pursued: apply only the safe-to-carry changes, one section at a time,
verifying no signal loss per section. Do not apply as a single bulk operation;
that's what caused the damage on branch 24.

## Branch reference

- `origin/claude/hook-hardlock-investigation-qi501v` (PR #24)
- Diff: `git diff master...origin/claude/hook-hardlock-investigation-qi501v -- CLAUDE.md`
