;; Manifest: references/aar__dragonglass-poc-20260804/wash-cycles/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Wash cycle transcripts from the Dragonglass PoC.")

(setv name-map
  {   "executor-20260802T204729Z-executor.json" "taskd_ZXhlY3V0b3ItMjAyNjA4MDJUMjA0NzI5Wi1leGVjdXRvci5qc29u.hy"
   "worker-20260802T213249Z-worker-b.json" "taskd_d29ya2VyLTIwMjYwODAyVDIxMzI0OVotd29ya2VyLWIuanNvbg.hy"
   "worker-20260802T213323Z-worker-b.json" "taskd_d29ya2VyLTIwMjYwODAyVDIxMzMyM1otd29ya2VyLWIuanNvbg.hy"
   "worker-20260803T104806Z-worker-g.json" "taskd_d29ya2VyLTIwMjYwODAzVDEwNDgwNlotd29ya2VyLWcuanNvbg.hy"
   "worker-20260803T110135Z-worker-g.json" "taskd_d29ya2VyLTIwMjYwODAzVDExMDEzNVotd29ya2VyLWcuanNvbg.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
