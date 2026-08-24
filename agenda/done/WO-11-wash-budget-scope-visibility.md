# WO-11 — Wash: token budget, scoped questions, and worker visibility

**Outcome: implemented 2026-08-24.** Merged via PR #8.

## What happened

All six defects addressed in `washing_machine.py`, `wash.md`, and `manifest.md`.

| Change | Defect |
|---|---|
| Importance qualifier restored on every pass regardless of `dwindling` state. `_assert_well_formed` extended to require both conjuncts (≥2 slash-groups). | 0a — conjunction dropped |
| `compose_question` accepts `phase` and `about`, prepends scope line. Catch-all layers stay within declared scope. | 0b/0c/3 — scope discarded, outward expansion, wrong vocabulary |
| Pass records carry washer identity. `trailing_empty` counted per-washer. Contamination warning on mixed-washer cycles. | 0 — shared pointer breaks closure |
| Optional `--token-budget` on `start`. Agent reports `tokens_used`. Machine stops on exhaustion with `budget_exhausted` state distinct from `clean`. Phase-scoped defaults in manifest (0 for design/blueprint/executor, 50k workers). | 1 — budget unit wrong |
| `wash.md` distinguishes artifact review from session sweep with different context requirements and placement. | 2 — executor context conflation |
| `ACTION_POOLS` 9→11, `IMPORTANCE_POOLS` 3→7, `TAILS` 2→5. Period LCM(11,7,5)=385. All 385 signatures verified unique. | Pool period too short |
| `find_restatements` skips prior findings from passes with the same base question. | Restatement false positives |

Also shipped: optional prewash (a pure-trace pass surfacing buried context before
the cycle proper).

Bundle rebuilt in same PR. Tests and `--check` passed.

---

**Priority:** P1 — highest of this set
**Source:** Dragonglass AAR `wash-analysis.md` F1/F2/F5;
`design/11-dragonglass-execution-findings.md` §3.1–§3.2

Supersedes an earlier draft of this work order that framed the problem as cycle
length alone. Cycle length is not the defect.

## Type 0's directive — the governing requirement

From the executor session transcript (`transcripts/session.jsonl`, lines 1429 and
1652). This is the specification; everything below is mechanism serving it.

> **okay yeah the wash process definitely nuked our quota, no more mid build
> washing** — [1429]

> Right, the wash is important, we just need better clarification on **proper stop
> boundaries** and **awareness of what must be surfaced beforehand vs what can be
> intercepted and handled at build time**. I think also this could be handled by
> being more rigorous via better washing during design and dag construction,
> because if the blueprint phase had done a proper wash, it shouldn't have been
> necessary to catch the mistake afterwards. **It did run a wash though, which
> makes me wonder what was wrong with the wash such that it didn't catch those
> failures in advance.**
>
> The issue with running washes mid[-phase] is that context has already
> accumulated which doesn't need to be part of the wash process, **artificially
> bloating the context window and slamming token burn, even with cache hit**. It
> makes more sense to **wash at the gate boundaries**, where token burden is light
> at the beginning of a phase and the previous phase's construction token burden
> has been shed […] or at the end of a phase when we've already decided upon what
> needs to be decided […] giving us a full picture of system, making the wash run
> more accurately because all the undecideds have been ironed out, and the wash
> has a full mental architectural structure which it can validate instead of a
> partial one, **leading to better wash convergence**. Washing mid[-phase]
> combines unimplemented architecture with implemented architecture within a
> phase, increasing uncertainty and complicating the wash.
>
> Also, with **no capability for direct human oversight of a wash and no pass
> budget or oversight from an executor, a misconfigured wash in a worker can end
> up cycling forever, increasing its context window growth quadratically** and
> without any safety mechanisms in place to prevent it from toppling the quota
> (and rapidly) — **which is something we saw twice in this session**. — [1652]

Five requirements follow directly:

