# Design Phase Protocol

## Purpose

Produce a **design suite**: six documents that together capture every architectural and functional decision for the project. The suite is the irreplaceable source of truth from which everything else (dag.json, contracts, work orders) derives.

One document cannot do this job. A single prose spec carries four different loads at once — stating what the project is and why, stating every decision in buildable detail, being checkable for internal consistency, and being readable by someone who did not write it. Optimising it for zero semantic loss and standalone reconstructability drives it toward dense precision, which serves mechanism and validation well and serves sanity-checking and onboarding badly. Nothing catches a spec that is internally consistent but wrong, because the same document is the only thing available to check it against.

This phase is mandatory. Skipping it or rushing it virtually guarantees failure downstream. An hour of thorough design saves weeks or months of debugging, rework, and abandoned projects.

## Role

This phase requires a Type 1 (user-facing) AI. The AI talks through the entire project with the user. The harness doesn't matter — this conversation can happen in any AI system, and the output (text files on disk) is portable to any other system for subsequent phases.

## The suite

Every project that completes Phase 0 produces all six. There is no lightweight path and no manifest key that shrinks the suite — this is deliberate, and it is a **different axis** from the orchestrator's `spec-only` / `validated` / `enforced` operating modes, which govern DAG-assembly enforcement and have nothing to do with document count.

| # | Document | Job | Normative? |
|---|---|---|---|
| 1 | Mission statement | What the project is, and the invariants it always obeys | Yes — source of truth for intent |
| 2 | Design spec | Every architectural and functional decision, in buildable detail | Yes — source of truth for mechanism |
| 3 | Scenarios | Concrete proof cases traced through the architecture | No — validates, introduces nothing |
| 4 | Walkthrough | The same mechanisms in plain language, same depth | No — validates, introduces nothing |
| 5 | CHL companions | Formal structural companion to each of documents 1–4 | No — validates its own source |
| 6 | Packaging | The suite bundled as one aimpack handoff artifact | n/a |

Phase 1 reads documents 1 and 2. Documents 3–5 exist to catch what 1 and 2 got wrong; they never introduce mechanism, so nothing downstream is entitled to depend on them.

## Protocol

### 1. Elicit the project

Ask the user to describe what they want to build. Accept whatever level of detail they provide — a paragraph, a detailed spec, a vague idea. Don't refuse vague input; refine it.

### 2. Exhaust all decisions

Work through the project systematically. For each area of the project:

- Surface every architectural and functional choice that needs to be made
- Bring to the user's attention any decisions they may have overlooked, forgotten, or assumed implicitly
- For each decision: present the options, trade-offs, and your recommendation; let the user decide
- Don't skip anything because it seems minor — minor decisions left unmade become major debugging sessions later

Categories to cover (adapt to the specific project):
- Core architecture: what components exist, how they relate, what patterns are used
- Data model: what entities, what relationships, what storage
- APIs / interfaces: what talks to what, in what format, with what guarantees
- External dependencies: what third-party services, libraries, APIs are involved. Stack choices made during design are assumptions until verified against the installed library — the cost of checking is lowest before anything freezes. Record the library and version in the contract (see `contracts.md` → freeze requirements).
- Error handling: what fails, how it's detected, how it's recovered
- Security: authentication, authorization, data protection, trust boundaries
- Configuration: what's configurable, what's hardcoded, what varies by environment
- Testing strategy: what's tested, how, at what granularity
- Deployment: where it runs, how it's deployed, what infrastructure
- Scope boundaries: what's explicitly out of scope for this project
- **Semantic conventions**: explicit declarations of every domain interpretation that could plausibly be read two ways. Units and their bases. Sign conventions, polarity, orientation (which way is north/up/positive/clockwise). Coordinate systems and origins. Index bases (0 vs 1). Timezone and encoding assumptions. Null/empty/missing distinctions. Ordering guarantees. Any term of art whose meaning varies by field or context. These are the most dangerous decisions to leave implicit: two workers can each build something internally valid and mutually incompatible, with every interface check passing, because both interpretations are self-consistent. Ambiguity that survives the design phase becomes stealth anti-symmetry at integration. When in doubt whether a convention needs declaring: declare it.

