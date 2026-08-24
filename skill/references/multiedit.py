#!/usr/bin/env python3
"""Batch read and batch write across many files, in one call each.

The read emits block-addressed text: every file is cut into fixed-size blocks
carrying an `idx:subidx` label. The write addresses a block and locates its span
by string markers inside it.

Why blocks rather than line numbers or whole-file string matches:

- A string match scoped to one block does not have to be unique in the whole
  file. Quoting a neighbourhood purely to disambiguate is the failure mode of
  every whole-file replace, and the block removes it.
- `idx:subidx` survives intra-batch drift. Insert into block 3 and every line
  number below it moves, but block 7 still holds what block 7 held.
- Marker pairs replace a span without transcribing it. Replacing forty lines
  otherwise means reproducing all forty exactly.

The read's own markers sit at column 0, so the sentinel that delimits them only
has to begin no line — it may occur mid-line freely. See
`shortest_absent_line_prefix`; the stricter substring form is
`shortest_absent_token`.

Nothing is written until every edit in the batch has resolved. A batch that
cannot locate one marker writes none of them, so a failure leaves the tree
untouched rather than half-changed.

Read side is a text protocol because an agent consumes it. Write side is an API
because the caller is already writing code:

    from multiedit import MultiEdit
    m = MultiEdit(granularity=10)
    print(m.read("a.md", "b.md"))          # inspect
    m.edit(0, 3, start="def foo", end="return None", text="...")
    m.apply()                              # atomic

CLI, for the read half only:

    python3 multiedit.py read --granularity 10 FILE [FILE...]
"""

from __future__ import annotations

import argparse
import os
import random
import string
import sys
import tempfile
from dataclasses import dataclass, field

DEFAULT_GRANULARITY = 10

# Printable ASCII minus whitespace. Whitespace is excluded because a sentinel
# has to survive being read back on a line of its own.
SENTINEL_CHARSET = string.ascii_letters + string.digits + string.punctuation

# Past this length the repeat-sentinel has stopped being cheap and the input is
# either adversarial or pathological; fall back to a random token.
SENTINEL_LENGTH_CEILING = 8


def longest_run(text: str, char: str) -> int:
    """Length of the longest consecutive run of `char` in `text`."""
    best = run = 0
    for c in text:
        if c == char:
            run += 1
            if run > best:
                best = run
        else:
            run = 0
    return best


def shortest_absent_token(text: str, charset: str = SENTINEL_CHARSET) -> str:
    """Shortest string over `charset` that does not occur in `text`.

    Type 0's algorithm, in its one-pass form. The original iterates: take the
    least frequent character, test it doubled, and on a hit move to the next
    least frequent. That converges, but it can test many candidates.

    The observation that collapses it: for a character whose longest run in the
    file is `r`, the string `char * (r + 1)` is absent by construction. So
    computing the longest run per character gives every candidate's length
    directly, and the minimum over those is the shortest repeat-token available
    — no search, one pass over the text per character.

    An absent single character still wins outright when one exists, which is the
    common case for any file that is not using the whole printable range.
    """
    present = set(text)
    for c in charset:
        if c not in present:
            return c

    best = None
    for c in charset:
        candidate_len = longest_run(text, c) + 1
        if best is None or candidate_len < len(best):
            best = c * candidate_len

    # Paranoia guard, per Type 0: a file that is a dense permutation listing can
    # force every repeat-token long. It cannot anticipate a random one, and
    # verifying absence is a single substring test.
    if best is None or len(best) > SENTINEL_LENGTH_CEILING:
        return _random_token(lambda tok: tok not in text, charset)
    return best


