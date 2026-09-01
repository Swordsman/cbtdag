;; Manifest: scripts/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Repo tooling — packager, validators, build scripts.")

(setv name-map
  {   "package_skill.py" "taskd_cGFja2FnZV9za2lsbC5weQ.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
