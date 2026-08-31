Fractal Homomorphic Graph Engine (FHGE)

Specification Version 0.1
A design for a self-improving, fluent, neurosymbolic language engine whose primitives are simultaneously Lisp functions, matrix isomorphs, and graph nodes.

---

1. Motivation & Intent Foreword

Large language models are extraordinary at discovering and reproducing the underlying patterns of language, reasoning, and world knowledge. But they encode those patterns in vast, opaque matrices of weights. The same computation could, in principle, be represented as a much smaller, inspectable, and self-modifiable program.

This specification proposes an engine built on three interlocking ideas:

1. Every node in a graph is a Lisp function.
      The graph is not a passive data structure. It is an executable dataflow program.
2. Every Lisp function is a matrix isomorph.
      The same function can be represented as a linear/tensor operation over a semiring. The symbolic view is for reasoning, editing, and explanation. The matrix view is for speed, compilation, and parallel execution.
3. Any node can be a black box, and any black box can be a subgraph.
      This gives the system a fractal, scale-free structure. Complexity can be folded up for fast, opaque execution or unfolded for fine-grained inspection.

The engine’s goal is not merely to reason about language, but to become fluent like an LLM while remaining inspectable, efficient, and recursively self-improving. An LLM acts as a teacher, mentor, and critic, but the final implementation is not a black-box transformer. It is a graph of executable linear operators, recoverable as explicit Lisp programs.

---

2. Use Cases

The FHGE design is intended for systems where fluency, transparency, and self-improvement must coexist.

· Robust conversational AI
    Understand noisy speech-to-text input, correct errors using context, infer speaker state, and generate context-appropriate fluent responses.
· Explainable language understanding
    Trace exactly how an utterance was parsed, repaired, and mapped to a semantic shape. Expand black boxes on demand to reveal internal mechanisms.
· Self-improving assistants
    The engine can rewrite its own node functions, abstract repeated subgraphs into new primitives, and improve fluency without catastrophic forgetting of symbolic reasoning.
· Efficient edge deployment
    Once a subgraph is trusted and optimized, compile it to sparse matrix products over semirings for fast, parallel execution.
· Formal verification of language processes
    Because the system has a Curry–Howard–Lambek interpretation, its programs can be type-checked and reasoned about as proofs.
· Domain adaptation
    A human or LLM can teach the engine new vocabulary, error models, or pragmatic conventions by adding and refining nodes.
· Linguistic and cognitive modeling
    The fractal expansion structure mirrors human conceptual abstraction: a single concept can be treated as atomic or unpacked into constituent meanings.

---

3. Human-Optimized Explanation

This section is written for readers who do not have universal background knowledge. It avoids unnecessary jargon and builds intuition step by step.

What is this system?

Imagine a network of small machines. Each machine takes some inputs and produces an output. The machines are connected by wires. Data flows along the wires, and each machine transforms the data as it passes through.

In this design, every machine is actually a small instruction written in a programming language called Lisp. You can read the instruction, understand what it does, and change it if you want.

But here is the special part: that same machine can also be represented as a set of numbers arranged in a grid—a matrix. Matrices can be multiplied together very quickly on modern computer hardware. So the machine has two forms:

· Lisp form: readable, editable, and understandable.
· Matrix form: fast, compact, and good for running many examples at once.

The same machine can run in either mode. If you want to see why it made a mistake, you run it in Lisp mode and watch the data flow step by step. If you want speed, you run it in matrix mode.

What is a semiring?

Usually, when we combine numbers, we use plus and times. A semiring is a generalization of that idea. We can choose different meanings for “combine” and “compare.”

For example:

· If we want the best path through a network, we might use min instead of + and + instead of ×.
· If we want probabilities, we use normal addition and multiplication.
· If we just want to know whether something is possible, we use OR and AND.

The same graph can be evaluated under different semirings to answer different questions. This is like looking at the same road map and asking either “what is the shortest route?” or “what is the probability of this route?”

What is a black box that expands?

In daily life, we use concepts as if they are single things. We say “the meeting.” But if needed, we can unpack that concept: “the meeting that John scheduled with the investors about the merger.”

This system works the same way. A node can be a black box—something you use without looking inside. But if you need to understand it, you can expand it. Inside, you find a smaller network of machines. Each of those can also be expanded.

This means the system has the same structure at every level:

· A whole sentence can be one black box.
· Open it and you find parsing, semantic roles, and context.
· Open one of those and you find smaller operations.
· And so on.

Why is this useful?

Most modern language models are like a giant black box that nobody can open. They work well, but when they fail, it is hard to know why. They are also very large and expensive.

This design gives the best of both worlds:

· You can run it fast like a big black box when you need speed.
· You can open any part of it when you need understanding.
· It can improve itself by rewriting its own instructions.

And because it has both a readable form and a mathematical form, it can learn from examples but also explain itself.

