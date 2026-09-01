;; Manifest entry: skill/references/parallelism.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/parallelism.md")
(setv original-name "parallelism.md")
(setv content-hash "ccd0dac0264e")
(setv file-type "markdown")
(setv lines 28)

;; Purpose
(setv summary
  "What parallelizes and what serializes, and why. Two false blockers already
   solved: live dataflow (stubs from frozen contracts) and unknown interfaces
   (contract freezing). Eight real constraints in a table: specification precedes
   freezing, fixtures need known answers, integration is inherently after, shared
   mutable resources, semantic conventions precede dispatch, human gates,
   concurrency/rate limits, contract width. Framing: Phase 1 (specification) is
   cheap sequential cost paying for large parallel Phase 2. Amdahl still applies;
   the design moves the serial fraction to the cheapest possible place.")
(setv purpose "executable-instruction")
(setv role "reference")

;; Structure
(setv sections
  [{"heading" "What already parallelizes (don't re-derive this)"
    "level" 2
    "summary" "Two false blockers: live dataflow (solved by stubs) and unknown interfaces (solved by contract freezing)"}
   {"heading" "The real constraints"
    "level" 2
    "summary" "Eight-row table: spec→freeze, fixtures, integration, shared resources, conventions, human gates, rate limits, contract width"}
   {"heading" "The framing"
    "level" 2
    "summary" "Phase 1 is cheap sequential; Phase 2 is large parallel. Serial fraction moved to cheapest place."}])

;; Connections
(setv consumes
  [{"file" "skill/references/design_phase.md"
    "what" "semantic conventions precede dispatch"
    "binding" "conventions constraint references design_phase.md as where conventions are declared"}
   {"file" "skill/references/chunks.md"
    "what" "quality metric for chunk boundaries"
    "binding" "contract width constraint says dense cores should merge into one chunk"}
   {"file" "skill/SKILL.md"
    "what" "granularity rule"
    "binding" "contract width references the granularity rule from SKILL.md"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes parallelism questions here"}])

(setv related
  [{"file" "skill/references/executor.md"
    "what" "parallel build dispatch"
    "binding" "executor implements the parallel dispatch this document constrains"}
   {"file" "skill/references/state.md"
    "what" "readiness predicates"
    "binding" "parallel_ready, sequential_ready, hybrid — the state queries that implement these constraints"}])

;; Tags
(setv tags ["parallelism" "constraints" "stubs" "contract-freezing"
            "amdahl" "serial-fraction" "reference"])

;; Notes
(setv notes
  ["Load when: someone asks why a task can't run in parallel, why contracts "
   "don't fully parallelize everything, or how to unblock more parallelism."])
