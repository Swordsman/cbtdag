# WO-03 — Precedence rule between conventions and contracts

**Priority:** P1
**Source:** `design/11-dragonglass-execution-findings.md` F4

## Problem

Conventions (`metadata.conventions`) and contracts both constrain a task, and
they can disagree. No rule anywhere in `skill/` says which wins. Searched: no
precedence guidance exists.

Without a rule, each collision is resolved by whoever hits it, differently, and
the resolution lives in the consuming project's notes where the next project
cannot find it.

## Evidence

Executor wash pass 33, verbatim opening: *"No precedence rule exists anywhere
between conventions and contracts, and I have now hit three separate cases where
they disagree."* The three included `conv-speaks-protocol` saying `reject()` is
deferred while the contract requires it, and `conv-layering` forbidding the
cheapest fix to the `DocumentStore`/`search` conflict (an L1 module importing an
L2 category).

A related collision, same shape: 27 PoC tasks were flagged because their declared
`metadata.ebc_category` demands methods their contracts never name. Scoping it
down took a full sweep — 10 were frontend tasks that `conv-speaks-protocol`
explicitly excludes, and of the rest exactly **one contract in all 63** actually
mandates category attestation.

Dragonglass settled on a rule (`dag-assembly-notes.md` §9.3) that is correct and
worth lifting verbatim:

> `metadata.ebc_category` is an organisational label. A task must attest via
> `isinstance` only where its own contract says so. Where a category ABC and a
> domain contract use different method vocabularies and no attestation is
> required, the domain contract governs.

## Change

Document a general precedence rule, with the ebc_category case as its worked
example.

**`skill/references/contracts.md`** — a "Conventions vs contracts" section
stating the order and the reasoning:

- A **frozen contract** is the strongest constraint. It is immutable and other
  parties have built against it.
- A **convention** governs where no contract speaks. Conventions exist precisely
  to settle what contracts leave implicit — units, orientations, index bases,
  error envelopes — and that is their scope.
- Where a convention and a frozen contract genuinely conflict, that is a defect
  in one of them, not a question of interpretation. It escalates; it is not for a
  worker to resolve silently.
- **Organisational metadata is not a constraint at all.** A label that classifies
  a task does not impose an interface on it. Only a contract does.

**`skill/references/orchestrator.md`** — when declaring conventions, state their
`applies_to` scope explicitly, and check declared conventions against frozen
contracts for conflicts before freezing. Dragonglass declared 18 conventions with
`applies_to` matching, which is why the frontend exclusion was resolvable at all.

**`skill/references/work_order_template.md`** — the work order should say which
conventions apply to this task and note that the contract governs on conflict, so
a worker hitting one knows it is escalation-worthy rather than a judgement call.

## Acceptance

- The precedence order is stated in one place and cross-referenced from the other
  two, not restated three times.
- The ebc_category rule appears as a worked example, generalised beyond EBC —
  the point is about labels vs contracts, and EBC is one instance.
- The work order template carries the "contract governs, conflict escalates"
  line.
- `python3 scripts/package_skill.py --check` passes.

## Notes

Keep this short. The failure was an absent rule, not an under-explained one, and
three paragraphs in `contracts.md` fixes it. Resist expanding it into a
conflict-resolution procedure — the rule's value is that it makes most collisions
not require one.

## Outcome — DONE 2026-08-24

Shipped. `contracts.md` gains a "Conventions vs contracts" section stating the
three-level order: frozen contract, then convention where no contract speaks,
then organisational metadata which constrains nothing. A genuine conflict means
one of the two is defective and escalates rather than being interpreted.

Stated once and cross-referenced from the two places it is met — `orchestrator.md`
Phase 2 where conventions are declared (which also now requires `applies_to` to be
explicit and checked against contracts before freezing), and the Semantic
Conventions block of `work_order_template.md`, which tells a worker to report
`stuck` rather than resolve it.

The ebc_category case is generalised to labels-versus-contracts, per the work
order's acceptance criteria. `--check` passes.
