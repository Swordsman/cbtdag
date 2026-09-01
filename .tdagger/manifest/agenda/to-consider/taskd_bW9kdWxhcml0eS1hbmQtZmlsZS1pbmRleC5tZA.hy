;; Manifest entry: agenda/to-consider/modularity-and-file-index.md
;; Generated: 2026-09-01T11:34:51.376118+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "agenda/to-consider/modularity-and-file-index.md")
(setv original-name "modularity-and-file-index.md")
(setv content-hash "8ed66d8fd1d8")
(setv file-type "markdown")
(setv lines 63)

;; Purpose
(setv summary
  "Two proposals from Type 0: (1) architecture should be maximally modular,
   (2) every file tracked in an index saying what it is for. Proposal 1 is
   already answered more precisely by chunks.md line 103: granularity is free,
   FREEZING is what costs — restating as 'max modularity' loses that distinction.
   Proposal 2 (the file index) is NOW addressed by .tdagger/manifest/. The
   genuinely new question: what happens to the contract at a seam when two
   modules consolidate post-build? Becomes internal invariant? Gets deleted?
   Stays as documented boundary with no file behind it?")
(setv purpose "work-item")
(setv state "to-consider")

;; Structure
(setv sections
  [{"heading" "The proposals"
    "level" 2
    "summary" "Two numbered proposals: max modularity + tracked file index"}
   {"heading" "On (1) — taskdagger already answers this, more precisely"
    "level" 2
    "summary" "chunks.md recursive decomposition: granularity free, freezing costly. 'As X as possible' is unbounded absolute (CLAUDE.md rule 6). New substance: 'at least during development' implies post-build consolidation is permitted."}
   {"heading" "On (2) — the file index is new, useful, and half-derivable"
    "level" 2
    "summary" "Greenfield: index is join over dag.json + work orders (derived downhill). Brownfield: index is primary input (extracted uphill). Same artifact, symmetric roles — natural bridge between modes."}
   {"heading" "Open questions"
    "level" 2
    "summary" "Generated vs maintained? Where does it live? What is a file for indexing? Ship as protocol or repo convention?"}])

;; Connections
(setv consumes
  [{"file" "skill/references/chunks.md"
    "what" "line 103 — recursive decomposition doctrine"
    "binding" "proposal 1 is a less precise restatement of this existing doctrine"}
   {"file" "CLAUDE.md"
    "what" "rule 6 — don't write absolutes you won't enforce"
    "binding" "'as modular as possible' is an unbounded absolute per this rule"}])

(setv consumed-by [])

(setv related
  [{"file" "skill/references/design_phase.md"
    "what" "brownfield extraction protocol"
    "binding" "the file index is the primary input for brownfield; proposal 2 is the bridge"}
   {"file" ".tdagger/manifest/__init__.hy"
    "what" "the manifest system"
    "binding" "proposal 2 (tracked file index) is now implemented by this system"}])

;; Tags
(setv tags ["to-consider" "modularity" "file-index" "manifest"
            "partially-addressed" "post-build-consolidation"])

;; Notes
(setv notes
  ["Proposal 2 (file index) is addressed by .tdagger/manifest/ as of 2026-09-01."
   "Proposal 1 (modularity) was already answered by chunks.md."
   "The genuinely open question is post-build consolidation semantics: "
   "what happens to contracts at seams when modules merge."])