def shortest_absent_line_prefix(text: str, charset: str = SENTINEL_CHARSET) -> str:
    """Shortest string over `charset` that begins no line of `text`.

    Type 0's refinement, and the one the read format actually needs. Every
    marker sits at column 0 of its own line, so a sentinel only has to be
    unique *as a line prefix* — a `G` in the middle of a sentence can never be
    mistaken for a marker.

    That shrinks the search space enormously. Line starts in real files cluster
    on letters, `#`, `-`, `|`, `>`, backticks, digits and whitespace, which
    leaves most of the punctuation range free for a single character.

    It is also cheaper. The substring form has to look at every character in the
    file; this one looks only at each line's leading run, which on prose with
    long paragraph lines is a small fraction of the text.

    **The invariant this establishes is narrower, and callers depend on it.**
    The token returned begins no line. It may occur freely mid-line. Anything
    that matches the sentinel as a substring rather than a line prefix must use
    `shortest_absent_token` instead.
    """
    lines = text.split("\n")

    # First pass is deliberately just `line[0]`. Measuring an earlier version
    # that computed leading runs here showed it 14x SLOWER than the substring
    # form on few-but-very-long lines: the substring form short-circuits on a
    # C-level set(), while a per-character Python loop over a 200k-char leading
    # run does not. The run lengths are only needed in the rare case below, so
    # they are not paid for in the common one.
    starts = {line[0] for line in lines if line}

    for c in charset:
        if c not in starts:
            return c

    # Every candidate character begins some line. Now the runs matter — and
    # `lstrip` does the scan in C rather than in a Python loop.
    runs: dict[str, int] = {}
    for line in lines:
        if not line:
            continue
        c = line[0]
        n = len(line) - len(line.lstrip(c))
        if n > runs.get(c, 0):
            runs[c] = n

    best = None
    for c in charset:
        candidate_len = runs.get(c, 0) + 1
        if best is None or candidate_len < len(best):
            best = c * candidate_len

    if best is None or len(best) > SENTINEL_LENGTH_CEILING:
        return _random_token(
            lambda tok: begins_no_line(text, tok), charset
        )
    return best


def begins_no_line(text: str, token: str) -> bool:
    """True when no line of `text` starts with `token`."""
    return not any(line.startswith(token) for line in text.split("\n"))


def _random_token(is_acceptable, charset: str) -> str:
    """Paranoia guard, per Type 0.

    A file crafted as a dense permutation listing can force every deterministic
    candidate long. It cannot anticipate a random one, and checking a candidate
    is a single pass.
    """
    rng = random.SystemRandom()
    while True:
        token = "".join(rng.choice(charset) for _ in range(SENTINEL_LENGTH_CEILING))
        if is_acceptable(token):
            return token


@dataclass
class _Block:
    idx: int
    subidx: int
    path: str
    start_line: int          # 1-based, inclusive
    end_line: int            # 1-based, inclusive
    char_start: int          # offset into the file text
    char_end: int            # exclusive


@dataclass
class _PendingEdit:
    path: str
    char_start: int
    char_end: int
    text: str
    label: str               # for error messages


class MultiEditError(Exception):
    pass


