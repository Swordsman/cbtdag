;; Manifest entry: agenda/to-consider/repo-state-convention.md
;; Generated: 2026-09-01T11:34:51.376118+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "agenda/to-consider/repo-state-convention.md")
(setv original-name "repo-state-convention.md")
(setv content-hash "a0e00cf5dbcb")
(setv file-type "markdown")
(setv lines 121)

;; Purpose
(setv summary
  "Generalizing the agenda/ directory-as-state system as a standard convention
   for any repo worked by disposable sessions, plus a workspace setup script.
   Explicitly NOT taskdagger — should be its own small skill. Bootstrap-from-
   history is strongest part but most dangerous (inferred state looks
   authoritative). Key constraints: inferred items land in to-consider/ marked
   inferred, NEVER done/ (wrong done/ = work silently skipped = worst failure),
   never todo/ without human confirmation. Script does structural checks, emits
   list needing judgment rather than attempting judgment itself.")
(setv purpose "work-item")
(setv state "to-consider")

;; Structure
(setv sections
  [{"heading" "The proposal"
    "level" 2
    "summary" "Standard state-tracking dir + workspace setup script: verify CLAUDE.md, survey docs, bootstrap tracking, check state vs handoffs, record failures"}
   {"heading" "What is clearly right"
    "level" 2
    "summary" "Directory-as-state generalizes; bootstrap-from-history is strongest; checking tree vs handoff claims automates the dragonglass/README.md failure"}
   {"heading" "Objection: do not mix state buckets with content-type buckets"
    "level" 2
    "summary" "meta-fails/, advice/, etc. break the single-axis invariant. Two orthogonal axes: state (directory) × kind (tag/prefix). important-warnings/ specifically should not exist — a warning in a subdirectory is invisible (WO-14 lesson)."}
   {"heading" "Hazard: bootstrap manufacturing confident state"
    "level" 2
    "summary" "Agent inferring state from commits produces authoritative-looking unverified claims. Bounds: inferred → to-consider/ marked inferred, never done/, never todo/ without confirmation, record evidence per item."}
   {"heading" "Division of labour: script mechanical, agent judgmental"
    "level" 2
    "summary" "Script checks: dir exists, CLAUDE.md has block, stale doing/, paths resolve, done/ still referenced as pending. Agent checks: handoff claims vs reality."}
   {"heading" "Where this belongs"
    "level" 2
    "summary" "Not in taskdagger. Own small skill + setup script. taskdagger recommends it (WO-19)."}
   {"heading" "Open questions"
    "level" 2
    "summary" "Bucket set complete? Where do non-item logs live? Script behavior on non-conformance? Cross-repo consistency? Harness interaction?"}
   {"heading" "What would move this to todo/"
    "level" 2
    "summary" "Decision on bucket set and where convention lives."}])

;; Connections
(setv consumes
  [{"file" "agenda/README.md"
    "what" "the directory-as-state system being generalized"
    "binding" "this proposal extracts agenda/'s pattern into a reusable convention"}])

(setv consumed-by [])

(setv related
  [{"file" "agenda/done/WO-14-preserve-aar-corpus.md"
    "what" "AAR visibility lesson"
    "binding" "important-warnings/ objection cites WO-14: a warning in a subdirectory is invisible"}
   {"file" "agenda/done/WO-19-session-handoff-policy.md"
    "what" "session handoff — recommends directory form"
    "binding" "WO-19 asks whether skill should recommend directory over single handoff file (Type 0 confirmed yes)"}
   {"file" "CLAUDE.md"
    "what" "session orientation rules 1-6"
    "binding" "the rules this convention would standardize across repos"}])

;; Invariants
(setv invariants
  ["inferred items land in to-consider/ marked inferred — never done/ or todo/"
   "a wrong done/ entry means work silently skipped — worst available failure"
   "two orthogonal axes: state (directory) vs kind (tag) — never mixed"
   "script does structural checks and emits judgment list — never attempts judgment"])

;; Tags
(setv tags ["to-consider" "repo-convention" "not-taskdagger"
            "directory-as-state" "workspace-setup" "bootstrap"])

;; Notes
(setv notes
  ["Explicitly scoped as NOT part of taskdagger — would be its own skill."
   "Blocked on: bucket set decision and where the convention lives."
   "The manifest system (.tdagger/manifest/) is complementary but different: "
   "manifest tracks file metadata, this tracks work-item state."])
