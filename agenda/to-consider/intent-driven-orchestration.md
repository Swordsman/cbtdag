# Intent-driven orchestration

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

**No emdashes.** Use commas, semicolons, colons, parens, or line breaks.

## The problem

The current agent model fuses orchestration with execution. The same context
that decides *what* to do also *does* it: reads files, writes edits, runs
commands. Three concerns collapsed into one:

1. **Intent**: what should happen and why
2. **Plan**: how to accomplish it
3. **Execution**: the actual tool calls

When fused, reasoning is invisible. A session log records what was done, not
why, not what alternatives existed, not what was expected. Failures surface
only after the damage. No checkpoint exists where a bad plan could be caught.

## The proposal

The orchestrator never makes tool calls. It emits **intent declarations**.

### The orchestrator's role

Intent declarations are structured statements carrying:

- **What** should happen (read, write, execute, investigate)
- **Why**: the motivation and goal
- **Desired outcome**: what success looks like
- **Invariants**: what must hold before, during, and after
- **Expectations**: believed current state
- **Assumptions**: unverified dependencies
- **Context**: surrounding state relevant to the decision

The orchestrator operates at purpose, not mechanism.

### The subagent's role

Receives an intent declaration and:

1. Formulates a concrete plan (exact tool calls, code, actions)
2. States reasoning behind each step
3. Proposes the plan back with:
   - Actions to be taken (verbatim, inspectable)
   - Reasoning for each
   - Expected effects and side effects
   - Risks identified

### The gate

The orchestrator reviews and issues one of three verdicts:

- **Greenlight**: execute as proposed
- **Reject**: with revision guidance, back to the subagent
- **Escalate**: defer to the user (ambiguity, risk, policy decision)

No action executes without passing through this gate.

## What this buys

### 1. Complete reasoning audit trail

Every action has a recorded chain: intent, plan, review, verdict, execution,
result. The reasoning behind every decision is inspectable. Not logging:
structured accountability where justification is a first-class artifact.

Post-hoc analysis answers not just "what went wrong" but "at which stage did
the reasoning fail": wrong intent, wrong plan, wrong review, wrong execution.
Different failure modes, different fixes.

### 2. Pre-execution checkpoints

The gate is a natural injection point for guardrails. Each failure mode, once
identified, gets a guard that catches it right before recurrence. Rule 8
implemented architecturally: the guard fires JIT, at maximum relevance, with
full intent and plan visible.

Guardrails can be specific. Not "never do X" (over-fires) but "when intent is
Y and plan includes X, flag it" (fires exactly at the failure mode).

### 3. Memory injection precision

Intent declarations carry domain, motivation, and expected state. Far better
memory-retrieval signals than raw tool calls. A memory system watching intents
can:

- Inject knowledge *before* the subagent plans (informed planning)
- Detect assumption/knowledge contradictions (assumption correction)
- Identify execution results worth storing (memory acquisition)
- Know what triggers each memory should activate on (the intent structure
  reveals when the memory would have been useful)

### 4. Separated inference budgets

Orchestrator context: intents and high-level state.
Subagent context: file contents, tool results, execution output.

Separate windows, separate budgets. The orchestrator never fills its context
with raw file contents; the subagent never carries project history.

Addresses the context window problem from a different angle than the daemon:
the daemon controls *what* enters the window; this controls *whose* window.

## Relationship to existing proposals

**Context window daemon** (`context-window-daemon.md`): optimizes the
execution layer. Intent-driven orchestration restructures the layer above.
Complementary: the daemon makes subagent execution cheaper; this makes
orchestrator decisions auditable and gateable.

**Token economics tooling** (`token-economics-tooling.md`): the audit trail
gives the economics tool richer data. Not just "this call cost N tokens" but
"this intent required M planning tokens, K execution tokens, G gate overhead."

**DbC and black-box design**: intent-driven orchestration applies these
principles to the agent itself. The intent declaration is the contract. The
gate is the verification. The subagent is the black-box implementation.

## The overhead question

Obvious cost: more messages, more inference, more tokens per action.

This is net positive regardless of failure rate, because the benefits are
not conditional on failures occurring:

- **The audit trail has value even when nothing goes wrong.** Provability
  is valuable on its own. "Nothing went wrong and we can prove it" is
  strictly better than "nothing went wrong and we have no record of why."
- **Separated contexts are a structural win.** The orchestrator stays lean;
  the subagent is scoped and discarded. Total context across both may be
  less than one agent carrying everything. This holds at any failure rate.
- **Guardrails compound.** Each failure mode caught once installs a permanent
  guard. The overhead is front-loaded; savings compound across sessions.
- **Gate cost is trivially small relative to any single uncaught failure.**
  One gate review vs. execution + debugging + rollback + re-execution.
  The break-even failure rate is near zero.

The only scenario where this is not worth it is one where no action is ever
taken, no record is ever needed, and no failure ever occurs. That is not a
real scenario.

## Design questions

1. **Intent declaration format.** S-expressions (consistent with sexpr
   direction)? Structured prose? Hybrid? Must be machine-parseable (for
   guardrails, memory) and human-readable (for the audit trail).

2. **Gate granularity.** Per-action (max accountability, max overhead) or
   batched plans (less overhead, coarser checkpoints)?

3. **Subagent lifecycle.** One per intent (cleaner) or persistent across a
   sequence (carries context between related actions)?

4. **Escalation protocol.** What does the user see on escalation? Raw intent
   plus plan, or a summary? Determines whether escalation is useful or
   overwhelming.

5. **Bootstrap.** How does the architecture start? Different mode of the same
   agent, or a separate coordinating process? The daemon proposal provides
   coordination infrastructure; the question is how the orchestrator
   instantiates.

## Out of scope

- Implementation (planning only this session)
- The specific intent declaration DSL (emerges from design questions 1 and 2)
- Memory system design (separate proposal; this describes the integration
  surface)