1. **No mid-phase washing.** Wash at gate boundaries only — phase start (burden
   shed, prior phase solidified) or phase end (everything decided, full
   architecture available to validate). Not during a build.
2. **Proper stop boundaries**, specified rather than emergent.
3. **Categorise findings by when they must be caught**: what must be surfaced
   *before* a freeze versus what can safely be intercepted at build time. A wash
   that cannot tell these apart cannot be scoped. **The executor answered this
   directly — see below; it does not need re-deriving.**
4. **Better washing during design and DAG construction**, which is where the
   defects should have been caught.
5. **A pass/token budget and executor oversight**, because a worker wash with
   neither can cycle forever and topple the quota — observed twice.

### Answering Type 0's open question

*"what was wrong with the wash such that it didn't catch those failures in
advance"* — the AAR answers this in `wash-analysis.md` Finding 4, and the answer
should be carried into the fix:

Assembly-time validation was **entirely structural** (acyclicity, layer
monotonicity, chunk counts, fixture *existence*) and reported **0 problems across
8 checks**. A wash targets `important AND not-yet-considered`, aiming *away* from
what is already surfaced. In a context whose most salient fact is "98/98
validated, all gates green," the documentary defect class is **precisely what
attention is being deflected from**. The blueprint wash did run; the green report
steered it away from the very region the defects were in.

That is why WO-01's semantic validators matter to this work order: they change
what the wash is aiming away *from*. Run checks before the wash, never inject
their findings into it.

The executor's phrasing is worth keeping: **"The DAG was structurally immaculate
and semantically broken."** And on the fixture gate specifically — *"It validated
that fixtures **exist**, never that they're **satisfiable**. That's the
`tsc`/`stderr` defect sitting inside the validation that was supposed to catch
it."*

### Answering requirement 3 — surfaced beforehand vs intercepted at build time

Also already answered, in the same reply (transcript 1679). Do not re-derive it.

| Defect | Catchable pre-freeze? |
|---|---|
| `raw_frontmatter` missing | **Yes** — three contracts, one data flow, pure inspection |
| `read-note` `title` | **Yes** — signature contradicts its own invariant, one contract |
| `DocumentStore.search` | **Yes** — contract vs vendored `registry.json`, both in-repo |
| MCP SDK shape | **No** — requires installing `mcp` and introspecting |
| `data-href` stripped | **No** — the sanitizer allowlist did not exist yet; F9 chose it later |
| `tsc` writes stdout | **No** — requires running `tsc` |

> the blueprint wash could have caught **at most three of six**, and those three
> are precisely the ones a *linter* catches better than a sweep. Field-flow
> inconsistency isn't an attention gap — it's a mechanical invariant. **You don't
> sweep for it.**

The rule that follows, and it is the answer to the requirement:

- **Documentary defects must die before freeze.** They are immutable afterwards
  and they are mechanically detectable. Assembly validation gains field-flow,
  intra-contract coherence, and ABC conformance → **WO-01**.
- **Empirical defects cannot be caught before freeze at all.** The instrument is
  a freeze-time smoke probe plus the worker instruction to report `stuck` rather
  than shim → **WO-02**. The one place that instruction was given is the one
  empirical defect caught cleanly and early.

So the wash is responsible for **neither category**. That is what makes it
scopeable: it stops being the safety net for defect classes that have better
instruments, and becomes what `wash.md` says it is — a sweep for what attention
missed.

### The measurement that exonerated the wash used the instrument that cannot see the cost

This matters for implementation, because it is why the wash kept running.

At transcript 1359, responding to Type 0's first suspicion, the executor
measured and cleared it:

> **Worker wash: 5% of spend.** Only two workers ever had it enabled. It adds
> ~50k each (+46%), so ~101k out of **1.93M** total worker spend. **That's
> noise** […] The expensive one was mine. My executor cycle ran **37 passes**,
> and each pass re-bills my entire context.

