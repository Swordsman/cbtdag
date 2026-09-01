;; Manifest entry: agenda/to-consider/knowledgebase-mechanism.md
;; Generated: 2026-09-01T11:34:51.376118+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "agenda/to-consider/knowledgebase-mechanism.md")
(setv original-name "knowledgebase-mechanism.md")
(setv content-hash "47454e51a3c2")
(setv file-type "markdown")
(setv lines 68)

;; Purpose
(setv summary
  "Cross-session knowledgebase — intent settled, mechanism undecided. Key
   insight: similarity-retrieved findings injected into wash context SUPPRESS
   the sweep where they were meant to sharpen it (wash aims away from what is
   already surfaced). Therefore the KB must compile into mechanical detectors
   or gate questions that run BEFORE the wash, clearing ground rather than
   describing it. Shape: raw finding → shape → detector (if mechanizable) or
   gate question (if not). defect-shapes.md S1-S9 is the prototype.")
(setv purpose "work-item")
(setv state "to-consider")

;; Structure
(setv sections
  [{"heading" "What is settled"
    "level" 2
    "summary" "Type 0 quote establishing intent; fallback (.after-action-reports/) already built"}
   {"heading" "Why this is not yet a work order"
    "level" 2
    "summary" "The obvious implementation (similarity-retrieved corpus) is wrong — the AAR corpus proves it"}
   {"heading" "Open questions"
    "level" 2
    "summary" "Storage/retrieval surface, promotion pipeline, survivorship bias, slot B (rejected findings), scope (per-repo vs cross-project)"}
   {"heading" "What would move this to todo/"
    "level" 2
    "summary" "A decision on the query surface — what consumes the KB and at which gate"}
   {"heading" "Related"
    "level" 2
    "summary" "WO-05 covers within-project wash record consumption; this is the cross-project layer"}])

;; Connections
(setv consumes
  [{"file" "skill/references/wash.md"
    "what" "wash prompt, sweep doctrine, finding categorization"
    "binding" "KB findings must not enter wash context — they compile into pre-wash checks"}
   {"file" "references/aar__dragonglass-poc-20260804/defect-shapes.md"
    "what" "S1-S9 defect shape catalog"
    "binding" "prototype of the finding→shape→detector pipeline this item proposes"}
   {"file" "references/aar__dragonglass-poc-20260804/wash-analysis.md"
    "what" "evidence that retrieved findings suppress sweep"
    "binding" "the AAR corpus is the case study proving the obvious implementation wrong"}])

(setv consumed-by [])

(setv related
  [{"file" "agenda/done/WO-05-wash-record-consumption.md"
    "what" "within-project wash record consumption"
    "binding" "this item is the cross-project layer sitting on top of WO-05"}
   {"file" "skill/references/aar.md"
    "what" "after-action report schemas"
    "binding" "KB would consume AAR findings as raw input"}])

;; Tags
(setv tags ["to-consider" "knowledgebase" "wash" "cross-session"
            "defect-shapes" "mechanical-detection"])

;; Notes
(setv notes
  ["Blocked on: deciding the query surface (what consumes KB, at which gate)."
   "WO-05 must prove the schema on one real dataset before this starts."
   "The manifest system (.tdagger/manifest/) partially addresses the file-index "
   "aspect but does not address the defect-learning pipeline this item describes."])
