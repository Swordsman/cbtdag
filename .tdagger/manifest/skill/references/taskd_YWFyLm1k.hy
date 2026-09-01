;; Manifest entry: skill/references/aar.md
;; Generated: 2026-09-01T11:39:05.458120+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/aar.md")
(setv original-name "aar.md")
(setv content-hash "0a3534e19b37")
(setv file-type "markdown")
(setv lines 164)

;; Purpose
(setv summary
  "After-action report schemas. Core insight: failed and abandoned projects contain
   the most valuable learning but are least likely to get retrospective analysis.
   Generate reports incrementally so insights survive even when 'after' never arrives.
   Four report types: session (frequent, at session boundaries), milestone (periodic,
   at chunk verification / queue completion / percentage thresholds), failure
   (event-driven, with root cause hypothesis and blast radius), completion (final,
   with contract accuracy, parallelism achieved, stub accuracy, semantic alignment
   retrospective). Five taskdagger-specific metrics: contract accuracy, chunk quality
   retrospective, parallelism achieved, contract compilation cost, stub accuracy.
   Wash records section: per-cycle data in .taskdagger/wash/, currently unread —
   pass counts, A:B:C ratios, restatement flags, slot C carry-over.")
(setv purpose "executable-instruction")
(setv role "executor")

;; Structure
(setv sections
  [{"heading" "Report types"
    "level" 2
    "summary" "Four types with full JSON schemas"}
   {"heading" "Session report (frequent)"
    "level" 3
    "summary" "At session boundaries. Tasks attempted/completed/failed, contract events, observations, carry forward."}
   {"heading" "Milestone report (periodic)"
    "level" 3
    "summary" "At chunk verification / queue completion / 25-50-75%. Progress, contract accuracy, parallelism snapshot, chunk quality vs reality."}
   {"heading" "Failure report (event-driven)"
    "level" 3
    "summary" "Four failure types: task, chunk verification, contract drift, semantic misalignment. Root cause hypothesis, blast radius, recovery path, prevention."}
   {"heading" "Project completion report"
    "level" 3
    "summary" "Final report. Contract accuracy score, chunk quality retrospective, parallelism achieved, stub accuracy, verification coverage, semantic alignment retrospective."}
   {"heading" "taskdagger-specific metrics (beyond tdag)"
    "level" 2
    "summary" "Five metrics table: contract accuracy, chunk quality, parallelism, compilation cost, stub accuracy."}
   {"heading" "Design principles"
    "level" 2
    "summary" "Capture early/often, non-interfering, structured for aggregation, context-preserving."}
   {"heading" "Wash records"
    "level" 2
    "summary" "Per-cycle data in .taskdagger/wash/. Pass counts, yield shapes, A:B:C ratios, restatement flags, slot C carry-over. Currently unread."}])

;; Connections
(setv consumes
  [{"file" "skill/references/chunks.md"
    "what" "quality metric"
    "binding" "completion report compares predicted quality_metric against actual blast radius"}
   {"file" "skill/references/contracts.md"
    "what" "contract lifecycle"
    "binding" "reports track frozen/broken/revised contracts"}
   {"file" "skill/references/wash.md"
    "what" "wash slot categorization (A/B/C)"
    "binding" "wash records section references slot semantics"}])

(setv consumed-by
  [{"file" "skill/references/executor.md"
    "what" "execution protocol"
    "binding" "executor generates session/milestone/failure reports per these schemas"}
   {"file" "skill/references/worker_autonomy.md"
    "what" "failure diagnosis"
    "binding" "contract faults logged as failure reports"}
   {"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes AAR questions here"}])

(setv related
  [{"file" "references/aar__dragonglass-poc-20260804/"
    "what" "the only real AAR dataset"
    "binding" "Dragonglass PoC AAR is the only measured evidence applying these schemas"}
   {"file" "agenda/to-consider/knowledgebase-mechanism.md"
    "what" "cross-session KB"
    "binding" "KB would consume AAR findings as raw input for detector compilation"}
   {"file" "skill/resilience.md"
    "what" "how the skill evolves"
    "binding" "AARs are the structured form of what resilience.md asks users to report"}])

;; Tags
(setv tags ["aar" "reports" "learning" "failure-analysis" "wash-records"
            "contract-accuracy" "parallelism" "stub-accuracy" "metrics"])

;; Notes
(setv notes
  ["Wash records are the only measured data the system produces about its own gates."
   "Nothing reads them yet — they are waiting for WO-05 or the KB mechanism."
   "Slot C carry-over is the natural queue for post-wash review by fresh agent/human."
   "'Claim outliving its basis' was a recurring finding during this system's own construction."])
