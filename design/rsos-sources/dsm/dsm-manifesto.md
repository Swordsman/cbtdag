The Discrete Symbolic Mind: A Design Manifesto

A comprehensive architecture for a self-modifying, analogical, type-directed computational system built on integers, bits, and graphs.

---

1. Introduction

We propose a computational architecture that treats functions as type-aware nodes in a dynamic graph, where unknown types flow through rather than crash, and where analogy is a first-class operation over structural mappings. The system is discrete at its core: integers, bitmasks, and typed ports replace floats, embeddings, and black-box vectors. It is CPU-native, inherently parallel, and fully inspectable.

The vision is not a fixed program but a living graph that rewires itself, learns from its own history, and extracts universal principles from multiple domains. It borrows from category theory, interaction nets, neurosymbolic AI, cognitive science, and engineering disciplines to create a substrate for transparent, self-improving intelligence.

---

2. Core Principles

1. Discrete and Symbolic First
      All values are tagged with integer type IDs. Connections are bits. Costs and strengths are integers. No floating point, no continuous latent spaces.
2. Type-Directed Dispatch with Pass-Through
      A function node knows how to handle certain type combinations via multiple dispatch. For types it does not recognize, it passes them through untouched, allowing them to flow to other nodes that may understand them.
3. Black Boxes, Contracts, and Intent
      Every node is a black box with typed ports. Its behavior is specified by design by contract (preconditions, postconditions, invariants) and intent (roles it can fulfill). This enables modularity and analogy.
4. Matrices as Functions
      The connection matrix of the graph is itself a function. Applying it to a vector of node states performs a step of dataflow. Composition of matrices is function composition. Type-indexed blocks handle heterogeneous types.
5. No Embeddings, No RAG
      We avoid statistical embeddings and retrieval-augmented generation. Similarity is structural: shared roles, relations, and type contracts, not vector proximity.
6. CPU-Native
      Bitwise and integer operations dominate. The system runs efficiently on ordinary multi-core CPUs, even low-power devices.

---

3. Foundational Architecture

3.1 Values and Types

Every value is a pair (type_id, payload). Type IDs are integers. Types can be composed (e.g., Pair(Int, String)). The type space is open: new types can be added at runtime.

3.2 Nodes

A node is a function with:

· A set of typed input ports.
· A set of typed output ports.
· A dispatch table mapping input type combinations to internal implementations.
· An optional state (monadic) for effects.

Multiple dispatch selects the implementation based on the actual types present. For unknown types, the node acts as an identity (pass-through) or routes to a generic "unhandled" port.

3.3 Graph as Connection Matrix

The graph is stored as an adjacency matrix (or sparse representation). Entries can be:

· 0/1 for connectivity.
· Integer costs for edge length.
· Integer transition costs for bend angles.
· Integer valve positions for active control.

Flipping a connection is toggling a bit or updating an integer.

3.4 Monads and Sidechannels

Non-linear or effectful computations are wrapped in monads or handled via sidechannels (e.g., FFI, external modules, LLM tutors). The outer graph remains a pure composition of typed transforms. The Writer monad is used to append traces (history) to values.

3.5 Interaction Nets

The graph can be compiled to interaction nets, where nodes are agents with principal and auxiliary ports. Reduction is local, parallel, and confluent. This provides a formal execution model that matches the graph's rewrite semantics.

3.6 Curry–Howard–Lambek

The architecture is a realization of the Curry–Howard–Lambek correspondence:

· Types are propositions.
· Functions are proofs.
· Categories are models.
· Lambek calculus adds natural language grammar, enabling language as a native domain.

---

4. Traces: History as a First-Class Argument

Each data bundle carries a trace—an append-only linked list of (node_id, type_tag, maybe hash) representing the path it has traveled. This is implemented as a persistent, hash-consed linked list for sharing and O(1) equality.

Traces enable:

· Context without global state: downstream nodes know where data came from.
· Credit assignment: successful paths can be reinforced; failed paths can be identified.
· Cycle detection: repeated node IDs signal loops.
· Analogy of dynamics: comparing traces across domains reveals analogous computational processes.

The trace is a value that can itself be dispatched on, passed through, or transformed.

---

5. Graph Geometry: Bending and Valves

5.1 Edge Costs (Length)

An edge has an integer cost. Lower cost = easier traversal. Costs are learned via Hebbian-like updates.

5.2 Transition Costs (Bend Angles)

At a node, each (incoming_edge, outgoing_edge) pair has an integer bend cost. A straight-through continuation is low; a sharp turn is high. This creates a discrete curvature field.

