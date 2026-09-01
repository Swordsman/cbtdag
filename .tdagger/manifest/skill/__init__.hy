;; Manifest: skill/
;; The deliverable — complete, ready-to-install skill directory.

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "The skill bundle. Contains SKILL.md (entry point/routing table), README.md,
   contributing.md, resilience.md, and references/ (the protocol documents and
   code artifacts that ship). Source of truth for everything that ships.")

(setv subdirs ["references"])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
