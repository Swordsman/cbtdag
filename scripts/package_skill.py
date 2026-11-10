#!/usr/bin/env python3
"""
Package the taskdagger skill into distributable bundles.

Source of truth is `skill/` — a complete, ready-to-ship skill directory.
Nothing outside `skill/` is packaged, so the long-form specs, the design/
notes, the Dragonglass seed and the rest of the repo's working material
never reach the deliverable.

Outputs (in dist/):
    taskdagger.skill        zip archive, extension renamed
    taskdagger.aimpack      MIME container (only if aimpack is available)
    taskdagger.aimpack.txt  hardlink to taskdagger.aimpack, for tools that
                        refuse to open an unknown extension

The zip is deterministic: entries sorted, timestamps pinned, permissions
normalized. Rebuilding an unchanged tree produces a byte-identical file,
so `git diff` on a checked-in bundle means something.

Usage:
    python3 scripts/package_skill.py
    python3 scripts/package_skill.py --check      # validate only, no output
    python3 scripts/package_skill.py --out /tmp/x
"""

from __future__ import annotations

import argparse
import ast
import base64
import os
import re
import shutil
import subprocess
import sys
import zipfile
from itertools import groupby
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Skill name — also the bundle basename and the root folder inside the zip.
SKILL_NAME = "taskdagger"

# Files/dirs that must never enter a bundle even if they show up in skill/.
EXCLUDE_NAMES = {
    ".git",
    ".gitignore",
    ".gitattributes",
    ".DS_Store",
    "__pycache__",
    ".pytest_cache",
    ".ipynb_checkpoints",
    "dist",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".swp", ".orig", ".rej"}

# Anthropic's cap on the description field in SKILL.md frontmatter.
MAX_DESCRIPTION = 1024

# Fixed zip timestamp (the zip epoch) — keeps output reproducible.
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)

# End marker every base64-wrapped doc must carry, so truncation is detectable.
SENTINEL = "<!-- end of operator notes -->"

# Terms that may not appear anywhere in the bundle, as a word in the text or a
# part of a file name. Each one is already in use by the operator for something
# else, so a skill that borrows it makes every use of the term ambiguous. The
# reason travels with the entry, so nobody removes one without knowing what it
# guards. Matching is by whole token and ignores case: "chl" catches `CHL` and
# `design_suite_chl.md`, not "archly".
RESERVED_TERMS = {
    "chl": "the operator's name for the Curry-Howard-Lambek correspondence, "
           "retired as a taskdagger name on 2026-10-17",
}


class PackagingError(Exception):
    pass


# ---------------------------------------------------------------- collecting


def is_excluded(rel: Path) -> bool:
    if any(part in EXCLUDE_NAMES for part in rel.parts):
        return True
    return rel.suffix in EXCLUDE_SUFFIXES


def collect(source: Path) -> list[Path]:
    """Return packageable paths relative to `source`, sorted.

    Symlinks are followed and packaged as regular files — skill/references/
    taskdagger-cli.py points at the repo-root CLI so there is exactly one copy
    under version control, but consumers of the bundle need a real file.
    """
    files: list[Path] = []
    for path in source.rglob("*"):
        rel = path.relative_to(source)
        if is_excluded(rel):
            continue
        resolved = path.resolve()
        if resolved.is_dir():
            continue
        if not resolved.exists():
            raise PackagingError(f"dangling symlink: {rel} -> {os.readlink(path)}")
        files.append(rel)
    return sorted(files)


# --------------------------------------------------------------- validating


def parse_frontmatter(text: str) -> dict[str, str]:
    """Minimal YAML frontmatter reader. Handles the flat key: value form
    used by SKILL.md, including quoted values."""
    if not text.startswith("---\n"):
        raise PackagingError("SKILL.md does not begin with a '---' frontmatter block")
    end = text.find("\n---", 3)
    if end == -1:
        raise PackagingError("SKILL.md frontmatter block is not terminated")
    fields: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key.strip()] = value
    return fields


