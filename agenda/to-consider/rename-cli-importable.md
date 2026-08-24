# Rename taskdagger-cli.py to a valid Python module name

## Problem

`taskdagger-cli.py` contains a hyphen, which makes it unimportable via normal
`import` — Python module names must be valid identifiers. Every consumer that
needs to call CLI functions programmatically has to use the `importlib` dance:

```python
_spec = importlib.util.spec_from_file_location("taskdagger_cli", path)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)
```

`tests/test_cli.py` already does this. Any future repo tooling, validators, or
skill code that wants to reuse CLI logic (verify-state, contract-hash, the index
builders) will face the same problem.

## What's affected

- The root file: `taskdagger-cli.py` → `taskdagger_cli.py`
- The symlink: `skill/references/taskdagger-cli.py` → needs updating
- The packager's `.py` parse check: validates shipped Python files
- The bundle: the file appears as `taskdagger/references/taskdagger-cli.py`
  inside the `.skill` zip — renaming changes the shipped path, which means any
  skill documentation or routing table entry that names it needs updating
- `SKILL.md` routing table: references the file by name
- `CLAUDE.md` layout table: names the file
- Any user who has installed the skill and refers to the CLI by its current name

## Considerations

The rename is trivial mechanically but touches the shipped interface. If anyone
has scripts or instructions referencing `taskdagger-cli.py` by name, a rename
breaks them. A compatibility symlink (old name → new name) at the root would
preserve the CLI entry point while making the module importable, but the shipped
bundle would still need to pick one name.

Alternatively, keep the hyphenated name as the user-facing CLI entry point and
extract the importable logic into a separate `taskdagger_cli.py` module — but
that creates the drift problem the current single-file design avoids.
