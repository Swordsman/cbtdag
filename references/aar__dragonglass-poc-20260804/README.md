# After-action report — Dragonglass PoC build

**Session:** `7b8596d8-02d3-597e-98c2-a75afe511a92`
**Harness:** Claude Code (claude-code-remote), cloud session
**Completed:** 2026-08-04 03:29 UTC
**Scope:** taskdagger Phase 2 execution — PoC tier, all 31 tasks, start to completion

## Outcome

31/31 PoC tasks complete. 1299 Python tests, 320 frontend tests across 11 files,
clean strict typecheck, green production build. `dragonglass serve` boots REST +
MCP + SPA against a real vault.

The PoC's stated purpose — *"agent and human share the same vault without
corruption"* — was verified end to end: a human authored a note with
hand-written frontmatter, an agent wrote another through a real MCP client call,
sync flushed it to the vault, the human's file stayed byte-identical, and after a
human edit the REST API returned it with backlinks resolved and frontmatter
preserved. Round-trip fidelity was separately checked on eight deliberately
awkward notes: 10/10 byte-identical, `.obsidian/` and binary assets untouched.

No PoC task performs that verification — every `glue.qa.*` task is MVP or Should
tier — so it was done by the executor. That gap is itself a finding.

**New to this?** Read `context.md` first — it explains what Dragonglass is,
what taskdagger and the wash are, and defines the vocabulary used throughout.

## Contents

| File | What it holds |
|---|---|
| `completion-report.json` | Project completion report (aar.md schema) — contract accuracy, parallelism, semantic-alignment retrospective |
| `session-report.json` | Session report — what went well, what went poorly, unexpected issues, carry-forward |
| `failure-reports.json` | 15 event reports: 6 contract defects, 1 integration, 1 process, 6 orchestration, 1 verification. Contract defects are classified **documentary** vs **empirical**; all carry a prevention suggestion |
| `defect-shapes.md` | **The transferable payload.** 9 defect shapes with detectors — 5 mechanizable as assembly-time validators, 4 needing a freeze-time probe or gate question |
| `wash-analysis.md` | Measured wash behaviour: yields, cost, why the assembly wash missed what it missed, and the safety gap |
| `wash-cycle-index.json` | Per-cycle pass counts and slot yield sequences, machine-read from the records |
| `wash-cycles/*.json` | Raw cycle records (copied out of gitignored `.taskdagger/wash/`) |
| `telemetry.json` | Per-worker model, mode, token spend, test counts, DeepSeek round-trips |
| `environment.json` | Harness, toolchain versions, taskdagger mode |
| `transcripts/session.jsonl` | **Primary source.** The executor's full raw transcript (4.2M) |
| `transcripts/subagents/*.jsonl` | All 35 worker transcripts (14M), mapped to tasks by `transcripts/MANIFEST.json` |
| `context.md` | **Start here.** What the project is, what the method is, vocabulary |
| `conventions-snapshot.json` | The 18 `conv-*` semantic conventions, referenced by id throughout |
| `provenance.json` | Pinned commit; which referenced files are repo-local vs external, with hashes |

## The three findings most worth carrying forward

**1. Assembly-time validation was entirely structural.** Graph properties only —
acyclicity, layer monotonicity, chunk counts, fixture *existence*. Three of the
six contract defects were plain documentary inconsistencies a validator would
catch trivially (a field vanishing between producer and consumer; a contract
contradicting its own invariant; an ABC whose methods the contract never
declares). See `defect-shapes.md` S1–S3.

**2. The other three were empirical and no wash could have caught them.** They
asserted facts about the world — which stream `tsc` writes to, what the MCP SDK
exposes, whether a sanitizer permits `data-*`. The one caught cheaply was the one
where a worker had been explicitly told to verify the library before building and
report `stuck` on divergence. That mechanism works and should be standard for any
contract naming an external tool.

**3. Verification must be adversarial.** A single agent writing both an
implementation and its tests encodes the same misreading in both and goes green.
Splitting them — DeepSeek implementing, a Claude pilot writing tests without
seeing the implementation — caught real bugs in **4 of 7** drone tasks, including
an `AbortController` whose signal was never wired (abort logic that looked
correct and did nothing) and a "no results" message erased in the same tick it
was rendered.

## Orchestration failure modes

Six of the fifteen event reports (`dg-009`–`dg-014`) are about running the build
rather than about the code, and they exist only in this session's memory — no
tooling records them. Briefly:

- A dispatch brief that names files without saying **how** to read them gets one
  tool call per file (19 for a 17-file folder).
- Marking a task started and dispatching its worker are separate actions with
  nothing binding them; twice, the second was lost and tasks sat falsely
  in-progress.
- The executor's own scheduling filter had a bug that would have dispatched ~8
  workers against modules that did not exist. Executor-authored logic needs the
  same scrutiny as worker code.
- A harness "failed" status is a **process** outcome, not a task outcome. Of 7
  workers killed by quota, one was complete with 38 passing tests, one was
  30/32, one had produced nothing. Test before re-dispatching; resume from
  transcript where work survived.
- A killed worker's partial file turned the whole frontend build red, because
  dead workers' leavings participate in repo-wide gates.
- `dg-015` is the uncomfortable one: the executor twice wrote verification probes
  with wrong signatures and nearly reported correct implementations as defective.
  Independent verification carries the same error risk as the thing it verifies.

## Raw transcripts

`transcripts/` holds the primary source everything else in this folder
summarises: the executor's session and all 35 subagent transcripts, mapped to
tasks, models and outcomes by `MANIFEST.json`.

Three things exist there and nowhere else:

- **Verbatim DeepSeek exchanges**, inside the pilot transcripts — what the
  external model was actually sent and what it actually returned, rather than
  the pilot's summary of it.
- **Worker tool-call patterns** — how a worker spent its budget, which is how
  the batching defect (`dg-009`) was visible at all.
- **The executor's 37 wash passes** as they were composed, not just their
  recorded findings.

Scanned for credentials before commit; none present. Note that transcripts
capture every tool output, including file contents read during the build.

## Note for a cross-session knowledgebase

Harvest **shapes and detectors**, not findings. A finding is project-specific;
a shape generalises and often compiles to a check.

And do not inject past findings into a wash context. A wash aims *away* from what
is already surfaced, so a retrieved corpus would suppress the sweep precisely
where it was meant to sharpen it. Run accumulated knowledge as checks *before*
the wash — see `wash-analysis.md` Finding 4.

Slot B is the underrated half. Rejected findings carry judgement with rationale
("considered renegotiating the frozen fixture; rejected because it invalidates
the hash for seven consumers; recorded as an interpretation instead"). That is
precedent, and the next executor faces the same decision far more often than the
same bug.
