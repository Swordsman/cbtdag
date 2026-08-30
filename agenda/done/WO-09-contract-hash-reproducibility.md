# WO-09 — Contract hash must be reproducible

**Priority:** P3
**Source:** `design/11-dragonglass-execution-findings.md` F11

## Problem

The contract hash keys the replay cache. It is the mechanism by which a fulfilled
contract in one project is reused in another. If the same contract content can
produce two different hashes depending on which tool computed it, the cache
silently misses — and a silent miss looks exactly like a contract nobody has ever
built.

Dragonglass now carries two derivations in one `dag.json`.

## Evidence

`dag-assembly-notes.md` §9.5:

> The two amended contracts' hashes were recomputed with `taskdagger-cli
> contract-hash`, which does not reproduce the assembly-era values stored for the
> other 61 contracts. Their `contract_hash` fields and work orders were updated
> together and verified consistent (0 mismatches across all 31 work orders), but
> these two now use a different derivation from the rest of the file.

And from §7, on an earlier renegotiation:

> The original hash recipe was not reproducible from the recorded formula; the
> new hash uses a documented recipe embedded in the contract's notes:
> `sha256(json.dumps({'signature','invariants','side_effects','fixtures'},
> sort_keys=True)).hexdigest()[:16]`

So the recipe has been re-derived twice, differently, and the authoritative
version currently lives in a note inside one contract in a downstream project.

`README.md` describes the hash as "sha256/16 over signature + invariants +
side_effects + fixtures" — accurate as a summary and insufficient as a spec.
Everything that matters is unstated: key ordering, whitespace, how absent
optional fields are treated, how fixtures are normalised.

## Change

**Pin the recipe.** Specify it exactly in `skill/references/contracts.md`:
the field set, the serialisation (canonical JSON, sorted keys, explicit
separators), the encoding, the hash, the truncation. Enough that two independent
implementations agree.

**Make the CLI the reference implementation.** `taskdagger-cli.py`'s
`contract-hash` should implement precisely that recipe, and the spec should point
at it as authoritative.

**Add a verification subcommand.** Something like `verify-hashes --dag dag.json`
that recomputes every contract's hash and reports mismatches. Dragonglass would
report 61 today. That is the tool that turns this from an invisible cache miss
into a visible inconsistency.

**Version the recipe.** If the derivation ever changes again, contracts hashed
under the old one must remain resolvable. A recipe version recorded alongside the
hash costs almost nothing now and is unrecoverable later.

## Acceptance

- `contracts.md` specifies the recipe precisely enough to reimplement.
- `taskdagger-cli.py contract-hash` matches that specification.
- `verify-hashes` exists and reports per-contract agreement.
- Running it against `dragonglass:dag.json` produces a clear account of which
  contracts are on which derivation.
- `python3 -m pytest tests/` and `python3 scripts/package_skill.py --check` pass.

## Notes

Do not rehash Dragonglass's `dag.json` as part of this. Its hashes are internally
consistent with its work orders (verified: 0 mismatches across 31), and rewriting
them would invalidate that agreement for no gain — the project has no replay
cache to hit. Fix the recipe here; let the downstream project migrate if it ever
needs cross-project replay.

Consider whether the truncation to 16 hex characters is worth keeping. It is a
readability choice with a collision cost that grows with the ecosystem, and the
decision should at least be deliberate and recorded.

## Outcome

**Completed 2026-08-25.**

Changes:
- `contracts.md`: expanded "Contract hashing" section with precise recipe (version 1) — canonical form, serialisation, hash, truncation, and versioning
- `taskdagger-cli.py`: added `verify-hashes` subcommand (recomputes all hashes, compares against stored `contract_hash` fields, exits non-zero on mismatches)
- `taskdagger-cli.py`: `archive-save` now records `hash_recipe_version: 1` in entry metadata
- `executor.md`: added `verify-hashes` to CLI reference
