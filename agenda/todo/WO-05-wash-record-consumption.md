# WO-05 — Consume wash records; trigger AARs at milestones

**Priority:** P3 — demoted from P2 on 2026-08-30 by Type 0. See the scope
note below; the two halves of this work order fared very differently.
**Source:** `design/11-dragonglass-execution-findings.md` F1, F13

## Scope after the one-shot refactor — 2026-08-30

Type 0: *the wash orders are less important now, we refactored the wash and those
work orders are for the old method which is now retained just as a potential
backup method.*

This one splits, and the split is uneven. Verified against
`skill/references/washing_machine.py` at `c84c39941bdd`,
2026-08-30T09:59:15Z — recompute with `sha256sum <path> | cut -c1-12`; a
different hash means relocate by the anchors below.

**Gone with the old method.** Pass counts, yield shapes and restatement frequency
are the aggregates a multi-pass cycle produces. One-shot closes on the first
`load` (line 871, anchor `cycle.get("mode") == "oneshot"`) and records
`clean_on_pass` as 1, so those series are degenerate by construction. The "reader"
half of this work order loses most of its subject.

**Untouched by the refactor.** Slot discipline is mode-independent — one-shot
submits through the same `load --json '{"slot_a": [...]}'` interface, so slot C
still fills and an undrained C pile is still a project accumulating
known-unknowns. And the AAR trigger has nothing to do with wash mode at all: it
is a gate in `executor.md` that says when a report gets emitted, and the failure
it fixes was that none existed.

**Suggested reshape**, if this is ever picked up: keep the slot C drainage
listing and the `executor.md` AAR gate, keep the Dragonglass numbers in `aar.md`
as historical evidence about the multi-pass method, and drop the aggregate
reader unless `--multi-pass` gets real use.

## Type 0's stated intent — the cross-session knowledgebase

From the executor session transcript, lines 1681 and 1692. This is a planned
taskdagger feature, not just a gap:

> one thing I'm planning on adding to taskdagger is for the **machinewash results
> and after action reports to get collected from every wash and every session and
> fed into a central knowledgebase** so that we can learn from all of the stuff we
> encountered and **preemptively solve problems before they exist** by
> anticipating them in advance, but I haven't decided on a proper mechanism for
> that yet — [1681]

> a decent fallback would be that if whatever mechanism we would use isn't
> available, we should just send the after action reports along with the rest of
> the deliverables in a folder like `.after-action-reports/` […] every session
> include its timestamp and uuid or unique name […] as well as the
> harness/environment type as the subfolder name or maybe like
> `.after-action-reports/claude-cloud/2026-08-03-UTC-HH-MM/` […] I'm not picky
> about schema at the moment as long as it's complete and all the info is in
> there — [1692]

The fallback is already implemented — that is exactly what the Dragonglass AAR
folder is, and its layout is the worked example. The central mechanism is
undecided and explicitly left open.

**The constraint that makes this hard.** The AAR's own closing guidance
contradicts the naive implementation:

> Do not inject past findings into a wash context. A wash aims *away* from what is
> already surfaced, so a retrieved corpus would suppress the sweep precisely where
> it was meant to sharpen it. Run accumulated knowledge as **checks** before the
> wash.
>
> Harvest **shapes and detectors**, not findings.

So the knowledgebase cannot be a similarity-retrieved corpus fed into a washing
agent — that reproduces the exact attention-steering failure that let the
documentary defects through (`wash-analysis.md` F4). It has to compile into
assembly-time validators (WO-01) and freeze-time probes (WO-02) that run *before*
the wash, clearing ground rather than describing it.

Design implication: the unit of storage is a **shape with a detector**, not a
finding. `defect-shapes.md` S1–S9 is the prototype.

### The architecture the executor proposed (transcript 1689)

Not a corpus — a **promotion pipeline**:

```
raw finding  →  shape  →  mechanical detector (if mechanizable)
                       →  gate question       (if not)
```

**Only the last stage ships.** A raw finding is project-specific and worthless
elsewhere; a shape generalises; a detector runs. Four of the eight shapes
identified were mechanizable immediately, which the executor called "the
highest-value slice and a small amount of code."

### Two failure modes to design against — both easy to miss

**Survivorship.** This is the one that quietly ruins the whole idea:

