# WO-01 — Freeze gate checks contract consistency, not just fixture presence

**Status:** Done.
**Outcome:** Six checks added to `freeze-contract` in `taskdagger-cli.py`:
fixture presence (happy + error), self-contradiction (S2), ABC/signature
agreement (S3), invariant field backing (S1), fixture well-formedness, and
filter subset (dg-005). `--explain` flag emits remediation detail. Tests in
`tests/test_freeze_gate.py` (17 cases covering each defect shape, graceful
degradation without registry, explain flag, and integration). Checks
documented in `skill/references/contracts.md` under "Freeze gate consistency
checks". Existing test suite updated (error-case fixtures added). 125/125
tests pass. Packager check passes.

**Priority:** P1
**Source:** `design/11-dragonglass-execution-findings.md` F6, F14

## Problem

`freeze-contract` verifies one property: that the contract has ≥1 happy-path and
≥1 error-case fixture. Three contracts in the Dragonglass build passed that gate
while being unimplementable as written, and freezing made each defect immutable.

Freezing is the one irreversible act in the protocol. The gate should be the
firewall for exactly the class of mistake that becomes expensive after it.

## Evidence

Four distinct defect shapes, all of which passed the current gate:

1. **Self-contradiction.** `contract-mcp-read-note`'s signature returned
   `{path, frontmatter, body, tags, modified_at}`; its own invariant read
   "semantics identical to REST note-get minus backlinks/created_at", and
   note-get retains `title`. No precedence rule can resolve a contract against
   itself.
2. **Attested ABC declares a method the signature omits.** `contract-store-notes`
   required `isinstance` attestation to `DocumentStore`, which declares abstract
   `search`. The signature never mentioned it, so no conforming class could be
   instantiated at all.
3. **Invariant requires a field the schema has nowhere to put.**
   `contract-parse-frontmatter` returns `raw_frontmatter` and states that
   re-emitting it is what makes the round-trip byte-identical;
   `contract-sync-db-to-vault` requires exactly that. `NoteRecord` had no such
   field, so the value was destroyed at the storage boundary — silently breaking
   the project's stated hard constraint.
4. **Fixture unsatisfiable as written.** `contract-scaffold-frontend-build`'s
   `error-type-error` asserts `stderr_contains: ["TS2322"]`; `tsc` writes
   diagnostics to stdout. Correctly not renegotiated (no consumer depends on the
   stream), but it should not have survived a freeze unexamined.

Defects 1–3 were caught by executor wash passes 30, 34 and 36 — a 37-pass sweep
substituting for assertions.

## Change

In `taskdagger-cli.py`, extend the `freeze-contract` gate. Each check emits a
blocking error with the contract id and the specific inconsistency:

- **Cross-reference consistency.** When an invariant names another contract
  ("identical to X", "same as X minus Y"), resolve X and diff the output field
  sets. Report fields present in one and not the other that the invariant's
  exclusion clause does not account for.
- **ABC/signature agreement.** When a contract mandates `isinstance` attestation
  to a named category ABC, every abstract method that ABC declares must appear in
  the signature. This is the check that would have caught `DocumentStore.search`.
- **Invariant field backing.** Every field an invariant names as required must
  appear in the signature of the contract that stores or transports it. Where the
  producing and consuming contracts are both in the DAG, this is checkable
  statically.
- **Fixture executability.** At minimum, structural: assertions naming a stream,
  exit code, or file path must be well-formed. Full execution is out of scope for
  `spec-only` mode — flag rather than run.
- **A filter another contract must survive is part of the frozen surface.** From
  `dg-005`, whose prevention note states the rule directly: *"When one contract's
  output must survive another's filter, make the filter's allowlist part of the
  frozen surface rather than an implementation choice."* `contract-ui-wikilink-render`
  emitted `<a data-href>`; `contract-ui-md-render`'s sanitizer allowlist was
  `{class, id, title, lang, dir}` with no `data-*` carve-out and ran
  unconditionally afterwards, so the attribute was stripped before reaching the
  DOM and the contract was unimplementable as written. Where a contract's output
  passes through another contract's filter, sanitizer or validator, that
  filter's accept-set must be declared in the frozen surface — otherwise the
  producer is contracting against an implementation detail the consumer is free
  to change. Statically checkable once declared: assert the producer's emitted
  attributes/fields are a subset of the filter's declared accept-set.

Add a `--explain` path so a failure prints what to fix, not just that it failed.

Document the checks in `skill/references/contracts.md` under the freeze
requirements, so contract authors write to them rather than discovering them.

## Acceptance

- Each of the four defects above, reconstructed as a minimal fixture case, is
  rejected by `freeze-contract` with a message naming the actual problem.
- All 29 contracts Dragonglass froze legitimately still pass. Regression-check
  against `dragonglass:dag.json` — a gate that fails valid contracts is worse
  than the current one.
- `python3 -m pytest tests/` passes.
- `python3 scripts/package_skill.py --check` passes.

## Note: the executor offered to build this and was never taken up on it

Closing line of transcript 1679:

> I can turn the three documentary checks into actual validation code against
> `dag.json` if you want it as an artifact rather than a conclusion — **the
> field-flow one would have flagged `raw_frontmatter` in about ten lines.**

The session ended before that happened. Treat "ten lines" as the real scale of
the field-flow check: this work order is not a research task, and the three
documentary checks are small. If any part of it starts looking large, that is a
signal the scope has drifted past what the evidence supports.

## Notes

The ABC check needs the category registry to resolve the ABC. In Dragonglass that
is the vendored EBC seed; in general it may be absent. Degrade to a skip with a
notice, never a hard failure — a project with no registry must still be able to
freeze.

Do not add a check that requires executing project code. The gate runs in
`spec-only` mode where no implementation exists yet, which is the entire point of
freezing early.
