# taskdagger Repository Exploration — Verified Findings

**Verified:** 2026-08-30T21:06:59Z
**Commit:** `3db6eec` on `claude/repo-exploration-assessment-l0diqk`
**Packager status:** `check passed` (26 files, 391 KiB)

> **Staleness note (2026-08-31).** Findings 3A, 3B (year typos), 3C, 3E, 3F,
> and 3G were fixed in the same session that produced this document. The hashes
> and line numbers below reflect the pre-fix state. Current hashes:
> `agenda/README.md` `f3aeb5a8e7c0`, `CLAUDE.md` `ed2315eed837`,
> `build_digest.sh` `0e27a5de0281`, `build_monitor.sh` `f4150ba0546f`,
> `WO-02` `e13fd946d4cd`, `WO-07` `ee2a1a8734df`, `WO-19` `43e5a3a9511b`,
> `multiedit.py` `51e1fd04009a` (empty-file + permission fix added).
> Findings 3D (design/08 action items) and 3G (no dependency manifest) remain
> open. Section 4 (to-consider items) and sections 5–8 are still current.

---

## 1. What taskdagger is

An AI agent skill for decomposing software projects into parallel-executable task
graphs. Core innovation: **contract freezing replaces dependency completion as the
build-readiness gate** — once both sides freeze an interface contract, both build
simultaneously. The deliverable is `dist/taskdagger.skill`, a zip bundle installed
by users, not a library they import.

Four-phase model: Design (Phase 0) → DAG Assembly (Phase 1) → Build (Phase 2,
parallel) → Verify (Phase 3). Three operating modes: spec-only, validated,
enforced.

The Dragonglass PoC proved end-to-end feasibility: 31/31 tasks, 1299 Python tests,
320 frontend tests, running system (REST + MCP + SPA). Its after-action report in
`references/aar__dragonglass-poc-20260804/` is the only measured evidence the
project has about itself.

---

## 2. Current project state

### Filesystem reality (verified)

| Directory | Count | Exists on disk |
|-----------|-------|----------------|
| `agenda/done/` | 24 files | yes |
| `agenda/to-consider/` | 9 files | yes |
| `agenda/todo/` | 0 | **directory does not exist** |
| `agenda/doing/` | 0 | **directory does not exist** |
| `agenda/blocked/` | 0 | **directory does not exist** |

All 22 work orders (WO-01 through WO-22) plus `batch-read-write-helper` and
`oneshot-wash-primary` are in `done/`.

### Most recent completions (today, 2026-08-30)

- **WO-17** (recursive black-box design to axioms): Done. Integrated into
  `design_phase.md`, `manifest.md`, `CLAUDE.md`.
- **WO-04** (wash cycle interruption): Shelved. One-shot prompt replaces
  multi-pass cycles; machine preserved as cold storage under `--multi-pass`.
- **WO-05** (wash record consumption): Shelved. Same reason as WO-04. Two
  sub-items survive as separate future work (AAR trigger gate, Dragonglass
  numbers as first data point).
- **WO-22** (multiedit full CLI): Done. `mv/cp/rm/mkdir`, `grep/hash/wc`,
  conditional routing.

---

## 3. Inconsistencies found

### 3A. `agenda/README.md` was stale — **FIXED**

**File:** `agenda/README.md` (was `a61a856cc0bf`, now `f3aeb5a8e7c0`)

The README claims three states that no longer match the filesystem:

| README claim (lines 47–129) | Filesystem reality |
|---|---|
| "Blocked (1) — WO-17" | WO-17 is in `done/`. Done 2026-08-30. |
| "Done (12)" — lists WO-03,06,08,10,11,12,13,14,15,16,18,21 | `done/` has **24** files. Missing from the README's list: WO-01, WO-02, WO-04, WO-05, WO-07, WO-09, WO-17, WO-19, WO-20, WO-22, `batch-read-write-helper`, `oneshot-wash-primary`. |
| "Todo (8)" — lists WO-01, WO-02, WO-05, WO-04, WO-20, plus others | `todo/` directory does not exist. All named items are in `done/`. |
| "To consider (8)" | `to-consider/` has **9** files. `ai-native-artifacts.md` is present but not listed. |

The README also describes the batch-read-write-helper under "To consider" (lines
106–109) as not-yet-done, but it is in `done/` with outcome recorded.

