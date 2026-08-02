# Open Questions & Deferred Design Work

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro)
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Working document. Items surfaced during context-window wash that aren't yet captured in design docs. Review and resolve before DAG assembly.

---

## 1. Health Check vs Validate — Design Rationale

**Source:** Conversation (not in any design doc).

`validate()` and `health_check()` are separate methods on `SpeaksProtocol`, but the design rationale for the separation isn't documented.

- `validate()` = structural: "am I correctly built?" (abstract methods implemented, round-trip tests pass). Runs at startup. Failure is fatal (WiringError).
- `health_check()` = operational: "am I currently functioning?" (disk space, connection health, index freshness). Runs periodically. Degradation is reported but not fatal.

**Guidance for implementers:**
- Put anything that can be checked without external state in `validate()` — type conformance, method signatures, self-contained round-trips.
- Put anything that depends on external state in `health_check()` — disk usage, network connectivity, cache hit rates, sync lag.
- `validate()` is called once at wiring time. `health_check()` is called on a configurable interval and publishes results to the EventBus.

**Action:** Add this distinction to the seed's SKILL.md or speaks_protocol.py docstring.

---

## 2. Stability Tier Governance

**Source:** Conversation, partially in seed.

The registry.json defines `stable`, `evolving`, and `experimental` tiers. `SpeaksProtocol` has a `_stability` class attribute. But the governance policy — who can change a tier, what counts as a breaking change, how consumers declare their tolerance — is not documented.

**Proposed policy:**
- **Stable:** Interface frozen. Breaking changes require major version bump + migration guide. Only the registry maintainer can promote a category to stable, and only after it has been `evolving` for at least one full project lifecycle.
- **Evolving:** New methods may be added. Existing methods will not be removed or have their signatures changed without a migration path. Consumers should pin to a minor version.
- **Experimental:** Interface may change or be removed. No migration guarantees. Consumers accept the risk.

**Action:** Add this policy to the seed's SKILL.md or SEED_MANIFEST.md.

---

## 3. Friction Audit — Unresolved Items

**Source:** Conversation friction audit. Items 1–3 (SpeaksProtocol, companion skill, Dragonglass spec) are resolved. Items 4–8 are not yet captured:

### 4. Runtime Health Checks (Post-MVP)

Spec the `health_check()` pattern now so the interface is consistent when needed. Not in PoC tier. Add to Dragonglass spec as a deferred item with the validate/health_check distinction documented.

### 5. Universal Library Versioning Policy

Define before the library has more than one consumer. Semver with contract stability tiers. The seed's SEED_MANIFEST partially covers this but the policy isn't formalized as a library-wide governance document.

### 6. Layer Count Configurability

Layers 0–5 are the default. Projects can override. The Dragonglass spec acknowledges this as an open question. Formalize in the universal library design: the layer system is configurable, not hardcoded.

### 7. Blueprint Format — `.canvas` vs Superset

Resolved in doc 07: blueprint is a superset, `.canvas` export is lossy but available. This item is captured.

### 8. Lightweight Export Conventions

Only Mermaid is spec'd (doc 06). Additional exporters (DOT, ASCII, adjacency list) should share the same naming conventions. Add a note to doc 06: "Future exporters must implement the same `Serializer` interface and use the same node IDs, edge labels, and layer grouping conventions as the Mermaid serializer."

---

## 4. Companion Skill — Missing Operational Detail

**Source:** Conversation, partially in seed.

The seed captures the static content (registry, SpeaksProtocol, validation). The *operational* behavior of the companion skill during taskdagger design phase is not documented:

- When taskdagger detects a capability need, how does it query the registry? (Search descriptions? Filter by layer? Ask the human?)
- When no existing category fits, how is a new category proposed and added?
- When merging registries, what's the human's role in conflict resolution?

**Action:** Add a "Design Phase Integration" section to the seed's SKILL.md describing the consultation protocol.

---

> **Precedence:** This file is newer than the design docs it references. Where claims conflict, prefer the resolution stated here.
