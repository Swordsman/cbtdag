# WO-22 — Multiedit as a complete file-operations CLI

**Priority:** P1
**Source:** Type 0, 2026-08-29. "is it structured properly as a convenient
intuitive cli or isnt it? ... mv/cp/rm/grep/etc ... conditionally route
operations depending on the results of reads and greps ... reducing the number
of inference calls."

## Problem

Multiedit is half a CLI. The read path works from the command line. The write
path requires dropping into Python with a 6-line import boilerplate that
includes a `sys.modules` registration hack for Python 3.11 dataclass
compatibility — a gotcha that has burned multiple sessions. File management
(mv, cp, rm, mkdir) and inspection (grep, sha256sum) remain separate Bash calls.
Conditional operations — read a file, decide based on content, act accordingly —
require an inference round-trip that a sufficiently expressive CLI could avoid.

The result is that every write operation costs an inference call to construct a
Python script, and every conditional operation (read → check → branch → act)
costs at minimum two calls where one would suffice. The tool was built to reduce
round-trips on batch reads and writes, but its own write interface reintroduces
them.

### The `sys.modules` problem specifically

Python 3.11 changed how `__set_name__` fires during dataclass construction.
When `spec_from_file_location` + `exec_module` processes `multiedit.py`, the
three `@dataclass` classes (`_Block` and two others) trigger `__set_name__`,
which looks up the owning module via `sys.modules`. The module is not registered
there yet — `exec_module` is still running — so `__set_name__` gets `None` and
`None.__dict__` raises `AttributeError`. The fix is `sys.modules["multiedit"] =
mod` before `exec_module`. This is not a multiedit bug — it is a Python 3.11
interaction with dynamic imports of dataclass-bearing modules. But every API
consumer must know about it, which is the design problem: a CLI subcommand for
writes would handle its own imports and no consumer would ever encounter it.

## Change

Extend `multiedit.py` from a read-only CLI with a Python write API into a
complete file-operations CLI. The Python API stays available for programmatic
use; the CLI becomes the primary interface for agent sessions.

### 1. CLI write subcommand

Add `multiedit.py write` (or `edit`) that accepts edits as structured input —
either arguments or a JSON/heredoc spec on stdin. The spec format needs to
express the same things the Python API does: file index, block index, start
marker, end marker, text, mode (consume/preserve), end_subidx.

Design consideration: whether a single JSON blob or a sequence of positional
arguments is more ergonomic for the agent use case. The agent writes one Bash
call either way — the question is whether constructing JSON or constructing
arguments is more error-prone and more token-expensive. JSON is self-documenting
but verbose; positional arguments are compact but fragile. A middle ground: a
small number of named flags with the replacement text on stdin.

The point is that a write should be one Bash call with no Python import
boilerplate.

### 2. File management subcommands

Add subcommands for the operations currently delegated to Bash:

- `multiedit.py mv <src> <dst>` — move/rename
- `multiedit.py cp <src> <dst>` — copy
- `multiedit.py rm <path> [path ...]` — remove
- `multiedit.py mkdir <path>` — create directory

These are trivial wrappers, but they unify the tool surface: one command for
everything file-related, which means one thing to remember and one thing a hook
can gate. The current situation — "use multiedit for reads and writes, but
switch to Bash for mv/cp/rm" — is exactly the kind of split that invites
circumvention.

### 3. Inspection subcommands

- `multiedit.py grep <pattern> [path ...]` — search with match context
- `multiedit.py hash <path> [path ...]` — sha256sum short-hash per file
- `multiedit.py wc <path> [path ...]` — line/word/byte counts

Same rationale as file management. These do not need to be feature-complete
replacements for the real tools — they need to be sufficient for the use cases
that currently break the tool boundary (checking a hash before editing, grepping
before deciding what to edit).

### 4. Conditional routing

This is the high-value addition. The agent currently reads a file, returns to
inference to inspect the content, then writes — two calls minimum for any
decision that depends on file content. A conditional mode would allow:

