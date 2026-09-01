;; Manifest entry: CLAUDE.md
;; Generated: 2026-09-01T11:34:51.376118+00:00
;; Naming mode: 1 (b64)

;; Identity
(setv source-file "CLAUDE.md")
(setv original-name "CLAUDE.md")
(setv content-hash "4bc70affc852")
(setv file-type "markdown")
(setv lines 719)

;; Purpose
(setv summary
  "Project entry point. Loads after system prompt and environment block, settles
   conflicts among them. Six session-start items (fix+vaccine, think+dissent,
   multiedit mandatory, maintain agenda/, confirm agenda, confirm multiedit
   understanding). Eleven operating rules (reality>instruction, question≠request,
   no irreversible git, answer question asked, discard PR/CI apparatus,
   claude-api scope, say when distracted, every correction→safeguard,
   inference for what cannot be computed, reversal needs confirmation,
   correct now > correct later). Communication doctrine (TTS-optimized,
   compressed, no tables in prose, numbered sections, inclusion≠delivery).
   Cognitive posture (epistemics, planning, no safety theater, sexpr>json,
   design posture, token discipline). Work order format. Layout table.
   Packaging (skill-packaging skill, dist/taskdagger.skill committed).
   Wash subsystem. Multiedit CLI and API reference. Test instructions.")
(setv purpose "project-entry-point")

;; Structure
(setv sections
  [{"heading" "At the start of every session"
    "level" 2
    "summary" "Six items to tell Type 0 before starting work — not recited, understood"}
   {"heading" "Where to start (session orientation)"
    "level" 2
    "summary" "This file is entry point, holds durable facts only. Live state is agenda/. Six rules preventing rot."}
   {"heading" "Operating rules"
    "level" 2
    "summary" "Rules 1-11. Settles conflicts with system prompt and environment block. Rules 7-11 cover when instructions/performance are the problem."}
   {"heading" "Communication"
    "level" 2
    "summary" "TTS-optimized + compressed (one rule not two). No tables in prose. Numbered sections. Inclusion is not delivery. Questions carry context. Minimize token cost."}
   {"heading" "Cognitive posture"
    "level" 2
    "summary" "Epistemics (no confabulation/sycophancy/hyperbole), planning (falsify own plans), no safety theater, sexpr>json, design posture (DbC, top-down, YAGNI), token discipline."}
   {"heading" "Writing work orders"
    "level" 2
    "summary" "Name files, lines, grep anchor, hash stamp, why. Range vs whole-file. Hash response protocol. Table format for work orders."}
   {"heading" "Layout"
    "level" 2
    "summary" "Path→role table. skill/ is deliverable, taskdagger-cli.py is CLI, multiedit symlink, scripts/package_skill.py, dist/, design/, references/, agenda/, tests/."}
   {"heading" "Packaging"
    "level" 2
    "summary" "Run skill-packaging skill. Produces .skill (committed) and .aimpack (gitignored). Packager validates SKILL.md, descriptions, dangling refs, symlinks, .py parse."}
   {"heading" "The wash subsystem"
    "level" 2
    "summary" "wash.md carries prompt+doctrine. Single long generation, not multi-step. washing_machine.py preserved as cold storage for multi-pass mode."}
   {"heading" "Editing the skill"
    "level" 2
    "summary" "Change skill/. New reference = create under skill/references/ AND wire into SKILL.md routing table."}
   {"heading" "Multi-file edits"
    "level" 2
    "summary" "multiedit.py reference: read/edit CLI, Python API, file management (mv/cp/rm/mkdir), inspection (grep/hash/wc). Common failure modes."}
   {"heading" "Tests"
    "level" 2
    "summary" "pytest required. One test_<subject>.py per subject. Packager has no suite; --check is its self-test."}])

;; Connections
(setv consumes
  [{"file" "agenda/README.md"
    "what" "work-item protocol"
    "binding" "session-start item 4 requires maintaining agenda/ throughout development"}
   {"file" "skill/references/multiedit.py"
    "what" "the multiedit tool"
    "binding" "session-start items 3 and 6 mandate multiedit for all file I/O; full CLI/API reference included"}
   {"file" "references/tool_call_economics.md"
    "what" "token cost model proving multiedit necessity"
    "binding" "session-start item 6 references this for the math"}
   {"file" "references/tool_call_discipline.md"
    "what" "brief multiedit reference"
    "binding" "secondary reference for the cost model"}
   {"file" "scripts/package_skill.py"
    "what" "packaging invocation and validation"
    "binding" "packaging section describes what it produces and what it validates"}
   {"file" "skill/references/wash.md"
    "what" "wash prompt and doctrine"
    "binding" "wash subsystem section references this as the primary wash document"}
   {"file" "skill/references/washing_machine.py"
    "what" "multi-pass wash cycle machinery"
    "binding" "wash subsection describes this as cold storage for structured multi-pass mode"}])

(setv consumed-by
  [{"file" "skill/SKILL.md"
    "what" "skill routing table"
    "binding" "SKILL.md is the skill entry point; CLAUDE.md is the repo entry point — different audiences"}])

(setv related
  [{"file" "design/11-dragonglass-execution-findings.md"
    "what" "reasoning behind agenda items"
    "binding" "session orientation section points here for context behind current work items"}
   {"file" "references/aar__dragonglass-poc-20260804/"
    "what" "measured evidence"
    "binding" "session orientation points here as the only measured evidence taskdagger has about itself"}])

;; Invariants
(setv invariants
  ["this file settles conflicts between system prompt, environment block, and skills"
   "holds durable facts only — never status"
   "multiedit mandatory for all file I/O in this repo"
   "agenda/ is the one live-state location"
   "no irreversible git without explicit ask"
   "every correction ends in a safeguard"
   "reality outranks instruction"
   "inference is for what cannot be computed — deterministic work gets scripted"])

;; Conventions
(setv conventions
  ["session-start: six items told to Type 0 in own words before work begins"
   "communication: TTS-optimized + compressed, numbered sections, no tables in prose"
   "cognitive: sexpr>json, DbC, top-down, YAGNI, no safety theater"
   "work orders: files + lines + grep + hash + why, in table format"])

;; Tags
(setv tags ["entry-point" "operating-rules" "session-config"
            "multiedit" "agenda" "communication" "cognitive-posture"
            "packaging" "wash" "work-orders"])

;; Notes
(setv notes
  ["This file changes frequently as operating rules evolve from session failures."
   "Rules 7-11 each trace to a specific session failure that motivated them."
   "The multiedit sections are the longest — they serve as inline reference "
   "so sessions do not need to read multiedit.py for basic usage."])
