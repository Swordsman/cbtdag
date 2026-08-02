# Context Window Washing

An LLM is never aware of everything in its own context. Attention surfaces the
sliver relevant to the immediate need, and everything else is present but unread.
Washing is the process-of-elimination protocol that works around this: ask
repeatedly whether anything has been missed, until a pass comes up empty.

A pass that comes up empty is the termination condition. The window has **run
clean**.

## The machine owns termination

Use `washing_machine.py`. Do not run a wash by asking yourself whether you are
finished.

The reason is structural, not ceremonial. If the agent doing the washing also
decides when it has come up empty, then "am I done yet?" competes for attention
with "what have I missed?" — and an agent that wants to proceed is adjudicating
its own release. Handing termination to the machine means the whole budget goes
to looking. The agent looks; the machine decides; the machine asks the next
question. Nobody is trusted with their own exit.

The machine also carries the phrasing rules, which are load-bearing and decay
fast when retyped from memory. Let it compose the question.

```
washing_machine.py start --phase design --about "auth service spec"
washing_machine.py load --json '{"slot_a": [...], "slot_b": [...], "slot_c": [...]}'
washing_machine.py --collect-results
```

## Slot discipline

| Slot | Takes | Rule |
|---|---|---|
| A | Legitimate findings | Real ones only — a made-up finding turns a quality gate into a fiction generator. But unsure is not the same as made-up: if you can't tell whether something counts, it goes in **C**. Uncertainty routes to C, never to silence, because dropping it entirely is how a sweep ends early. Non-empty slot A means the cycle continues. |
| B | Junk the sweep turned up | Things you looked at and **decided against**. A decision, not a shrug — filing an open question here records it as settled when it isn't, and nobody searches the rejects for unfinished business. Binning stops you chasing them twice and shows the sweep actually ran. Context accumulates across a cycle, so a B item can be promoted to A on a later pass — that is the record correcting itself, not a rule broken. |
| C | Unresolved, plus anything else | Things you could not settle either way, and want looked at more closely — by a fresh agent with better coverage, a stronger model, or a human. Also comments and caveats. Ignored by the termination decision, so C never keeps a cycle spinning, but it survives into the results and is the natural input to a post-wash review. |

Slot A is the only slot that keeps the cycle alive. Never pad it to look
thorough, and never empty it to escape — the first corrupts the record, the
second defeats the point.

## When a wash is required

Where a wash gate is enabled, it is the **final act of the phase**, and it must
run clean before the next phase begins. The findings are addressed before the
gate opens; a clean run over unaddressed findings is not clean.

Gates are configured per phase in the manifest under `wash.<phase>`. Defaults:

| Phase | Default | Wash scope | Why |
|---|---|---|---|
| 0 — Design | **on** | The whole spec against the decision checklist | The spec is irreplaceable and everything derives from it. No mechanical gate exists. |
| 1 — DAG assembly | **on** | The graph, contracts, chunk cuts — **especially before freezing** | Frozen contracts are immutable by design. A convention missed at freeze becomes stealth anti-symmetry: components individually valid, every interface check green, mutually incompatible. Highest-leverage wash in the system. |
| 2/3 — Executor | **on** | Before each chunk verification passes, and before whole-DAG integration | These are the executor's real artifact boundaries; "end of phase" is otherwise ill-defined for a long-running interleaved role. |
| 2 — Worker | **off** | Its own implementation against its own work order — nothing wider | Fixtures plus unit tests already gate the worker objectively, and a wash per task multiplies the most-repeated cost in the build. The gap it *would* close is real — fixtures prove interface compliance, not semantic alignment — so turn it on where that gap bites: conventions-heavy tasks, unfamiliar domains, or specific tasks via `wash.per_task_overrides`. |

When the worker wash is enabled it is **narrow by construction**. A worker sweeps
what it built against what it was asked to build. It does not sweep the project,
the DAG, or other workers' territory — it cannot see them, and speculation about
them belongs in slot B, not slot A.

Turning a gate off is a real choice with a real cost, not a default to drift
into. Disabling `wash.blueprint` in particular means freezing interfaces nobody
swept, and frozen is the state that cannot be cheaply undone.

## Recursion

A nested chunk executed as a sub-DAG is a full recursive cbtdag project and
washes at its own phase boundaries. It does not re-wash the parent's frozen
boundary contract — that was washed before it froze, and the frozen boundary is
the recursion invariant.

## How long a cycle runs

However long it takes. There is no way to know how much is in the window until
you go and look, so a cap set below what is actually in there just stops the
sweep short of the thing it was for. Only an empty pass ends a cycle.

Observed distribution, for calibration:

| Passes | How common | Reading |
|---|---|---|
| 0 — clean immediately | Happens | The window really was clean. Not suspicious on its own. |
| 1–2 | Typical | Normal healthy cycle. |
| 15–20 | Unremarkable on a long conversation about a complex system | Fine. Judge it by whether passes still yield, not by the shape of the curve. |
| ~50 | Rare, and strongly associated with the importance qualifier never being applied | The machine applies the qualifier on its own, so the specific cause of those runs is handled. It fires on a wide window rather than eagerly, though, so treat this as reduced rather than eliminated. |
| 20+, high volume | Seen once at 243 findings, which produced a 2000-line design spec | Genuinely productive, but a good share were false positives. |

