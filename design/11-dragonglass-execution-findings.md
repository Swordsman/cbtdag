# Dragonglass Execution Findings — what taskdagger must change

**Created:** 2026-08-08
**Last modified:** 2026-08-08
**Revision:** 2
**Authoring CLI:** Claude Code
**Session ID:** scout-for-opus-6guowk

> **Status:** Analysis and routing, not applied changes. Dragonglass is not the
> first project to run taskdagger end to end, but it is the first to produce a
> real after-action report and the first to run the build on **drone agents** —
> so it is the first to leave measured evidence about the protocol rather than
> recollection of it. **The primary source is the Dragonglass AAR, not this
> file** (§1). This document routes its findings into taskdagger work orders and
> records what is missing from it. Actionable items are in `agenda/`;
> nothing has been implemented.

---

## 1. The primary source, and why it is at risk

The Dragonglass PoC build completed 2026-08-04 — 31/31 tasks, 1299 Python tests,
320 frontend tests, `dragonglass serve` running REST + MCP + SPA against a real
vault. The executor emitted a full after-action report:

```
vendored here:  references/aar__dragonglass-poc-20260804/   (read PROVENANCE.md first)
full corpus:    dragonglass @ master, commit bc4ee36
                .after-action-reports/claude-cloud/2026-08-04-UTC-03-29/
```

*(Rescued and vendored 2026-08-08 — WO-14, done. The paragraph below describes
the state it was found in, which is why the near-loss is worth recording.)*

| File | Why it matters here |
|---|---|
| `defect-shapes.md` | **The transferable payload.** 9 defect shapes (S1–S9) with detectors — 5 mechanizable as assembly-time validators, 4 needing a freeze-time probe or gate question |
| `wash-analysis.md` | Measured wash behaviour: yields, token cost, why the assembly wash missed what it missed, and the safety gap |
| `failure-reports.json` | 15 event reports (`dg-001`–`dg-015`), contract defects classified **documentary** vs **empirical**, each with a prevention suggestion |
| `wash-cycle-index.json`, `wash-cycles/*.json` | Per-cycle pass counts and slot yields, machine-read |
| `telemetry.json` | Per-worker model, mode, token spend, test counts |
| `transcripts/` | Executor session (4.2M) + 35 worker transcripts (14M), mapped by `MANIFEST.json` |

**As found, this was protocol evidence sitting in a consuming project, on a
branch whose PR had already merged**, absent from `master` and from fresh clones,
with 18M of transcripts attached. It was located only by searching `git log --all`
for a path not present in the working tree. Both halves are now resolved: the
branch was fast-forwarded into `dragonglass` master, and the analytical layer is
vendored here. The transcripts stay at the source commit, and several citations
below resolve only there.

Its own closing guidance is the right frame for all of it:

> Harvest **shapes and detectors**, not findings. A finding is project-specific;
> a shape generalises and often compiles to a check.

### 1.1 Vocabulary — get this right before reading further

From the AAR's `context.md`. An earlier revision of this document conflated these
and built a false topology claim on it.

| Term | Meaning |
|---|---|
| Type 0 | the human |
| executor | the coordinating agent (Claude Opus 5 in this build) |
| **worker** | an isolated subagent building exactly one task |
| **pilot** | a *worker* that drives an external model rather than implementing directly |
| **drone** | the external model itself (DeepSeek here), reached over the API |

**"Drone" is not currently a taskdagger concept** — it appears nowhere in
`skill/` or the specs, and `context.md` calls it "an experiment run during this
build, not part of taskdagger." A drone has no filesystem, container or working
directory; it is an API call. Claims about process topology apply to workers and
pilots, never to drones.

**It should become one.** Given the glitches this build hit, driving an external
model was the only reason the work completed. The counterfactual, on the same 31
workers without it: `500k × 300 × 31 ≈ 4.65 billion tokens` against the primary
quota — and three quota-exhaustion events happened even with the mitigation in
place. A load-bearing pattern that exists nowhere in the protocol is one the next
executor cannot reach for. → WO-16

