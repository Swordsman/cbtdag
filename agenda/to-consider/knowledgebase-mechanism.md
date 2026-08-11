# Cross-session knowledgebase — mechanism undecided

**Raised:** 2026-08-08 (from executor session transcript, lines 1681, 1692)
**State:** to-consider — the *intent* is settled, the *mechanism* is not

## What is settled

Type 0, during the Dragonglass build:

> one thing I'm planning on adding to taskdagger is for the machinewash results
> and after action reports to get collected from every wash and every session and
> fed into a central knowledgebase so that we can learn from all of the stuff we
> encountered and **preemptively solve problems before they exist** […] but I
> haven't decided on a proper mechanism for that yet

The fallback is already built and proven: `.after-action-reports/<harness>/<UTC-timestamp>/`,
which is what the Dragonglass corpus is.

## Why this is not yet a work order

The obvious implementation is wrong, and the corpus says so itself. A
similarity-retrieved store of past findings, injected into a washing agent's
context, **suppresses the sweep exactly where it was meant to sharpen it** — a
wash aims away from what is already surfaced, so every retrieved finding becomes
surfaced-by-construction. That is the same shape as the green structural report
steering the blueprint wash off the defect class.

So the KB cannot be a corpus you read. It has to compile into **checks that run
before the wash**, clearing ground rather than describing it. The executor's
proposed shape:

```
raw finding  →  shape  →  mechanical detector  (if mechanizable)
                       →  gate question        (if not)
```

Only the last stage ships. `defect-shapes.md` S1–S9 is the prototype, and four of
those were mechanizable immediately.

## Open questions

- **Storage and retrieval.** If findings are never retrieved into a wash, what
  actually queries the KB, and when? Assembly time (WO-01), freeze time (WO-02),
  or a separate pre-wash gate?
- **Promotion.** Who decides a finding is a shape, and a shape is a detector? Is
  that a human step, a phase-4 step, or automatic?
- **Survivorship.** The KB only records defects that were *found*. Anything that
  shipped silently never enters, so the corpus over-represents the catchable and
  under-represents the dangerous. Needs a back-channel filing late-surfacing bugs
  retroactively against the phase that should have caught them — otherwise it
  trains on its own successes.
- **Slot B.** Rejected findings carry judgement with rationale and are arguably
  more reusable than slot A, because the next executor faces the same *decision*
  more often than the same *bug*. Does the KB store decisions as well as defects?
- **Scope.** One repo, one operator, or genuinely cross-project? That changes
  everything about identity, dedup and trust.

## What would move this to `todo/`

A decision on the query surface — what consumes the KB and at which gate. Storage
follows from that; it does not lead.

## Related

WO-05 (`agenda/todo/`) covers consuming wash records *within* a project and
already carries the two constraints above. This item is the cross-project layer
sitting on top of it, and should not start before WO-05 proves the schema on one
real dataset.
