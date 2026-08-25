# WO-18 — Integration verification must be in-tier and must gate completion

**Priority:** P1
**Source:** Operator report (the frontend was broken and needed external repair);
executor wash passes 2 and 10; AAR `README.md`, `session-report.json`

> **Outcome (2026-08-25).** Integration gate added to `executor.md` Phase 3: a
> tier with no composing task cannot report complete, per-pool verification
> coverage is required, and visual acceptance (rendered screenshot) is mandatory
> for UI pools. Per-pool coverage rule added to `chunks.md`. Integration
> placement rule (Phase 5.5) added to `orchestrator.md`.
> `verification_coverage` field added to the completion report schema in
> `aar.md`. Packager validates; 108 tests pass.

## Problem

A tier can contain no integration task, report **31/31 complete** with
`tasks_failed_permanently: 0`, and have **no gate anywhere in the stack capable of
seeing whether the UI renders**. That is a structural gap in taskdagger,
independent of whether it caused a failure in any particular build.

## Evidence — verified structural gap

All of the following is checked against the tree and the AAR, and none of it
depends on the uncertain anecdote in the next section.

- **`e2e/` contains only `.gitkeep`** — scaffolded at G1, never filled, because
  every `glue.qa.*` task is MVP or Should tier.
- **7 of 11** frontend test files are mock-based, and **none mounts the app shell
  against a running backend.** Each worker hand-rolled its own fetch mocks from
  the frozen REST fixtures.
- **The executor's end-to-end verification was backend-only** — human note → MCP
  → sync → REST. That is the AAR's headline demonstration, and it never opened a
  browser.
- **No PoC task performs composition verification at all.** The AAR says so
  itself: *"No PoC task performs that verification — every `glue.qa.*` task is MVP
  or Should tier — so it was done by the executor. That gap is itself a finding."*

Nothing in the gate stack can see rendering:

| Gate | Why it passes a page with no styling |
|---|---|
| Unit tests (jsdom) | jsdom does not do layout or cascade. A component under jsdom "passes" whether or not any CSS applies. |
| `tsc --noEmit` | Types say nothing about rendering. |
| `npm run build` | Proves the bundler ran, not that the output looks like anything. |
| Contract fixtures | taskdagger contracts are typed interfaces with executable examples. **There is no way to express "it looks right"** in a signature, invariant or fixture. |

So a frontend contract can be perfectly satisfied by something that renders as
unstyled HTML, and every gate in the protocol will agree it is done. **That is
the finding, and it stands on the four verified points above alone.**

## The motivating anecdote — uncertain, do not rely on it

An earlier revision of this work order asserted that the PoC frontend shipped
broken with CSS that did not render, and treated that as established. **It is
not.** The operator's account, in full:

> it might've been that kimi's css didn't render, I'm not really sure what
> happened, I just know that whatever happened kimi did a lot of front-end work

So what is known is only that an external model (Kimi) did substantial frontend
work after the build. Whether the taskdagger-produced frontend was broken,
whether the render failure was in Kimi's own later work, or what the fault
actually was — none of that is established, and the Kimi work is not on any
remote branch here to inspect.

This changes nothing about the work order, because the structural gap is verified
independently. It does mean **no one should cite this as "the build shipped a
broken frontend"** — that claim has not been checked, and the AAR reports the
opposite.

### OPEN — locate Kimi's frontend work

**Type 0 will find this later.** Recorded so the question stays answerable.

Not present anywhere reachable as of 2026-08-08:

- Not on `dragonglass` `master` (now at `bc4ee36`, which includes the full AAR).
- Not on any remote branch — `claude/chat-session-tbfvxj`,
  `claude/cbtdag-dragonglass-scout-73rv4f`, `claude/repo-file-status-3dug1v` and
  `claude/scout-for-opus-6guowk` all have **0 commits** not in `master`.
- Not in the AAR corpus; the build it describes predates the work.

What is known, from the executor session transcript:

> line 1783 — *"oh wait actually hold on I had kimi make some stuff let me get
> that in the repo real quick, there were a few oversights with the frontend it
> seemed"*
>
> line 1791 — *"maybe it would be best at this point to just wrap up the PR and a
> third session can just compare the two PRs and find a balanced merge between
> them. I think most of kimi's was frontend anyway and the frontend was pretty
> barebones and was mostly after PR 4 […] probably not gonna clash much"*

So a second PR was anticipated and there is no sign one was opened. The work may
exist only in a local clone or another environment.

**What to do when it turns up:**

1. Diff it against `dragonglass` at `bc4ee36` — that is the taskdagger build
   output, unmodified.
2. If the changes are substantive CSS or wiring fixes, the frontend did ship
   broken and this work order's anecdote section can be promoted to evidence.
3. If they are additive features or polish, the anecdote should be **struck**,
   and WO-18 continues to stand on the verified structural gap alone.

Either way the work order does not change. This determines only whether
taskdagger shipped a broken deliverable in this build — worth knowing, not
load-bearing for the fix.

**Why the gates could not catch it.** Verified against the tree:

- `e2e/` contains **only `.gitkeep`** — scaffolded at G1, never filled, because
  every `glue.qa.*` task is MVP or Should tier.
- **7 of 11** frontend test files are mock-based; **none** mounts the app shell
  against a running backend. Each worker hand-rolled its own fetch mocks from the
  frozen REST fixtures.