Work token-efficiently while you do it. Propose changes in summary, get confirmation, then execute. Ask before large outputs. Prefer targeted edits over full regeneration — but regenerate when the edits cascade widely enough that a diff would be harder to verify than a rewrite.

### 3. Write the suite

In order. Each document is constrained by the ones before it.

---

#### Document 1 — Mission statement

Written first. Everything downstream is constrained by it.

**Contains:**
- What the project is (one paragraph)
- The problem it solves (concrete, specific — what fails today and why)
- What the system does (capabilities as facts, not aspirations — aspirational items labeled as such)
- Why this architecture (reasoning behind the major structural choices: language, component split, substrate)
- Competitive position (what it replaces or outperforms)
- Cooperative position (how it works alongside existing tools)
- The invariants (non-negotiable rules, stated as a flat list)

**Does NOT contain:** implementation details, mechanism descriptions, examples, scenarios, section numbers, data schemas, CLI commands.

**Rules:**
- Every capability claim scoped honestly (v1 vs eventual, guaranteed vs aspirational)
- The invariants list is complete — if it's non-negotiable, it's here
- If mission and spec conflict, question the mission first (it may be overclaiming), then fix the spec to match the corrected mission
- Direct, confident prose — what the project **is**, not what it might be

---

#### Document 2 — Design spec

Every architectural and functional decision. The document that gets used to build.

**Structure:**
- Key terms section first (every repeated term defined before first use — no undefined terms unless marked as a forward reference)
- Normative dependencies (what external documents govern, what happens on conflict)
- Prior art / lineage (what this builds on, what it replaces)
- Architecture section with component roles, communication model, diagram
- One section per major component with full mechanism descriptions
- Every operation / primitive / form listed with exact semantics
- Every protocol described step-by-step (dispatch flows, recovery, verification, etc.)
- Every record/schema with field-level detail
- Configuration options with defaults
- Dependencies with versions
- Semantic conventions (encoding, timestamps, indexing, equality) — one authoritative section every downstream phase references
- Scope boundaries (IS / IS NOT)
- Implementation phases ordered by dependency, each referencing the sections it implements
- Open questions. This is the acceptable form: "All decisions required to begin implementation have been resolved. Open questions will emerge from the first test run. They always do." "No open questions" is not.

**Rules:**
- **Self-contained**: a cold reader with no context from any conversation can build the system from this document alone
- Cross-references use section numbers (§3.2, §4.4)
- Forward references permitted but marked
- Every decision stated, not implied — if two options existed and one was chosen, the spec says which and why
- No stale text — after any architectural change, grep for text assuming the old model and fix it in the same pass
- Mechanism descriptions precise enough that two independent implementers would build compatible systems
- Subsection numbering correct and consistent throughout
- Terms used consistently with their definitions — no drift

---

#### Document 3 — Scenarios

Concrete proof cases where the architecture earns its keep. Separate from the spec.

**Contains:**
- One section per scenario
- Each scenario: real-world situation → step-by-step trace through the architecture → which spec mechanisms it exercises
- Coverage: the common case, the failure case, the novel/unknown case, the performance case, the self-modification case, and the "thing nobody anticipated" case

**Rules:**
- Every mechanism referenced must exist in the spec — scenarios don't introduce new mechanisms
- Must use the current architectural model (no stale references to superseded designs)
- Concrete narrative form: "you type this, this happens, then this"
- Each scenario demonstrates something alternatives can't handle

---

#### Document 4 — Walkthrough (human-readable blueprint)

A complete parallel blueprint in plain language. Same depth as the spec, different vocabulary.