def validate(source: Path, files: list[Path]) -> dict[str, str]:
    skill_md = source / "SKILL.md"
    if not skill_md.is_file():
        raise PackagingError(f"no SKILL.md in {source}")

    text = skill_md.read_text(encoding="utf-8")
    fields = parse_frontmatter(text)

    for required in ("name", "description"):
        if not fields.get(required):
            raise PackagingError(f"SKILL.md frontmatter is missing '{required}'")

    if fields["name"] != SKILL_NAME:
        raise PackagingError(
            f"SKILL.md declares name '{fields['name']}', expected '{SKILL_NAME}'"
        )

    if len(fields["description"]) > MAX_DESCRIPTION:
        raise PackagingError(
            f"description is {len(fields['description'])} chars, "
            f"limit is {MAX_DESCRIPTION}"
        )

    # Every doc SKILL.md tells the agent to load must actually ship. It cites
    # them two ways: as an explicit `references/x.md` path, and — inside the
    # phase/reference tables — as a bare `x.md` resolved against references/.
    present = {f.as_posix() for f in files}
    cited = set(re.findall(r"references/[\w.\-]+\.\w+", text))
    cited |= {
        f"references/{name}"
        for name in re.findall(r"`([\w.\-]+\.(?:md|py))`", text)
        if name not in present
    }
    missing = sorted(cited - present)
    if missing:
        raise PackagingError(
            "SKILL.md points at files that are not in the bundle: "
            + ", ".join(missing)
        )

    # Any base64-wrapped doc must actually decode. It is the one shipped file
    # whose contents cannot be checked by looking at it, so a truncated or
    # hand-edited payload would ship silently and the documentation inside it
    # would simply be gone.
    for rel in files:
        try:
            body = (source / rel).resolve().read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # not text, so no base64 block; non_text_files() reports it
        if "base64 -d <<'EOF'" not in body:
            continue
        try:
            payload = body.split("| less\n", 1)[1].split("\nEOF", 1)[0]
            # The payload is line-wrapped for readability; validate=True rejects
            # the newlines, so strip them before checking the alphabet.
            decoded = base64.b64decode(
                "".join(payload.split()), validate=True
            ).decode("utf-8")
        except (IndexError, ValueError, UnicodeDecodeError) as exc:
            raise PackagingError(f"{rel} has a base64 block that does not decode ({exc})")
        # A truncated payload is still *valid* base64 and still decodes, so
        # length heuristics do not catch it. The document carries an explicit
        # end marker; its absence means the payload was cut.
        if SENTINEL not in decoded:
            raise PackagingError(
                f"{rel} decodes but is missing its end marker ({SENTINEL!r}) — "
                f"the payload is truncated"
            )

    # Every shipped .py must parse. This is not style policing — a clone made
    # without symlink support (git core.symlinks=false, the Windows default)
    # materializes skill/references/taskdagger-cli.py as a regular file holding
    # the link text "../../taskdagger-cli.py". It is a real file, not a dangling
    # symlink, so the collect() check waves it through; parsing does not.
    for rel in files:
        if rel.suffix != ".py":
            continue
        try:
            ast.parse((source / rel).resolve().read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError) as exc:
            raise PackagingError(
                f"{rel} is not valid Python ({exc}). If this checkout has "
                f"symlinks disabled, the file is link text, not the CLI — "
                f"re-clone with symlink support."
            ) from exc

    # A reserved term anywhere in the bundle refuses the build. The fix is a
    # rename; RESERVED_TERMS says why each term is taken.
    hits = reserved_term_hits(source, files)
    if hits:
        terms = sorted({term.lower() for _, term in hits})
        raise PackagingError(
            "reserved term in the bundle. "
            + " ".join(f"{t!r} is {RESERVED_TERMS[t]}." for t in terms)
            + " Rename every use:\n  "
            + "\n  ".join(f"{where}: {term}" for where, term in hits)
        )

    return fields


def _tokens(text: str):
    """Maximal runs of letters and digits; anything else separates them."""
    for is_word, run in groupby(text, str.isalnum):
        if is_word:
            yield "".join(run)


def reserved_term_hits(source: Path, files: list[Path]) -> list[tuple[str, str]]:
    """(where, term) for every reserved term in the bundle's paths and text."""
    hits: list[tuple[str, str]] = []
    for rel in files:
        name = rel.as_posix()
        hits += [(name, t) for t in _tokens(name) if t.lower() in RESERVED_TERMS]
        try:
            text = (source / rel).resolve().read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            hits += [(f"{name}:{lineno}", t) for t in _tokens(line)
                     if t.lower() in RESERVED_TERMS]
    return hits


def non_text_files(source: Path, files: list[Path]) -> list[Path]:
    """Files that are not valid UTF-8 text.

    aimpack containers are UTF-8 MIME; the tool is text-only by design. Handed
    a binary it still prints a success line and exits 0, but the file does not
    survive the roundtrip. The zip has no such limitation, so a binary asset
    is grounds for skipping the aimpack outputs, not for failing the build.
    """
    binaries = []
    for rel in files:
        try:
            (source / rel).resolve().read_text(encoding="utf-8")
        except UnicodeDecodeError:
            binaries.append(rel)
    return binaries


# ----------------------------------------------------------------- building