That figure is computed from the same per-worker token totals recorded in
`telemetry.json` — the ones §2.1 of `design/11` establishes as measuring final or
reported spend rather than cumulative billing. **A metric that cannot see
re-billing cannot be used to price re-billing.** The "5%" therefore does not
settle the question either way; it inherits the undercount.

Seventy lines later, after four consecutive workers died "terminated early"
(transcript 1413, 1418, 1422, 1427), Type 0 settled it by decision instead:
*"okay yeah the wash process definitely nuked our quota, no more mid build
washing."* The executor complied without contesting the measurement (1438).

**Implication for this work order:** whatever accounting is added must measure
cumulative billed tokens per cycle, not per-run totals. Otherwise the next
runaway is exonerated by the same arithmetic. This is the same defect as the
missing executor visibility — the subsystem could not be seen, so it could not
be priced.

### The escape hatch exists and is not automatic

`executor.md:193–197` already provides one:

> a wash that will not converge is itself grounds for escalation, and escalating
> it does not require first getting it clean. Carry the outstanding findings up
> as they stand. The rule is "do not escalate an unexamined list", not "do not
> escalate until clean" — otherwise the two rules deadlock each other.

The executor knew this and quoted it (transcript 691) — but only invoked it after
Type 0 prodded at 681 (*"Are you getting carried away"*), 37 passes in. Its own
reply: *"you asked for a handoff after Wave 2 and I've been running an internal
loop instead of delivering it, and you couldn't see any of this accruing. That's
on me."*

So the doctrine's valve depends on the agent choosing to pull it or a human
noticing. In an unattended build neither happens. Note also that this provision
lives in `executor.md` — **workers have no equivalent**, which is the population
that can actually run away unobserved.

### On the budget unit

> Passes are a bad proxy: **37 passes in a 20k context is cheap, in a 500k context
> it's ruinous. Same number, two orders of magnitude apart.**

---

## Problem

**Defect 0 — closure is unreachable when washers share a cycle. Fix this first;
it is the direct cause of the runaway.**

`pointer_scope()` uses `TASKDAGGER_WASH_ID` when set, else falls back to
`sha256(cwd)`, justified in its docstring as separating "workers that build in
their own directories." taskdagger workers are isolated subagents building one
task each, not separate checkouts, and this build ran them against one repo with
one `.taskdagger/`. The executor, which dispatched them, stated the consequence
in its own wash pass 1: without a distinct `TASKDAGGER_WASH_ID` per worker,
"concurrent cycles would share a current-cycle pointer." Setting it is a manual
executor step with nothing enforcing it, and it was not done.

Closure then cannot be satisfied:

```python
trailing_empty = 0
for entry in reversed(cycle["passes"]):
    if entry["slot_a"]:
        break
    trailing_empty += 1
if a == 0 and trailing_empty >= required:
```

A pass record is `{"pass", "at", "slot_a", "slot_b", "slot_c"}` — **no washer
identity**. Across a merged stream, one washer's empty pass is broken up by
another's non-empty pass, so no washer accumulates `closure_confidence`
consecutive empties. While any washer is still finding things, **none of them can
close.** All are told to continue, at full context, indefinitely — a termination
condition that cannot be met, rather than a threshold set badly.

> **How much of the observed runaway this explains is unverified.** Operator
> account is of workers repeating ~300 times; the drone pattern (WO-16) was the
> mitigation that made the build finishable, not a cause. This bug is a
> sufficient mechanism for an unbounded wash loop and is real from the code
> alone — but only four worker washes were ever configured and worker wash
> defaults off, so it cannot account for all 31 workers. Retry loops driven by
> the build's glitches are the other candidate and are uncharacterised.
>
> Fix it regardless: it is a real defect, cheap, and a termination condition that
> cannot be met is indefensible on its own terms. Do not size it as *the* quota
> cause without checking `telemetry.json` round-trip counts and the worker
> transcripts first.

