;; Manifest entry: skill/references/dependency_analysis.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/dependency_analysis.md")
(setv original-name "dependency_analysis.md")
(setv content-hash "1e5c1924c2b0")
(setv file-type "markdown")
(setv lines 43)

;; Purpose
(setv summary
  "Optional Phase 1.5 between DAG generation and execution. Identifies external
   libraries that simplify implementation with contract-aware recommendations.
   Five-step process per task: candidate libraries, contract alignment, stub
   generation support, fixture support, record as dependency_hints. Three
   taskdagger-specific categories: contract-native types (Zod/pydantic),
   stub generators (msw/polly), contract enforcement (pytest/vitest). Output
   is advisory EXCEPT the runtime dependency closure, which MUST name the task
   that owns the manifest/lockfile declaration. Optional: mechanical chunk
   boundary proposal via community detection / min-cut on task graph.")
(setv purpose "executable-instruction")
(setv phase "1.5")
(setv role "orchestrator")

;; Structure
(setv sections
  [{"heading" "When to use"
    "level" 2
    "summary" "Before first execution, unfamiliar domains, or when libraries could serve as contract types"}
   {"heading" "Process"
    "level" 2
    "summary" "Five steps: candidate libraries, contract alignment, stub gen, fixture support, record hints"}
   {"heading" "taskdagger-specific additions over tdag"
    "level" 2
    "summary" "Three categories table: contract-native types, stub generators, contract enforcement"}
   {"heading" "Output"
    "level" 2
    "summary" "Advisory except runtime dependency closure — must name owning task. No tooling specification."}
   {"heading" "Key principle"
    "level" 2
    "summary" "DAG remains environment-agnostic. Library choices are late-bound and per-environment."}
   {"heading" "Optional: mechanical chunk boundary proposal"
    "level" 2
    "summary" "Community detection / min-cut using chunks.md quality metric. Proposals for user confirmation, not final."}])

;; Connections
(setv consumes
  [{"file" "skill/references/chunks.md"
    "what" "quality metric for chunk boundaries"
    "binding" "optional chunk boundary proposal uses chunks.md quality metric as objective function"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes dependency analysis questions here"}])

(setv related
  [{"file" "skill/references/contracts.md"
    "what" "contract definitions"
    "binding" "libraries recommended for contract alignment — types that double as contract definitions"}])

;; Tags
(setv tags ["optional" "phase-1.5" "dependency-analysis" "libraries"
            "contract-native-types" "environment-agnostic" "chunk-boundaries"])

;; Notes
(setv notes
  ["Optional step — not required for every build."
   "Key non-advisory output: runtime dependency closure with owning task named. "
   "Recommending libraries without assigning declaration ownership leaves project unbuildable."])
