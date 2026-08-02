# Evolution by Contract — Seed Manifest

**Created:** 2026-07-26
**Revision:** 1

## Purpose

This directory is a **seed** — a bootstrap copy of the `evolution-by-contract` companion skill. It lives inside taskdagger so that the skill is always regenerable, even if the live skill is missing or corrupted.

## When to Use the Seed

- **Regeneration:** taskdagger's design phase detects the skill is not installed → reads seed → generates skill → installs it → proceeds.
- **Reset:** The live skill has diverged in ways that can't be merged cleanly → delete live skill → regenerate from seed → manually re-add project-specific categories.
- **First install:** Fresh taskdagger setup, no companion skills installed → seed becomes the initial registry.

## What the Seed Contains

| File | Role |
|---|---|
| `SKILL.md` | The skill definition: description, activation triggers, core operations, category summary |
| `registry.json` | The initial category catalog: 17 categories with abstract methods, known implementations, validation suites |
| `speaks_protocol.py` | `SpeaksProtocol` base class, `ValidationReport`, `HealthReport`, `WiringError`, `wiring_validator()`, `batch_wiring_validator()` |
| `SEED_MANIFEST.md` | This file |

## Regeneration Procedure

1. Copy the entire `seed__evolution-by-contract/` directory.
2. Install as a Hermes skill: `cp -r seed__evolution-by-contract ~/.hermes/skills/evolution-by-contract/`
3. The `SKILL.md` becomes the skill's active instructions.
4. `registry.json` becomes the active registry. It starts with 17 categories.
5. The skill is now live. Categories added through use accumulate in the live `registry.json`.

## Merge Procedure

When two instances of the registry exist (e.g., from two different projects):

1. Load both `registry.json` files.
2. For each category in remote:
   - **Not present locally → adopt.** Add to local registry.
   - **Present locally, same abstract_methods → merge implementations.** Union the known_implementations lists. If an implementation with the same name exists in both, prefer the local description (assume local context is more accurate).
   - **Present locally, different abstract_methods → conflict.** Do NOT auto-merge. Flag both versions for human resolution with a diff of the method signatures.
3. For each category in local but NOT in remote → keep. Do not delete.
4. Bump the local registry version.
5. Log the merge: which categories were added, which conflicted.

## What the Seed Does NOT Contain

- **Project-specific categories.** The seed has only the 17 universal categories. Domain categories (NoteStore, LinkIndex, etc.) are added to the live skill during project design phases.
- **Project wiring decisions.** The registry tracks available categories and implementations. It does not track which project uses which — that's the blueprint's job.
- **Historical merge logs.** The seed is a clean start. Merge history accumulates in the live skill only.

## Versioning

| Seed Version | Registry Version | Changes |
|---|---|---|
| 1.0.0 | 1.0.0 | Initial seed. 17 categories from Dragonglass design session. |
| 1.1.0 | 1.0.0 | Wash patches (design/08, design/09): query protocol + stability tier governance + validate/health_check rationale in SKILL.md, `batch_wiring_validator()` in speaks_protocol.py, stale `validation.py` references corrected. |

The seed version and registry version are independent. The seed version tracks the seed content (SKILL.md, Python files). The registry version tracks the category catalog. A seed can ship with an updated registry.

## Dependencies

- Python 3.11+ (for `abc`, `dataclasses`, structural pattern matching)
- No external packages
- The `registry.json` schema is stable — future versions will add fields, not remove or rename them

## Recovery from Divergence

If the live registry has diverged so far that merging is impractical:

1. Export the live registry to a backup: `cp registry.json registry-backup-$(date +%Y%m%d).json`
2. Regenerate from seed.
3. Manually re-add project-specific categories from the backup.
4. Document what was lost and why merge wasn't possible.
