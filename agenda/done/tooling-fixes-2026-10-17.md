# multiedit broken pipe; packager crash on a binary file

**Done:** 2026-10-17
**Source:** Found this session and fixed under `CLAUDE.md` rule 2: plain
defects, unambiguous fixes, cheap to reverse.

## multiedit: traceback when output is piped into `head`

`./multiedit grep ... | head` ended with `BrokenPipeError: [Errno 32] Broken
pipe` on stderr once the reader closed the pipe. The entry point now flushes
stdout inside a `try`, and on `BrokenPipeError` points stdout at devnull and
exits 1, which is the handling the Python `signal` docs give for SIGPIPE.

Verified: a 50,000-line grep piped into `head -n 1` ended with that error
before the change and wrote 0 bytes to stderr after it. Regression test:
`test_grep_piped_into_head_exits_without_a_traceback` in
`tests/test_multiedit.py`.

## packager: a binary file under `skill/` crashed validation

Found by reading the code. The base64 check in `validate()` read every file as
UTF-8 without catching `UnicodeDecodeError`, so a binary under `skill/` would
crash the packager with a traceback, although `CLAUDE.md` documents that a
binary only skips the aimpack outputs. That check now skips non-text files, and
`non_text_files()` still reports them. Regression test:
`test_validate_tolerates_a_binary_file` in `tests/test_package_skill.py`.
