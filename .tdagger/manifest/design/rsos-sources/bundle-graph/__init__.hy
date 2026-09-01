;; Manifest: design/rsos-sources/bundle-graph/
;; Auto-generated

(import os)
(import os.path)

(setv manifest-dir (os.path.dirname __file__))

(setv summary
  "Bundle-graph RSOS source files.")

(setv name-map
  {   "bundle-graph-model-transcript.txt" "taskd_YnVuZGxlLWdyYXBoLW1vZGVsLXRyYW5zY3JpcHQudHh0.hy"
   "fractal-lisp-1-transcript.txt" "taskd_ZnJhY3RhbC1saXNwLTEtdHJhbnNjcmlwdC50eHQ.hy"
   "fractal-lisp-2-implementation-spec.txt" "taskd_ZnJhY3RhbC1saXNwLTItaW1wbGVtZW50YXRpb24tc3BlYy50eHQ.hy"})

(setv subdirs [])

(defn entries []
  (lfor f (sorted (os.listdir manifest-dir))
        :if (and (.startswith f "taskd_") (.endswith f ".hy"))
        f))
