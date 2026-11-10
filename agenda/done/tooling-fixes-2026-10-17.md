# multiedit broken pipe; packager crash on a binary file

**Done:** 2026-10-17
**Source:** Found this session and fixed under `CLAUDE.md` rule 2: plain
defects, unambiguous fixes, cheap to reverse.

## multiedit: traceback when output is piped into `head`

`./multiedit grep ... | head` ended with `BrokenPipeError: [Errno 32] Broken
pipe` on stderr once the reader closed the pipe. The first fix, earlier the same day, exited quietly, as the Python `signal`
docs suggest for SIGPIPE. That was the wrong direction. Type 0 pointed out that
multiedit output is meant to be read whole, so piping it into `head` is misuse,
and the traceback was the only thing saying so: the quiet exit turned a loud
failure into a silent one.

Now it fails loudly and usefully: a one-line message on stderr naming the
misuse and the fix, exit status 141, no traceback. With `2>&1 | head` the
message goes down the same closed pipe and is lost, which is why `CLAUDE.md`
also states the rule under multiedit's common failure modes. The general lesson
went into Design posture: before silencing a crash, check whether it was the
only sign of misuse.

Verified by `test_truncating_the_output_fails_loudly` in
`tests/test_multiedit.py`: a 50,000-line grep piped into `head -n 1` exits 141
with that message and no traceback.

## packager: a binary file under `skill/` crashed validation

Found by reading the code. The base64 check in `validate()` read every file as
UTF-8 without catching `UnicodeDecodeError`, so a binary under `skill/` would
crash the packager with a traceback, although `CLAUDE.md` documents that a
binary only skips the aimpack outputs. That check now skips non-text files, and
`non_text_files()` still reports them. Regression test:
`test_validate_tolerates_a_binary_file` in `tests/test_package_skill.py`.
