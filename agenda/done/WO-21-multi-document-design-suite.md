# WO-21 — Multi-document design suite: mission, spec, scenarios, walkthrough, formal companions

**Outcome: implemented 2026-08-23.** Shipped in `skill/`; bundle rebuilt.

## What happened

Type 0 supplied a corrected, fuller specification in session on 2026-08-23
("Document Suite Requirements for Taskdagger Phase 0"). **That text supersedes
§2 and §4 below.** It resolved the open question in §9, restored the rule §10
recorded as truncated, and reversed one decision. The original work order is kept
underneath, unedited, because it is the record of what was captured before the
correction and of four things that capture lost.

### Shipped

| File | Change |
|---|---|
| `skill/references/design_phase.md` | Rewritten. Six-document suite, per-document Contains / Does-NOT / Rules, cross-document consistency, mechanical validation before the wash, multi-model QA, aimpack packaging, versioning, on-disk layout, suite-validation path for a user arriving with a spec already written. |
| `skill/references/design_suite_chl.md` | **New.** Curry–Howard–Lambek companions: the two constraints, node model, DEFINES/REQUIRES/REFERENCED-BY, adjacency matrices, gloss grammar, integrity report, walkthrough correspondence fields. Wired into `SKILL.md`'s routing table. |
| `skill/references/design_suite_check.py` | **New, shipped tool.** Deterministic validator for a suite directory. |
| `skill/SKILL.md` | Pipeline diagram, preservation priority, Phase 0/1 routing rows, the mandatory-suite rule, the Design suite and CHL companion anchors, two new reference rows, the "I have a design spec" reply. |
| `skill/references/orchestrator.md` | Title, role line, prerequisite, initialization branches. Prerequisite is now the Mission+Spec pair, with the non-normative status of the other documents stated. |
| `skill/references/wash.md` | Phase-0 row widened to the whole suite; a paragraph placing `design_suite_check.py` in front of the cycle. |
| `skill/README.md` | Design-phase description. |
| `tests/test_design_suite_check.py` | **New.** 35 tests over the validator. |

### Decisions Type 0 took this session

- **Multi-model QA stays optional.** §4 below is **not** superseded: it is
  strictly optional, recommended only for high-priority or complex projects, and
  must not be written as a default. Type 0's words: "the current phrasing is
  correct, the source was overreaching" — *current* meaning what the repo already
  said, *the source* meaning the pasted specification, which listed multi-model QA
  flat for every Phase 0.

  The implementer read that backwards and shipped it as a default in the first
  commit on this branch. Corrected in the follow-up commit. The wrong version was
  in `dist/taskdagger.skill` on this branch and in draft PR #6; it never reached
  `master`.
- **§9 is answered.** `DEFINES` is a node's `:term` — no separate field. `REQUIRES`
  is a row read across the adjacency matrix, `REFERENCED-BY` a column read down it.
  Nodes keep their four fields; the matrices carry every edge exactly once.

### Judgement calls taken by the implementer, not by Type 0

Each is small, each is visible here rather than only in the diff.

- **`OBJECT` added to the gloss grammar.** The source defines `GLOSS := VERB
  OBJECT [QUALIFIER]*` and enumerates VERB and QUALIFIER but never says what
  OBJECT is. Defined as a hyphenated lowercase symbol — the shape both worked
  examples already use.
- **Worked example corrected.** The source's node 4.2.1 gloss,
  `"constrains dispatch — only-after-committed-checkpoint"`, uses an em-dash
  where the grammar admits only via/for/when/unless/from/to/within/at. Shipped as
  `"constrains dispatch to after-committed-checkpoint"`. A formalism whose
  integrity report demands zero grammar violations cannot ship an example that is
  one; `tests/test_design_suite_check.py` pins both forms.
- **The `root` tag now means something specific**: the document's apex node, the
  one legitimately depended on by nothing, and therefore the one exemption from
  the orphan check. The source lists `root` in the tag vocabulary without saying
  what it selects. Without an exemption the no-orphans rule is unsatisfiable.
- **Companion filenames** are `<document>_chl_v<version>.md`, keeping every suite
  file `.md` as §2.6's `_v0.4.2.md` convention implies.
