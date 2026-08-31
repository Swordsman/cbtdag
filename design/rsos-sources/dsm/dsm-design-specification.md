A Design Specification for a Discrete Symbolic Mind

This document is a design specification, not an implementation. It is intended to be self-contained: to explain not only what the system is and how it is structured, but also why each major decision was made, what alternatives were rejected, and what the operational intent behind each mechanism is. It should be possible to build an implementation from this document, though many low-level details such as exact constants and bit widths are deliberately left for later refinement.

---

1. Purpose and Vision

The system we are describing is a computational architecture for a transparent, self-modifying, analogical mind. It is not a fixed program, nor a neural network trained by gradient descent, nor a collection of statistical embeddings. It is a graph of typed function nodes that can rewire themselves, learn from their own activity, and discover structural parallels across different domains.

The central thesis is that intelligence, at its core, is not the accumulation of continuous weights but the ability to represent, transform, and compare structures. We want a system in which every value carries an explicit type, every computation is a node with a clear contract, and every connection is a discrete, inspectable object. By doing so, we hope to create a form of computation that is explainable, debuggable, composable, and capable of genuine insight—not just pattern matching.

The system is intended to run on ordinary CPUs, using integer and bitwise operations as its primary computational tools. Floating-point arithmetic is avoided wherever possible, and embeddings—opaque vectors in high-dimensional space—are rejected entirely. Instead, similarity and generalization are achieved through explicit structural matching, role-filler bindings, and the propagation of typed values through a graph that reshapes itself according to its own history.

---

2. Core Philosophy and Rejected Alternatives

The design is built on a small number of deeply held principles.

Discrete and symbolic first. Every value is a pair consisting of a type identifier and a payload. The type identifier is an integer, and the payload is whatever data the value carries. This means that the system can reason about types directly, using bitmasks and table lookups, without any ambiguity about what a value is.

Pass-through is a feature, not a failure. In a conventional system, a type mismatch is an error. In our system, a node that encounters an unknown type does not crash; it passes that value through unchanged, possibly alongside the values it does know how to handle. This allows unknown types to flow through the graph until they meet a node that understands them. It also means the system can operate in an open world, where new types are encountered without breaking existing structure.

Every function is a black box with a contract. Internally, a node may be anything—pure integer logic, a monadic stateful process, a call to external code, or even a small neural module. Externally, it presents only typed input and output ports and a set of expectations about what it accepts and what it produces. This is design by contract, and it makes the graph modular and composable.

The graph is the memory. There is no separate memory store. The graph itself, with its connection costs, bend angles, valve states, and hardened paths, is the system's long-term memory. Learning is not the updating of a weight matrix but the rewiring and reshaping of the graph.

No embeddings, no RAG. Continuous vector representations of meaning are rejected because they discard the very structure we wish to preserve. Retrieval-augmented generation is rejected because it substitutes approximate lookup for genuine structural inference. In our system, similarity is determined by shared roles, shared relations, and compatible contracts—not by cosine distance in a latent space.

CPU-native and integer-based. Bitwise operations, integer arithmetic, and pointer-chasing are the native operations. This makes the system fast, deterministic, and suitable for low-power devices. It also means that every operation is inspectable and reversible in principle.

Rejected alternatives include the idea that all functions must be pure linear matrices all the way down. We accept that some computations are inherently non-linear or effectful, and we wrap those in monads or sidechannels. The outer graph remains a composition of typed transforms, but the inner implementation of a node may be arbitrary. Similarly, we reject a global central controller in favor of local rules and distributed attention, because spontaneous order from local interactions is more robust and more flexible.

---

3. The Computational Substrate: Types, Nodes, and Graph

The system is a directed graph. Nodes are functions. Edges are connections between output ports and input ports. The graph is stored as a connection matrix, where each entry indicates whether a connection exists and may also carry additional information such as cost, valve position, or bend angle.

Types are first-class integers. A value is tagged with its type identifier, and the type system is open: new types can be registered at runtime. Composite types are allowed, so a value may be a pair of an integer and a string, or a list of nodes, or a function type. The type space is not a fixed vector space but a symbolic algebra.

Nodes perform type-directed dispatch. When a node receives a value, it checks the type identifier and selects the appropriate internal method. If no method exists for that type, the node acts as an identity for that value and passes it through. A node may also have a catch-all method that handles unknown types in a specific way, such as routing them to a dedicated "unhandled" port.

The graph itself is a function. If we arrange the current state of each node into a vector, applying the connection matrix to that vector produces the next state. This is the mathematical sense in which the matrix is a function. Because the matrix is sparse and integer-valued, applying it is cheap. Because it is mutable, the system can rewire itself by flipping bits in the matrix.

