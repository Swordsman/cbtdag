;; taskdagger manifest — root __init__.hy
;; Run: hy .tdagger/manifest/__init__.hy [command] [args...]
;; Or:  python3 -c "import hy; import importlib; importlib.import_module('.tdagger.manifest')"
;;
;; This file assembles the manifest tree, holds global config,
;; and provides the CLI entry point.

(import os)
(import os.path)
(import sys)
(import json)
(import hashlib)
(import base64)
(import importlib)
(import pathlib [Path])
(import time)

;; ============================================================
;; Configuration
;; ============================================================

(setv *manifest-version* "0.1.0")
(setv *naming-mode* 1)  ; 1=b64, 2=bash-safe, 3=content-hash
(setv *repo-root* (str (.resolve (Path (os.path.join (os.path.dirname __file__) ".." "..")))))
(setv *manifest-root* (str (.resolve (Path (os.path.dirname __file__)))))

;; ============================================================
;; Naming utilities
;; ============================================================

(defn filename-to-b64 [filename]
  "Encode a filename as url-safe base64, no padding."
  (.decode (.rstrip (base64.urlsafe-b64encode (.encode filename "utf-8")) b"=") "ascii"))

(defn b64-to-filename [b64str]
  "Decode a url-safe base64 filename back to original."
  (setv padded (+ b64str (* "=" (% (- 4 (% (len b64str) 4)) 4))))
  (.decode (base64.urlsafe-b64decode (.encode padded "ascii")) "utf-8"))

(defn manifest-name [filename [mode None]]
  "Generate manifest filename for a given source filename."
  (setv mode (or mode *naming-mode*))
  (cond
    (= mode 1) (+ "taskd_" (filename-to-b64 filename) ".hy")
    (= mode 2) (+ "taskd_" (.replace (.replace filename "." "_") "-" "_") ".hy")
    (= mode 3) (raise (NotImplementedError "mode 3 (content-hash) not yet needed"))))

(defn source-name-from-manifest [manifest-filename [mode None]]
  "Recover original filename from manifest filename."
  (setv mode (or mode *naming-mode*))
  (setv stem (.removesuffix (.removeprefix manifest-filename "taskd_") ".hy"))
  (cond
    (= mode 1) (b64-to-filename stem)
    (= mode 2) None  ; lossy — use the embedded :source-file instead
    (= mode 3) None))

;; ============================================================
;; File hashing
;; ============================================================

(defn file-hash [path]
  "SHA-256 of file content, truncated to 12 hex chars."
  (setv h (hashlib.sha256))
  (with [f (open path "rb")]
    (while True
      (setv chunk (.read f 8192))
      (when (not chunk) (break))
      (.update h chunk)))
  (cut (.hexdigest h) 0 12))

(defn file-mtime [path]
  "Modification time as ISO 8601 UTC string."
  (import datetime [datetime timezone])
  (setv ts (os.path.getmtime path))
  (.isoformat (datetime.fromtimestamp ts :tz timezone.utc)))

;; ============================================================
;; Discovery
;; ============================================================

(defn discover-manifest-entries [manifest-dir]
  "Find all taskd_*.hy files in a manifest directory."
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))

(defn discover-subdirs [manifest-dir]
  "Find subdirectories that have their own __init__.hy."
  (lfor d (sorted (os.listdir manifest-dir))
        :if (and (os.path.isdir (os.path.join manifest-dir d))
                 (os.path.isfile (os.path.join manifest-dir d "__init__.hy"))
                 (!= d "__pycache__"))
        d))

(defn load-entry [manifest-dir filename]
  "Load and execute a manifest entry, return its exported data."
  (setv path (os.path.join manifest-dir filename))
  (setv ns {})
  (try
    (import hy.importer [_hy_code_from_file])
    (setv code (_hy_code_from_file path))
    (exec code ns)
    (except [e Exception]
      (setv ns {"__error__" (str e)})))
  ns)

;; ============================================================
;; Staleness checking
;; ============================================================

(defn check-staleness [manifest-dir [repo-base None]]
  "Check all entries in a manifest dir against their source files.
   Returns {:fresh [...] :stale [...] :missing [...] :errors [...]}."
  (setv repo-base (or repo-base *repo-root*))
  (setv result {"fresh" [] "stale" [] "missing" [] "errors" []})
  (for [entry-file (discover-manifest-entries manifest-dir)]
    (setv ns (load-entry manifest-dir entry-file))
    (if (in "__error__" ns)
      (.append (get result "errors")
               {"file" entry-file "error" (get ns "__error__")})
      (do
        (setv source-file (or (.get ns "source_file") (.get ns "source-file")))
        (when source-file
          (setv full-path (os.path.join repo-base source-file))
          (if (not (os.path.exists full-path))
            (.append (get result "missing")
                     {"manifest" entry-file "source" source-file})
            (do
              (setv current-hash (file-hash full-path))
              (setv recorded-hash (or (.get ns "content_hash") (.get ns "content-hash") ""))
              (if (= current-hash recorded-hash)
                (.append (get result "fresh")
                         {"manifest" entry-file "source" source-file "hash" current-hash})
                (.append (get result "stale")
                         {"manifest" entry-file "source" source-file
                          "recorded" recorded-hash "current" current-hash}))))))))
  result)