**Contains:**
- High-level overview (what the system does, the main components, how they communicate, with analogies)
- Section-by-section coverage of every mechanism in the spec, in plain language
- Every operation explained with what it does and why it exists
- Every protocol explained step-by-step
- Every architectural choice explained with its reasoning
- Decision provenance for significant decisions (who raised it, who reviewed it, what prompted it)

**Rules:**
- If a mechanism exists in the spec, it exists in the walkthrough — no gaps
- If the walkthrough can't explain something clearly, the spec may be wrong — flag it rather than smoothing it over
- No jargon without an immediate inline definition
- Analogies encouraged where they aid understanding
- Written for a programmer who codes but hasn't studied the spec's domain specialties
- Does **not** use spec section numbers in its prose (it must read standalone) — but its section ordering mirrors the spec's, so the two can be read side by side
- This is a blueprint, not a summary — full mechanism depth, not "X exists and does Y"

---

#### Document 5 — CHL structural companions

One formal companion per prose document, so four in total. Full specification: `design_suite_chl.md`.

In short: every significant statement in the source document becomes an addressable node carrying a category, a canonical term, a constrained gloss and searchable tags; dependencies live in adjacency matrices rather than per-node lists; an integrity report at the bottom counts unsafe references, orphaned definitions, circular dependencies and grammar violations, all of which must be zero.

The companion's job is to **validate its source**. If it cannot represent a claim from the prose document, the prose document has an ambiguity or a contradiction — fix the source, do not formalise around it.

---

#### Document 6 — Packaging

Bundle the whole suite into a single aimpack container. This is the canonical handoff artifact: what gets loaded into a new session, shared with another model, or archived.

```
aimpack pack --timestamps --checksum sha256 --author "<names>" \
  -o design/<project>_v0.4.2.aimpack.txt \
  design/*_v0.4.2.md
```

- Extension `.aimpack.txt`, not bare `.aimpack` — cross-platform compatibility
- Every document in the package carries the same version number in its filename (`_v0.4.2.md`)
- Both the prose documents and their CHL companions are included
- Version bump on every significant change: minor for fixes and additions (v0.4.0 → v0.4.1), major for architectural changes

**This versioning convention is scoped to the project's own design suite and nothing else.** It is unrelated to how taskdagger itself is packaged and released — that uses content identity, where an unchanged tree rebuilds byte-identical and no version number is involved. Do not conflate the two, and do not route this step through taskdagger's own packager.

### 4. Cross-document consistency

After any change to any document, check every other document for staleness.

- The spec is the source of truth for mechanisms — walkthrough, scenarios and mission must agree with it
- The mission is the source of truth for intent — the spec must implement what the mission describes
- CHL companions are re-validated (regenerated if need be) after any change to their source document
- Scenarios reference only mechanisms present in the current spec version
- The walkthrough covers every mechanism in the current spec version
- Stale-text grep after every architectural change: old terminology, old section numbers, old component names, old mechanism descriptions

Two things about that grep, both learned the hard way. **It needs multiple passes** — stale text hides in cross-references, examples and section openers, which is exactly where a first pass aimed at the changed mechanism does not look. And **every fix round includes a stale-text sweep, not just the targeted edit** — a fix that is correct in its own paragraph and contradicted three sections later has made the document worse, not better.

### 5. Validate mechanically — before the wash, not during it

Everything in step 4 is deterministic: a grep is a grep, a coverage check is a set difference, and the CHL integrity report is four counts that must be zero. Run those checks as checks. They are not what a wash is for.

This matters more than it looks. A wash aims attention away from what is already surfaced, so feeding it mechanically detectable defects both wastes the sweep and suppresses it exactly where it was meant to sharpen. Documentary defects die before the gate, by machine. What the wash is for is what no check can enumerate — the decision nobody made, the assumption nobody stated, the case nobody thought of.

`design_suite_check.py` runs all of it against a suite directory:

```
python3 design_suite_check.py design/ --version v0.4.2
```