The graph is also an interaction net. Each node can be seen as an agent with a principal port and auxiliary ports. When two principal ports connect, they form an active pair, and a local rewrite rule fires. This gives us a formal execution model that is local, parallel, and confluent. The connection matrix is the adjacency view; the interaction net is the rewrite view. Both describe the same underlying structure.

The Curry–Howard–Lambek correspondence is the formal spine. Types are propositions; functions are proofs; categories are models. Lambek extends this to natural language grammar, so that sentences are also proofs and their derivations are typed graph fragments. This means the system does not need a separate language module; language is just another domain with its own types and relations.

---

4. Flow and Geometry: Costs, Bends, and Valves

The graph is not a fixed set of connections. It has a geometry that changes with use. Each edge has an integer cost. Each node has, for every pair of incoming and outgoing edges, a transition cost that we call a bend angle. The bend angle represents how sharply the flow must turn to go from that incoming edge to that outgoing edge. A straight-through continuation has a low cost; a backtrack has a high cost.

When a signal passes through a node, the specific bend it used is straightened: its cost is decremented. Other possible bends at that node are slightly increased, because they were not used. Repeated traversal therefore carves channels through the graph. Unused paths become twisted and costly. This is a form of Hebbian learning at the level of transitions rather than connections.

Some bends may need to remain stable even when not used for a long time. The system therefore allows bends to be hardened. A hardened bend resists decay, much as a well-myelinated neural pathway remains fast even if not recently activated. This is how the system remembers how to ride a bike after not doing so for a year. Hardening is not permanent, but it is stable.

In addition to passive geometry, the system has active valves. A valve is an integer state on an edge that controls whether flow can pass and how strongly it is pulled. A closed valve blocks flow entirely, regardless of cost. An open valve allows normal flow. A valve can also be over-twisted to create suction, actively pulling data toward a downstream node. This is how attention can override geometry: if a thought is important, the system opens valves and creates suction along the desired path, even if that path is not the most worn.

The combination of edge costs, bend angles, and valve positions gives the graph two kinds of control: shape, which encodes long-term structure, and valves, which encode short-term intent. Together they form a computational landscape that the system itself can shape and re-shape.

---

5. History and Traces

Every data bundle carries with it a trace: an append-only record of the nodes it has passed through. The trace is implemented as a persistent linked list of node identifiers and type tags, with hash-consing so that common prefixes are shared and equality is a single integer comparison. The trace is itself a typed value and can be dispatched on, passed through, or transformed like any other value.

The trace serves many purposes. It gives context without global state: a downstream node can know where data came from and what transformations were applied. It enables credit assignment: after a successful operation, the system can inspect the trace and reinforce the specific path that led to success. It allows cycle detection: if a node identifier appears twice in a trace, the system knows it is in a loop. It also enables analogy at the level of dynamics: two different domains may have analogous trajectories through their own graphs, and the system can compare traces to find those correspondences.

The trace is not just an audit log; it is a first-class argument. A node can branch on the trace, append its own marker, or ignore it entirely. This makes the system history-sensitive without requiring any external memory.

---

6. Attention and Resource Control

The system runs many traces in parallel, each representing a thought or a computational thread. Each trace has a priority and a budget, both integers. The scheduler—which may be distributed across the graph—allocates execution resources based on priority. Higher-priority traces get larger budgets. Each step a trace takes consumes budget. When budget is exhausted, the trace suspends or is dropped.

This is the mechanism of attention. To focus on one thing, the system raises its priority and budget while lowering those of competing traces. To ignore repetitive noise, the system uses habituation: a trace that never produces useful signal has its priority decayed over time. A dripping faucet is processed at first, but after many repetitions without consequence, the system stops attending to it. Conversely, a trace that hits a high-value mismatch or a promising analogy spikes in priority and broadcasts to a global workspace, allowing other nodes to contribute.

The scheduler also uses valves. Closing a valve is like turning off a tap: no flow passes. Opening a valve and creating suction is like actively pulling a thought toward a desired conclusion. This gives attention a physical, inspectable implementation.

---

7. Learning, Memory, and Revision

Learning does not happen continuously during normal execution. Instead, the system distinguishes between execution mode and tuning passes. During execution, connections and costs are fixed. During tuning passes—which occur during idle time, sleep, or after anomalies—the system replays traces, tests hardened paths, and adjusts costs and valve states.

A hardened path is treated as a unit test. The system knows what input should produce what output, and it re-runs that path to check that the expectation still holds. Repeated success reinforces the path. Failure increments an anomaly counter. This is analogous to how a person rehearses something to memorize it, or how a unit test verifies that a function still behaves correctly.

Spaced repetition schedules these tests. High-confidence paths are tested rarely; new or recently revised paths are tested often. This prevents the system from wasting resources on already-trusted knowledge while ensuring that fragile new knowledge is consolidated.