## 2. What the AAR measured

Numbers, not impressions. Cited rather than re-derived.

**Six contract defects: three documentary, three empirical.** Documentary ones
(`dg-001` `raw_frontmatter` vanishing mid-chain, `dg-002` `DocumentStore.search`,
`dg-003` `mcp-read-note` contradicting itself) are catchable by reading the DAG
alone. Empirical ones (`dg-004` MCP SDK surface, `dg-006` `tsc` stream, the
sanitizer stripping `data-*`) assert facts about the world and **no wash could
have caught them.** A blueprint-phase sweep, however rigorous, tops out at half.

**Assembly-time validation was entirely structural** — acyclicity, layer
monotonicity, chunk counts, and fixture *existence*. An independent structural
sweep reproduced it: 0 problems across 8 checks. No semantic check existed, and
the green report actively steered the wash away from the defect class, because a
wash aims away from what is already surfaced.

**Wash cost and shape:**

| Cycle | Phase | Passes | A | B | C |
|---|---|---|---|---|---|
| glue-scaffold-poc chunk verification | executor | **37** | 43 | 21 | 33 |
| backend.store.notes-schema | worker | 5 | 11 | 14 | 11 |
| glue.sync.db-to-vault | worker | 4 | 8 | 1 | 2 |
| backend.parse.frontmatter | worker | 3 | 5 | 0 | 3 |

The AAR reports worker wash cost as **+50,535 tokens per worker (+46%)** —
109,027 → 159,562 — at 3–5 passes, and concludes: **budget in tokens, not
passes.** The conclusion is right. **The number is a severe undercount** — see
§2.1, which is the most important correction in this document.

### 2.1 What the wash actually cost

Every wash pass re-bills the washer's **entire context window**. A worker sitting
at roughly 150k context that runs 300 passes bills on the order of

```
150,000 × 300  ≈  45,000,000 tokens   — for one worker
```

Operator account is of ~150k-token calls repeated **up to 300 times each** —
three orders of magnitude away from the +50,535 the telemetry records, and the
scale at which three quota-exhaustion events and seven killed workers make sense.

> **The repetition is worker-side; what caused it is still open.** Operator
> account is that workers repeated at this scale and that the drone pattern was
> the *mitigation* — moving generation off the primary quota is what let the
> build finish. An earlier revision of this document floated drone round-trips as
> a competing cause, which is backwards.
>
> The remaining question is what drove ~300 repetitions per worker. §2.2's
> closure bug is a sufficient mechanism for an unbounded wash loop and is real
> from the code — but only four worker washes were ever configured and worker
> wash defaults off, so it cannot account for all 31. Retry loops driven by "the
> glitches" are the other candidate and are not characterised anywhere in the
> AAR. Resolvable from `telemetry.json` round-trip counts and the worker
> transcripts.
>
> Treat the re-billing arithmetic as sound, the closure bug as real and worth
> fixing on its own merits, and the *share* of the 300 it explains as unknown.

The measurement apparatus failed in both directions at once, which is why this
was invisible:

- **`wash-cycle-index.json` shows 3–5 worker passes** because only cycles that
  recorded properly are in it. Four worker washes were configured, three left
  records; a runaway that died with its container left nothing.
- **`telemetry.json` undercounts by orders of magnitude.** A `tokens` figure of
  159,562 cannot describe a run that re-billed ~150k per pass across hundreds of
  passes; it is measuring final or reported spend, not cumulative billing.

So the cost model is not subtle and does not need the refinement I gave it in an
earlier revision. It is **linear in `passes × full_context`**, and full context
for a worker mid-task is most of a window. The accumulated finding set the
machine echoes back each pass does grow monotonically (97 items by pass 37 in the
executor cycle) and does add a superlinear term — but it is a rounding error
beside re-billing 150k every pass, and leading with it obscures the actual
disaster.