It reports unsafe references, orphaned definitions, circular dependencies, unmarked forward references, duplicated edges, gloss-grammar violations, sections with no node, nodes with no section, spec mechanisms the walkthrough never covers, and scenarios that introduce mechanism the spec does not define. Add `--stale "<old term>"` after an architectural change to fail on terminology the change was supposed to retire.

So: fix everything the checks find, get them clean, and only then run the wash.

### 6. Decompose recursively — optional

Everything above produces a flat suite: the spec names components and the boundaries between them, and Phase 1 turns those boundaries into contracts. For most projects that is the right granularity and this step does not run. It runs when a boundary's far side is too large for one worker to implement without first inventing an architecture for it.

That decomposition happens either way. The only question is whether it happens here, on the record, or inside a worker's head at build time — where nothing specifies it, nothing verifies it, nothing records it, and no other agent can see it.

**What it operates on.** Boundaries in the design spec, not contracts. Contracts do not exist yet; Phase 1 §4.1 mints them from DAG edges. Recursing here means Phase 1 sees the internals as components in their own right and assembles a deeper DAG from them, with no special handling on its side.

Controlled by `design.recursion` (`off` by default) and `design.recursion_depth_limit` in the manifest. See `manifest.md` → Design recursion.

#### The axiom test

A boundary is **axiomatic** — terminal, needing no further decomposition — when a competent worker can implement it from its specification alone, without breaking it into sub-problems first. Two operational tests, both of which must hold:

- **Single responsibility.** It describes one thing, not several composed. "Does X and also Y" is not axiomatic.
- **Bounded scope.** A worker can hold the whole problem at once and implement it correctly without planning an internal architecture. If it needs its own architecture, it is not axiomatic.

**The test is a judgment. The depth bound is the part that is not.** Say that plainly rather than dressing the arrangement up as a guarantee — a rule that reads as absolute and is not teaches its reader to discount every other rule in the document. Three things reduce the error, in descending strength; use whichever the project actually has.

- **A different agent applies it.** Free in delegated mode: the main thread tests what a sub-agent returned. Prefer this wherever a second agent is available and appropriate.
- **The same agent applies it as a separate pass.** In inline mode there is only one agent, and there is no point pretending otherwise. What is available is separation in time and framing: finish the sub-spec, then test the finished artifact against the two criteria as its own step, rather than judging as you write. Weaker than a second reader, considerably better than a running self-assessment, and the same reason a wash works inside a single context.
- **The operator**, who outranks the test in both directions — a boundary they call axiomatic is axiomatic, and one they send back gets decomposed whatever the test said.

`design.recursion_depth_limit` is the only one of these that does not route through somebody's judgment, which is why it is a hard stop rather than advice. It catches a runaway regardless of who assessed what.

#### What stops the recursion

Three mechanisms, in precedence order:

1. **The axiom test**, applied by the level above. Most boundaries pass within one or two levels. The design phase already produces components at a natural granularity, so this is refinement, not pulverisation.
2. **The depth bound.** `design.recursion_depth_limit`, default 3. Hitting it stops that branch and flags it for human review rather than continuing silently. Reaching it is diagnostic, not routine: a boundary that wants four levels is usually misspecified at the parent.
3. **The operator**, at any point, in either mode.

#### The two modes

`design.recursion` selects one. Both emit the same artifacts; they differ in who does the work and how much of it runs in parallel.

**Inline.** The main design thread handles each boundary in turn, one at a time, each producing its own sub-suite before the next begins. Lower coordination cost, no cross-agent consistency problem, and the whole recursion stays in one context where the parent design is already loaded. Right for a manageable number of boundaries; costs sequential time and context length.

