;; Manifest entry: skill/references/build_briefing.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/build_briefing.md")
(setv original-name "build_briefing.md")
(setv content-hash "c7fb0bc4e57e")
(setv file-type "markdown")
(setv lines 30)

;; Purpose
(setv summary
  "Pre-execution user briefing protocol. Before dispatching workers, present the
   gameplan (worker count, waves/batches, cost profile, noteworthy jobs by
   category: milestone/large/unusual/bottleneck/skippable) and collect input
   (pause points, conditions/constraints, external environments, comm channel).
   No human time estimates — AI time has no correlation. Then dispatch.")
(setv purpose "executable-instruction")
(setv phase "2")
(setv role "executor")

;; Structure
(setv sections
  [{"heading" "Present the gameplan"
    "level" 2
    "summary" "Worker count, waves, cost profile, noteworthy jobs table (5 categories)"}
   {"heading" "Collect input before kicking off"
    "level" 2
    "summary" "Four items: pause points, conditions/constraints, external environments, comm channel"}])

;; Connections
(setv consumes
  [{"file" "skill/references/distributed_execution.md"
    "what" "cross-environment worker dispatch"
    "binding" "if external environments are needed, load distributed_execution.md before dispatch"}])

(setv consumed-by
  [{"file" "skill/references/executor.md"
    "what" "execution protocol"
    "binding" "executor references build briefing as pre-execution step"}
   {"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes pre-build briefing here"}])

(setv related [])

;; Tags
(setv tags ["phase-2" "executor" "briefing" "user-interaction"
            "cost-profile" "dispatch-planning"])

;; Notes
(setv notes
  ["Load when: about to start a build (Phase 2), or resuming after a significant pause."
   "The comm channel question is designed to fold naturally into planning — "
   "'assume the user wants one; they will say if not.'"])