Required changes:

- Write washer identity into every pass record, and measure `trailing_empty` per
  washer rather than over the raw list.
- Make the default safe for the topology taskdagger actually uses. A cwd hash is
  the wrong discriminator for subagents; derive from the task id, or refuse to
  start a second concurrent cycle in one scope rather than silently merging.
- Detect and report contamination: a cycle carrying passes from more than one
  washer should say so loudly. Existing records cannot be demerged — the identity
  was never written — so this is forward-only.
- A token budget (below) is the backstop that would have bounded this even with
  the bug present. Ship both.

---

**Defect 0a — the machine drops the importance qualifier, which its own doctrine
says produces noise. This is the most severe of the phrasing defects and the
likeliest direct cause of non-convergence.**

`compose_question` omits `important/useful/etc` entirely whenever `dwindling` is
true:

```python
if dwindling:
    question = f"Is there anything we're {action}, {tail}?"          # no importance
else:
    importance = IMPORTANCE_POOLS[(pass_number - 1) % len(IMPORTANCE_POOLS)]
    question = f"Is there anything {importance} we're {action}, {tail}?"
```

`wash.md` states the opposite in the plainest terms available:

> It is a targeting instruction, and it selects on a **conjunction**:
>
>     important  AND  not-yet-given-consideration-in-this-context
>
> **Both halves do work. Without the first you return noise.**

The in-code comment holds a directly contradictory theory:

> The importance qualifier […] is what drives convergence. It goes in **only once
> passes stop dwindling** — early on it narrows the sweep before the sweep has
> done its job.

One says the qualifier is half of a load-bearing conjunction and its absence
yields noise. The other says it is a narrowing device to be withheld early. **The
code implements the second.** Doctrine and implementation disagree about the
single most important phrase in the system.

**Measured against the real cycle** (yields `4 3 1 2 2 1 1 1 …`): the importance
qualifier was **dropped on 12 of 36 passes.** And `cmd_start` calls
`compose_question(1, dwindling=True)` unconditionally, so **the opening question
of every cycle ever run has no importance qualifier.**

Worse on pass 1 specifically — `catch_all_depth` returns 0 for `p < 3`, so the
catch-all is absent too. The first question of every wash is:

```
Is there anything we're forgetting/overlooking/etc, or anything like that?
```

Two of the three load-bearing fragments missing: no importance filter, no
catch-all. Only the attention verb survives.

**The self-sustaining loop.** This is the mechanism behind the flat `a=1`
signature:

```
yields look dwindling → importance qualifier dropped → question has no
importance filter → agent returns noise (per doctrine) → slot A stays
non-empty at ~1 → never two consecutive empties → no closure → yields stay
flat-and-low → still reads as dwindling → qualifier stays off → …
```

The condition that removes the filter is *caused by* the filter being removed.
Nothing breaks the cycle from inside.

**Fix:** the importance qualifier is not conditional. Restore the conjunction on
every pass, and reconcile the in-code comment with `wash.md` — one of them is
wrong and the doctrine is the one with the reasoning behind it. If there is a
real argument for withholding it early, that argument belongs in `wash.md` where
it can be contested, not in a comment that silently overrides it.

**And extend `_assert_well_formed`, because it should have caught this.** The
guard exists specifically to stop phrasing erosion — `CLAUDE.md`: "the phrasing
rules in `compose_question` are load-bearing, not stylistic. `_assert_well_formed`
guards them." But it validates only *grammatical form*: that the string is a
question, opens `Is there anything`, has slash groups closed with `etc` and at
least two real words each. **None of that notices a missing conjunct**, so a
question with the importance half deleted passes cleanly — and did, on every
`dwindling` pass and on pass 1 of every cycle ever run.

The shape of this defect is **a load-bearing element treated as optional**, and
the guard cannot see that class at all. Extend it to assert semantic completeness:
the importance conjunct is present, the attention conjunct is present, and the
tail is present. Then this cannot regress, and the next person who thinks a
fragment is discretionary gets an error rather than a silently weaker sweep.

