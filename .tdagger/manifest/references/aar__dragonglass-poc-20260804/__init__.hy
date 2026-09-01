;; Manifest: references/aar__dragonglass-poc-20260804/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Dragonglass PoC after-action report — measured evidence.")

(setv name-map
  {   "PROVENANCE.md" "taskd_UFJPVkVOQU5DRS5tZA.hy"
   "README.md" "taskd_UkVBRE1FLm1k.hy"
   "completion-report.json" "taskd_Y29tcGxldGlvbi1yZXBvcnQuanNvbg.hy"
   "context.md" "taskd_Y29udGV4dC5tZA.hy"
   "conventions-snapshot.json" "taskd_Y29udmVudGlvbnMtc25hcHNob3QuanNvbg.hy"
   "defect-shapes.md" "taskd_ZGVmZWN0LXNoYXBlcy5tZA.hy"
   "environment.json" "taskd_ZW52aXJvbm1lbnQuanNvbg.hy"
   "failure-reports.json" "taskd_ZmFpbHVyZS1yZXBvcnRzLmpzb24.hy"
   "session-report.json" "taskd_c2Vzc2lvbi1yZXBvcnQuanNvbg.hy"
   "wash-analysis.md" "taskd_d2FzaC1hbmFseXNpcy5tZA.hy"
   "wash-cycle-index.json" "taskd_d2FzaC1jeWNsZS1pbmRleC5qc29u.hy"
   "telemetry.json" "taskd_dGVsZW1ldHJ5Lmpzb24.hy"})

(setv subdirs ["wash-cycles"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
