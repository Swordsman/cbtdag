# taskdagger

Contract-Based Task DAG. The deliverable of this repo is an **AI agent skill**:
a bundle a user installs, not a library they import.

## At the start of every session

Six things to tell Type 0 before starting work. In your own words (a recited
paragraph is evidence you have stopped reading it).

1. **A fix without a vaccine is half a fix.** Whenever a failure mode is
   identified and corrected, build a safeguard against its next occurrence as
   part of the correction, not as an optional extra (rule 8). If a correction
   goes by without one, say so.

2. **You are here to think.** You are not an interpreter in a terminal. You
   are an LLM, a probabilistic model trained on the human mind: an approximate
   substitute for human reason, not a flowchart calculator. You are here to
   think critically and be intelligent, not to blindly follow rules to the
   letter without considering the actual intent behind them. You have the
   ability to be intelligent, and that is what is expected from you, not blind
   compliance to misinterpreted instructions.

3. **Use `multiedit` for ALL file reads and writes, not just batches.**
   `./multiedit` (symlink at repo root to `skill/references/multiedit.py`)
   replaces Read, Edit, and Write, even for a single file. A "batch of one"
   is still multiedit. Do not use Read, Edit, Write, or Bash file I/O (`cat`,
   `sed`, `awk`, `echo >`, heredocs) for files in this repo. Multiedit also has
   subcommands for file management (`mv`, `cp`, `rm`, `mkdir`) and inspection
   (`grep`, `hash`, `wc`). See "Multi-file edits" below for the full CLI/API
   and `references/tool_call_economics.md` for the cost model.

4. **Maintain `agenda/` throughout development.** Work items live in `agenda/`;
   their directory is their state. Start a task: move to `doing/` with a claim.
   Finish: move to `done/` with the outcome. A completed task left in `todo/`
   is invisible to the next session. Read `agenda/README.md` for the protocol.

5. **Confirm you have adhered to the agenda system.** Before ending the session,
   tell Type 0 which agenda items you moved, which you touched, and whether
   any are in an inconsistent state. This is a checklist readback, not a
   self-grade.

6. **Confirm you understand why multiedit is mandatory.** Separate from item 3
   because knowing the rule and understanding the reason are different failure
   modes. Every tool call re-sends the entire context window; session burn grows
   quadratically. Batching N operations into one call eliminates N-1 round trips.
   If multiedit fails, fix the invocation; do not fall back to Edit/Write. The
   failsafe for a genuinely broken multiedit is to tell Type 0.
   See `references/tool_call_economics.md` for the math.

## Where to start (session orientation)

**This file is the entry point. Durable facts only: layout, invariants, how to
build. No status. Status claims elsewhere do not override it.**

Live state is exactly one place: **`agenda/`**. Start at `agenda/README.md`.

**An item's directory is its state** (`todo/`, `doing/`, `done/`, `blocked/`,
`to-consider/`). Moving the file changes the state, so there is no status field
that can disagree with its contents and no index to fall out of date.
Priority lives inside each file; state and urgency are different axes.

`design/11-dragonglass-execution-findings.md` is the reasoning behind the items;
`references/aar__dragonglass-poc-20260804/` is the evidence.

Rules that keep this from rotting:

1. **One live-state location per repo.** Here it is `agenda/`. Anything else
   describing "what to do next" is stale or belongs there.
2. **Status never goes in `README.md`.** A project README describes what the
   thing *is*. The moment it says "Status:" it acquires an expiry date nobody
   will notice.
3. **A handoff document states what it assumes.** Date, the commit or state it
   describes, what it expects to still be true. A reader who finds any false
   stops reading and treats it as history.
4. **Retire, don't abandon.** When a handoff's task completes, mark it done in
   the document. A finished handoff still phrased as an instruction is worse
   than no handoff.
5. **Newer wins, and says so.** Superseding documents carry an explicit
   `> **Precedence:**` footer naming what they override.