Audit the other conditional omissions against the same question while you are in
here. Two exist and both are currently defensible on the doctrine — the
already-surfaced clarifier is skipped on pass 1 because nothing has been surfaced
yet, and the catch-all layers accrue from pass 3 because `wash.md` describes the
question as growing over a cycle. Confirm that reading rather than assuming it;
the importance qualifier also had a comment explaining why it was fine.

**Defect 0b — the catch-all layers actively instruct the agent to search outside
its scope.** This is distinct from the scope never being stated (defect 3 below),
and the two compound.

`CATCH_ALL_LAYERS` is appended to the question by `catch_all_depth(p)`:
`0` for `p<3`, then `min((p-1)//2, 5)`. So **layer 2 enters at pass 5** and
**layer 5 at pass 11.** Their text:

> **[2]** And is there anything **anywhere else in scope** — earlier in the
> conversation, in the system prompt, in files/configs/tooling/etc, in some
> process or system nobody has looked at, in what was decided long enough ago
> that it stopped feeling like a decision — that is important/consequential/etc
> and hasn't been surfaced yet?

> **[5]** And is there anything at all, of any kind whatsoever, **anywhere in or
> beyond this context**, which is both genuinely important/relevant/load-bearing
> /etc to what we are doing and has not yet been surfaced by any question asked
> so far […]?

These are explicit outward-expansion instructions. Layer 2 enumerates the targets
— the conversation, the system prompt, files, configs, tooling, "some process or
system nobody has looked at." Layer 5 removes the last boundary: *of any kind
whatsoever, anywhere in or beyond this context.*

**Combined with defect 3, the agent is told to search outside a boundary it was
never given.** "Anywhere else in scope" has no anchor when scope was never
stated, so the only referent available is everything the agent can see.

That is exactly the observed sweep. OneDrive/WAL corruption, Windows CRLF, the
Opus/Sonnet comparison methodology, PR hygiene — on a cycle whose `about` was
"glue-scaffold-poc chunk verification." **The agent was not drifting. It was
obeying layers 2 and 5.** And the widest findings cluster after pass 11, which is
where layer 5 arrives.

**Defect 0c — the vocabulary is hard-coded for session sweep, and there is no
artifact-review phrasing.** Every entry in `ACTION_POOLS` is a first-person
attention-lapse verb:

```
forgetting / overlooking / missing / neglecting / glossing-over /
leaving-unexamined / taking-for-granted / underestimating / half-checked /
assumed-fine / skimming-past / never-circling-back-to / quietly-dropping /
deferring-indefinitely / meaning-to-revisit / inheriting-unexamined /
accepting-because-it-was-already-there / treating-as-obviously-fine /
never-actually-checking / losing-track-of / dropping-between-steps
```

Every one asks *what did I fail to attend to*. That is correct for a **session
sweep** and wrong for an **artifact review**, which needs *is this consistent, is
it complete, does it contradict itself* — questions about the artifact, not about
the agent's memory.

So the instrument everyone now wants to use at gate boundaries has **no phrasing
of its own**. Washing a frozen contract set with "what are you forgetting" aims
at recall when the target is coherence. Fixing placement (gate boundaries) and
context (minimal) without fixing vocabulary leaves the questions still pointed at
the wrong object.

**Fix 0b and 0c together with defect 3.** Scope injection alone is insufficient:
layer 2 will still push outward from it, and the verbs will still ask about
memory. Concretely — the catch-all layers need a scoped variant that expands
*within* the declared scope rather than past it, and artifact review needs its
own pool. Whatever replaces them still has to satisfy `_assert_well_formed`.

---

Four further defects, one subsystem. Measured, not inferred.

1. **The budget unit is wrong.** Cost is `passes × context_size`, and only passes
   are controlled.