def display(path: Path) -> str:
    """Path relative to the repo when it lives there, absolute otherwise."""
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def build_zip(source: Path, files: list[Path], out: Path) -> Path:
    """Write a deterministic zip whose single top-level entry is SKILL_NAME/."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()

    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            src = (source / rel).resolve()
            info = zipfile.ZipInfo(f"{SKILL_NAME}/{rel.as_posix()}", date_time=ZIP_EPOCH)
            executable = src.suffix == ".py" or os.access(src, os.X_OK)
            info.external_attr = (0o755 if executable else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, src.read_bytes())

    tmp.replace(out)
    return out


def find_aimpack() -> list[str] | None:
    """Locate an aimpack entrypoint, or None if unavailable."""
    override = os.environ.get("AIMPACK")
    if override:
        parts = override.split()
        exe = shutil.which(parts[0]) or (parts[0] if Path(parts[0]).exists() else None)
        return ([exe] + parts[1:]) if exe else None

    exe = shutil.which("aimpack")
    if exe:
        return [exe]

    candidates = [
        Path.home() / ".claude/skills/aimpack/scripts/aimpack.py",
        REPO_ROOT / ".claude/skills/aimpack/scripts/aimpack.py",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return [sys.executable, str(candidate)]
    return None


def build_aimpack(staging: Path, out: Path, aimpack: list[str]) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    subprocess.run(
        aimpack + ["pack", str(staging), "-o", str(out), "--checksum", "sha256"],
        check=True,
        cwd=REPO_ROOT,
    )
    return out


def hardlink(target: Path, link: Path) -> tuple[Path, bool]:
    """Hardlink `link` -> `target`. Returns (path, was_hardlink)."""
    if link.exists() or link.is_symlink():
        link.unlink()
    try:
        os.link(target, link)
        return link, True
    except OSError:
        shutil.copy2(target, link)
        return link, False


def stage(source: Path, files: list[Path], staging_root: Path) -> Path:
    """Materialize the bundle tree at <staging_root>/<SKILL_NAME>/ with
    symlinks resolved, so aimpack sees real files."""
    staging = staging_root / SKILL_NAME
    if staging.exists():
        shutil.rmtree(staging)
    for rel in files:
        dest = staging / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile((source / rel).resolve(), dest)
    return staging


# --------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument(
        "--source",
        type=Path,
        default=REPO_ROOT / "skill",
        help="skill source directory (default: skill/)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "dist",
        help="output directory (default: dist/)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate the skill source and exit without writing bundles",
    )
    parser.add_argument(
        "--no-aimpack",
        action="store_true",
        help="skip the .aimpack/.aimpack.txt outputs even if aimpack is available",
    )
    args = parser.parse_args()

    source = args.source.resolve()
    if not source.is_dir():
        print(f"error: skill source not found: {source}", file=sys.stderr)
        return 1

    try:
        files = collect(source)
        fields = validate(source, files)
    except PackagingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    total = sum((source / f).resolve().stat().st_size for f in files)
    print(f"{SKILL_NAME}: {len(files)} files, {total / 1024:.0f} KiB from {source}")
    print(f"  description: {len(fields['description'])}/{MAX_DESCRIPTION} chars")

    binaries = non_text_files(source, files)
    if binaries:
        print(
            "  note: not valid UTF-8 text, so the .aimpack will be skipped "
            "(aimpack is text-only and corrupts these silently): "
            + ", ".join(b.as_posix() for b in binaries)
        )

    if args.check:
        print("check passed")
        return 0

    out_dir = args.out.resolve()
    staging_root = out_dir / ".staging"
    staging_root.mkdir(parents=True, exist_ok=True)

    try:
        staging = stage(source, files, staging_root)

        skill_bundle = build_zip(source, files, out_dir / f"{SKILL_NAME}.skill")
        print(f"  wrote {display(skill_bundle)} "
              f"({skill_bundle.stat().st_size / 1024:.0f} KiB)")

        if binaries:
            print("  aimpack: skipped, bundle contains non-text files")
        elif args.no_aimpack:
            print("  aimpack: skipped (--no-aimpack)")
        else:
            aimpack = find_aimpack()
            if aimpack is None:
                print("  aimpack: not available, skipping .aimpack/.aimpack.txt")
            else:
                pack = build_aimpack(staging, out_dir / f"{SKILL_NAME}.aimpack", aimpack)
                print(f"  wrote {display(pack)} "
                      f"({pack.stat().st_size / 1024:.0f} KiB)")
                link, linked = hardlink(pack, out_dir / f"{SKILL_NAME}.aimpack.txt")
                kind = "hardlink" if linked else "copy (hardlink unavailable)"
                print(f"  wrote {display(link)} ({kind})")
    except (PackagingError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(staging_root, ignore_errors=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
