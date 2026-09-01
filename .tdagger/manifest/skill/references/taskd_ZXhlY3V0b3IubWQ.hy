;; Manifest entry: skill/references/executor.md
;; Generated: 2026-09-01T12:00:00Z
;; Naming mode: 1 (b64)

;; ============================================================
;; Identity
;; ============================================================

(setv source-file "skill/references/executor.md")
(setv original-name "executor.md")
(setv content-hash "7b0d239e628e")
(setv hash-mtime "2026-09-01T08:17:29+00:00")
(setv file-type "markdown")
(setv lines 286)

;; ============================================================
;; Purpose
;; ============================================================

(setv summary
  "Phase 2 execution protocol. Three-phase execution: contract verification,
   parallel build (worker dispatch via work orders), integration verification.
   Governs how chunks are built, verified, and composed. Includes adversarial
   verification, orchestration discipline, durability (checkpoint commits),
   failure handling, and session handoff conventions.")

(setv purpose "executable-instruction")
;; This file IS the executor — an AI agent reads it and follows it.
;; It is not documentation about an executor.

(setv phase "2")
(setv role "executor")

;; ============================================================
;; Structure index (sections/headers)
;; ============================================================

(setv sections
  [{"heading" "Execution protocol"
    "level" 1
    "summary" "Top-level: three phases of execution"}
   {"heading" "Phase 1: Contract verification"
    "level" 2
    "summary" "Verify all boundary contracts frozen, stubs generated, fixtures defined"}
   {"heading" "Phase 2: Parallel build"
    "level" 2
    "summary" "Dispatch workers via work orders, manage chunk lifecycle"}
   {"heading" "Phase 3: Integration verification"
    "level" 2
    "summary" "Compose chunks, verify cross-chunk contracts hold"}
   {"heading" "Adversarial verification"
    "level" 2
    "summary" "Independent test authorship — builder and tester are different agents"}
   {"heading" "Recursive execution"
    "level" 2
    "summary" "Sub-executor pattern for recursive chunks"}
   {"heading" "Orchestration discipline"
    "level" 2
    "summary" "Six rules: no spec work, no scope creep, no worker intervention, checkpoint, wash, verify"}
   {"heading" "Durability"
    "level" 2
    "summary" "Checkpoint commits, unreported worker recovery"}
   {"heading" "Failure handling"
    "level" 2
    "summary" "Worker failure, contract failure, chunk failure, cascade policy"}
   {"heading" "Session handoff"
    "level" 2
    "summary" "Conventions for executor session boundaries and resumption"}])

;; ============================================================
;; Connections (what this file references/is referenced by)
;; ============================================================

(setv consumes
  [{"file" "skill/references/contracts.md"
    "what" "contract maturity lifecycle, freeze gate, verification semantics"
    "binding" "executor reads contract state to decide readiness and verify fulfillments"}
   {"file" "skill/references/chunks.md"
    "what" "chunk lifecycle, quality metric, verification protocol"
    "binding" "executor drives chunks through pending→building→verifying→verified"}
   {"file" "skill/references/state.md"
    "what" "readiness predicates (parallel_ready, sequential_ready, hybrid), execution gates"
    "binding" "executor queries readiness to decide dispatch order"}
   {"file" "skill/references/manifest.md"
    "what" "runtime configuration — chunk concurrency, rate limits, drone config, wash settings"
    "binding" "executor reads manifest to configure its own behavior"}
   {"file" "skill/references/work_order_template.md"
    "what" "work order format — the self-contained markdown each worker receives"
    "binding" "executor generates work orders from this template + dag.json"}
   {"file" "skill/references/worker_autonomy.md"
    "what" "black-box isolation doctrine"
    "binding" "executor follows this doctrine when tempted to intervene in workers"}
   {"file" "skill/references/wash.md"
    "what" "wash prompt and slot discipline"
    "binding" "executor runs wash at phase exit gate"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "routing table — routes executor role to this file"
    "binding" "SKILL.md :phase 2 :role executor → executor.md"}
   {"file" "skill/references/build_briefing.md"
    "what" "pre-execution briefing references executor's dispatch model"
    "binding" "briefing happens before executor starts, describes what executor will do"}])

(setv related
  [{"file" "skill/references/drone_execution.md"
    "what" "external-model delegation — a specialization of the worker pattern"
    "binding" "executor may dispatch pilot workers that use drones"}
   {"file" "skill/references/distributed_execution.md"
    "what" "cross-environment worker dispatch"
    "binding" "executor's dispatch extends to remote environments via this protocol"}
   {"file" "skill/references/parallelism.md"
    "what" "what parallelizes and what serializes"
    "binding" "executor's parallel dispatch is bounded by these constraints"}
   {"file" "skill/references/aar.md"
    "what" "after-action report schemas"
    "binding" "executor generates session/milestone/failure reports per these schemas"}
   {"file" "skill/references/executor_impl.md"
    "what" "code reference for building executor software"
    "binding" "implementation guide for the protocol this file describes"}
   {"file" "taskdagger-cli.py"
    "what" "CLI implements contract/chunk/state lifecycle mechanics"
    "binding" "executor invokes CLI for state transitions; CLI does not implement executor logic"}])

;; ============================================================
;; Contracts / invariants this file establishes
;; ============================================================

(setv invariants
  ["workers are black boxes — executor never steps in to do a worker's job"
   "work orders are self-contained — worker needs nothing beyond its work order"
   "checkpoint commits at every meaningful state change"
   "wash before phase exit"
   "contract verification before parallel build"
   "integration verification after all chunks verified"
   "adversarial verification — builder and tester are independent"])

(setv conventions
  ["orchestration discipline: 6 rules (no spec work, no scope creep, no intervention, checkpoint, wash, verify)"
   "durability: unreported worker recovery via re-dispatch against same work order"
   "failure cascade: broken contract → affected tasks blocked, chunk fails verification"])

;; ============================================================
;; Tags
;; ============================================================

(setv tags
  ["phase-2" "executor" "protocol" "instruction"
   "workers" "chunks" "contracts" "verification"
   "parallel-build" "adversarial" "durability"])

;; ============================================================
;; Notes
;; ============================================================

(setv notes
  ["The CLI handles lifecycle mechanics (state transitions, readiness queries). "
   "Everything else — dispatch strategy, failure handling, human interaction — is "
   "text in this file followed by an agent. This asymmetry is structural."])