2. **The executor washes in the wrong context**, conflating two different
   instruments under one word.
3. **The scope specification is discarded** before the question is composed, so
   the sweep is unbounded.
4. **Worker cycles are invisible** to the executor while running, so a runaway is
   detectable only by its effect on the quota.

## Evidence

**Budget (AAR F1).** Worker cycles ran 3–5 passes and still cost **+50,535
tokens per worker, +46%** — 109,027 → 159,562 — because every pass re-bills the
washer's whole context window. Context varied by more than an order of magnitude
between a worker (one work order, one module) and the executor (its own
accumulated session: dispatch briefs, file reads, test output, build state). A
pass ceiling under-constrains exactly where cost is worst. **Budget in tokens,
not passes.**

**The wash's own accumulator is a second cost driver, and it compounds.** The
machine echoes the accumulated finding set back every pass — deliberately, since
that list is what the sweep aims away from. By pass 37 it was re-sending 97 items
(43 A + 21 B + 33 C) on every pass, and it only grows. Cost is therefore not
`passes × context` but superlinear in passes, because context itself grows with
pass count. This strengthens the case for a token budget over a pass ceiling.

> **Correction to AAR F2.** It attributes the executor's context size to
> "carrying worker reports of 60k–135k tokens each." That is false: a worker is
> an isolated subagent whose context does not transfer — only its final report
> reaches the executor, and a report is not 60–135k. The source says something
> else (wash pass
> 28: workers "consumed 60k-125k of *subagent work* each"; `telemetry.json`
> records per-worker `tokens`, G1: 102,883 — both are worker-internal spend). The
> conclusion holds, the mechanism does not; use the two drivers above instead.

**Context (AAR F2).** The 37-pass executor cycle audited contract text while
carrying a large accumulated session, none of it relevant to "is the contract set
coherent," all of it re-billed 37 times. Two instruments are conflated:

- **Artifact review** — *is this thing coherent?* Wants a minimal context: the
  artifact and nothing else. Arguably better done by a fresh agent than by
  whoever built it.
- **Session sweep** — *what did I miss while doing this?* Requires the
  accumulated context; that is the entire mechanism.

The executor cycle was artifact review carrying session context — the worst of
both, and the mechanical argument for washing at **gate boundaries**, where the
artifact is complete and the construction context has been shed.

**Scope discarded.** `compose_question(pass_number, dwindling)` never receives
`--phase` or `--about`. The scope is required at `start`, stored in the record,
printed once as a header, then dropped. Declared scope was `"glue-scaffold-poc
chunk verification"` — three completed tasks at one gate; the sweep covered
OneDrive/WAL corruption, Windows CRLF, model-comparison methodology, PR hygiene,
and the executor's own advice to the user. Pass 20, twenty passes into washing
the gate: *"I am standing at a chunk verification gate without having read what
chunk verification formally requires […] and I have never loaded it."* The
question never named the gate.

Compounding: phrasing pools are 9 actions × 2 tails × 3 importances, period
**18** — passes 1, 19 and 37 are verbatim identical — and `catch_all_depth`
saturates at pass 11. From pass 11 there is no new targeting; from pass 19 the
machine repeats itself. Restatement detection then flags the agent for answering
a repeated question similarly, which is a false positive aimed at the one party
that cannot fix it.

**Visibility and the safety model (AAR F5).** The manifest is explicit that no
threshold terminates a cycle and that `TASKDAGGER_WASH_OVERRIDE` exists "so a
human can override the machine." Removing termination from the washing agent is
sound — an agent that wants to move on is not a neutral judge of whether it may.
But the only escape hatch is a human, and **an unattended build has no human at
wash time.** Three quota-exhaustion events killed seven workers in this build.
Four worker washes were configured and **not one pass count was observable while
running**; a runaway would have shown up only as quota burn. Operator
recollection is of workers running far longer than the 3–5 passes the records
show — and that discrepancy cannot be resolved precisely because nothing watched.

