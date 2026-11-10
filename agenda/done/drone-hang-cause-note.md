# drone-hang-cause-note

**Outcome: note added 2026-11-02.**

## What happened

`skill/references/drone_execution.md` records the hung-drone cause as a backgrounded job that never sends a completion notification. `offload.md` item 2 judged it more likely that the DeepSeek call hung with no timeout. The doc now carries a marked note saying so (likely, not confirmed) plus the timeout policy: client timeout, stall timeout on the gap between tokens when streaming, retry with backoff. The original diagnosis text is untouched (rule 10: no silent reversal of a recorded decision).

`python3 scripts/package_skill.py --check` passes; `dist/taskdagger.skill` rebuilt.

## Still open

Rewrite the diagnosis once the cause is confirmed. Nothing has reproduced the hang.

---

**Priority:** P2
**Source:** `offload.md` item 2 (DeepSeek docs: connection closes if inference has not started within 10 minutes; keep-alive filler is sent while waiting; the limit is on inactivity, not total time)
