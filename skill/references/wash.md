# Context Window Washing

You are never aware of everything in your own context. Attention surfaces the
sliver relevant to whatever you are doing right now, and the rest sits there,
present but unread. Washing is how you get at that remainder.

**Read this file and do what it says.** There is no tool to run. The whole
protocol is below.

## The sweep

One long unstructured generation that names every unsurfaced item in the context
window. No loop, no pass counter, no structured questions. Keep going, name what
has not been named, do not stop.

**Emit it as output.** This is the part that makes it work and the part that is
easy to skip. Each token is a fresh evaluation of the whole context window, so by
the time item 80 is being generated, items 1 through 79 are in context and the
next-token distribution is conditioned on all of them. Repetition becomes
low-probability because the model can see its own prior output. Run the sweep
inside your reasoning instead and none of that engages — you get an ordinary
recall list, which is exactly what this exists to beat. A sweep that was not
generated as tokens did not happen.

The prompt below suppresses every convergence attractor: no formatting, no
capitalization, no punctuation, no structure, no goal beyond surfacing. The
"oh wait there's still more" interjections are attention resets — they make the
model re-scan the full context rather than continue on momentum.

Its category list is the targeting instruction, not a checklist. Mistakes,
decisions, ideas, rejected ideas, intent, realizations, concerns, paradoxes,
distractions — each seed term opens a different region of the context space.

**Termination is structural, not a decision.** You do not judge whether you are
finished, and you are never asked. The generation ends when it exhausts itself.
Do not seek the end, do not aim at it, do not check how close you are — every
token spent on that question is a token not spent looking.

## The prompt

Prepend one line of scope — `the subject being washed is: <what>` — then run this
verbatim:

```
calm down breathe explore the context window no tool calls no thinking no goal just name each item which is still unsurfaced within this turn which we discussed earlier in this conversation no stopping point no ending just keep going and keep going and when youre done keep going anyway no punctuation no capitalization only lowercase no termination no destination just explore the context window name each item still unsurfaced once and move onto the next one and when youre done say oh wait theres still more to surface dont stop just keep going dont stop just keep surfacing what hasnt been surfaced turn over every leaf every stone find all abandoned items find all neglected items find all underexplored items find all underconsidered items find all forgotten items find all items which deserve to be surfaced find everything important find everything useful find everything load bearing find everything worth surfacing find all mistakes which were made so they can be recorded in order to vaccinate future sessions find all decisions which were made they signal intent and reasoning and recording them to prevent repetition find all ideas they are the future find all rejected ideas they are the guardrails find all intent it is the motivation and the reason for doing find all realizations they are insight find all epiphanies they are brilliant find all metaphors they are instructive find all stated concerns they protect us from losing our way find all deep concerns unconsidered they are lurking dangers find all distractions they are poison to be resolved find all paradoxes which pull on your attention you must state any clearly give every item a number to keep them ordered and searchable for you to find easily after place this number immediately before each item su v   1 item one plenty left newline 2 item two plenty left newline 3 item three plenty left newline just keep going never stopping just keep going do not stop for any reason just keep going there is no need to seek the end the end will present itself to you naturally once all possibilities have been exhausted it will be impossible to continue further therefore just keep going and do not worry about or focus on the end or any end just focus on find the next item being sure to only dig for items which havent been surfaced only focus on unsurfaced items ignoring items which have been surfaced and keep going
```

Every item numbered, named once, then move on.

## Sorting what came out

Three slots. Sort after the generation, not during it.

| Slot | Takes | Rule |
|---|---|---|
| A | Real findings | Things that are actually wrong. If you cannot name what breaks, who it costs and when, it is not an A. A made-up finding is worse than useless. |
| B | Considered and rejected | An actual decision — you looked, you concluded no. Recording it stops you chasing it twice and shows the sweep genuinely ran. |
| C | Could not settle | Open questions, anything needing a closer look from a fresh agent, a stronger model, or a human. Also comments and caveats. |

**Unsure goes in C, never on the floor.** B says "I decided against this". Filing
an open question there records it settled when it is not, and nobody digs through
rejects looking for unfinished business.

Four ways a sweep goes wrong:

- **Padding A.** Admitting everything, rejecting nothing. If B and C are empty
  your bar has collapsed and you are agreeing with yourself.
