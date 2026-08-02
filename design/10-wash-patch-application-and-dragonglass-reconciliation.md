# Wash Patch Application & Dragonglass Seed Reconciliation

**Created:** 2026-08-02
**Last modified:** 2026-08-02
**Revision:** 1
**Authoring CLI:** Claude Code
**Session ID:** taskdagger-dragonglass-scout-73rv4f

> **Status:** Record of applied changes. The patches queued in docs 08 and 09 are now applied; this document records what was done, plus the outcome of the Dragonglass↔seed reconciliation that the split into two repositories had left dangling.

---

## 1. Wash Patches Applied (from docs 08 & 09)

| Item | Source | Applied to |
|---|---|---|
| Companion skill query protocol | 09 §3 | Seed `SKILL.md` → Core Operations → 1. Lookup |
| Stability tier governance policy | 08 §2 | Seed `SKILL.md` → new "Stability Tier Governance" section |
| validate() / health_check() design rationale | 08 §1 | Seed `SKILL.md` → new "Validate vs Health Check" section; docstrings in `speaks_protocol.py` |
| `batch_wiring_validator()` | 09 §4 | Seed `speaks_protocol.py` (verbatim from 09) |
| Doc 03 cross-reference to SpeaksProtocol + seed | 09 §1 | Doc 03 → new "Implementation" section (doc 03 has no "Inheritance" section, so the alternative placement was used) |
| Doc 07 / inventory pointer to seed registry | 09 §2 | Applied to `dragonglass:design/01-interface-inventory.md` (doc 07 here is now a pointer stub — see §3) |

Seed version bumped **1.0.0 → 1.1.0** (registry version unchanged at 1.0.0). Stale references to a nonexistent `validation.py` in `SKILL.md` were corrected to `speaks_protocol.py`.

Not applied (remain open in doc 08): §3.5 universal library versioning policy as a standalone governance document, §3.6 layer count configurability formalization, §3.8 exporter naming conventions note for doc 06.

## 2. Bug Found & Fixed: `wiring_validator` Step 3

Smoke-testing the patched `speaks_protocol.py` exposed a pre-existing bug: step 3 read `expected_type.__abstractmethods__` — the *category's* abstract set, which is non-empty for every real ABC — instead of the component's class. Effect: every conforming component failed wiring with "missing abstract methods." Fixed to `component.__class__.__abstractmethods__`. Verified: conforming components pass; non-inheriting components are rejected at step 2; negative attestation fires at step 1; `batch_wiring_validator` collects only genuine failures.

## 3. Dragonglass Reconciliation

Context: the Dragonglass DAG (Phase 2) was assembled in an environment where this seed was unavailable. The assembly treated the registry table embedded in the design spec as the authoritative copy and left a standing instruction to diff against the seed when available. Both repos are now accessible side by side; the diff was performed 2026-08-02.

**Registry table vs `registry.json` — verdict: faithful.** All 14 categories the Dragonglass spec claims match the seed exactly on names and layers, and every cited implementation name exists in the seed's `known_implementations`. No drift on the axes the DAG's layering validation depends on.

**Two real divergences found and fixed on the Dragonglass side:**

1. **Protocol shape drift.** The frozen scaffold contract (`contract-scaffold-python-package`) had invented simplified signatures — `validate() -> list[str]`, `health_check() -> HealthStatus(ok, detail)`, both abstract, "reject() deferred" — that don't match this seed's actual protocol (`ValidationReport` / `HealthReport`, concrete-with-defaults, negative attestation built in). Renegotiated pre-build to match the seed (see `dragonglass:dag-assembly-notes.md` §7).
2. **SyncStrategy omission.** The Dragonglass table folded LastWriteWins into its SyncEngine row; the seed correctly models `SyncStrategy` as its own layer-3 category. Dragonglass consumes it (LastWriteWins is baked into its sync conventions), so SyncStrategy was added as the 15th category ABC in the renegotiated contract.

**Seed vendored into Dragonglass** at the same relative path (`references/seed__evolution-by-contract/`), post-patch, so the Dragonglass build is self-contained. This repo remains the upstream source of truth; the Dragonglass copy is a vendored snapshot of seed v1.1.0. Reconcile via the SEED_MANIFEST merge procedure if they diverge.

**Doc 07 stubbed.** The interface inventory content lives in the Dragonglass repo; doc 07 here is now a pointer to prevent the two copies drifting.

---

> **Precedence:** This file is newer than docs 03–09 and the seed files it describes. Where claims conflict, this record reflects the applied state.
