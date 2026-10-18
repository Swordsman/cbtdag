---
name: skill-packaging
description: "Assemble the taskdagger skill in this repo into its distributable bundles — a .skill zip, plus a .aimpack MIME container and its .aimpack.txt hardlink when aimpack is available. Use whenever the packaged skill needs rebuilding: after editing anything under skill/ or taskdagger-cli.py, when asked to package/build/ship/release the skill, when asked for a .skill or .aimpack file, or before handing the skill to anyone. Also use to validate skill/ without producing output."
---

# Packaging the taskdagger skill

## What ships

`skill/` is the source of truth — a complete, ready-to-install skill directory. It is the *only* input to a bundle. Everything else in this repo is working material and never ships:

| Stays out | Why |
|---|---|
| `design/` | Dragonglass design notes, working material |
| `references/seed__evolution-by-contract/` | EBC seed, separate artifact |
| `*_spec.md`, `taskdagger_orchestrator_v1_0.md`, root `README.md` | Long-form sources; `skill/references/*.md` are the condensed shipping versions |
| `taskdagger_scheduler.py`, `build_*.sh`, `tests/` | Repo tooling |
| `*.mimepack.md`, `usage.jsonl`, `expert-session.jsonl`, transcript dumps | Cruft |
| Operator documentation | Lives on the `gh-pages` branch, published at https://swordsman.github.io/taskdagger/ — it names the wash termination criterion, which agents must not read mid-sweep |

Root `taskdagger-cli.py` is the one exception, and it enters through `skill/references/taskdagger-cli.py`, which is a symlink to it. One copy under version control, no drift; the packager resolves the symlink so bundles carry a real file.

## Build

```
python3 scripts/package_skill.py
```

Writes to `dist/`. **Commit `dist/taskdagger.skill`** with whatever `skill/` change produced it — it is the installable deliverable, there is no release pipeline, and a version tag has to find it in the tree. The aimpack outputs are gitignored and regenerated on demand.

- `taskdagger.skill` — zip with a single top-level `taskdagger/` folder, extension renamed. Deterministic: sorted entries, pinned timestamps, normalized modes, so an unchanged tree rebuilds byte-identical.
- `taskdagger.aimpack` — MIME container, sha256 checksums. Produced only when aimpack is found; the script looks for `$AIMPACK`, then `aimpack` on PATH, then `~/.claude/skills/aimpack/scripts/aimpack.py`. Missing aimpack is not an error — it prints a skip line and the `.skill` still builds.
- `taskdagger.aimpack.txt` — hardlink to `taskdagger.aimpack`, for tools that refuse an unrecognized extension. Falls back to a copy across filesystems and says which it did.

**aimpack is text-only.** If `skill/` ever gains a non-UTF-8 file, the aimpack outputs are skipped and the reason is printed; the `.skill` zip still builds and is still correct. Do not work around this by packing anyway — handed a binary, aimpack prints its normal success line and exits 0, and the file does not survive the roundtrip. A skipped `.aimpack` is the honest outcome.

Useful flags: `--check` validates and exits without writing; `--no-aimpack` builds the zip only; `--source` / `--out` relocate input and output.

## What validation catches

The script refuses to build on any of these, rather than shipping a broken bundle:

- `SKILL.md` missing, or its frontmatter absent, unterminated, or missing `name` / `description`
- frontmatter `name` not `taskdagger` (it is also the bundle basename and the zip's root folder)
- `description` over 1024 characters
- a reference file cited in `SKILL.md` that is not in the bundle — catches the common failure where a doc is renamed or added to the routing table but never created
- a dangling symlink under `skill/`
- a base64-wrapped doc that fails to decode, or decodes without its end marker — a truncated payload is still *valid* base64 and passes every other check, so the marker (`SENTINEL` in the script) is the only thing that distinguishes a whole document from half of one
- a shipped `.py` that does not parse — this specifically catches a clone made with `core.symlinks=false` (the Windows default), where `skill/references/taskdagger-cli.py` arrives as a 19-byte text file containing `../../taskdagger-cli.py`. It is a real file, not a dangling symlink, so nothing else notices; without this check the build would succeed and ship a bundle with no CLI in it
- a reserved term anywhere in the bundle, as a word in the text or part of a file name. `RESERVED_TERMS` in the script lists each one with the reason it is taken: a term the operator already uses for something else

## After building

Sanity-check before handing the bundle anywhere:

```
unzip -l dist/taskdagger.skill             # every path under a single taskdagger/ root,
                                       # count matching the script's file tally
stat -c '%h %n' dist/taskdagger.aimpack*   # link count 2 on both
```

Report the file sizes and where the outputs landed. If the skill's content changed, say what moved — the bundle is opaque once shipped.

## Changing what ships

Add or remove skill content by editing `skill/`, not the packager. The packager only needs touching for policy changes: the exclusion sets (`EXCLUDE_NAMES`, `EXCLUDE_SUFFIXES`), the output formats, or the validation rules. Adding a new reference doc means creating it under `skill/references/` and wiring it into the routing table in `skill/SKILL.md`; `--check` will confirm the two agree.
