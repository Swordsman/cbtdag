# Dogfood taskdagger v2 on itself — Phase 0 design suite

**Claimed:** unclaimed (reclaimed 2026-09-06 — prior session ended, claim stale per agenda rule 3)

**Priority:** P1
**Created:** 2026-08-31
**Source:** Type 0 direction, this session

## What

Use taskdagger's own brownfield protocol to plan the next round of work on
taskdagger itself. First real exercise of v2.0 since Dragonglass. First use of
the brownfield extraction protocol (`agenda/done/brownfield-adoption.md`).

Start at Phase 0: build the design suite for taskdagger's next version.

## Why this is the right dogfood

- Exercises brownfield adoption (observed contracts on existing code)
- Exercises the full design suite (6 documents) against a project with existing
  design material
- First measured evidence since Dragonglass PoC
- The recursion is load-bearing: a system that can't plan its own next version
  has no business planning anyone else's

## Scope — the raw input

The 9 `to-consider/` items are the candidate work, plus one new feature
identified this session:

**New feature (highest priority):**
- **Context-cache / session-bootstrap mechanism.** Every project taskdagger
  manages should produce and maintain a pre-computed context artifact that gives
  a new session full situational awareness in a single tool call, zero
  exploration. This is the `knowledgebase-mechanism` and
  `modularity-and-file-index` items unified into a concrete deliverable. Not
  just for taskdagger's own repo — a feature of the system itself.

**Existing to-consider items (assess during Phase 0):**
- Shipped documents optimised for neither reader (register separation)
- Modularity principle + tracked file index (feeds context-cache)
- Cross-session knowledgebase mechanism (subsumed by context-cache)
- Repo-state convention + workspace setup check
- Work orders citing spec by section
- Prewash redactions
- Rename CLI importable (hyphen bug)
- Repo exploration findings (2026-08-30)
- AI-native artifacts

## How to start

1. Read `skill/references/design_phase.md` — it governs Phase 0
2. This is brownfield, so per `brownfield-adoption.md`: build a normal design
   suite for the work going forward, not a reconstruction of what was
3. The existing design material (`design/11`, `design/12`, `design/13`) is
   history/evidence, not the suite — the suite is new
4. Extract observed contracts only at boundaries the new work touches
5. The design suite's mission statement should capture: what is taskdagger
   becoming in this iteration, and what does it need to do that it can't yet

## Files

Verified 2026-08-31T22:00:00Z — recompute with `sha256sum <path> | cut -c1-12`.
A hash that no longer matches means the content below may be superseded.

| File | Hash | Why |
|---|---|---|
| `agenda/done/brownfield-adoption.md` | `8c2be9abd27e` | The brownfield protocol — how to apply taskdagger to existing code |
| `skill/references/design_phase.md` | `72f572d946cd` | Governs Phase 0, the six-document suite |
| `agenda/to-consider/*.md` | — | Raw input: 9 candidate work items |
| `agenda/README.md` | `9b89e498c97a` | Current state summary |
| `design/12-contract-hierarchy-and-sexprs.md` | `d06b016c901a` | Contract hierarchy, s-expressions, brownfield decisions |
| `design/13-contract-sexpr-spec.md` | `7d8f0c081683` | S-expression contract spec |

## Context-cache design notes (from this session)

Type 0's framing: "optimal, single tool call delivery of all necessary bootstrap
context, requiring zero exploration, not just for taskdagger but for all projects
handled by taskdagger."

This connects:
- `knowledgebase-mechanism` (intent settled, mechanism open)
- `modularity-and-file-index` (structural backbone)
- The existing SKILL.md routing table (progressive disclosure by phase)

The design question: how does taskdagger's lifecycle automatically produce and
maintain this artifact? Not a one-off compression — a durable maintained output.

**Important context from Type 0.** Taskdagger has been used across ~100 projects
over approximately a year in earlier incarnations (tdag, cbtdag). v2.0 is
substantially enhanced with untested features. The dogfood is testing the new
features, not the concept — expect something to break.

**2026-09-01 session also built:** the `.tdagger/manifest/` system (see
`agenda/doing/manifest-system.md`). This was a detour from the dogfood — Type 0
identified the need during the substrate survey and prioritized it immediately.
The manifest is now infrastructure for the dogfood itself.

**Dogfood progress as of 2026-09-01:**
- Substrate survey: complete (all components documented)
- Boundary identification: 9 boundaries proposed (B1-B9)
- Contract extraction: not started (next step)
- The brownfield protocol resumes at step 3 (extract observed contracts at
  boundaries the new work touches)

Compression techniques mentioned (evaluate during design):
- Structured progressive disclosure (load what phase needs, nothing else)
- The counter-argument: plain English at high density survives human audit;
  exotic compression doesn't. The real lever may be *less content loaded* not
  *same content compressed*. Resolve during design.