**Delegated.** One sub-agent per boundary, each decomposing independently, with the main thread supplying guidance and verifying every result. Higher throughput on a large set. The cost is a verification obligation inline mode does not carry: sub-agents cannot see each other, so the main thread must check that their decompositions are consistent **with each other** and with the parent design, not merely individually sound. Two sub-agents can each return a defensible decomposition that name the same concept differently, or split a shared responsibility twice, or assume opposite sides of a convention the parent left implicit. Catching that is the main thread's job and it is not optional — it is the whole price of the mode.

#### What each level emits

| Artifact | Contents |
|---|---|
| Sub-spec | The boundary's internal architecture and mechanisms. Document 2, scoped to one component. |
| Sub-boundaries | The interfaces between the components it decomposes into. Phase 1 turns these into contracts exactly as it does top-level ones. |
| Axiom inventory | Every terminal boundary at this level, each with one sentence saying why it is terminal. |

An abbreviated suite is correct here. A sub-spec whose subject fits in a few hundred lines does not need its own scenarios or walkthrough: those validate a whole-system design against intent, and at this scale the parent's already do. What it does need is the mechanical validation of step 5 over its own content.

**CHL companions** are required for the sub-specs at the leaves, because those are what a worker will build from and the companion's job is to catch what its source got wrong. Optional at intermediate levels, which their own children supersede.

#### Where it re-enters the protocol

Each level is a design activity, so each level runs steps 4 and 5 over its own artifacts before the level above accepts it — cross-document consistency, then the mechanical checks, clean, before any wash.

The wash follows the mode. Inline: one cycle per decomposition, scoped to that level's artifacts. Delegated: each sub-agent washes its own decomposition, and the main thread washes the **composition** of all of them at the parent level. The composition is where cross-agent inconsistency lives and no child's cycle covers it. Governed by `wash.design`, as everything else in this phase is.

#### Relation to recursion elsewhere in the protocol

**`chunks.md` → Recursive chunks decomposes the build, not the design.** An assembled DAG splits into sub-chunks executed as sub-DAGs, with a frozen boundary contract as the recursion invariant. That recursion runs on a DAG that already exists; this one produces a deeper DAG for it to run on. They compose without either needing to know about the other, and a project that uses design recursion naturally yields chunks with sub-chunks that the existing execution machinery handles unmodified.

**"Black box" means two different things at the two phases, and both are correct.** Design recursion *opens* a box to give it internal structure. Execution-phase isolation *closes* it, so a worker sees its own contract and nothing else. Keep the two uses apart in writing — they do not conflict, but the shared phrase invites a reader to think they do.

**Hypergranularity is the property; this is the operation that produces it.** `chunks.md` → Why recursion resolves the granularity tension already carries the doctrine: coarse frozen boundaries buy parallelism, arbitrarily fine provisional contracts inside them buy diagnosis and reuse, and the expensive thing was never fine-grainedness but freezing. That argues for a finely composed structure without saying how one is arrived at. This step is how — and it is why the fineness costs little, since everything below a frozen boundary is provisional by construction.

### 7. Multi-model QA — optional

**Strictly optional, and not for most projects.** Raise it only where the project is high-priority or complex enough to be worth the cost. Do not offer it by default, and do not treat a project's ordinary importance to its owner as meeting the bar — every project matters to whoever asked for it, which is exactly why that cannot be the test.

Where it is warranted, put the suite in front of at least two reviewer models with different strengths:

- **Internal-consistency reviewer** — checks the spec against its own rules. Contradictions, stale text, broken cross-references, term drift.
- **Physical-feasibility reviewer** — checks the spec against reality. Does this actually work as described? Can you build it? Do the mechanisms collide?

Review → fix → re-review, until findings converge toward zero.

External review is more token-efficient than self-review in a long context window, which is the practical argument as much as the correctness one: a fresh reader with the suite and nothing else costs less and sees more than the same context re-reading itself. taskdagger has no built-in multi-model dispatch — the `deepseek-api` skill and the drone/pilot pattern are the usual plumbing.

### 8. Exit gate

When you believe the suite is complete, don't take your own word for it and don't hand the job to the user either.

