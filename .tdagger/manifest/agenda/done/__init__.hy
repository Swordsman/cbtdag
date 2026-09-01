;; Manifest: agenda/done/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Completed work items with outcomes recorded.")

(setv name-map
  {   "WO-01-freeze-gate-consistency.md" "taskd_V08tMDEtZnJlZXplLWdhdGUtY29uc2lzdGVuY3kubWQ.hy"
   "WO-02-external-library-contracts.md" "taskd_V08tMDItZXh0ZXJuYWwtbGlicmFyeS1jb250cmFjdHMubWQ.hy"
   "WO-03-convention-contract-precedence.md" "taskd_V08tMDMtY29udmVudGlvbi1jb250cmFjdC1wcmVjZWRlbmNlLm1k.hy"
   "WO-04-wash-cycle-interruption.md" "taskd_V08tMDQtd2FzaC1jeWNsZS1pbnRlcnJ1cHRpb24ubWQ.hy"
   "WO-05-wash-record-consumption.md" "taskd_V08tMDUtd2FzaC1yZWNvcmQtY29uc3VtcHRpb24ubWQ.hy"
   "WO-06-worker-loss-durability.md" "taskd_V08tMDYtd29ya2VyLWxvc3MtZHVyYWJpbGl0eS5tZA.hy"
   "WO-07-test-path-allocation.md" "taskd_V08tMDctdGVzdC1wYXRoLWFsbG9jYXRpb24ubWQ.hy"
   "WO-08-environment-provisioning.md" "taskd_V08tMDgtZW52aXJvbm1lbnQtcHJvdmlzaW9uaW5nLm1k.hy"
   "WO-09-contract-hash-reproducibility.md" "taskd_V08tMDktY29udHJhY3QtaGFzaC1yZXByb2R1Y2liaWxpdHkubWQ.hy"
   "WO-10-executor-intervention-escape-hatch.md" "taskd_V08tMTAtZXhlY3V0b3ItaW50ZXJ2ZW50aW9uLWVzY2FwZS1oYXRjaC5tZA.hy"
   "WO-11-wash-budget-scope-visibility.md" "taskd_V08tMTEtd2FzaC1idWRnZXQtc2NvcGUtdmlzaWJpbGl0eS5tZA.hy"
   "WO-12-adversarial-verification.md" "taskd_V08tMTItYWR2ZXJzYXJpYWwtdmVyaWZpY2F0aW9uLm1k.hy"
   "WO-13-orchestration-failure-modes.md" "taskd_V08tMTMtb3JjaGVzdHJhdGlvbi1mYWlsdXJlLW1vZGVzLm1k.hy"
   "WO-14-preserve-aar-corpus.md" "taskd_V08tMTQtcHJlc2VydmUtYWFyLWNvcnB1cy5tZA.hy"
   "WO-15-cli-state-machine-bugs.md" "taskd_V08tMTUtY2xpLXN0YXRlLW1hY2hpbmUtYnVncy5tZA.hy"
   "WO-16-promote-drone-pilot-pattern.md" "taskd_V08tMTYtcHJvbW90ZS1kcm9uZS1waWxvdC1wYXR0ZXJuLm1k.hy"
   "WO-17-recursive-blackbox-design-to-axioms.md" "taskd_V08tMTctcmVjdXJzaXZlLWJsYWNrYm94LWRlc2lnbi10by1heGlvbXMubWQ.hy"
   "WO-18-integration-must-gate-completion.md" "taskd_V08tMTgtaW50ZWdyYXRpb24tbXVzdC1nYXRlLWNvbXBsZXRpb24ubWQ.hy"
   "WO-19-session-handoff-policy.md" "taskd_V08tMTktc2Vzc2lvbi1oYW5kb2ZmLXBvbGljeS5tZA.hy"
   "WO-20-chunk-gate-in-spec-only-mode.md" "taskd_V08tMjAtY2h1bmstZ2F0ZS1pbi1zcGVjLW9ubHktbW9kZS5tZA.hy"
   "WO-21-multi-document-design-suite.md" "taskd_V08tMjEtbXVsdGktZG9jdW1lbnQtZGVzaWduLXN1aXRlLm1k.hy"
   "WO-22-multiedit-full-cli.md" "taskd_V08tMjItbXVsdGllZGl0LWZ1bGwtY2xpLm1k.hy"
   "batch-read-write-helper.md" "taskd_YmF0Y2gtcmVhZC13cml0ZS1oZWxwZXIubWQ.hy"
   "brownfield-adoption.md" "taskd_YnJvd25maWVsZC1hZG9wdGlvbi5tZA.hy"
   "oneshot-wash-primary.md" "taskd_b25lc2hvdC13YXNoLXByaW1hcnkubWQ.hy"
   "rsos-contract-hierarchy-handoff.md" "taskd_cnNvcy1jb250cmFjdC1oaWVyYXJjaHktaGFuZG9mZi5tZA.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
