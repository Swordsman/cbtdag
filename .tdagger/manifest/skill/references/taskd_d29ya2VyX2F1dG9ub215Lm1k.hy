;; Manifest entry: skill/references/worker_autonomy.md
;; Generated: 2026-09-01T11:37:31.524172+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "skill/references/worker_autonomy.md")
(setv original-name "worker_autonomy.md")
(setv content-hash "d7d5ab569363")
(setv file-type "markdown")
(setv lines 41)

;; Purpose
(setv summary
  "Black-box isolation doctrine. Executor NEVER steps in to do a worker's job.
   Three concrete harms of violation: isolation integrity (audit record destroyed),
   record-keeping (fulfillments unattributable, uncacheable), token decimation
   (worker implementation re-billed on every subsequent message). The ladder:
   talk to worker → reset contract → different model → different environment.
   Sanctioned intervention only when ALL FOUR conditions hold: task complete +
   worker unavailable, defect blocks others, fix is mechanical (not implementing
   contract), re-dispatch disproportionate. Recording is mandatory. Failure
   diagnosis: suspect the contract first, not the worker.")
(setv purpose "executable-instruction")
(setv role "executor")

;; Structure
(setv sections
  [{"heading" "The doctrine: let black boxes be black"
    "level" 2
    "summary" "Never intervene. Three harms: isolation integrity, record-keeping, token decimation."}
   {"heading" "The ladder (in order)"
    "level" 2
    "summary" "Talk → reset → different model → different environment. Four-step escalation."}
   {"heading" "Sanctioned intervention: unblocking, not doing the job"
    "level" 2
    "summary" "All four conditions required. Condition 3 is load-bearing: mechanical fix only, no contract implementation. Recording mandatory."}
   {"heading" "Failure diagnosis: suspect the contract"
    "level" 2
    "summary" "Ask worker first. Unexplained failure = contract fault (ambiguous/contradictory/unimplementable). Log via aar.md."}])

;; Connections
(setv consumes
  [{"file" "skill/references/contracts.md"
    "what" "contract maturity lifecycle, renegotiation path"
    "binding" "contract fault → correct via renegotiation path in contracts.md"}
   {"file" "skill/references/aar.md"
    "what" "failure report schema"
    "binding" "contract faults logged as failure reports — highest-value learning signal"}
   {"file" "skill/references/distributed_execution.md"
    "what" "cross-environment dispatch"
    "binding" "ladder step 4: contracts are portable to different environments"}])

(setv consumed-by
  [{"file" "skill/references/executor.md"
    "what" "execution protocol"
    "binding" "executor follows this doctrine when tempted to intervene in workers"}
   {"file" "skill/SKILL.md"
    "what" "routing table"
    "binding" "SKILL.md routes worker autonomy questions here"}])

(setv related [])

;; Invariants
(setv invariants
  ["executor never steps in to do a worker's job"
   "sanctioned intervention requires ALL FOUR conditions"
   "condition 3 is load-bearing: mechanical fix only, no contract implementation"
   "every intervention records what changed, why, and that artifact is partly executor-authored"
   "suspect the contract before blaming the worker"])

;; Tags
(setv tags ["executor" "workers" "black-box" "isolation" "autonomy"
            "intervention" "doctrine" "failure-diagnosis"])

;; Notes
(setv notes
  ["Load when: tempted to intervene in a worker's job, a worker reports stuck, "
   "or a contract job fails."])
