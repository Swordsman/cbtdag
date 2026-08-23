# WO-17 — Recursive black-box planning down to axioms (design phase)

**Priority:** P1
**Status:** **INCOMPLETE — source material not in this repo.** Read §1 before
planning any work against this.
**Source:** Operator direction. The substantive description was produced in a
different session and is not present here or in the Dragonglass AAR.

## 1. What is missing, and why this file exists anyway

The operator has named this as one of three protocol additions this round,
alongside drones (WO-16) and the wash fixes (WO-11, WO-04). The concept:

> Recursive black box planning down to axioms during the design phase.

That sentence is the entire specification currently available. The reasoning,
mechanics, stopping criteria and worked examples were described in another
session and have not been recovered.

This work order therefore **reserves the slot and records where it belongs**. It
must not be implemented from the sentence above — that would mean inventing
doctrine and attributing it to the operator, which is the failure mode that
produced four wrong claims elsewhere in this round of work. `axiom` currently
appears nowhere in this repository.

**First action for whoever picks this up: recover the source session.** Until
then this is a placeholder.

## 2. Where it lands — adjacent material that already exists

The concept is not free-floating; several existing documents circle it. Anyone
recovering the source should read these first, because the work will be to
integrate rather than to add.

| Document | Relevance |
|---|---|
| `design/03-transport-congruity-and-hypergranular-composition.md` | Hypergranularity, swappable categories, the abstraction dependency graph. The nearest existing framework. |
| `design/05-interactive-collaborative-blueprint.md` §"Collapse/expand" | "Zoom into a component to see its internal composition… **Infinite zoom — the hypergranular structure is navigable all the way down.**" This is recursive black-box decomposition, described for the blueprint UI rather than as a design method. |
| `skill/references/design_phase.md` | Phase 0, where this would apply. Currently the smallest of the phase docs. |
| `skill/references/chunks.md`, `wash.md` | taskdagger already recurses at **execution** time — "a nested chunk executed as a sub-DAG is a full recursive taskdagger project," washing at its own phase boundaries, with the frozen boundary contract as the recursion invariant. |

That last row is the important one. **The recursion primitive already exists in
the protocol; it just lives in the wrong phase for this.** Execution-phase
recursion bottoms out at a frozen boundary contract. Design-phase recursion would
have to bottom out at something else — presumably the "axioms" — and defining that
stopping criterion is likely the substance of the missing material.

## 3. Questions the recovered material needs to answer

Recorded so the recovery has a target, not as claims about what it says.

- **What is an axiom here?** What property makes a decomposition terminal —
  irreducibility, being a known primitive, mapping to an existing category in the
  EBC registry, something else?
- **What stops runaway recursion?** Design phase has no equivalent of the frozen
  boundary contract, and this round has already shown what an unbounded loop
  costs (WO-11). A depth bound, a cost bound, or a structural criterion?
- **How does it relate to hypergranularity?** Doc 03 argues for very fine
  composition. Is this the method that produces that structure, or a different
  axis?
- **What does it emit?** A deeper design spec, a pre-decomposed DAG, an
  axiom/primitive inventory feeding contract compilation?
- **Where does the black-box boundary sit?** The existing "let black boxes be
  black" doctrine is about *executor/worker isolation at build time*. Applying
  the same words to design-time decomposition risks conflating two different
  ideas under one phrase — worth deciding deliberately rather than by reuse of
  the term.
- **Does it change the wash?** Design-phase wash is on by default. A recursive
  design process has more phase boundaries than a flat one, and per WO-11 each
  wash is expensive.

## 4. Acceptance — provisional

Cannot be finalised until §1 is resolved. At minimum the finished work will need:

- The method documented in `skill/references/design_phase.md`, or in a new
  reference doc wired into the `SKILL.md` routing table (both required —
  `--check` verifies they agree).
- An explicit termination criterion, and a bound that does not depend on an agent
  judging its own completion — the same principle the wash subsystem is built on.
- Integration with, not duplication of, doc 03's hypergranularity framework and
  the existing execution-phase recursion in `chunks.md`.
- `python3 scripts/package_skill.py --check` passing, and the bundle rebuilt via
  the `skill-packaging` skill if a shipped doc is added or changed.

## Update — 2026-08-23

WO-21 (multi-document design suite) is implemented and shipped, including the CHL
structural companion. **This does not resolve WO-17 and must not be read as
resolving it.**

The adjacency WO-21 §5 flagged is now concrete rather than hypothetical, so state
it precisely for whoever recovers the source material. The CHL companion
decomposes a *finished prose document* into addressable nodes and validates the
reference and dependency structure between them — it runs after writing, and its
stopping point is simply "every significant statement has a node." WO-17, from
its one sentence, is a *method for decomposing a system* during design, and its
stopping point is the thing nobody has specified: what makes a decomposition
terminal.

Those are different questions, and the shipped companion answers neither of
WO-17's. `skill/references/design_suite_chl.md` and
`skill/references/design_suite_check.py` are where the CHL work lives if the
recovered material turns out to touch it.

`axiom` still appears nowhere in this repository outside `agenda/` and
`CLAUDE.md`.

## Notes

Do not merge this into WO-16 or WO-11. The operator named three separate
additions; this is the third and it is the only one whose specification is
missing.

If the source session cannot be recovered, the honest path is to have the
operator describe it fresh rather than reconstruct it from this file. A
reconstruction would carry the authority of a work order without the substance of
one, and this directory already documents what happens when a summary outlives
its basis.