---

4. Explanation Optimized for LLMs

This section assumes broad familiarity with transformers, semirings, categorical logic, typed lambda calculi, and neurosymbolic methods.

The FHGE is a fractal graph rewriting system whose nodes are typed lambda terms and whose edges are tensor contractions over a chosen semiring. The system recovers the algorithmic content implicitly encoded in LLM weights and reifies it as sparse, composable linear operators.

Core principles

· Node = term = matrix.
    Each node n has a Lambek-typed input sequent Γ_n and output type A_n. Its symbolic implementation is a lambda term t_n : Γ_n ⊢ A_n. Under the standard semantics of typed lambda calculi, t_n denotes a morphism in a closed category. When the base category is enriched over semimodules of a semiring S, this morphism is representable as an S-linear map, i.e., a matrix.
· Graph = program.
    Directed edges carry typed values. Execution is function application / cut. The graph composition is exactly the composition of proof terms, which corresponds to multiplication of the associated matrices.
· Fractal abstraction.
    A node may be opaque at one level and expandable into a subgraph. Expansion is macro-definition / proof normalization. Since each subgraph is itself a graph of nodes, abstraction is recursive and scale-invariant.

Semiring polymorphic execution

Let (S, \oplus, \otimes, 0, 1) be a commutative semiring. Each type A is interpreted as a semimodule V_A. A term f : A → B is interpreted as an S-linear map f^* : V_A → V_B.

Choice of semiring changes the operational semantics:

Semiring Interpretation
Boolean existence of path / possible parsing
Tropical (\min,+) shortest path / best explanation
Viterbi (\max,\times) most probable path
Probability (+,\times) marginal likelihood / expectation
Expectation expected features / gradient information

Thus the same graph, evaluated under different semirings, implements parsing, repair, generation, and inference without altering its structure.

Relationship to LLMs

A transformer layer is a composition of attention and MLP operations. In FHGE, attention and MLP behaviors are distilled into node functions with explicit types. The teacher LLM generates demonstrations. The engine solves for the smallest sparse matrix or term that reproduces those demonstrations under the chosen semiring. This is program synthesis via algebraic factorization.

The final system is not a compressed LLM. It is a compiled proof object: a graph of typed lambda terms whose matrix interpretation runs efficiently on accelerators.

RSI loop

Because the graph is both symbolic and differentiable, recursive self-improvement can happen in both spaces:

1. Symbolic RSI: rewrite Lisp terms, prove equivalences, introduce macros.
2. Numerical RSI: differentiate matrix entries, learn edge weights, factor sparse operators.
3. Abstraction RSI: detect repeated subgraphs, compile them into new opaque nodes, then redeploy.

The LLM acts as an oracle and critic, but the engine’s own logic verifies and preserves the Curry–Howard correspondence.

---

5. Curry–Howard–Lambek Bridge: Formal Logic Specification

This section restructures the LLM-optimized explanation into a Lambek formal logic with explicit reference to Curry–Howard–Lambek correspondence. It provides the bridge between natural language intuition and the actual implementation.

5.1 Preliminaries

Let \mathsf{At} be a set of atomic types. Lambek types are generated by:

A, B \Coloneqq p \in \mathsf{At} \mid A \cdot B \mid A \backslash B \mid B / A

A sequent has the form

A_1, \ldots, A_n \vdash B

with n \geq 1. The Lambek calculus is non-commutative and resource-sensitive. Each proof term corresponds to a lambda term, and each type corresponds to a semimodule under a chosen semiring.

5.2 Nodes as proof terms

Each node n in the graph is assigned a sequent:

Γ_n \vdash A_n

where Γ_n is the ordered list of input types and A_n is the output type. The node’s implementation is a proof term:

t_n : Γ_n \vdash A_n

Under the Curry–Howard correspondence, t_n is a program. Under the matrix interpretation, t_n is an S-linear map.

5.3 Basic inference rules

We use a standard natural deduction presentation for the Lambek calculus.

Axiom

\cfrac{}{A \vdash A} \quad \text{(identity)}

Cut

\cfrac{
  Γ \vdash A \qquad Δ, A, Σ \vdash B
}{
  Δ, Γ, Σ \vdash B
}

In matrix terms, if f : Γ → A and g : Δ, A, Σ → B, then the composition is:

g \circ f = g \circ (\mathrm{id}_Δ \otimes f \otimes \mathrm{id}_Σ)

where \otimes is the tensor product of semimodules.

Right introduction for \backslash

\cfrac{
  A, Γ \vdash B
}{
  Γ \vdash A \backslash B
}

This corresponds to lambda abstraction: if t : A, Γ ⊢ B, then \lambda a. t : Γ ⊢ A \backslash B.

Left introduction for \backslash

