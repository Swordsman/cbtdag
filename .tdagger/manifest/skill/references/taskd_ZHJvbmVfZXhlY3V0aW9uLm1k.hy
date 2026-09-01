;; Manifest entry: skill/references/drone_execution.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/drone_execution.md")
(setv original-name "drone_execution.md")
(setv content-hash "a3bcb5dc5493")
(setv file-type "markdown")
(setv lines 41)

;; Purpose
(setv summary
  "External-model delegation pattern. Drone (external model) generates
   implementation while pilot (Claude worker) drives it and writes tests
   independently. Two motives: adversarial verification and cost (generation
   moves off primary quota). Three dispatch requirements from real operational
   failure: foreground calls with explicit timeout, heredoc request bodies
   (shell inlining mangles), pilot withholds its test suite from drone.
   Selection criteria: heavy generation + objective fixtures, quota pressure,
   but NOT subtle contract judgment (cheaper model handles worst).")
(setv purpose "executable-instruction")
(setv role "executor")

;; Structure
(setv sections
  [{"heading" "Roles"
    "level" 2
    "summary" "worker/pilot/drone terminology table. A pilot IS a worker."}
   {"heading" "Dispatch mechanics"
    "level" 2
    "summary" "Three requirements from real failure: foreground+timeout, heredoc bodies, withhold test suite"}
   {"heading" "Failure handling"
    "level" 2
    "summary" "Pilot owns retry, bounded by manifest max_rounds_per_task. Wash token budget backstops runaway."}
   {"heading" "Accounting"
    "level" 2
    "summary" "Record mode:drone and round-trip counts. Invisibility is the recurring defect."}
   {"heading" "When to reach for a pilot"
    "level" 2
    "summary" "Heavy generation + objective fixtures, quota pressure. NOT subtle judgment tasks."}
   {"heading" "Relationship to adversarial verification"
    "level" 2
    "summary" "Drone execution is one way; adversarial verification is the general principle (works with two Claude workers too)."}])

;; Connections
(setv consumes
  [{"file" "skill/references/executor.md"
    "what" "adversarial verification section"
    "binding" "drone execution is a specialization of adversarial verification"}
   {"file" "skill/references/manifest.md"
    "what" "drone.providers.*.max_rounds_per_task"
    "binding" "manifest configures retry bounds for drone round-trips"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes drone/pilot questions here"}])

(setv related
  [{"file" "skill/references/worker_autonomy.md"
    "what" "black-box isolation"
    "binding" "a pilot is a worker and follows the same autonomy doctrine"}
   {"file" "skill/references/distributed_execution.md"
    "what" "cross-environment dispatch"
    "binding" "drones are reached over API, potentially in different environments"}])

;; Tags
(setv tags ["executor" "drone" "pilot" "adversarial-verification"
            "external-model" "cost-optimization" "quota"])

;; Notes
(setv notes
  ["All three dispatch mechanics requirements trace to a real operational failure "
   "from the Dragonglass build."
   "Quota context: 31 workers projected ~4.65B tokens; three quota exhaustion "
   "events happened even WITH drone offloading."])