When a path is repeatedly successful and has proven its value across many contexts, it crystallizes. Its bends harden, its cost freezes, and it is marked as innocent—trusted and protected from decay. Crystallization is the system's version of long-term memory.

But crystallized paths are not immune to error. If a hardened path fails repeatedly across different contexts, its status changes from innocent to suspect. A suspect path is still usable but is watched more closely and may have its bend cost increased. If failures continue and cross a higher threshold, the path becomes guilty. A guilty path is opened for re-evaluation: its bends are temporarily unfrozen, and the system searches for a better configuration.

After re-evaluation, the path may be acquitted and re-crystallized, possibly with updated confidence, or it may be condemned. Condemned paths are not deleted. They are jailed. A jailed path is either clamped shut—via a double-backbend that sets its traversal cost to infinity—or moved to cold storage, where its full structure and failure history are preserved as a negative example. The system can consult jailed paths to avoid repeating mistakes, and a jailed path can be rehabilitated later if new evidence exonerates it.

This entire process—suspicion, guilt, jail, acquittal—is the system's belief revision mechanism. It is not a simple weight update; it is an explicit, inspectable procedure that mirrors how human minds hold, question, and sometimes abandon beliefs.

---

8. Epiphany and Meta-Cognition

An epiphany occurs when a hardened path, long trusted, is invalidated by accumulated evidence. The system temporarily unfreezes that path, allowing its bends to become plastic, and searches for a new structure that explains both the old successes and the new failures. When such a structure is found, the system crystallizes it and experiences a sudden reconfiguration—a moment in which many previously unconnected anomalies fall into place.

A meta-epiphany is the recognition that this process itself has a recognizable shape. The system notices that a trusted path repeatedly failed, that it was marked suspect and then guilty, that it was re-evaluated and replaced. It abstracts this sequence into a universal principle: when a trusted structure repeatedly fails, soften it, re-evaluate, and re-crystallize. That principle becomes a node that monitors other nodes, deciding when to open a tuning pass, when to flag a path as suspect, and when to accept a new configuration.

This is double-loop learning: the system learns not only from its environment but from its own learning process. It can apply this meta-principle to itself, so that the process of epiphany can itself be improved.

---

9. Analogy and Universal Principles

Analogy is a structure-preserving mapping between two graphs. Given a source domain and a target domain, the system searches for a mapping that preserves relations: if a relation holds in the source, its image must hold in the target. This is the commuting diagram condition, and it is the algebraic essence of analogy.

But analogy is not just matching structure. It is also the transfer of knowledge. When an analogy is found, the system can translate rules from the donor domain into hypotheses for the recipient domain. It tests those hypotheses, retains the ones that work, and discards the ones that fail. This is how a new domain can be bootstrapped from an old one: the system learns about atoms by analogy to solar systems, then tests whether the transferred rules actually hold.

When the same structural pattern appears in multiple domains, the system abstracts it into a universal principle. The principle has type parameters and role placeholders, and the original domains refer to it rather than duplicating it. A principle is promoted to the universal library only after it appears in three independent domains. This three-domain threshold reduces the risk of overfitting and signals that the pattern is likely genuine.

Universal principles are not just stored knowledge; they are active nodes. They can advertise their existence, collect statistics about their use, and participate in daydreaming by suggesting rewirings that would make more domains conform to them. They are the building blocks of a higher-level pattern language, and they enable the system to see deep connections across disciplines.

---

10. Natural Language and Meaning

Lambek's insight brings natural language into the same type-theoretic framework as computation and logic. Syntactic categories are types. Derivations are proofs. Semantic terms are programs. A sentence is not a raw string; it is a typed graph fragment that can be reasoned about directly.

Word order is handled by ordered ports. Pronouns and other references are handled by typed pointers: a pronoun is a capability token that must be linked to an antecedent node. Long-distance dependencies use the global workspace to broadcast a request for the missing referent. This makes language a native domain, not an external module.

Because language is a native domain, the system can read text and extract heuristics, not via embeddings but by parsing the text into Lambek-style proofs and then lifting the semantic terms into the universal principle library. A textbook on solar systems and a textbook on atoms can both be parsed into typed graphs, and the analogy engine can then map between them. The system can also verbalize its own principles by instantiating them in the linguistic domain.

---

11. Self-Regulation and Rest

The system uses its idle time for several essential activities. During daydreaming, it randomly flips connections or bends, simulates paths, and keeps the changes if they reduce overall cost. During REM-like consolidation, it replays important traces, unit-tests hardened paths, and rebalances the graph.

A crucial part of rest is normalization. Because edge costs, valve positions, and priorities are integers, they can drift and saturate over time. Normalization passes rescale these values, preserving relative ordering while bringing them back into a workable range. This is analogous to the synaptic downscaling that occurs during biological sleep. It keeps the system sensitive to new learning and prevents any single path or thought from permanently dominating the graph.