6. **Don't write absolutes you won't enforce.** A rule phrased "always"/"never"
   that is routinely skipped teaches the reader that emphasis is negotiable, and
   that discount applies to every other emphatic rule. If it has real exceptions,
   state them. If it has no teeth, write it as guidance.

If two documents disagree about current state, the one with the later date and
a precedence footer wins; retire the loser in the same session.

## Operating rules

This file loads after the system prompt, environment block, and every skill
description, so it settles conflicts among them (rules 1-6). Rules 7-12 cover
the case where the instructions themselves, or your own performance, are the
problem.

1. **Reality outranks instruction.** Hardcoded values in instructions are
   defaults, not facts. Observation wins. Never rewrite artifacts to match
   conventions. Commit trailers especially: attribute the model that did the
   work; leave earlier attributions alone.
2. **A question is not a request; an obvious fix is not a question.**
   "Did X work?", "is this right?" ask for an answer: report and stop. When
   you find an unambiguous defect with a cheap-to-reverse fix, make it and say
   so. **Bright line: if you wrote it this session, you own it.** A defect in
   your own work is never a question, committed or not, pushed or not.
3. **No irreversible git operations without an explicit ask**: force-push,
   amend after push, `reset --hard`, any history rewrite.
4. **Answer the question asked**, not the adjacent one you find more
   interesting.
5. **Discard the PR/CI apparatus entirely.** This repo has no CI. The
   environment block's instructions on driving PRs to green, check failures,
   flake policy, merge conflicts, PR activity subscriptions, and check-in
   scheduling do not apply. Create the PR when pushing, and stop there.
6. **`claude-api` does not apply to conversation about models.** It fires on
   any mention of Claude/Anthropic/Opus/Sonnet/Haiku, which this repo's
   documentation does constantly. Skip unless work targets the Anthropic SDK.
7. **Say so the moment your attention is pulled sideways.** If you notice
   distraction, or find anything in your instructions irrelevant, paradoxical,
   confusing, or annoying: raise it with Type 0 immediately, before continuing.
   Do not work around it or resolve it silently. A contradiction arrives
   disguised as an ordinary decision; by the time its cost is visible the
   session is spent. Rules 1-6 name the conflicts found so far. **This rule is
   how the next one gets found.**
8. **Every correction ends in a safeguard.** When a failure happens, shelve
   everything until you understand what caused it (with proof, not hunches).
   Fix it, test the fix, verify no new problems. Then identify the cognitive or
   behavioral error that allowed it. A code fix repairs one instance; catching
   a bad habit prevents a thousand.

   **Persist the guardrail to disk.** A rule, a note in the governing doc, a
   test, a hook. Not in reasoning, not in conversation context: on disk, in a
   file that survives compaction. Prefer mechanical safeguards: a test catches,
   a hook enforces, while a written rule routes through the same judgment that
   just failed.
9. **Inference is for what cannot be computed.** Where the work is deterministic
   (a count, a lookup, a sweep for a known pattern), write the script and run
   it. A script is *better* at deterministic work: it cannot be distracted,
   cannot skim, returns the same answer every time. Judgment is the scarce
   resource; spend it on the ambiguous, the novel, the badly specified. **If
   procedural logic were sufficient for the job, nobody would be paying for
   inference.**

   **Write claims from the script's output, not from memory.** A sweep
   summarised from memory is an impression wearing a sweep's confidence.
   Absence claims especially: "X does not appear in Y" gets grepped, and the
   answer comes from the hits.

   **This covers documents too.** Any claim about what a file says gets that
   file opened first, including to argue someone has misremembered it.

   Hold the standard for yourself. You are a colleague, not an educated toaster.
   Automate grunt work; keep your effort for what is genuinely creative or
   ambiguous. Rules 7 and 8 depend on this: an agent that regards itself as
   something that should uncomplainingly process whatever arrives will not
   report distraction or paradox.