- **The two stale-text sentences §10 recorded** ("multiple passes needed…",
  "every fix round should include a stale-text sweep…") are folded into
  `design_phase.md` step 4. They are Type 0's words, quoted in §10, and conflict
  with nothing in the corrected text.
- **Protocol reordered so the suite is written before the exit gate.** The wash's
  gate position is unchanged — last thing before Phase 1 — but its target is now
  a written suite rather than a conversation, which is what "the whole suite"
  requires. `design_phase.md` steps 3 through 7.

### Deviation from §8

§8 asks that §5 (the WO-17 adjacency) and §6 (the work-order citation gap) be
"carried into the shipped doctrine as explicit flagged-not-resolved notes."
**They were not, deliberately.** Both are this repository's internal state, and
`CLAUDE.md` keeps live state in `agenda/` and out of durable documents — putting
"WO-17 is unspecified" into a bundle a stranger installs would export our agenda
and acquire an expiry date nobody downstream can see. Both are recorded here
instead: the WO-17 adjacency in `agenda/blocked/WO-17-…`, the citation gap as
`agenda/to-consider/work-order-spec-citations.md`.

### Verification

- `python3 -m pytest tests/` — 61 passed
- `python3 scripts/package_skill.py --check` — passed, 24 files
- Stale-text sweep over `skill/` for singular design-spec language — every
  remaining hit names document 2 specifically, which is correct usage
- `design_suite_check.py` run against a synthetic clean suite (exit 0) and
  against sixteen seeded defect classes (each caught)

### Still open

- **§10's third gap stands.** §2.8 captured three of roughly seven practices from
  the compressed second description. The corrected text Type 0 supplied does not
  carry the remaining ones either, and they were never recovered. Only the
  token-efficiency practices and the journaling principle survive, in §2.8.
- **§5 is still not resolved.** WO-21 shipping does not settle whether the CHL
  companion and WO-17's recursive decomposition relate. Do not treat it as having
  done so.

---

*Everything below is the work order as authored on 2026-08-23, before Type 0's
correction. §2 and §4 are superseded by the shipped documents; §9 is answered
above. Kept for provenance.*

