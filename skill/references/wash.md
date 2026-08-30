# Context Window Washing

You are never aware of everything in your own context. Attention surfaces the
sliver relevant to whatever you are doing right now, and the rest sits there,
present but unread. Washing is how you get at that remainder.

## How it works

A single long unstructured generation that names every unsurfaced item in the
context window. No multi-step loop, no structured questions, no pass counter.
One instruction: keep going, name what has not been named, and do not stop.

Each token in the generation is a fresh evaluation of the entire context window.
By the time item 80 is being generated, items 1 through 79 are all in context,
and the next-token distribution is conditioned on all of them. Repetition is
low-probability because the model sees its own prior output. This is the same
mechanism the multi-pass cycle exploits — aiming away from what has been surfaced
— except it happens implicitly within one generation rather than explicitly
across many passes.

The prompt suppresses every convergence attractor: no formatting, no
capitalization, no punctuation, no structure, no goal beyond surfacing. The
"oh wait there's still more" interjections function as attention resets — the
model briefly re-scans the full context rather than continuing on momentum.

The categories in the prompt are the targeting instruction. They are not
exhaustive — they are seed terms that aim attention at different regions:
mistakes, decisions, ideas, rejected ideas, intent, realizations, concerns,
paradoxes, distractions. Each one opens a different part of the context space.

**What you produce.** A numbered list of items. Every item gets a number
(1, 2, 3, ...) for tractability. Each item is named once and you move on.
The generation continues until it exhausts itself — the end presents itself
naturally when all possibilities have been covered. Do not seek the end or
focus on the end.

**What you do with it.** After the generation completes, categorize each item
into slots A, B, C and submit to the machine. This is one submission, not a
loop. The machine records it and closes the cycle.

## You do not run the cycle. The machine does.

Use `washing_machine.py`. You sweep and report; it records and gates.

```
washing_machine.py start --phase design --about "auth service spec"
```

The machine emits the one-shot prompt with scope injected. Run the prompt — let
it generate. When the generation completes, categorize your items into A/B/C and
load them:

```
washing_machine.py load --json '{"slot_a": [...], "slot_b": [...], "slot_c": [...]}'
```

One load closes a one-shot cycle. The machine validates and records.

## Slot discipline

| Slot | Takes | Rule |
|---|---|---|
| A | Real findings | Things that are actually wrong. A made-up finding is worse than useless: it sends the next pass chasing a ghost. If you cannot name what breaks and where, it is not an A. |
| B | Considered and rejected | An actual decision — you looked, you concluded no. Recording it means you will not chase it twice, and it shows the sweep genuinely ran. |
| C | Could not settle | Open questions, things you are unsure about, anything needing a closer look from a fresh agent, a stronger model, or a human. Also comments and caveats. |

**Unsure goes in C, never on the floor.** Unsure is not the same as made up. B
says "I decided against this"; filing an open question there records it as
settled when it is not, and nobody digs through rejects looking for unfinished
business. Dropping it entirely is worse than either.

Two ways a sweep goes wrong, both worth watching in yourself:

- **Padding A.** Admitting everything and rejecting nothing. If B and C are
  always empty, your bar has collapsed and you are agreeing with yourself rather
  than examining anything.
- **Restating.** Saying an earlier finding again in different words. It is not a
  new finding. The machine compares against what you have already submitted and
  will tell you when something looks like a repeat.

## Where a wash is required

Configured per phase in the manifest under `wash.<phase>`.

| Phase | Default | What you sweep |
|---|---|---|
| 0 — Design | on | The whole suite against the decision checklist, once the mechanical checks are already clean. The suite is irreplaceable, and what survives those checks is exactly what nothing mechanical can reach. |
| 1 — DAG assembly | on | The graph, contracts, chunk cuts — **especially before freezing**. Frozen contracts are immutable; a convention missed at freeze becomes stealth anti-symmetry, where components are individually valid, every interface check passes, and they are mutually incompatible. |
| 2/3 — Executor | on | Before each chunk verification passes, before whole-DAG integration, and before escalating anything to Type 0. |
| 2 — Worker | off | Your own implementation against your own work order — nothing wider. |

Findings get addressed before the gate opens. A wash over findings you did not
act on has not accomplished anything.

Phase 0 has a mechanical stage in front of it: `design_suite_check.py` over the
design suite, clean, before the wash starts. Documentary defects are countable
and a wash is not the tool for them — worse, surfacing them inside the cycle aims
the sweep at exactly what a script already found.

