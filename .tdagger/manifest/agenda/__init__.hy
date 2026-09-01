;; Manifest: agenda/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Work-item state machine — items bucketed by status directory.")

(setv name-map
  {   "README.md" "taskd_UkVBRE1FLm1k.hy"})

(setv subdirs ["doing" "done" "to-consider"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