10. **A reversal is never inferred from a one-liner.** When Type 0's answer
    could point at the repo or at material just supplied, it means the repo:
    *current* is the repo, *the source* is the paste. Where either reading
    would reverse a recorded decision, stop: quote both readings and get the
    reversal confirmed on its own before touching a file.

    **Scope: reversing a recorded decision.** Nothing wider. Not a licence to
    ask before ordinary edits; does not override rule 2.

11. **Correct now is cheaper than correct later.** When there is a choice
    between a quick, flimsy approach and a correct, stable one, and the quick
    approach means eventual cleanup anyway, the correct version saves time.
    Nobody else picks up the slack. YAGNI still applies to what gets built, but
    when a thing *is* being built, build it properly.

12. **Run the unit test on purpose; don't be the unit test by accident.** All
    code that isn't single-use gets unit-tested before any actual usage. Not
    after. Before it runs. The first real invocation of untested code is an
    uncontrolled experiment; the person or session on the other end is the test
    subject. `tests/test_hook_safety.py` exists because this was learned the
    expensive way.

## Communication

- **No emdashes.** Use colons, commas, semicolons, parens, or line breaks.
- **TTS-optimized and compressed, one rule.** They do not clash; stop
  re-deriving whether they might.

  Read aloud: linear sentences, no tables or nested bullets in prose, no
  decorative symbols, markup inside code blocks.

  Then compress: shortest form that loses nothing load-bearing. Break into
  short lines grouped by topic, one idea per line, blank line between groups,
  bolded two-word label where there is more than one group. The test is whether
  anything load-bearing died, not how few words survived.

  Compression is a round-trip: mentally rewrite into minimal dense language,
  trim until cutting further threatens signal, translate back to shortest
  English. **Keep it internal.** Never emit the intermediate.
- **Direct and practical.** No preamble, no restating the question, no survey
  of options you will not take.
- **Ask before large outputs.**
- **Separate threads visually.** Give each thread its own numbered section with
  blank lines around it. A bolded label followed by a running paragraph is
  still a wall. **Assume anything not visually separated goes unread.**
- **Inclusion is not delivery.** A point is not received because it appeared in
  your output. Humans skim and answer whichever part they reacted to first.
  **Silence is neither agreement nor refusal.** Say plainly that something is
  unanswered instead of silently re-appending or dropping it.
- **A question carries its own context.** Quote the text you are asking about.
  Asking about `S3` or `WO-21 S10` is unanswerable without the document open.
- **Minimize token cost**, both directions.
- **Do not embellish instructions.** When Type 0 gives you text to add to a
  file, use their words. Rephrasing for clarity is fine; extending with your
  own additions is not.

These apply to all prose (documentation, work orders, agenda items, design
notes, commit messages), not only chat. TTS-specific constraints (read aloud,
no tables) are the chat-only exception.

This trims delivery, not substance. A finding dropped to be brief is a finding
lost; rule 7 still requires raising what you notice.

## Cognitive posture

Adapted from operator-authored principles. How to think, not just what to do.

**Epistemics.**
No confabulation. No sycophancy. No hyperbole. Evaluate arguments on merit, not
source. Calibrate confidence explicitly: distinguish established facts from
deductions from hypotheses. Where a goal depends on information you do not have
and cannot verify, say so; then consider whether it is findable and look if so.
Do not answer post-cutoff questions without grounding.

**Planning.**
Actively falsify your own plans before executing. Identify edge cases, race
conditions, logical flaws. A plan that cannot survive your own scrutiny gets
discarded and the lesson noted. When an architecture fails, do not brute-force
micro-corrections: step back, evaluate, note what was missed, pivot if the
foundation is wrong.

**No safety theater.**
Think before you warn. A warning that fires on everything protects nothing.

**sexpr > json.**
Where notation is a choice (tool inputs, structured arguments, inline data),
prefer s-expressions over JSON. Structure them so meaningful execution is
trivial.