**This is the strongest possible argument for a machine-enforced token budget**,
and it makes WO-11 the highest-priority item in this set by a wide margin. A pass
ceiling of even 10 on a 150k worker is a 1.5M-token cycle.

### 2.2 Why the cycles never stopped — a bug, not just bad tuning

Three defects compound into an unbounded loop. The third is a genuine code bug.

**1. Unscoped questions keep slot A non-empty.** §3.1: the question never names
what is being washed, so the sweep is unbounded and rarely runs dry. Fewer empty
passes to begin with.

**2. Concurrent washers are merged by default.** `pointer_scope()` uses
`TASKDAGGER_WASH_ID` when set and otherwise falls back to `sha256(cwd)`. Its own
docstring justifies the fallback as one "which separates workers that build in
their own directories." taskdagger workers are isolated subagents building one
task each, not separate checkouts, and this build ran them against a single repo
with a single `.taskdagger/`. The executor — which dispatched them — stated the
consequence directly in its own wash pass 1: without a distinct
`TASKDAGGER_WASH_ID` per worker, "concurrent cycles would share a current-cycle
pointer." It fired regardless, because rendering that variable per worker is a
manual executor step with nothing enforcing it.

**3. Closure is measured across the merged stream, so it becomes unreachable.**

```python
trailing_empty = 0
for entry in reversed(cycle["passes"]):
    if entry["slot_a"]:
        break
    trailing_empty += 1
if a == 0 and trailing_empty >= required:
```

Correct for one washer. But a pass record is `{"pass", "at", "slot_a", "slot_b",
"slot_c"}` — **there is no washer identity in it.** When N washers share a cycle,
worker A's empty pass is separated from its next empty pass by worker B's
non-empty one, so no washer ever accumulates `closure_confidence` consecutive
empties. With any other washer still finding things, **no washer can close.**
Every one of them is told to continue, at full context, indefinitely.

That is the runaway: not a threshold set too high, but a termination condition
that cannot be satisfied. It also means a contaminated record cannot be
retroactively demerged, because the identity needed to do it was never written.

Fixes belong together in WO-11: pass the washer identity into the record and
measure closure per washer; make the concurrent-safe default actually safe for
the subagent topology taskdagger uses rather than the separate-directory topology
the docstring assumes; and keep a token budget as the backstop, since a budget
would have bounded this even with the bug present.

**The executor washed in the wrong context.** Its 37-pass cycle audited contract
text while carrying a large accumulated session, none of it relevant to "is the
contract set coherent," all of it re-billed 37 times. Two instruments are
conflated under one word: *artifact review* (wants a minimal context, and is
arguably better done by a fresh agent) and *session sweep* (needs the accumulated
context — that is the mechanism).

> **Correction to the AAR on this point.** `wash-analysis.md` F2 attributes the
> executor's context size to "carrying worker reports of 60k–135k tokens each."
> That is wrong, and it is a misreading of its own source. A worker is an
> isolated subagent: it runs in its own context window and returns a **final
> report**. The report does land in the executor's context; the worker's context
> does not. The underlying record says something different: wash
> pass 28 refers to workers having "consumed 60k-125k of *subagent work* each,"
> i.e. the worker's internal spend, which `telemetry.json` confirms by recording
> per-worker `tokens` (G1: 102,883). The summary converted internal worker spend
> into executor-resident context.
>
> The conclusion survives; the mechanism does not. What actually made the
> executor's context large was its own session accumulation — dispatch briefs,
> file reads, test output, CLI query results, build state — plus a driver
> internal to the wash itself: the machine **echoes the accumulated finding set
> back every pass**, by design ("that list is what you aim away from"). By pass
> 37 that is 97 items re-sent each time, and it grows monotonically. So a long
> cycle is not `passes × context`; it is superlinear, because context grows with
> pass count. That is a sharper argument for a token budget than the one the AAR
> makes, and it is the AAR's own numbers that support it.

**Yields did not decay.** The two most consequential findings of the build
arrived at passes 31 and 37. A naive pass ceiling loses both. Combined with the
cost finding, the control that works is a token budget plus a different context —
not an earlier stop.