(defn check-all [manifest-dir [repo-base None] [recurse True]]
  "Recursive staleness check across the whole manifest tree."
  (setv repo-base (or repo-base *repo-root*))
  (setv result (check-staleness manifest-dir repo-base))
  (when recurse
    (for [subdir (discover-subdirs manifest-dir)]
      (setv sub-result (check-all (os.path.join manifest-dir subdir) repo-base True))
      (for [k ["fresh" "stale" "missing" "errors"]]
        (.extend (get result k) (get sub-result k)))))
  result)

;; ============================================================
;; Reporting
;; ============================================================

(defn report-staleness [result [verbose False]]
  "Print a human-readable staleness report."
  (setv fresh (get result "fresh"))
  (setv stale (get result "stale"))
  (setv missing (get result "missing"))
  (setv errors (get result "errors"))
  (setv total (+ (len fresh) (len stale) (len missing) (len errors)))
  (print (.format "manifest: {} entries — {} fresh, {} stale, {} missing, {} errors"
                  total (len fresh) (len stale) (len missing) (len errors)))
  (when stale
    (print "\nstale:")
    (for [s stale]
      (setv src (get s "source"))
      (setv rec (get s "recorded"))
      (setv cur (get s "current"))
      (print (.format "  {}  recorded={}  current={}" src rec cur))))
  (when missing
    (print "\nmissing (source file gone):")
    (for [m missing]
      (print (.format "  {}" (get m "source")))))
  (when errors
    (print "\nerrors:")
    (for [e errors]
      (setv ef (get e "file"))
      (setv err (get e "error"))
      (print (.format "  {}: {}" ef err))))
  (when (and (not stale) (not missing) (not errors))
    (print "all entries current.")))

;; ============================================================
;; CLI
;; ============================================================

(defn cli []
  (setv args (list (cut sys.argv 1 None)))
  (setv cmd (if args (get args 0) "status"))

  (cond
    (= cmd "status")
    (do
      (setv result (check-all *manifest-root* *repo-root*))
      (report-staleness result :verbose (in "--verbose" args)))

    (= cmd "fresh")
    (do
      (setv result (check-all *manifest-root* *repo-root*))
      (for [f (get result "fresh")]
        (print (get f "source"))))

    (= cmd "stale")
    (do
      (setv result (check-all *manifest-root* *repo-root*))
      (for [s (get result "stale")]
        (print (get s "source"))))

    (= cmd "json")
    (do
      (setv result (check-all *manifest-root* *repo-root*))
      (print (json.dumps result :indent 2)))

    (= cmd "entry")
    (if (>= (len args) 2)
      (do
        (setv source-file (get args 1))
        ;; Find the manifest entry for this source file
        (setv found False)
        (setv result (check-all *manifest-root* *repo-root*))
        (for [bucket ["fresh" "stale"]
              item (get result bucket)]
          (when (= (get item "source") source-file)
            ;; Load and print the full entry
            (setv entry-dir (os.path.dirname
                              (os.path.join *manifest-root*
                                            (os.path.dirname source-file))))
            (setv entry-file (get item "manifest"))
            (setv ns (load-entry
                       (os.path.join *manifest-root* (os.path.dirname source-file))
                       entry-file))
            (for [#(k v) (.items ns)]
              (when (not (.startswith k "_"))
                (print f"{k}: {v}")))
            (setv found True)
            (break)))
        (when (not found)
          (print f"no manifest entry for: {source-file}")))
      (print "usage: entry <source-file-relative-path>"))

    (= cmd "version")
    (print f"taskdagger manifest v{*manifest-version*}")

    (= cmd "help")
    (do
      (print "taskdagger manifest")
      (print "")
      (print "commands:")
      (print "  status   — staleness report (default)")
      (print "  fresh    — list files with current manifest entries")
      (print "  stale    — list files whose manifest entries are outdated")
      (print "  json     — full staleness report as JSON")
      (print "  entry F  — show manifest entry for source file F")
      (print "  version  — print manifest version")
      (print "  help     — this message"))

    True
    (print f"unknown command: {cmd}. try 'help'")))

(when (= __name__ "__main__")
  (cli))