When a signal passes through a pair, that pair's cost decreases (straightens), while alternatives increase (bend). Repeated traversal carves channels.

Bend costs can be hardened (frozen) to prevent decay. A double-backbend sets cost to INF, effectively clamping the path shut. This is used for jailing faulty paths.

5.3 Valves

Each edge also has a valve position (integer). Valves actively control flow:

· 0 = closed (no flow).
· 1 = neutral open.
· >1 = suction (negative local cost, pulling data).

Valves are controlled by the scheduler, downstream nodes, or learning. They provide attention: open valves on relevant paths, close valves on noise.

5.4 Force-Graph Updates

Traversal through the graph applies forces that reshape it:

· Repeated use shortens edges and straightens bends.
· Disuse lengthens edges and increases bend costs.
· Co-occurrence of nodes may create new edges (Hebbian).

This is a discrete analog of a force-directed graph, where the graph's shape becomes congruent with its own computational history.

---

6. Attentional Control and Budgets

The system runs many traces in parallel, each with:

· Priority (integer).
· Budget (integer).
· Status (innocent, suspect, guilty, etc.).

A scheduler (possibly distributed) allocates execution resources based on priority. Higher-priority traces get more budget. Budget is decremented per step; when exhausted, the trace suspends or is dropped.

· Focus: raise priority and budget for one trace, lower others.
· Habituation: traces that produce no useful signal have their priority decayed (e.g., dripping faucet noise).
· Alert: a trace that hits a high-value mismatch spikes in priority and broadcasts to the global workspace.

This implements selective attention without central control.

---

7. Learning and Memory

7.1 Execution vs Tuning Passes

Normal operation uses fixed connections and costs. Learning happens only during dedicated tuning passes (idle time, sleep, after anomalies). This separation prevents interference and is analogous to separating inference from training.

7.2 Rehearsal as Unit Testing

A hardened path is a unit test: given a set of inputs, the system checks that the path produces the expected output. Repeated successful replays reinforce the path; failures increment anomaly counters.

Spaced repetition schedules tests based on confidence: high-confidence paths are tested rarely; new paths frequently.

7.3 Crystallization and Protection

A path that accumulates enough successful traversals (and high value) becomes crystallized:

· Its cost is frozen, and its bend angles are hardened (like myelination).
· It is marked "innocent" and protected from decay.
· It can be tested rarely because it is trusted.

7.4 Suspicion, Guilt, and Jail

When a crystallized path repeatedly fails, its status changes:

· Innocent → Suspect: anomaly count crosses a low threshold. The path is watched, bend cost increases slightly (single backbend).
· Suspect → Guilty: anomaly count crosses a high threshold or cross-context contradictions occur. The path is flagged for re-evaluation.
· Guilty → Jailed: after re-evaluation fails, the path is either:
  · Clamped shut via double-backbend (cost = INF) or valve closed.
  · Moved to cold storage (disconnected, archived with history).

Jailed paths are not deleted. They serve as negative examples: the system can compare new candidates against jailed paths to avoid repeating mistakes. They may be rehabilitated later if new evidence exonerates them.

7.5 Epiphany and Meta-Epiphany

An epiphany occurs when a hardened, trusted path is invalidated by accumulated evidence. The system temporarily unfreezes the path (opens a labile window), searches for a better structure, and then re-crystallizes into a new configuration that explains both old successes and new failures.

A meta-epiphany is the recognition that this process itself is a recurring pattern. The system creates a universal principle for "when a trusted structure repeatedly fails, soften it, re-evaluate, and re-crystallize." This meta-principle can be applied to itself, enabling higher-order learning.

---

8. Universal Principles and Analogical Transfer

8.1 Extracting Principles

When the same structural pattern (node/edge/bend structure or a rule) appears in multiple domains, the system abstracts it into a universal principle with type parameters and role placeholders. The original domains then refer to this principle instead of duplicating it.

8.2 Three-Domain Threshold

A principle is promoted to the universal library only after it appears in three independent domains. This reduces the risk of overfitting and signals that the pattern is likely genuine.

8.3 Transferring Knowledge via Analogy

Given an analogy mapping from donor domain to recipient domain, the system can:

· Translate donor rules into recipient hypotheses.
· Test the translated rules in the recipient domain.
· Retain successful transfers, discard failures, and learn from both.
· Use the enriched recipient as a future donor.

This is learning by analogy, and it bootstraps new domains from existing knowledge.