Run a wash cycle — inward, over the whole suite against the decision checklist in step 2, until the machine says the window ran clean. See `wash.md`. Address what it surfaces. (Governed by `wash.design`, default on; there is rarely a good reason to turn it off, since nothing mechanical checks a design decision that was never made.)

Only then turn to the user, and bring them the specific decisions that genuinely need a human — not an open-ended sweep. Being asked "anything else?" over and over is the machine's job offloaded onto a person, and a person will answer "no, looks good" long before the question stops being productive. Where nothing specific remains, ask once:

"I think we've covered everything important. Is there anything else about this project that we haven't discussed, that you're unsure about, or that you think needs more thought?"

Continue until the user confirms nothing remains.

**Where `wash.design` is on, the wash must run clean before Phase 1 begins.** The suite is irreplaceable and everything downstream derives from it. Turning it off means entering DAG assembly on a suite nothing swept — occasionally the right call for a tiny or throwaway project, never the right call by accident.

## On disk

The suite must be on disk, not just in a conversation. Conversations are ephemeral; the suite must survive context loss.

```
design/
  mission_v0.4.2.md          mission_chl_v0.4.2.md
  spec_v0.4.2.md             spec_chl_v0.4.2.md
  scenarios_v0.4.2.md        scenarios_chl_v0.4.2.md
  walkthrough_v0.4.2.md      walkthrough_chl_v0.4.2.md

  <project>_v0.4.2.aimpack.txt
  archive/
```

Where step 6 ran, each decomposed boundary gets a directory carrying the same versioning convention, nested to mirror the recursion:

```
design/components/
  <boundary-id>/
    spec_v0.4.2.md           spec_chl_v0.4.2.md
    axioms_v0.4.2.md
    components/              # the next level down, same shape
```

Split the spec across several files under `design/` when the project is large or modular — updating one file without touching the others, and reducing the blast radius of a corrupted or lost file, are both worth the extra structure. A single `spec.md` is fine for a small, git-versioned project. Drag superseded versions into `design/archive/` before overwriting.

## Validating an existing suite

If the user arrives with design documents already written:

1. Read them fully
2. Identify which of the six documents exist and which are missing. A pre-existing "design spec" is usually document 2 alone
3. Check what exists against its Contains / Does-NOT / Rules above, and against Rule 1 and Rule 2 below
4. Look for: ambiguities, missing decisions, contradictions, implicit assumptions, incomplete interface definitions, unaddressed error cases
5. Write the missing documents. The mission is written first even when the spec already exists — if the spec turns out not to implement what the mission describes, that mismatch is the most valuable thing this phase will find
6. Run steps 4 through 8 in full

Do not proceed to DAG assembly on a flawed, incomplete, or absent design suite. This is not optional.

## The two rules

**Rule 1: Zero semantic loss.** Every decision made during the conversation must be present in the suite — primarily in the spec. No detail discussed and agreed upon may be omitted or summarised away. This applies suite-wide.

**Rule 2: Standalone reconstructability.** Anyone reading only the mission and the spec — with no access to the conversation, the user, or any other context — must be able to build exactly what the user intended. Precise and complete enough that a different AI, a different developer, or the same user returning months later could pick up from those two documents alone and produce the correct result. Scenarios, the walkthrough and the companions are aids: deliberately redundant, never additive. If reconstruction needs them, the spec is incomplete.

## Completion

The design phase is complete when:
- All six documents exist on disk, versioned and packaged
- The suite satisfies Rule 1 (zero semantic loss) and Rule 2 (standalone reconstructability)
- Cross-document consistency checks and every CHL integrity report are clean
- Multi-model QA, if it was used at all, has converged
- Design recursion, if it was used at all, has terminated: every leaf boundary is in an axiom inventory, and no branch was left sitting at the depth bound without human review
- The wash has run clean
- The user has confirmed it's complete

Transition signal: "The design suite is complete. Ready to move to DAG assembly?"
