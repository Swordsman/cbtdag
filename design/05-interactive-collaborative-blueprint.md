# Interactive Collaborative Blueprint

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro)
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Design concept. Depends on the blueprint renderer (a `GraphRenderer` implementation in the universal library), the WebSocket transport, and the MCP server. Spec'd here to ensure the data model supports the interaction patterns described, even if the full feature ships post-MVP.

---

## Concept

The blueprint is not a static document. It is a live, collaborative design surface shared between human and AI. The AI proposes architectural changes during conversation, the human sees them rendered immediately, and they iterate together in real time.

This closes the gap between "let me draw you a diagram" and "let me change the system while you watch."

---

## Interaction Flow

```
Human: "What if we moved the sync scheduler from glue into the backend?"

AI: [calls MCP tool: propose_blueprint_change(
    move: "SyncScheduler",
    from: "Glue",
    to: "Backend",
    reason: "Scheduler owns the timing policy, which is domain logic"
)]

→ Blueprint updates in browser immediately
→ SyncScheduler slides from the Glue column to the Backend column
→ All its connections re-route visually
→ A diff highlight pulses on the changed area
→ Tooltip shows: "Proposed by AI: scheduler owns timing policy — domain logic"

AI: "That puts it in the backend, but notice it still depends on EventBus
     which is Layer 3. That's fine — backend can depend downward.
     But now the sync bridge can't reach it without going through
     the API, which adds latency. Here's the alternative:"

AI: [calls propose_blueprint_change() on a BRANCH copy]

→ Second blueprint view opens beside the first
→ Side-by-side: current proposal vs alternative
→ Alternative shows SyncScheduler staying in Glue but with
  a direct internal channel to the backend bypassing the API

AI: "I think the first way is cleaner. The API hop is 0.3ms
     and the layer discipline is worth it. But if you need
     sub-millisecond sync triggering, the second way works."
```

---

## Data Model

The blueprint is a versioned, branchable state object. Every change is a delta on a DAG of blueprint states — the same structure as the project DAG the blueprint describes.

```python
@dataclass
class BlueprintState:
    id: str                           # content-hash of this state
    parent_id: str | None             # previous state in this branch
    branch_id: str                    # which exploration branch this belongs to
    components: dict[str, Component]  # all modules, wired
    annotations: list[Annotation]     # AI comments, questions, warnings
    proposed_by: str                  # "human" | "ai" | agent identifier
    timestamp: datetime
    message: str                      # what was said when this change was made

@dataclass  
class Component:
    id: str
    category: str                     # "DocumentStore" | "Transport" | etc.
    implementation: str               # "SQLiteDocumentStore" | "RESTTransport" | etc.
    layer: int                        # 0-5
    parent_id: str | None             # containment — what this lives inside
    connections: list[Connection]     # data flow edges
    
@dataclass
class Connection:
    from_component: str
    to_component: str
    data_type: str                    # "Note" | "SearchQuery" | "ChangeEvent"
    contract_frozen: bool             # is this connection a frozen contract?

@dataclass
class Annotation:
    component_id: str
    text: str
    author: str                       # "human" | "ai"
    severity: str                     # "info" | "warning" | "question" | "proposal"
```

The history of a design session is the history of this state DAG. Every proposal, every counter-proposal, every decision is a node. You can rewind to any point. You can branch from any point. The final state is the one committed to the project DAG.

---

## MCP Tools

The AI uses these tools to manipulate the blueprint during conversation:

| Tool | Description |
|---|---|
| `propose_blueprint_change(operations: list[ChangeOp])` | Apply one or more changes to the current blueprint state. Returns the new state ID. |
| `branch_blueprint(from_state_id: str, name: str)` | Create an exploration branch from any state. |
| `compare_blueprints(state_a: str, state_b: str)` | Diff two states. Returns structured diff: added, removed, moved, modified. |
| `annotate_component(component_id: str, text: str, severity: str)` | Leave a note on a component. |
| `commit_blueprint(state_id: str, message: str)` | Mark a state as the accepted design. Triggers DAG assembly. |
| `get_blueprint_state(state_id: str)` | Retrieve full state for display or analysis. |

## WebSocket Events

The backend pushes these to the browser when the AI makes changes:

| Event | Payload | Effect |
|---|---|---|
| `blueprint:state_changed` | `{state_id, operations, proposed_by}` | Animate the change in the current view |
| `blueprint:branch_created` | `{branch_id, from_state_id, name}` | Open a new pane for the branch |
| `blueprint:annotation_added` | `{component_id, annotation}` | Show annotation marker on the component |
| `blueprint:commit` | `{state_id, message}` | Freeze the blueprint, trigger DAG assembly |

The browser never polls. The AI talks, the blueprint moves. The human watches and decides.

---

## Renderer Behavior

The `GraphRenderer` implementation for blueprints supports modes beyond the standard knowledge-graph layout:

**Layer-locked layout.** Components are visually grouped by layer (0–5). The Y-axis is layer. The X-axis is containment. Data flow arrows cross layers. Frozen contracts are visually distinct edges.

**Side-by-side diff.** Two BlueprintState objects, two renderers in adjacent panes. Shared scroll, shared zoom. Differences highlighted. Clicking a changed component in one pane centers the other pane on the same component.

**Animation.** Components don't teleport — they slide. Connections reroute with curved path animation. New components fade in. Removed components fade out. The movement carries meaning: "this responsibility moved from here to here."

**Collapse/expand.** Zoom into a component to see its internal composition (the modules it delegates to). Zoom out to see the system boundary. Infinite zoom — the hypergranular structure is navigable all the way down.

**Proposal ghosting.** The AI's proposed changes appear as translucent overlays on the current state. The human clicks to accept, tweaks and re-proposes, or rejects. Nothing is applied until accepted.

---

## Integration with taskdagger Phases

| taskdagger Phase | Blueprint Role |
|---|---|
| **Design** | The blueprint IS the design conversation. Human and AI co-manipulate it. The final committed state becomes the design spec. |
| **DAG Assembly** | The committed blueprint is parsed into contracts, tasks, and chunks. Components become work orders. Connections become frozen contracts. The DAG is generated from the blueprint, not written separately. |
| **Execution** | The blueprint becomes a live progress tracker. Completed components fill in. Active components pulse. Failing validations glow red. |
| **Verification** | The blueprint after execution is diffed against the committed design. Drift is highlighted. Unintended changes are flagged. |
| **Post-mortem / AAR** | The full state DAG — every proposal, branch, and decision — is the after-action record. You can replay the design session and see why every choice was made. |

---

## Open Questions

- **Annotation persistence:** Do annotations live only in the blueprint state, or do they get written back into the design docs as comments? Both have value — transient annotations for exploration, persistent annotations for decisions.
- **Multi-human collaboration:** If two humans share a blueprint session (future), who accepts or rejects proposals? Single-owner model for MVP, shared-owner with proposal voting for later.
- **Blueprint as Dragonglass note:** Should the blueprint itself be a `.canvas` file or a specialized note type in Dragonglass? The `.canvas` format supports nodes and edges natively — the blueprint could be a `.canvas` with custom node types. This would mean you could open your system blueprint in Obsidian Desktop.

---

> **Related:** `design/03-transport-congruity-and-hypergranular-composition.md` — the categories and layers the blueprint renders. `design/04-negative-attestation.md` — wiring validation, which the blueprint visualizes.
