;; Manifest: references/seed__evolution-by-contract/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Evolution-by-Contract seed material.")

(setv name-map
  {   "SEED_MANIFEST.md" "taskd_U0VFRF9NQU5JRkVTVC5tZA.hy"
   "SKILL.md" "taskd_U0tJTEwubWQ.hy"
   "speaks_protocol.py" "taskd_c3BlYWtzX3Byb3RvY29sLnB5.hy"
   "registry.json" "taskd_cmVnaXN0cnkuanNvbg.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
