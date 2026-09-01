;; Manifest entry: skill/README.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/README.md")
(setv original-name "README.md")
(setv content-hash "986e4ee9dd30")
(setv file-type "markdown")
(setv lines 50)

;; Purpose
(setv summary
  "User-facing skill description. Explains what taskdagger does (decomposes
   projects into parallel-ready task graphs with frozen interface contracts),
   the four-phase flow (design → DAG assembly → execution → verification),
   the key insight (contract freezing replaces dependency completion as readiness
   gate), and the wash mechanism (repeated structured sweep, external stop
   decision). Operator documentation for wash lives on gh-pages, explicitly
   NOT for agents to read during a wash — observed degradation when they do.")
(setv purpose "skill-metadata")

;; Structure
(setv sections
  [{"heading" "What this is"
    "level" 2
    "summary" "AI agent skill for contract-based parallel task decomposition"}
   {"heading" "How it works"
    "level" 2
    "summary" "Four phases: design, DAG assembly, execution, verification. Each ends with a wash."}
   {"heading" "Key insight"
    "level" 2
    "summary" "Contract freezing replaces dependency completion as readiness gate — parallel build from interface agreement"}
   {"heading" "Getting started"
    "level" 2
    "summary" "Add skill, say 'I have a project I want to plan and build'"}
   {"heading" "For operators"
    "level" 2
    "summary" "Operator docs on gh-pages. Agents must NOT read during wash — observed degradation. wash.md has what agents need."}])

;; Connections
(setv consumes [])
(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "skill entry point"
    "binding" "SKILL.md is the agent-facing router; README.md is the human-facing description"}])
(setv related
  [{"file" "skill/references/wash.md"
    "what" "wash prompt and doctrine"
    "binding" "README says agents need wash.md, not the operator docs"}
   {"file" "skill/contributing.md"
    "what" "contribution guide"
    "binding" "README links to contributing.md"}])

;; Tags
(setv tags ["skill-metadata" "readme" "user-facing" "description"])

;; Notes
(setv notes
  ["The 'For operators' section contains a deliberate agent-deterrent: explaining "
   "WHY reading operator docs during a wash degrades performance, with an observed "
   "quote from an agent that did it."])
