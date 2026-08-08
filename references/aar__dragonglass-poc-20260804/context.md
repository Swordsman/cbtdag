# Context — what this session was, for a reader who wasn't there

Written so this folder is interpretable on its own, months later or from another
project. Everything below is background; the findings are in `README.md`,
`defect-shapes.md` and `wash-analysis.md`.

## The project

**Dragonglass** is a browser-based, Obsidian-compatible knowledge base with a
SQLite backend, built for human + AI-agent shared memory. Two protocols sit over
one store: **REST** for the browser UI, **MCP** for agents. A filesystem "vault"
of Markdown files stays the user-facing artifact — the hard constraint is that
the vault directory must remain openable in Obsidian Desktop at all times, with
`.md` files round-tripping **byte-identically**. That constraint is why several
findings here concern YAML frontmatter fidelity: re-serialising a human's
frontmatter from a parsed dict silently rewrites key order, quoting and comments.

Scope of this session: the **PoC tier** — 31 of 98 planned tasks. Later tiers
(MVP, Should, Nice, Thorough) were not attempted.

## The method: taskdagger

A contract-based parallel build system. The short version:

- A **design spec** (prose) is decomposed into a **DAG** of tasks (`dag.json`).
- Every edge between tasks carries a **contract**: a typed interface with a
  signature, invariants, side effects, and **fixtures** (executable golden
  examples). A contract is `provisional` until **frozen**.
- **Freezing** makes a contract immutable. Once frozen, two builders can work on
  either side of it simultaneously without waiting for each other — that
  parallelism is the entire point. Changing a frozen contract requires explicit
  **renegotiation** (break → amend → re-freeze), which invalidates its hash and
  every work order referencing it.
- Tasks are grouped into **chunks** (connected subgraphs assigned to one builder).
  Contracts crossing a chunk edge are **boundary** contracts and must be frozen;
  contracts inside a chunk are **internal** and may stay provisional.
- The **executor** coordinates: it never does a worker's job. It generates a
  self-contained **work order** (a single `.md` file) per task and dispatches a
  **worker** with nothing else — no DAG, no other tasks, no system state. This
  isolation is deliberate; workers are black boxes.
- **Semantic conventions** (`conv-*`, snapshotted in `conventions-snapshot.json`)
  declare authoritative interpretations — units, path formats, timestamp shapes,
  error vocabularies — so independent workers cannot coin-flip differently on the
  same ambiguity.
- **Mode** here was `spec-only`: contracts honoured by convention, no stub
  generation, no enforcement harness. Workers implement directly against contract
  text and fixtures.

## The wash

A "context window washing" cycle: an agent repeatedly sweeps its own context for
what it has *not* yet considered, submitting findings into three slots —

- **slot A** — real findings, things actually wrong, nameable and locatable
- **slot B** — considered and rejected, with the reason (records a decision so it
  is not chased twice)
- **slot C** — could not settle; open questions needing a fresh look

The mechanism deliberately removes the *stop* decision from the washing agent, on
the reasoning that an agent wanting to move on is not a neutral judge of whether
it may. A separate tool decides whether to continue. Records land in
`.taskdagger/wash/` — copied here as `wash-cycles/`, since that directory is
gitignored and would otherwise be lost with the container.

Washes run at phase boundaries: design, DAG assembly (**especially before
freezing**, since frozen contracts are immutable), and executor gates. Worker
washes default off.

## The drone pattern

An experiment run during this build, not part of taskdagger. A Claude **pilot**
subagent drives an external model (**DeepSeek**) to write an implementation while
the pilot writes the test suite **independently**, never showing it to the
generating model. Motive: when one agent writes both code and tests, a
misreading of the spec is encoded identically in both and the suite passes green.
Splitting them makes the tests a genuine check. Secondary motive: moving
generation cost off the Claude quota.

Recorded per-task in `telemetry.json` as `mode: drone`, with round-trip counts.

## Roles referenced in the reports

| Term | Meaning |
|---|---|
| Type 0 | the human |
| executor | the coordinating agent (Claude Opus 5 here) |
| worker | an isolated subagent building exactly one task |
| pilot | a worker that drives an external model rather than implementing directly |

## Where referenced files live

See `provenance.json`. Repo-local files (`dag.json`, `dag-assembly-notes.md`,
work orders, the vendored EBC seed) resolve by checking out the pinned commit.
The taskdagger skill files (`executor.md`, `wash.md`, `aar.md`, `manifest.md`)
live **outside** this repo and are versioned separately — content hashes are
recorded there so the exact revision can be identified, but they will not resolve
from this folder alone.
