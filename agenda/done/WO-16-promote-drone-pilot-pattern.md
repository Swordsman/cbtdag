# WO-16 — Promote the drone/pilot pattern into taskdagger

**Priority:** P1
**Source:** Operator direction; Dragonglass AAR `context.md` ("The drone
pattern"), `README.md` finding 3, `telemetry.json` `mode: drone`, `dg-012`

> **Outcome (2026-08-25).** `drone_execution.md` created under
> `skill/references/` and wired into `SKILL.md` (routing table and phase table).
> Three roles defined, dispatch mechanics (foreground, timeout, heredoc), the
> withholding rule, failure handling, and accounting documented. Drone-piloted
> task section added to `work_order_template.md`. Provider configuration added to
> `manifest.md` (provider-pluggable, not DeepSeek-specific). Cross-reference from
> `executor.md` → Adversarial verification. Packager validates (26 files); 108
> tests pass.

## Problem

The drone pattern is currently **not** part of taskdagger. `context.md` says so
explicitly — "an experiment run during this build, not part of taskdagger" — and
the term appears nowhere in `skill/` or any spec. It should be part of it.

It was not a nice-to-have. Given the glitches this build hit, driving an external
model was **the only reason the work completed at all**. Without it the same 31
workers would have run on the primary quota at roughly:

```
500,000 tokens × 300 repetitions × 31 workers  ≈  4.65 billion tokens
```

Three quota-exhaustion events happened even *with* the mitigation in place. The
pattern is load-bearing, it is undocumented, and the next executor has no way to
reach for it.

## What the pattern is

Type 0's own framing, from the executor session transcript line 932 — the
canonical statement of intent, and the origin of the term:

> I've got some new successors to the ds deepseek tool, I decided to make a skill
> that just outlines the deepseek api docs using progressive disclosure and has
> helper mechanisms built in to make direct curl and py calls straightforward and
> transparent […] so I figured you could probably orchestrate some deepseek
> workers that way since they're **smart and cheap and you can preserve your quota
> so you have a hope of finishing this**, and I guess you could run deepseek
> yourself that way or maybe it'd be better to have **each subagent essentially
> pilot their own deepseek api instance like a little remote control drone** or
> whatever, so that **the token burn is inside deepseek but each deepseek is
> directly piloted by a sonnet or opus**

Note "preserve your quota so you have a hope of finishing this" — the cost motive
was primary at the point of adoption, not secondary. The `deepseek-api` skill
referenced there is the helper surface this pattern drives.

From `context.md`, and the vocabulary matters — an earlier revision of
`design/11` got this wrong:

| Term | Meaning |
|---|---|
| **worker** | an isolated subagent building exactly one task |
| **pilot** | a *worker* that drives an external model rather than implementing directly |
| **drone** | the external model itself (DeepSeek here), reached over the API |

A pilot drives the drone to write the implementation while **the pilot writes the
test suite independently and never shows it to the generating model.** Two
motives, both real:

1. **Adversarial verification.** One agent writing both code and tests encodes a
   spec misreading identically in both and goes green. Splitting them makes the
   tests a genuine check — it caught real bugs in **4 of 7** drone tasks,
   including an `AbortController` whose signal was never wired (abort logic that
   looked correct and did nothing).
2. **Cost.** Generation moves off the primary quota. This is the reason the build
   finished.

Note the two motives can be satisfied separately — WO-12 covers adversarial
verification as a principle, applicable with two Claude workers and no external
model. This work order covers the drone half: an external model doing generation,
and the mechanics of driving one.

## Evidence on mechanics

`telemetry.json` records `mode: drone` per task with round-trip counts, so the
accounting already exists in practice and needs only to be specified.

The one recorded operational failure, `dg-012`, is specific and cheap to prevent:

> A pilot backgrounded its curl call to the external model and then yielded,
> waiting for a completion notification that a backgrounded shell job never
> sends. It stalled indefinitely with no artifacts.
>
> *Prevention:* Drone briefs must mandate foreground calls with an explicit
> timeout, and heredoc request bodies — shell inlining mangles the verbatim
> contract text the pattern depends on.

That last clause is load-bearing and easy to miss: the contract text is what the
drone is being asked to implement, and shell inlining corrupts it silently.

## Change

**`skill/references/` — a new `drone_execution.md`**, wired into the `SKILL.md`
routing table (adding a reference doc requires both, and `--check` verifies they
agree). It should cover:

- The three roles and how a pilot differs from an ordinary worker.
- **Dispatch mechanics.** Foreground calls with an explicit timeout; heredoc
  request bodies, never shell-inlined; what the pilot sends (work order, contract,
  fixtures) and what it withholds (its own test suite).
- **The withholding rule is the whole point.** A pilot that shows the drone its
  tests has spent the cost and kept none of the verification value.
- **Failure handling.** A drone round-trip can time out, truncate, or return
  something unusable; the pilot owns retry and knows when to report `stuck`. Note
  that retries are where 300× repetition becomes possible, and that the pilot
  must bound them.
- **Accounting.** Record `mode` and round-trip counts per task, as
  `telemetry.json` already does. This is what makes a runaway visible — and per
  WO-11, invisibility is the recurring defect in this whole area.

**`skill/references/work_order_template.md`** — a work order needs to express
that a task is drone-piloted, and to carry a test-authoring brief distinct from
the implementation brief. Shared with WO-12.

**`skill/references/manifest.md`** — configuration for which model, which
endpoint, and per-task or per-tier drone eligibility. Keep the provider
pluggable; DeepSeek is the instance, not the interface.

**`skill/references/executor.md`** — when to reach for a pilot. The selection
criteria that matter from this build: tasks with heavy generation and objective
fixtures suit it; tasks turning on subtle contract judgement are where the
independent test author earns most; quota pressure makes it the difference
between finishing and not.

**`skill/SKILL.md`** — the routing table entry, plus a line in the phase table so
the executor knows the option exists before it is out of budget rather than
after.

## Acceptance

- `drone_execution.md` exists under `skill/references/` and is wired into
  `SKILL.md`; `python3 scripts/package_skill.py --check` passes (it verifies the
  routing table and the reference set agree).
- The three roles are defined once, correctly, and referenced elsewhere.
- The `dg-012` mechanics — foreground, explicit timeout, heredoc bodies — are
  stated as requirements, not tips.
- The withholding rule is unambiguous.
- Retry bounding is specified, with a pointer to WO-11 on why unbounded
  repetition at full context is the failure that matters.
- The work order template can express a drone-piloted task.
- Provider configuration is in the manifest and is not DeepSeek-specific.
- `dist/taskdagger.skill` rebuilt and committed via the `skill-packaging` skill —
  this adds a shipped reference doc, so the bundle changes.

## Notes

A `deepseek-api` skill exists in this environment and documents the raw call
surface (endpoints, thinking mode, tool calling, streaming). Point at it rather
than restating it; this work order specifies the *pattern*, not the vendor's API.

Keep `skill/` text-only — the packager skips the aimpack outputs if anything
under it is not valid UTF-8.

**Do not let this swallow WO-12.** Adversarial verification is the more general
principle and is worth having without an external model. Drone execution is one
way to get it, plus a cost story. Cross-reference; do not merge.

The counterfactual in the Problem section is the operator's account and is the
strongest argument in this directory for a protocol change. It deserves to be
recorded in the doc itself, not just here — a reader deciding whether the added
complexity is justified should see the number.
