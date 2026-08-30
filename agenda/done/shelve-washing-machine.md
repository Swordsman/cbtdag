# Shelve the washing machine; wash.md becomes the protocol

**Priority:** n/a (direct instruction from Type 0)
**Status:** Done
**Completed:** 2026-08-30

## What was done

`skill/references/washing_machine.py` moved to `shelf/washing_machine.py` — kept,
not deleted, out of the bundle and unmaintained. `skill/references/wash.md` was
rewritten to be the entire protocol: the one-shot prompt inline, the instruction
to emit the sweep as output, slot discipline, and a record format the agent writes
itself. There is nothing to install and nothing to run.

## Why

The machine existed to own closure. In a multi-pass sweep the agent being swept
must not be the one who decides when to stop, and withholding that decision was a
real guarantee that no amount of written instruction could replace.

One-shot has nothing to withhold. It runs once and ends when the generation
exhausts. Everything around closure — pass counters, `closure_confidence`,
skepticism and emphasis thresholds, stall detection, the current-cycle pointer,
the JSON submission schema — was machinery in service of a decision that no longer
exists. What was left was ceremony that made the protocol look rigorous while
adding nothing, and it was actively costing sessions: this one spent most of its
length on the machine rather than on the sweep.

## What changed

- `wash.md` — full rewrite. Prompt inline. New section on emitting the sweep as
  tokens rather than running it in reasoning, which is the mechanism and the part
  that is easy to skip. Two new failure modes in the slot discipline section:
  filing your own process as a finding, and ranking by how severe something
  sounds rather than what it costs. Records are now written by the agent, and
  carry `items_emitted` — the raw count before sorting, which is the only
  evidence that the sweep was emitted at all.
- `manifest.md` — `machine_path`, `closure_confidence`, `skepticism_after_passes`,
  `emphasis_after_passes` and `escalate_after_stalled_passes` dropped from the
  schema, with a section saying they are shelved and inert if left in a manifest.
  `wash.<phase>`, `record_path` and `token_budget` survive. "Who applies these"
  became "Who carries these" — the executor renders the decision into the work
  order, and everything else the worker needs is in `wash.md`.
- `work_order_template.md` — the worker Wash section now says to read `wash.md`
  and do what it says, scoped to the task id, and to emit the sweep as output.
  No flags, no machine path.
- `executor.md`, `distributed_execution.md`, `SKILL.md` — repointed. The
  `washing_machine.py` row is out of the SKILL.md routing table.
- `CLAUDE.md` — the wash subsystem section rewritten to match.

## Consequences

- The bundle went from 26 files to 25.
- `TASKDAGGER_WASH_ID`, `TASKDAGGER_WASH_DIR` and `TASKDAGGER_WASH_OVERRIDE` no
  longer do anything. Concurrent sweeps are separated by record filename.
- WO-04 is moot and moved to `done/` as cancelled.
- WO-05 survives but its subject changed; see its scope note.

## What was lost, stated plainly

The machine validated submissions and would have rejected a malformed one. Now
nothing does. A sweep can be recorded in any shape, or not recorded at all, and
nothing notices. That trade was made deliberately: the validation was guarding a
format that only the machine consumed, and WO-05 — the only thing that would ever
read a record — is P3.

The `items_emitted` field is the one guard worth keeping and it is on trust. A
record claiming thirteen findings with no emitted stream behind it is a lie the
format cannot catch, which is exactly the failure this session committed with the
machine in place. Removing the machine did not cause that and keeping it did not
prevent it.