**Quote (lines 47–51):**
> **Blocked (1)** — needs Type 0
>
> - `WO-17` recursive black-box design to axioms. **Specification missing**; it was
>   described in a session that was not recovered. `CLAUDE.md` nags about this every
>   session. Do not implement it from its title.

**Quote (lines 119–120):**
> **Todo (8)** — start here. Suggested order:
> 1. **WO-01 + WO-02 together** — they overlap at the freeze gate.

Both are now in `done/`.

**Impact:** Any new session starting from `agenda/README.md` (as instructed by
CLAUDE.md) will see 8 todo items that are already complete, 1 blocked item that is
done, and will miss 12 done items. It may redo work.

### 3B. Done items with missing or inconsistent metadata — year typos **FIXED**

**15 of 24 `done/` files lack a `**Status:**` line.** The agenda protocol
(rule 4) says done files record the outcome. All 24 do record outcomes somewhere
in the file — but in inconsistent formats: some use `**Status:**` headers, some
use `> **Outcome (date).**` blockquotes, some bury it in the Priority line. A
session scanning for completion evidence by grepping headers will miss most of
them.


**Three done files carry `2025` dates (should be `2026`):**
- `WO-02-external-library-contracts.md` line 3: `**Status:** Done — 2025-08-25`
- `WO-07-test-path-allocation.md` line 3: `**Status:** Done — 2025-08-25`
- `WO-19-session-handoff-policy.md` line 3: `**Status:** Done — 2025-08-25`

### 3C. CLAUDE.md broken sentence — **FIXED**

**File:** `CLAUDE.md` (was `aa3180834eb0`, now `ed2315eed837`)

```
published at <https://swordsman.github.io/taskdagger/>. The `SENTINEL` / base64 validation in the packager is

now dormant — kept because it costs nothing and guards any future encoded doc.
```

The sentence breaks across a blank line, creating a visible paragraph break in the
middle of a sentence. This is a formatting defect, not a content one — the meaning
is intact.

### 3D. `design/08-open-questions-and-deferred.md` — action items never executed

**File:** `design/08-open-questions-and-deferred.md` (hash `feaef73b7aa1`)

Four action items documented with explicit `**Action:**` markers, none completed:

1. **Health Check vs Validate rationale** (lines 13–27)
   > **Action:** Add this distinction to the seed's SKILL.md or speaks_protocol.py docstring.

2. **Stability Tier Governance** (lines 31–42)
   > **Action:** Add this policy to the seed's SKILL.md or SEED_MANIFEST.md.

3. **Companion Skill operational behavior** (lines 73–83)
   > **Action:** Add a "Design Phase Integration" section to the seed's SKILL.md describing the consultation protocol.

4. **Lightweight Export Conventions** (line 68)
   > Add a note to doc 06: "Future exporters must implement the same `Serializer` interface..."

**Context:** This file is dated 2026-07-26, authored by DeepSeek during a
different project phase (the Evolution-by-Contract seed in `references/seed__*`).
These action items target the *seed's* SKILL.md, not taskdagger's. They may be
obsolete if the seed's role has been settled — but that judgment is Type 0's, not
mine.

### 3E. `build_digest.sh` — unguarded external command — **FIXED**

**File:** `build_digest.sh` (was `bb7e506a599c`, now `0e27a5de0281`)

```bash
echo "$batch" | ds -m flash --persist off \
    --out "$DIGEST_OUT" \
    "Summarize this build output..."
```

`ds` is an external CLI tool (DeepSeek). No existence check, no error handling.
The script runs under `set -euo pipefail` so a missing `ds` will crash it with a
command-not-found error, which is visible but not helpful.

### 3F. `build_monitor.sh` — misleading path in user-facing message — **FIXED**

**File:** `build_monitor.sh` (was `b0488b012ba5`, now `f4150ba0546f`)

```bash
echo "  ./taskdagger/build_monitor.sh $DIR $other_delay"
```

This echo prints a hint path `./taskdagger/build_monitor.sh` to the user. The
actual script is at `./build_monitor.sh` in the repo root. The hint would be
correct only if the script were invoked from a parent directory containing a
`taskdagger/` clone. The actual script invocation on line 20 uses
`"$(dirname "$0")/build_check.sh"` correctly — it's only the user-facing hint
that's wrong.

### 3G. No dependency manifest and no pytest — pytest note **FIXED** in CLAUDE.md

