# Design Phase Protocol

## Purpose

Produce a design spec: a complete, standalone prose document capturing every architectural and functional decision for the project. The design spec is the irreplaceable source of truth from which everything else (dag.json, contracts, work orders) derives.

This phase is mandatory. Skipping it or rushing it virtually guarantees failure downstream. An hour of thorough design saves weeks or months of debugging, rework, and abandoned projects.

## Role

This phase requires a Type 1 (user-facing) AI. The AI talks through the entire project with the user. The harness doesn't matter — this conversation can happen in any AI system, and the output (text files on disk) is portable to any other system for subsequent phases.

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
- External dependencies: what third-party services, libraries, APIs are involved
- Error handling: what fails, how it's detected, how it's recovered
- Security: authentication, authorization, data protection, trust boundaries
- Configuration: what's configurable, what's hardcoded, what varies by environment
- Testing strategy: what's tested, how, at what granularity
- Deployment: where it runs, how it's deployed, what infrastructure
- Scope boundaries: what's explicitly out of scope for this project
- **Semantic conventions**: explicit declarations of every domain interpretation that could plausibly be read two ways. Units and their bases. Sign conventions, polarity, orientation (which way is north/up/positive/clockwise). Coordinate systems and origins. Index bases (0 vs 1). Timezone and encoding assumptions. Null/empty/missing distinctions. Ordering guarantees. Any term of art whose meaning varies by field or context. These are the most dangerous decisions to leave implicit: two workers can each build something internally valid and mutually incompatible, with every interface check passing, because both interpretations are self-consistent. Ambiguity that survives the design phase becomes stealth anti-symmetry at integration. When in doubt whether a convention needs declaring: declare it.

### 3. Confirm completeness

When you believe all important decisions have been made, don't take your own word
for it and don't hand the job to the user either.

Run a wash cycle first — inward, against the decision checklist above, until the
machine says the window ran clean. See `wash.md`. Address what it surfaces.
(Governed by `wash.design`, default on; there is rarely a good reason to turn it
off, since nothing mechanical checks a spec.)

Only then turn to the user, and bring them the specific decisions that genuinely
need a human — not an open-ended sweep. Being asked "anything else?" over and over
is the machine's job offloaded onto a person, and a person will answer "no, looks
good" long before the question stops being productive. Where nothing specific
remains, ask once:

"I think we've covered everything important. Is there anything else about this project that we haven't discussed, that you're unsure about, or that you think needs more thought?"

Continue until the user confirms nothing remains.

**Where `wash.design` is on, the wash must run clean before Phase 1 begins.** The
spec is irreplaceable and everything downstream derives from it. Turning it off
means entering DAG assembly on a spec nothing swept — occasionally the right call
for a tiny or throwaway project, never the right call by accident.

### 4. Write the design spec

Produce the spec as markdown. The spec must satisfy two rules:

**Rule 1: Zero semantic loss.** Every decision made during the conversation must be present in the spec. No detail discussed and agreed upon may be omitted or summarized away.

**Rule 2: Standalone reconstructability.** Anyone reading only the design spec — with no access to the conversation, the user, or any other context — must be able to build exactly what the user intended. The spec must be precise and complete enough that a different AI, a different developer, or the same user returning months later could pick up from the spec alone and produce the correct result.

### Structure

The spec is primarily prose via markdown. It can include code snippets, diagrams (mermaid preferred), data schemas, API sketches — whatever communicates the design most clearly. There's no rigid template; structure should emerge from the project's actual shape.

Recommended sections (adapt freely):
- Project overview and goals
- Architecture decisions (with rationale)
- Semantic conventions (units, signs, orientations, coordinate systems, index bases — one authoritative section all downstream phases reference)
- Component descriptions
- Interface definitions
- Data model
- External dependencies and integration points
- Error handling and edge cases
- Out-of-scope items
- Open questions (if any remain — ideally none)

### File vs. folder

- **Single file**: acceptable if the project is git-versioned AND the project isn't large or complex
- **Spec folder**: preferred for complex or modular projects. Benefits:
  - Update one spec file without touching others
  - Split surface area reduces risk from file corruption/loss
  - Use `design/archive/` subfolder for iteration history (drag old versions in before overwriting)

### 5. Write to disk

Save the spec to the project directory. Conventional locations:
- `design/spec.md` (single file)
- `design/` folder with component-specific files
- `design/archive/` for previous iterations

The spec must be on disk, not just in a conversation. Conversations are ephemeral; the spec must survive context loss.

## Validating an existing spec

If the user arrives with a pre-existing design spec:

1. Read it fully
2. Check against Rule 1 and Rule 2
3. Look for: ambiguities, missing decisions, contradictions, implicit assumptions, incomplete interface definitions, unaddressed error cases
4. If issues found: discuss with user, resolve, update spec
5. If spec is solid: confirm and proceed to Phase 1

Do not proceed to DAG assembly on a flawed, incomplete, or absent design spec. This is not optional.

## Completion

The design phase is complete when:
- The design spec exists on disk
- It satisfies Rule 1 (zero semantic loss) and Rule 2 (standalone reconstructability)
- The user has confirmed it's complete
- You've reviewed it and found no significant gaps

Transition signal: "The design spec is complete. Ready to move to DAG assembly?"