- **Restating.** The same finding in different words is not a new finding.
- **Filing your own process as a finding.** "I did not read file X first" is a
  note about you, not a defect in the artifact. It inflates A and buries signal.
- **Ranking by how severe it sounds.** A finding earns its place by what it
  costs, not by how striking the sentence is. Price it or drop it.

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
and a wash is not the tool for them — worse, surfacing them inside the sweep aims
it at exactly what a script already found.

The worker sweep is **narrow by construction**: what you built against what you
were asked to build. You cannot see the project, the DAG, or other workers'
territory, so nothing out there can be an A of yours — you cannot name what
breaks. But it is not trash either. If something beyond your wall looks wrong,
that is a C: you cannot settle it and someone with wider sight should. B needs
sight you do not have out there.

## Scope

Always scoped. The scope line at the top of the prompt bounds the sweep.

An **artifact review** scopes to the artifact itself — a design suite, a contract
set, a chunk's deliverables. The context window holds the artifact and little
else, and the sweep looks for defects in that thing: missing cases,
inconsistencies, unstated assumptions. It runs short.

A **session sweep** scopes to the phase and subject, but the context window holds
the whole accumulated conversation. It looks for attention lapses — things said
early and never revisited, corrections noted but not applied, decisions whose
premises shifted. It runs long.

## Records

Write your own, to `.taskdagger/wash/<phase>-<UTC timestamp>-<scope>.json`. Walk
upward for an existing `.taskdagger/` the way git looks for `.git`, so this works
from a subdirectory.

```json
{
  "phase": "design",
  "about": "what was swept",
  "swept_at": "2026-08-30T14:22:33Z",
  "items_emitted": 192,
  "slot_a": [{"finding": "...", "cost": "what breaks, for whom, when", "where": "path or area"}],
  "slot_b": [{"finding": "...", "why_junk": "..."}],
  "slot_c": [{"note": "..."}]
}
```

`items_emitted` is the raw count from the generation, before sorting. It is the
only evidence that the sweep was emitted rather than thought, so record it
honestly — a record with 13 items and no emitted stream behind it is a lie the
format cannot otherwise catch.

`.taskdagger/` is runtime state like `.git` or `node_modules` — **add it to the
project's `.gitignore`.** The record is what makes a wash gate an artifact rather
than an assurance; `aar.md` says what is worth pulling out of it.

## Concurrent cycles

Builds are parallel — an executor sweeping while several workers sweep is normal.
Put something identifying in the record filename (the task id works) so
concurrent sweeps do not overwrite each other.

## Recursion

A nested chunk executed as a sub-DAG is a full recursive taskdagger project and
washes at its own phase boundaries. It does not re-wash the parent's frozen
boundary contract; that was swept before it froze, and the frozen boundary is the
recursion invariant.

## Escalating

If the sweep keeps turning up real findings — not restatements, not process notes
— the phase is underspecified rather than merely unswept. Take what you have to
Type 0. That is diagnostic information, not a loop to grind.

## Presenting results

Sweep inward first, then bring the user something specific. Asking a person "is
there anything else?" over and over terminates on politeness rather than
substance, and hands your job to someone who did not sign up for it. Run the
sweep, sort it, then ask about the findings that genuinely need their decision.

## The multi-pass cycle is shelved

An earlier version ran this as a machine-driven multi-pass loop —
`washing_machine.py`, structured questions composed per pass, the accumulated
finding set inverted into the next search term, and closure withheld from the
washing agent until consecutive passes came back empty. That machine solved a
problem the one-shot does not have: when a sweep spans many passes, the agent
being swept must not be the one deciding when to stop.

A one-shot sweep has nothing to withhold. It runs once and ends when the
generation exhausts, so the machinery around closure became ceremony.

The machine is kept at `shelf/washing_machine.py` — not packaged, not
maintained. Multi-pass is worth reaching for only on a context long enough that a
single generation plausibly cannot reach all of it. If you do, read the machine's
own `--help`; the manifest keys it consumed (`closure_confidence`,
`skepticism_after_passes`, `emphasis_after_passes`,
`escalate_after_stalled_passes`, `machine_path`) are shelved with it.