The worker sweep is **narrow by construction**: what you built against what you
were asked to build. You cannot see the project, the DAG, or other workers'
territory, so nothing out there can be an A of yours — you cannot name what
breaks. But it is not trash either. If something beyond your wall genuinely looks
wrong, that is a C: you cannot settle it, and someone with wider sight should.
B is for things you examined and ruled out, which by definition needs sight you
do not have out there.

## Scope

A wash is always scoped — `--phase` and `--about` tell the machine what is being
swept. The scope line appears at the top of the prompt and bounds the sweep to
it.

Two shapes of wash follow from two shapes of scope:

An **artifact review** sets scope to the artifact itself (a design suite, a
contract set, a chunk's deliverables). The context window holds the artifact and
not much else. The sweep looks for defects *in that thing* — missing cases,
inconsistencies, unstated assumptions. It runs short.

A **session sweep** sets scope to the phase and subject, but the context window
holds the full accumulated conversation. The sweep looks for attention lapses —
things said early and never revisited, corrections that were noted but not
applied, decisions whose premises shifted. It runs longer.

## Multi-pass mode (optional backup)

The multi-pass cycle is available when the one-shot does not produce adequate
coverage — for example, on extremely long contexts where a single generation may
not reach all regions, or when the operator wants the machine's pass-by-pass
convergence tracking.

```
washing_machine.py start --phase design --about "auth service spec" --multi-pass
```

In multi-pass mode, the machine composes a structured question for each pass.
The mechanism: take everything surfaced so far, invert it, and use that as the
search term. "Forgetting/overlooking/etc" means "aim where the things I do not
have are." The accumulated set steers attention away from itself. Each pass
therefore reaches ground the previous passes could not.

The machine decides when a multi-pass cycle closes. Do not spend attention on
whether you are finished — that question is not yours, you are not being asked
it, and time spent on it is time not spent looking.

As a multi-pass cycle goes on the question grows extra layers, and they will look
verbose and redundant. They are neither. A narrow question under-samples a large
context: it retrieves what it names and leaves whole regions untouched, so the
limiting factor stops being your effort and becomes the shape of the question.
Each layer is aimed somewhere the earlier ones structurally cannot reach.
**Answer every layer separately.** Collapsing them back into "anything else?"
throws away the widening they exist to provide.

### Prewash (multi-pass only)

In multi-pass mode, `--prewash` emits a trace prompt before the first structured
pass. It is context warming: the trace output sits in the conversation and is not
submitted to a slot. The structured passes that follow pick up what the trace
surfaced.

The one-shot wash subsumes this — the one-shot prompt is the same technique
promoted to the primary method.

## Recursion

A nested chunk executed as a sub-DAG is a full recursive taskdagger project and
washes at its own phase boundaries. It does not re-wash the parent's frozen
boundary contract; that was swept before it froze, and the frozen boundary is the
recursion invariant.

## Escalating

If the sweep keeps turning up real findings and the machine starts saying the
phase looks underspecified rather than merely unswept, take what you have to
Type 0. That is diagnostic information, not a loop to grind — but it is the
machine's call to raise, not yours to declare.

## Presenting results to the user

Sweep inward first, then bring the user something specific. Asking a person "is
there anything else?" over and over is a different instrument entirely: it
terminates on politeness rather than on substance, and it hands your job to
someone who did not sign up for it. Run the cycle, collect the results, then ask
the user about the findings that genuinely need their decision.

## Running more than one cycle at once

Builds are parallel here — an executor sweeping while several workers sweep is
normal. Each washer must set `TASKDAGGER_WASH_ID` to something that identifies it
(the task id works). Without it the machine falls back to the working directory,
which separates washers in their own directories and merges any that share one.

Get this wrong and cycles load into each other's records silently. If the machine
says there is no cycle in progress for your scope while other scopes are active,
that is this: pass `--cycle` explicitly or set the id to match.

| Variable | Does |
|---|---|
| `TASKDAGGER_WASH_ID` | Identifies this washer, so concurrent cycles stay separate |
| `TASKDAGGER_WASH_DIR` | Overrides where records are written |
| `TASKDAGGER_WASH_OVERRIDE` | Required alongside `--force`. **Not yours to set** — it exists so a human can override the machine, and setting it for yourself is the self-certification this whole design removes. |

## Records

Each cycle writes to `.taskdagger/wash/`. The machine finds the directory by walking
upward for an existing `.taskdagger/`, the way git looks for `.git`, so it works from
a subdirectory.

`.taskdagger/` is runtime state, like `.git` or `node_modules` — **add it to the
project's `.gitignore`.** Records accumulate every cycle, and a project that
commits them ends up with build-time artifacts in its history forever. The record is what makes a wash gate an artifact rather than an
assurance; see `aar.md` for what is worth pulling out of it.