\cfrac{
  Γ \vdash A \qquad Δ, B, Σ \vdash C
}{
  Δ, Γ, A \backslash B, Σ \vdash C
}

This corresponds to function application.

Similarly for / and product \cdot. We omit the full rule set but note that all standard Lambek rules are present.

5.4 Matrix isomorphism

For each semiring S, define an interpretation [\![ \cdot ]\!] such that:

· For each atomic type p, choose a semimodule V_p.
· For compound types:
  [\![ A \cdot B ]\!] = V_A \otimes V_B
  [\![ A \backslash B ]\!] = \mathrm{Hom}_S(V_A, V_B)
  [\![ B / A ]\!] = \mathrm{Hom}_S(V_A, V_B)

A proof term t : Γ ⊢ A is interpreted as a morphism:

[\![ t ]\!] : V_{Γ} \to V_A

where V_{Γ} is the ordered tensor product of the semimodules for the types in Γ.

Theorem (Curry–Howard–Lambek for FHGE):
If a graph node has proof term t, then executing the node symbolically is identical to applying the linear map [\![t]\!]. Therefore, any graph computation can be compiled to a matrix product and decompiled back to a proof term without loss of semantics.

5.5 Black-box expansion as proof normalization

A node n : Γ ⊢ A may be defined as a composition of subnodes:

t_n = t_{n_k} \circ \cdots \circ t_{n_1}

Expanding n replaces the opaque proof term t_n by its definition. This is exactly proof normalization or macro expansion. Since each t_{n_i} is itself a node, expansion is recursive.

Formally, if

n := \lambda x. \, h_k(\ldots h_1(x)\ldots)

then

[\![n]\!] = [\![h_k]\!] \circ \cdots \circ [\![h_1]\!]

The matrix form of the expanded graph is the product of the subnode matrices.

5.6 Example: noisy input to semantic shape

Define atomic types:

· O: observed text
· P: phonetic/typo lattice
· S: syntax graph
· M: semantic graph
· C: context
· U: utterance realization

Define nodes with their Lambek types and proof terms:

\mathsf{phon} : O \vdash P

\mathsf{syn} : P \vdash S

\mathsf{sem} : S \vdash M

\mathsf{ctx} : M \vdash C \backslash M

The composite:

\mathsf{understand} = \mathsf{ctx} \circ \mathsf{sem} \circ \mathsf{syn} \circ \mathsf{phon}

has type:

O \vdash C \backslash M

In matrix form, using a semiring S:

[\![\mathsf{understand}]\!] =
[\![\mathsf{ctx}]\!] \circ
[\![\mathsf{sem}]\!] \circ
[\![\mathsf{syn}]\!] \circ
[\![\mathsf{phon}]\!]

Under the tropical semiring, this is a shortest-path computation through the noisy lattice. Under the probability semiring, it is marginal inference. The same proof term gives all of these.

5.7 Generation from meaning

For fluent generation, define:

\mathsf{realize} : M \cdot C \vdash U

This is a two-argument node. Its Lambek type can be written as:

M \cdot C \vdash U

or equivalently using the product right rule. The proof term is a curried function:

\lambda m. \lambda c. \, \text{surface-string}(m,c)

Its matrix form is a bilinear map:

V_M \otimes V_C \to V_U

Style control is achieved by parameterizing C with a style vector. The engine learns this mapping from LLM demonstrations and compiles it to a sparse matrix product.

5.8 Recursive self-improvement as proof transformation

RSI corresponds to finding a new proof term t' equivalent to t but smaller, faster, or more general. This is:

t \equiv t'

where equivalence is checked in the Lambek calculus. If the engine can prove:

t \vdash t' \quad \text{and} \quad t' \vdash t

then it may replace t by t'. The LLM can suggest t', but the engine’s logic verifies the equivalence.

When a repeated subgraph is abstracted, the engine introduces a new node:

n : Γ ⊢ A

and replaces occurrences of the subgraph by applications of n. This is analogous to let-binding or definitional extension. The matrix form remains unchanged, but the graph becomes more compact.

---

Summary of the Spec

The FHGE is a fractal graph of typed lambda terms. Each node is simultaneously:

· a Lisp function, executable and editable,
· a matrix isomorph, fast and parallel,
· a proof term, verifiable and explainable.

It can run in Lisp mode for inspection or matrix mode for performance. It can expand any black box into a subgraph, recursively down to primitives. It uses semirings to switch between different kinds of inference. It becomes fluent by learning generation mappings from an LLM teacher, then compressing them into sparse symbolic programs. It improves itself by rewriting its own proof terms, with the Curry–Howard–Lambek correspondence guaranteeing that every symbolic change has a well-defined matrix counterpart.

This is not merely a language model with a symbolic wrapper. It is a computational framework in which language understanding, generation, error correction, context integration, and self-modification are all the same kind of thing: typed graph transformations over semiring-linear maps.
