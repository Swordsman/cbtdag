# Work orders that cite the spec by section

**Raised:** 2026-08-23, on implementing WO-21.
**Priority if it becomes a task:** P3.

## The gap

Today the only design-phase content that reaches a worker is
`metadata.conventions` — a flat list the orchestrator extracts from the spec in
Phase 2 (Normalization). A work order says what to build and what conventions
bind it. It never says where in the design that came from.

That was reasonable while the spec was one prose document with no addressable
interior: there was nothing to cite. WO-21 changed that. The spec now carries
correct, consistent section numbering by rule, and every statement in it has a
node ID in the structural companion that matches. A work order could now say "per Design
Spec §4.2" and mean something a worker could act on.

## Why it is not obviously a good idea

A work order is deliberately self-contained — task, contracts, chunk boundary
context, operating mode, nothing else. That is what makes it portable across
harnesses, models, machines and time, and what keeps a worker from reading the
project it is not supposed to see.

A citation is only useful if the worker can follow it, and a worker that can
follow it has the design suite in hand. So the real question is not "should work
orders cite sections" but **"does a worker get the spec at all, and if so how
much of it"** — which is a worker-autonomy and blast-radius question, not a
formatting one. Answer that first.

Three shapes, roughly:

- **Citation only.** `§4.2` appears in the work order as provenance; the worker
  cannot resolve it. Useful to the executor and to whoever reads the archive
  later, useless to the worker. Nearly free.
- **Citation plus excerpt.** The orchestrator inlines the cited sections into the
  work order. Self-containment preserved, token cost rises, and the excerpt can
  go stale against a spec that moves.
- **Citation plus suite access.** The worker gets the aimpack. Cheapest to build,
  and it dissolves the isolation the black-box doctrine is built on.

## What would settle it

Evidence, not preference. The Dragonglass corpus is the only measured thing this
repo has: were any of its six contract defects ones a worker could have caught
with a spec reference in hand? If none were, this is decoration.

Related: WO-05 (wash record consumption), `worker_autonomy.md`,
`work_order_template.md`.