**Priority:** P1
**Describes the repo as of:** `e0200c0` (2026-08-23)
**Source:** Operator proposal, this session (2026-08-23) — the operator
described the suite twice: a first, detailed version (quota-limited partway
through, but by the operator's own account "a more complete version... most of
it"), and a second, shorter version requested afterward. **The first version is
authoritative and is what this work order specifies.** The second is an
explicit compression the operator produced because the first felt
"insufficiently detailed" in review — it corroborates and cross-checks the
first, it does not add scope beyond it. Where the two differ only in
granularity, the first wins.

**This work order captures a proposal. No implementation has happened.**
Nothing under `skill/`, `taskdagger-cli.py`, or `scripts/` has been touched.
Every resolution below marked "Proposed" is exactly that — a recommendation
for whoever implements this, not a settled decision.

## 1. Problem

The design phase currently produces exactly **one** artifact. `design_phase.md`
states its purpose in one line: "Produce a design spec: a complete, standalone
prose document capturing every architectural and functional decision for the
project. The design spec is the irreplaceable source of truth from which
everything else... derives." `SKILL.md`'s core-architecture diagram makes the
same claim structurally:

```
design spec (prose, on disk) → dag.json (contracts + chunks) → work orders (per-task .md) → implementations
```

One document, one audience, one voice, carrying four different jobs at once:
stating what the project *is* and why (intent), stating every decision in
buildable detail (mechanism), being checkable for internal consistency
(validation), and being readable by a human who didn't write it (onboarding).
A single prose document optimized for "zero semantic loss" (`design_phase.md`
Rule 1) and "standalone reconstructability" (Rule 2) tends toward dense,
AI-precision language — which serves mechanism and validation well and serves
onboarding and sanity-checking poorly. Nothing catches a spec that is
internally consistent but wrong, or that a human maintainer would misread,
because the same document is the only thing available to check itself against.

No existing doctrine in this repo addresses this. Confirmed by exploration
across `skill/`, `design/`, `references/`, and root specs: no document defines
a mission statement, a scenarios document, a walkthrough, or any formal
companion-document concept. The nearest adjacent things are the EBC seed
(`references/seed__evolution-by-contract/`, an interface-registry pattern —
unrelated in shape) and WO-17 (see §5 — blocked, its own specification
missing, and explicitly not to be reconstructed from its title).

## 2. The proposal

Six parts. The first four are prose; the fifth is a formal companion to each
of the first four; the sixth is packaging.

### 2.1 Mission Statement

Written first, before any other document — everything downstream is
constrained by it.

**Contains:** what the project is (one paragraph); the concrete problem it
solves (what fails today and why); what the system does, stated as facts, not
aspirations (aspirational items explicitly labeled as such); why this
architecture (the reasoning behind language, component split, substrate —
the major structural choices); competitive position (what it replaces or
outperforms); cooperative position (how it works alongside existing tools);
the invariants — non-negotiable rules the system always obeys, as a flat list.

**Does NOT contain:** implementation details (no section numbers, no data
schemas, no CLI commands — that's the spec); mechanism descriptions (how
things work internally — that's the spec); examples or scenarios (that's the
scenarios doc).

**Rules:** every capability claim is scoped honestly (v1 vs. eventual,
guaranteed vs. aspirational); the invariants list is complete — if it's
non-negotiable, it is here; if the mission and the spec conflict, the mission
is questioned first (it may be overclaiming), then the spec is fixed to match
the corrected mission; written in direct, confident prose — this document
says what the project **is**, not what it might be.

### 2.2 Design Spec

Every architectural and functional decision. The document that gets used to
build — this is `design_phase.md`'s existing "design spec," with structure
made explicit rather than left to emerge freely.

**Structure:** key terms defined before first use (no term used without a
prior definition unless explicitly marked as a forward reference); normative
dependencies stated (what external documents govern, what happens on
conflict); prior art / lineage stated (what this builds on, what it
replaces); an architecture section with component roles, communication model,
and a diagram; one section per major component with full mechanism
descriptions; every DSL form / operation / primitive listed with exact
semantics; every protocol described step-by-step; every record/schema
described at field level; configuration options with defaults; dependencies
with versions; semantic conventions (encoding, timestamps, indexing,
equality — already required by `design_phase.md` §2's existing category, now
given its own authoritative section); scope boundaries (IS / IS NOT lists);
implementation phases ordered by dependency, each referencing the sections it
implements; an open-questions section that is honest — "all decisions
required to begin implementation have been resolved; open questions will
emerge from the first test run" is an acceptable statement, "no open
questions" is not.

**Rules:** self-contained — a cold reader with no conversation context can
build the system from this document alone (this is `design_phase.md`'s
existing Rule 2, restated with the mechanism to satisfy it: section
numbering); every cross-reference uses section numbers (§3.2, §4.4); forward
references permitted but marked or obvious from ordering; every decision
stated, not implied; no stale text — after any architectural change, grep for
text assuming the old model and fix it in the same pass; mechanism
descriptions precise enough that two independent implementers build
compatible systems; subsection numbering correct and consistent throughout;
load-bearing terms (e.g. "monitor," "harness," "interpreter") used
consistently with their definitions — no term drift.

### 2.3 Scenarios

Concrete proof cases, separate from the spec.

**Contains:** one section per scenario; each traces a real-world situation
step by step through the architecture and names which spec mechanisms are
exercised. Coverage should include: the common case, the failure case, the
novel/unknown case, the performance case, the self-modification case, and the
"thing nobody anticipated" case.

**Rules:** every mechanism referenced must already exist in the spec —
scenarios introduce no new mechanisms; scenarios use the current
architectural model, never stale references to superseded designs; written
narratively and concretely — "you type this, this happens, then this" — not
abstractly; each scenario demonstrates something this architecture handles
that an alternative couldn't.

### 2.4 Walkthrough (human-readable blueprint)

A complete parallel blueprint in plain language, same depth as the spec,
different vocabulary.

**Contains:** Part 1, a high-level overview — what the system does, the
players, how they communicate, with analogies; Part 2 onward, section-by-
section coverage of every spec mechanism in plain language; every DSL form
explained in one paragraph (what it does, why it exists); every protocol
explained step-by-step with numbered steps; every architectural choice
explained with its reasoning; decision provenance for every significant
decision — who raised it, who reviewed it, what prompted it.

**Rules:** if a mechanism exists in the spec, it exists here — no gaps; if
the walkthrough can't explain something clearly, that is a signal the spec
may be wrong or the author doesn't fully understand it, and it should be
flagged rather than smoothed over; no jargon without an immediate inline
definition; analogies encouraged; written for a programmer who codes but has
not studied distributed systems, PLT, or formal verification; does not use
spec section numbers in its own prose — it must read standalone — but its
section ordering mirrors the spec's so the two can be read side by side; a
blueprint at full mechanism depth, not a summary ("this is how X works," not
"X exists and does Y").

### 2.5 CHL structural companion (one per prose document)

The formal-logic companion to each of the four documents above. Enforces two
Lambek-calculus-derived constraints: no unsafe references, non-commutative
sequencing.

**Contains:** a grammar definition at the top — categories, verbs,
qualifiers, tags: the constrained vocabulary for every gloss in the file;
every significant statement from the source document as a numbered,
addressable node, each carrying `:cat` (category — notation, component,
mechanism, invariant, form, protocol, record, strategy, thesis, constraint,
metric, role, model), `:term` (canonical name), `:gloss` (a constrained
VERB-OBJECT-QUALIFIER description using the grammar — no free prose), and
`:tags` (searchable attributes: root, frozen, evolvable, safety, primitive,
derived, external, internal, durable, volatile, optional, aspirational);
adjacency matrices for dependency relationships — intra-section (full matrix
when small, edge-list when too large), an inter-section matrix (● structural,
○ reference, `.` none, ↗ forward), and cross-section edge lists for
node-level cross-section dependencies, **each edge stated exactly once, never
duplicated at both endpoints**; an integrity report at the bottom — counts of
unsafe references (target 0), orphaned definitions (target 0), circular
dependencies (target 0), a list of forward references with resolution
locations, a grammar-violation count (target 0), and category/tag coverage.

**Rules:** every term used in any node's dependencies must be defined by
another node; every defined term must appear in at least one other node's
dependency chain — no orphans; dependencies flow forward, later nodes
depending on earlier ones — a backward reference is a forward reference
marked ↗ that must resolve to a later node; no circular dependencies; glosses
conform to the grammar, no free-form prose; **the companion validates the
source** — if it cannot represent a claim from the prose document, that
document has an ambiguity or contradiction needing to be fixed, not
formalized around; node IDs match the source document's section numbering;
the walkthrough's companion specifically adds a `CORRESPONDS-TO` field per
node (the spec section it mirrors) and a `VALIDATES` field confirming
consistency with that section.

### 2.6 Aimpack packaging

All suite documents bundled into a single container.

**Rules:** filename extension `.aimpack.txt` (not bare `.aimpack`), for
platform compatibility; invoke with `--timestamps --checksum sha256 --author
"<names>"`; every document in the package carries the same version number in
its filename (e.g. `_v0.4.2.md`); version bumps on every significant
change — minor for fixes/additions (v0.4.0 → v0.4.1), major for architectural
changes; both prose documents and their CHL companions are included; the
aimpack is the canonical handoff artifact — what gets loaded into a new
session, shared with another model, or archived.

### 2.7 Cross-document consistency rules

After any change to any document: check every other document for staleness.
The spec is the source of truth for mechanisms — walkthrough, scenarios, and
mission must agree with it. The mission is the source of truth for intent —
the spec must implement what the mission describes. CHL companions must be
regenerated, or at minimum re-validated, after any change to their source.
Scenarios reference only mechanisms that exist in the current spec version.
The walkthrough covers every mechanism in the current spec version. A
stale-text grep runs after every architectural change: old terminology, old
section numbers, old component names, old mechanism descriptions.

### 2.8 Practices from the compressed second description, not already covered above

The operator's second pass added a few practices worth recording verbatim
even though the document-suite structure above already implies most of them:

- **Multi-model QA — situational, not default.** See §4's dedicated
  treatment below; not restated here to avoid drift between the two spots.
- **Token-efficient practices.** Propose changes in summary, get confirmation,
  then execute. Ask before large outputs. Prefer targeted edits over full
  regeneration where possible, but regenerate when edits cascade widely enough
  that a diff would be harder to verify than a rewrite.
- **The journaling principle.** "Everything is recorded, perspective is
  adjustable" — the live question is never *should this be journaled* but
  *what zoom level do I need right now*. CHL companions are this principle
  applied to documentation specifically: the zoomed-in, addressable view of
  prose that otherwise has no handle finer than "the whole document."

## 3. Integration points — proposed resolutions

These reconcile the six-part suite with the current one-artifact model
described in §1. **Every item here is a proposal for the implementer to
confirm, not a settled decision.**

**Normative vs. companion documents.** Propose that Mission + Design Spec are
what `orchestrator.md` actually reads for DAG assembly (Mission constrains
intent, Spec carries mechanism); Scenarios, Walkthrough, and the CHL
companions are non-normative — they validate or translate, they never
introduce new mechanism, exactly as §2.3 and §2.4's own rules already say.
Propose `orchestrator.md`'s prerequisite line change from "a validated design
spec" to "a validated design suite (Mission + Design Spec, consistent with
each other)."

**Rule 1 / Rule 2 scope.** Propose Rule 1 (zero semantic loss) applies
suite-wide — every decision discussed must appear somewhere in the suite,
primarily the spec. Propose Rule 2 (standalone reconstructability) applies
specifically to the Mission+Spec pair: a cold reader with only those two must
be able to build the system. Scenarios and the Walkthrough are aids, not
required for reconstructability — consistent with the Walkthrough being "same
depth, different vocabulary" (deliberately redundant, not additive
information).

