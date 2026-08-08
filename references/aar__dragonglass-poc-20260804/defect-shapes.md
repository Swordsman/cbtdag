# Defect shapes and detectors

The transferable unit is not the finding. "`NoteRecord` lacks `raw_frontmatter`"
is worthless to another project; "a value produced upstream and required
downstream vanishes at the intermediate contract" is worth a lot, and has a
ten-line detector.

Each shape below was observed in this build. Where a mechanical detector exists,
it should run at assembly time **before** any wash — see `wash-analysis.md` for
why past findings must not enter the wash context.

---

## Mechanizable — should be assembly-time validators

### S1. Value vanishes mid-chain
Contract A produces field `X`. Contract C's invariant requires `X`. Contract B,
which sits between them and must persist it, has no `X`.

*Observed:* `raw_frontmatter` (dg-001). User-visible effect was silent
reformatting of every human-authored note.
*Detector:* for each contract output field, trace its path to consumers; assert
every intermediate contract that persists state carries the field.
*Why a wash misses it:* this is a mechanical invariant, not an attention gap.
Sweeping asks "what am I forgetting"; nothing about a green structural report
prompts you to trace field flow across 63 contracts.

### S2. Contract contradicts itself
A signature and an invariant inside the *same* contract disagree. Common form:
an invariant expressing set arithmetic against another contract ("identical to X
minus Y") that resolves to a different field set than the signature declares.

*Observed:* `mcp-read-note` dropped `title` while claiming parity-minus-two
(dg-003).
*Detector:* resolve set-arithmetic invariants mechanically, diff against the
signature. No precedence rule can fix this class — there is no outer document to
defer to.

### S3. ABC / contract vocabulary mismatch
A contract carries an isinstance invariant against an ABC whose abstract methods
differ from the contract's own surface.

*Observed:* `DocumentStore.search` (dg-002) — and the obvious fix was itself
forbidden by the layering convention.
*Detector:* for any contract with an attestation invariant, diff its declared
methods against the referenced ABC.
*Scoping note:* an initial sweep flagged 27 tasks; the real number was **1**.
Only one contract in 63 actually mandated attestation — the rest carried
`ebc_category` as an organisational label. Detectors must key on the invariant,
not the metadata tag.

### S4. Transient state asserted as invariant
A test asserts an exact set over a resource that later tasks legitimately
mutate, so correct downstream work registers as failure.

*Observed:* twice in one file — an exact 12-file manifest of `src/`, and a
directory-emptiness assertion. Both would have failed on every later task.
*Detector:* flag exact-set assertions (`==` against an enumerated list) over any
directory that appears in another task's `output_artifacts`.

### S5. Two tasks claim one artifact
*Observed:* two work orders mandated tests but owned no test path, the only one
available belonging to a third task (dg-008).
*Detector:* assert every task whose acceptance criteria mention tests owns a test
artifact path, and that no path is claimed twice.

---

## Not mechanizable — need a freeze-time probe or a gate question

### S6. Contract asserts a fact about the world
The contract states how an external tool behaves. Nobody ran the tool.

*Observed twice:* `tsc` writes diagnostics to stdout, not stderr (dg-006); the
MCP SDK has no `mcp.Server` and requires errors be **returned**, not raised
(dg-004).
*Why static analysis cannot help:* these are empirical claims, not documentary
inconsistencies. No amount of reading finds them.
*Mechanism that worked:* the executor instructed the MCP worker to introspect the
real SDK **before building** and report `stuck` on divergence. That caught dg-004
cheaply and early, with a documented interpretation, instead of seven tools built
on a wrong foundation. The same instruction was absent for `tsc`, and that defect
survived to build time.
*Recommendation:* flag any contract whose fixtures or signature name an external
tool, library, or command. Run each such fixture's stated command once at freeze
time — not to assert it passes, but to assert the assertion is **reachable**.

### S7. Test that cannot fail
The test looks correct, passes, and exercises nothing.

*Observed three times:*
- an ordering test that re-put rows into one store, where upsert preserves rowid
  so insertion order never actually varied;
- a traversal test using a literal `..`, which httpx normalises out of the URL
  client-side, so the request never reaches the validator and returns 404 for an
  unrelated reason;
- a frozen fixture asserting `stderr` where the tool writes `stdout`.
*Detector:* mutation testing is the mechanical answer. Cheaper heuristic: a gate
question asking, for each security- or ordering-critical test, "what would have
to break for this to fail, and is that reachable from the test's inputs?"

### S8. Inert mechanism
A safety mechanism is constructed and invoked but never wired, so it silently
does nothing.

*Observed:* an `AbortController` created and `.abort()` called on supersession,
but its signal never passed to the request — stale responses could still land.
*Partial detector:* "constructed, never referenced beyond construction" lint.
*Note:* this passed a self-written suite because the author's mental model was
"I call abort, therefore aborting works." It was caught only because a different
model wrote the tests.

### S9. Inverse operations with uncontracted composition order
Two halves are individually correct; their startup order destroys data.

*Observed:* `ingest_vault` removes DB rows not seen on disk, so running it before
`write_vault` on boot deletes any note an agent wrote but that had not yet been
flushed (dg-007) — silent data loss in precisely the scenario the project exists
to support.
*Gate question:* at any bidirectional sync boundary, "which direction runs first
at startup, and what is destroyed if that order is wrong?"

---

## Meta-observation

Of six contract defects, **three were documentary** (catchable by reading the DAG
alone) and **three were empirical** (only discoverable by executing something).
A blueprint-phase wash, however rigorous, could have caught at most half — and
those three are precisely the ones a validator catches more reliably than a
sweep. The empirical half needs a different instrument entirely.

The corollary for a cross-session knowledgebase: harvest **shapes and detectors**,
not findings. A corpus of past findings retrieved by similarity would reproduce
the attention-steering failure described in `wash-analysis.md`.
