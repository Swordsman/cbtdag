;; Manifest: design/rsos-sources/fhge/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "FHGE RSOS source files.")

(setv name-map
  {   "fhge-spec-v0.1.md" "taskd_ZmhnZS1zcGVjLXYwLjEubWQ.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