```
multiedit.py read-and-edit --granularity 10 \
  --if-contains "def old_function" \
  --then-edit '{"start": "def old_function", "text": "def new_function..."}' \
  --else-edit '{"start": "# placeholder", "text": "def new_function..."}' \
  file.py
```

Or more generally: read, grep/match, branch, apply different edits. The design
question is how much expressiveness to offer before this becomes a scripting
language. The line should be: conditions that check for the presence or absence
of a string in a block, which is the operation that accounts for most
read-then-decide-then-write round-trips. Anything requiring semantic judgment
stays with inference.

Candidate conditions:
- `contains(block, string)` — the common case
- `not_contains(block, string)` — "add X if it's not already there"
- `match(block, pattern)` — regex variant for the cases grep handles today

Each condition gates an edit spec. All edits are still validated and applied
atomically.

### 5. Eliminate the `sys.modules` requirement for API consumers

If the Python API is retained (and it should be — some programmatic uses are
genuinely easier in Python), the dataclasses that trigger the `__set_name__`
issue should either:

- Be restructured to not require module registration (plain classes with
  `__init__`, or `NamedTuple`, or slots-based), or
- The module should self-register in `sys.modules` during import if it detects
  it has not been registered (a `try/except` in module scope).

Either way the consumer should not need to know about Python 3.11 dataclass
internals to use the tool.

### 6. Atomic multi-operation sequences

Currently `apply()` is atomic for edits within a single `MultiEdit` session.
Extend this to mixed operations: read files, make edits, move/rename files, all
in one atomic batch. If any step fails validation, nothing writes. This covers
the common pattern of "edit a file and then move it" (e.g., updating an agenda
item and moving it from `todo/` to `done/`).

## Outcome

**Completed 2026-08-30.**

All acceptance criteria met:

- `multiedit.py edit` works from a single Bash call with JSON on stdin. No
  Python import boilerplate needed.
- `mv/cp/rm/mkdir` subcommands work and behave consistently with coreutils.
- `grep` returns matching lines with context; `hash` returns 12-char sha256
  short hashes; `wc` returns lines/words/bytes.
- Conditional edits (`if_contains`, `if_not_contains`) work from the JSON spec,
  silently skipping unmet conditions.
- `sys.modules` hack eliminated — internal types are NamedTuples, not
  dataclasses, so `exec_module` works without pre-registration.
- 57 tests pass (31 existing + 26 new covering CLI edit, file management,
  inspection, conditionals, and the sys.modules fix).
- `package_skill.py --check` passes.
- CLAUDE.md updated with new subcommand documentation.

**Not implemented:** Atomic multi-operation sequences (WO-22 section 6). The
JSON edit spec does not support mixed edit+file-ops in one transaction. This can
be added later if the use case materialises — the current design handles the
common patterns (edit-then-move is two CLI calls, which is how agenda items work
already).

- `multiedit.py write` (or `edit`) works from a single Bash call with no Python
  import. Replacement text can be passed via heredoc or file.
- `multiedit.py mv/cp/rm/mkdir` work and are consistent with Bash equivalents.
- `multiedit.py grep/hash` return output sufficient for the work-order anchoring
  use case (matching lines with context, short hashes).
- At least one conditional form (if-contains/then-edit) works from the CLI and
  saves a round-trip on the common read-decide-write pattern.
- The `sys.modules` hack is not required by Python API consumers on 3.11+.
- `python3 -m pytest tests/test_multiedit.py` passes with new tests covering
  CLI write, file management, inspection, and conditional routing.
- `python3 scripts/package_skill.py --check` passes.
- CLAUDE.md updated to document the new subcommands.

## Notes

The goal is one tool for all file operations, not a shell replacement. The
subcommands should be thin and predictable. Expressiveness stops at string
matching — anything requiring interpretation stays with inference, which is rule
9's boundary: "inference is for what cannot be computed."

The hook enforcement design (gating Read/Edit/Write tools and Bash file I/O to
force multiedit usage) is currently paused. A complete multiedit CLI is the
prerequisite for that enforcement — you cannot gate the alternatives until the
primary tool covers all the cases they handle. This work order unblocks that.
