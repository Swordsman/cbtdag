;; Manifest entry: skill/references/design_suite_chl.md
;; Generated: 2026-09-01T11:40:37.981124+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/design_suite_chl.md")
(setv original-name "design_suite_chl.md")
(setv content-hash "9999adecc47a")
(setv file-type "markdown")
(setv lines 183)

;; Purpose
(setv summary
  "CHL (Curry-Howard-Lambek) structural companions — formal-logic companion to
   each prose document in the design suite. One per document (mission, spec,
   scenarios, walkthrough = four total). Two constraints from Lambek calculus:
   no unsafe references (every term defined and consumed), non-commutative
   sequencing (reference only prior definitions, or explicit forward refs ↗).
   Node model: (node ID :cat CATEGORY :term SYMBOL :gloss CONSTRAINED :tags).
   13 categories, 12 tag types. Dependencies live in adjacency matrices (not
   per-node lists) — each edge stated exactly once. Gloss grammar is fixed
   (VERB OBJECT QUALIFIER*) — anything unrepresentable signals source ambiguity.
   Integrity report: 4 must-be-zero counts (unsafe refs, orphans, circular deps,
   grammar violations), computed not estimated. Walkthrough companions add
   CORRESPONDS-TO and VALIDATES. Non-normative — nothing downstream depends on them.")
(setv purpose "executable-instruction")
(setv phase "0")
(setv role "designer")

;; Structure
(setv sections
  [{"heading" "Why bother"
    "level" 2
    "summary" "Give every statement an address, type, and dependency edge. Turns reader-questions into script-questions."}
   {"heading" "The node model"
    "level" 2
    "summary" "Node with ID, :cat (13 categories), :term (canonical name), :gloss (constrained), :tags (12 types)"}
   {"heading" "DEFINES, REQUIRES, REFERENCED-BY"
    "level" 2
    "summary" "Like imports in code. DEFINES = introduces term. REQUIRES = depends on prior terms. REFERENCED-BY = reverse of REQUIRES."}
   {"heading" "Dependencies live in matrices, not in nodes"
    "level" 2
    "summary" "Adjacency matrices state each edge exactly once. Earlier format with per-node lists drifted. Symbols: ● structural, ○ reference, . none, ↗ forward."}
   {"heading" "The gloss grammar"
    "level" 2
    "summary" "Fixed grammar: VERB OBJECT [QUALIFIER]*. 20 verbs, qualifiers with via/for/when/unless/from/to/within/at. Not free-form prose."}
   {"heading" "Integrity report"
    "level" 2
    "summary" "Four pass/fail counts (all must be 0), forward ref list, coverage lines. COMPUTE, do not estimate."}
   {"heading" "Walkthrough companions"
    "level" 2
    "summary" "Extra fields: CORRESPONDS-TO (spec section), VALIDATES (consistency between walkthrough and spec). Coverage gap = spec node with no walkthrough node."}
   {"heading" "Rules"
    "level" 2
    "summary" "8 rules: terms defined, no orphans, forward flow, no cycles, grammar, fix source not companion, IDs match sections, re-validate on change."}
   {"heading" "Where this sits in Phase 0"
    "level" 2
    "summary" "Written after prose, before exit gate. Integrity reports part of mechanical validation before wash. design_suite_check.py computes all counts. Non-normative."}])

;; Connections
(setv consumes
  [{"file" "skill/references/design_phase.md"
    "what" "Phase 0 steps 4 and 5"
    "binding" "companions are written at step 4, integrity checked before wash at step 5"}])

(setv consumed-by
  [{"file" "skill/references/design_suite_check.py"
    "what" "automated integrity checker"
    "binding" "design_suite_check.py computes every count in the integrity report"}
   {"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes CHL questions here"}])

(setv related
  [{"file" "design/12-contract-hierarchy-and-sexprs.md"
    "what" "contract hierarchy design"
    "binding" "the s-expression notation in CHLs parallels the contract s-expression grammar"}
   {"file" "design/13-contract-sexpr-spec.md"
    "what" "contract s-expression grammar"
    "binding" "both use s-expressions but for different purposes: CHL for formal companions, design/13 for contracts"}])

;; Invariants
(setv invariants
  ["every term used must be defined by a node"
   "every defined term must be consumed — no orphans (except root-tagged apex)"
   "dependencies flow forward — backward references marked ↗ and must resolve"
   "no circular dependencies"
   "glosses conform to fixed grammar — not free-form prose"
   "if companion cannot represent a source claim, source has ambiguity — fix source, not companion"
   "node IDs match source document section numbering"
   "integrity report is COMPUTED, not estimated"
   "companions are non-normative — nothing downstream depends on them"])

;; Tags
(setv tags ["phase-0" "design-suite" "CHL" "formal-companion"
            "Curry-Howard-Lambek" "adjacency-matrix" "gloss-grammar"
            "integrity-report" "non-normative"])

;; Notes
(setv notes
  ["Named for the Curry-Howard-Lambek correspondence."
   "The gloss grammar constraint is the key insight: anything you cannot say "
   "in the grammar signals a source document problem, not a grammar limitation."
   "design_suite_check.py automates all integrity counts — never hand-tally."])
