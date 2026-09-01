;; Manifest: design/rsos-sources/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "RSOS source material — imported reference bundles.")

(setv name-map
  {})

(setv subdirs ["bundle-graph" "dsm" "fhge"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