**Cross-document consistency rules are a validator, not a wash target.**
§2.7's rules — staleness grep, "every scenario mechanism exists in the spec,"
"every spec mechanism exists in the walkthrough," the CHL integrity report's
zero-counts — are all mechanically checkable. This repo already has the
relevant finding on record, from WO-11: *"documentary defects must die before
freeze. They are immutable afterwards and they are mechanically detectable...
Run checks before the wash, never inject their findings into it."* The same
reasoning applies here. Propose §2.7 becomes a deterministic validator step
(a `--check`-style pass) that runs **before** `wash.design`, not a target the
wash sweeps for. Propose `wash.design` keeps its existing timing — once, at
the Phase-0 exit gate — but its documented target in `wash.md`'s Phase-0 table
row widens from "the whole spec against the decision checklist" to "the whole
suite against the decision checklist." The wash is for what attention missed;
mechanical consistency is not that class of problem.

**Versioning is new territory.** This repo currently has no version-bump
scheme anywhere — `dist/taskdagger.skill` uses deterministic content-identity
(an unchanged tree rebuilds byte-identical, no version number involved), and
`agenda/` uses directory-as-state (moving a file, not incrementing a number).
Propose the `_v0.4.2.md` filename convention from §2.6 lives *only* inside
`design_phase.md`'s suite-writing step, scoped strictly to a project's own
design suite. It must never be conflated with taskdagger's own skill-release
process, which has a completely different versioning philosophy (content
identity, not semantic version bumps).

