# S-expression DAGs, and an executable DAG

**Source:** Type 0, 2026-08-23. JSON stays as an optional mode; explore
structuring the DAG as s-expressions — Lisp, Hy, or similar — with the DAG itself
potentially executable.

## The argument, in its strong form

The stated rationale was that JSON is designed for human convenience rather than
AI cognitive ergonomics. That is the weakest version of the case and it is worth
replacing with the specific one, because the specific one is strong:

- **No comments.** Rationale cannot sit next to the thing it explains, so it
  lives in a work order or nowhere.
- **References are string conventions.** A contract id inside a JSON string is
  invisible to the format; nothing can check that it resolves. Every dangling
  reference is a runtime discovery.
- **Deep nesting resists surgical edits.** `dag.json` is edited by CLI subcommands
  precisely because hand-editing it is error-prone.
- **Punctuation overhead** on every node, paid in tokens on every read.

S-expressions fix all four, and symbols-as-references is the one that matters
most: a reference becomes a thing the reader can resolve rather than a string
someone hopes is spelled right.

## "Executable" has three readings, and they should not be decided together

- **Macros over DAG structure.** Generate twelve similar tasks from one form.
  Lowest risk, immediate value, no new trust boundary.
- **The DAG evaluates to a schedule.** The plan is a program; running it produces
  the wave order. Interesting, and mostly replaces `taskdagger_scheduler.py`.
- **Contracts as runnable predicates.** The powerful one. A contract that is a
  callable predicate over an artifact **partly dissolves the operating-mode
  axis**: `spec-only` / `validated` / `enforced` exist because a contract is
  documentation that may or may not be mechanically checked, and if the contract
  *is* the check, "enforced" is just calling it. Worth noting this is the
  clearest thing anyone has proposed that would make WO-20 moot rather than
  answered.

## Cautions — none of these are objections to the direction

- **An executable DAG is arbitrary code arriving in a data file.** taskdagger is
  a skill people install and point at their own repos. Sandboxing is a real
  design problem, not a footnote, and it should be settled before contracts
  become callable rather than after.
- **Prefer the in-house reader to Hy.** Hy is a niche dependency that tracks
  Python releases with lag, and betting the DAG format on it is a supply-chain
  risk. Two in-house precedents already exist — see below.
- **The premise is untested and cheap to test.** That a model reads s-expressions
  better than JSON is asserted, not measured, and models see vastly more JSON in
  training than Hy. This is a half-day experiment — same DAG, both encodings,
  measure retrieval accuracy and token count — and it should run *before* the
  format is committed, not because the intuition is likely wrong but because the
  format is expensive to change afterwards.

## taskdagger already ships s-expressions

This is not a new format decision. `skill/references/design_suite_companion.md`
specifies structural companion nodes as s-expressions —
`(node ID :cat ... :term ... :gloss ... :tags ...)` — and
`skill/references/design_suite_check.py` already parses and validates them.
aimpack, per its own description, supports S-expression instructions.

So the bundle contains a working s-expression representation of a document's
structure, with a validator, today. Extending the form to `dag.json` reuses
proven machinery rather than adopting a language.

It also means this item is **one half of `ai-native-artifacts.md`** — the same
principle applied to the data layer rather than the documentation layer. JSON is
the human-convenience format here; prose is the human-convenience format there.
Decide the principle once rather than these two separately.

## Outcome — 2026-08-31 (design questions only)

**Moved back from `done/` 2026-09-01.** The design questions were resolved by
design/13, but the implementation (CLI migration, DAG format, representation
experiment) is all unbuilt. Filing a specified-but-unimplemented item as done
means it disappears from every future session's view. The questions graduating
does not make the work done.


**Resolved.** Full s-expression grammar, JSON bijection, canonical form, and
validation rules specified in `design/13-contract-sexpr-spec.md`. The cautions
(sandboxing, in-house reader, untested premise) are addressed: the spec defines
a non-executable representation language first, deferring executable predicates;
JSON round-trip is lossless by construction; the representation experiment
(half-day, item B in Design 12 §8) is the next empirical checkpoint.

Migration constraints resolved: JSON stays as interchange (Design 13 §6),
canonical form is defined over structure not syntax (Design 13 §6.2),
CLI changes deferred to implementation phase.

## Migration constraints

- JSON stays as an interchange mode, so the round-trip must be lossless in both
  directions.
- **The contract hash must be defined over the canonical form, not the syntax**,
  or the same contract hashes differently in the two encodings. This collides
  directly with WO-09, which is already about pinning that recipe — do not settle
  WO-09's derivation without deciding this first.
- `taskdagger-cli.py` currently assumes JSON throughout. Whether it grows a
  second backend or a normalising front end is a real fork in the work.
