;; Manifest: design/rsos-sources/dsm/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "DSM (Design Structure Matrix) RSOS source files.")

(setv name-map
  {   "Transcript_Part_1.md" "taskd_VHJhbnNjcmlwdF9QYXJ0XzEubWQ.hy"
   "Transcript_Part_2.md" "taskd_VHJhbnNjcmlwdF9QYXJ0XzIubWQ.hy"
   "Transcript_Part_3.md" "taskd_VHJhbnNjcmlwdF9QYXJ0XzMubWQ.hy"
   "dsm-manifesto.md" "taskd_ZHNtLW1hbmlmZXN0by5tZA.hy"
   "dsm-design-specification.md" "taskd_ZHNtLWRlc2lnbi1zcGVjaWZpY2F0aW9uLm1k.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