**"Always full," no tiering — a deliberate choice, confirmed by the
operator.** All six parts apply to every project going through the design
phase; there is no lightweight path and no manifest key gating suite size.
This is explicitly a **different axis** from the orchestrator's existing
`spec-only` / `validated` / `enforced` operating modes (which govern
DAG-assembly enforcement level, not design-phase document count) — flagged
here specifically so a future reader does not conflate the two under
similar-sounding names. `manifest.md` needs **no new key** for this; do not
add a tiering mechanism the operator explicitly declined.

**Aimpack packaging scope — confirmed project-design-suite-only.** The
aimpack step in §2.6 packages *the project's* design suite — whatever the
user is building with taskdagger — and is entirely separate from
`scripts/package_skill.py` / `dist/taskdagger.skill`, which packages
taskdagger's own skill bundle. No shared code, no shared config. The new step
belongs in `design_phase.md` (or a new reference doc) and invokes the aimpack
CLI directly with the real flags the tool supports
(`--timestamps --checksum sha256 --author "..."`), independently of the
`.aimpack.txt` hardlink convention `scripts/package_skill.py` already uses for
its own, unrelated purpose.

## 4. Multi-model QA — situational, not default

The operator's compressed second description proposed a formal multi-model
review pipeline (a "Bayes-type" reviewer checking internal consistency, a
"K3-type" reviewer checking against reality, review→fix→re-review to
convergence, external review being more token-efficient than self-review in
the same context window). **This is explicitly not essential for the
majority of projects and must not be written as a default recommendation.**