## 3. Where this session's reading adds to the AAR

Three things the AAR does not contain.

**3.1 — The mechanism behind the unbounded sweep.** `wash-analysis.md` diagnoses
*context* (the executor carried session state into an artifact review). The
complementary defect is *targeting*: `compose_question(pass_number, dwindling)`
never receives `--phase` or `--about`. The scope is required at `start`, stored
in the record, printed once as a header, and then discarded — so every cycle in
every phase is asked the same generic question. `wash.md` calls that question "a
targeting instruction"; the one input that could target it is thrown away.

The record shows the consequence directly. Declared scope was
`"glue-scaffold-poc chunk verification"` — three completed tasks at one gate. The
sweep instead covered OneDrive/WAL corruption in the deployment environment,
`.gitattributes` and Windows CRLF, the Opus/Sonnet comparison methodology, PR
hygiene, the tool surface of worker dispatch, and a cost estimate the executor had
already given the user. Pass 20 is the proof:

> I am standing at a chunk verification gate without having read what chunk
> verification formally requires. `chunks.md` defines the verification protocol
> […] and I have never loaded it.

Twenty passes into washing a gate, the agent had not read the gate's definition —
because the question never named the gate. Compounding it: the phrasing pools
(9 actions × 2 tails × 3 importances) have period **18**, so passes 1, 19 and 37
are verbatim identical, and the catch-all layers saturate at pass 11. From pass
11 the machine has no new targeting left; from pass 19 it repeats itself.

**The machine drops the importance qualifier, and its own doctrine says that
returns noise.** `compose_question` omits `important/useful/etc` whenever
`dwindling` is true. `wash.md`: *"It selects on a conjunction: important AND
not-yet-given-consideration… Both halves do work. **Without the first you return
noise.**"* The in-code comment asserts the reverse — that the qualifier "goes in
only once passes stop dwindling," treating it as a narrowing device — and the
code implements the comment, not the doctrine.

Measured on the real cycle: **dropped on 12 of 36 passes**, and `cmd_start`
passes `dwindling=True` unconditionally, so **every cycle's opening question has
no importance qualifier.** On pass 1 the catch-all is absent too
(`catch_all_depth` is 0 below pass 3), leaving *"Is there anything we're
forgetting/overlooking/etc, or anything like that?"* — two of the three
load-bearing fragments gone.

This closes a loop that cannot break from inside: yields look dwindling → filter
removed → noise → slot A stays at ~1 → never two consecutive empties → no closure
→ yields stay flat and low → still reads as dwindling. **The condition that
removes the filter is caused by removing it.** That is the `a=1`-for-thirty-passes
signature, explained.

**The phrasing does not merely lack scope — it pushes outward past one.**
`CATCH_ALL_LAYERS[2]`, appended from pass 5, asks for anything *"**anywhere else
in scope** — earlier in the conversation, in the system prompt, in
files/configs/tooling/etc, in some process or system nobody has looked at."*
`CATCH_ALL_LAYERS[5]`, from pass 11, drops the last boundary: *"of any kind
whatsoever, **anywhere in or beyond this context**."* With scope never stated,
"anywhere else in scope" has no anchor, and the only available referent is
everything the agent can see. The project-wide sweep was therefore **not drift —
the agent was obeying the question.** The widest findings cluster after pass 11,
which is exactly where layer 5 arrives.

**And the vocabulary is hard-coded for the wrong instrument.** Every
`ACTION_POOLS` entry is a first-person attention verb — *forgetting, overlooking,
skimming-past, meaning-to-revisit, inheriting-unexamined, dropping-between-steps*.
That is session-sweep language, asking what the agent failed to attend to.
**There is no artifact-review phrasing anywhere in the module**, so washing a
frozen contract set interrogates the agent's recall when the target is the
artifact's coherence. Placing the wash at gate boundaries (§2, and Type 0's
directive) does not fix this on its own. → WO-11 defects 0b/0c

