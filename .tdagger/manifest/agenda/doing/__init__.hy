;; Manifest: agenda/doing/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Active work items currently being executed.")

(setv name-map
  {   "dogfood-v2-design-suite.md" "taskd_ZG9nZm9vZC12Mi1kZXNpZ24tc3VpdGUubWQ.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
