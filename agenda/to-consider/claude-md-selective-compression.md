# CLAUDE.md selective compression

**Source:** Branch 24 (PR #24). 2026-09-02.
**Priority:** low (token savings, no functional change)

## What branch 24 did

Compressed CLAUDE.md from 744 to 614 lines. Mostly mechanical: emdash removal,
prose tightening, deduplication between session-start items 3 and 6.

## What was damaging (do NOT carry)

- Session-start item 2 rewritten from specific rule-challenge framing to vague
  motivational language ("you are an LLM, a probabilistic model")
- Rule 8 expanded with cognitive-autopsy language Type 0 didn't ask for
- "Code > prose" communication rule removed (it's not redundant)
- Glob/Grep exception removed from multiedit rule (multiedit grep doesn't
  replace cross-repo search)
- Lost provenance examples (dragonglass README ref, WO-11 references)
- Nudges rule rewritten 4 times in sequence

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
