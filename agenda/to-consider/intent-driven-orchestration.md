# Intent-driven orchestration

**Source:** Type 0, 2026-09-02. Planning session on branch
`claude/hook-hardlock-investigation-qi501v`.

## The problem

The current agent model conflates orchestration with execution. The same
inference context that decides *what* to do also *does* it — reads files,
writes edits, runs commands. This collapses three distinct concerns into one:

1. **Intent** — what should happen and why
2. **Plan** — how to accomplish it, concretely
3. **Execution** — the actual tool calls

When these are fused, reasoning is invisible. A tool call in a session log
records *what* was done but not *why it was done*, *what alternatives were
considered*, or *what was expected to happen*. Failures are discoverable only
after the fact, by reading the damage. There is no checkpoint before an action
where a bad plan could be caught, and no structured record of the reasoning
that produced it.

## The proposal

Separate orchestration from execution entirely. The orchestrator never makes
tool calls. Instead:

### The orchestrator's role

The orchestrator emits **intent declarations** — structured statements of:

- **What** should happen (read, write, execute, investigate, etc.)
- **Why** — the motivation, the goal this serves
- **Desired outcome** — what success looks like
- **Invariants** — what must remain true before, during, and after
- **Expectations** — what the orchestrator believes about the current state
- **Assumptions** — what the orchestrator has not verified but is relying on
- **Context** — surrounding state relevant to the decision

The orchestrator does not know or care *how* the intent is fulfilled. It
operates at the level of purpose, not mechanism.

### The subagent's role

A subagent receives an intent declaration and:

1. Formulates a concrete plan — the exact tool calls, code, or actions
2. States the reasoning behind each step
3. Proposes the plan back to the orchestrator with:
   - The actions to be taken (verbatim, inspectable)
   - The reasoning for each
   - Expected effects and side effects
   - Risks identified

### The gate

The orchestrator reviews the proposal and issues one of three verdicts:

- **Greenlight** — execute as proposed
- **Reject** — with revision guidance, back to the subagent
- **Escalate** — defer to the user (ambiguity, risk, policy decision)

No action executes without passing through this gate.

## What this buys — and why it matters

### 1. Complete reasoning audit trail

Every action has a recorded chain: intent → plan → review → verdict →
execution → result. The *reasoning* behind every decision is inspectable,
not just the outcome. This is not logging — it is structured accountability
where the justification for each action is a first-class artifact.

Post-hoc analysis can answer not just "what went wrong" but "what was the
reasoning that led to the wrong action, and at which stage did it fail" —
was the intent wrong, the plan wrong, the review wrong, or the execution
wrong? These are different failure modes with different fixes.

### 2. Pre-execution checkpoints

The gate before every action is a natural injection point for guardrails.
Each failure mode, once identified, can have a guard installed at the gate
that catches it *right before it would recur*. This is rule 8 (every
correction ends in a safeguard) implemented architecturally rather than
as a written rule: the guard fires JIT, at the moment of maximum relevance,
with the full intent and plan visible.

This also means guardrails can be *specific* — not "never do X" (which
over-fires) but "when the intent is Y and the plan includes X, flag it"
(which fires exactly when the failure mode is about to recur).

### 3. Memory injection precision

The structured passage of intent declarations creates natural trigger points
for memory systems. An intent declaration carries:

- The domain (what kind of work)
- The motivation (why)
- The expected state (what the orchestrator believes)

These are substantially better signals for memory retrieval than raw tool
calls. A memory system watching intent declarations can:

- Inject relevant knowledge *before* the subagent plans (informed planning)
- Detect when the orchestrator's assumptions contradict stored knowledge
  (assumption correction)
- Identify when new information from execution results should be stored
  (memory acquisition)
- Know what kind of triggers each memory should activate on (because the
  intent structure tells you when the memory would have been useful)

### 4. Separation of inference budgets

The orchestrator's context carries intent and high-level state. The subagent's
context carries the concrete details — file contents, tool results, execution
output. These are separate context windows with separate budgets. The
orchestrator never fills its context with raw file contents; the subagent
never carries the full project history.

This directly addresses the context window problem from a different angle
than the daemon proposal — the daemon controls *what* enters the window, this
architecture controls *whose* window it enters.

## Relationship to existing proposals

- **Context window daemon** (`context-window-daemon.md`): the daemon optimizes
  the execution layer. Intent-driven orchestration restructures the layer
  *above* execution. They are complementary — the daemon makes subagent
  execution cheaper; intent-driven orchestration makes the orchestrator's
  decisions auditable and gateable.

- **Token economics tooling** (`token-economics-tooling.md`): the audit trail
  from intent-driven orchestration gives the economics tool much richer data —
  not just "this call cost N tokens" but "this intent required M planning
  tokens and K execution tokens, and the gate added G tokens of overhead."

- **DbC and black-box design**: intent-driven orchestration is the
  application of these principles to the agent itself. The intent declaration
  is the contract. The gate is the verification. The subagent is the
  black-box implementation.

## The overhead question

The obvious cost: more messages, more inference, more tokens per action.

The case that it pays for itself:

- **Fewer wasted actions.** A bad plan caught at the gate costs one gate
  review. A bad plan executed costs the execution, the debugging, the
  rollback, and the re-execution. The gate review is cheaper than any of
  those.
- **Smaller contexts.** The orchestrator's context stays lean (intents and
  verdicts, not file contents). The subagent's context is scoped to one
  task and discarded. Total context across both may be less than a single
  agent carrying everything.
- **Compounding guardrails.** Each failure mode caught once installs a guard
  that catches it forever after. The overhead is front-loaded; the savings
  compound across sessions.
- **Diagnostic precision.** When something goes wrong, the audit trail
  points directly at the failure stage. No re-derivation, no guesswork.
  The fix targets the actual cause, not a symptom.

Whether the overhead is net positive depends on failure rate and failure cost.
In a codebase where failures are cheap (quick to spot, quick to fix), the
overhead may not pay. In one where failures are expensive (subtle, cascade,
require re-derivation across sessions), it almost certainly does. This repo
is the second kind.

## Design questions

1. **Intent declaration format.** S-expressions (consistent with the sexpr
   direction)? Structured prose? A hybrid? The declaration needs to be both
   machine-parseable (for guardrails and memory systems) and readable by
   the orchestrator and user (for the audit trail).

2. **Gate granularity.** Every individual action? Batched plans? The gate
   per-action gives maximum accountability but maximum overhead. Batched
   plans reduce overhead but create coarser checkpoints.

3. **Subagent lifecycle.** One subagent per intent? A persistent subagent
   that handles a sequence of intents? The former is cleaner; the latter
   carries context between related actions.

4. **Escalation protocol.** When the orchestrator escalates to the user,
   what does the user see? The raw intent + plan? A summary? The format
   determines whether escalation is useful or overwhelming.

5. **Bootstrap.** How does this architecture start? The orchestrator must
   be running as a different mode of the same agent, or as a separate
   process coordinating subagents. The daemon proposal provides the
   coordination infrastructure; the question is how the orchestrator
   itself is instantiated.

## What this does NOT cover

- Implementation (planning only this session)
- The specific DSL for intent declarations (that emerges from design
  questions 1 and 2)
- Memory system design (that is a separate proposal; this describes
  the integration surface)