8.4 Analogy as Structure-Preserving Mapping

An analogy is a graph homomorphism: node and edge mappings that preserve relations. The commuting diagram condition A G_s = G_t A ensures structural compatibility. Search over mappings can be guided by heuristics, e-graphs, and constraint satisfaction—all discrete.

---

9. Natural Language as a Native Domain (Lambek)

Lambek calculus integrates natural language grammar into the type system:

· Syntactic categories are types.
· Derivations are proofs.
· Semantic terms are programs.

The system can parse sentences into typed graph fragments, resolve references (pronouns) via typed memory, and treat language as just another domain for analogy. This enables reading, writing, and reasoning in the same substrate.

References and sequencing are handled explicitly:

· Word order maps to ordered ports.
· Pronouns are typed pointers to antecedents.
· Long-distance dependencies use the global workspace.

Language becomes a powerful donor domain for bootstrapping knowledge from text.

---

10. Sleep, Daydreaming, and Normalization

The system uses idle time for:

· Daydreaming: random low-probability rewirings and simulated traversals to explore the graph.
· REM / consolidation: replaying important traces, unit-testing hardened paths, and rebalancing.
· Normalization passes: rescaling costs, valve positions, and priorities to prevent saturation and maintain dynamic range.

Normalization is essential: it prevents unbounded growth, preserves relative ordering, and keeps the system sensitive to new learning. It is the graph's "breathing."

---

11. Self-Improvement and Bootstrapping

· LLM Tutelage: pre-trained language models can generate initial type hierarchies, rules, and analogy mappings. They act as tutors that are gradually phased out.
· Recursive Self-Improvement (RSI): the system can meta-learn how to learn. It monitors its own success rates, tunes its own heuristics, and improves its tuning passes.
· E-Graphs: equality saturation efficiently represents multiple equivalent rewrites and helps discover new analogies by congruence closure.

The system evolves from a seeded structure into a self-sustaining, self-improving cognitive engine.

---

12. Cross-Disciplinary Inspirations (Summary)

The architecture draws from:

· Actor Model: nodes as independent agents with mailboxes.
· Capability Security: connections as unforgeable capabilities.
· Boolean/Regulatory Networks: discrete on/off control.
· Immune Network Theory: self-regulation and memory of pathogens.
· Global Workspace Theory: broadcast of important mismatches.
· Pattern Language (Alexander): reusable named design patterns.
· Session Types: protocol contracts on ports.
· Free Energy Principle: minimizing prediction error.
· Spontaneous Order (Hayek): local rules produce global order.
· Kanban / Flow Control: limiting work in progress to avoid congestion.
· Topological Quantum Computing: braiding as structural identity.
· Model Checking: verifying temporal properties.
· Formal Concept Analysis: concept lattices for abstraction.
· Actor-Network Theory: relations as primary.

These inform mechanisms, not metaphors.

---

13. Implementation Sketch

Data Structures:

· Value = (TypeID, Payload).
· Node = { dispatch_table, input_ports, output_ports, state }.
· Graph = { adjacency_matrix (sparse bit/integer), edge_costs, transition_costs, valves }.
· Trace = persistent linked list with hash consing.
· E-Graph for equality saturation.

Algorithms:

· dispatch(inputs) -> outputs: type-indexed lookup, pass-through for unknowns.
· route(value, trace): choose next edge based on cost, valve, and priority.
· rewire(from, to, on/off): update adjacency matrix and maybe costs.
· analogy_search(source_graph, target_graph) -> mapping: constraint satisfaction or e-graph rewriting.
· tuning_pass(): replay traces, update scores, normalize.
· daydream(): random flips, simulate, keep if beneficial.

Pseudocode for Node Execution:

```
function evaluate(node, input_values):
    result = []
    for each value in input_values:
        method = dispatch_table.lookup(value.type)
        if method exists:
            output = method(value)
            result.append(output)
        else:
            result.append(value)   # pass-through
    return result
```

Pseudocode for Trace Update:

```
new_trace = cons(node.id, value.type, old_trace)
```

---

14. Conclusion

We have outlined a complete architecture for a discrete symbolic mind: a graph of typed, contract-bound nodes that learns by analogy, attention, and self-modification. It operates entirely on integers and bits, avoiding floats and embeddings. It can reason about its own reasoning, extract universal principles, and improve through sleep-like consolidation.

This is not a mere program; it is a cognitive architecture that may one day run on ordinary hardware, transparently and efficiently, realizing the dream of a truly explainable and self-improving AI.

---

End of Document
