;; Manifest: skill/references/
;; Auto-discovers taskd_*.hy children in this directory.

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

;; Original name → manifest filename mapping
;; (for cases where b64 decode is ambiguous or for quick lookup)
(setv name-map
  {"executor.md" "taskd_ZXhlY3V0b3IubWQ.hy"})

;; Directory summary
(setv summary
  "The protocol layer — 14 reference documents (~2800 lines) that ARE the
   taskdagger system. An AI agent loads the skill, reads SKILL.md, gets routed
   to these documents by phase and role, and follows them as executable
   instructions. These are not documentation about a system — they are the system.")

(setv file-count 22)
(setv purpose "executable-instruction-set")

;; Auto-discover all manifest entries in this directory
(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
