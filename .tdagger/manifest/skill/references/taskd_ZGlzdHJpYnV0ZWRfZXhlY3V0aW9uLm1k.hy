;; Manifest entry: skill/references/distributed_execution.md
;; Generated: 2026-09-01T11:39:05.458120+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/distributed_execution.md")
(setv original-name "distributed_execution.md")
(setv content-hash "cf9479157ed9")
(setv file-type "markdown")
(setv lines 81)

;; Purpose
(setv summary
  "Cross-environment worker dispatch protocol. Three requirements before dispatch:
   completion signaling, deliverable transfer, comm channel (set up proactively).
   Environment intake table (browser AI, code harness, local GPU, cloud, Android).
   Skill availability check for remote envs — work orders must be truly self-contained
   if skill absent. Transfer mechanics for upload-restricted platforms: MIME multipart
   in .txt, no base64 unless binary, NEVER compression. Lost-worker detection via
   dispatch timestamp + expected completion window + last signal. Washing across
   environments: send washing_machine.py, set TASKDAGGER_WASH_DIR and TASKDAGGER_WASH_ID,
   wash record is part of work product.")
(setv purpose "executable-instruction")
(setv role "executor")

;; Structure
(setv sections
  [{"heading" "The three requirements"
    "level" 2
    "summary" "Completion signaling, deliverable transfer, comm channel. Resolve BEFORE dispatch."}
   {"heading" "Environment intake"
    "level" 2
    "summary" "Five-row table: browser AI, code harness, local GPU, cloud, Android. Capabilities shape everything."}
   {"heading" "Skill availability and self-containment"
    "level" 2
    "summary" "Check skill presence. If absent, verify work orders truly self-contained."}
   {"heading" "Transfer mechanics (upload-restricted platforms)"
    "level" 2
    "summary" "MIME multipart in .txt. No base64 unless binary. NEVER compression (saves ~2%, costs readability)."}
   {"heading" "Lost-worker detection"
    "level" 2
    "summary" "Dispatch timestamp + expected window + last signal. Past window with no signal = presumed lost."}
   {"heading" "Future consideration"
    "level" 2
    "summary" "Companion MCP server (signaling+transfer+comm as tools) would collapse most of this into config."}
   {"heading" "Washing across environments"
    "level" 2
    "summary" "Send washing_machine.py, set TASKDAGGER_WASH_DIR and WASH_ID, wash record travels with work product."}])

;; Connections
(setv consumes
  [{"file" "skill/references/executor.md"
    "what" "durability section — unreported worker recovery"
    "binding" "lost worker recovery uses executor's re-dispatch against same work order"}
   {"file" "skill/references/washing_machine.py"
    "what" "wash cycle machinery"
    "binding" "must be sent to remote environment if skill not installed there"}])

(setv consumed-by
  [{"file" "skill/references/executor.md"
    "what" "execution protocol"
    "binding" "executor's dispatch extends to remote environments via this protocol"}
   {"file" "skill/references/build_briefing.md"
    "what" "pre-build briefing"
    "binding" "if external environments needed, load this before dispatch"}
   {"file" "skill/references/worker_autonomy.md"
    "what" "autonomy ladder step 4"
    "binding" "different environment option references this for mechanics"}
   {"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes distributed execution questions here"}])

(setv related
  [{"file" "skill/references/drone_execution.md"
    "what" "external-model delegation"
    "binding" "drones are reached over API, potentially cross-environment"}])

;; Invariants
(setv invariants
  ["three requirements resolved BEFORE dispatch, not after"
   "MIME multipart for restricted uploads — no base64 unless genuinely binary"
   "NEVER compression — saves ~2%, costs readability and recoverability"
   "wash record is part of work product, not a local side effect"
   "lost worker and never-dispatched task indistinguishable without dispatch record"])

;; Tags
(setv tags ["executor" "distributed" "cross-environment" "transfer"
            "MIME" "lost-worker" "wash" "remote-dispatch"])

;; Notes
(setv notes
  ["Load when: any worker jobs will run outside the executor's environment."
   "The NEVER-compress rule is emphatic and specific: 'Zlib/zip saves ~2% and "
   "costs: unreadable-in-place content, decode steps, early compactions, "
   "context rot, lost details, wasted repair time.'"])
