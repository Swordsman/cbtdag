;; Manifest generator — creates skeleton entries for repo files.
;; Run: hy .tdagger/manifest/generate_entries.hy
;;
;; Generates taskd_*.hy files for every tracked file in the repo
;; that doesn't already have one. Skips files in .tdagger/ itself.

(import os)
(import os.path)
(import hashlib)
(import base64)
(import subprocess)
(import pathlib [Path])

(setv *repo-root* (str (.resolve (Path (os.path.join (os.path.dirname __file__) ".." "..")))))
(setv *manifest-root* (str (.resolve (Path (os.path.dirname __file__)))))

(defn file-hash [path]
  (setv h (hashlib.sha256))
  (with [f (open path "rb")]
    (while True
      (setv chunk (.read f 8192))
      (when (not chunk) (break))
      (.update h chunk)))
  (cut (.hexdigest h) 0 12))

(defn filename-to-b64 [filename]
  (.decode (.rstrip (base64.urlsafe-b64encode (.encode filename "utf-8")) b"=") "ascii"))

(defn file-line-count [path]
  (try
    (with [f (open path "r" :encoding "utf-8" :errors "replace")]
      (setv lines (.readlines f))
      (len lines))
    (except [e Exception] 0)))

(defn detect-file-type [filename]
  (setv ext (os.path.splitext filename))
  (setv ext (get ext 1))
  (cond
    (= ext ".md") "markdown"
    (= ext ".py") "python"
    (= ext ".hy") "hy"
    (= ext ".json") "json"
    (= ext ".sh") "shell"
    (= ext ".txt") "text"
    (= ext ".yaml") "yaml"
    (= ext ".yml") "yaml"
    True "unknown"))

(defn detect-purpose [relpath]
  "Infer purpose from path."
  (cond
    (.startswith relpath "skill/references/") "reference-document"
    (.startswith relpath "skill/") "skill-metadata"
    (.startswith relpath "design/") "design-document"
    (.startswith relpath "agenda/") "work-item"
    (.startswith relpath "tests/") "test"
    (.startswith relpath "scripts/") "tooling"
    (.startswith relpath "references/") "historical-reference"
    True "repo-file"))

(defn get-tracked-files []
  "Get all git-tracked files."
  (setv result (subprocess.run
    ["git" "-C" *repo-root* "ls-files"]
    :capture-output True :text True))
  (lfor f (.split (. result stdout) "\n")
        :if (and f
                 (not (.startswith f ".tdagger/"))
                 (not (.startswith f ".claude/"))
                 (not (.startswith f ".git"))
                 (not (.startswith f "dist/")))
        f))

(defn manifest-path-for [relpath]
  "Get the manifest directory and filename for a repo file."
  (setv dirname (os.path.dirname relpath))
  (setv basename (os.path.basename relpath))
  (setv mdir (os.path.join *manifest-root* dirname))
  (setv mname (+ "taskd_" (filename-to-b64 basename) ".hy"))
  #(mdir mname))

(defn entry-exists [mdir mname]
  (os.path.exists (os.path.join mdir mname)))

(defn generate-entry [relpath]
  "Generate a skeleton manifest entry for a file."
  (setv fullpath (os.path.join *repo-root* relpath))
  (setv h (file-hash fullpath))
  (setv lc (file-line-count fullpath))
  (setv ft (detect-file-type (os.path.basename relpath)))
  (setv purpose (detect-purpose relpath))
  (setv basename (os.path.basename relpath))

  (.format
    ";; Manifest entry: {relpath}
;; Generated: auto
;; Naming mode: 1 (b64)

;; Identity
(setv source-file \"{relpath}\")
(setv original-name \"{basename}\")
(setv content-hash \"{hash}\")
(setv file-type \"{ft}\")
(setv lines {lc})

;; Purpose
(setv summary \"TODO: summarize {basename}\")
(setv purpose \"{purpose}\")

;; Connections
(setv consumes [])
(setv consumed-by [])
(setv related [])

;; Tags
(setv tags [])

;; Notes
(setv notes [])
"
    :relpath relpath :basename basename :hash h :ft ft :lc lc :purpose purpose))

(defn generate-init [mdir files-in-dir]
  "Generate an __init__.hy for a manifest directory."
  (setv name-map-lines
    (lfor f files-in-dir
      (.format "   \"{orig}\" \"{mname}\""
               :orig (get f "original")
               :mname (get f "manifest"))))
  (setv name-map-str (.join "\n" name-map-lines))
  (.format
";; Manifest: {dirpath}
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv name-map
  {{{name_map}}})

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f \"taskd_\") (.endswith f \".hy\"))
        f))
"
    :dirpath mdir :name_map name-map-str))

;; ============================================================
;; Main
;; ============================================================

(when (= __name__ "__main__")
  (setv files (get-tracked-files))
  (setv created 0)
  (setv skipped 0)
  (setv dirs-seen (set))

  (for [relpath files]
    (setv #(mdir mname) (manifest-path-for relpath))

    ;; Ensure manifest directory exists
    (os.makedirs mdir :exist-ok True)
    (.add dirs-seen mdir)

    (if (entry-exists mdir mname)
      (do
        (setv skipped (+ skipped 1)))
      (do
        ;; Generate and write the entry
        (setv content (generate-entry relpath))
        (with [f (open (os.path.join mdir mname) "w")]
          (.write f content))
        (setv created (+ created 1))
        (print (.format "  created: {}/{}" mdir mname)))))

  (print (.format "\n{} entries created, {} skipped (already exist)" created skipped))
  (print (.format "{} directories with manifest entries" (len dirs-seen))))
