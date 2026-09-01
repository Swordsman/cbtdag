;; Manifest: references/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Historical references and after-action reports.")

(setv name-map
  {   "tool_call_discipline.md" "taskd_dG9vbF9jYWxsX2Rpc2NpcGxpbmUubWQ.hy"
   "tool_call_economics.md" "taskd_dG9vbF9jYWxsX2Vjb25vbWljcy5tZA.hy"})

(setv subdirs ["aar__dragonglass-poc-20260804" "seed__evolution-by-contract"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