Past roughly 20 passes, treat your own admissions with skepticism rather than
treating the cycle as broken. The bar for slot A goes up: if you cannot say
concretely what breaks and where, it is not an A — B if you have actually decided
against it, C if you simply cannot tell. The machine issues this reminder on its
own at `wash.skepticism_after_passes`.

## Yields are not monotonic

Cycles do not descend cleanly, and nothing should be inferred when they don't.
This is an ordinary run:

```
12 → 9 → 7 → 7 → 5 → 5 → 3 → 1 → 1 → 3 → 2 → 12 → 8 → 2 → 0
```

Plateaus happen when a pass re-covers ground. Rebounds happen. A late spike —
twelve findings on pass twelve, after two passes of one and three — usually means
the sweep just broke into a vein nobody had touched, which is the protocol working
rather than failing. A cycle that looks finished at pass nine can have a third of
its total yield still ahead of it.

**A true empty pass is the only valid termination signal.** Not a downward trend,
not a small yield, not a plateau, not a threshold, not a hunch that you've
probably got it all. Those are all shapes a mid-cycle window takes on its way to
somewhere else. If slot A has anything in it, the cycle continues; when it is
genuinely empty, it stops. That is the entire rule, and it is the reason the
machine holds it rather than you.

## What a real stall looks like

Not the curve. A genuine stall has one of two signatures, and both are visible in
the submissions themselves:

**Unbalanced load.** Junk going into slot A. Slot B stays empty while A keeps
filling, which means nothing is being rejected, which means the bar has
collapsed. The cycle then cannot end, because there is always "something". The
machine watches for consecutive passes that admit findings and discard nothing,
and names it — a sweep that never turns anything up as junk is not sweeping, it
is agreeing with itself.

**Restatement.** The same finding returning in different words. It is not
progress and it is not a new finding, but it keeps slot A non-empty indefinitely.
The machine compares each slot A entry against everything already surfaced this
cycle and flags probable restatements with the prior item beside it. It flags and
never rejects: near-duplicate matching has false positives, and a machine that
silently discarded findings would be adjudicating content, which is not its job.

Both are the same underlying problem — **the agent has drifted from its
instructions**, which is what long contexts do. So the remedy is not to stop the
cycle. It is to put the load-bearing rules back in front of the agent, loudly:

```
***!!! SLOT A IS FOR THINGS THAT ARE ACTUALLY, GENUINELY WRONG !!!***
If you cannot name ***WHAT BREAKS, AND WHERE***, it is not an A. Decided against? ***B***. Just unsure? ***C***.
Saying an earlier finding again in different words is ***NOT A NEW FINDING***!
***ONLY A TRUE EMPTY PASS ENDS THIS CYCLE***. Not a trend. Not a hunch.
```

The shouting is functional, not decorative. Plain prose stops landing once a
context is long enough; emphasis still gets read by a model that has started
skimming. It is selective for the same reason — a line shouted end to end has no
contrast left to spend, so the load-bearing clause is emphasized and the rest
carries it.

The renderer alternates plain and shouted segments positionally rather than
wrapping strings, so emphasis markers cannot nest. Nesting produces malformed
markdown that renders as literal asterisks, which destroys precisely the
attention it was reaching for — the failure is designed out instead of
remembered. The machine re-asserts these rules on any drift signature, and
unconditionally past `wash.emphasis_after_passes` (default 10), on the assumption
that a cycle running that long has had time to drift whether or not it shows yet.

## When it will not converge

Where the sweep stops reaching new ground the machine adds the importance
qualifier on its own; where it still reaches nothing new for
`wash.escalate_after_stalled_passes` consecutive passes with the qualifier
already in play, that is worth reading as a phase too underspecified to wash
rather than merely unswept, and worth taking to Type 0. Movement is judged across
a wide window precisely so ordinary texture is not mistaken for failure.

The machine advises and never enforces. A cycle that is still producing findings
is not one a threshold gets to kill, and no notice is permission to stop — only
an empty pass is that.

## The record on disk

Every cycle writes to `.cbtdag/wash/<cycle-id>.json`: the phase, the per-pass
yields, every finding with its rationale, everything binned and why, everything
left unresolved, and the pass it ran clean on. The machine walks upward for an
existing `.cbtdag/` the way git looks for `.git`, so a worker in a subdirectory
still writes into the project's log rather than stranding the record.

These accumulate. They are small, they are the audit trail that makes a wash
gate more than a verbal assurance, and they are the only measured data the system
produces about its own thresholds — see `aar.md`. Prune them like any other
build artifact, but read them before you do.

## Presenting results to the user

Wash inward first, then bring the user something specific. An open-ended "is
there anything else?" put to a human is a different instrument: it terminates on
politeness rather than on emptiness, and it inflicts the machine's job on someone
who did not sign up for it. Run the cycle, collect the results, then ask the user
about the findings that genuinely need their decision.
