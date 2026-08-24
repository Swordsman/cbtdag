# Context Window Washing

You are never aware of everything in your own context. Attention surfaces the
sliver relevant to whatever you are doing right now, and the rest sits there,
present but unread. Washing is how you get at that remainder.

## What you are actually doing

The question you will be asked — *is there anything important/useful/etc we're
forgetting/overlooking/etc, or anything like that?* — is not a generic nudge
toward being thorough. It is a targeting instruction, and it selects on a
conjunction:

    important  AND  not-yet-given-consideration-in-this-context

Both halves do work. Without the first you return noise. Without the second you
return what you were already thinking about — the part of your context that
needed no help.

**Where the second half is applied is the entire mechanism.** It is not a filter
you run over your results. It is part of the search itself.

Sweeping for everything important and then dropping what you already have is the
wrong loop. Attention gets aimed with "important", and "important" points at the
same salient region every time — so you re-retrieve what you already had, discard
most of it as duplicates, and never reach any deeper. The work is wasted and the
sweep does not move.

Instead: take everything surfaced so far, invert it, and use *that* as the search
term. This is what "forgetting/overlooking/etc" means in the question — not
"important, minus what I have", but "aim where the things I do not have are". The
accumulated set steers attention away from itself. Each pass therefore reaches
ground the previous passes could not, and repetition is not redundancy: every
pass searches a strictly different region than the one before it.

Which is also why the machine echoes back what you have surfaced. That list is
not a do-not-repeat checklist. It is what you aim away from.

Understanding this should make you better at it. Aim deliberately: at what you
skimmed, at what you assumed was fine, at what you decided early and never
revisited, at the parts of the task you have not thought about since you started.

## You do not run the cycle. The machine does.

Use `washing_machine.py`. You sweep and report; it decides whether you continue.

Do not spend attention on whether you are finished. That question is not yours,
you are not being asked it, and time spent on it is time not spent looking. Your
job is exactly one thing: look, and report honestly what you find.

```
washing_machine.py start --phase design --about "auth service spec"
washing_machine.py load --json '{"slot_a": [...], "slot_b": [...], "slot_c": [...]}'
```

The machine composes each question. Let it — the phrasing carries the targeting
above, and it decays fast when retyped from memory.

As a cycle goes on the question grows extra layers, and they will look verbose
and redundant. They are neither. A narrow question under-samples a large context:
it retrieves what it names and leaves whole regions untouched, so the limiting
factor stops being your effort and becomes the shape of the question. Each layer
is aimed somewhere the earlier ones structurally cannot reach — elsewhere in
scope, at what you have been treating as settled, and finally at the question set
itself. **Answer every layer separately.** Collapsing them back into "anything
else?" throws away the widening they exist to provide.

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
swept. The scope line appears at the top of every question and bounds the
catch-all layers to it.

Two shapes of wash follow from two shapes of scope:

An **artifact review** sets scope to the artifact itself (a design suite, a
contract set, a chunk's deliverables). The context window holds the artifact and
not much else. The sweep looks for defects *in that thing* — missing cases,
inconsistencies, unstated assumptions. It runs short.

A **session sweep** sets scope to the phase and subject, but the context window
holds the full accumulated conversation. The sweep looks for attention lapses —
things said early and never revisited, corrections that were noted but not
applied, decisions whose premises shifted. It runs longer and benefits from a
prewash.

The machine does not distinguish these mechanically. The scope line does the
work: a narrow scope on a large context produces the artifact-review behaviour; a
phase-wide scope on the same context produces the session-sweep behaviour. Set
the scope to match what you are actually checking.

## Prewash (optional)

A long unstructured generation visits more of the context window than a
structured question does — suppressing convergence keeps the model pulling from
different regions instead of settling on the first coherent cluster. The prewash
exploits this: one trace pass surfaces buried material before the structured
cycle begins, so subsequent passes start with the hard-to-reach items already in
recent context.

It is context warming, not findings collection. The trace output sits in the
conversation; it is not submitted to a slot. The structured cycle that follows
picks up what the trace surfaced.

    washing_machine.py start --phase design --about "auth spec" --prewash
    washing_machine.py prewash          # inject into a cycle already in progress

The prewash does not advance the pass counter and does not affect termination.
The machine still closes on consecutive empty structured passes, exactly as
before. Adding a prewash to a cycle that would have run N structured passes
should reduce N, not increase total token cost.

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
