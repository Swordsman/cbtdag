;; Manifest entry: skill/references/executor_impl.md
;; Generated: 2026-09-01T11:40:37.981124+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/executor_impl.md")
(setv original-name "executor_impl.md")
(setv content-hash "9f2938823aff")
(setv file-type "markdown")
(setv lines 173)

;; Purpose
(setv summary
  "Code reference for building executor SOFTWARE (not for an AI following the
   executor protocol — that is executor.md). Core data structures: TaskStatus
   (9 states), ContractMaturity (3 states), ChunkStatus (5 states),
   ReadinessMode (3 modes: parallel/sequential/hybrid). Readiness computation:
   parallel_ready (all incoming contracts frozen), sequential_ready (all upstream
   completed), hybrid (both). CLI integration via subprocess. Work order generation
   with contract hashing (sha256, 16-char truncate) and archive lookup. Stub
   generation from frozen boundary contracts. Fixture runner. File layout:
   .taskdagger/ with dag.json, state.json, stubs/, work-orders/, contract-archive/,
   fixture-reports/, manifests/.")
(setv purpose "code-reference")
(setv role "implementor")

;; Structure
(setv sections
  [{"heading" "Core data structures"
    "level" 2
    "summary" "Four enums: TaskStatus (9), ContractMaturity (3), ChunkStatus (5), ReadinessMode (3)"}
   {"heading" "Readiness computation"
    "level" 2
    "summary" "is_parallel_ready (contracts frozen), is_sequential_ready (upstream completed), is_ready (dispatches by mode)"}
   {"heading" "CLI integration"
    "level" 2
    "summary" "subprocess wrapper + get_worker_context (task + contracts + stubs)"}
   {"heading" "Work order generation"
    "level" 2
    "summary" "contract_hash (sha256, 16-char) + archive lookup for replay cache"}
   {"heading" "Stub generation"
    "level" 2
    "summary" "generate_stub from frozen boundary contracts, per-language targets from manifest"}
   {"heading" "Fixture runner"
    "level" 2
    "summary" "Run contract fixtures against real implementation via configurable test runner"}
   {"heading" "File layout"
    "level" 2
    "summary" ".taskdagger/ tree: dag.json, state.json, stubs/, work-orders/, contract-archive/, fixture-reports/, manifests/"}])

;; Connections
(setv consumes
  [{"file" "skill/references/executor.md"
    "what" "the protocol this implements"
    "binding" "executor.md is the protocol; this is the code reference for implementing it as software"}
   {"file" "skill/references/contracts.md"
    "what" "contract maturity lifecycle"
    "binding" "ContractMaturity enum mirrors the maturity states in contracts.md"}
   {"file" "skill/references/chunks.md"
    "what" "chunk lifecycle"
    "binding" "ChunkStatus enum mirrors the chunk states in chunks.md"}
   {"file" "skill/references/state.md"
    "what" "readiness predicates"
    "binding" "readiness computation implements the predicates defined in state.md"}
   {"file" "skill/references/manifest.md"
    "what" "runtime configuration"
    "binding" "stub generation and fixture runner read manifest config"}
   {"file" "taskdagger-cli.py"
    "what" "the CLI"
    "binding" "CLI integration wraps taskdagger-cli.py via subprocess"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes implementation questions here"}])

(setv related
  [{"file" "skill/references/executor.md"
    "what" "the protocol"
    "binding" "asymmetry: executor.md is text followed by an agent, this is code reference for building tools"}])

;; Tags
(setv tags ["code-reference" "executor" "implementation" "data-structures"
            "readiness" "stubs" "fixtures" "contract-hash" "file-layout"])

;; Notes
(setv notes
  ["This file is for building executor SOFTWARE. An AI playing executor reads "
   "executor.md instead."
   "The CLI handles lifecycle mechanics (state transitions, readiness queries). "
   "Everything else — dispatch strategy, failure handling — is text in executor.md."])
