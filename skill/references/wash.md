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
washing_machine.py load --json '{"slot_a": [...], "slot_b": [...]}'
washing_machine.py --collect-results
```

## Slot discipline

| Slot | Takes | Rule |
|---|---|---|
| A | Legitimate findings | Real ones only — a made-up finding turns a quality gate into a fiction generator. But unsure is not the same as made-up: if you can't tell whether something counts, it goes in B. Uncertainty routes to B, never to silence, because dropping it entirely is how a sweep ends early. Non-empty slot A means the cycle continues. |
| B | Junk the sweep turned up | Things you looked at and decided against. Binning stops you chasing them twice, and shows the sweep actually ran. Context accumulates across a cycle, so a B item can be promoted to A on a later pass — that is the record correcting itself, not a rule broken. |
| C | Anything else | Comments, caveats, meta-observations that fit neither A nor B. Ignored by the termination decision. |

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

## When it will not converge

Yields that stop shrinking are the machine's cue to add the importance
qualifier, which it does on its own. If passes keep yielding legitimate findings
past `wash.escalate_after_passes` (default 6), the phase is not merely unwashed —
it is underspecified. Stop washing and escalate to Type 0 with the outstanding
findings. A wash that cannot converge is diagnostic information, not a loop to
grind.

Note what that threshold is not: it never ends a converging wash early, and it is
not a licence to declare clean. It routes a stuck cycle to a human.

## Presenting results to the user

Wash inward first, then bring the user something specific. An open-ended "is
there anything else?" put to a human is a different instrument: it terminates on
politeness rather than on emptiness, and it inflicts the machine's job on someone
who did not sign up for it. Run the cycle, collect the results, then ask the user
about the findings that genuinely need their decision.