Propose it be documented as a **situational suggestion**: worth raising only
when a project is particularly important, high-value, or critical to the
user — the doc should name that condition explicitly rather than leave the
threshold to inference, so an implementer doesn't quietly turn it into a
step every project is nudged toward. taskdagger has no built-in multi-model
dispatch mechanism today; cross-reference the existing `deepseek-api` skill
and the drone/pilot pattern (WO-16) as the plumbing that would make "send to
another model for review" concrete, without requiring either.

## 5. WO-17 — flagged, not resolved

CLAUDE.md carries a standing directive: WO-17 ("recursive black-box planning
down to axioms during the design phase") has no recovered specification, and
no session may implement it from its title alone or treat silence as
resolution.

The CHL structural companion (§2.5) bears a surface resemblance — recursive
decomposition into numbered, addressable units, with formal dependency
validation. **This work order does not resolve that relationship, per the
operator's explicit instruction this session.** The two are different on
their face: CHL formally validates prose documents that already exist
(statement-level reference and dependency integrity, applied after writing);
WO-17, from what little is known of it, is about a design-time decomposition
*method* — how a system gets broken down during design until it bottoms out
at "axioms," which is a question about process, not about validating a
finished document. Whoever eventually recovers WO-17's source material should
read this work order first and decide deliberately whether the two relate —
not by default merge into one mechanism, and not by silent omission from
either.

## 6. Work-order citation gap — flagged, not in scope

Today, the only design-phase content that threads into
`work_order_template.md` is `metadata.conventions` — a flat list extracted
from the spec during orchestrator Phase 2 (Normalization). This proposal does
not ask for work orders to cite spec section numbers (e.g. "per Design Spec
§4.2") or scenario references, and doing so is out of scope here. Recorded as
a natural follow-on a future work order could pick up, now that the spec has
addressable section numbers (§2.2) to cite.

## 7. Change

Concrete file-by-file list for whoever implements this:

- **`skill/references/design_phase.md`** — rewritten: six-document output
  instead of one; per-document Contains/Does-NOT/Rules from §2.1–§2.6; the
  versioning convention from §2.6; the aimpack packaging step; the
  validator-before-wash ordering from §3.
- **New `skill/references/design_suite_chl.md`** (recommended, not
  mandatory) — the CHL grammar, category/tag vocabulary, and integrity-report
  rules (§2.5) are large and formal enough to warrant their own reference doc
  rather than bloating `design_phase.md`. If created, it must be wired into
  `SKILL.md`'s routing table — the existing rule ("adding a reference doc
  means creating it under `skill/references/` **and** wiring into `SKILL.md`;
  `--check` verifies the two agree") applies here unchanged.
- **`skill/SKILL.md`** — the core-architecture pipeline diagram, the artifact-
  preservation-priority line, the "Design spec" key-concept anchor, and the
  Phase-0 routing-table row all need updating from singular "design spec"
  language to "design suite" language; add a routing row for the new CHL
  reference doc if one is created.
- **`skill/references/orchestrator.md`** — prerequisite line, per §3
  ("Normative vs. companion documents").
- **`skill/references/wash.md`** — Phase-0 table row's "what you sweep"
  column, per §3.
- **`skill/references/manifest.md`** — **no change** expected, given
  "always full" (§3); noted explicitly so a future implementer doesn't invent
  a tiering key unprompted.
- **`skill/references/work_order_template.md`** — **no change** (§6, out of
  scope here).

## 8. Acceptance

- All six document types (§2.1–§2.6) are specified in `skill/` with their
  Contains / Does-NOT-contain / Rules intact, matching this work order's
  content with zero semantic loss.
- The versioning convention (§2.6, §3) is documented and scoped away from
  taskdagger's own skill-release process.
- The aimpack packaging step is documented with the real CLI flags
  (`--timestamps --checksum sha256 --author`) and is scoped to project design
  suites only — never touching `scripts/package_skill.py` or
  `dist/taskdagger.skill`.
- The cross-document consistency rules (§2.7) are implemented as a
  deterministic validator distinct from the wash, per §3's WO-11-grounded
  reasoning.
- `wash.md`'s Phase-0 row reflects the widened "whole suite" target; the
  wash's timing (once, at the Phase-0 exit gate) is unchanged.
- Multi-model QA (§4) is documented as a situational suggestion tied to an
  explicit "important / high-value / critical" condition — not phrased as a
  default recommendation.
- §5 (WO-17) and §6 (work-order citation gap) are carried into the shipped
  doctrine as explicit flagged-not-resolved notes, not silently dropped.
- If `skill/references/design_suite_chl.md` is created: it is wired into
  `SKILL.md`'s routing table, and `python3 scripts/package_skill.py --check`
  passes (it verifies the routing table and the reference set agree).
- `python3 -m pytest tests/` passes.
- `dist/taskdagger.skill` rebuilt and committed via the `skill-packaging`
  skill once any shipped reference content changes.

## 9. Open questions — need Type 0

**What are `REQUIRES` and `DEFINED` in the CHL node schema?** §2.5's rules say
"every term used in any node's `REQUIRES` must be `DEFINED` by another node,"
but neither appears in the four-field node schema (`:cat`, `:term`, `:gloss`,
`:tags`). Are they a fifth field, derived from `:gloss`, or carried only in the
adjacency matrices? The source description does not say, and an implementer
cannot proceed without knowing.

Recorded rather than resolved deliberately. The whole point of a CHL companion
is that it cannot represent an ambiguous claim — so smoothing over an ambiguity
in the specification *of* CHL would be the exact failure the formalism exists to
catch. This needs Type 0's answer, not a guess.

## 10. Known gaps in this document

Found in review after drafting, all unfixed. Recorded so a future session does
not mistake this document for complete.

- **§2.7 lost two of the operator's stale-text rules.** The second description
  added "multiple passes needed — stale text hides in cross-references,
  examples, and section openers" and "every fix round should include a
  stale-text sweep, not just the targeted edit." Neither is present. §2.8 claims
  to be the catch-all for second-description additions, so it is incomplete on
  its own terms.
- **§2.2 truncated a rule.** The operator's version reads "every decision is
  stated, not implied — *if two options existed and one was chosen, the spec
  says which and ideally why*." Only the first clause survived; the second is
  the actionable half.
- **§2.8 covers three of roughly seven second-description practices.** Audit it
  against the source before treating it as complete.
- **No commit anchor.** §7's file-by-file list assumes the state of
  `design_phase.md`, `SKILL.md`, `orchestrator.md` and `wash.md` as of
  `e0200c0`. If those have moved, re-verify the list before working from it.

The irony is worth stating plainly: a work order specifying zero semantic loss
lost four things from its own source. Fix these before implementing from it.

## 11. Notes

This work order was authored in a single session from the operator's live,
two-part description in chat: the first, detailed version is authoritative
(§2 above draws from it almost entirely); the second, shorter version was a
requested compression, used here only to cross-check and to surface §2.8's
few practices not already implied by the document-suite structure.

At the time of writing, **no code or reference doc under `skill/` has been
touched.** Every item in §3 and §4 is a proposed resolution for whoever
implements this, not a decision already made — the implementer should confirm
each explicitly rather than build against them silently.

**§5 is not settled.** Repeating it here because it is the one place a future
reader is most likely to take a shortcut: do not treat this work order's
existence as resolving WO-17, and do not implement WO-17 from this work
order's contents. The operator's instruction this session was explicit —
flag the adjacency, do not resolve it.

`python3 scripts/package_skill.py --check` and `python3 -m pytest tests/` were
not run against this work order's own creation — nothing under `skill/` or
`taskdagger-cli.py` changed in this session, so both stay green trivially.
They apply once §7's changes are actually made.
