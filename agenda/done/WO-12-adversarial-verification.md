# WO-12 — Adversarial verification: split the implementer from the test author

**Priority:** P1
**Source:** Dragonglass AAR `README.md` finding 3; `defect-shapes.md` S7, S8

> **Outcome (2026-08-25).** Adversarial verification section added to
> `executor.md` with the 4-of-7 result, no-peeking property, selection guidance,
> and probe caution (dg-015). Test-authoring brief added to
> `work_order_template.md`. Tests rule in `SKILL.md` extended with authorship
> distinction. Packager validates; 108 tests pass.

## Problem

A single agent writing both an implementation and its tests encodes the same
misreading in both, and the suite goes green. Self-consistency is read as
correctness. taskdagger currently mandates that tests are part of implementation
(`SKILL.md`: "Tests are part of implementation, never a separate task") and says
nothing about who writes them relative to who writes the code.

That rule is right about *scheduling* — tests are not a separate task — and silent
on *authorship*, which is where the failure lives.

## Evidence

The Dragonglass executor identified this mid-build, in wash pass 7, before it had
data:

> Each worker writes BOTH the implementation AND its own transcription of the
> contract fixtures into its own test file. I then re-run that same
> worker-authored file and read '454 passed' as verification. A worker that
> misreads a contract encodes the misreading identically in its implementation
> and in its fixture transcription, and the suite goes green. […] my current
> verification is structurally incapable of detecting it.

It then ran the experiment. Splitting the roles — DeepSeek implementing, a Claude
pilot writing tests **without seeing the implementation** — caught real bugs in
**4 of 7** drone tasks. Two are worth naming because they are invisible to a
self-written suite:

- **S8, inert mechanism.** An `AbortController` was constructed and `.abort()`
  called on supersession, but its signal was never passed to the request, so
  stale responses could still land. The AAR's note on why it survived:
  *"this passed a self-written suite because the author's mental model was 'I
  call abort, therefore aborting works.' It was caught only because a different
  model wrote the tests."*
- A "no results" message erased in the same tick it was rendered.

**S7, tests that cannot fail**, is the same disease in a milder form and appeared
three times: an ordering test where upsert preserved rowid so insertion order
never varied; a traversal test using a literal `..` that httpx normalised out
client-side, so the request never reached the validator; and the frozen fixture
asserting `stderr` where the tool writes `stdout`. Each looks correct, passes, and
exercises nothing.

**The uncomfortable corollary (`dg-015`).** Independent verification is not
automatically safer: the executor twice wrote verification probes with wrong
signatures and nearly reported correct implementations as defective. Splitting
roles changes the error mode; it does not remove it.

## Change

**`skill/references/executor.md`** — document adversarial verification as an
available dispatch pattern, with the measured result attached (4 of 7). Specify
the property that makes it work: **the test author must not see the
implementation.** Seeing it reintroduces exactly the shared-mental-model failure
the split exists to break.

**`skill/references/work_order_template.md`** — the work order needs to be able to
express which half a worker is doing. A test-authoring brief carries the contract,
the fixtures and the acceptance criteria, and explicitly not the implementation.

**`skill/SKILL.md`** — extend the tests-are-part-of-implementation rule with the
authorship distinction, so the two are not read as in tension. Tests ship with the
task; who writes them is a dispatch decision.

**Guard against `dg-015`.** Say plainly that an independent verifier's probes carry
the same error risk as the code under test, and that a probe failing against a
task that reports green is a claim to check, not a defect to report. Cheapest
mitigation: make the probe pass against the contract's own fixtures first.

**Where to apply it.** Not everywhere — it costs a second agent per task. The AAR's
own S7/S8 evidence points at the targets: anything where a mechanism can be
constructed-but-inert (lifecycle, cancellation, cleanup), anything security- or
ordering-critical, and any task whose contract is semantically subtle rather than
mechanically fixtured.

## Acceptance

- `executor.md` describes the pattern, the no-peeking property, and the 4-of-7
  result.
- The work order template supports a test-authoring brief that withholds the
  implementation.
- `SKILL.md`'s tests rule distinguishes scheduling from authorship.
- The `dg-015` caution is stated where a verifier will read it.
- Selection guidance names the task classes worth the second agent.
- `python3 scripts/package_skill.py --check` passes.

## Notes

The S7 gate question is worth lifting verbatim into the template as a cheap
substitute where a full split is not affordable: *"what would have to break for
this test to fail, and is that reachable from the test's inputs?"* It costs one
line per test and catches the can't-fail class without a second agent.

Mutation testing is the mechanical answer to S7 and is out of scope here — note
it as the direction, do not specify it.