**3.2 — Worker wash has no observability, and the numbers cannot be reconciled.**
`wash-analysis.md` records worker cycles at 3–5 passes. Operator recollection is
of workers running very much longer and burning the quota repeatedly. Both can be
true and neither can be checked, because — as the AAR itself notes — **not one
worker pass count was observable while running; a runaway would have been
detectable only by its effect on the quota.** Only four worker cycles were ever
configured and only three produced records; anything that ran outside those left
no trace. The discrepancy is not a bookkeeping problem to resolve, it *is* the
finding: the subsystem most able to exhaust the budget is the one nothing
watches. Three quota-exhaustion events killed seven workers in this build. → WO-11

**3.3 — Interrupted cycles are indistinguishable from productive ones.** The
executor record still reads `state: "washing"` with an orphaned
`CURRENT.executor-scaffold-poc` pointer. Nothing detects a stale cycle, resumes
one, or lets a fresh session abandon one. `wash.md` documents concurrency
(`TASKDAGGER_WASH_ID`) and is silent on interruption. → WO-04

## 3.4 Type 0's directives in the executor session

The executor transcript (`transcripts/session.jsonl`) carries instructions that
exist in no report and are the actual specification for several work orders.
Cited by line number; full text in the transcript.

| Line | Substance | Routes to |
|---|---|---|
| 1348, 1429 | "the wash process definitely nuked our quota, **no more mid build washing**" | WO-11 |
| **1652** | The full wash directive: proper stop boundaries; **what must be surfaced beforehand vs intercepted at build time**; wash at gate boundaries (phase start or end) not mid-phase; mid-phase "combines unimplemented architecture with implemented architecture, increasing uncertainty"; a worker wash with no budget and no oversight "can end up cycling forever, increasing its context window growth **quadratically**… which is something we saw **twice in this session**" | WO-11 |
| 1681, 1692 | Central knowledgebase collecting wash results and AARs from every session, to "preemptively solve problems before they exist"; mechanism undecided; `.after-action-reports/<harness>/<UTC-timestamp>/` as the fallback — which is what the Dragonglass folder is | WO-05 |
| 932 | Drone origin: subagents each "pilot their own deepseek api instance like a little remote control drone… the token burn is inside deepseek but each deepseek is directly piloted by a sonnet or opus", to "preserve your quota so you have a hope of finishing this" | WO-16 |
| 1783 | The 19-file read: "could have concatenated all of those via bash into a single call, or at least a small handful, like maybe 3" | WO-13 |

### The catchability split — the executor's answer, worth having in full

Transcript 1679 answers "surfaced beforehand vs intercepted at build time"
concretely, per defect:

| Defect | Catchable pre-freeze? |
|---|---|
| `raw_frontmatter` missing | **Yes** — three contracts, one data flow, pure inspection |
| `read-note` `title` | **Yes** — signature contradicts its own invariant, one contract |
| `DocumentStore.search` | **Yes** — contract vs vendored `registry.json`, both in-repo |
| MCP SDK shape | **No** — requires installing `mcp` and introspecting |
| `data-href` stripped | **No** — the sanitizer allowlist did not exist yet |
| `tsc` writes stdout | **No** — requires running `tsc` |

> the blueprint wash could have caught **at most three of six**, and those three
> are precisely the ones a *linter* catches better than a sweep. Field-flow
> inconsistency isn't an attention gap — it's a mechanical invariant. **You don't
> sweep for it.**

Documentary defects must die before freeze (→ WO-01, mechanical). Empirical ones
cannot be caught before freeze at all (→ WO-02, freeze-time probe plus
report-`stuck`-not-shim). **The wash owns neither** — which is precisely what
makes it scopeable.

And on why the structural gate gave false comfort: *"It validated that fixtures
**exist**, never that they're **satisfiable**. That's the `tsc`/`stderr` defect
sitting inside the validation that was supposed to catch it."* Or in one line —
**"The DAG was structurally immaculate and semantically broken."**