The system does not need a separate offline mode. It uses whatever downtime exists between tasks to perform these maintenance activities. This is how a mind can think about its own thinking without interrupting its ongoing work.

---

12. Bootstrapping and Evolution

The system is not expected to be born fully formed. It can be seeded with initial type hierarchies, rules, and analogy mappings. A pre-existing language model can act as a tutor during the early stages, generating candidate rules and suggesting analogies. But the tutor is gradually phased out as the system builds its own library of principles and learns to improve its own heuristics.

Recursive self-improvement arises naturally from this structure. The system can meta-learn how to learn by monitoring its own success rates, adjusting its tuning passes, and refining its attention policies. Because the representations are symbolic and inspectable, the system can explain what it learned and why. And because the system runs on integers and bits, it can do so efficiently on ordinary hardware.

The cross-disciplinary inspirations—from immunology to urban planning, from chemistry to jazz improvisation—are not mere metaphors. They are sources of concrete mechanisms: valence and catalysis, quorum sensing, niche construction, spaced repetition, flow control, and many others. Each contributes a local rule that, combined with the others, produces emergent intelligence.

---

13. Operational Semantics at a Design Level

The operational semantics of the system are intentionally discrete and local. A value is a pair of integers. A node is a dispatch table plus a set of ports. A trace is a persistent linked list. A connection is an entry in a sparse matrix with attached cost, valve position, and bend angles.

When a node receives a value, it looks up the type identifier in its dispatch table. If a method exists, it applies it. If not, it passes the value through. The node also appends its own identifier to the trace. The scheduler decrements the trace's budget. If the budget reaches zero, the trace is suspended or dropped, unless its priority is high enough to request more budget.

During a tuning pass, the system replays traces and adjusts costs. A successful traversal decrements the cost of each edge and bend it used. An unsuccessful traversal increments an anomaly counter. If the anomaly counter crosses a threshold, the path is marked suspect. If it crosses a higher threshold, the path is marked guilty and opened for re-evaluation. Re-evaluation temporarily unfreezes the path's bends and allows the system to search for a better configuration.

The system can also perform analogy search. Given two graphs, it looks for a mapping that preserves relations. The search is guided by heuristics and constrained by type compatibility. E-graphs can be used to compress the search space and find congruences automatically.

All of these operations are described in terms of integer updates and local rewrites. There are no continuous gradients, no matrix multiplications over floats, and no opaque vector spaces. The semantics are inspectable at every step.

---

14. Open Questions and Tradeoffs

Several open questions remain.

Analogy search can be combinatorially hard. We rely on heuristics, local search, and e-graph compression rather than exhaustive search. This is a deliberate tradeoff: we accept approximate analogy rather than exact but intractable search.

The type system must be open and dynamic. New types can be added at runtime, which means the dispatch tables and connection matrices must be able to grow. The exact mechanism for this is left for implementation.

Hardening and jail are not absolute. A hardened path can be re-evaluated, and a jailed path can be rehabilitated. The thresholds for these transitions are design parameters that will need tuning.

Natural language parsing is difficult. Lambek calculus gives a formal foundation, but real text contains ambiguity, metaphor, and incomplete grammar. The system must treat these as partial matches and use pass-through to defer interpretation.

The scheduler is not fully specified. We have described priorities and budgets, but the exact scheduling algorithm—how to choose which trace runs next, how to allocate budget across thousands of parallel traces—is left for later refinement.

The system is not guaranteed to be safe. A self-modifying graph could in principle rewire itself into an unstable configuration. Capability security, model checking, and design by contract are intended to mitigate this, but the system should be treated as a research prototype, not a production system.

These open questions are not weaknesses. They are the natural boundary between a design specification and an implementation. The design described here is complete enough to guide a prototype, and the open questions are exactly the places where empirical exploration will be needed.

---

15. Conclusion

This document has described a complete design for a discrete symbolic mind: a graph of typed, contract-bound nodes that learns by analogy, attention, and self-modification. It is built on integers and bits, avoiding floats and embeddings. It preserves history in traces, shapes its own geometry through use, and revises its beliefs through a transparent process of suspicion, guilt, and jail. It extracts universal principles from multiple domains, uses natural language as a native domain, and regulates itself through rest and normalization.

The system is not a black box. Every decision is inspectable, every path has a trace, and every belief has a status. It is intended to be a substrate for genuine insight—not just pattern matching, but the ability to see that two different things are the same shape, and to use that insight to learn something new.

This is a design specification, not an implementation. But it is self-contained: it states what we are doing, why we are doing it, and how the pieces fit together. An implementation can now be attempted, knowing not only the structure but the intent behind it.