@dataclass
class MultiEdit:
    granularity: int = DEFAULT_GRANULARITY
    files: dict[str, str] = field(default_factory=dict)          # path -> text
    order: list[str] = field(default_factory=list)               # path, by idx
    blocks: dict[tuple[int, int], _Block] = field(default_factory=dict)
    pending: list[_PendingEdit] = field(default_factory=list)
    sentinel: str = "--"

    # ---------------------------------------------------------------- read

    def read(self, *paths: str) -> str:
        if self.granularity < 1:
            raise MultiEditError("granularity must be >= 1")
        self.files.clear()
        self.order.clear()
        self.blocks.clear()

        for p in paths:
            with open(p, "r", encoding="utf-8") as fh:
                self.files[p] = fh.read()
            self.order.append(p)

        corpus = "\n".join(self.files.values())
        self.sentinel = shortest_absent_line_prefix(corpus)

        s = self.sentinel
        out = [f"{s}|multiread|sentinel-is-the-token-on-this-line|files:{len(paths)}|{s}"]

        for idx, path in enumerate(self.order):
            text = self.files[path]
            lines = text.splitlines(keepends=True)
            directory, filename = os.path.split(path)
            out.append("")
            out.append(
                f"{s}|multiread|idx:{idx} of {len(self.order)}|path:{directory or '.'}"
                f"|file:{filename}|start:1|count:{len(lines)}|end:{len(lines)}|{s}"
            )

            offset = 0
            for subidx, first in enumerate(range(0, len(lines), self.granularity)):
                chunk = lines[first:first + self.granularity]
                char_start = offset
                offset += sum(len(l) for l in chunk)
                self.blocks[(idx, subidx)] = _Block(
                    idx=idx, subidx=subidx, path=path,
                    start_line=first + 1, end_line=first + len(chunk),
                    char_start=char_start, char_end=offset,
                )
                out.append(
                    f"{s}|idx:{idx}|subidx:{subidx}"
                    f"|lines:{first + 1}-->{first + len(chunk)}|{s}"
                )
                out.append("".join(chunk).rstrip("\n"))

        out.append("")
        out.append(f"{s}|multiread|done|{s}")
        return "\n".join(out)

    # --------------------------------------------------------------- write

    def edit(self, idx: int, subidx: int, start: str, end: str | None = None,
             text: str = "", mode: str = "consume",
             end_subidx: int | None = None) -> None:
        """Stage one replacement. Nothing touches disk until apply().

        `start` locates the beginning, inside block (idx, subidx). `end`, when
        given, locates the finish — searched forward from `start`, so it may sit
        in a later block; pass `end_subidx` to require a specific one.

        mode="consume"  — the replacement takes the markers' place.
        mode="preserve" — the markers stay; only what lies between them changes.
        """
        if mode not in ("consume", "preserve"):
            raise MultiEditError(f"mode must be 'consume' or 'preserve', got {mode!r}")
        block = self.blocks.get((idx, subidx))
        if block is None:
            raise MultiEditError(
                f"no block idx:{idx} subidx:{subidx} — read() it first"
            )

        body = self.files[block.path]
        window = body[block.char_start:block.char_end]
        label = f"idx:{idx} subidx:{subidx}"

        hits = window.count(start)
        if hits == 0:
            raise MultiEditError(f"{label}: start marker {start!r} not in block")
        if hits > 1:
            # Erroring rather than taking the first match is deliberate: a silent
            # first-match is how a batch edits the wrong place and reports success.
            raise MultiEditError(
                f"{label}: start marker {start!r} occurs {hits} times in block; "
                f"lengthen it until it is unique"
            )
        s_at = block.char_start + window.index(start)

        if end is None:
            e_from, e_to = s_at, s_at + len(start)
        else:
            if end_subidx is None:
                search_from, search_to = s_at + len(start), len(body)
                scope = "after the start marker"
            else:
                eb = self.blocks.get((idx, end_subidx))
                if eb is None:
                    raise MultiEditError(
                        f"{label}: no end block idx:{idx} subidx:{end_subidx}"
                    )
                search_from, search_to = max(eb.char_start, s_at + len(start)), eb.char_end
                scope = f"in block subidx:{end_subidx}"
            region = body[search_from:search_to]
            hits = region.count(end)
            if hits == 0:
                raise MultiEditError(f"{label}: end marker {end!r} not found {scope}")
            if hits > 1:
                raise MultiEditError(
                    f"{label}: end marker {end!r} occurs {hits} times {scope}; "
                    f"lengthen it until it is unique"
                )
            e_at = search_from + region.index(end)
            e_from, e_to = s_at, e_at + len(end)

        if mode == "consume":
            lo, hi = e_from, e_to
        else:
            lo, hi = s_at + len(start), (e_to - len(end) if end is not None else s_at + len(start))

        self.pending.append(_PendingEdit(block.path, lo, hi, text, label))

    def apply(self) -> dict[str, int]:
        """Write every staged edit. Overlaps are refused before anything writes."""
        by_path: dict[str, list[_PendingEdit]] = {}
        for e in self.pending:
            by_path.setdefault(e.path, []).append(e)

        for path, edits in by_path.items():
            edits.sort(key=lambda e: e.char_start)
            for a, b in zip(edits, edits[1:]):
                if a.char_end > b.char_start:
                    raise MultiEditError(
                        f"{path}: {a.label} and {b.label} overlap; nothing written"
                    )

        results = {}
        for path, edits in by_path.items():
            body = self.files[path]
            for e in sorted(edits, key=lambda e: e.char_start, reverse=True):
                body = body[:e.char_start] + e.text + body[e.char_end:]
            _atomic_write(path, body)
            self.files[path] = body
            results[path] = len(edits)

        self.pending.clear()
        return results


def _atomic_write(path: str, body: str) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".multiedit")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("read", help="emit block-addressed text for many files")
    r.add_argument("paths", nargs="+")
    r.add_argument("--granularity", type=int, default=DEFAULT_GRANULARITY)
    args = ap.parse_args(argv)

    if args.command == "read":
        m = MultiEdit(granularity=args.granularity)
        try:
            print(m.read(*args.paths))
        except (OSError, MultiEditError) as exc:
            print(f"multiedit: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