> The KB only records defects that were **found**. Anything that shipped silently
> never enters, so the corpus systematically **over-represents the catchable and
> under-represents the dangerous**. […] when a bug surfaces later in the
> lifecycle, file it retroactively against the phase that should have caught it.
> Otherwise you're **training on your successes**.

So the pipeline needs a back-channel: a defect found at integration, in
production, or by a user must be filable against the phase that should have
caught it, not only against where it was noticed. Without that, the KB gets
progressively more confident about exactly the defect classes that were never the
problem.

**Slot B is the half that generalises best.** Currently the underrated slot:

> Rejected findings carry judgment **with rationale** — "considered renegotiating
> the frozen fixture, rejected because it invalidates the hash for seven
> consumers, recorded as interpretation instead." That's **precedent**, and it's
> more directly reusable than slot A, because **the next executor faces the same
> decision rather than the same bug.** A KB that only harvests slot A throws away
> the half that generalizes best.

Any reader or schema built here must treat B as first-class. The obvious
implementation — harvest slot A, ignore the rest — is the wrong one.

## Problem

Two halves of the same gap. Wash records are written and never read; AARs are
specified and never emitted. Together they mean the protocol produces evidence
about itself and then discards it.

`aar.md` already says wash records "are the only measured data the system
produces about its own gates, and nothing reads them yet" and lists exactly what
is worth pulling out. The specification is done. The consumption is missing.

## Evidence

**Nothing read the record.** The Dragonglass executor cycle sat unread for six
days and contained, among 43 slot A findings, the three frozen-contract defects
that drove every renegotiation in `dag-assembly-notes.md` §9 — found at passes
30, 34 and 36. The curated notes captured the defects but not the fact that they
arrived that late, which is the finding with implications for the protocol.

**Nothing emitted an AAR.** Executor wash pass 28, verbatim: *"No after-action
report has been emitted or even considered at this milestone, and Phase 4 exists
in the workflow specifically for it."* The sweep caught the omission because
Phase 4 has no trigger — it is a phase that happens if someone remembers.

**What the corpus already answers.** `aar.md` notes that every `wash.*` threshold
is "set from anecdote" and these records "are what would replace guesses with
numbers." One cycle already contradicts an intuition: the yield shape flattens to
1 per pass after pass 3 and stays there, so any threshold keyed to falling yield
would have closed this cycle ~20 passes before its most valuable findings.

## Change

**A reader.** Add a script (`scripts/wash_report.py` or a CLI subcommand) that
reads `.taskdagger/wash/*.json` and emits the aggregates `aar.md` already names:
pass counts and yield shapes by phase, slot A:B:C ratios, restatement frequency,
slot C carry-over, and finding categories. Output should be pasteable into an
AAR. It must handle an open or abandoned cycle without crashing (see WO-04).

**Slot C drainage.** `aar.md` calls an undrained C pile "a project accumulating
known-unknowns." The reader should list open C items across all cycles — that
list is the single most actionable thing in a record and currently nobody sees
it. Dragonglass's cycle left 33.

**An AAR trigger.** In `skill/references/executor.md`, make emission a gate rather
than an intention: emit at each chunk verification boundary and at whole-DAG
integration. It can be short. The failure was that none existed, not that they
were thin.

**Record the Dragonglass numbers.** Add the corpus to `aar.md` as the first
worked example — 37 passes, A/B/C 43/21/33, defects at 26–36. It converts "long
cycles are legitimate" from assertion into evidence, and it is the only such
evidence that exists.

## Acceptance

- The reader runs against `dragonglass:.taskdagger/wash/` and reproduces the
  aggregates in `design/11` §2 without hand-counting.
- Open slot C items are listed across cycles.
- `executor.md` states when an AAR is emitted, at a specific gate.
- `aar.md` carries the Dragonglass numbers as its first real data point.
- `python3 scripts/package_skill.py --check` passes.

## Notes

The reader is repo tooling, not shipped skill content — `scripts/` is never
packaged. If it should ship, it belongs under `skill/references/` and must be
text-only and parse cleanly, per the packager's checks.

Do not build aggregation across projects yet. One corpus does not support a
schema for many, and guessing at one now will be wrong in the way `wash.*`
thresholds are currently wrong.

**Do not surface aggregate statistics to a washing agent.** Yield shapes and pass
counts are exactly the information `CLAUDE.md` keeps away from it. This tooling is
for operators and for AARs written after a cycle ends.