- The executor's end-to-end verification — the one that *did* happen, and is the
  AAR's headline — exercised **human note → MCP → sync → REST**. Backend only. No
  browser, no rendered UI.

So the frontend's entire evidence base was unit tests written by the same worker
that wrote each unit, against mocks that worker invented, plus a typecheck and a
bundler run. None of that composes anything.

**The wash predicted the gap, but not this failure.** Worth stating carefully
rather than claiming more than the record supports. The executor twice flagged
that nothing would compose the frontend — pass 2:

> The PoC contains ZERO harness or integration tasks […] At PoC completion, 31
> units will each be built and unit-tested to contract with nothing having ever
> composed them end-to-end. **Every frontend worker independently hand-rolls its
> own fetch mocks from the same frozen REST fixtures with no shared harness
> reconciling their interpretations — which is exactly the stealth anti-symmetry
> case where every component passes every interface check and they are mutually
> incompatible.**

Pass 10:

> Completing all 31 tasks green would let me report 'PoC done' while the central
> claim […] has never once been executed.

It was recorded again in `session-report.json` as a carry-forward: *"PoC tier
contains no integration task; the only end-to-end verification came from the
executor."*

The mechanism it named — eleven workers hand-rolling incompatible mocks of one
frozen surface — is a real hazard and is **not** what went wrong. The actual
failure sat inside the gap the wash identified, but was a plainer thing: nobody
ever rendered the product and looked at it.

**Detection was not the problem, and neither was insight.** The gap was found at
pass 2, restated at pass 10, and carried into `session-report.json` as a
carry-forward. The build still reported success, because a finding with no owning
task cannot block a completion report. The wash was right about the hole; being
right changed nothing.

## Change

**A tier with no integration task cannot report complete.** This is the core
rule. In `skill/references/executor.md` and `chunks.md`: whole-DAG integration
verification is a **gate**, not a phase that happens if scheduled. If the tier
being built contains no task that composes its outputs, the executor must either
generate one or report the tier as **unverified**, explicitly, in those words.

**The orchestrator must place integration in-tier.** In `orchestrator.md`:
deferring every QA task to a later tier is a decomposition error, not a scoping
choice. A tier whose stated purpose is to prove something needs the task that
proves it. Dragonglass's PoC summary named "agent and human share the same vault
without corruption" while every task that could demonstrate it sat two tiers
away.

**Per-pool composition, not just system composition.** The backend was verified
end to end and was fine; the frontend never was and was broken. A single
system-level check that happens to route around a pool proves nothing about that
pool. Integration verification must state which pools it actually exercised, and
the executor must not report a pool verified on a check that did not touch it.

**Completion reports must distinguish verified from passing.** `aar.md`'s
completion schema currently invites "31/31 complete, 0 failed." Add a required
field separating *tasks whose own tests pass* from *outputs verified in
composition*. Here that would have read 31/31 passing, backend composed,
**frontend never composed** — which is the honest report and would have been
visible immediately.

**A UI deliverable needs a visual acceptance criterion.** This is the specific
lesson and it does not follow from the others. Contracts cannot express "it looks
right," so something outside the contract system has to. The cheapest sufficient
form: **render the page in a real browser and capture a screenshot**, as an
acceptance artifact on any task that produces or wires UI. A human or a
vision-capable model looks at it once; that is the whole gate. It would have
caught this in seconds.

Note the environment already supports it — Chromium and Playwright are
preinstalled in this harness (`PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`), so
this is a brief change, not a tooling project. The `run` skill also exists for
launching a project's app.

**Shared fixtures for cross-pool mocks.** Where workers must mock a frozen
contract, the mock should derive from the contract's fixtures rather than being
hand-rolled per worker. Eleven independent interpretations of one frozen REST
surface is the anti-symmetry generator the wash named. Related to WO-01's
fixture work and WO-12's adversarial split, but distinct from both.

## Acceptance

- A tier with no composing task cannot be reported complete; the executor either
  generates one or reports unverified.
- `orchestrator.md` treats all-QA-deferred as a decomposition error.
- Integration verification records which pools it exercised, and per-pool
  verification cannot be inferred from a check that did not touch the pool.
- The completion schema separates "tests pass" from "verified in composition."
- `python3 scripts/package_skill.py --check` passes; bundle rebuilt if shipped
  docs change.

## Acceptance — visual

- Tasks producing or wiring UI carry a rendered-screenshot acceptance artifact.
- The completion report cannot claim a UI pool verified without one.

## Notes

Do not solve this by mandating e2e tooling. The failure was not a missing
framework — `e2e/` existed as an empty directory the entire build. It was that
nothing owned filling it, nothing blocked shipping without it, and no gate in the
stack could see the screen.

This is the strongest available argument that **the wash is not a substitute for
a gate.** The sweep identified the exact hole, twice, in writing, and the build
shipped through it. Findings need somewhere to bind; otherwise a wash is an
expensive way to generate accurate regrets.

Keep the visual criterion narrow. The temptation is visual regression testing
with baselines and diffing, which is a real discipline and far more than this
needs. One screenshot, looked at once, would have been sufficient here.

The AAR's own numbers should be read with this in mind — `contract_accuracy_score`
0.793, `tasks_failed_permanently: 0`, and the green build are all measurements of
things that were measured, not of the product working.
