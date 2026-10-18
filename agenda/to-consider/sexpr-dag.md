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

This is not a new format decision. `skill/references/design_suite_chl.md`
specifies CHL companion nodes as s-expressions —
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

## Direction proposed 2026-10-17 (not decided)

Discussed with Type 0 and recorded before the decisions below are made. Read
it as the shape of a proposal, not a plan.

**Idea.** Fold a constrained spec format into taskdagger so that the spec is the
build plan: one s-expression tree that a linter checks, a glosser renders as
prose, and an exporter turns into the DAG and the work orders.

**Layers.** Every node is a why, a what or a how. The why is authored and never
generated; a what derives from a why, a how from a what, and each node links
upward with `:for`. Lint: a what with no why is unjustified, a how with no what
is untraceable, and a why that nothing serves is unmet unless tagged
aspirational.

**Negatives and open items.** `why-not`, `what-not` and `how-not` record
rejected options with `:reason` and `:revisit-when`. The stances `maybe` and
`maybe-not` mark undecided items with `:decide-when`; nothing freezes on top of
a maybe.

**Qualifiers, not layers.** When, where, which and who qualify a node, with a
small temporal vocabulary: always, never, before, after, until, while.

**Glosses as code.** A gloss is written in symbols, not strings. Each verb in
the closed vocabulary owns a prose generator, and the generated prose is
checked against ASD-STE100-style rules, so the rendering is unambiguous by
construction.

**Safety.** The vocabulary is closed. Specs are read as data and dispatched,
never evaluated.

**Interpreters.** Lint, verify (citations), gloss, schema and `dag.json`
export, work-order generation.

**Citations.** Each carries a URL, an exact quote and a prefix. The verifier
fetches and matches, and returns VERIFIED, NO_MATCH, DEAD or BLOCKED, against
pinned URLs and snapshots.

**Bootstrap.** A minimal reader and the linter come first. Dogfooding is the
leading option: design the next taskdagger version in the new format.

**Open decisions, asked 2026-10-17.**

1. Hy or the in-house reader. This item's own caution prefers the in-house
   reader; Type 0 said "Hy is ideal". Does Hy become the reader, and so a
   dependency of the shipped skill, or only Type 0's own tooling?
2. Source of truth. WO-21 makes the prose mission and spec normative and the
   companions non-normative. Does the tree become the source, with the prose
   generated from it?
3. Independent cross-checks. If 2 is yes, do the scenarios and the walkthrough
   stay hand-written, so they keep their value as independent checks?
4. Dogfood headline. `todo/dogfood-v2-design-suite.md` names the context cache
   as highest priority. Does the fold replace it, sit alongside it, or follow
   it?

The representation experiment is not among them: design/12 already made it
"empirical confirmation, not a gate".

## Migration constraints

- JSON stays as an interchange mode, so the round-trip must be lossless in both
  directions.
- **The contract hash must be defined over the canonical form, not the syntax**,
  or the same contract hashes differently in the two encodings. This collides
  directly with WO-09, which is already about pinning that recipe — do not settle
  WO-09's derivation without deciding this first.
- `taskdagger-cli.py` currently assumes JSON throughout. Whether it grows a
  second backend or a normalising front end is a real fork in the work.