**What must not change.** Yields did not decay (AAR F3): the two most
consequential findings of the build arrived at passes 31 and 37. A naive pass
ceiling loses both. The fix is a token budget plus a different context — **not an
earlier stop.**

## Change

**Token budget per cycle, enforced by the machine.** On exhaustion: stop and
report findings as-is — which is the doctrine's existing non-convergence
escalation, made automatic rather than dependent on a human being present.
Workers already have objective gates (fixtures, unit tests) so their wash is
supplementary and a budget costs little there; the executor's budget should be
larger and phase-scoped.

**Phase-scoped defaults.** An executor cycle at a gate boundary in a minimal
context can afford many passes; a worker mid-task cannot. Encode that in the
manifest defaults rather than leaving one setting to cover both.

**Feed scope into the question.** `compose_question` should receive the phase and
the `about` string and reflect them, so the question targets *this* sweep. Also
specify what a usable `--about` contains — it currently defaults to `""` — and
warn or reject when it is empty.

**Widen the pools and keep widening past pass 11.** Period 18 is far too short
for the cycle lengths this system expects; the module's own commentary calls
15–20 unremarkable and notes a 50-pass cycle. Enlarge pools so the period exceeds
any plausible cycle, or index them non-cyclically. Add layers, or another axis
that keeps reaching new ground late — which is exactly where this cycle's most
valuable findings were.

**Do not penalise the agent for the machine's repetition.** Restatement flagging
should account for whether the question that produced the entry was itself a
repeat.

**Executor-visible worker cycles.** Pass and token counts for running worker
cycles must be observable by the executor — enough to see a runaway before the
quota does.

**Separate the two instruments.** Document artifact review and session sweep as
distinct, with different context requirements and different placement. Consider
whether artifact review should default to a fresh agent.

## Acceptance

- A token budget exists per cycle, is enforced by the machine, and on exhaustion
  stops with findings reported as-is.
- Defaults differ by phase.
- Two cycles with different `--about` do not receive identical questions.
- Base-question period exceeds 50 passes, or repetition is demonstrably
  non-cyclic; widening continues past pass 11.
- Restatement flagging does not fire on a repeated machine question.
- Worker cycle pass/token counts are observable by the executor while running.
- `wash.md` distinguishes artifact review from session sweep and says where each
  belongs.
- `_assert_well_formed` passes for every generated question across ≥100 passes in
  every phase — extend it for new shapes, do not relax it.
- `python3 -m pytest tests/` and `python3 scripts/package_skill.py --check` pass.

## Notes — read before touching this file

`CLAUDE.md`: the phrasing rules in `compose_question` are load-bearing, not
stylistic; `_assert_well_formed` guards them; if it fails, fix the caller. Every
new shape must satisfy it — interrogative, opens `Is there anything`, slash groups
closed with `etc` and at least two real members, slashes touching.

**Nothing here may reveal the termination criterion.** The question must not vary
in a way that signals proximity to closure, and a non-closing empty pass must stay
worded exactly like any other continuing pass. Injecting scope is safe; injecting
progress is not. A budget-exhaustion stop is a *different* terminal state from
closure and must not be phrased so the agent can infer the closure rule from it.

The `dwindling` flag already feeds composition. Check that scope injection does
not interact with it to make the importance qualifier's presence legible as a
state signal.

**Do not shrink the accumulator to save tokens.** It is the obvious optimisation
once you notice it growing, and it breaks the mechanism: `wash.md` is explicit
that the echoed finding set is what the sweep aims *away* from, so truncating,
summarising or windowing it silently re-narrows attention onto ground already
covered — the exact failure the design exists to prevent. If accumulator growth
must be bounded, that is a reason to end the cycle on budget and start a fresh
one, not to degrade the list. Any change here needs to be reasoned about as
targeting, not as context management.
