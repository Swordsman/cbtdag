;; Manifest entry: skill/resilience.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/resilience.md")
(setv original-name "resilience.md")
(setv content-hash "0fb7fd02fe82")
(setv file-type "markdown")
(setv lines 38)

;; Purpose
(setv summary
  "How the skill evolves from failures. Principle: every individual failure
   becomes globally shared resilience when reported. Instructs both humans
   (note what broke + why, report via GitHub) and AI agents (help draft clear
   issues, mention spec gaps proactively). Adaptation axes: work order format
   (harness-agnostic), contract hashing (language-agnostic), phase routing
   (capability-detecting), reference specs (modular, independently versioned).")
(setv purpose "skill-metadata")

;; Structure
(setv sections
  [{"heading" "Principle"
    "level" 2
    "summary" "Individual failures → global resilience when reported"}
   {"heading" "When things break"
    "level" 2
    "summary" "Note what broke and why, report via GitHub. AI agents: help draft issues, mention gaps proactively."}
   {"heading" "When things change"
    "level" 2
    "summary" "Four adaptation axes: work order format, contract hashing, phase routing, reference specs"}
   {"heading" "How to suggest improvements"
    "level" 2
    "summary" "GitHub issues with tags: resilience, spec-gap, edge-case"}])

;; Connections
(setv consumes [])
(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "skill bundle contents"
    "binding" "ships as part of the installed skill"}])
(setv related
  [{"file" "skill/contributing.md"
    "what" "contribution guide"
    "binding" "contributing is the external channel; resilience is the internal evolution mechanism"}
   {"file" "skill/references/aar.md"
    "what" "after-action report schemas"
    "binding" "AARs are the structured form of the failure data resilience.md asks users to report"}])

;; Tags
(setv tags ["skill-metadata" "resilience" "evolution" "failure-reporting"])

;; Notes
(setv notes [])
