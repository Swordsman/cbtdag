# Handoff — session 996dd329

Date: 2026-09-08
Commit at time of writing: 7a9d4d1 (branch claude/session-handoff-setup-sj4s8i)
Assumes: agenda/to-consider/cw-management-architecture.md is current and complete.

## What happened

Pure design session — CW management architecture. No code changes to the
skill or deliverable. All work is in the agenda item and CLAUDE.md.

## Files touched

| File | What changed |
|---|---|
| `agenda/to-consider/cw-management-architecture.md` | Major expansion: winnow convergence, reactive knowledge layer, L1 definition, wash resolutions, decisions section, refined open threads |
| `CLAUDE.md` | Added "Context window discipline" section between Communication and Cognitive posture |

## Key decisions made

1. **Winnow is L2/L3, not L0/L1.** Winnow extraction produces typed
   propositions — that's semantic decomposition, not cleaning. Pipeline:
   L0 (raw) → L1 (clean) → winnow (L2/L3).

2. **L1 cleaning is inference (DeepSeek).** Not mechanical. Autocorrect
   produces valid-but-wrong words. Preservation-grade: keeps emphasis,
   emotion, register. Removes typos, verbosity, literal duplication
   (annotated). Annotations are narrator voice, structurally distinct.

3. **Inference-only production pipeline.** DeepSeek v4 Pro for all
   production. Embeddings for post-hoc addressing only ("gripping the parts").

4. **Centralized state in flight-recorder.** All persistent state (winnow
   logs, triggers, embeddings) lives in one place, not per-repo.

5. **Reactive knowledge layer.** Cold storage watches conversation via
   trigger scripts (sexpr), self-promotes when relevant. Three escalation
   levels. Triggers are evolutionary — discovered from failures, not
   designed upfront.

6. **CW discipline codified.** Discussion as dialogue, delegate mechanical
   work, batch operations, measure cost in tool calls not turns.

7. **Handoff is indexing, not trimming.** Points to complete info, provides
   priorities and discovery instructions.

## Open threads (for next session)

See the "Open threads" section in the agenda item. Key ones:
- Menu format (sexpr shape for frontier digest)
- Hook integration for trigger scripts
- Cold cluster formation timing
- fold.py output mode mapping to bootstrap menu
- Cross-conversation vocabulary divergence handling

## What the next session needs

- Read `agenda/to-consider/cw-management-architecture.md` in full — it's
  the complete architecture document.
- The CW discipline section in CLAUDE.md is new — follow it.
- PR #28 exists for this branch. No CI (rule 5).
- winnow spec is at `/home/user/sync_swords_plugin/skills/winnow/SKILL.md`
  if the plugin repo is cloned; otherwise clone swordsman/sync_swords_plugin.