The repo has no `requirements.txt`, `pyproject.toml`, or `setup.py`. The test
suite (`tests/`) requires pytest, but `python3 -m pytest` fails in a fresh
environment with `No module named pytest`. Any session that needs to run tests
must `pip install pytest` first. CLAUDE.md's Tests section now documents this.
The dependency manifest gap remains — no `requirements.txt` or equivalent.

---

## 4. The nine to-consider items

These are the forward-looking items. Each is in `agenda/to-consider/` with its
rationale.

### 4.1 Brownfield adoption (`brownfield-adoption.md`)

Running taskdagger against an existing codebase. The largest item and the one that
unlocks dogfooding. Extracted contracts are descriptive where frozen ones are
prescriptive, so they need a maturity state that cannot be silently promoted.

> **Source quote (lines 1–4):**
> "Could we take an existing project and create design docs, a dag.json and work
> orders out of it? Would we consider the work that's already been done as virtual
> contracts?"

### 4.2 S-expression DAGs (`sexpr-dag.md`)

Collides with WO-09 (contract hash reproducibility) — the contract hash must be
defined over the canonical form before that recipe is pinned. JSON stays as an
optional mode; the DAG itself potentially executable.

### 4.3 Reader optimization (`ai-native-artifacts.md`)

Shipped documents are optimized for neither humans nor AI. Measured:
`wash.md` is 93 prose / 4 code, `executor_impl.md` is 1 prose / 149 code,
`state.md` is 4 prose / 63 table. Three unrelated registers in one directory.
Separating the two readers' content comes before any question of two versions.

### 4.4 Modularity + file index (`modularity-and-file-index.md`)

The modularity half restates existing doctrine less precisely. The index half is
new: generated downhill (greenfield) but extracted uphill (brownfield). Bridges the
two adoption paths.

### 4.5 Knowledgebase mechanism (`knowledgebase-mechanism.md`)

Intent settled: pre-wash checks, not post-wash retrieval. Mechanism open. The
obvious implementation (inject past findings into wash context) is documented as
wrong — a wash aims away from what is already surfaced, so a retrieved corpus
suppresses exactly where it was meant to sharpen.

> **Constraint (PROVENANCE.md, agenda/README.md):** "Run accumulated knowledge as
> checks before the wash." / "Harvest shapes and detectors, not findings."

### 4.6 Repo-state convention (`repo-state-convention.md`)

Generalizes `agenda/` beyond taskdagger. Blocked on two cheap decisions: bucket
set and where the convention lives. Not a taskdagger item — bigger scope.

### 4.7 Work-order spec citations (`work-order-spec-citations.md`)

Now possible because WO-21 gave the spec addressable section numbers. Whether it's
worth doing turns on a worker-autonomy question, not a formatting one. P3.

### 4.8 Prewash redactions (`prewash-redactions.md`)

Redactions from the original wash prompt committed in `799d31c`. If the shipped
version underperforms, these are candidates for remerge.

### 4.9 Rename CLI importable (`rename-cli-importable.md`)

`taskdagger-cli.py` has a hyphen, making it unimportable via normal Python import.

---

## 5. Data integrity notes

### Dragonglass AAR — two known-bad figures

**File:** `references/aar__dragonglass-poc-20260804/PROVENANCE.md`
(hash `a11fdf96d270`), lines 82–87

> Two figures in this corpus are known to be wrong or unreliable, corrected in
> `design/11` §2.1 and WO-11 — do not cite them without reading those:
>
> - `wash-analysis.md` F2 attributes the executor's context size to "carrying
>   worker reports of 60k–135k tokens each." A worker's context does not transfer
>   to its parent; only its final report does. The figure is worker-*internal*
>   spend.
> - `telemetry.json` token totals measure final or reported spend, not cumulative
>   billing, so they cannot price a wash that re-bills the full context every pass.

These are already documented and self-correcting (PROVENANCE points to the
correction). No action needed beyond awareness.

---

## 6. Goals, needs, and wants — synthesized

### Established goals (from CLAUDE.md, design/11, skill/SKILL.md)

1. **Parallel build via contract freezing.** The core value proposition. Proven in
   Dragonglass.
2. **Worker autonomy.** Self-contained work orders; no full DAG in worker context.
3. **Empirical quality gates.** Fixtures on contracts, chunk verification before
   exposure, blast radius bounded by chunk isolation.
