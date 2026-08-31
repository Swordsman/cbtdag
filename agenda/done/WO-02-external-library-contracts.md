# WO-02 — Contracts wrapping external libraries must be verified before freezing

**Status:** Done — 2026-08-25

**Outcome:** Freeze requirement added to `contracts.md` (library name, version, session). `orchestrator.md` 4.6a covers both paths (verify now vs provisional-pending-verification with stuck-not-shim routing). `design_phase.md` notes stack assumptions in the external dependencies checklist. Optional CLI query deferred (acceptance allows warn-level visibility). Package check and 108 tests pass.

**Priority:** P1
**Source:** `design/11-dragonglass-execution-findings.md` F5

## Problem

A contract whose signature names a third-party library is written during design,
from memory or expectation, and frozen before anyone has looked at the installed
library. The freeze then makes the wrong API immutable for every consumer.

Nothing in `skill/` currently asks for this verification. Searched: no guidance
exists on checking a contract against a real library surface.

## Evidence

`contract-mcp-server-core` was frozen assuming the `mcp` SDK's surface. The B24
worker was instructed to verify the real SDK before building and to report
`stuck` rather than build a shim. Against `mcp` 2.0.0 it found:

| Contract assumed | Reality |
|---|---|
| `mcp.Server` | No bare `mcp.Server`. Low-level is `mcp.server.lowlevel.Server`; the decorator-driven server is `mcp.server.mcpserver.MCPServer` |
| `run_stdio(server) -> None` | Real entry point is async `MCPServer.run_stdio_async()` |
| `tool_error(...)` raised | Must be **returned, not raised**. `Tool.run()` catches anything raised and rewrites the message, corrupting the exact `'code: message'` text the fixtures and `conv-mcp-errors` require |

The contract's own surface survived — a sync `run_stdio`, a `tool_error(code,
message)` helper — so it was not renegotiated. That outcome was luck plus a
careful worker instruction, not a property of the protocol. The raise-vs-return
inversion in particular leaks into all seven downstream MCP tasks and would have
produced seven silently wrong error paths.

## Change

Add an explicit pre-freeze requirement. A contract is not freezable if its
signature, invariants, or fixtures name an external library and no one has
checked the library.

**`skill/references/contracts.md`** — add to the freeze requirements: any
contract referencing a third-party API must record, in the contract, the library
name and the exact version verified against. Freezing against an unverified or
unpinned library is a defect, not a shortcut.

**`skill/references/orchestrator.md`** — during contract compilation, flag every
contract whose signature references a non-stdlib symbol. Either verify it in
session, or mark the contract provisional and route the verification to the first
consuming task with an explicit instruction to report `stuck` on divergence
rather than shim. Dragonglass's B24 instruction is the model — quote it.

**`skill/references/design_phase.md`** — a brief note that stack choices made
during design are assumptions until checked, and that the cost of checking is
lowest before anything freezes.

Optionally add a `contract-libs` CLI query listing contracts with external
references and their recorded verification status, so the executor can see what
is unverified before dispatching.

## Acceptance

- `contracts.md` states the requirement and what must be recorded (library,
  version, date or session).
- `orchestrator.md` describes both paths — verify now, or freeze provisional and
  route with a stuck-not-shim instruction — and says which to prefer when.
- A contract carrying an external reference with no recorded verification is
  visible: either the CLI reports it, or the freeze gate warns. Warn is
  acceptable here; unlike WO-01's checks this one cannot be decided statically.
- `python3 scripts/package_skill.py --check` passes.

## Notes

Do not make this a hard block in the freeze gate. Verification requires the
library installed, which is often false at design time — a hard block would push
people to freeze late, losing the parallelism the whole protocol exists to
unlock. Provisional-plus-routed-verification is the honest path and should be
first-class rather than a workaround.

The "report stuck rather than shim" instruction is the transferable part. A
worker that shims a diverged API produces something that passes its fixtures and
is wrong for every later consumer.
