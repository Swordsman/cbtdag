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
> records what is missing from it. Actionable items are in `work_orders/`;
> nothing has been implemented.

---

## 1. The primary source, and why it is at risk

The Dragonglass PoC build completed 2026-08-04 — 31/31 tasks, 1299 Python tests,
320 frontend tests, `dragonglass serve` running REST + MCP + SPA against a real
vault. The executor emitted a full after-action report:

```
dragonglass @ origin/claude/chat-session-tbfvxj  (commit bc4ee36, UNMERGED)
  .after-action-reports/claude-cloud/2026-08-04-UTC-03-29/
```

| File | Why it matters here |
|---|---|
| `defect-shapes.md` | **The transferable payload.** 9 defect shapes (S1–S9) with detectors — 5 mechanizable as assembly-time validators, 4 needing a freeze-time probe or gate question |
| `wash-analysis.md` | Measured wash behaviour: yields, token cost, why the assembly wash missed what it missed, and the safety gap |
| `failure-reports.json` | 15 event reports (`dg-001`–`dg-015`), contract defects classified **documentary** vs **empirical**, each with a prevention suggestion |
| `wash-cycle-index.json`, `wash-cycles/*.json` | Per-cycle pass counts and slot yields, machine-read |
| `telemetry.json` | Per-worker model, mode, token spend, test counts |
| `transcripts/` | Executor session (4.2M) + 35 worker transcripts (14M), mapped by `MANIFEST.json` |

**This is protocol evidence sitting in a consuming project, on an unmerged
branch, with 18M of transcripts attached.** Nobody maintaining taskdagger will
find it, and a branch deletion destroys it. Preserving the analytical layer into
this repo is WO-14 and should be done before anything else here.

Its own closing guidance is the right frame for all of it:

> Harvest **shapes and detectors**, not findings. A finding is project-specific;
> a shape generalises and often compiles to a check.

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

Worker wash cost **+50,535 tokens per worker (+46%)** — 109,027 → 159,562 —
at only 3–5 passes, because every pass re-bills the whole context. The AAR's
conclusion: **budget in tokens, not passes.** Pass ceilings under-constrain
exactly where cost is worst.

**The executor washed in the wrong context.** Its 37-pass cycle audited contract
text while carrying a large accumulated session, none of it relevant to "is the
contract set coherent," all of it re-billed 37 times. Two instruments are
conflated under one word: *artifact review* (wants a minimal context, and is
arguably better done by a fresh agent) and *session sweep* (needs the accumulated
context — that is the mechanism).

> **Correction to the AAR on this point.** `wash-analysis.md` F2 attributes the
> executor's context size to "carrying worker reports of 60k–135k tokens each."
> That is wrong, and it is a misreading of its own source. A drone worker runs in
> its own context window and returns a **final report** — its context does not
> transfer to the executor. The underlying record says something different: wash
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
11 the machine has no new targeting left; from pass 19 it repeats itself. → WO-11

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
