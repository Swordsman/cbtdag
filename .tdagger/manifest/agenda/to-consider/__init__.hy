;; Manifest: agenda/to-consider/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Candidate work items pending triage.")

(setv name-map
  {   "ai-native-artifacts.md" "taskd_YWktbmF0aXZlLWFydGlmYWN0cy5tZA.hy"
   "knowledgebase-mechanism.md" "taskd_a25vd2xlZGdlYmFzZS1tZWNoYW5pc20ubWQ.hy"
   "modularity-and-file-index.md" "taskd_bW9kdWxhcml0eS1hbmQtZmlsZS1pbmRleC5tZA.hy"
   "sexpr-dag.md" "taskd_c2V4cHItZGFnLm1k.hy"
   "prewash-redactions.md" "taskd_cHJld2FzaC1yZWRhY3Rpb25zLm1k.hy"
   "rename-cli-importable.md" "taskd_cmVuYW1lLWNsaS1pbXBvcnRhYmxlLm1k.hy"
   "repo-exploration-2026-08-30.md" "taskd_cmVwby1leHBsb3JhdGlvbi0yMDI2LTA4LTMwLm1k.hy"
   "repo-state-convention.md" "taskd_cmVwby1zdGF0ZS1jb252ZW50aW9uLm1k.hy"
   "work-order-spec-citations.md" "taskd_d29yay1vcmRlci1zcGVjLWNpdGF0aW9ucy5tZA.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