4. **Scalable AI tooling.** Budget-aware washing, detector reuse, defect shapes
   generalized from findings.
5. **Resilience by design.** Every failure becomes a detector; shapes compile to
   checks; the skill evolves from its own failures (`skill/resilience.md`).

### Unmet needs (blocking forward progress)

1. **Brownfield validation.** No mechanism for existing codebases. Blocks
   dogfooding. The companion skill behavior (design/08 §4) is a prerequisite.
2. **Stale agenda README.** Any new session mis-orients on arrival. The single
   most damaging inconsistency because CLAUDE.md sends every session to this
   file first.
3. **Test runner prerequisite.** pytest not installed, no dependency manifest.
   Sessions cannot verify changes.

### Wants (would improve quality of life)

1. **Document reader optimization.** Mixed registers in shipped docs make them
   harder for both humans and AI to consume.
2. **S-expression DAGs.** Cleaner programmatic manipulation; executable DAGs.
3. **Knowledgebase mechanism.** Pre-wash checks from accumulated shapes/detectors.
4. **Repo-state convention.** Generalize `agenda/` for other projects.
5. **CLI rename.** `taskdagger-cli.py` → importable module name.
6. **Build script hardening.** `ds` existence check, path fix.

---

## 7. Recommended actions (prioritized)

### P0 — Fix before any other session starts

**7.1 Update `agenda/README.md` to match filesystem.**
The file describes a state that no longer exists. 8 "todo" items are done, 1
"blocked" item is done, 12 done items are missing from the done list. Rewrite the
Current State section to reflect the actual 24-done / 0-doing / 0-todo /
0-blocked / 9-to-consider reality.

**Target:** `agenda/README.md` (hash `a61a856cc0bf`), lines 45–130 (the entire
"Current state" section through end of "Todo"). Anchor: `## Current state`.

**7.2 Fix year typos in three done files.**
`2025` → `2026` on line 3 of each:
- `agenda/done/WO-02-external-library-contracts.md` (hash `cca60ea06832`)
- `agenda/done/WO-07-test-path-allocation.md`
- `agenda/done/WO-19-session-handoff-policy.md`
Anchor: `**Status:** Done — 2025-08-25`

### P1 — High value, low effort

**7.3 Fix CLAUDE.md broken sentence** at lines 465–467. Remove the blank line
between "is" and "now dormant".

**7.4 ~~Add outcome headers~~ — NOT NEEDED.** All 24 done files do record
outcomes; the format is inconsistent (headers vs blockquotes vs inline) but no
information is missing. A future cleanup could standardize, but it's cosmetic.


**7.5 Fix `build_monitor.sh` line 31** — change
`./taskdagger/build_monitor.sh` to `$(dirname "$0")/build_monitor.sh` or just
`./build_monitor.sh` with a note about invocation context.

### P2 — Strategic

**7.6 Evaluate design/08 action items** with Type 0. These target the EBC seed
(`references/seed__evolution-by-contract/`), not taskdagger's own skill. Confirm
whether they are still relevant or should be retired. If relevant, they become
agenda items; if not, mark design/08 as historical.

**7.7 Prioritize to-consider items.** Brownfield adoption and knowledgebase
mechanism were identified as Type 0 priorities. Move them toward `todo/` once
their mechanism decisions are made.

**7.8 Add `ds` existence check** to `build_digest.sh` — a `command -v ds` guard
with a clear error message.

---

## 8. What a fresh implementation session needs to know

1. **Use multiedit for all reads and writes.** Not Read/Edit/Write. See CLAUDE.md
   session-start items 3 and 6.
2. **`agenda/README.md` is stale.** Trust the filesystem (`ls agenda/done/`,
   `ls agenda/to-consider/`), not the README's Current State section — until it
   is updated per §7.1 above.
3. **pytest must be installed.** `pip install pytest` before running tests.
4. **Rebuild after any `skill/` edit.** Run `python3 scripts/package_skill.py`
   and commit `dist/taskdagger.skill`.
5. **CLAUDE.md rule 5 (no PR/CI apparatus)** — create the PR when pushing, stop
   there. No CI watching, no drive-to-green.
6. **CLAUDE.md rule 9 (inference is for what cannot be computed)** — grep and
   script rather than read-and-judge for any mechanical check.
