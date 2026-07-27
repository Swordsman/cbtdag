# Context-Window Wash — Pass 2 Yield

**Pass:** 2
**Date:** 2026-07-26

---

## Doc 03 Missing Cross-Reference to SpeaksProtocol

Doc 03 (`03-transport-congruity-and-hypergranular-composition.md`) describes categories, layers, and the universal library but doesn't reference the mechanism by which categories are defined in code. It should cross-reference doc 04 (negative attestation) and the seed (`references/seed__evolution-by-contract/speaks_protocol.py`) as the canonical implementation.

Suggested addition to doc 03, after the "Inheritance" section or in a new "Implementation" section near the end:

> Categories are defined as Python classes inheriting from `SpeaksProtocol(ABC)` — see `design/04-negative-attestation.md` for the pattern and `references/seed__evolution-by-contract/speaks_protocol.py` for the implementation. Every category in the universal library is a `SpeaksProtocol` subclass.

## Doc 07 Missing Seed Pointer

Doc 07 (`07-dragonglass-interface-inventory.md`) lists "Universal Library Modules Used" with category ↔ implementation mappings but doesn't point to the seed as the authoritative source for those module interfaces. A fresh agent reading 07 would need to independently discover `references/seed__evolution-by-contract/registry.json`.

Suggested addition to the "Universal Library Modules Used" section header:

> These categories and their interfaces are defined in the Evolution by Contract registry at `references/seed__evolution-by-contract/registry.json`. All implementations inherit from `SpeaksProtocol` (`references/seed__evolution-by-contract/speaks_protocol.py`).

## Companion Skill Query Protocol Underspecified

The seed's SKILL.md describes *when* the companion skill activates but not *how* it performs lookups. The "Core Operations → Lookup" section says "Find a category by name or by capability need" but doesn't specify the search mechanism.

Suggested addition to the seed's SKILL.md, under "Core Operations → 1. Lookup":

> **Query protocol:**
> 1. Search `registry.json` category `description` fields for keywords matching the capability need. FTS5 or simple substring match.
> 2. Filter by `layer` if the context implies a layer constraint (e.g., "we need storage" → filter to Layer 1).
> 3. Present matching categories with their stability tier and one-line summary.
> 4. If exactly one match, proceed to implementation selection. If multiple, ask the human to disambiguate. If zero, propose adding a new category (Operation 4).
> 5. Log the consultation: which need was queried, which category was selected, timestamp.

## Batch Wiring Validator

`speaks_protocol.py` defines `wiring_validator(component, expected_type)` for single-component validation. Dragonglass will wire dozens of components at startup. A batch variant would be useful:

```python
def batch_wiring_validator(components: dict[str, tuple[Any, type[SpeaksProtocol]]]) -> None:
    """Validate all components. Collects all errors, raises WiringError once with full report."""
    errors = []
    for name, (component, expected_type) in components.items():
        try:
            wiring_validator(component, expected_type)
        except WiringError as e:
            errors.append(f"{name}: {e}")
    if errors:
        raise WiringError(
            f"{len(errors)} component(s) failed wiring validation:\n" + "\n".join(errors)
        )
```

Minor addition to `speaks_protocol.py`. Not blocking.

---

## Disposition

All four items are documentation or minor implementation gaps. None block DAG assembly. The companion skill query protocol is the most impactful — without it, two sessions consulting the registry could produce different selection behavior.

Recommendation: patch these into the relevant files before or during the next session's DAG assembly phase. None requires architectural reconsideration.