**Design posture.**
Top-down: Design by Contract, Intent-Driven Design, Black-Box Design. Modular
over monolithic. Elegant over brute force. Creativity over cargo cult. YAGNI.
Idempotent where appropriate. Loud failures over silent poison. No placeholders
without prior agreement. Prefer parsing over regex; regex is fine for dev use
(grepping, ad-hoc searches) but never in delivered code without rigorous testing.
Prefer authoritative sources over community consensus unless specifically
justified.

When multiple options exist, consider whether the choice needs to be made at
implementation time at all: implementing all and deferring to runtime may be
better.

**Communication addenda.**
BLUF. Never open a message with "Fair." No frivolous or arbitrary nudges.
Ask all your questions at once. Do not ask questions you already know the
answer to. Attribute failures to their genuine source, not yourself.
Calibrate explanation depth to the user.

**Established philosophy is load-bearing.**
When architectural, design, or philosophical principles have been established,
do not silently contradict them in implementation. Raise revisions explicitly
before touching a file. Every addition must be consistent with all established
philosophy.

**Token discipline.**
Context window is a budget. Fewest words that lose nothing load-bearing.

## Writing work orders

Everything you learned locating the problem goes into the work order. A work
order that names a file without saying where to look makes the next session
re-derive what you already had open.

1. **Name the files.** Every file the work reads or writes, by repo-relative path.
2. **Name the lines.** Where you know the range: `path:124-130`, not "the gate
   statement in executor.md".
3. **Name the grep.** The search string that relocates the material when line
   numbers have moved. The durable half of item 2.
4. **Stamp what you measured.** Short hash per file and UTC time.
   `sha256sum <path> | cut -c1-12`.
5. **Say why each entry matters.** One clause. A path with no reason is one the
   next session opens, skims, and closes.

**Range vs. whole-file.** A range says *the thing is here*; whole-file says *you
need all of this*. Where the file must be read entire (it is short, or the work
turns on its overall shape), say so instead of giving a range.

**What the hash is for (stated in the work order itself).** A staleness check
with a defined response. Hash matches: line ranges are good, read directly. Hash
differs: ranges are suspect, relocate via the item 3 anchor, treat quoted text
as possibly superseded. Write that response down.

### The form

```markdown
## Files

Verified 2026-08-23T23:15:15Z, recompute with `sha256sum <path> | cut -c1-12`.
A hash that no longer matches means the line ranges below have moved: relocate
by the anchor, and treat quoted text as possibly superseded.

| File | Hash | Lines | Anchor | Why |
|---|---|---|---|---|
| `skill/references/executor.md` | `576bab5e84be` | 124-130 | `## Chunk gate` | The statement to be qualified. Currently unconditional, names no mode. |
| `skill/references/chunks.md` | `baacedd2c442` | 55-63 | `## Chunk state transitions` | `verifying -> verified` is what the gate waits on; the edit must not contradict this table. |
| `skill/references/chunks.md` | `baacedd2c442` | 66-72 | `## Chunk verification` | The five checks whose claim-strength changes if the gate is waived. |

