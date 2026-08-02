# cbtdag

Contract-Based Task DAG. The deliverable of this repo is an **AI agent skill** — a bundle a user installs, not a library they import.

## Layout

| Path | Role |
|---|---|
| `skill/` | **The deliverable.** Complete, ready-to-install skill directory. Source of truth for everything that ships. |
| `cbtdag-cli.py` | The CLI. Canonical copy; `skill/references/cbtdag-cli.py` symlinks to it. |
| `scripts/package_skill.py` | Packager. Turns `skill/` into `dist/` bundles. |
| `dist/` | Build output. Gitignored, regenerable. |
| `*_spec.md`, `cbtdag_orchestrator_v1_0.md`, root `README.md` | Long-form source material. `skill/references/*.md` are the condensed shipping versions — these are where they came from, not what ships. |
| `design/`, `references/seed__evolution-by-contract/` | Dragonglass design notes and the EBC seed. Working material. **Never packaged.** |
| `cbtdag_scheduler.py`, `tests/`, `build_*.sh` | Repo tooling. Never packaged. |

## Packaging

**Run the `skill-packaging` skill whenever the packaged skill needs rebuilding** — after any edit under `skill/` or to `cbtdag-cli.py`, and any time someone asks to package, build, ship, or release the skill, or asks for a `.skill` or `.aimpack` file. Do not hand-assemble a bundle; the skill exists so assembly is reproducible and the exclusions are enforced rather than remembered.

It produces, in `dist/`:

- `cbtdag.skill` — a zip with a single top-level `cbtdag/` folder, extension renamed from `.zip`. Deterministic, so an unchanged tree rebuilds byte-identical.
- `cbtdag.aimpack` — **if aimpack is available.** The packager looks for `$AIMPACK`, then `aimpack` on PATH, then `~/.claude/skills/aimpack/scripts/aimpack.py`. If none is found it prints a skip line and still builds the `.skill`; that is expected, not a failure.
- `cbtdag.aimpack.txt` — a **hardlink** to `cbtdag.aimpack`, so tools that reject an unfamiliar extension can still read it. Falls back to a copy only if hardlinking fails.

Direct invocation, when you want it without the skill's guidance:

```
python3 scripts/package_skill.py            # build everything available
python3 scripts/package_skill.py --check    # validate skill/ only, no output
python3 scripts/package_skill.py --no-aimpack
```

The packager refuses to build on a malformed `SKILL.md`, a `description` over 1024 chars, a reference doc cited in `SKILL.md` but absent from the bundle, or a dangling symlink. Treat those as real errors — the bundle is opaque once shipped, so validation is the only place a mistake is cheap.

## Editing the skill

Change `skill/`. Adding a reference doc means creating it under `skill/references/` **and** wiring it into the routing table in `skill/SKILL.md`; `--check` verifies the two agree. The exclusion policy lives in `scripts/package_skill.py`, not in anyone's head — change it there if what ships needs to change.

## Tests

```
python3 -m pytest tests/
```

Covers `cbtdag_scheduler.py`. The packager has no test suite; `--check` is its self-test.
