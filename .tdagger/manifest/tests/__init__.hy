;; Manifest: tests/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Test suite — one test_<subject>.py per subject.")

(setv name-map
  {   "__init__.py" "taskd_X19pbml0X18ucHk.hy"
   "test_cli.py" "taskd_dGVzdF9jbGkucHk.hy"
   "test_design_suite_check.py" "taskd_dGVzdF9kZXNpZ25fc3VpdGVfY2hlY2sucHk.hy"
   "test_freeze_gate.py" "taskd_dGVzdF9mcmVlemVfZ2F0ZS5weQ.hy"
   "test_multiedit.py" "taskd_dGVzdF9tdWx0aWVkaXQucHk.hy"
   "test_scheduler.py" "taskd_dGVzdF9zY2hlZHVsZXIucHk.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