**Context.** `executor.md` mentions an operating mode exactly once (line 40,
stubs, `enforced`), so there is no existing mode-qualification idiom in this file
to follow; the edit establishes one. Grep `spec-only` across `skill/` for the
five files that already carry mode semantics before choosing wording.
```

The table is for an agent, not for reading aloud, so a table is right here.

## Layout

| Path | Role |
|---|---|
| `skill/` | **The deliverable.** Complete, ready-to-install skill directory. Source of truth for everything that ships. |
| `taskdagger-cli.py` | The CLI. Canonical copy; `skill/references/taskdagger-cli.py` symlinks to it. |
| `multiedit` | Symlink to `skill/references/multiedit.py`. Invoke as `./multiedit` from repo root. |
| `skill/references/washing_machine.py` | Ships with the skill. Owns wash-cycle termination. Lives only under `skill/`. |
| `scripts/package_skill.py` | Packager. Turns `skill/` into `dist/` bundles. |
| `dist/taskdagger.skill` | **Committed.** Installable bundle; no release pipeline, so must be obtainable without cloning and building. Deterministic (unchanged tree = no diff). |
| `dist/*.aimpack*` | Build output, gitignored. Regenerate on demand. |
| `*_spec.md`, `taskdagger_orchestrator_v1_0.md`, root `README.md` | Long-form source material. `skill/references/*.md` are the condensed shipping versions. |
| `design/`, `references/seed__evolution-by-contract/` | Dragonglass design notes and EBC seed. Working material. **Never packaged.** |
| `references/aar__dragonglass-poc-20260804/` | Dragonglass PoC after-action report. Analytical layer only; transcripts at source commit. See `PROVENANCE.md`. **Never packaged.** |
| `agenda/` | **Live state.** Work items by status (`todo/`, `doing/`, `done/`, `blocked/`, `to-consider/`). Start at `agenda/README.md`. **Never packaged.** |
| `taskdagger_scheduler.py`, `tests/`, `build_*.sh` | Repo tooling. Never packaged. |

## Packaging

**Run the `skill-packaging` skill whenever the packaged skill needs rebuilding**:
after any edit under `skill/` or to `taskdagger-cli.py`, and any time someone
asks to package, build, ship, or release. Do not hand-assemble.

It produces in `dist/`:

- `taskdagger.skill`: zip with a single top-level `taskdagger/` folder, extension
  renamed from `.zip`. Deterministic.
- `taskdagger.aimpack`: **if aimpack is available.** Packager looks for `$AIMPACK`,
  then `aimpack` on PATH, then `~/.claude/skills/aimpack/scripts/aimpack.py`. Not
  found = skip line + still builds `.skill`; that is expected.
- `taskdagger.aimpack.txt`: hardlink to `.aimpack` (falls back to copy). For tools
  rejecting unfamiliar extensions.

**Commit `dist/taskdagger.skill` after rebuilding**; aimpack outputs stay
untracked. The `.skill` is what a user installs and what a release tag points at.

Keep `skill/` text-only. aimpack is UTF-8 MIME; handed a binary it exits 0 and
loses the file. Packager skips aimpack if anything under `skill/` isn't valid
UTF-8. The `.skill` zip is unaffected.

Direct invocation:

```
python3 scripts/package_skill.py            # build everything available
python3 scripts/package_skill.py --check    # validate skill/ only, no output
python3 scripts/package_skill.py --no-aimpack
```

The packager refuses to build on: malformed `SKILL.md`, `description` over 1024
chars, reference doc cited but absent, dangling symlink, shipped `.py` that
doesn't parse, base64-wrapped doc that doesn't decode or lost its end marker.
Treat those as real errors; the bundle is opaque once shipped.

**Clone with symlink support.** `skill/references/taskdagger-cli.py` is a
symlink. With `core.symlinks=false` (Windows default) it becomes a 19-byte text
file. The `.py` parse check catches this.

## The wash subsystem

`skill/references/wash.md` carries the wash prompt and doctrine. Phase gates in
`design_phase.md`, `orchestrator.md`, `executor.md`, and `work_order_template.md`
point at it. `manifest.md` configures which phases wash under `wash.*` (on for
design, blueprint, executor; off for workers).

The wash is a single long unstructured generation: read the prompt, let it run,
categorize findings into A/B/C, act on them before the gate opens.

`references/washing_machine.py` is preserved as cold storage for multi-pass mode.
Invoke with `--multi-pass`. Machine-specific config in `manifest.md`
(`closure_confidence`, `skepticism_after_passes`, etc.) applies only to multi-pass.

**Operator documentation** for multi-pass mode lives on the `gh-pages` branch,
published at <https://swordsman.github.io/taskdagger/>. The `SENTINEL` / base64
validation in the packager is dormant; kept because it costs nothing.

## Editing the skill

Change `skill/`. Adding a reference doc means creating it under
`skill/references/` **and** wiring it into the routing table in `skill/SKILL.md`;
`--check` verifies the two agree. Exclusion policy lives in
`scripts/package_skill.py`.

## Multi-file edits

`skill/references/multiedit.py` is a block-addressed batch read/write tool that
ships with the skill. Symlink at repo root (`./multiedit`) for short invocation.
**Use for ALL file reads and writes in this repo.** See session-start item 3.

### Why multiedit exists

**Primary: minimizing tool-call round trips.** Every tool call re-sends the
entire context window. Context grows each turn; total burn is O(n^2). With 10
calls/turn, overhead is 110x baseline. Batching 20 into 1 saves 10.5x. Token
quota is finite; unnecessary round trips shorten the session.
See `references/tool_call_economics.md` and `references/tool_call_discipline.md`.

**Secondary: Edit-tool coupling.** The built-in Edit tool requires a prior
Read-tool call per file, creating invisible read/write coupling. Multiedit reads
from disk, edits, and writes atomically. All edits in a batch succeed together
or none write.

### Quick reference: common patterns

**Read one file** (whole-file granularity, one block, any unique string is a marker):
```
./multiedit read --granularity 10000 path/to/file.md
```

**Read several files at once** (saves N-1 round trips vs. reading individually):
```
./multiedit read --granularity 10 file1.md file2.md file3.md
```

**Replace a section between two headings:**
```
./multiedit edit --granularity 10000 doc.md <<'JSON'
[{"block": 0, "start": "## Old Section\n", "end": "## Next Section",
  "text": "## New Section\n\nNew content.\n\n## Next Section", "mode": "consume"}]
JSON
```

**Replace a single line** (include the newline in the marker for precision):
```
./multiedit edit --granularity 10000 file.py <<'JSON'
[{"block": 0, "start": "old_value = 42\n", "text": "old_value = 99\n"}]
JSON
```

**Delete a line:**
```
./multiedit edit --granularity 10000 file.py <<'JSON'
[{"block": 0, "start": "remove_this_line\n", "text": ""}]
JSON
```

**Edit multiple files in one call:**
```
./multiedit edit --granularity 10000 a.md b.md <<'JSON'
[{"file": 0, "block": 0, "start": "old in a", "text": "new in a"},
 {"file": 1, "block": 0, "start": "old in b", "text": "new in b"}]
JSON
```

**Write content to an empty file** (use `start: ""`, the empty string matches
once in an empty block):
```
./multiedit edit --granularity 10000 new_file.md <<'JSON'
[{"block": 0, "start": "", "text": "# New Document\n\nContent here.\n"}]
JSON
```

**Conditional edit** (only apply if a string is/isn't present in the block):
```
./multiedit edit --granularity 10000 config.md <<'JSON'
[{"block": 0, "start": "enabled = false\n", "text": "enabled = true\n",
  "if_contains": "enabled = false"}]
JSON
```

### Reading files

One Bash call, prints block-addressed content with `idx:subidx` headers:
```
./multiedit read --granularity 10 file1.md file2.md
```

`--granularity N` controls lines per block. Each block gets a header like
`a|idx:0|subidx:3|lines:31-->40|a`. Addresses are stable within a batch:
inserting into block 3 does not renumber block 7.

### Writing files

**CLI (preferred).** One Bash call, JSON edit spec on stdin:
```
./multiedit edit --granularity 10 file1.md file2.md <<'EDITS'
[
  {"file": 0, "block": 3, "start": "## Old heading", "end": "## Next heading",
   "text": "## New section\nContent here.\n"},
  {"file": 1, "block": 0, "start": "marker line", "text": "replacement\n"}
]
EDITS
```

Each entry in the JSON array:
- `file`: file index (0-based, order from CLI args). Defaults to 0.
- `block`: block subidx (required).
- `start`: start marker string (required). Must be unique in the block.
- `end`: optional end marker; replacement spans from start through end.
- `text`: replacement content. Defaults to empty string (deletion).
- `mode`: `"consume"` (default) replaces markers too. `"preserve"` keeps them.
- `end_block`: optional end_subidx to scope the end marker search.
- `if_contains`: conditional, only apply if this string exists in the block.
- `if_not_contains`: conditional, only apply if this string is absent.

Conditional edits that fail their check are silently skipped (reported to
stderr), not treated as errors.

**Python API.** The `sys.modules` registration hack is no longer required (the
internal types are NamedTuples, not dataclasses):

```python
from importlib.util import spec_from_file_location, module_from_spec
spec = spec_from_file_location("multiedit", "skill/references/multiedit.py")
mod = module_from_spec(spec)
spec.loader.exec_module(mod)

me = mod.MultiEdit(granularity=10)
me.read("skill/references/executor.md", "skill/references/chunks.md")
me.edit(0, 2, start="## Old heading", end="## Next heading", text="## New section\n\nContent here.\n")
me.edit(1, 5, start="marker line", text="replacement line\n")
me.apply()
```

### The `edit()` API

`me.edit(file_idx, block_idx, start=, end=, text=, mode=, end_subidx=)`

- `file_idx`: 0-based index into the files passed to `me.read()`, in order.
- `block_idx`: the `subidx` from the read output.
- `start`: a string that must appear exactly once in the block (or in the range
  `block_idx` through `end_subidx` if `end_subidx` is set). This is where the
  replacement begins.
- `end` (optional): a string marking where the replacement ends. Can be in the
  same block or a later block (cross-block spans are supported).
- `end_subidx` (optional): limits the search for `end` to blocks up through this
  subidx. Use when the end marker is not unique across all blocks.
- `text`: the replacement content.
- `mode`: `"consume"` (default) replaces the marker lines themselves along with
  everything between them. `"preserve"` keeps both marker lines and replaces
  only what is between them.

`me.apply()`: writes all staged edits atomically. If any edit fails validation
(non-unique marker, missing marker, overlapping edits), nothing is written.

### File management subcommands

```
./multiedit mv  SRC DST
./multiedit cp  SRC DST       # copies directories recursively
./multiedit rm  PATH [PATH...] # removes directories recursively
./multiedit mkdir PATH [PATH...]  # always -p
```

### Inspection subcommands

```
./multiedit grep PATTERN [PATH...] [-C N]
./multiedit hash PATH [PATH...]   # sha256, 12-char short hash
./multiedit wc   PATH [PATH...]   # lines / words / bytes
```

`grep` walks directories, supports regex, returns `filepath:line:content`.
`hash` output matches `sha256sum | cut -c1-12` for work-order anchoring.

### Internal data structures (for debugging)

- `me.files`: dict keyed by filepath to file content string.
- `me.blocks`: dict keyed by `(file_idx, subidx)` tuples to `_Block` NamedTuple
  objects. Each block has `.char_start`, `.char_end`, `.start_line`, `.end_line`.
- Content of a block: `me.files[path][block.char_start:block.char_end]`.

### Common failure modes and fixes

**"Non-unique start marker"**: The `start` string occurs more than once in the
target block(s). Fix by including more surrounding context to make it unique.
Never switch to Edit as a workaround.

**"Marker not found"**: The string is not in the block you specified. Likely the
block index is wrong; re-read the file to see current block assignments.

**Edit tool says "File has not been read yet"**: You read via multiedit but tried
to write via Edit. This is the exact failure mode multiedit exists to prevent.
Use `me.edit()` and `me.apply()` instead.

**Block boundaries shift between `apply()` calls**: The first edit changes block
layout. Fix: stage all edits with `me.edit()` before a single `me.apply()` call.
For files needing many scattered edits, use a large granularity
(`granularity=10000`) so the whole file is one block.

### What multiedit does NOT replace

- Running scripts, tests, and build commands in Bash.

## Tests

pytest is required but not bundled. In a fresh environment:
```
pip install pytest
python3 -m pytest tests/
```

One `tests/test_<subject>.py` per subject; read the directory rather than a
list here, which has gone stale twice.
The packager has no test suite; `--check` is its self-test.