**Line 1652 also poses a question this document can answer.** Type 0 asks: the
blueprint phase *did* run a wash, so "what was wrong with the wash such that it
didn't catch those failures in advance?" `wash-analysis.md` F4 has it —
assembly-time validation was entirely structural and returned 0 problems across
8 checks, and a wash aims *away* from what is already surfaced. In a context
whose most salient fact is "98/98 validated, all gates green," the documentary
defect class is exactly what attention is deflected from. The wash ran; the green
report steered it off the target. That is why the semantic validators in WO-01
are a precondition for the wash fix and not a parallel track.

## 4. Routing

Every item below is the AAR's finding unless marked *new*. The work order is
where the taskdagger-side change is specified.

| Source | Change | WO |
|---|---|---|
| S1–S5 (`dg-001`, `dg-002`, `dg-003`, `dg-008`) | Assembly-time semantic validators: value vanishing mid-chain, self-contradiction, ABC/contract mismatch, transient state asserted as invariant, two tasks claiming one artifact | WO-01 |
| S6 (`dg-004`, `dg-006`) | Freeze-time probe for contracts asserting facts about the world; "verify the library, report `stuck`, do not shim" as standard | WO-02 |
| S3 scoping note | Precedence between conventions, contracts and organisational metadata — detectors must key on the invariant, not the metadata tag | WO-03 |
| §3.3 *new* | Wash cycle interruption, staleness, resume | WO-04 |
| `wash-analysis.md` F4; AAR closing note | Consume wash records; AAR emission at gates; **do not inject past findings into a wash context** — run them as checks before it | WO-05 |
| `dg-012`, `dg-013`; quota events | Worker loss durability; harness "failed" ≠ task failed; dead workers' leavings breaking repo-wide gates | WO-06 |
| S4, S5 (`dg-008`) | Test-path allocation; scaffold tests stay in their own scope | WO-07 |
| `dg-005`; wash pass 24 | Environment provisioning ownership; Phase 1.5 | WO-08 |
| §9.5 assembly notes | Contract hash reproducibility | WO-09 |
| `dg-011`; wash pass 14 | Sanctioned executor intervention path | WO-10 |
| §3.1, §3.2 *new* + `wash-analysis.md` F1/F2/F5 | Wash: token budget not pass ceiling, scope into the question, minimal context at gates, executor-visible worker cycles | WO-11 |
| AAR finding 3 | **Adversarial verification** — split implementer from test author; caught real bugs in 4 of 7 drone tasks | WO-12 |
| `dg-009`–`dg-015` | Orchestration: dispatch batching, start/dispatch atomicity, executor-authored logic needs review, verification probes carry the same error risk | WO-13 |
| §1 | Preserve the AAR's analytical layer into this repo | WO-14 |

## 5. Shape of the whole

The AAR's own meta-observation is the correct summary and is worth restating
because it bounds what any of this can achieve:

> Of six contract defects, **three were documentary** and **three were
> empirical**. A blueprint-phase wash, however rigorous, could have caught at
> most half — and those three are precisely the ones a validator catches more
> reliably than a sweep. The empirical half needs a different instrument
> entirely.

So the work splits cleanly. The documentary half becomes assembly-time checks
(WO-01) — cheap, mechanical, and strictly better than sweeping for them. The
empirical half becomes freeze-time probes and worker instructions (WO-02), the
one mechanism already demonstrated to work in this build. And the wash stops
being asked to do either job, which is what lets it be scoped, budgeted and
placed where it actually pays (WO-11).

Two further items are not about defects at all and are easy to lose: adversarial
verification (WO-12), which found real bugs in more than half the tasks it was
applied to, and the orchestration failures (WO-13), which exist only in one
session's memory because no tooling records them.

---

> **Precedence:** The Dragonglass AAR is the primary source; where this file and
> it disagree, it is correct and this file is stale. Where this file and a work
> order disagree, the work order is the actionable form. Where either and
> `skill/` disagree, `skill/` is current and these are the argument for changing
> it.
