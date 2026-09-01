;; Manifest: design/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Design documents — analysis, proposals, and decisions.")

(setv name-map
  {   "03-transport-congruity-and-hypergranular-composition.md" "taskd_MDMtdHJhbnNwb3J0LWNvbmdydWl0eS1hbmQtaHlwZXJncmFudWxhci1jb21wb3NpdGlvbi5tZA.hy"
   "04-negative-attestation.md" "taskd_MDQtbmVnYXRpdmUtYXR0ZXN0YXRpb24ubWQ.hy"
   "05-interactive-collaborative-blueprint.md" "taskd_MDUtaW50ZXJhY3RpdmUtY29sbGFib3JhdGl2ZS1ibHVlcHJpbnQubWQ.hy"
   "06-mermaid-blueprint-export.md" "taskd_MDYtbWVybWFpZC1ibHVlcHJpbnQtZXhwb3J0Lm1k.hy"
   "07-dragonglass-interface-inventory.md" "taskd_MDctZHJhZ29uZ2xhc3MtaW50ZXJmYWNlLWludmVudG9yeS5tZA.hy"
   "08-open-questions-and-deferred.md" "taskd_MDgtb3Blbi1xdWVzdGlvbnMtYW5kLWRlZmVycmVkLm1k.hy"
   "09-wash-pass-2.md" "taskd_MDktd2FzaC1wYXNzLTIubWQ.hy"
   "10-wash-patch-application-and-dragonglass-reconciliation.md" "taskd_MTAtd2FzaC1wYXRjaC1hcHBsaWNhdGlvbi1hbmQtZHJhZ29uZ2xhc3MtcmVjb25jaWxpYXRpb24ubWQ.hy"
   "11-dragonglass-execution-findings.md" "taskd_MTEtZHJhZ29uZ2xhc3MtZXhlY3V0aW9uLWZpbmRpbmdzLm1k.hy"
   "12-contract-hierarchy-and-sexprs.md" "taskd_MTItY29udHJhY3QtaGllcmFyY2h5LWFuZC1zZXhwcnMubWQ.hy"
   "13-contract-sexpr-spec.md" "taskd_MTMtY29udHJhY3Qtc2V4cHItc3BlYy5tZA.hy"
   "README.md" "taskd_UkVBRE1FLm1k.hy"})

(setv subdirs ["rsos-sources"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
