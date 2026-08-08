# Wash analysis — measured behaviour of the gates

Derived from the five cycle records in `wash-cycles/`. Yield sequences and pass
counts are machine-read from those records, not recalled.

## Measured

| Cycle | Phase | Passes | A | B | C | Ran clean |
|---|---|---|---|---|---|---|
| glue-scaffold-poc chunk verification | executor | **37** | 43 | 21 | 33 | no — stopped by Type 0 |
| backend.store.notes-schema | worker | 5 | 11 | 14 | 11 | no — stopped, all A remediated |
| glue.sync.db-to-vault | worker | 4 | 8 | 1 | 2 | no |
| backend.parse.frontmatter | worker | 3 | 5 | 0 | 3 | no |
| glue.sync.vault-to-db | worker | 0 | 0 | 0 | 0 | wash disabled before dispatch |

Token cost measured against non-washing workers: **+50,535 tokens per worker
(+46%)**, from an average of 109,027 to 159,562.

## Finding 1: pass count is the wrong budget unit

Worker cycles ran **3–5 passes**. The executor cycle ran **37**. Yet a 3–5 pass
worker cycle still cost +46%, because every pass re-bills the washer's entire
context window. Cost scales with `passes × context_size`, and context size varied
by more than an order of magnitude between a worker (one work order, one module)
and the executor (accumulated worker reports, test output, build state).

A pass ceiling therefore under-constrains exactly where it matters most. **Budget
in tokens, not passes.**

## Finding 2: the executor washed in the wrong context

The 37-pass cycle was auditing contract text while carrying worker reports of
60k–135k tokens each. None of that was relevant to "is the contract set
coherent," and all of it was re-billed 37 times.

Two distinct instruments are conflated under "wash":

- **Artifact review** — *is this thing coherent?* Wants a minimal context: the
  artifact and nothing else. Arguably better performed by a fresh agent than by
  whoever built it.
- **Session sweep** — *what did I miss while doing this?* Requires the
  accumulated context; that is the entire mechanism.

The executor cycle was artifact review carrying session context — the worst of
both. This is the mechanical argument for washing at **gate boundaries**: that is
where the artifact is complete and the construction context has been shed.

## Finding 3: yields did not decay, which complicates early stopping

Slot A yield across the executor's 37 passes was not front-loaded. The two most
consequential findings of the entire build arrived at **pass 31**
(`DocumentStore.search`, which blocked the first backend task) and **pass 37**
(`raw_frontmatter`, which would have silently reformatted every human-authored
note). Stopping at pass 10 or 15 loses both.

This matches the manifest's own warning that yields "plateau, rebound and spike
late." It is also the strongest argument against a naive pass ceiling for the
*executor* — and, combined with Finding 1, argues that the right control is a
token budget plus a different context, not an earlier stop.

## Finding 4: why the assembly-phase wash missed the documentary defects

Assembly-time validation (recorded in `dag-assembly-notes.md` §6) was
**entirely structural**: unique IDs, acyclicity, one contract per edge, layer
monotonicity, chunk membership counts, "every frozen contract has happy+error
fixtures." An independent structural sweep at the start of this session
reproduced that result — 0 problems across 8 checks.

Two consequences:

1. **No semantic check existed.** Field flow, intra-contract coherence, and
   ABC conformance were never examined, and those are exactly the three
   documentary defects that shipped.
2. **The green report steered the sweep away.** A wash targets `important AND
   not-yet-considered`, aiming *away* from what is already surfaced. In a context
   whose most salient fact is "98/98 validated, all gates green, 0 problems," the
   defect class is precisely what attention is being deflected from.

Note also that "every frozen contract has happy+error fixtures" validated that
fixtures **exist**, never that they are **satisfiable** — the `tsc`/`stderr`
defect sat inside the check meant to catch it.

**Implication for a cross-session knowledgebase: past findings must not be
injected into a wash context.** They would arrive already-surfaced and suppress
the sweep in the exact region they were meant to sharpen. Run them as checks
*before* the wash, so the sweep begins on ground the checks have cleared.

## Finding 5: the safety model presumes a human who was not present

The manifest is explicit: *"No threshold here terminates a cycle."*
`escalate_after_stalled_passes` fires and the machine "says so and keeps going."
`TASKDAGGER_WASH_OVERRIDE` is documented as *"Not yours to set — it exists so a
human can override the machine."*

The termination decision is deliberately removed from the washing agent, which is
sound: an agent that wants to move on is not a neutral judge of whether it may.
But the only escape hatch is a human, and in an unattended build there is no
human at wash time. Three quota exhaustion events occurred in this session,
killing seven workers.

Additionally, **worker washes have zero executor visibility**. Four were
configured; not one pass count was observable while running. A runaway would have
been detectable only by its effect on the quota.

Recommendations that preserve the design's core insight (the washer never
self-terminates) by moving the decision to a *different* external authority
rather than back to the agent:

1. **Token budget per cycle**, enforced by the machine. Workers already have
   objective gates (fixtures, unit tests); their wash is supplementary, so a
   budget costs little. On exhaustion: stop and report findings as-is, which is
   the doctrine's existing non-convergence escalation, made automatic.
2. **Executor-visible pass and token counts** for running worker cycles.
3. **Phase-scoped defaults** — an executor cycle at a gate boundary in a minimal
   context can afford many passes; a worker mid-task cannot.
