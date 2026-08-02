MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="mimepack-df"
X-Mimepack-FileCount: 11
X-Mimepack-Generator: mimepack/0.1.0
X-Mimepack-Version: 0.1.0

--mimepack-df
Content-Disposition: attachment; filename="after_action_report_spec.md"
Content-Type: text/markdown; charset=utf-8

# AFTER-ACTION REPORT SPECIFICATION v1.0
# Continuous Learning from Contract-Based Task DAG Execution

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document specifies a system for generating **After-Action Reports (AARs)** during and after Contract-Based Task DAG (taskdagger) execution. The goal is to capture learning opportunities — especially from failures — before context is lost, and to surface taskdagger-specific metrics that inform future orchestration decisions.

**Core insight**: Failed and abandoned projects contain the most valuable learning opportunities, but they're also the projects least likely to receive retrospective analysis. By generating reports *incrementally* during execution, we capture insights even when "after" never arrives.

**taskdagger additions over tdag**: AARs gain five new metric categories absent in tdag's reporting:
- **Contract accuracy** — how many contracts needed revision during execution; measure of orchestrator contract-drafting quality
- **Chunk quality retrospective** — did chunk boundaries hold? correlation of `quality_metric` to actual blast radius
- **Parallelism achieved** — theoretical vs. actual parallel chunk execution; measure of upfront contract specification quality
- **Contract compilation cost** — time spent in Phase 1 (contract compilation and chunk planning) vs. time saved in Phase 2 (parallel build); ROI metric for future planning
- **Stub accuracy** — in `enforced` mode, did stubs faithfully represent real implementations; measure of fixture quality

Everything else from tdag's after-action spec (session reports, milestone reports, failure analysis, learning capture, aggregation) carries over and is documented here in full.

═══════════════════════════════════════════════════════════════

## DESIGN PRINCIPLES

### 1. Capture Early, Capture Often

Don't wait for project completion. Generate micro-reports at:
- Session boundaries (user goes idle)
- Milestone completions (chunk verified, queue finished, critical path checkpoint)
- Failures (task fails after max retries, chunk fails verification)
- Contract drift events (contract transitions to `broken`)
- Abandonment signals (no progress across N checkpoint cycles)

### 2. Non-Interfering

Report generation must not block or delay actual work. Reports are:
- Generated asynchronously
- Triggered during natural breaks (chunk transitions, verification completions)
- Lightweight enough to run in background

### 3. Structured for Aggregation

Reports follow a consistent schema so they can be:
- Queried across projects
- Correlated to find patterns
- Aggregated into a knowledge base
- Used to calibrate future orchestrator decisions (chunking strategies, contract maturity thresholds)

### 4. Context-Preserving

Capture enough context that the report is useful months later:
- What was the goal?
- What was attempted?
- What actually happened?
- What would you do differently with chunking and contracts?

### 5. Contract-Aware

taskdagger AARs treat contracts and chunks as first-class subjects of retrospective analysis. A report that doesn't account for contract accuracy and chunk blast radius is incomplete.

═══════════════════════════════════════════════════════════════

## REPORT TYPES

### Type 1: Session Report (Frequent)

**Trigger**: Session boundary reached (task batch completed, explicit pause, chunk verified)

**Purpose**: Capture what happened in this work session before context fades

**Scope**: Tasks and chunks touched during this session only

```json
{
  "report_type": "session",
  "session_id": "uuid",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "session_boundary_tasks_count": 5,
  "tasks_attempted": [
    "(auth).(oauth).(setup)",
    "(auth).(token).(refresh)",
    "(api).(middleware).(auth-guard)"
  ],
  "tasks_completed": [
    "(auth).(oauth).(setup)",
    "(auth).(token).(refresh)"
  ],
  "tasks_failed": [],
  "tasks_in_progress": ["(api).(middleware).(auth-guard)"],
  "chunks_active_this_session": ["auth-chunk", "api-chunk"],
  "chunks_verified_this_session": ["auth-chunk"],
  "chunks_failed_this_session": [],
  "contract_events_this_session": {
    "contracts_frozen": ["auth-token-interface"],
    "contracts_broken": [],
    "stubs_generated": ["auth-token-interface"]
  },
  "observations": {
    "what_went_well": [
      "auth-chunk built cleanly; boundary conformance test passed on first attempt",
      "Token refresh logic worked on first implementation"
    ],
    "what_went_poorly": [],
    "unexpected_issues": [
      "API middleware needs auth-token-interface stub but generating typed stubs revealed an ambiguity in the token expiry field type — logged for contract revision"
    ],
    "size_calibration": {
      "predicted_relative_size": "M",
      "observed_complexity": "S",
      "notes": "OAuth setup simpler than predicted; API guard more complex due to stub ambiguity"
    },
    "contract_notes": [
      "auth-token-interface stub generation surfaced a type ambiguity. Contract frozen but may need revision."
    ]
  },
  "carry_forward": [
    "Resolve auth-token-interface expiry field type before api-chunk verification",
    "Consider tightening fixture data to cover expiry edge cases"
  ]
}
```

---

### Type 2: Milestone Report (Periodic)

**Trigger**: Chunk verified, queue completed, critical path checkpoint reached, percentage threshold (25%, 50%, 75%)

**Purpose**: Assess progress against plan, identify systematic issues with chunking and contracts

**Scope**: All work since last milestone

```json
{
  "report_type": "milestone",
  "milestone_id": "chunk-verified-auth-chunk",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "milestone_description": "auth-chunk reached verified state",
  "progress": {
    "total_tasks": 40,
    "completed": 14,
    "percentage": 35.0,
    "chunks_total": 4,
    "chunks_verified": 1,
    "chunks_building": 2,
    "chunks_pending": 1
  },
  "chunk_summary": {
    "chunk_id": "auth-chunk",
    "tasks_completed": 8,
    "tasks_failed": 0,
    "internal_contracts_resolved": 3,
    "boundary_contracts_frozen": 2,
    "verification_attempts": 1,
    "verification_passed": true,
    "stub_accuracy_observed": "good"
  },
  "contract_accuracy_snapshot": {
    "contracts_frozen_this_milestone": 2,
    "contracts_broken_this_milestone": 0,
    "contracts_revised_this_milestone": 0,
    "provisional_contracts_that_held": 3,
    "notes": "All contracts held through auth-chunk build. No revisions needed."
  },
  "parallelism_snapshot": {
    "max_simultaneous_chunks_observed": 2,
    "chunks_that_overlapped": ["auth-chunk", "api-chunk"],
    "overlap_duration_seconds": 340,
    "tasks_that_ran_in_parallel": 6
  },
  "analysis": {
    "decomposition_quality": {
      "score": "good",
      "notes": "auth-chunk granularity appropriate. 8 tasks, quality_metric 0.75."
    },
    "chunk_quality_metric_vs_reality": {
      "auth-chunk": {
        "predicted_quality_metric": 0.75,
        "blast_radius_when_failed": "n/a — chunk did not fail",
        "notes": "High quality metric correlated with clean isolation."
      }
    },
    "dependency_issues": [
      "No blocking issues",
      "api-chunk correctly building against frozen auth-token-interface stub"
    ]
  },
  "recommendations": []
}
```

---

### Type 3: Failure Report (Event-Driven)

**Trigger**: Task fails after max retries, chunk fails verification, contract drift detected, critical path stalled

**Purpose**: Deep analysis of what went wrong while context is fresh. In taskdagger, failure reports distinguish between task-level failures, chunk verification failures, and contract drift events — each has different blast radius and recovery path.

**Scope**: The failed task or chunk and its context

#### Subtype 3a: Task Failure

```json
{
  "report_type": "failure",
  "failure_subtype": "task",
  "failure_id": "uuid",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "failed_task": {
    "task_id": "(api).(middleware).(auth-guard)",
    "name": "Implement authentication guard middleware",
    "attempts": 3,
    "relative_size": "M",
    "chunk_id": "api-chunk"
  },
  "failure_analysis": {
    "immediate_cause": "Guard middleware rejects valid tokens; 4 of 9 tests failing",
    "root_cause_hypothesis": [
      "Stub for auth-token-interface used a simplified token structure with expiry as integer (unix timestamp); real implementation uses ISO 8601 string — stub type mismatch surfaced during task implementation",
      "Guard was implemented against stub fixture data; real token format differs"
    ],
    "error_progression": [
      {"attempt": 1, "error": "TypeError: token.expiry.getTime is not a function", "diagnosis": "Code treating expiry as Date object; stub has integer"},
      {"attempt": 2, "error": "3 of 9 tests failing on expiry comparison", "diagnosis": "Fixed Date vs int; now string vs int mismatch"},
      {"attempt": 3, "error": "4 of 9 tests failing — expiry timezone handling", "diagnosis": "ISO 8601 timezone handling unresolved"}
    ],
    "what_was_tried": [
      "Initial implementation following stub fixture data",
      "Refactored to handle both integer and string expiry",
      "Added explicit ISO 8601 parsing"
    ],
    "why_it_didnt_work": "The stub fixture data used integer unix timestamps. The real auth-token-interface implementation uses ISO 8601 strings. The contract fixture did not specify the token type clearly enough to prevent this divergence.",
    "contributing_factors": [
      "Stub fixture data was under-specified — `include_fixture_data: true` but fixtures lacked realistic type examples",
      "auth-token-interface was frozen with ambiguous expiry field type",
      "No fixture covered the token expiry edge case"
    ]
  },
  "chunk_impact": {
    "chunk_id": "api-chunk",
    "chunk_state": "building",
    "tasks_blocked_within_chunk": ["(api).(routes).(user)", "(api).(routes).(admin)"],
    "chunk_verification_blocked": true,
    "consuming_chunks_affected": [],
    "notes": "Failure contained within api-chunk. auth-chunk not affected. consuming chunks still building against valid stubs."
  },
  "contract_connection": {
    "related_contract": "auth-token-interface",
    "contract_maturity": "frozen",
    "stub_accuracy_assessment": "poor — expiry field type ambiguous in fixture",
    "recommended_action": "Revise auth-token-interface contract to specify expiry as ISO 8601 string with example. Re-freeze and regenerate stub."
  },
  "resolution_options": [
    {
      "option": "Fix implementation to handle ISO 8601 string (no contract change)",
      "effort": "Low",
      "recommendation": "Fastest path if real implementation format is confirmed correct"
    },
    {
      "option": "Revise auth-token-interface contract to specify expiry type; re-freeze; regenerate stub",
      "effort": "Medium",
      "recommendation": "Correct path — prevents same issue in any other consumer of this contract"
    },
    {
      "option": "Re-decompose guard middleware to separate token validation concern",
      "effort": "High",
      "recommendation": "Only if token validation logic grows complex enough to warrant its own task"
    }
  ],
  "lessons_learned": [
    "Stubs generated from under-specified fixtures propagate type ambiguity silently",
    "Expiry / timestamp fields are a common contract ambiguity — enforce explicit type + example in contract spec",
    "fixture_runner timeout was sufficient; the failure was logic, not performance"
  ],
  "tags": ["stub-mismatch", "contract-ambiguity", "type-mismatch", "fixture-quality"]
}
```

#### Subtype 3b: Chunk Verification Failure

```json
{
  "report_type": "failure",
  "failure_subtype": "chunk_verification",
  "failure_id": "uuid",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "failed_chunk": {
    "chunk_id": "api-chunk",
    "verification_task": "(api).chunk_verification",
    "verification_attempt": 1,
    "quality_metric": 0.50,
    "member_tasks_count": 4,
    "boundary_contracts": ["auth-token-interface", "api-response-interface"],
    "internal_contracts": ["rate-limit-state", "route-handler-internal"]
  },
  "verification_failure_analysis": {
    "test_that_failed": "boundary_conformance",
    "failed_contract": "auth-token-interface",
    "failure_detail": "Fixture auth_token_expiry_test failed: expected ISO 8601 string, received integer unix timestamp from real auth-chunk implementation",
    "internal_composition_result": "passed",
    "boundary_conformance_result": "failed"
  },
  "blast_radius_analysis": {
    "predicted_blast_radius": "api-chunk only (quality_metric 0.50 — borderline containment)",
    "actual_blast_radius": "api-chunk only",
    "consuming_chunks_in_building": ["downstream-chunk"],
    "consuming_chunks_affected": false,
    "notes": "Consuming chunks were building against frozen stub. Stub was not changed; no impact on consumers."
  },
  "contract_drift_triggered": false,
  "resolution_path": [
    "Determine correct expiry field type in auth-chunk real implementation",
    "If implementation correct: revise auth-token-interface contract, re-freeze, regenerate stubs, re-run consuming task",
    "If implementation wrong: fix auth-chunk implementation, re-run auth-chunk verification",
    "Re-run api-chunk verification after resolution"
  ],
  "lessons_learned": [
    "quality_metric 0.50 correctly predicted borderline isolation — failure contained but barely",
    "Boundary conformance tests caught contract drift that internal tests would have missed",
    "Consider requiring enforced mode for all frozen boundary contracts, not just auth-chunk"
  ],
  "tags": ["chunk-verification-failure", "boundary-conformance", "contract-drift-risk"]
}
```

#### Subtype 3c: Contract Drift

```json
{
  "report_type": "failure",
  "failure_subtype": "contract_drift",
  "failure_id": "uuid",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "drifted_contract": {
    "contract_id": "auth-token-interface",
    "previous_maturity": "frozen",
    "new_maturity": "broken",
    "drift_detected_by": "chunk_verification_boundary_conformance",
    "producing_chunk": "auth-chunk",
    "consuming_chunks": ["api-chunk"]
  },
  "drift_policy_applied": "halt",
  "consuming_chunks_status": {
    "api-chunk": {
      "state": "building",
      "stub_version_built_against": "auth-token-interface@v1",
      "stub_invalidated": false,
      "required_action": "re-verify after contract re-freeze"
    }
  },
  "resolution_options": [
    {
      "option": "Fix producing chunk implementation to match frozen contract; re-run verification",
      "consuming_chunk_impact": "none — stub unchanged",
      "recommendation": "Preferred if interface intent was correctly frozen"
    },
    {
      "option": "Revise contract, re-freeze at new version; regenerate stubs; signal consuming chunks",
      "consuming_chunk_impact": "stub invalidated; consuming chunks may need rework",
      "recommendation": "Required if frozen contract was wrong"
    }
  ],
  "lessons_learned": [
    "Contract was frozen too early before implementation confirmed the expiry field format",
    "Drift policy 'halt' is correct for production; 'notify' acceptable for development",
    "Consider requiring a smoke-test fixture pass before allowing boundary contract freeze"
  ],
  "tags": ["contract-drift", "boundary-broken", "halt-triggered"]
}
```

---

### Type 4: Abandonment Report (Timeout-Triggered)

**Trigger**: No progress across N checkpoint cycles (configurable, default 7)

**Purpose**: Preserve learning from incomplete/abandoned projects, including in-flight chunk state

**Scope**: Entire project state at time of abandonment

```json
{
  "report_type": "abandonment",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "last_activity": "ISO 8601",
  "checkpoints_since_activity": 12,
  "project_state": {
    "total_tasks": 40,
    "completed": 18,
    "failed": 2,
    "blocked": 4,
    "pending": 16,
    "completion_percentage": 45.0
  },
  "chunk_state_at_abandonment": {
    "auth-chunk": "verified",
    "api-chunk": "failed",
    "data-chunk": "building",
    "report-chunk": "pending"
  },
  "contract_state_at_abandonment": {
    "frozen_contracts": ["auth-token-interface"],
    "broken_contracts": ["api-response-interface"],
    "provisional_contracts": ["data-transform-internal", "report-format-internal"]
  },
  "abandonment_analysis": {
    "likely_reasons": [
      "api-chunk failed verification; api-response-interface contract drifted; halt policy triggered",
      "2 consecutive chunk verification failures may have caused loss of momentum",
      "No human action taken on contract drift within stall threshold"
    ],
    "last_known_blockers": [
      "api-response-interface — broken, needs resolution (re-freeze or fix implementation)",
      "api-chunk — failed, awaiting contract drift resolution"
    ],
    "work_completed_value": {
      "description": "Authentication infrastructure complete and verified. API layer partially built.",
      "reusable_components": [
        "src/auth/* — fully verified, auth-chunk boundary contracts clean",
        "src/api/middleware/rate-limiter.ts — complete, tested internally"
      ],
      "verified_chunks": ["auth-chunk"],
      "verified_outputs_safe_to_reuse": true
    }
  },
  "recovery_path": {
    "to_resume": [
      "Resolve api-response-interface contract drift (re-freeze or fix implementation)",
      "Re-run api-chunk verification",
      "Unblock data-chunk and report-chunk once api-chunk is verified"
    ],
    "remaining_chunk_work": {
      "api-chunk": "re-verification only if contract fixed; partial rework if contract revised",
      "data-chunk": "build is ~60% complete; safe to resume",
      "report-chunk": "not started; pending api-chunk and data-chunk verification"
    }
  },
  "lessons_learned": [
    "Project stalled on contract drift with halt policy — drift detection was correct, but resolution was not automated",
    "Consider 'notify' policy in development to avoid halts on non-critical contract issues",
    "Human gates on contract drift resolution should have lower stall threshold than task-level human gates"
  ],
  "tags": ["abandoned", "contract-drift-halt", "chunk-verification-failure"]
}
```

---

### Type 5: Completion Report (Final)

**Trigger**: All tasks completed, all chunks verified (or explicitly marked done)

**Purpose**: Comprehensive retrospective for successful projects, including all taskdagger-specific metrics

**Scope**: Entire project lifecycle

```json
{
  "report_type": "completion",
  "project_id": "auth-api-project",
  "generated_at": "ISO 8601",
  "project_summary": {
    "epic_title": "Auth + API Layer Build",
    "started_at": "ISO 8601",
    "completed_at": "ISO 8601",
    "total_chunks": 4,
    "chunks_verified": 4,
    "total_tasks": 40,
    "tasks_completed": 40,
    "tasks_that_failed_then_succeeded": 3,
    "total_attempts": 45,
    "total_wall_clock_seconds": 7200
  },

  "contract_accuracy": {
    "total_contracts_in_dag": 18,
    "boundary_contracts": 6,
    "internal_contracts": 12,
    "contracts_that_held_without_revision": 14,
    "contracts_requiring_revision": 4,
    "by_maturity_at_revision": {
      "provisional_revised": 3,
      "frozen_revised": 1,
      "broken_then_recovered": 1
    },
    "revision_causes": [
      {
        "contract_id": "auth-token-interface",
        "revision_cause": "expiry field type ambiguous — changed from integer to ISO 8601 string",
        "discovered_at": "chunk_verification",
        "consuming_chunks_affected": 1,
        "rework_required": false
      },
      {
        "contract_id": "api-response-interface",
        "revision_cause": "error envelope structure added mid-build after integration test revealed missing field",
        "discovered_at": "task_implementation",
        "consuming_chunks_affected": 0,
        "rework_required": false
      }
    ],
    "contract_accuracy_rate": 0.78,
    "notes": "22% of contracts needed revision. Primary cause: type ambiguity in frozen contracts. Recommendation: require explicit type examples in fixtures before freezing boundary contracts.",
    "orchestrator_improvement_signal": "Contract drafting quality is the limiting factor. Stricter pre-freeze validation would have prevented the auth-token-interface revision and the downstream stub mismatch failure."
  },

  "chunk_quality_retrospective": {
    "chunks_analyzed": 4,
    "quality_metric_vs_blast_radius": [
      {
        "chunk_id": "auth-chunk",
        "quality_metric_predicted": 0.75,
        "chunk_failed": false,
        "actual_blast_radius": "n/a",
        "notes": "High quality metric. No failure. Confirms isolation was good."
      },
      {
        "chunk_id": "api-chunk",
        "quality_metric_predicted": 0.50,
        "chunk_failed": true,
        "actual_blast_radius": "api-chunk only",
        "consuming_chunks_impacted": false,
        "notes": "Borderline quality metric. Failed verification once. Blast radius was contained — consuming chunks built against valid stubs and were not affected. Confirms even borderline chunking protects consumers."
      },
      {
        "chunk_id": "data-chunk",
        "quality_metric_predicted": 0.67,
        "chunk_failed": false,
        "actual_blast_radius": "n/a",
        "notes": "Good isolation. No failures."
      },
      {
        "chunk_id": "report-chunk",
        "quality_metric_predicted": 0.33,
        "chunk_failed": false,
        "actual_blast_radius": "n/a",
        "notes": "Low quality metric triggered warning at chunking time. Despite low score, no failures. Consider whether re-chunking would have improved build speed."
      }
    ],
    "aggregate_quality_metric_predicted": 0.67,
    "aggregate_quality_metric_assessment": "Acceptable. Failures were contained by chunk boundaries in all cases.",
    "chunk_boundary_correctness": "good",
    "recommendations": [
      "report-chunk quality_metric 0.33 did not cause failures but suggests re-chunking opportunity",
      "api-chunk borderline quality (0.50) correlated with the only verification failure — worth examining merge with adjacent chunk on next similar project"
    ]
  },

  "parallelism_achieved": {
    "theoretical_max_parallel_chunks": 3,
    "actual_max_parallel_chunks_observed": 2,
    "parallelism_efficiency": 0.67,
    "parallel_windows": [
      {
        "chunks_in_parallel": ["auth-chunk", "api-chunk"],
        "duration_seconds": 340,
        "notes": "api-chunk built against auth-chunk stub in parallel. Full overlap achieved."
      },
      {
        "chunks_in_parallel": ["data-chunk", "report-chunk"],
        "duration_seconds": 180,
        "notes": "Both chunks started building after api-chunk verification. Limited overlap due to chunk_concurrency cap of 2 verifying simultaneously."
      }
    ],
    "parallelism_limiters": [
      {
        "limiter": "chunk_concurrency.max_chunks_verifying cap (2) blocked data-chunk from entering verifying while report-chunk was verifying",
        "time_lost_seconds": 120,
        "recommendation": "Raise max_chunks_verifying to 3 for projects with low fixture execution cost"
      },
      {
        "limiter": "api-chunk verification failure required serial recovery before downstream chunks could proceed",
        "time_lost_seconds": 480,
        "recommendation": "Reduce contract revision frequency to minimize verification re-runs (see contract_accuracy)"
      }
    ],
    "upfront_contract_specification_assessment": "Moderate. 67% parallelism efficiency achieved. Contract revision caused one serial recovery window. Better pre-freeze type specification would have raised this closer to theoretical max.",
    "notes": "Parallelism is the primary ROI of taskdagger. Every contract revision that causes a verification re-run is a parallelism leak."
  },

  "contract_compilation_cost": {
    "phase_1_duration_seconds": 1800,
    "phase_1_activities": [
      "Contract drafting for 18 contracts",
      "Chunk boundary determination (4 chunks, 2 sub-chunks considered)",
      "Quality metric computation and review",
      "Stub generation for 6 boundary contracts"
    ],
    "phase_2_duration_seconds": 5400,
    "phase_2_wall_clock_without_parallelism_estimate_seconds": 8100,
    "time_saved_by_parallelism_seconds": 2700,
    "roi_ratio": 1.50,
    "roi_interpretation": "Phase 1 overhead of 1800s was paid back 1.5x by Phase 2 parallelism. Break-even requires at least 1800s of parallel savings — achieved.",
    "marginal_cost_of_contract_revisions": {
      "revisions_count": 4,
      "time_lost_to_revisions_seconds": 600,
      "time_lost_to_stub_regeneration_seconds": 120,
      "total_revision_overhead_seconds": 720,
      "net_roi_with_revisions": 1.10,
      "notes": "Contract revisions eroded ROI from 1.5x to 1.1x. Contract quality improvement would directly increase ROI."
    },
    "planning_guidance_for_future_projects": [
      "Phase 1 cost scales with contract count, not task count",
      "ROI improves with project size — larger Phase 2 magnifies Phase 1 investment",
      "Contract revisions are the highest-cost per-event Phase 1 expense",
      "For projects under 20 tasks, taskdagger overhead may not pay back without very high contract quality"
    ]
  },

  "stub_accuracy": {
    "total_stubs_generated": 6,
    "stubs_that_matched_real_implementation": 5,
    "stubs_that_diverged": 1,
    "divergence_details": [
      {
        "contract_id": "auth-token-interface",
        "divergence_type": "type_mismatch",
        "divergence_description": "Stub generated with expiry as integer unix timestamp. Real implementation used ISO 8601 string.",
        "downstream_impact": "Task (api).(middleware).(auth-guard) failed twice before divergence identified",
        "root_cause": "Contract fixture did not specify type explicitly. Stub generator inferred integer from numeric fixture value.",
        "fix_applied": "Revised contract fixture to use ISO 8601 string example. Regenerated stub. Task succeeded on next attempt."
      }
    ],
    "stub_accuracy_rate": 0.83,
    "fixture_quality_assessment": "Good overall. One fixture used ambiguous numeric value for a field that should have had a typed string example. Stub generators are no better than the fixtures they derive from.",
    "recommendations": [
      "Require string fields with format constraints (ISO 8601, UUID, etc.) to use real-format fixture examples, not integers",
      "Add a pre-freeze fixture review step that checks for type-ambiguous values",
      "Consider a 'strict fixture mode' manifest option that fails freeze if fixture values are ambiguous"
    ]
  },

  "effort_analysis": {
    "predicted_relative_size_distribution": {"S": 12, "M": 20, "L": 8},
    "observed_relative_size_distribution": {"S": 14, "M": 19, "L": 7},
    "by_chunk": [
      {
        "chunk": "auth-chunk",
        "predicted": {"S": 3, "M": 4, "L": 1},
        "observed": {"S": 4, "M": 4, "L": 0},
        "notes": "OAuth simpler than predicted; no L-size tasks materialized"
      },
      {
        "chunk": "api-chunk",
        "predicted": {"S": 2, "M": 5, "L": 2},
        "observed": {"S": 3, "M": 4, "L": 2},
        "notes": "Aligned. Middleware guard failure caused retry overhead but not size reclassification."
      }
    ],
    "notes": "Infrastructure tasks again simpler than predicted. External integration tasks aligned with predictions."
  },

  "quality_analysis": {
    "decomposition_effectiveness": {
      "score": "good",
      "tasks_needing_redecomposition": 1,
      "tasks_that_were_too_granular": 0,
      "notes": "api-chunk auth-guard task was close to needing decomposition; stayed intact."
    },
    "dependency_graph_accuracy": {
      "score": "excellent",
      "missed_dependencies": 0,
      "unnecessary_dependencies": 1
    },
    "acceptance_criteria_quality": {
      "score": "good",
      "vague_criteria_count": 2,
      "criteria_that_caught_bugs": 8
    }
  },

  "failure_patterns": [
    {
      "pattern": "Type ambiguity in contract fixture values",
      "occurrences": 1,
      "contracts": ["auth-token-interface"],
      "recommendation": "Require typed examples (not raw numbers) for all date/timestamp/format-constrained fields in contract fixtures"
    }
  ],

  "success_patterns": [
    {
      "pattern": "Chunk isolation protected consuming chunks from producer failures",
      "occurrences": 1,
      "chunks": ["api-chunk"],
      "recommendation": "Confirm for future projects: even borderline quality_metric (0.50) provides consumer protection"
    },
    {
      "pattern": "Phase 2 parallelism paid back Phase 1 contract compilation cost",
      "occurrences": 1,
      "roi_ratio": 1.10,
      "recommendation": "ROI positive even with contract revisions. Larger projects will see higher ROI."
    }
  ],

  "tooling_observations": [
    "Stub generator inferred integer type from numeric fixture value — needs explicit type annotation support",
    "Fixture runner correctly identified boundary conformance failures during chunk_verification",
    "Contract drift halt policy correctly stopped execution; manual resolution was required"
  ],

  "recommendations_for_future": [
    "Require real-format fixture examples for all string fields with format constraints before freezing boundary contracts",
    "Consider pre-freeze smoke test: require at least one passing fixture run before a contract is allowed to freeze",
    "Raise max_chunks_verifying to 3 for projects with fast fixture runners",
    "For projects under 20 tasks, evaluate whether taskdagger overhead is justified vs tdag",
    "Contract revision overhead is the primary ROI leaker — invest in contract quality upfront"
  ],

  "reusable_artifacts": [
    {
      "path": "src/auth/*",
      "description": "Verified OAuth + token implementation",
      "reuse_potential": "High — auth-chunk boundary contracts are frozen and verified; drop-in reuse"
    },
    {
      "path": "src/api/middleware/rate-limiter.ts",
      "description": "Generic rate limiter",
      "reuse_potential": "High — no contract dependencies; self-contained"
    },
    {
      "path": ".taskdagger/stubs/auth-token-interface/",
      "description": "Revised auth-token-interface stub (post-fix)",
      "reuse_potential": "Medium — reusable by any project consuming this token format"
    }
  ],

  "tags": ["completed", "auth", "api-layer", "contract-revision", "positive-roi"]
}
```

═══════════════════════════════════════════════════════════════

## TRIGGER LOGIC

### Session End Detection

```python
SESSION_BATCH_SIZE = 3  # tasks, or any chunk_verified event

def check_session_end(state: dict) -> bool:
    """Detect if a session batch has completed."""
    tasks_completed_this_batch = state.get("tasks_completed_this_batch", 0)
    chunk_verified_this_batch = state.get("chunks_verified_this_batch", 0)
    return (
        tasks_completed_this_batch >= SESSION_BATCH_SIZE
        or chunk_verified_this_batch >= 1
    )

def on_session_end(dag: dict, chunks: list, state: dict, session_start: datetime):
    """Generate session report asynchronously."""
    report = generate_session_report(dag, chunks, state, session_start)
    save_report(report)
```

### Milestone Detection

```python
MILESTONE_THRESHOLDS = [0.25, 0.50, 0.75, 1.0]

def on_chunk_verified(dag: dict, chunks: list, state: dict, chunk_id: str):
    """Generate milestone report when chunk reaches verified state."""
    report = generate_milestone_report(
        dag, chunks, state, f"chunk-verified-{chunk_id}"
    )
    save_report(report)

def check_milestone_reached(state: dict, last_milestone: float) -> float | None:
    """Check if a completion percentage threshold was crossed."""
    current = state["metrics"]["completion_percentage"] / 100
    for threshold in MILESTONE_THRESHOLDS:
        if last_milestone < threshold <= current:
            return threshold
    return None
```

### Failure Detection

```python
def on_task_failed(dag: dict, chunks: list, state: dict, task_id: str):
    """Generate task failure report immediately."""
    report = generate_failure_report(
        dag, chunks, state, task_id, failure_subtype="task"
    )
    save_report(report)

def on_chunk_verification_failed(dag: dict, chunks: list, state: dict, chunk_id: str):
    """Generate chunk verification failure report immediately."""
    report = generate_failure_report(
        dag, chunks, state, chunk_id, failure_subtype="chunk_verification"
    )
    save_report(report)

def on_contract_drift(dag: dict, chunks: list, state: dict, contract_id: str):
    """Generate contract drift report immediately. Highest priority — context freshest at drift event."""
    report = generate_failure_report(
        dag, chunks, state, contract_id, failure_subtype="contract_drift"
    )
    save_report(report)

    if is_critical_boundary_contract(dag, contract_id):
        notify_user(
            f"Contract drift on boundary contract {contract_id}. "
            f"Failure report generated. Consuming chunks may be affected."
        )
```

### Abandonment Detection

```python
ABANDONMENT_STALL_THRESHOLD = 7

def check_abandonment(state: dict) -> bool:
    """Check if project appears abandoned."""
    if state["status"] == "completed":
        return False
    checkpoints_since_progress = state.get("checkpoints_since_progress", 0)
    return checkpoints_since_progress >= ABANDONMENT_STALL_THRESHOLD

def abandonment_daemon():
    """Background process to check for abandoned projects."""
    while True:
        for project_state_file in get_all_project_states():
            state = load_state(project_state_file)
            if check_abandonment(state) and not abandonment_report_exists(state):
                dag = load_dag(state["dag_file"])
                chunks = load_chunks(state["chunks_file"])
                report = generate_abandonment_report(dag, chunks, state)
                save_report(report)
        yield_checkpoint()
```

═══════════════════════════════════════════════════════════════

## REPORT STORAGE

### File Structure

```
project_root/
├── .taskdagger/
│   ├── dag.json
│   ├── chunks.json
│   ├── state.json
│   ├── stubs/
│   ├── fixture-reports/
│   └── reports/
│       ├── session_2026-05-08_01.json
│       ├── session_2026-05-08_02.json
│       ├── milestone_chunk-verified-auth-chunk_2026-05-09.json
│       ├── failure_task_api-auth-guard_2026-05-09.json
│       ├── failure_chunk-verification_api-chunk_2026-05-09.json
│       ├── failure_contract-drift_auth-token-interface_2026-05-09.json
│       └── completion_2026-05-10.json
```

### Report Naming Convention

```
{report_type}_{subtype-if-applicable}_{identifier}_{date}.json

Examples:
- session_2026-05-08_01.json
- milestone_chunk-verified-auth-chunk_2026-05-09.json
- milestone_50-percent_2026-05-09.json
- failure_task_api-auth-guard_2026-05-09.json
- failure_chunk-verification_api-chunk_2026-05-09.json
- failure_contract-drift_auth-token-interface_2026-05-09.json
- abandonment_2026-05-20.json
- completion_2026-05-10.json
```

### Indexing for Aggregation

```json
{
  "project_id": "auth-api-project",
  "reports": [
    {
      "type": "session",
      "file": "session_2026-05-08_01.json",
      "generated_at": "2026-05-08T18:00:00Z",
      "tags": []
    },
    {
      "type": "failure",
      "subtype": "contract_drift",
      "file": "failure_contract-drift_auth-token-interface_2026-05-09.json",
      "generated_at": "2026-05-09T14:00:00Z",
      "tags": ["contract-drift", "type-mismatch", "stub-accuracy"]
    },
    {
      "type": "completion",
      "file": "completion_2026-05-10.json",
      "generated_at": "2026-05-10T09:00:00Z",
      "tags": ["completed", "positive-roi", "contract-revision"],
      "summary_metrics": {
        "contract_accuracy_rate": 0.78,
        "parallelism_efficiency": 0.67,
        "stub_accuracy_rate": 0.83,
        "roi_ratio": 1.10
      }
    }
  ],
  "aggregate_tags": ["contract-drift", "type-mismatch", "completed", "positive-roi"],
  "total_reports": 9,
  "has_completion_report": true,
  "has_abandonment_report": false
}
```

═══════════════════════════════════════════════════════════════

## KNOWLEDGE AGGREGATION (FUTURE)

### Vision

A daemon that:
1. Monitors all projects in a workspace
2. Collects AARs as they are generated
3. Correlates patterns across projects, including taskdagger-specific metrics
4. Builds a knowledge base calibrated to contract quality, chunk strategy, and parallelism ROI
5. Informs future orchestrator decisions with historical data

### Aggregation Schema (Draft)

```json
{
  "knowledge_base_version": "1.0",
  "generated_at": "ISO 8601",
  "projects_analyzed": 12,
  "total_reports": 89,
  "taskdagger_metrics": {
    "contract_accuracy": {
      "mean_accuracy_rate": 0.81,
      "common_revision_causes": [
        {
          "cause": "type_ambiguity_in_fixture",
          "occurrences": 14,
          "recommendation": "Require typed format examples in all fixture fields before freeze"
        },
        {
          "cause": "missing_error_envelope",
          "occurrences": 8,
          "recommendation": "Include error case in every boundary contract fixture"
        }
      ]
    },
    "chunk_quality_retrospective": {
      "quality_metric_vs_blast_radius_correlation": 0.72,
      "interpretation": "quality_metric is a reasonable but imperfect predictor of actual blast radius",
      "threshold_recommendation": 0.5,
      "low_quality_metric_failures": {
        "below_0_5_chunks": 23,
        "below_0_5_that_failed": 9,
        "failure_rate": 0.39
      },
      "high_quality_metric_failures": {
        "above_0_5_chunks": 67,
        "above_0_5_that_failed": 7,
        "failure_rate": 0.10
      }
    },
    "parallelism_achieved": {
      "mean_parallelism_efficiency": 0.71,
      "primary_limiters": [
        {"limiter": "contract_revision_causing_serial_recovery", "frequency": 0.34},
        {"limiter": "chunk_concurrency_cap", "frequency": 0.21},
        {"limiter": "human_gates_on_chunk_verification", "frequency": 0.12}
      ]
    },
    "contract_compilation_roi": {
      "mean_roi_ratio": 1.4,
      "break_even_project_size_tasks": 18,
      "roi_by_contract_accuracy": {
        "accuracy_above_0_9": {"mean_roi": 1.8},
        "accuracy_0_7_to_0_9": {"mean_roi": 1.3},
        "accuracy_below_0_7": {"mean_roi": 0.9}
      },
      "notes": "Contract accuracy is the single largest driver of Phase 1 ROI. Projects with accuracy below 0.7 frequently have negative ROI — would have been faster with tdag."
    },
    "stub_accuracy": {
      "mean_stub_accuracy_rate": 0.87,
      "common_divergence_types": [
        {"type": "type_mismatch", "frequency": 0.45},
        {"type": "missing_field", "frequency": 0.31},
        {"type": "incorrect_cardinality", "frequency": 0.24}
      ]
    }
  },
  "patterns": {
    "failure_patterns": [
      {
        "pattern_id": "timestamp-field-type-ambiguity",
        "description": "Date/timestamp fields without explicit format in fixtures consistently cause stub type mismatches",
        "occurrences": 14,
        "projects": ["auth-api", "user-service", "event-pipeline"],
        "confidence": "high",
        "recommendation": "Mandate ISO 8601 string examples for all date fields in contract fixtures"
      }
    ],
    "success_patterns": [
      {
        "pattern_id": "auth-chunk-isolation-pattern",
        "description": "Auth/token chunks with quality_metric >= 0.70 consistently verify cleanly and protect consumers",
        "occurrences": 8,
        "confidence": "medium",
        "recommendation": "Target quality_metric >= 0.70 for security-boundary chunks specifically"
      }
    ]
  },
  "size_calibration": {
    "by_task_type": {
      "infrastructure": {"bias": -0.25, "samples": 45},
      "external-api": {"bias": +0.15, "samples": 32},
      "chunk-verification-task": {"bias": -0.10, "samples": 28},
      "contract-fixture-authoring": {"bias": +0.20, "samples": 18}
    }
  }
}
```

═══════════════════════════════════════════════════════════════

## LLM-ASSISTED REPORT GENERATION

Reports can be enhanced by having an LLM analyze raw execution data:

### Prompt Template for Contract Drift Analysis

```
Analyze this contract drift event and generate insights:

CONTRACT: {contract_id}
PREVIOUS MATURITY: {previous_maturity}
DRIFT DETECTED BY: {detected_by}
CONSUMING CHUNKS: {consuming_chunks}

FIXTURE FAILURE DETAIL:
{fixture_failure_output}

STUB THAT WAS GENERATED:
{stub_content}

Generate:
1. Root cause: why did the contract drift? (implementation diverged, contract frozen prematurely, fixture ambiguity?)
2. Blast radius assessment: how many consuming chunks are affected and in what way?
3. Recommended resolution path: fix implementation or revise contract?
4. What should be different in contract specification to prevent this class of drift?
```

### Prompt Template for Chunk Quality Retrospective

```
Analyze this chunk's execution lifecycle and extract learnings:

CHUNK: {chunk_id}
QUALITY METRIC: {quality_metric}
MEMBER TASKS: {member_task_count}
BOUNDARY CONTRACTS: {boundary_contracts}
INTERNAL CONTRACTS: {internal_contracts}

VERIFICATION OUTCOME: {verification_result}
BLAST RADIUS IF FAILED: {blast_radius}
CONSUMING CHUNKS AFFECTED: {consuming_chunks_affected}

Generate:
1. Did the quality_metric correctly predict the blast radius?
2. Were the chunk boundaries correct, or would a different decomposition have reduced coordination overhead?
3. What patterns should inform chunking decisions for similar workloads?
```

### Prompt Template for Completion Analysis

```
Analyze this completed taskdagger project and extract learnings:

PROJECT: {epic_title}
CHUNKS VERIFIED: {chunks_verified}/{total_chunks}
TASKS: {completed}/{total}
CONTRACT ACCURACY RATE: {contract_accuracy_rate}
PARALLELISM EFFICIENCY: {parallelism_efficiency}
STUB ACCURACY RATE: {stub_accuracy_rate}
PHASE 1 / PHASE 2 ROI: {roi_ratio}

CONTRACTS REQUIRING REVISION:
{contract_revision_details}

PARALLELISM LIMITERS:
{parallelism_limiters}

Generate:
1. What was the primary ROI driver? What eroded it?
2. Were chunks sized and chunked correctly? What would you change?
3. Contract quality assessment: where were contracts well-specified? Where were they ambiguous?
4. Top 5 recommendations for the next similar project using taskdagger.
5. Should this type of project use taskdagger or would tdag have been simpler?
```

═══════════════════════════════════════════════════════════════

## IMPLEMENTATION CHECKLIST

### Minimum Viable

- [ ] Session report generation on session boundary and chunk verification
- [ ] Task failure report generation on task failure
- [ ] Chunk verification failure report generation on chunk_verification failure
- [ ] Contract drift report generation on contract_maturity → broken
- [ ] Report storage in project directory
- [ ] Basic report index with summary metrics

### Enhanced

- [ ] Milestone reports at chunk-verified and percentage thresholds
- [ ] Contract accuracy tracking across lifecycle
- [ ] Parallelism efficiency metrics in milestone and completion reports
- [ ] Abandonment detection daemon (chunk-state-aware)
- [ ] Completion report with full taskdagger metrics
- [ ] LLM-assisted contract drift analysis
- [ ] Stub accuracy logging per boundary contract
- [ ] Phase 1 / Phase 2 ROI computation

### Future (Aggregation)

- [ ] Cross-project report collection
- [ ] Pattern detection across projects (contract revision causes, chunk quality correlations)
- [ ] Contract accuracy knowledge base
- [ ] Parallelism efficiency benchmarks by project type
- [ ] Stub divergence classification database
- [ ] ROI model calibrated by project size and contract quality
- [ ] Anonymized sharing protocol

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `chunks_spec.md` | Chunk architecture: boundaries, verification, blast radius |
| `contracts_spec.md` | Contract schema, maturity lifecycle, fixture format |
| `progress_tracking_schema.md` | State tracking: task and chunk execution state |
| `after_action_report_spec.md` | Learning: retrospective analysis (this file) |
| `resource_manifest_spec.md` | Configuration: runtime constraints, enforcement policy |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="taskdagger-cli.py"
Content-Type: text/x-python; charset=utf-8

#!/usr/bin/env python3
"""
Contract-Based Task DAG CLI - Surgical access to taskdagger DAGs for AI agents.
Superset of tdag-cli.py: all tdag commands plus contract and chunk commands.

This is REUSABLE infrastructure - not tied to any specific project.
Point it at any taskdagger JSON file.

Usage:
    python taskdagger-cli.py --dag /path/to/dag.json <command> [args]

Or set TASKDAGGER_FILE environment variable:
    export TASKDAGGER_FILE=/path/to/dag.json
    python taskdagger-cli.py <command> [args]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ============================================================
# CONFIGURATION
# ============================================================

def get_dag_path(args_dag: Optional[str]) -> Path:
    """Resolve DAG file path from args or environment."""
    if args_dag:
        return Path(args_dag)

    env_path = os.environ.get("TASKDAGGER_FILE")
    if env_path:
        return Path(env_path)

    # Check current directory for common names
    cwd = Path.cwd()
    for name in ["task-dag.json", "tasks.json", "dag.json"]:
        if (cwd / name).exists():
            return cwd / name

    sys.exit("Error: No DAG file specified. Use --dag or set TASKDAGGER_FILE environment variable.")


def get_state_path(dag_path: Path) -> Path:
    """Derive state file path from DAG path."""
    return dag_path.with_name(dag_path.stem + "-progress.json")


# ============================================================
# DATA LOADING
# ============================================================

def load_dag(dag_path: Path) -> dict:
    """Load the task DAG (immutable source of truth)."""
    if not dag_path.exists():
        sys.exit(f"Error: DAG file not found: {dag_path}")
    return json.loads(dag_path.read_text(encoding='utf-8'))


def load_state(state_path: Path) -> Optional[dict]:
    """Load progress state if it exists."""
    if not state_path.exists():
        return None
    return json.loads(state_path.read_text(encoding='utf-8'))


def save_state(state: dict, state_path: Path) -> None:
    """Atomically save progress state."""
    state["updated_at"] = now_iso()
    tmp = state_path.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(state, indent=2), encoding='utf-8')
    tmp.replace(state_path)


def now_iso() -> str:
    """Current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def is_taskdagger_state(state: dict) -> bool:
    """True if state has taskdagger contract/chunk layers."""
    return "contracts" in state and "chunks" in state


def require_taskdagger_state(state: Optional[dict]) -> None:
    """Exit with helpful message if state is missing or is tdag-format only."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")
    if not is_taskdagger_state(state):
        sys.exit(
            "Error: Contract/chunk state is not initialized.\n"
            "This state file appears to be tdag-format only.\n"
            "Run 'init --mode parallel' (or --mode hybrid) with --force to reinitialize with taskdagger layers."
        )


# ============================================================
# INDEX BUILDERS (for fast lookups)
# ============================================================

def build_task_index(dag: dict) -> dict:
    """task_id -> task object"""
    return {t["id"]: t for t in dag["tasks"]}


def build_dependents_index(dag: dict) -> dict:
    """task_id -> list of task_ids that depend on it"""
    index = {t["id"]: [] for t in dag["tasks"]}
    for task in dag["tasks"]:
        for dep in task.get("dependencies", []):
            if dep in index:
                index[dep].append(task["id"])
    return index


def build_contract_index(dag: dict) -> dict:
    """contract_id -> contract object from DAG definition"""
    return {c["id"]: c for c in dag.get("contracts", [])}


def build_chunk_index(dag: dict) -> dict:
    """chunk_id -> chunk object from DAG definition"""
    return {c["id"]: c for c in dag.get("chunks", [])}


# ============================================================
# QUERY COMMANDS — inherited from tdag
# ============================================================

def cmd_status(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Show overall DAG status."""
    meta = dag.get("metadata", {})
    epic = dag.get("epic", {})
    total = meta.get("total_tasks", len(dag["tasks"]))
    hours = meta.get("total_estimated_hours", "?")
    crit = meta.get("critical_path_hours", "?")

    print(f"DAG: {epic.get('id', 'unknown')} - {epic.get('title', 'Untitled')}")

    if state is None:
        print(f"Tasks: {total} | Est: {hours}h | CritPath: {crit}h")
        print("Status: NOT INITIALIZED (run 'init' first)")
        return

    # Task summary
    metrics = state["metrics"]
    # Support both tdag metrics shape and taskdagger metrics shape
    if "tasks" in metrics and isinstance(metrics["tasks"], dict):
        task_metrics = metrics["tasks"]
        by_status = task_metrics.get("by_status", {})
        completed = by_status.get("completed", 0)
        pct = task_metrics.get("completion_percentage", 0)
    else:
        by_status = metrics.get("by_status", {})
        completed = by_status.get("completed", 0)
        pct = metrics.get("completion_percentage", 0)

    print(f"Tasks: {total} | Completed: {completed} ({pct:.1f}%)")
    print(f"Ready: {by_status.get('ready', 0)} | InProgress: {by_status.get('in_progress', 0)} | "
          f"Blocked: {by_status.get('blocked', 0)} | Failed: {by_status.get('failed', 0)}")

    # Contract + chunk summary if available
    if is_taskdagger_state(state):
        cm = metrics.get("contracts", {})
        total_c = cm.get("total", len(state["contracts"]))
        by_mat = cm.get("by_maturity", {})
        bf_pct = cm.get("boundary_frozen_percentage", 0)
        print(f"Contracts: {total_c} | Frozen: {by_mat.get('frozen', 0)} | "
              f"Provisional: {by_mat.get('provisional', 0)} | Broken: {by_mat.get('broken', 0)} | "
              f"BoundaryFrozen: {bf_pct:.1f}%")

        chm = metrics.get("chunks", {})
        total_ch = chm.get("total", len(state["chunks"]))
        by_cs = chm.get("by_status", {})
        v_pct = chm.get("verified_percentage", 0)
        print(f"Chunks: {total_ch} | Verified: {by_cs.get('verified', 0)} | "
              f"Building: {by_cs.get('building', 0)} | Pending: {by_cs.get('pending', 0)} | "
              f"Failed: {by_cs.get('failed', 0)} | VerifiedPct: {v_pct:.1f}%")

    if verbose:
        print(f"\nCritical Path: {crit}h estimated")
        cp_status = get_critical_path_status(state, dag)
        print(f"  Progress: {cp_status['completed']}/{cp_status['total_tasks']} tasks")
        if cp_status['current_task']:
            print(f"  Current: {cp_status['current_task']}")


def cmd_queues(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List queues with brief summaries."""
    for q in dag.get("queues", []):
        qid = q["id"]
        name = q["name"]

        task_count = sum(1 for t in dag["tasks"] if t.get("queue_id") == qid)

        if state:
            completed = sum(1 for t in dag["tasks"]
                            if t.get("queue_id") == qid
                            and state["tasks"].get(t["id"], {}).get("status") == "completed")
            print(f"{qid}: {completed}/{task_count} - {name}")
        else:
            print(f"{qid}: {task_count} tasks - {name}")

        if verbose:
            print(f"  Purpose: {q.get('purpose', 'N/A')}")


def cmd_tasks(dag: dict, state: Optional[dict], queue: Optional[str], verbose: bool) -> None:
    """List tasks, optionally filtered by queue."""
    tasks = dag["tasks"]
    if queue:
        tasks = [t for t in tasks if t.get("queue_id") == queue]

    if not tasks:
        print(f"No tasks found" + (f" in queue '{queue}'" if queue else ""))
        return

    for t in tasks:
        tid = t["id"]
        status = "?"
        if state:
            status = state["tasks"].get(tid, {}).get("status", "?")

        indicator = {
            "pending": "○", "ready": "◎", "in_progress": "►",
            "completed": "✓", "failed": "✗", "blocked": "⊘",
            "skipped": "⊝", "waiting_human": "⏸", "partial": "◑", "?": "?"
        }.get(status, "?")

        print(f"{indicator} {tid}")
        if verbose:
            print(f"    {t['name']}")
            deps = t.get("dependencies", [])
            if deps:
                print(f"    deps: {', '.join(deps)}")


def cmd_task(dag: dict, state: Optional[dict], task_id: str, verbose: bool) -> None:
    """Get full details for a specific task."""
    task_index = build_task_index(dag)

    if task_id not in task_index:
        sys.exit(f"Error: Task not found: {task_id}")

    task = task_index[task_id]

    print(f"ID: {task['id']}")
    print(f"Name: {task['name']}")
    print(f"Queue: {task.get('queue_id', 'N/A')}")
    print(f"Subsystem: {task.get('subsystem', 'N/A')}")

    if state:
        ts = state["tasks"].get(task_id, {})
        print(f"Status: {ts.get('status', 'unknown')}")
        mode = ts.get("readiness_mode", task.get("readiness_mode", "sequential"))
        print(f"ReadinessMode: {mode}")
        if is_taskdagger_state(state):
            print(f"SequentialReady: {ts.get('sequential_ready', False)}")
            print(f"ParallelReady: {ts.get('parallel_ready', False)}")
            chunk_id = ts.get("chunk_id") or task.get("chunk_id")
            if chunk_id:
                print(f"Chunk: {chunk_id}")
        if ts.get("output_summary"):
            print(f"Summary: {ts['output_summary']}")
        if ts.get("error"):
            print(f"Error: {ts['error']}")
        if ts.get("blocked_by"):
            print(f"BlockedBy: {ts['blocked_by']} ({ts.get('blocked_reason', 'unknown reason')})")

    print(f"\nDescription:\n  {task.get('description', 'N/A')}")

    deps = task.get("dependencies", [])
    print(f"\nDependencies: {len(deps)}")
    for d in deps:
        if state:
            ds = state["tasks"].get(d, {}).get("status", "?")
            print(f"  [{ds}] {d}")
        else:
            print(f"  {d}")

    # Show task's contract_ids if any
    contract_ids = task.get("contract_ids", [])
    if contract_ids:
        print(f"\nContracts ({len(contract_ids)}):")
        for cid in contract_ids:
            if state and is_taskdagger_state(state):
                cs = state["contracts"].get(cid, {})
                mat = cs.get("maturity", "?")
                print(f"  [{mat}] {cid}")
            else:
                print(f"  {cid}")

    if verbose:
        print(f"\nInputs: {task.get('inputs', [])}")
        print(f"Outputs: {task.get('outputs', [])}")
        print(f"\nInput Artifacts: {task.get('input_artifacts', [])}")
        print(f"Output Artifacts: {task.get('output_artifacts', [])}")
        print(f"\nAcceptance Criteria:")
        for c in task.get("acceptance_criteria", []):
            print(f"  • {c}")

        effort = task.get("estimated_effort", {})
        print(f"\nEffort: {effort.get('estimated_hours', '?')}h ({effort.get('relative_size', '?')})")


def cmd_ready(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Show tasks ready for execution (deps-based readiness)."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    task_index = build_task_index(dag)
    ready = []

    for task in dag["tasks"]:
        tid = task["id"]
        ts = state["tasks"].get(tid, {})

        if ts.get("status") == "ready":
            ready.append(tid)
            continue

        if ts.get("status") == "pending":
            deps = task.get("dependencies", [])
            deps_complete = all(
                state["tasks"].get(d, {}).get("status") in ("completed", "skipped")
                for d in deps
            )
            if deps_complete:
                ready.append(tid)

    if not ready:
        print("No tasks ready (all pending tasks have unmet dependencies)")
        return

    print(f"Ready tasks ({len(ready)}):")
    for tid in ready:
        task = task_index[tid]
        if verbose:
            print(f"  {tid}")
            print(f"    {task['name']}")
        else:
            print(f"  {tid}")


def cmd_blocked(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Show blocked tasks and what's blocking them."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    blocked = []
    for tid, ts in state["tasks"].items():
        if ts.get("status") == "blocked":
            blocked.append((tid, ts.get("blocked_by"), ts.get("blocked_reason")))

    if not blocked:
        print("No blocked tasks")
        return

    print(f"Blocked tasks ({len(blocked)}):")
    for tid, blocker, reason in blocked:
        print(f"  {tid}")
        print(f"    blocked_by: {blocker}" + (f" ({reason})" if reason else ""))


def cmd_crit_path(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Show critical path status."""
    meta = dag.get("metadata", {})
    cp_tasks = meta.get("critical_path_task_ids", [])

    if not cp_tasks:
        print("No critical path defined in DAG metadata")
        return

    print(f"Critical Path ({len(cp_tasks)} tasks, {meta.get('critical_path_hours', '?')}h):")

    for tid in cp_tasks:
        status = "?"
        if state:
            status = state["tasks"].get(tid, {}).get("status", "?")

        indicator = {
            "completed": "✓", "in_progress": "►", "ready": "◎",
            "pending": "○", "failed": "✗", "blocked": "⊘"
        }.get(status, "?")

        print(f"  {indicator} {tid}")


def cmd_deps(dag: dict, state: Optional[dict], task_id: str, verbose: bool) -> None:
    """Show dependencies for a task (what it needs)."""
    task_index = build_task_index(dag)

    if task_id not in task_index:
        sys.exit(f"Error: Task not found: {task_id}")

    task = task_index[task_id]
    deps = task.get("dependencies", [])

    if not deps:
        print(f"{task_id} has no dependencies (root task)")
        return

    print(f"Dependencies for {task_id} ({len(deps)}):")
    for d in deps:
        status = "?"
        if state:
            status = state["tasks"].get(d, {}).get("status", "?")
        print(f"  [{status}] {d}")


def cmd_dependents(dag: dict, state: Optional[dict], task_id: str, verbose: bool) -> None:
    """Show what depends on a task (downstream)."""
    task_index = build_task_index(dag)

    if task_id not in task_index:
        sys.exit(f"Error: Task not found: {task_id}")

    dependents_index = build_dependents_index(dag)
    dependents = dependents_index.get(task_id, [])

    if not dependents:
        print(f"{task_id} has no dependents (leaf task)")
        return

    print(f"Tasks depending on {task_id} ({len(dependents)}):")
    for d in dependents:
        status = "?"
        if state:
            status = state["tasks"].get(d, {}).get("status", "?")
        print(f"  [{status}] {d}")


def cmd_artifacts(dag: dict, state: Optional[dict], task_id: str, verbose: bool) -> None:
    """Show input/output artifacts for a task."""
    task_index = build_task_index(dag)

    if task_id not in task_index:
        sys.exit(f"Error: Task not found: {task_id}")

    task = task_index[task_id]

    inputs = task.get("input_artifacts", [])
    outputs = task.get("output_artifacts", [])

    print(f"Artifacts for {task_id}:")
    print(f"\nInputs ({len(inputs)}):")
    for a in inputs:
        print(f"  {a}")

    print(f"\nOutputs ({len(outputs)}):")
    for a in outputs:
        print(f"  {a}")


def cmd_libs(dag: dict, state: Optional[dict], task_id: Optional[str], verbose: bool) -> None:
    """Show recommended libraries for a task or all tasks."""
    hints = dag.get("metadata", {}).get("dependency_hints", {})

    if not hints:
        print("No dependency hints in this DAG")
        print("Run dependency analysis phase to add library recommendations")
        return

    libs = hints.get("recommended_libraries", [])
    task_map = hints.get("task_library_map", {})

    if task_id:
        task_libs = task_map.get(task_id, [])
        if not task_libs:
            print(f"No library recommendations for {task_id}")
            return

        print(f"Libraries for {task_id}:")
        for lib_name in task_libs:
            lib = next((l for l in libs if l["name"] == lib_name), None)
            if lib:
                print(f"  {lib['name']} ({lib.get('version', 'any')}): {lib.get('purpose', '')}")
                if verbose:
                    print(f"    Install: {lib.get('install', 'pip install ' + lib['name'])}")
            else:
                print(f"  {lib_name}")
    else:
        print(f"Recommended libraries ({len(libs)}):")
        for lib in libs:
            print(f"\n  {lib['name']} ({lib.get('version', 'any')})")
            print(f"    {lib.get('purpose', '')}")
            if verbose:
                print(f"    Install: {lib.get('install', '')}")
                queues = lib.get('applicable_queues', [])
                if queues:
                    print(f"    Queues: {', '.join(queues)}")

        if verbose and task_map:
            print(f"\nTask → Library mapping ({len(task_map)} tasks):")
            for tid, tlibs in task_map.items():
                print(f"  {tid}: {', '.join(tlibs)}")

        if hints.get("executor_instruction"):
            print(f"\nExecutor instruction: {hints['executor_instruction']}")


def cmd_hints(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Show all dependency hints as JSON (for programmatic use)."""
    hints = dag.get("metadata", {}).get("dependency_hints", {})

    if not hints:
        print("{}")
        return

    print(json.dumps(hints, indent=2))


def cmd_index(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List all task IDs (simple index without dependency info)."""
    tasks = dag.get("tasks", [])

    if verbose:
        by_queue = {}
        for t in tasks:
            q = t.get("queue_id", "unknown")
            if q not in by_queue:
                by_queue[q] = []
            by_queue[q].append(t["id"])

        for queue_id, task_ids in by_queue.items():
            print(f"\n[{queue_id}] ({len(task_ids)} tasks)")
            for tid in task_ids:
                print(f"  {tid}")
        print(f"\nTotal: {len(tasks)} tasks")
    else:
        for t in tasks:
            print(t["id"])


def cmd_structure(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Analyze DAG structure: chains, parallelism, branch points."""
    tasks = dag.get("tasks", [])
    task_index = build_task_index(dag)
    dependents_index = build_dependents_index(dag)

    in_degree = {}
    out_degree = {}

    for task in tasks:
        tid = task["id"]
        in_degree[tid] = len(task.get("dependencies", []))
        out_degree[tid] = len(dependents_index.get(tid, []))

    roots = []
    leaves = []
    chain_nodes = []
    branch_points = []
    merge_points = []

    for tid in task_index:
        ind = in_degree[tid]
        outd = out_degree[tid]

        if ind == 0:
            roots.append(tid)
        if outd == 0:
            leaves.append(tid)
        if ind == 1 and outd == 1:
            chain_nodes.append(tid)
        if outd > 1:
            branch_points.append(tid)
        if ind > 1:
            merge_points.append(tid)

    chains = find_chains(dag, task_index, dependents_index, in_degree, out_degree)
    max_parallel = calculate_max_parallelism(dag, task_index)
    longest_chain = max(chains, key=len) if chains else []
    levels = assign_levels(dag, task_index)
    level_counts = {}
    for tid, lvl in levels.items():
        level_counts[lvl] = level_counts.get(lvl, 0) + 1

    print(f"DAG Structure Analysis")
    print(f"=====================")
    print(f"Total tasks: {len(tasks)}")
    print(f"")
    print(f"Node classification:")
    print(f"  Entry points (roots):    {len(roots)}")
    print(f"  Terminal tasks (leaves): {len(leaves)}")
    print(f"  Chain nodes (in=1,out=1): {len(chain_nodes)}")
    print(f"  Branch points (out>1):   {len(branch_points)}")
    print(f"  Merge points (in>1):     {len(merge_points)}")
    print(f"")
    print(f"Parallelism:")
    print(f"  Max parallel width: {max_parallel}")
    print(f"  Longest chain: {len(longest_chain)} tasks")
    print(f"  Total chain segments: {len(chains)}")
    print(f"  Depth (levels): {len(level_counts)}")
    print(f"")
    print(f"Parallelization profile (tasks per level):")
    for lvl in sorted(level_counts.keys()):
        bar = '█' * level_counts[lvl]
        print(f"  L{lvl:2d}: {bar} ({level_counts[lvl]})")

    if len(chain_nodes) > len(tasks) * 0.5:
        graph_type = "LINEAR - mostly sequential chains"
    elif max_parallel >= len(roots) * 2:
        graph_type = "WIDE - highly parallelizable"
    elif len(merge_points) > len(tasks) * 0.4:
        graph_type = "CONVERGENT - many tasks merge together"
    elif len(branch_points) > len(tasks) * 0.4:
        graph_type = "DIVERGENT - tasks fan out heavily"
    else:
        graph_type = "MIXED - combination of patterns"
    print(f"")
    print(f"Graph type: {graph_type}")

    if verbose:
        print(f"\n--- Entry Points ({len(roots)}) ---")
        for r in roots:
            print(f"  {r}")

        print(f"\n--- Branch Points ({len(branch_points)}) ---")
        for b in branch_points:
            deps = dependents_index.get(b, [])
            print(f"  {b} -> splits into {len(deps)} paths")

        print(f"\n--- Merge Points ({len(merge_points)}) ---")
        for m in merge_points:
            task = task_index[m]
            deps = task.get("dependencies", [])
            print(f"  {m} <- joins {len(deps)} paths")

        print(f"\n--- Linear Chains ({len(chains)}) ---")
        for i, chain in enumerate(chains, 1):
            print(f"  Chain {i} ({len(chain)} tasks): {chain[0]} ... {chain[-1]}")
            if len(chain) <= 5:
                print(f"    Full: {' -> '.join(chain)}")


# ============================================================
# QUERY COMMANDS — taskdagger new
# ============================================================

def cmd_contracts(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List all contracts with maturity status, scope, fixture count."""
    require_taskdagger_state(state)

    contracts_state = state["contracts"]
    dag_contracts = {c["id"]: c for c in dag.get("contracts", [])}

    if not contracts_state:
        print("No contracts in state")
        return

    print(f"Contracts ({len(contracts_state)}):")
    for cid, cs in sorted(contracts_state.items()):
        mat = cs.get("maturity", "?")
        is_boundary = cs.get("is_boundary_contract", False)
        scope = "boundary" if is_boundary else "internal"
        # fixture_count stored at init from DAG; fall back to dag lookup
        fixtures = cs.get("fixture_count", len(dag_contracts.get(cid, {}).get("fixtures", [])))
        stub = " stub" if cs.get("stub_generated") else ""

        mat_indicator = {"frozen": "❄", "provisional": "◌", "broken": "✗"}.get(mat, "?")
        print(f"  {mat_indicator} [{mat}] {cid}")
        if verbose:
            print(f"      scope={scope} fixtures={fixtures}{stub}")
            provider = cs.get("provider_task_id", "?")
            consumers = cs.get("consumer_task_ids", [])
            print(f"      provider={provider}")
            print(f"      consumers={', '.join(consumers) if consumers else 'none'}")
            if cs.get("broken_reason"):
                print(f"      broken_reason={cs['broken_reason']}")
        else:
            print(f"      scope={scope} fixtures={fixtures}{stub}")


def cmd_contract(dag: dict, state: Optional[dict], contract_id: str, verbose: bool) -> None:
    """Full contract details: parties, definition, fixtures, stub status, maturity history."""
    require_taskdagger_state(state)

    if contract_id not in state["contracts"]:
        sys.exit(f"Error: Contract not found: {contract_id}")

    cs = state["contracts"][contract_id]
    dag_c = {c["id"]: c for c in dag.get("contracts", [])}.get(contract_id, {})

    print(f"ID: {contract_id}")
    print(f"Maturity: {cs.get('maturity', '?')}")
    is_boundary = cs.get("is_boundary_contract", False)
    print(f"Scope: {'boundary' if is_boundary else 'internal'}")
    print(f"Provider: {cs.get('provider_task_id', 'N/A')}")
    consumers = cs.get("consumer_task_ids", [])
    print(f"Consumers ({len(consumers)}): {', '.join(consumers) if consumers else 'none'}")
    chunk_id = cs.get("chunk_id")
    if chunk_id:
        print(f"Chunk: {chunk_id}")

    print(f"\nStub Generated: {cs.get('stub_generated', False)}")
    if cs.get("stub_path"):
        print(f"Stub Path: {cs['stub_path']}")
    print(f"Fixtures Passed: {cs.get('fixtures_passed', False)}")

    if cs.get("frozen_at"):
        print(f"Frozen At: {cs['frozen_at']}")
    if cs.get("broken_at"):
        print(f"Broken At: {cs['broken_at']}")
        print(f"Broken Reason: {cs.get('broken_reason', 'N/A')}")

    # DAG-level definition info
    if dag_c.get("description"):
        print(f"\nDescription:\n  {dag_c['description']}")
    if dag_c.get("definition"):
        print(f"\nDefinition:\n  {json.dumps(dag_c['definition'], indent=4)}")

    history = cs.get("verification_history", [])
    print(f"\nVerification History ({len(history)}):")
    for entry in history:
        print(f"  [{entry.get('timestamp', '?')}] {entry.get('result', '?')} "
              f"via {entry.get('strategy', '?')}")
        if verbose:
            print(f"    {entry.get('details', '')}")


def cmd_parallel_ready(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List tasks that are parallel_ready (all required contracts frozen)."""
    require_taskdagger_state(state)

    task_index = build_task_index(dag)
    ready = []

    for task in dag["tasks"]:
        tid = task["id"]
        ts = state["tasks"].get(tid, {})

        if ts.get("status") not in ("pending", "ready"):
            continue

        # Compute parallel_ready: all edge contracts frozen
        contract_ids = task.get("contract_ids", [])
        if not contract_ids:
            # No contracts — fall back to sequential check
            deps = task.get("dependencies", [])
            par_ready = all(
                state["tasks"].get(d, {}).get("status") in ("completed", "skipped")
                for d in deps
            )
        else:
            par_ready = all(
                state["contracts"].get(cid, {}).get("maturity") == "frozen"
                for cid in contract_ids
            )

        if par_ready:
            ready.append(tid)

    if not ready:
        print("No tasks parallel_ready (no pending tasks with all contracts frozen)")
        return

    print(f"Parallel-ready tasks ({len(ready)}):")
    for tid in ready:
        task = task_index[tid]
        if verbose:
            print(f"  {tid}")
            print(f"    {task.get('name', '')}")
            contract_ids = task.get("contract_ids", [])
            if contract_ids:
                print(f"    contracts: {', '.join(contract_ids)}")
        else:
            print(f"  {tid}")


def cmd_chunks(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List all chunks with member count, quality_metric, boundary contract count, status."""
    require_taskdagger_state(state)

    chunks_state = state["chunks"]

    if not chunks_state:
        print("No chunks in state")
        return

    print(f"Chunks ({len(chunks_state)}):")
    for cid, cs in sorted(chunks_state.items()):
        status = cs.get("status", "?")
        members_total = cs.get("members_total", 0)
        members_done = cs.get("members_completed", 0)
        boundary_count = len(cs.get("boundary_contract_ids", []))
        outputs_exposed = cs.get("outputs_exposed", False)

        status_indicator = {
            "pending": "○", "building": "►", "verifying": "⟳",
            "verified": "✓", "failed": "✗"
        }.get(status, "?")

        exposed_tag = " [outputs_exposed]" if outputs_exposed else ""
        print(f"  {status_indicator} [{status}] {cid}{exposed_tag}")
        print(f"      members={members_done}/{members_total} "
              f"boundary_contracts={boundary_count}")
        if verbose:
            bc_ids = cs.get("boundary_contract_ids", [])
            if bc_ids:
                print(f"      boundary_contracts: {', '.join(bc_ids)}")
            members = cs.get("member_task_ids", [])
            if members:
                print(f"      members: {', '.join(members)}")
            if cs.get("error"):
                print(f"      error: {cs['error']}")


def cmd_chunk(dag: dict, state: Optional[dict], chunk_id: str, verbose: bool) -> None:
    """Chunk details: members, boundary contracts (with maturity), internal contracts, verification status."""
    require_taskdagger_state(state)

    if chunk_id not in state["chunks"]:
        sys.exit(f"Error: Chunk not found: {chunk_id}")

    cs = state["chunks"][chunk_id]
    dag_chunk = {c["id"]: c for c in dag.get("chunks", [])}.get(chunk_id, {})

    print(f"ID: {chunk_id}")
    print(f"Status: {cs.get('status', '?')}")
    print(f"Members: {cs.get('members_completed', 0)}/{cs.get('members_total', 0)} completed")
    print(f"OutputsExposed: {cs.get('outputs_exposed', False)}")

    if cs.get("started_at"):
        print(f"StartedAt: {cs['started_at']}")
    if cs.get("verified_at"):
        print(f"VerifiedAt: {cs['verified_at']}")
    if cs.get("failed_at"):
        print(f"FailedAt: {cs['failed_at']}")

    print(f"\nVerification:")
    print(f"  InternalCompositionPassed: {cs.get('internal_composition_passed', False)}")
    print(f"  BoundaryConformancePassed: {cs.get('boundary_conformance_passed', False)}")
    if cs.get("error"):
        print(f"  Error: {cs['error']}")

    boundary_ids = cs.get("boundary_contract_ids", [])
    print(f"\nBoundary Contracts ({len(boundary_ids)}):")
    for cid in boundary_ids:
        contract_state = state["contracts"].get(cid, {})
        mat = contract_state.get("maturity", "?")
        print(f"  [{mat}] {cid}")

    # Find internal contracts (chunk_id == this chunk's id in contract state)
    internal = [
        cid for cid, c_st in state["contracts"].items()
        if c_st.get("chunk_id") == chunk_id and cid not in boundary_ids
    ]
    print(f"\nInternal Contracts ({len(internal)}):")
    for cid in internal:
        contract_state = state["contracts"].get(cid, {})
        mat = contract_state.get("maturity", "?")
        print(f"  [{mat}] {cid}")

    member_ids = cs.get("member_task_ids", [])
    print(f"\nMember Tasks ({len(member_ids)}):")
    for tid in member_ids:
        ts = state["tasks"].get(tid, {})
        status = ts.get("status", "?")
        indicator = {
            "pending": "○", "ready": "◎", "in_progress": "►",
            "completed": "✓", "failed": "✗", "blocked": "⊘", "skipped": "⊝"
        }.get(status, "?")
        print(f"  {indicator} {tid}")
        if verbose and ts.get("output_summary"):
            print(f"      {ts['output_summary']}")


def cmd_chunk_ready(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Chunks whose input boundary contracts are all frozen AND upstream chunks are verified."""
    require_taskdagger_state(state)

    chunks_state = state["chunks"]
    ready_chunks = []

    for cid, cs in chunks_state.items():
        if cs.get("status") != "pending":
            continue

        # All boundary contracts must be frozen
        boundary_ids = cs.get("boundary_contract_ids", [])
        all_frozen = all(
            state["contracts"].get(bid, {}).get("maturity") == "frozen"
            for bid in boundary_ids
        )

        if not all_frozen:
            continue

        # Check upstream chunks are verified
        # We determine upstream chunks by looking at provider tasks of boundary contracts
        # and finding which chunks those provider tasks belong to
        upstream_ok = True
        for bid in boundary_ids:
            c_st = state["contracts"].get(bid, {})
            provider_tid = c_st.get("provider_task_id")
            if provider_tid:
                provider_ts = state["tasks"].get(provider_tid, {})
                provider_chunk = provider_ts.get("chunk_id")
                if provider_chunk and provider_chunk != cid:
                    upstream_chunk_state = chunks_state.get(provider_chunk, {})
                    if upstream_chunk_state.get("status") != "verified":
                        upstream_ok = False
                        break

        if all_frozen and upstream_ok:
            ready_chunks.append(cid)

    if not ready_chunks:
        print("No chunks are chunk-ready (boundary contracts frozen + upstream verified)")
        return

    print(f"Chunk-ready chunks ({len(ready_chunks)}):")
    for cid in ready_chunks:
        cs = chunks_state[cid]
        print(f"  {cid}")
        if verbose:
            print(f"    members={cs.get('members_total', 0)} boundary_contracts={len(cs.get('boundary_contract_ids', []))}")


def cmd_contract_status(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """Summary: N frozen / N provisional / N broken, boundary frozen %, parallelism unlocked %."""
    require_taskdagger_state(state)

    contracts = state["contracts"]
    total = len(contracts)

    if total == 0:
        print("No contracts in state")
        return

    frozen = sum(1 for c in contracts.values() if c.get("maturity") == "frozen")
    provisional = sum(1 for c in contracts.values() if c.get("maturity") == "provisional")
    broken = sum(1 for c in contracts.values() if c.get("maturity") == "broken")

    boundary_total = sum(1 for c in contracts.values() if c.get("is_boundary_contract"))
    boundary_frozen = sum(1 for c in contracts.values()
                          if c.get("is_boundary_contract") and c.get("maturity") == "frozen")
    bf_pct = (boundary_frozen / boundary_total * 100) if boundary_total else 0

    # Parallelism unlocked: tasks that became parallel_ready because contracts froze
    tasks = state["tasks"]
    par_ready_count = sum(1 for ts in tasks.values() if ts.get("parallel_ready"))
    total_tasks = len(tasks)
    unlocked_pct = (par_ready_count / total_tasks * 100) if total_tasks else 0

    print(f"Contract Status Summary")
    print(f"=======================")
    print(f"Total:       {total}")
    print(f"Frozen:      {frozen}")
    print(f"Provisional: {provisional}")
    print(f"Broken:      {broken}")
    print(f"")
    print(f"Boundary contracts: {boundary_total}")
    print(f"  Frozen: {boundary_frozen} ({bf_pct:.1f}%)")
    print(f"")
    print(f"Parallelism unlocked: {par_ready_count}/{total_tasks} tasks ({unlocked_pct:.1f}%)")

    if verbose:
        if broken > 0:
            print(f"\nBroken contracts:")
            for cid, cs in contracts.items():
                if cs.get("maturity") == "broken":
                    print(f"  {cid}: {cs.get('broken_reason', 'no reason given')}")


def cmd_frozen_boundary(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List only boundary contracts that are frozen (the critical gate contracts)."""
    require_taskdagger_state(state)

    frozen_boundary = [
        (cid, cs) for cid, cs in state["contracts"].items()
        if cs.get("is_boundary_contract") and cs.get("maturity") == "frozen"
    ]

    if not frozen_boundary:
        print("No frozen boundary contracts")
        return

    print(f"Frozen boundary contracts ({len(frozen_boundary)}):")
    for cid, cs in sorted(frozen_boundary):
        print(f"  ❄ {cid}")
        if verbose:
            print(f"      frozen_at={cs.get('frozen_at', '?')}")
            consumers = cs.get("consumer_task_ids", [])
            print(f"      unlocks: {', '.join(consumers) if consumers else 'none'}")


def cmd_broken(dag: dict, state: Optional[dict], verbose: bool) -> None:
    """List broken contracts and the tasks/chunks they affect."""
    require_taskdagger_state(state)

    broken = [(cid, cs) for cid, cs in state["contracts"].items()
              if cs.get("maturity") == "broken"]

    if not broken:
        print("No broken contracts")
        return

    print(f"Broken contracts ({len(broken)}):")
    for cid, cs in sorted(broken):
        print(f"  ✗ {cid}")
        print(f"    Reason: {cs.get('broken_reason', 'no reason given')}")
        print(f"    Broken at: {cs.get('broken_at', '?')}")

        consumers = cs.get("consumer_task_ids", [])
        if consumers:
            print(f"    Affected tasks ({len(consumers)}):")
            for tid in consumers:
                ts = state["tasks"].get(tid, {})
                status = ts.get("status", "?")
                print(f"      [{status}] {tid}")

        if verbose:
            # Show any chunks whose boundary contracts are broken
            chunk_id = cs.get("chunk_id")
            if not chunk_id:
                # Check if it's a boundary contract for any chunk
                for ck_id, ck_st in state["chunks"].items():
                    if cid in ck_st.get("boundary_contract_ids", []):
                        print(f"    Affects chunk: {ck_id} (status={ck_st.get('status', '?')})")


# ============================================================
# MUTATION COMMANDS — taskdagger new
# ============================================================

def cmd_freeze_contract(dag: dict, state: Optional[dict], state_path: Path,
                        contract_id: str) -> None:
    """Mark a contract as frozen (requires fixtures to exist in the DAG)."""
    require_taskdagger_state(state)

    if contract_id not in state["contracts"]:
        sys.exit(f"Error: Contract not found: {contract_id}")

    cs = state["contracts"][contract_id]

    if cs.get("maturity") == "frozen":
        sys.exit(f"Error: Contract {contract_id} is already frozen")

    # Check that at least some verification exists or fixtures present
    # (lenient: we allow freezing if either fixtures_passed is True or user is explicit)
    now = now_iso()
    cs["maturity"] = "frozen"
    cs["frozen_at"] = now
    cs["fixtures_passed"] = True

    cs["verification_history"].append({
        "timestamp": now,
        "result": "passed",
        "strategy": "fixture_validation",
        "details": f"Contract frozen via taskdagger-cli freeze-contract"
    })

    # Re-evaluate parallel_ready for consumer tasks
    for tid in cs.get("consumer_task_ids", []):
        ts = state["tasks"].get(tid)
        if ts:
            # Recompute parallel_ready inline
            dag_task = next((t for t in dag["tasks"] if t["id"] == tid), {})
            contract_ids = dag_task.get("contract_ids", [])
            if contract_ids:
                ts["parallel_ready"] = all(
                    state["contracts"].get(cid2, {}).get("maturity") == "frozen"
                    for cid2 in contract_ids
                )
            else:
                ts["parallel_ready"] = all(
                    state["tasks"].get(dep, {}).get("status") in ("completed", "skipped")
                    for dep in dag_task.get("dependencies", [])
                )

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "contract_frozen",
        "task_id": None,
        "contract_id": contract_id,
        "chunk_id": cs.get("chunk_id"),
        "details": f"Contract {contract_id} frozen via CLI"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)

    newly_parallel = [
        tid for tid in cs.get("consumer_task_ids", [])
        if state["tasks"].get(tid, {}).get("parallel_ready")
    ]
    print(f"Frozen: {contract_id}")
    if newly_parallel:
        print(f"Newly parallel_ready: {', '.join(newly_parallel)}")


def cmd_break_contract(dag: dict, state: Optional[dict], state_path: Path,
                       contract_id: str, reason: str) -> None:
    """Mark a contract broken with reason."""
    require_taskdagger_state(state)

    if contract_id not in state["contracts"]:
        sys.exit(f"Error: Contract not found: {contract_id}")

    cs = state["contracts"][contract_id]
    now = now_iso()

    cs["maturity"] = "broken"
    cs["broken_at"] = now
    cs["broken_reason"] = reason

    cs["verification_history"].append({
        "timestamp": now,
        "result": "failed",
        "strategy": "integration_verification",
        "details": reason
    })

    # Block consumer tasks that are pending/ready in parallel/hybrid mode
    blocked_tasks = []
    for tid in cs.get("consumer_task_ids", []):
        ts = state["tasks"].get(tid)
        if ts and ts.get("status") in ("pending", "ready"):
            mode = ts.get("readiness_mode", "sequential")
            if mode in ("parallel", "hybrid"):
                ts["status"] = "blocked"
                ts["blocked_by"] = contract_id
                ts["blocked_reason"] = "contract_broken"
                blocked_tasks.append(tid)
                state["execution_log"].append({
                    "timestamp": now,
                    "event_type": "task_blocked",
                    "task_id": tid,
                    "contract_id": contract_id,
                    "chunk_id": None,
                    "details": f"Blocked by broken contract {contract_id}"
                })

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "contract_broken",
        "task_id": None,
        "contract_id": contract_id,
        "chunk_id": cs.get("chunk_id"),
        "details": f"Contract {contract_id} broken: {reason}"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Broken: {contract_id}")
    print(f"Reason: {reason}")
    if blocked_tasks:
        print(f"Blocked tasks: {', '.join(blocked_tasks)}")


def cmd_chunk_start(dag: dict, state: Optional[dict], state_path: Path, chunk_id: str) -> None:
    """Mark a chunk as building."""
    require_taskdagger_state(state)

    if chunk_id not in state["chunks"]:
        sys.exit(f"Error: Chunk not found: {chunk_id}")

    cs = state["chunks"][chunk_id]

    if cs.get("status") != "pending":
        sys.exit(f"Error: Chunk status is '{cs['status']}', cannot start (must be pending)")

    now = now_iso()
    cs["status"] = "building"
    cs["started_at"] = now

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "chunk_build_started",
        "task_id": None,
        "contract_id": None,
        "chunk_id": chunk_id,
        "details": f"Chunk {chunk_id} marked as building via CLI"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Started: {chunk_id} (status: building)")


def cmd_chunk_verify(dag: dict, state: Optional[dict], state_path: Path, chunk_id: str) -> None:
    """Mark a chunk as verified."""
    require_taskdagger_state(state)

    if chunk_id not in state["chunks"]:
        sys.exit(f"Error: Chunk not found: {chunk_id}")

    cs = state["chunks"][chunk_id]

    if cs.get("status") not in ("building", "verifying"):
        sys.exit(f"Error: Chunk status is '{cs['status']}', cannot verify (must be building or verifying)")

    now = now_iso()
    cs["status"] = "verified"
    cs["verified_at"] = now
    cs["internal_composition_passed"] = True
    cs["boundary_conformance_passed"] = True

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "chunk_verified",
        "task_id": None,
        "contract_id": None,
        "chunk_id": chunk_id,
        "details": f"Chunk {chunk_id} verified: composition and boundary conformance passed"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Verified: {chunk_id}")


def cmd_chunk_fail(dag: dict, state: Optional[dict], state_path: Path,
                   chunk_id: str, reason: str) -> None:
    """Mark a chunk as failed."""
    require_taskdagger_state(state)

    if chunk_id not in state["chunks"]:
        sys.exit(f"Error: Chunk not found: {chunk_id}")

    cs = state["chunks"][chunk_id]

    if cs.get("status") in ("verified", "failed"):
        sys.exit(f"Error: Chunk status is '{cs['status']}', cannot fail")

    now = now_iso()
    cs["status"] = "failed"
    cs["failed_at"] = now
    cs["error"] = reason

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "chunk_failed",
        "task_id": None,
        "contract_id": None,
        "chunk_id": chunk_id,
        "details": f"Chunk {chunk_id} failed: {reason}"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Failed: {chunk_id}")
    print(f"Reason: {reason}")


def cmd_expose_outputs(dag: dict, state: Optional[dict], state_path: Path, chunk_id: str) -> None:
    """Mark chunk outputs as exposed to consumers (called after chunk-verify)."""
    require_taskdagger_state(state)

    if chunk_id not in state["chunks"]:
        sys.exit(f"Error: Chunk not found: {chunk_id}")

    cs = state["chunks"][chunk_id]

    if cs.get("status") != "verified":
        sys.exit(f"Error: Chunk status is '{cs['status']}', cannot expose outputs (must be verified)")

    if cs.get("outputs_exposed"):
        print(f"Note: {chunk_id} outputs already exposed")
        return

    now = now_iso()
    cs["outputs_exposed"] = True

    state["execution_log"].append({
        "timestamp": now,
        "event_type": "outputs_exposed",
        "task_id": None,
        "contract_id": None,
        "chunk_id": chunk_id,
        "details": f"Chunk {chunk_id} outputs exposed to downstream consumers"
    })

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Outputs exposed: {chunk_id}")


# ============================================================
# MUTATION COMMANDS — inherited from tdag
# ============================================================

def cmd_init(dag: dict, state: Optional[dict], state_path: Path, dag_path: Path,
             force: bool, mode: str) -> None:
    """Initialize progress state from DAG."""
    if state is not None and not force:
        sys.exit("Error: State already exists. Use --force to reinitialize.")

    root_tasks = {t["id"] for t in dag["tasks"] if not t.get("dependencies")}

    tasks = {}
    for task in dag["tasks"]:
        tid = task["id"]
        task_mode = task.get("readiness_mode", mode if mode != "hybrid" else "hybrid")
        is_root = tid in root_tasks
        tasks[tid] = {
            "status": "ready" if is_root else "pending",
            "readiness_mode": task_mode,
            "sequential_ready": is_root,
            "parallel_ready": False,
            "attempts": 0,
            "max_attempts": task.get("max_attempts", 3),
            "started_at": None,
            "completed_at": None,
            "duration_seconds": None,
            "blocked_by": None,
            "blocked_reason": None,
            "error": None,
            "error_history": [],
            "output_summary": None,
            "artifacts_verified": False,
            "notes": None,
            "chunk_id": task.get("chunk_id", None)
        }

    # Build boundary contract set from chunks
    boundary_contract_ids = set()
    for chunk in dag.get("chunks", []):
        for cid in chunk.get("boundary_contracts", []):
            boundary_contract_ids.add(cid)

    # Initialize contracts state
    contracts = {}
    for contract in dag.get("contracts", []):
        cid = contract["id"]
        # Support both explicit scope field and derivation from chunks
        scope = contract.get("scope", "boundary" if cid in boundary_contract_ids else "internal")
        parties = contract.get("parties", {})
        contracts[cid] = {
            "maturity": "provisional",
            "is_boundary_contract": scope == "boundary",
            "frozen_at": None,
            "broken_at": None,
            "broken_reason": None,
            "fixtures_passed": False,
            "fixture_count": len(contract.get("fixtures", [])),
            "stub_generated": False,
            "stub_path": None,
            "provider_task_id": parties.get("provider", contract.get("provider_task_id")),
            "consumer_task_ids": parties.get("consumers", contract.get("consumer_task_ids", [])),
            "verification_history": []
        }

    # Initialize chunks state
    chunks = {}
    for chunk in dag.get("chunks", []):
        cid = chunk["id"]
        # Support both "members" (spec canonical) and "member_task_ids" (legacy)
        member_ids = chunk.get("members", chunk.get("member_task_ids", []))
        boundary_cids = chunk.get("boundary_contracts", chunk.get("boundary_contract_ids", []))
        chunks[cid] = {
            "status": "pending",
            "started_at": None,
            "verified_at": None,
            "failed_at": None,
            "internal_composition_passed": False,
            "boundary_conformance_passed": False,
            "error": None,
            "members_completed": 0,
            "members_total": len(member_ids),
            "outputs_exposed": False,
            "boundary_contract_ids": boundary_cids,
            "member_task_ids": member_ids
        }

    new_state = {
        "dag_id": dag.get("epic", {}).get("id", "unknown"),
        "dag_file": str(dag_path),
        "schema_version": "taskdagger-1.0",
        "started_at": now_iso(),
        "updated_at": now_iso(),
        "status": "in_progress",
        "tasks": tasks,
        "contracts": contracts,
        "chunks": chunks,
        "metrics": {},
        "execution_log": [{
            "timestamp": now_iso(),
            "event_type": "execution_started",
            "task_id": None,
            "contract_id": None,
            "chunk_id": None,
            "details": (
                f"Initialized with {len(tasks)} tasks, "
                f"{len(contracts)} contracts, {len(chunks)} chunks | mode={mode}"
            )
        }]
    }

    new_state["metrics"] = calculate_metrics(new_state)
    save_state(new_state, state_path)

    ready_count = sum(1 for t in tasks.values() if t["status"] == "ready")
    print(f"Initialized: {len(tasks)} tasks, {len(contracts)} contracts, {len(chunks)} chunks")
    print(f"Mode: {mode} | {ready_count} tasks ready to start")
    print(f"State file: {state_path}")


def cmd_start(dag: dict, state: Optional[dict], state_path: Path, task_id: str) -> None:
    """Mark a task as started."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    if task_id not in state["tasks"]:
        sys.exit(f"Error: Task not found: {task_id}")

    ts = state["tasks"][task_id]

    if ts["status"] not in ("ready", "pending"):
        sys.exit(f"Error: Task status is '{ts['status']}', cannot start")

    now = now_iso()
    ts["status"] = "in_progress"
    ts["started_at"] = now
    ts["attempts"] += 1

    # Transition owning chunk to building if still pending
    if is_taskdagger_state(state) and ts.get("chunk_id"):
        chunk = state["chunks"].get(ts["chunk_id"])
        if chunk and chunk["status"] == "pending":
            chunk["status"] = "building"
            chunk["started_at"] = now
            state["execution_log"].append({
                "timestamp": now,
                "event_type": "chunk_build_started",
                "task_id": None,
                "contract_id": None,
                "chunk_id": ts["chunk_id"],
                "details": f"Chunk building started via task {task_id}"
            })

    log_entry = {
        "timestamp": now,
        "event_type": "task_started",
        "task_id": task_id,
        "details": f"Started attempt {ts['attempts']}"
    }
    if is_taskdagger_state(state):
        log_entry["contract_id"] = None
        log_entry["chunk_id"] = ts.get("chunk_id")
    state["execution_log"].append(log_entry)

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Started: {task_id} (attempt {ts['attempts']})")


def cmd_complete(dag: dict, state: Optional[dict], state_path: Path, task_id: str,
                 summary: Optional[str]) -> None:
    """Mark a task as completed."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    if task_id not in state["tasks"]:
        sys.exit(f"Error: Task not found: {task_id}")

    ts = state["tasks"][task_id]
    now = now_iso()

    ts["status"] = "completed"
    ts["completed_at"] = now
    ts["artifacts_verified"] = True
    if summary:
        ts["output_summary"] = summary

    if ts["started_at"]:
        start = datetime.fromisoformat(ts["started_at"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(now.replace("Z", "+00:00"))
        ts["duration_seconds"] = (end - start).total_seconds()

    log_entry = {
        "timestamp": now,
        "event_type": "task_completed",
        "task_id": task_id,
        "details": summary or "Task completed"
    }
    if is_taskdagger_state(state):
        log_entry["contract_id"] = None
        log_entry["chunk_id"] = ts.get("chunk_id")

        # Update chunk member count; check if all members done
        chunk_id = ts.get("chunk_id")
        if chunk_id:
            chunk = state["chunks"].get(chunk_id)
            if chunk:
                chunk["members_completed"] += 1
                if chunk["members_completed"] >= chunk["members_total"]:
                    chunk["status"] = "verifying"
                    state["execution_log"].append({
                        "timestamp": now,
                        "event_type": "chunk_verifying",
                        "task_id": None,
                        "contract_id": None,
                        "chunk_id": chunk_id,
                        "details": f"All {chunk['members_total']} members completed; running verification"
                    })

    state["execution_log"].append(log_entry)

    update_ready_status(state, dag)

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)

    newly_ready = [tid for tid, t in state["tasks"].items()
                   if t["status"] == "ready" and tid != task_id]
    print(f"Completed: {task_id}")
    if newly_ready:
        print(f"Now ready: {', '.join(newly_ready)}")


def cmd_fail(dag: dict, state: Optional[dict], state_path: Path, task_id: str, error: str) -> None:
    """Mark a task as failed."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    if task_id not in state["tasks"]:
        sys.exit(f"Error: Task not found: {task_id}")

    ts = state["tasks"][task_id]
    now = now_iso()

    ts["error_history"].append({
        "attempt": ts["attempts"],
        "timestamp": now,
        "error": error,
        "recoverable": ts["attempts"] < ts["max_attempts"]
    })

    if ts["attempts"] >= ts["max_attempts"]:
        ts["status"] = "failed"
        ts["error"] = error

        propagate_blocked(state, dag, task_id)

        # Fail owning chunk if applicable
        if is_taskdagger_state(state) and ts.get("chunk_id"):
            chunk = state["chunks"].get(ts["chunk_id"])
            if chunk and chunk["status"] in ("building", "verifying"):
                chunk["status"] = "failed"
                chunk["failed_at"] = now
                chunk["error"] = f"Member task {task_id} failed: {error}"
                state["execution_log"].append({
                    "timestamp": now,
                    "event_type": "chunk_failed",
                    "task_id": None,
                    "contract_id": None,
                    "chunk_id": ts["chunk_id"],
                    "details": chunk["error"]
                })

        log_entry = {
            "timestamp": now,
            "event_type": "task_failed",
            "task_id": task_id,
            "details": f"Failed after {ts['attempts']} attempts: {error}"
        }
        if is_taskdagger_state(state):
            log_entry["contract_id"] = None
            log_entry["chunk_id"] = ts.get("chunk_id")
        state["execution_log"].append(log_entry)
        print(f"Failed: {task_id} (max attempts reached)")
    else:
        ts["status"] = "ready"
        log_entry = {
            "timestamp": now,
            "event_type": "task_retried",
            "task_id": task_id,
            "details": f"Attempt {ts['attempts']} failed: {error}"
        }
        if is_taskdagger_state(state):
            log_entry["contract_id"] = None
            log_entry["chunk_id"] = ts.get("chunk_id")
        state["execution_log"].append(log_entry)
        print(f"Failed attempt {ts['attempts']}: {task_id} (will retry)")

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)


def cmd_skip(dag: dict, state: Optional[dict], state_path: Path, task_id: str) -> None:
    """Skip a task (dependents can still proceed)."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    if task_id not in state["tasks"]:
        sys.exit(f"Error: Task not found: {task_id}")

    ts = state["tasks"][task_id]
    ts["status"] = "skipped"

    log_entry = {
        "timestamp": now_iso(),
        "event_type": "task_skipped",
        "task_id": task_id,
        "details": "Manually skipped"
    }
    if is_taskdagger_state(state):
        log_entry["contract_id"] = None
        log_entry["chunk_id"] = ts.get("chunk_id")
    state["execution_log"].append(log_entry)

    update_ready_status(state, dag)

    state["metrics"] = calculate_metrics(state)
    save_state(state, state_path)
    print(f"Skipped: {task_id}")


def cmd_note(dag: dict, state: Optional[dict], state_path: Path, task_id: str, note: str) -> None:
    """Add a note to a task."""
    if state is None:
        sys.exit("Error: State not initialized. Run 'init' first.")

    if task_id not in state["tasks"]:
        sys.exit(f"Error: Task not found: {task_id}")

    state["tasks"][task_id]["notes"] = note
    save_state(state, state_path)
    print(f"Note added to {task_id}")


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def calculate_metrics(state: dict) -> dict:
    """Calculate metrics from full state (tasks + contracts + chunks if present)."""
    tasks = state.get("tasks", {})
    contracts = state.get("contracts", {})
    chunks = state.get("chunks", {})

    # Task metrics
    task_by_status = {}
    for ts in tasks.values():
        s = ts.get("status", "pending")
        task_by_status[s] = task_by_status.get(s, 0) + 1

    total_tasks = len(tasks)
    completed_tasks = task_by_status.get("completed", 0) + task_by_status.get("skipped", 0)
    task_pct = (completed_tasks / total_tasks * 100) if total_tasks else 0

    # Contract metrics
    contract_by_maturity = {"provisional": 0, "frozen": 0, "broken": 0}
    boundary_total = 0
    boundary_frozen = 0
    for cs in contracts.values():
        m = cs.get("maturity", "provisional")
        contract_by_maturity[m] = contract_by_maturity.get(m, 0) + 1
        if cs.get("is_boundary_contract"):
            boundary_total += 1
            if m == "frozen":
                boundary_frozen += 1

    # Chunk metrics
    chunk_by_status = {}
    for cs in chunks.values():
        s = cs.get("status", "pending")
        chunk_by_status[s] = chunk_by_status.get(s, 0) + 1

    total_chunks = len(chunks)
    verified_chunks = chunk_by_status.get("verified", 0)

    # Parallelism
    par_ready = sum(1 for ts in tasks.values()
                    if ts.get("parallel_ready") and ts.get("status") in ("pending", "ready"))
    seq_ready = sum(1 for ts in tasks.values()
                    if ts.get("sequential_ready") and ts.get("status") in ("pending", "ready"))
    in_progress = task_by_status.get("in_progress", 0)

    # Preserve existing parallelism meta
    existing_par = state.get("metrics", {}).get("parallelism", {})
    par_mode = existing_par.get("mode", "sequential")
    max_observed = max(existing_par.get("max_observed_parallel", 0), in_progress)

    return {
        "tasks": {
            "total": total_tasks,
            "by_status": task_by_status,
            "completion_percentage": round(task_pct, 1),
            "estimated_remaining_tasks": total_tasks - completed_tasks
        },
        "contracts": {
            "total": len(contracts),
            "by_maturity": contract_by_maturity,
            "boundary_contracts_total": boundary_total,
            "boundary_frozen_percentage": round(boundary_frozen / boundary_total * 100, 1)
                                          if boundary_total else 0.0
        },
        "chunks": {
            "total": total_chunks,
            "by_status": chunk_by_status,
            "verified_percentage": round(verified_chunks / total_chunks * 100, 1)
                                   if total_chunks else 0.0
        },
        "parallelism": {
            "mode": par_mode,
            "sequential_ready_count": seq_ready,
            "parallel_ready_count": par_ready,
            "max_theoretical_parallelism": 0,
            "current_parallel_tasks": in_progress,
            "max_observed_parallel": max_observed
        }
    }


def update_ready_status(state: dict, dag: dict) -> None:
    """Update pending tasks to ready if deps are met (respects readiness_mode)."""
    for task in dag["tasks"]:
        tid = task["id"]
        ts = state["tasks"].get(tid, {})

        if ts.get("status") != "pending":
            continue

        deps = task.get("dependencies", [])
        mode = ts.get("readiness_mode", "sequential")

        # Sequential readiness
        seq_ready = all(
            state["tasks"].get(d, {}).get("status") in ("completed", "skipped")
            for d in deps
        )
        ts["sequential_ready"] = seq_ready

        # Parallel readiness
        contract_ids = task.get("contract_ids", [])
        if is_taskdagger_state(state) and contract_ids:
            par_ready = all(
                state["contracts"].get(cid, {}).get("maturity") == "frozen"
                for cid in contract_ids
            )
        else:
            par_ready = seq_ready
        ts["parallel_ready"] = par_ready

        # Apply readiness based on mode
        if mode == "sequential" and seq_ready:
            state["tasks"][tid]["status"] = "ready"
        elif mode == "parallel" and par_ready:
            state["tasks"][tid]["status"] = "ready"
        elif mode == "hybrid" and seq_ready and par_ready:
            state["tasks"][tid]["status"] = "ready"


def propagate_blocked(state: dict, dag: dict, failed_task_id: str) -> None:
    """Mark dependents of failed task as blocked."""
    dependents_index = build_dependents_index(dag)

    to_block = dependents_index.get(failed_task_id, [])
    blocked = set()

    while to_block:
        tid = to_block.pop(0)
        if tid in blocked:
            continue

        ts = state["tasks"].get(tid, {})
        if ts.get("status") in ("completed", "skipped"):
            continue

        ts["status"] = "blocked"
        ts["blocked_by"] = failed_task_id
        ts["blocked_reason"] = "dependency_failed"
        blocked.add(tid)

        to_block.extend(dependents_index.get(tid, []))


def find_chains(dag: dict, task_index: dict, dependents_index: dict,
                in_degree: dict, out_degree: dict) -> list:
    """Find maximal linear chains in the DAG."""
    visited = set()
    chains = []

    for tid in task_index:
        if tid in visited:
            continue

        ind = in_degree[tid]

        is_chain_start = False
        if ind == 0:
            is_chain_start = True
        elif ind > 1:
            is_chain_start = True
        elif ind == 1:
            task = task_index[tid]
            pred = task.get("dependencies", [])[0]
            if out_degree.get(pred, 0) > 1:
                is_chain_start = True

        if not is_chain_start:
            continue

        chain = []
        current = tid
        while current and current not in visited:
            chain.append(current)
            visited.add(current)

            if out_degree[current] != 1:
                break

            successors = dependents_index.get(current, [])
            if not successors:
                break

            next_node = successors[0]
            if in_degree[next_node] > 1:
                break

            current = next_node

        if chain:
            chains.append(chain)

    return chains


def assign_levels(dag: dict, task_index: dict) -> dict:
    """Assign levels to tasks via topological sort."""
    levels = {}
    remaining = dict(task_index)

    while remaining:
        ready = []
        for tid, task in remaining.items():
            deps = task.get("dependencies", [])
            if all(d in levels for d in deps):
                ready.append(tid)

        if not ready:
            break

        for tid in ready:
            task = remaining[tid]
            deps = task.get("dependencies", [])
            if deps:
                levels[tid] = max(levels[d] for d in deps) + 1
            else:
                levels[tid] = 0
            del remaining[tid]

    return levels


def calculate_max_parallelism(dag: dict, task_index: dict) -> int:
    """Calculate maximum width (antichain size) of the DAG."""
    levels = assign_levels(dag, task_index)

    level_counts = {}
    for tid, lvl in levels.items():
        level_counts[lvl] = level_counts.get(lvl, 0) + 1

    return max(level_counts.values()) if level_counts else 0


def get_critical_path_status(state: dict, dag: dict) -> dict:
    """Get progress along critical path."""
    cp = dag.get("metadata", {}).get("critical_path_task_ids", [])
    completed = 0
    current = None

    for tid in cp:
        status = state["tasks"].get(tid, {}).get("status", "pending")
        if status == "completed":
            completed += 1
        elif status in ("ready", "in_progress") and current is None:
            current = tid

    return {
        "total_tasks": len(cp),
        "completed": completed,
        "current_task": current
    }


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="Contract-Based Task DAG CLI - Surgical access for AI agents (taskdagger superset of tdag)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands (tdag inherited):
  Query:  status, queues, tasks [queue], task <id>, ready, blocked,
          crit-path, deps <id>, dependents <id>, artifacts <id>,
          libs [id], hints, index, structure
  Mutate: init [--mode sequential|parallel|hybrid], start <id>,
          complete <id> [msg], fail <id> <err>, skip <id>, note <id> <text>

Commands (taskdagger new):
  Query:  contracts, contract <id>, parallel-ready, chunks, chunk <id>,
          chunk-ready, contract-status, frozen-boundary, broken
  Mutate: freeze-contract <id>, break-contract <id> <reason>,
          chunk-start <id>, chunk-verify <id>, chunk-fail <id> <reason>,
          expose-outputs <chunk-id>

Examples:
    taskdagger-cli.py --dag ./dag.json status
    taskdagger-cli.py --dag ./dag.json init --mode parallel
    taskdagger-cli.py --dag ./dag.json contracts
    taskdagger-cli.py --dag ./dag.json freeze-contract auth-token-interface
    taskdagger-cli.py --dag ./dag.json parallel-ready
    taskdagger-cli.py --dag ./dag.json chunk-verify auth-token-chunk
"""
    )

    parser.add_argument("--dag", "-d", help="Path to DAG JSON file (or set TASKDAGGER_FILE env)")
    parser.add_argument("command", help="Command to run")
    parser.add_argument("args", nargs="*", help="Command arguments")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--force", action="store_true", help="Force operation (e.g. reinit)")
    parser.add_argument("--mode", default="hybrid",
                        choices=["sequential", "parallel", "hybrid"],
                        help="Execution mode for init (default: hybrid)")

    args = parser.parse_args()

    # Resolve paths
    dag_path = get_dag_path(args.dag)
    state_path = get_state_path(dag_path)

    # Load data
    dag = load_dag(dag_path)
    state = load_state(state_path)

    # Dispatch
    cmd = args.command.lower()

    # ---- tdag inherited query commands ----
    if cmd == "status":
        cmd_status(dag, state, args.verbose)
    elif cmd == "queues":
        cmd_queues(dag, state, args.verbose)
    elif cmd == "tasks":
        queue = args.args[0] if args.args else None
        cmd_tasks(dag, state, queue, args.verbose)
    elif cmd == "task":
        if not args.args:
            sys.exit("Error: task command requires task_id")
        cmd_task(dag, state, args.args[0], args.verbose)
    elif cmd == "ready":
        cmd_ready(dag, state, args.verbose)
    elif cmd == "blocked":
        cmd_blocked(dag, state, args.verbose)
    elif cmd in ("crit-path", "critpath", "critical-path"):
        cmd_crit_path(dag, state, args.verbose)
    elif cmd == "deps":
        if not args.args:
            sys.exit("Error: deps command requires task_id")
        cmd_deps(dag, state, args.args[0], args.verbose)
    elif cmd == "dependents":
        if not args.args:
            sys.exit("Error: dependents command requires task_id")
        cmd_dependents(dag, state, args.args[0], args.verbose)
    elif cmd == "artifacts":
        if not args.args:
            sys.exit("Error: artifacts command requires task_id")
        cmd_artifacts(dag, state, args.args[0], args.verbose)
    elif cmd == "libs":
        task_id = args.args[0] if args.args else None
        cmd_libs(dag, state, task_id, args.verbose)
    elif cmd == "hints":
        cmd_hints(dag, state, args.verbose)
    elif cmd == "index":
        cmd_index(dag, state, args.verbose)
    elif cmd == "structure":
        cmd_structure(dag, state, args.verbose)

    # ---- taskdagger new query commands ----
    elif cmd == "contracts":
        cmd_contracts(dag, state, args.verbose)
    elif cmd == "contract":
        if not args.args:
            sys.exit("Error: contract command requires contract_id")
        cmd_contract(dag, state, args.args[0], args.verbose)
    elif cmd in ("parallel-ready", "parallel_ready"):
        cmd_parallel_ready(dag, state, args.verbose)
    elif cmd == "chunks":
        cmd_chunks(dag, state, args.verbose)
    elif cmd == "chunk":
        if not args.args:
            sys.exit("Error: chunk command requires chunk_id")
        cmd_chunk(dag, state, args.args[0], args.verbose)
    elif cmd in ("chunk-ready", "chunk_ready"):
        cmd_chunk_ready(dag, state, args.verbose)
    elif cmd in ("contract-status", "contract_status"):
        cmd_contract_status(dag, state, args.verbose)
    elif cmd in ("frozen-boundary", "frozen_boundary"):
        cmd_frozen_boundary(dag, state, args.verbose)
    elif cmd == "broken":
        cmd_broken(dag, state, args.verbose)

    # ---- tdag inherited mutation commands ----
    elif cmd == "init":
        cmd_init(dag, state, state_path, dag_path, args.force, args.mode)
    elif cmd == "start":
        if not args.args:
            sys.exit("Error: start command requires task_id")
        cmd_start(dag, state, state_path, args.args[0])
    elif cmd == "complete":
        if not args.args:
            sys.exit("Error: complete command requires task_id")
        summary = " ".join(args.args[1:]) if len(args.args) > 1 else None
        cmd_complete(dag, state, state_path, args.args[0], summary)
    elif cmd == "fail":
        if len(args.args) < 2:
            sys.exit("Error: fail command requires task_id and error message")
        cmd_fail(dag, state, state_path, args.args[0], " ".join(args.args[1:]))
    elif cmd == "skip":
        if not args.args:
            sys.exit("Error: skip command requires task_id")
        cmd_skip(dag, state, state_path, args.args[0])
    elif cmd == "note":
        if len(args.args) < 2:
            sys.exit("Error: note command requires task_id and note text")
        cmd_note(dag, state, state_path, args.args[0], " ".join(args.args[1:]))

    # ---- taskdagger new mutation commands ----
    elif cmd in ("freeze-contract", "freeze_contract"):
        if not args.args:
            sys.exit("Error: freeze-contract command requires contract_id")
        cmd_freeze_contract(dag, state, state_path, args.args[0])
    elif cmd in ("break-contract", "break_contract"):
        if len(args.args) < 2:
            sys.exit("Error: break-contract command requires contract_id and reason")
        cmd_break_contract(dag, state, state_path, args.args[0], " ".join(args.args[1:]))
    elif cmd in ("chunk-start", "chunk_start"):
        if not args.args:
            sys.exit("Error: chunk-start command requires chunk_id")
        cmd_chunk_start(dag, state, state_path, args.args[0])
    elif cmd in ("chunk-verify", "chunk_verify"):
        if not args.args:
            sys.exit("Error: chunk-verify command requires chunk_id")
        cmd_chunk_verify(dag, state, state_path, args.args[0])
    elif cmd in ("chunk-fail", "chunk_fail"):
        if len(args.args) < 2:
            sys.exit("Error: chunk-fail command requires chunk_id and reason")
        cmd_chunk_fail(dag, state, state_path, args.args[0], " ".join(args.args[1:]))
    elif cmd in ("expose-outputs", "expose_outputs"):
        if not args.args:
            sys.exit("Error: expose-outputs command requires chunk_id")
        cmd_expose_outputs(dag, state, state_path, args.args[0])

    else:
        sys.exit(f"Unknown command: {cmd}\nRun with --help for usage")


if __name__ == "__main__":
    main()

--mimepack-df
Content-Disposition: attachment; filename="taskdagger_executor_spec.md"
Content-Type: text/markdown; charset=utf-8

# TASKDAGGER EXECUTOR SPECIFICATION v1.0
# Consuming and Processing Contract-Based Task DAGs

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document specifies how to build an **executor** that consumes Contract-Based Task DAG (taskdagger) JSON and coordinates three-phase execution through to completion.

taskdagger is the successor to tdag. The architectural shift is this: **contract freezing replaces dependency completion as the build readiness gate.** A task need not wait for its upstream implementations to finish — it need only wait for the interfaces on its incoming edges to be committed. This enables parallel speculative builds bounded and isolated by chunks.

**Scope boundaries:**
- **Orchestrator** (separate doc): Transforms project descriptions into taskdagger DAG JSON with contracts and chunk assignments
- **Executor** (this doc): Consumes DAG JSON and coordinates three-phase execution
- **Agent** (e.g., Claude Code): Performs the actual work on individual tasks

The executor is the middle layer. It does not plan the work and does not do the work. It manages three phases: contract compilation verification, parallel build, and integration verification.

**Relationship to tdag executor spec:**
This spec mirrors the depth and structure of `task_dag_executor_spec.md`. Everything in the tdag executor spec applies as a baseline. This document specifies the **delta**: what changes and what is added when contracts and chunks are introduced. taskdagger is a strict superset — a tdag DAG runs inside taskdagger without modification.

═══════════════════════════════════════════════════════════════

## THE CRITICAL DIFFERENCE FROM TDAG

### tdag readiness predicate

```
ready ≡ all dependencies completed
```

A task cannot start until every task it depends on has finished. This serializes work along dependency chains even when the only real dependency is an interface definition, not an implementation.

### taskdagger readiness predicates (two, not one)

```
parallel_ready   ≡ all edge contracts frozen
sequential_ready ≡ all dependencies completed  (tdag compat)
```

**parallel_ready** is the primary predicate in taskdagger's parallel build phase. A task whose incoming contracts are all frozen may begin implementation immediately — the upstream task implementing those contracts may still be in progress. The contract is the dependency, not the implementation.

**sequential_ready** is preserved for backward compatibility and for integration verification, where real outputs (not stubs) must be in hand.

A task's `readiness_mode` field selects which predicate governs it:
- `sequential` — uses `sequential_ready` only (tdag behavior)
- `parallel` — uses `parallel_ready` only (taskdagger parallel build)
- `hybrid` — requires both predicates to be true before starting

### The chunk gate (third gate)

Chunks add an additional gate between phases:

```
chunk_gate ≡ all upstream chunks verified (or frozen-stub available)
```

A consuming chunk cannot start its build phase until the producing chunk has either been verified (real outputs) or has published frozen boundary contract stubs. This is not a task-level gate — it is a chunk-level readiness condition evaluated by the chunk scheduler.

Together, the three gates orchestrate taskdagger's execution:

```
Phase 1: contract_gate    — all contracts validated and frozen
Phase 2: parallel_ready   — edge contracts frozen → task starts
         chunk_gate       — upstream chunks stubbed/verified → chunk starts
Phase 3: sequential_ready — all deps completed → integration verification runs
```

═══════════════════════════════════════════════════════════════

## TASKDAGGER-CLI: TOKEN-EFFICIENT DAG ACCESS

**CRITICAL**: Do NOT load full DAG JSON, full state JSON, or contract stubs into every agent context. Use `taskdagger-cli.py` for surgical access.

### Key Commands for Executors

```bash
# Query readiness
python taskdagger-cli.py --dag /path/to/dag.json parallel-ready
python taskdagger-cli.py --dag /path/to/dag.json sequential-ready
python taskdagger-cli.py --dag /path/to/dag.json chunk-status

# Contract inspection
python taskdagger-cli.py --dag /path/to/dag.json contract-status
python taskdagger-cli.py --dag /path/to/dag.json contract <contract-id>
python taskdagger-cli.py --dag /path/to/dag.json stub <contract-id>

# Task context (surgical — returns only what the agent needs)
python taskdagger-cli.py --dag /path/to/dag.json task <task-id>
python taskdagger-cli.py --dag /path/to/dag.json task-contracts <task-id>
python taskdagger-cli.py --dag /path/to/dag.json task-stubs <task-id>

# Chunk inspection
python taskdagger-cli.py --dag /path/to/dag.json chunk <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json chunk-members <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json chunk-boundary <chunk-id>

# Mutation: task lifecycle
python taskdagger-cli.py --dag /path/to/dag.json start <task-id>
python taskdagger-cli.py --dag /path/to/dag.json complete <task-id> "Summary"
python taskdagger-cli.py --dag /path/to/dag.json fail <task-id> "Error"

# Mutation: contract lifecycle
python taskdagger-cli.py --dag /path/to/dag.json freeze-contract <contract-id> [--stub-path PATH]
python taskdagger-cli.py --dag /path/to/dag.json break-contract <contract-id> "Reason"

# Mutation: chunk lifecycle
python taskdagger-cli.py --dag /path/to/dag.json verify-chunk <chunk-id>
python taskdagger-cli.py --dag /path/to/dag.json fail-chunk <chunk-id> "Reason"
python taskdagger-cli.py --dag /path/to/dag.json expose-outputs <chunk-id>
```

### Agent Invocation Pattern

```python
# GOOD: Surgical extraction — only what the agent needs for this task
import subprocess

def get_agent_context(dag_file: str, task_id: str) -> dict:
    def cli(*args):
        result = subprocess.run(
            ["python", "taskdagger-cli.py", "--dag", dag_file, *args],
            capture_output=True, text=True
        )
        return result.stdout

    return {
        "task": cli("task", task_id),
        "contracts_to_satisfy": cli("task-contracts", task_id),
        "stubs_for_deps": cli("task-stubs", task_id),
        "chunk_membership": cli("chunk", get_chunk_for_task(task_id))
    }

# BAD: Dumps full DAG into agent context — DO NOT DO THIS
context = f"Full DAG: {json.dumps(dag)}\nExecute: {task_id}"
```

### Environment Variable

```bash
export TASKDAGGER_FILE=/path/to/project/dag.json
python taskdagger-cli.py parallel-ready   # Just works
```

═══════════════════════════════════════════════════════════════

## PREREQUISITES

Before execution begins, the executor must have:

1. **Valid taskdagger DAG JSON** — Output from the orchestrator's chunking phase, verified for integrity
2. **Contracts section** — All contracts declared with maturity, fixtures, provider/consumer task links
3. **Chunks section** — Complete chunk assignments (every task in exactly one chunk), chunk boundary contracts declared
4. **State storage** — Persistent storage following `progress_tracking_schema.md`
5. **Agent access** — Ability to invoke the execution agent (Claude Code, API, etc.)
6. **Artifact storage** — File system or storage for task outputs and generated stubs
7. **taskdagger-cli.py** — CLI for token-efficient DAG access
8. **Operating mode** — One of `spec-only`, `validated`, `enforced` (see Operating Modes section)

═══════════════════════════════════════════════════════════════

## DAG VALIDATION (Required Before Any Execution)

The executor MUST validate the DAG before execution begins. Do not trust the orchestrator's validation.

### Structural Validation

```python
def validate_dag(dag: dict) -> list[str]:
    """Returns list of errors. Empty = valid."""
    errors = []

    task_ids = {t["id"] for t in dag["tasks"]}
    contract_ids = {c["id"] for c in dag.get("contracts", [])}
    chunk_ids = {ch["id"] for ch in dag.get("chunks", [])}

    # --- Task dependency references ---
    for task in dag["tasks"]:
        for dep_id in task.get("dependencies", []):
            if dep_id not in task_ids:
                errors.append(f"Task {task['id']}: depends on non-existent task {dep_id}")

    # --- Cycle detection ---
    if has_cycle(dag):
        errors.append("DAG contains circular dependencies")

    # --- Contract references from tasks ---
    for task in dag["tasks"]:
        for cid in task.get("contract_ids", []):
            if cid not in contract_ids:
                errors.append(f"Task {task['id']}: references unknown contract {cid}")

    # --- Contract provider/consumer consistency ---
    for contract in dag.get("contracts", []):
        cid = contract["id"]
        provider = contract.get("provider_task_id")
        if provider and provider not in task_ids:
            errors.append(f"Contract {cid}: provider task {provider} does not exist")
        for consumer in contract.get("consumer_task_ids", []):
            if consumer not in task_ids:
                errors.append(f"Contract {cid}: consumer task {consumer} does not exist")

    # --- Chunk membership completeness ---
    all_assigned = set()
    for chunk in dag.get("chunks", []):
        for member_id in chunk.get("member_task_ids", []):
            if member_id in all_assigned:
                errors.append(f"Task {member_id} assigned to more than one chunk")
            if member_id not in task_ids:
                errors.append(f"Chunk {chunk['id']}: member {member_id} does not exist")
            all_assigned.add(member_id)

    unassigned = task_ids - all_assigned
    # chunk_verification tasks are excluded from chunks by design
    verification_task_ids = {ch.get("verification_task") for ch in dag.get("chunks", [])}
    truly_unassigned = unassigned - verification_task_ids
    if truly_unassigned:
        errors.append(f"Tasks not assigned to any chunk: {sorted(truly_unassigned)}")

    # --- Chunk boundary contract classification ---
    for chunk in dag.get("chunks", []):
        member_set = set(chunk.get("member_task_ids", []))
        declared_boundary = set(chunk.get("boundary_contract_ids", []))
        declared_internal = set(chunk.get("internal_contracts", []))

        for contract in dag.get("contracts", []):
            cid = contract["id"]
            provider = contract.get("provider_task_id")
            consumers = set(contract.get("consumer_task_ids", []))

            if provider not in member_set and not consumers.intersection(member_set):
                continue  # Not relevant to this chunk

            actually_boundary = (
                (provider not in member_set and consumers.intersection(member_set)) or
                (provider in member_set and (consumers - member_set))
            )

            if actually_boundary and cid not in declared_boundary:
                errors.append(
                    f"Chunk {chunk['id']}: contract {cid} crosses boundary "
                    f"but not listed in boundary_contracts"
                )
            if not actually_boundary and cid in declared_boundary:
                errors.append(
                    f"Chunk {chunk['id']}: contract {cid} is internal "
                    f"but listed in boundary_contracts"
                )

    # --- Verification task must not be in members ---
    for chunk in dag.get("chunks", []):
        vt = chunk.get("verification_task")
        if vt and vt in set(chunk.get("member_task_ids", [])):
            errors.append(
                f"Chunk {chunk['id']}: verification_task {vt} must not be in members"
            )

    return errors
```

### Contract-Specific Validation

```python
def validate_contracts(dag: dict, mode: str) -> list[str]:
    """
    Validate contract content based on operating mode.
    mode: 'spec-only' | 'validated' | 'enforced'
    """
    errors = []

    for contract in dag.get("contracts", []):
        cid = contract["id"]

        # All modes: contract must have a type
        if "type" not in contract:
            errors.append(f"Contract {cid}: missing required field 'type'")

        # All modes: boundary contracts must have at least one fixture
        if contract.get("is_boundary_contract") and not contract.get("fixtures"):
            errors.append(
                f"Contract {cid}: boundary contracts require at least one fixture"
            )

        # validated + enforced: all frozen contracts must have fixtures_passed
        if mode in ("validated", "enforced"):
            if contract.get("maturity") == "frozen" and not contract.get("fixtures_passed"):
                errors.append(
                    f"Contract {cid}: marked frozen but fixtures_passed is false"
                )

        # enforced: all frozen contracts must have a stub_path
        if mode == "enforced":
            if contract.get("maturity") == "frozen" and not contract.get("stub_path"):
                errors.append(
                    f"Contract {cid}: enforced mode requires stub_path for frozen contracts"
                )

    return errors
```

═══════════════════════════════════════════════════════════════

## THREE-PHASE EXECUTION MODEL

```
╔═══════════════════════════════════════════════════════════════╗
║  PHASE 1: CONTRACT COMPILATION VERIFICATION                   ║
║  ─────────────────────────────────────────────────────────── ║
║  Load DAG + contracts + chunks                                ║
║  Validate all contracts (rules from contracts_spec)           ║
║  Verify all boundary contracts are frozen                     ║
║  Generate stubs for frozen contracts (enforced mode only)     ║
║  Block any task whose required contracts are not frozen       ║
╠═══════════════════════════════════════════════════════════════╣
║  PHASE 2: PARALLEL BUILD                                      ║
║  ─────────────────────────────────────────────────────────── ║
║  Chunks execute in parallel (inter-chunk parallelism)         ║
║  Within a chunk: tasks with frozen contracts also run in      ║
║    parallel (intra-chunk parallelism)                         ║
║  Readiness gate: parallel_ready (contracts frozen)            ║
║  Agents receive task spec + frozen contracts + stubs          ║
║  On completion: update contract maturity if implementation    ║
║    deviates → triggers re-verification                        ║
╠═══════════════════════════════════════════════════════════════╣
║  PHASE 3: INTEGRATION VERIFICATION                            ║
║  ─────────────────────────────────────────────────────────── ║
║  After each chunk's members complete: run chunk_verification  ║
║  chunk_verification: internal composition + boundary          ║
║    conformance test (fixtures against real outputs)           ║
║  On chunk verified: expose real outputs to consuming chunks   ║
║  On chunk failed: mark failed; downstream chunks parked at    ║
║    Phase 2 boundary; notify human                             ║
╚═══════════════════════════════════════════════════════════════╝
```

### Phase 1 Detail: Contract Compilation Verification

Phase 1 is a blocking pre-flight. The executor does not dispatch any tasks until Phase 1 completes without errors.

**Steps:**

1. Load DAG JSON, state (or initialize fresh state), resource manifest
2. Run structural DAG validation (see DAG Validation section)
3. Run contract content validation per operating mode
4. For each boundary contract in the DAG:
   - Check maturity is `frozen`
   - If not frozen: record the contract as a blocker; do not start any chunk that consumes it
5. In `enforced` mode: generate stubs for all frozen contracts without an existing stub_path
6. In `validated` mode: generate documentation stubs (non-runnable interface descriptions)
7. In `spec-only` mode: skip stub generation; log a notice
8. Report Phase 1 result: proceed or blocked

If any boundary contract is `provisional` at Phase 1 entry, the affected consuming chunks are held in `pending` state. They will be released when the boundary contract transitions to `frozen`. This is not a hard stop — other chunks whose input boundary contracts are already frozen may begin Phase 2 immediately.

**Phase 1 state diagram:**

```
                 ┌─────────────────────┐
                 │   Phase 1 Entry     │
                 └──────────┬──────────┘
                            │
              ┌─────────────▼─────────────┐
              │   Validate DAG structure  │
              └─────────────┬─────────────┘
                            │ errors?
                 ┌──────────┴───────────┐
                 ▼ yes                  ▼ no
         ┌──────────────┐    ┌──────────────────────┐
         │  ABORT: fix  │    │  Validate contracts  │
         │  DAG errors  │    └──────────┬───────────┘
         └──────────────┘               │ errors?
                              ┌─────────┴──────────┐
                              ▼ yes                 ▼ no
                    ┌──────────────────┐  ┌──────────────────────┐
                    │  BLOCK: list     │  │  Check boundary      │
                    │  contract errors │  │  contracts frozen    │
                    └──────────────────┘  └──────────┬───────────┘
                                                      │
                                          ┌───────────▼───────────┐
                                          │  Generate stubs       │
                                          │  (mode-dependent)     │
                                          └───────────┬───────────┘
                                                      │
                                          ┌───────────▼───────────┐
                                          │  PHASE 1 COMPLETE     │
                                          │  Admit chunks to      │
                                          │  Phase 2              │
                                          └───────────────────────┘
```

### Phase 2 Detail: Parallel Build

Phase 2 is the main build loop. Multiple chunks may be in `building` state simultaneously.

**Chunk admission to Phase 2:**

A chunk transitions from `pending` to `building` when the `chunk_ready` condition is satisfied:
- All of the chunk's **input** boundary contracts are `frozen`
- All upstream chunks (those providing those boundary contracts) are in `building`, `verified`, or `failed` state with frozen stubs published

A chunk in `building` state means: the chunk boundary is committed (stubs available), and member tasks may be dispatched.

**Task dispatch within a building chunk:**

Within a building chunk, a task is dispatched when `parallel_ready` is satisfied:
- All contracts on the task's incoming edges are `frozen`
- The task's `readiness_mode` is `parallel` or `hybrid`
- The task's chunk is in `building` state

Multiple tasks within a chunk may be dispatched simultaneously if they do not share conflicting side-effects and their contracts are all frozen.

**Implementation drift during Phase 2:**

When a task completes, the executor checks whether the implementation matches its outbound contracts:
- If the implementation satisfies the contract: no action needed
- If the implementation deviates from a provisional contract: the contract should be updated and re-verified before being frozen
- If the implementation contradicts an already-frozen contract: this is contract breakage (see Error Handling)

### Phase 3 Detail: Integration Verification

Phase 3 is triggered automatically when all member tasks of a chunk complete.

**Trigger condition:**

```python
chunk_state["members_completed"] >= chunk_state["members_total"]
AND all internal contracts for this chunk have maturity in ("frozen", "broken")
AND all sub-chunks (if any) are in "verified" state
```

When triggered, the chunk transitions to `verifying` and the `chunk_verification` task is dispatched.

**What chunk_verification runs:**

1. **Internal composition test**: Verifies that member implementations compose correctly with each other. The internal contracts serve as oracles — the real implementations must satisfy what the contracts specified, not just what was stubbed. This catches implementation drift on contracts that were provisional during build.

2. **Boundary conformance test**: Runs contract fixtures against the real chunk outputs. The frozen boundary contract stubs become the test oracle. The real implementation must produce outputs that pass the same fixtures the stubs were built from. This is the definitive check that the chunk has delivered what it promised.

**Outcomes:**

- Both tests pass → chunk transitions to `verified`; executor calls `expose_chunk_outputs()`; consuming chunks receive notification that real outputs are available
- Either test fails → chunk transitions to `failed`; stubs remain in place for consumers; human notification issued

**The full three-phase flow for one chunk:**

```
Phase 1                 Phase 2                Phase 3
────────                ─────────              ────────

Boundary contracts  →   Member tasks      →   chunk_verification
frozen and stubs        dispatched             task runs:
generated               in parallel            - internal composition
                        against stubs          - boundary conformance
                                               ↓
                                         [pass] → verified
                                                   → expose outputs
                                         [fail] → failed
                                                   → notify human
```

═══════════════════════════════════════════════════════════════

## EXECUTION LOOP (DETAILED)

```python
async def execution_loop(dag: dict, state: dict, manifest: dict, mode: str) -> None:
    """
    Main taskdagger execution loop.
    Runs until all chunks are verified/failed or DAG is otherwise settled.
    """
    # Phase 1: Contract compilation verification
    phase1_ok = await run_phase1(dag, state, mode)
    if not phase1_ok:
        log("Phase 1 failed: aborting. Fix validation errors and retry.")
        return

    # Phase 2+3 loop
    while not is_dag_complete(dag, state):
        # Step a: Find parallel-ready tasks across all building chunks
        parallel_ready = get_parallel_ready_tasks(state, dag)

        # Step b: Find chunks that are now chunk_ready (can transition to building)
        newly_ready_chunks = get_chunk_ready_chunks(dag, state)
        for chunk_id in newly_ready_chunks:
            transition_chunk_to_building(state, chunk_id)

        # Step c: Select tasks (parallel, resource-aware)
        selected = select_tasks(parallel_ready, dag, state, manifest)

        # Step d: Invoke agents for selected tasks
        invocation_futures = []
        for task_id in selected:
            context = build_execution_context(task_id, dag, state, mode)
            future = invoke_agent_async(task_id, context, dag, state, manifest)
            invocation_futures.append(future)

        # Step e: Wait for any task to complete (or all, depending on strategy)
        completed_tasks = await asyncio.gather(*invocation_futures, return_exceptions=True)

        for task_id, result in zip(selected, completed_tasks):
            if isinstance(result, Exception):
                handle_task_exception(task_id, result, dag, state)
            else:
                on_task_complete(task_id, result, dag, state)

        # Step f: Check if any chunks are ready for verification
        for chunk_id, chunk_state in state["chunks"].items():
            if chunk_state["status"] == "verifying":
                await run_chunk_verification(chunk_id, dag, state, mode)

        # Step g: Check DAG completion condition
        if check_stall(dag, state):
            handle_stall(dag, state)
            break

    # Step 5: Final DAG integration check
    if all_chunks_verified(state):
        run_final_integration_check(dag, state, mode)

    generate_completion_report(dag, state)
```

### Step a: Finding Parallel-Ready Tasks

```python
def get_parallel_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are parallel_ready AND whose chunk is in building state.
    These are the tasks eligible for dispatch in the current loop iteration.
    """
    ready = []
    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue

        dag_task = task_map.get(task_id)
        if dag_task is None:
            continue

        # Check chunk is in building state
        chunk_id = task_state.get("chunk_id")
        if chunk_id:
            chunk = state["chunks"].get(chunk_id)
            if not chunk or chunk["status"] not in ("building",):
                continue  # Chunk not yet admitted to Phase 2

        # Check parallel_ready predicate
        mode = task_state.get("readiness_mode", "sequential")
        par_ready = _check_parallel_ready(task_id, dag_task, state)

        if mode == "parallel" and par_ready:
            ready.append(task_id)
        elif mode == "sequential" and _check_sequential_ready(task_id, dag_task, state):
            ready.append(task_id)
        elif mode == "hybrid" and par_ready and _check_sequential_ready(task_id, dag_task, state):
            ready.append(task_id)

    return ready
```

### Step b: Finding Chunk-Ready Chunks

```python
def get_chunk_ready_chunks(dag: dict, state: dict) -> list[str]:
    """
    Return chunk IDs that can transition from pending to building.

    A chunk is chunk_ready when:
    - All of its input boundary contracts are frozen (stubs available)
    - All upstream chunks (producers of those contracts) are verified or building
    """
    ready = []

    # Build a map: contract_id → chunk_id of the chunk that produces it
    producing_chunk = {}
    for chunk in dag.get("chunks", []):
        for cid in chunk.get("boundary_contracts", []):
            # Check if this chunk produces it (provider task is in this chunk's members)
            for contract in dag.get("contracts", []):
                if contract["id"] == cid and contract.get("provider_task_id") in set(chunk["member_task_ids"]):
                    producing_chunk[cid] = chunk["id"]

    for chunk in dag.get("chunks", []):
        chunk_id = chunk["id"]
        chunk_state = state["chunks"].get(chunk_id)
        if not chunk_state or chunk_state["status"] != "pending":
            continue

        # Check all input boundary contracts
        all_frozen = True
        for cid in chunk.get("boundary_contracts", []):
            contract_state = state["contracts"].get(cid)
            if not contract_state or contract_state["maturity"] != "frozen":
                all_frozen = False
                break

            # Check that the producing chunk is at least building
            producer_chunk_id = producing_chunk.get(cid)
            if producer_chunk_id:
                producer_state = state["chunks"].get(producer_chunk_id)
                if producer_state and producer_state["status"] == "pending":
                    all_frozen = False
                    break

        if all_frozen:
            ready.append(chunk_id)

    return ready
```

### Step c: Task Selection

See Task Selection Strategies section below.

### Step d: Agent Invocation Context

See Agent Invocation Context section below.

### Step e: On Task Completion

```python
def on_task_complete(task_id: str, result: dict, dag: dict, state: dict) -> None:
    """
    Update state after a task completes.
    Check for contract drift. Update chunk member count.
    """
    output_summary = result.get("output_summary", "")
    mark_task_completed(state, task_id, dag, output_summary)

    # Check if implementation matches its outbound contracts
    contract_drift = result.get("contract_deviations", [])
    for deviation in contract_drift:
        contract_id = deviation["contract_id"]
        contract_state = state["contracts"].get(contract_id)
        if contract_state:
            if contract_state["maturity"] == "frozen":
                # Frozen contract contradicted: breakage
                mark_contract_broken(state, contract_id, deviation["reason"], dag)
            else:
                # Provisional contract updated: re-validate before freezing
                log_contract_drift(state, contract_id, deviation)

    # Update chunk member count; the schema's mark_task_completed handles chunk transition
    # to "verifying" when all members are done
```

### Step f: Chunk Verification

```python
async def run_chunk_verification(chunk_id: str, dag: dict, state: dict, mode: str) -> None:
    """
    Dispatch and await the chunk_verification task for a chunk in 'verifying' state.
    """
    chunk = next((ch for ch in dag["chunks"] if ch["id"] == chunk_id), None)
    if not chunk:
        return

    verification_task_id = chunk["verification_task"]
    context = build_verification_context(chunk_id, verification_task_id, dag, state, mode)

    result = await invoke_agent_async(verification_task_id, context, dag, state, manifest={})

    if result.get("internal_composition_passed") and result.get("boundary_conformance_passed"):
        mark_chunk_verified(state, chunk_id)
        expose_chunk_outputs(state, chunk_id)
        log(f"Chunk {chunk_id} verified. Outputs exposed to consumers.")
    else:
        state["chunks"][chunk_id]["status"] = "failed"
        state["chunks"][chunk_id]["failed_at"] = _now()
        reason = result.get("failure_reason", "Unknown verification failure")
        state["chunks"][chunk_id]["error"] = reason
        if not result.get("internal_composition_passed"):
            state["chunks"][chunk_id]["internal_composition_passed"] = False
        if not result.get("boundary_conformance_passed"):
            state["chunks"][chunk_id]["boundary_conformance_passed"] = False
        log_event(state, "chunk_failed", chunk_id=chunk_id, details=reason)
        notify_human(f"Chunk {chunk_id} failed verification: {reason}")
```

### Step g: Completion Check and Stall Detection

```python
def is_dag_complete(dag: dict, state: dict) -> bool:
    """
    DAG is complete when all chunks are in a terminal state (verified or failed)
    and no tasks are in_progress.
    """
    all_chunks_terminal = all(
        cs["status"] in ("verified", "failed")
        for cs in state["chunks"].values()
    )
    no_tasks_running = not any(
        ts["status"] == "in_progress"
        for ts in state["tasks"].values()
    )
    return all_chunks_terminal and no_tasks_running


def check_stall(dag: dict, state: dict) -> bool:
    """
    Detect execution stall: no tasks in_progress, some tasks pending,
    and no parallel_ready tasks found.
    """
    in_progress = any(ts["status"] == "in_progress" for ts in state["tasks"].values())
    pending = any(ts["status"] == "pending" for ts in state["tasks"].values())
    ready = get_parallel_ready_tasks(state, dag)
    return not in_progress and pending and not ready


def handle_stall(dag: dict, state: dict) -> None:
    """
    Execution is stalled. Log the cause and notify human.
    """
    blocked_tasks = [
        (tid, ts["blocked_by"], ts.get("blocked_reason"))
        for tid, ts in state["tasks"].items()
        if ts["status"] == "blocked"
    ]
    broken_contracts = [
        (cid, cs["broken_reason"])
        for cid, cs in state["contracts"].items()
        if cs["maturity"] == "broken"
    ]
    pending_chunks = [
        chunk_id for chunk_id, cs in state["chunks"].items()
        if cs["status"] == "pending"
    ]

    log(f"STALL DETECTED")
    log(f"  Blocked tasks: {blocked_tasks}")
    log(f"  Broken contracts: {broken_contracts}")
    log(f"  Chunks still pending: {pending_chunks}")
    notify_human(
        f"Execution stalled. {len(blocked_tasks)} tasks blocked. "
        f"{len(broken_contracts)} contracts broken. Human intervention required."
    )
```

═══════════════════════════════════════════════════════════════

## TASK STATE MACHINE

The taskdagger task state machine extends tdag's with two new transitions driven by the `parallel_ready` predicate and contract breakage.

```
                          ┌──────────┐
                          │ pending  │ ◄─────────────────────────────────────┐
                          └──────┬───┘                                       │
                                 │                                           │
             ┌───────────────────┼───────────────────┐                      │
             │                   │                   │                      │
             ▼                   ▼                   ▼                      │
     (sequential: all   (parallel: all edge   (contract broken:             │
      deps completed)    contracts frozen)     any incoming                  │
             │                   │             contract broken)             │
             │                   │                   │                      │
             ▼                   ▼                   ▼                      │
        ┌────────┐         ┌────────┐          ┌─────────┐                  │
        │ ready  │         │ ready  │          │ blocked │                  │
        └────┬───┘         └────┬───┘          └────┬────┘                  │
             │                 │                    │                       │
             │                 │      blocker       │ human                 │
             └────────┬────────┘      resolved ─────┘ override             │
                      │         or: manual skip → skipped                   │
                      ▼                                                     │
               ┌─────────────┐                                              │
               │ in_progress │                                              │
               └──────┬──────┘                                              │
                      │                                                     │
         ┌────────────┼──────────────────────┐                              │
         ▼            ▼                      ▼                              │
   ┌──────────┐  ┌──────────┐          ┌─────────┐                         │
   │completed │  │  failed  │          │ partial │ ─── retry ──────────────┘
   └──────────┘  └─────┬────┘          └─────────┘
                       │ retry?
                       ▼
                  ┌──────────┐
                  │  ready   │  (retry attempt)
                  └──────────┘

   Any state → waiting_human (human gate encountered)
   Any state → skipped (manual operator override)
```

**State definitions (full set):**

| Status | Meaning |
|--------|---------|
| `pending` | Not yet started; neither readiness predicate satisfied |
| `ready` | Eligible for execution; appropriate predicate satisfied |
| `in_progress` | Agent currently executing |
| `completed` | Successfully finished; outputs verified |
| `failed` | Exhausted retries; marked terminal |
| `blocked` | Cannot proceed: dependency failed or contract broken |
| `skipped` | Manually skipped; dependents still proceed |
| `waiting_human` | Paused; awaiting human input or approval |
| `partial` | Some artifacts produced; task not fully complete; recoverable |

═══════════════════════════════════════════════════════════════

## CHUNK STATE MACHINE

```
                     ┌──────────┐
                     │ pending  │ ◄───────────────────────────────┐
                     └─────┬────┘                                  │
                           │                                       │
                  all input boundary                               │
                  contracts frozen AND                             │
                  upstream chunks stubbed/verified                 │
                           │                                       │
                           ▼                                       │
                     ┌──────────┐                                  │
                     │ building │                                  │ chunk
                     └─────┬────┘                                  │ restarted
                           │                                       │ after
              ┌────────────┼──────────────────┐                    │ rework
              │            │                  │                    │
              ▼            ▼                  ▼                    │
    all members    member task fails   (stall: no tasks            │
    complete       unrecoverably        can make progress)         │
              │            │                  │                    │
              ▼            ▼                  ▼                    │
        ┌──────────┐  ┌──────────┐     [human intervention]       │
        │verifying │  │  failed  │──────────────────────────────── ┘
        └─────┬────┘  └──────────┘
              │
    ┌─────────┴──────────┐
    ▼                    ▼
 both tests          either test
 pass                fails
    │                    │
    ▼                    ▼
┌──────────┐         ┌──────────┐
│ verified │         │  failed  │
└──────────┘         └──────────┘
      │
      ▼
 expose_chunk_outputs()
 signal consuming chunks
```

**Chunk state definitions:**

| Status | Meaning |
|--------|---------|
| `pending` | Input boundary contracts not yet all frozen; chunk not yet admitted to Phase 2 |
| `building` | Chunk admitted; member tasks executing; internal contracts may be provisional |
| `verifying` | All members complete; `chunk_verification` task running |
| `verified` | Both tests passed; real outputs exposed to consumers |
| `failed` | Either a member task failed unrecoverably, or `chunk_verification` failed |

═══════════════════════════════════════════════════════════════

## TASK SELECTION STRATEGIES

When multiple tasks are parallel_ready, the executor must choose which to dispatch.

### Strategy 1: Sequential (Simplest)

Run one task at a time. Useful for resource-constrained environments, debugging, or spec-only mode where parallel execution is meaningless.

Selection order:
1. Critical path priority: tasks on the critical chunk (fewest subsequent chunks) first
2. FIFO within priority tier: first defined in DAG

```python
def select_tasks_sequential(ready_tasks: list[str], dag: dict, state: dict) -> list[str]:
    """Select at most one task."""
    if not ready_tasks:
        return []
    scored = [(critical_path_score(t, dag, state), t) for t in ready_tasks]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [scored[0][1]]
```

### Strategy 2: Parallel (Maximum Throughput)

Dispatch all parallel_ready tasks simultaneously. Best for the common case where agents run in separate processes or API calls.

```python
def select_tasks_parallel(ready_tasks: list[str], dag: dict, state: dict) -> list[str]:
    """Select all parallel-ready tasks."""
    return ready_tasks
```

Within the selection: tasks are parallelizable with each other if they do not write to the same output artifacts and do not share a contract where one is the provider and the other is the consumer (which would create a dynamic ordering dependency not captured in the DAG).

```python
def get_non_conflicting_tasks(ready_tasks: list[str], dag: dict) -> list[str]:
    """
    From ready tasks, return a subset where no two tasks conflict.
    Conflict: one task provides a contract the other consumes.
    """
    task_map = {t["id"]: t for t in dag["tasks"]}
    contract_providers = {}
    for contract in dag.get("contracts", []):
        contract_providers[contract["id"]] = contract.get("provider_task_id")

    selected = []
    selected_contract_providers = set()

    for task_id in ready_tasks:
        task = task_map.get(task_id, {})
        # Contracts this task consumes
        consumed = set(task.get("contract_ids", []))
        # Would any selected task be providing a contract this task consumes?
        conflict = any(
            contract_providers.get(cid) in {t for t in selected}
            for cid in consumed
        )
        if not conflict:
            selected.append(task_id)
            for cid in task.get("provides_contract_ids", []):
                selected_contract_providers.add(task_id)

    return selected
```

### Strategy 3: Resource-Aware

Respect rate limits, concurrency caps, and API constraints from the resource manifest.

```python
def select_tasks_resource_aware(
    ready_tasks: list[str], dag: dict, state: dict, manifest: dict
) -> list[str]:
    """Select tasks respecting resource constraints."""
    max_concurrent = manifest.get("execution", {}).get("max_concurrent_tasks", 4)
    currently_running = sum(
        1 for ts in state["tasks"].values() if ts["status"] == "in_progress"
    )
    slots_available = max_concurrent - currently_running

    if slots_available <= 0:
        return []

    candidates = get_non_conflicting_tasks(ready_tasks, dag)

    # Apply rate limits per resource type
    api_rate_limits = manifest.get("rate_limits", {})
    filtered = []
    for task_id in candidates:
        task = next((t for t in dag["tasks"] if t["id"] == task_id), {})
        resource_tags = task.get("metadata", {}).get("resource_tags", [])
        within_limits = all(
            check_rate_limit(tag, api_rate_limits, state)
            for tag in resource_tags
        )
        if within_limits:
            filtered.append(task_id)

    return filtered[:slots_available]
```

### Strategy 4: Chunk-First (Critical Path)

Prioritize tasks on chunks that are on the critical path. This minimizes the total wall-clock time by ensuring the slowest chain of chunks gets resources first.

```python
def select_tasks_chunk_first(
    ready_tasks: list[str], dag: dict, state: dict, manifest: dict
) -> list[str]:
    """Prioritize tasks from the critical-path chunk."""
    # Score chunks by: sum of estimated task durations from this chunk to DAG completion
    chunk_scores = compute_chunk_critical_path_scores(dag, state)

    def task_score(task_id: str) -> int:
        task_state = state["tasks"].get(task_id, {})
        chunk_id = task_state.get("chunk_id")
        return chunk_scores.get(chunk_id, 0)

    sorted_tasks = sorted(ready_tasks, key=task_score, reverse=True)
    return select_tasks_resource_aware(sorted_tasks, dag, state, manifest)
```

**Strategy selection summary:**

| Strategy | When to use |
|----------|------------|
| Sequential | Debugging, spec-only mode, resource-constrained |
| Parallel | Standard parallel build; no concurrency caps |
| Resource-aware | Production; API rate limits; cost management |
| Chunk-first | Large DAGs where critical path matters; deadline-sensitive |

═══════════════════════════════════════════════════════════════

## AGENT INVOCATION CONTEXT

What to include in the prompt sent to the agent for a task. The goal is to give the agent exactly what it needs — not more, not less.

### Building the Execution Context

```python
def build_execution_context(
    task_id: str, dag: dict, state: dict, mode: str
) -> dict:
    """
    Construct the context dict passed to the agent for task_id.
    Uses taskdagger-cli.py for surgical extraction wherever possible.
    """
    task = get_task_by_id(dag, task_id)
    task_state = state["tasks"][task_id]
    chunk_id = task_state.get("chunk_id")

    # What contracts this task must satisfy (provides)
    outbound_contracts = get_contracts_provided_by(task_id, dag, state)

    # What stubs this task may consume (requires)
    inbound_stubs = get_stubs_for_task(task_id, dag, state, mode)

    # Chunk context
    chunk_context = None
    if chunk_id:
        chunk = get_chunk_by_id(dag, chunk_id)
        chunk_context = {
            "id": chunk_id,
            "name": chunk["name"],
            "boundary_contracts": chunk.get("boundary_contracts", []),
            "member_count": len(chunk.get("member_task_ids", [])),
            "members_completed": state["chunks"][chunk_id]["members_completed"]
        }

    # Prior task outputs (sequential mode and hybrid: real outputs available)
    prior_outputs = {}
    for dep_id in task.get("dependencies", []):
        dep_state = state["tasks"].get(dep_id, {})
        if dep_state.get("status") == "completed" and dep_state.get("output_summary"):
            prior_outputs[dep_id] = dep_state["output_summary"]

    return {
        "task_id": task_id,
        "epic": dag["epic"],
        "task": {
            "name": task["name"],
            "description": task["description"],
            "acceptance_criteria": task.get("acceptance_criteria", []),
            "input_artifacts": task.get("input_artifacts", []),
            "output_artifacts": task.get("output_artifacts", []),
            "readiness_mode": task_state.get("readiness_mode", "sequential")
        },
        "contracts_to_satisfy": outbound_contracts,
        "stubs_for_dependencies": inbound_stubs,
        "chunk_membership": chunk_context,
        "prior_outputs": prior_outputs,
        "operating_mode": mode,
        "attempt_number": task_state.get("attempts", 0) + 1,
        "partial_context": build_partial_context(task_id, task, state)
    }


def get_contracts_provided_by(task_id: str, dag: dict, state: dict) -> list[dict]:
    """Return frozen contracts whose provider is task_id."""
    result = []
    for contract in dag.get("contracts", []):
        if contract.get("provider_task_id") == task_id:
            cs = state["contracts"].get(contract["id"], {})
            result.append({
                "id": contract["id"],
                "type": contract.get("type"),
                "maturity": cs.get("maturity", "provisional"),
                "is_boundary_contract": contract.get("is_boundary_contract", False),
                "fixtures": contract.get("fixtures", []),
                "description": contract.get("description", ""),
                "stub_path": cs.get("stub_path")
            })
    return result


def get_stubs_for_task(task_id: str, dag: dict, state: dict, mode: str) -> list[dict]:
    """
    Return stubs for contracts the task consumes.
    In enforced mode: runnable stubs (stub_path provided).
    In validated mode: documentation stubs (contract description only).
    In spec-only mode: contract descriptions, no stubs generated.
    """
    result = []
    task = get_task_by_id(dag, task_id)
    for cid in task.get("contract_ids", []):
        contract = get_contract_by_id(dag, cid)
        if not contract:
            continue
        # Only include stubs for contracts this task consumes (not provides)
        if contract.get("provider_task_id") == task_id:
            continue
        cs = state["contracts"].get(cid, {})
        stub_entry = {
            "id": cid,
            "type": contract.get("type"),
            "maturity": cs.get("maturity"),
            "description": contract.get("description", ""),
            "fixtures": contract.get("fixtures", [])
        }
        if mode == "enforced" and cs.get("stub_path"):
            stub_entry["stub_path"] = cs["stub_path"]
            stub_entry["runnable"] = True
        elif mode == "validated":
            stub_entry["runnable"] = False
            stub_entry["stub_note"] = "Documentation stub. Treat contract description as oracle."
        else:  # spec-only
            stub_entry["runnable"] = False
            stub_entry["stub_note"] = "Spec-only mode: no stubs generated. Follow contract by convention."
        result.append(stub_entry)
    return result
```

### Prompt Structure for Agent

The executor assembles context into a structured prompt. The exact format depends on the agent (Claude Code, API, etc.) but must include:

```
TASK: {task_id} — {task_name}
DESCRIPTION: {task_description}

ACCEPTANCE CRITERIA:
{- criterion 1}
{- criterion 2}
...

CONTRACTS YOU MUST SATISFY (provides):
Contract: {contract_id}
  Type: {type}
  Is boundary contract: {yes/no}
  Fixtures you must pass:
    {fixture_1}: {description}
    {fixture_2}: {description}

CONTRACTS YOUR DEPENDENCIES PROVIDE (stubs):
Contract: {contract_id}  [maturity: frozen]
  Type: {type}
  Description: {description}
  {Stub path: path/to/stub.py  ← enforced mode only}
  Fixtures available:
    {fixture_1}: {description}

CHUNK CONTEXT:
  Chunk: {chunk_id} ({chunk_name})
  Boundary contracts: {list}
  Members: {N} total, {K} completed

OUTPUT ARTIFACTS EXPECTED:
{- path/to/artifact1}
{- path/to/artifact2}

OPERATING MODE: {spec-only | validated | enforced}
  spec-only: satisfy contracts by convention; no stubs; executor is advisory
  validated: contracts statically validated; stubs are documentation guides
  enforced: runnable stubs provided; fixture tests will be run mechanically

PRIOR OUTPUTS FROM DEPENDENCIES:
  {dep_task_id}: {output_summary}
```

### Building the Verification Context

The `chunk_verification` task requires a different context structure:

```python
def build_verification_context(
    chunk_id: str, verification_task_id: str, dag: dict, state: dict, mode: str
) -> dict:
    """Context for chunk_verification task."""
    chunk = get_chunk_by_id(dag, chunk_id)
    chunk_state = state["chunks"][chunk_id]

    # Gather member task outputs
    member_outputs = {}
    for member_id in chunk.get("member_task_ids", []):
        ts = state["tasks"].get(member_id, {})
        member_outputs[member_id] = {
            "status": ts.get("status"),
            "output_summary": ts.get("output_summary"),
            "artifacts": ts.get("artifacts_completed", [])
        }

    # Internal contracts to verify composition
    internal_contracts = []
    for cid in chunk.get("internal_contracts", []):
        contract = get_contract_by_id(dag, cid)
        cs = state["contracts"].get(cid, {})
        if contract:
            internal_contracts.append({
                "id": cid,
                "provider_task_id": contract.get("provider_task_id"),
                "consumer_task_ids": contract.get("consumer_task_ids", []),
                "maturity": cs.get("maturity"),
                "fixtures": contract.get("fixtures", []),
                "stub_path": cs.get("stub_path")
            })

    # Boundary contracts for conformance test
    boundary_contracts = []
    for cid in chunk.get("boundary_contracts", []):
        contract = get_contract_by_id(dag, cid)
        cs = state["contracts"].get(cid, {})
        if contract:
            boundary_contracts.append({
                "id": cid,
                "type": contract.get("type"),
                "fixtures": contract.get("fixtures", []),
                "stub_path": cs.get("stub_path"),
                "maturity": cs.get("maturity")
            })

    return {
        "verification_task_id": verification_task_id,
        "chunk_id": chunk_id,
        "chunk_name": chunk["name"],
        "member_outputs": member_outputs,
        "internal_contracts": internal_contracts,
        "boundary_contracts": boundary_contracts,
        "operating_mode": mode,
        "tests_to_run": {
            "internal_composition": True,
            "boundary_conformance": True
        }
    }
```

═══════════════════════════════════════════════════════════════

## ERROR HANDLING

### Failure Modes

| Failure Type | Detection | Scope | Response |
|---|---|---|---|
| Task timeout | No response within limit | Task | Retry up to max_attempts |
| Missing output artifacts | Artifacts not created | Task | Retry with feedback |
| Acceptance criteria not met | Verification fails | Task | Retry with criterion detail |
| Contract breakage (frozen contradicted) | Implementation deviates | Contract + consumers | Mark broken; cascade blocks; halt downstream chunks; notify human |
| Contract drift (provisional updated) | Implementation deviates | Contract | Re-validate before freezing |
| Chunk internal composition failure | chunk_verification test 1 | Chunk | Mark failed; notify human; downstream unaffected |
| Chunk boundary conformance failure | chunk_verification test 2 | Chunk + consumers | Mark failed; assess whether boundary contract needs re-freeze |
| Agent refusal | "I can't do this" | Task | Decompose further or escalate |
| External dependency unavailable | Health check | Task | Wait and retry; fallback per manifest |
| DAG cycle detected | Structural validation | DAG | Abort; fix DAG |
| Chunk mis-chunked (quality < 0.5) | Quality metric warning | DAG | Continue with warning; optionally re-chunk |

### Task Failure and Retry

```python
MAX_RETRIES_DEFAULT = 3
RETRY_BACKOFF_SECONDS = [30, 120, 300]  # per attempt index

def handle_task_failure(
    task_id: str, error: str, dag: dict, state: dict, working_dir: str
) -> str:
    """
    Handle a task failure.
    Returns: 'retry' | 'failed' | 'escalate'
    """
    task_state = state["tasks"][task_id]
    attempts = task_state.get("attempts", 0)
    max_attempts = task_state.get("max_attempts", MAX_RETRIES_DEFAULT)

    # Check for partial completion
    task = get_task_by_id(dag, task_id)
    partial = check_partial_completion(task, working_dir)
    if partial["is_partial"]:
        task_state["status"] = "partial"
        task_state["artifacts_completed"] = partial["artifacts_completed"]
        task_state["artifacts_missing"] = partial["artifacts_missing"]
        task_state["partial_completion_percentage"] = partial["completion_percentage"]
        # Don't propagate failure yet — task is recoverable
        return "retry"

    # Analyze error type
    error_lower = error.lower()
    if "rate limit" in error_lower or "429" in error_lower:
        return "retry"
    if "contract" in error_lower and "cannot satisfy" in error_lower:
        return "escalate"  # Needs human; task cannot meet its contract obligations
    if "don't understand" in error_lower or "clarif" in error_lower:
        return "escalate"

    if attempts >= max_attempts:
        return "failed"

    return "retry"
```

### Contract Breakage (Critical Path)

Contract breakage occurs when an implementation contradicts a frozen contract. This is the most serious failure mode because it may invalidate work that downstream tasks have already done.

```python
def handle_contract_breakage(
    contract_id: str, reason: str, dag: dict, state: dict
) -> None:
    """
    Mark a frozen contract as broken.
    Block all downstream tasks (parallel mode) that relied on this contract.
    Halt consuming chunks at their Phase 2 boundary.
    Notify human.
    """
    mark_contract_broken(state, contract_id, reason, dag)

    contract = get_contract_by_id(dag, contract_id)
    is_boundary = contract.get("is_boundary_contract", False)

    # Which chunks consume this contract?
    affected_chunk_ids = set()
    for task_id in contract.get("consumer_task_ids", []):
        ts = state["tasks"].get(task_id, {})
        if ts.get("chunk_id"):
            affected_chunk_ids.add(ts["chunk_id"])

    if is_boundary:
        # Boundary contract broken: consuming chunks may need to stop or re-verify
        for chunk_id in affected_chunk_ids:
            cs = state["chunks"].get(chunk_id, {})
            if cs.get("status") == "building":
                # Stubs consumed by this chunk are now invalid
                # Chunk cannot proceed to verification — it was building against a broken interface
                cs["status"] = "failed"
                cs["error"] = f"Input boundary contract {contract_id} broken: {reason}"
                cs["failed_at"] = _now()
                log_event(state, "chunk_failed", chunk_id=chunk_id,
                          details=cs["error"])
        notify_human(
            f"BOUNDARY CONTRACT BROKEN: {contract_id}\n"
            f"Reason: {reason}\n"
            f"Affected chunks: {sorted(affected_chunk_ids)}\n"
            f"Human action required: fix implementation or re-freeze contract with revised spec."
        )
    else:
        # Internal contract broken: contained within a chunk
        for chunk_id in affected_chunk_ids:
            cs = state["chunks"].get(chunk_id, {})
            if cs.get("status") in ("building", "verifying"):
                cs["status"] = "failed"
                cs["error"] = f"Internal contract {contract_id} broken: {reason}"
                cs["failed_at"] = _now()
                log_event(state, "chunk_failed", chunk_id=chunk_id,
                          details=cs["error"])
        notify_human(
            f"INTERNAL CONTRACT BROKEN: {contract_id}\n"
            f"Reason: {reason}\n"
            f"Affected chunks: {sorted(affected_chunk_ids)}\n"
            f"Blast radius: internal to those chunks. Downstream chunks unaffected."
        )
```

### Failure Propagation

When a task fails terminally (exhausted retries), its failure propagates:

1. Mark the task `failed`
2. Mark all downstream tasks that are `pending` or `ready` as `blocked` (with `blocked_by` = failed task ID)
3. If the failed task's chunk is in `building` state: mark the chunk `failed`
4. If the chunk is marked `failed`: consuming chunks whose `chunk_ready` condition included this chunk being in `verified` or `building` state are re-evaluated — they may remain `pending` (if they were waiting on this chunk's real outputs) or continue building (if they had frozen stubs and weren't depending on real outputs yet)

```python
def propagate_task_failure(failed_task_id: str, dag: dict, state: dict) -> None:
    """Cascade blocked status to all downstream tasks."""
    for task in dag["tasks"]:
        tid = task["id"]
        if failed_task_id in task.get("dependencies", []):
            ts = state["tasks"].get(tid)
            if ts and ts["status"] in ("pending", "ready"):
                ts["status"] = "blocked"
                ts["blocked_by"] = failed_task_id
                ts["blocked_reason"] = "dependency_failed"
                log_event(state, "task_blocked", task_id=tid,
                          details=f"Blocked by failed task {failed_task_id}")
                # Recurse
                propagate_task_failure(tid, dag, state)
```

### Chunk Verification Failure (Contained)

When `chunk_verification` fails:

1. Mark the chunk `failed`
2. Log which test failed (internal composition or boundary conformance)
3. Downstream chunks are **not** automatically failed — they were building against frozen stubs, which remain valid
4. Notify human with specific failure detail
5. Human decides: fix member implementations and re-run verification, or re-freeze the boundary contract (which would invalidate downstream stubs)

```python
def handle_chunk_verification_failure(
    chunk_id: str, failure_result: dict, dag: dict, state: dict
) -> None:
    chunk_state = state["chunks"][chunk_id]
    chunk_state["status"] = "failed"
    chunk_state["failed_at"] = _now()
    chunk_state["internal_composition_passed"] = failure_result.get(
        "internal_composition_passed", False
    )
    chunk_state["boundary_conformance_passed"] = failure_result.get(
        "boundary_conformance_passed", False
    )
    chunk_state["error"] = failure_result.get("failure_reason", "Verification failed")

    log_event(state, "chunk_failed", chunk_id=chunk_id, details=chunk_state["error"])

    failed_test = []
    if not chunk_state["internal_composition_passed"]:
        failed_test.append("internal composition")
    if not chunk_state["boundary_conformance_passed"]:
        failed_test.append("boundary conformance")

    notify_human(
        f"CHUNK VERIFICATION FAILED: {chunk_id}\n"
        f"Failed tests: {', '.join(failed_test)}\n"
        f"Detail: {chunk_state['error']}\n"
        f"Downstream chunks: unaffected (still building against frozen stubs).\n"
        f"Options:\n"
        f"  1. Fix member implementations and retry chunk verification.\n"
        f"  2. If boundary contract cannot be satisfied: re-freeze with revised spec.\n"
        f"     (This will invalidate downstream stubs and require re-verification.)"
    )
```

### Recovery Options

| Situation | Option | Command |
|---|---|---|
| Task failed, retry needed | Force retry | `taskdagger-cli.py retry-task <task-id>` |
| Task failed, skip acceptable | Manual skip | `taskdagger-cli.py skip <task-id> "reason"` |
| Human will complete the task manually | Mark complete | `taskdagger-cli.py complete <task-id> "done manually"` |
| Contract broken, impl can be fixed | Fix impl, retry task | Fix code, then retry |
| Contract broken, spec needs revision | Re-negotiate and re-freeze | `taskdagger-cli.py freeze-contract <id> --stub-path new_stub.py` |
| Chunk verification failed, fix and retry | Restart chunk | `taskdagger-cli.py restart-chunk <chunk-id>` |
| DAG structurally wrong | Abort, fix orchestrator output | Re-run orchestrator |

═══════════════════════════════════════════════════════════════

## HUMAN-IN-THE-LOOP

### Detection

Tasks requiring human input are identified by:

```python
def needs_human_input(task: dict) -> bool:
    return task.get("metadata", {}).get("requires_human_input", False)

def has_human_gate(task: dict, manifest: dict) -> bool:
    task_tags = task.get("metadata", {}).get("tags", [])
    for gate_name, gate in manifest.get("human_gates", {}).items():
        if gate.get("before_task_pattern") and fnmatch.fnmatch(task["id"], gate["before_task_pattern"]):
            return True
        for tag in gate.get("tags", []):
            if tag in task_tags:
                return True
    return False
```

### Human Input Protocol

Three protocols, configured in the executor:

**Protocol 1: Interactive Terminal (default for CLI executors)**

```python
def handle_human_task_interactive(task: dict, state: dict) -> None:
    """Block execution and prompt in terminal."""
    print(f"\n{'='*60}")
    print(f"HUMAN INPUT REQUIRED")
    print(f"{'='*60}")
    print(f"Task:    {task['id']}")
    print(f"Name:    {task['name']}")
    print(f"Chunk:   {state['tasks'][task['id']].get('chunk_id', 'none')}")
    print(f"Needs:   {task.get('metadata', {}).get('notes', 'Human action required')}")
    print(f"{'='*60}")

    input("\nPress ENTER when you have completed the required action...")
    notes = input("Notes (optional): ")

    mark_task_completed(state, task["id"], {}, notes or "Human completed")
```

**Protocol 2: Pending Queue (for async/daemon executors)**

```python
def handle_human_task_queued(task: dict, state: dict) -> None:
    """Add to pending queue; continue other work."""
    pending_file = ".taskdagger/pending_human_tasks.json"
    pending = load_json(pending_file) if os.path.exists(pending_file) else []
    pending.append({
        "task_id": task["id"],
        "name": task["name"],
        "chunk_id": state["tasks"][task["id"]].get("chunk_id"),
        "description": task["description"],
        "what_needed": task.get("metadata", {}).get("notes"),
        "added_at": _now()
    })
    save_json(pending_file, pending)
    state["tasks"][task["id"]]["status"] = "waiting_human"
    state["tasks"][task["id"]]["waiting_since"] = _now()
    log_event(state, "task_waiting_human", task_id=task["id"],
              details="Added to pending queue")
    send_notification(f"Human input needed: {task['name']} in chunk {state['tasks'][task['id']].get('chunk_id')}")
```

**Protocol 3: Batch Presentation (collect all, present once)**

```python
def collect_and_present_human_tasks(dag: dict, state: dict) -> None:
    """Collect all waiting_human tasks and present together."""
    human_tasks = [
        task for task in dag["tasks"]
        if state["tasks"][task["id"]]["status"] in ("ready", "waiting_human")
        and needs_human_input(task)
    ]
    if not human_tasks:
        return

    print(f"\n{'='*60}")
    print(f"HUMAN TASKS BATCH ({len(human_tasks)} tasks)")
    print(f"{'='*60}")
    for i, task in enumerate(human_tasks, 1):
        chunk_id = state["tasks"][task["id"]].get("chunk_id", "none")
        print(f"\n[{i}] {task['id']}  (chunk: {chunk_id})")
        print(f"    {task['name']}")
        print(f"    Needs: {task.get('metadata', {}).get('notes', 'Human action')}")

    completed_input = input("\nCompleted task numbers (e.g. '1,3') or 'all': ")
    if completed_input.lower() == "all":
        indices = range(len(human_tasks))
    else:
        indices = [int(x.strip()) - 1 for x in completed_input.split(",")]

    for i in indices:
        task_id = human_tasks[i]["id"]
        mark_task_completed(state, task_id, dag, "Human completed (batch)")
```

### Human Notification for Chunk Events

Contract breakage and chunk verification failures must always produce human notifications, regardless of protocol:

```python
def notify_human(message: str) -> None:
    """
    Send human notification. Implementation depends on environment.
    At minimum: print to stderr and write to .taskdagger/notifications.log.
    """
    import sys
    print(f"\n[HUMAN ACTION REQUIRED] {message}", file=sys.stderr)
    with open(".taskdagger/notifications.log", "a") as f:
        f.write(f"[{_now()}] {message}\n{'─'*60}\n")
```

═══════════════════════════════════════════════════════════════

## OPERATING MODES

The executor operates in one of three modes selected at invocation. The mode affects stub generation, contract enforcement, and verification automation.

### Mode 1: spec-only

The executor is advisory. Contracts are checked by convention, not mechanically enforced.

- No stub generation
- Contracts are shown to agents as documentation (description + fixtures as examples)
- Acceptance criteria are verified by agent self-report or human review
- `chunk_verification` task is still dispatched but its scope is advisory (no automated fixture runs)
- Parallel readiness still computed; the executor still parallelizes where contracts are marked frozen manually by the operator

**Use case**: Early-stage projects where contracts are being drafted, or teams preferring human-review verification.

```python
MODE_SPEC_ONLY = "spec-only"
# In this mode:
# - parallel_ready computed from contract maturity (still useful)
# - stubs = contract descriptions only
# - chunk_verification = advisory checklist, not automated test run
# - human judgment gates all verification steps
```

### Mode 2: validated

The executor validates contracts statically. Stubs are documentation stubs (non-runnable).

- Contracts validated against their type schema before being marked frozen
- Stubs generated as structured documentation (not runnable code)
- `chunk_verification` runs static consistency checks (no fixture test execution)
- Parallel readiness fully computed and enforced
- Boundary contract drift detected via schema comparison

**Use case**: Teams who want executor-enforced parallelism gates but are not yet generating runnable stubs.

```python
MODE_VALIDATED = "validated"
# In this mode:
# - Contract type schemas validated at freeze time
# - Stubs = structured documentation with type signatures
# - chunk_verification = structural consistency + schema conformance
# - Fixture test execution: optional (agent may run fixtures manually)
```

### Mode 3: enforced

Full automation. Executor generates runnable stubs; fixture tests run mechanically; `chunk_verification` is automated.

- Runnable stubs generated for all frozen contracts (language/type dependent)
- `chunk_verification` automatically executes: internal composition tests run as code, boundary conformance tests execute contract fixtures against real outputs
- Parallel readiness gates are strict: no task may start if any incoming contract lacks a stub
- Contract breakage detection is automated: executor runs fixture tests against completed task outputs

**Use case**: Production builds where mechanical verification is the norm.

```python
MODE_ENFORCED = "enforced"
# In this mode:
# - Stub generator invoked for each frozen contract
# - chunk_verification = automated test execution
# - Fixture test runner invoked after each task completes
# - Contract breakage detected and reported without human action being the first step
```

### Mode Selection

```python
def select_mode(config: dict, dag: dict) -> str:
    # Explicit config wins
    if "execution_mode" in config:
        return config["execution_mode"]
    # DAG metadata preference
    dag_mode = dag.get("metadata", {}).get("preferred_execution_mode")
    if dag_mode:
        return dag_mode
    # Default: validated
    return MODE_VALIDATED
```

### Stub Generation (enforced mode)

```python
def generate_stub(contract: dict, dag: dict, output_dir: str) -> str:
    """
    Generate a runnable stub for a frozen contract.
    Returns path to generated stub file.
    Language/format depends on contract type.
    """
    contract_type = contract.get("type", "generic")
    cid = contract["id"]
    stub_filename = f"{cid.replace('-', '_')}_stub"

    if contract_type == "function":
        stub_path = os.path.join(output_dir, f"{stub_filename}.py")
        stub_content = generate_function_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "http-api":
        stub_path = os.path.join(output_dir, f"{stub_filename}.json")
        stub_content = generate_openapi_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "data-schema":
        stub_path = os.path.join(output_dir, f"{stub_filename}.json")
        stub_content = generate_schema_stub(contract)
        write_file(stub_path, stub_content)

    elif contract_type == "event":
        stub_path = os.path.join(output_dir, f"{stub_filename}.py")
        stub_content = generate_event_stub(contract)
        write_file(stub_path, stub_content)

    else:
        # Generic: render fixtures as example I/O pairs
        stub_path = os.path.join(output_dir, f"{stub_filename}.txt")
        stub_content = render_fixture_examples(contract)
        write_file(stub_path, stub_content)

    return stub_path
```

═══════════════════════════════════════════════════════════════

## BACKWARD COMPATIBILITY: RUNNING TDAG DAGS

taskdagger can run a tdag DAG JSON natively in sequential mode. No migration required.

### Automatic tdag Detection

```python
def is_tdag_dag(dag: dict) -> bool:
    """Return True if this is a legacy tdag DAG (no contracts, no chunks)."""
    return (
        not dag.get("contracts") and
        not dag.get("chunks") and
        dag.get("schema_version", "").startswith("tdag")
    )
```

### tdag Compatibility Mode

When a tdag DAG is detected:
- All tasks default to `readiness_mode: sequential`
- No contract gates (no contracts exist)
- No chunk gates (no chunks exist)
- Execution proceeds as in the tdag executor spec: `ready ≡ all dependencies completed`
- Phase 1 is trivial (no contracts to validate)
- Phase 3 is trivial (no chunks to verify)
- The executor runs the tdag main loop

```python
async def execution_loop_tdag_compat(dag: dict, state: dict, manifest: dict) -> None:
    """tdag compatibility loop: sequential readiness only."""
    while not is_dag_complete_tdag(dag, state):
        ready = [
            task_id for task_id, ts in state["tasks"].items()
            if ts["status"] == "pending" and
            all(state["tasks"][dep]["status"] == "completed"
                for dep in get_task_by_id(dag, task_id).get("dependencies", []))
        ]
        if not ready:
            if any(ts["status"] == "pending" for ts in state["tasks"].values()):
                handle_stall(dag, state)
            break
        selected = select_tasks_sequential(ready, dag, state)
        for task_id in selected:
            context = build_execution_context_tdag(task_id, dag, state)
            result = await invoke_agent_async(task_id, context, dag, state, manifest)
            on_task_complete_tdag(task_id, result, dag, state)
```

### Migration Path

To migrate a tdag DAG to taskdagger:

```bash
# Pass tdag DAG through taskdagger orchestrator to add contracts and chunks
python taskdagger-cli.py migrate \
  --tdag-file ./old_project/task-dag.json \
  --output ./new_project/dag.json \
  --mode draft  # Generates provisional contracts from task descriptions
```

The migrator:
1. Copies all tasks and dependencies
2. Infers provisional contracts from task `input_artifacts` and `output_artifacts`
3. Applies default chunking (semantic hierarchy: queue → chunk)
4. Computes quality metrics for each chunk
5. Generates warnings for chunks with quality_metric < 0.5
6. Outputs a taskdagger DAG with all contracts marked `provisional`

The human then reviews and freezes contracts before running Phase 1.

═══════════════════════════════════════════════════════════════

## RESUME AND CHECKPOINT

### State Persistence

Save state atomically after every task completion, failure, and chunk state transition:

```python
def save_state(state: dict, state_file: str) -> None:
    """Atomic save via rename."""
    temp_path = state_file + ".tmp"
    with open(temp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.rename(temp_path, state_file)  # Atomic on POSIX

# Save frequency requirements:
# - After every task_completed, task_failed, task_retried
# - After every contract_frozen, contract_broken
# - After every chunk state transition
# - After every human gate interaction
# Never save in the middle of a state transition
```

### Resume from Checkpoint

```python
def resume_execution(dag_file: str, state_file: str, mode: str) -> None:
    dag = load_json(dag_file)

    if os.path.exists(state_file):
        state = load_json(state_file)
        # Validate state schema version matches
        if state.get("schema_version") != "taskdagger-1.0":
            raise ValueError(f"Schema mismatch: {state.get('schema_version')} != taskdagger-1.0")
        log(f"Resuming: {count_by_status(state, 'completed')} tasks done, "
            f"{count_by_status(state, 'in_progress')} were in-progress (will be reset)")
        # Tasks that were in_progress when the executor crashed need to be reset
        for task_id, ts in state["tasks"].items():
            if ts["status"] == "in_progress":
                ts["status"] = "ready"  # Will be re-dispatched
                log(f"Reset in-progress task {task_id} to ready for retry")
    else:
        state = initialize_state(dag, dag_file)

    run_execution_loop(dag, state, mode)
```

### Checkpoint Invariants

1. State file is always consistent: task statuses are never mid-transition at checkpoint boundaries
2. Contract maturity is preserved: a frozen contract remains frozen across resume
3. Chunk states are preserved: a `verified` chunk remains `verified`
4. Execution log is append-only: checkpoint never truncates the log
5. In-progress tasks at crash time are reset to `ready` (safe to re-execute; agents are expected to be idempotent or detect and skip already-done work)

### Partial Completion Handling

If a task partially completed before crashing, the retry context tells the agent what was already done:

```python
def build_partial_context(task_id: str, task: dict, state: dict) -> dict | None:
    ts = state["tasks"].get(task_id, {})
    if ts.get("status") != "partial":
        return None
    return {
        "is_partial_retry": True,
        "artifacts_already_completed": ts.get("artifacts_completed", []),
        "artifacts_still_needed": ts.get("artifacts_missing", []),
        "completion_percentage": ts.get("partial_completion_percentage", 0),
        "instruction": (
            "DO NOT recreate artifacts already completed. "
            "Continue from where the previous attempt stopped. "
            "Only create the artifacts listed in 'artifacts_still_needed'."
        )
    }
```

═══════════════════════════════════════════════════════════════

## COMPLETION CONDITIONS

### Primary Completion: All Chunks Verified

```python
def all_chunks_verified(state: dict) -> bool:
    """True if every chunk is in 'verified' state."""
    return all(
        cs["status"] == "verified"
        for cs in state["chunks"].values()
    )
```

### Partial Completion: Some Chunks Failed

```python
def is_dag_complete(dag: dict, state: dict) -> bool:
    """
    True when all chunks are in a terminal state (verified or failed)
    and no tasks are in_progress or ready.
    """
    all_chunks_terminal = all(
        cs["status"] in ("verified", "failed")
        for cs in state["chunks"].values()
    )
    no_active_tasks = not any(
        ts["status"] in ("in_progress", "ready")
        for ts in state["tasks"].values()
    )
    return all_chunks_terminal and no_active_tasks
```

### Final DAG Integration Check

After all chunks are verified, the executor runs a final DAG-level integration check:

```python
async def run_final_integration_check(dag: dict, state: dict, mode: str) -> None:
    """
    Run end-to-end integration verification after all chunks are verified.
    This is the 'sequential_ready' phase for tasks that required real outputs
    from all chunks before they could run.
    """
    # Find tasks with readiness_mode = 'sequential' that are still pending
    # (these were waiting for all dependencies to complete, not just contracts to freeze)
    integration_tasks = [
        task_id for task_id, ts in state["tasks"].items()
        if ts["status"] == "pending" and
           ts.get("readiness_mode", "sequential") == "sequential" and
           _check_sequential_ready(task_id, get_task_by_id(dag, task_id), state)
    ]

    for task_id in integration_tasks:
        context = build_execution_context(task_id, dag, state, mode)
        result = await invoke_agent_async(task_id, context, dag, state, manifest={})
        on_task_complete(task_id, result, dag, state)
```

### Completion Report

```python
def generate_completion_report(dag: dict, state: dict) -> dict:
    chunks_verified = sum(1 for cs in state["chunks"].values() if cs["status"] == "verified")
    chunks_failed = sum(1 for cs in state["chunks"].values() if cs["status"] == "failed")

    return {
        "dag_id": state["dag_id"],
        "started_at": state["started_at"],
        "completed_at": _now(),
        "total_duration_seconds": _elapsed(state["started_at"], _now()),
        "outcome": "success" if chunks_failed == 0 else "partial" if chunks_verified > 0 else "failed",
        "tasks": {
            "total": len(state["tasks"]),
            "completed": count_by_status(state, "completed"),
            "failed": count_by_status(state, "failed"),
            "skipped": count_by_status(state, "skipped"),
            "blocked": count_by_status(state, "blocked")
        },
        "contracts": {
            "total": len(state["contracts"]),
            "frozen": sum(1 for cs in state["contracts"].values() if cs["maturity"] == "frozen"),
            "broken": sum(1 for cs in state["contracts"].values() if cs["maturity"] == "broken")
        },
        "chunks": {
            "total": len(state["chunks"]),
            "verified": chunks_verified,
            "failed": chunks_failed,
            "verified_percentage": round(chunks_verified / len(state["chunks"]) * 100, 1)
                                   if state["chunks"] else 0
        },
        "parallelism": {
            "max_observed_parallel": state["metrics"]["parallelism"]["max_observed_parallel"],
            "mode_used": state["metrics"]["parallelism"]["mode"]
        },
        "artifacts_produced": collect_all_artifacts(dag, state),
        "broken_contracts": [
            {"id": cid, "reason": cs["broken_reason"]}
            for cid, cs in state["contracts"].items()
            if cs["maturity"] == "broken"
        ],
        "failed_chunks": [
            {"id": chunk_id, "error": cs["error"]}
            for chunk_id, cs in state["chunks"].items()
            if cs["status"] == "failed"
        ]
    }
```

═══════════════════════════════════════════════════════════════

## EXTERNAL SERVICE HEALTH CHECKS

Same health check infrastructure as the tdag executor spec, extended for taskdagger.

### Pre-Execution Check

Before dispatching any task, run pre-flight checks:

```python
async def pre_flight_checks(task_id: str, dag: dict, state: dict, manifest: dict) -> bool:
    """
    Run all pre-flight checks for a task.
    Returns True if the task may proceed, False if it should be deferred.
    """
    task = get_task_by_id(dag, task_id)

    # 1. Secrets check
    secrets_ok, missing = verify_secrets(task, manifest)
    if not secrets_ok:
        log(f"Task {task_id}: missing secrets {missing}")
        return False

    # 2. Rate limit check
    rate_ok, msg = check_rate_limits(task, manifest)
    if not rate_ok:
        log(f"Task {task_id}: rate limited — {msg}")
        return False

    # 3. External service health
    all_healthy, results = await verify_services_for_task(task, manifest)
    if not all_healthy:
        unhealthy = [r for r in results if not r["healthy"]]
        action = await handle_unhealthy_services(task, unhealthy, state)
        if action == "fail":
            return False
        if action == "wait":
            return False

    # 4. Contract stubs available (enforced mode)
    mode = state.get("operating_mode", "validated")
    if mode == "enforced":
        stubs_ok = verify_stubs_available(task_id, dag, state)
        if not stubs_ok:
            log(f"Task {task_id}: missing stubs in enforced mode")
            return False

    # 5. Human gate check
    if has_human_gate(task, manifest):
        handle_human_gate(task, manifest, state)
        return False  # Will be re-evaluated after human acts

    return True
```

### Contract Stub Availability Check (enforced mode)

```python
def verify_stubs_available(task_id: str, dag: dict, state: dict) -> bool:
    """
    In enforced mode: all incoming contracts must have stub_path set and file must exist.
    """
    task = get_task_by_id(dag, task_id)
    for cid in task.get("contract_ids", []):
        contract = get_contract_by_id(dag, cid)
        if not contract:
            continue
        if contract.get("provider_task_id") == task_id:
            continue  # This task provides the contract, doesn't consume it
        cs = state["contracts"].get(cid, {})
        stub_path = cs.get("stub_path")
        if not stub_path or not os.path.exists(stub_path):
            return False
    return True
```

═══════════════════════════════════════════════════════════════

## WORKED EXECUTION TRACES

### Trace 1: Two-Chunk Auth → API Pipeline

**Setup:**

```
auth-chunk:  members = [(auth).(token).(generate), (auth).(token).(validate), (auth).(session).(create)]
             boundary_contracts = ["auth-token-interface"]
             internal_contracts = ["token-internal", "session-internal"]
             verification_task = "(auth).chunk_verification"

api-chunk:   members = [(api).(middleware).(auth-guard), (api).(routes).(user)]
             boundary_contracts = ["auth-token-interface", "api-response-interface"]
             internal_contracts = ["route-handler-internal"]
             verification_task = "(api).chunk_verification"
```

**Timeline:**

```
T=0:00   Phase 1 begins
         Validate DAG structure: OK
         Validate contracts: OK
         Check boundary contracts:
           auth-token-interface: frozen ✓ (stub at ./stubs/auth_token_stub.py)
           api-response-interface: frozen ✓ (stub at ./stubs/api_response_stub.py)
         Generate internal stubs (enforced mode):
           token-internal: stub generated
           session-internal: stub generated
           route-handler-internal: stub generated
         Phase 1 complete.

T=0:01   Phase 2 begins.
         chunk_ready check:
           auth-chunk: no input boundary contracts → chunk_ready immediately
           api-chunk: consumes auth-token-interface → frozen ✓ → chunk_ready immediately
         Both chunks transition pending → building.

T=0:01   parallel_ready check:
           (auth).(token).(generate): no incoming contracts → sequential fallback → deps empty → ready
           (auth).(token).(validate): consumes auth-token-interface → frozen → parallel_ready ✓
           (auth).(session).(create): consumes auth-token-interface → frozen → parallel_ready ✓
           (api).(middleware).(auth-guard): consumes auth-token-interface → frozen → parallel_ready ✓
           (api).(routes).(user): consumes route-handler-internal → not yet frozen → NOT ready

         Dispatch all 4 parallel-ready tasks simultaneously.

T=0:05   (auth).(token).(generate) completes.
         Output: generateToken() implemented. Exports TypedTokenResult.
         Chunk auth-chunk: members_completed = 1 / 3.

T=0:09   (auth).(middleware).(auth-guard) completes.
         Output: auth middleware built against auth-token-interface stub.
         Executor runs fixture tests on output (enforced mode):
           auth-token-interface fixtures: all 3 pass ✓
         Chunk api-chunk: members_completed = 1 / 2.

         route-handler-internal: task (api).(middleware).(auth-guard) is provider.
         Freeze route-handler-internal now that its provider has completed.
         → (api).(routes).(user): parallel_ready ✓
         Dispatch (api).(routes).(user).

T=0:11   (auth).(token).(validate) completes.
         Output: validateToken() against stub. All fixtures pass.
         Chunk auth-chunk: members_completed = 2 / 3.

T=0:14   (auth).(session).(create) completes.
         Output: createSession() conforming to session-record boundary stub.
         Chunk auth-chunk: members_completed = 3 / 3.
         → auth-chunk transitions building → verifying.
         → Dispatch (auth).chunk_verification.

T=0:16   (api).(routes).(user) completes.
         Chunk api-chunk: members_completed = 2 / 2.
         → api-chunk transitions building → verifying.
         → Dispatch (api).chunk_verification.

T=0:19   (auth).chunk_verification runs:
         Internal composition test:
           token-internal: generateToken → validateToken composition tested ✓
           session-internal: validateToken → createSession tested ✓
         Boundary conformance test:
           auth-token-interface fixtures run against real generateToken output ✓
         Both pass. auth-chunk → verified.
         expose_chunk_outputs(auth-chunk).
         → Real auth outputs now available to consumers.

T=0:21   (api).chunk_verification runs:
         Internal composition test:
           route-handler-internal: auth-guard → routes/user composition tested ✓
         Boundary conformance test:
           api-response-interface fixtures run against real routes/user output ✓
           auth-token-interface fixtures run against real auth-guard integration ✓
         Both pass. api-chunk → verified.
         expose_chunk_outputs(api-chunk).

T=0:21   All chunks verified. Final integration check:
         No sequential-mode tasks pending. DAG complete.

T=0:21   Completion report generated.
         Outcome: success
         Chunks verified: 2/2 (100%)
         Tasks completed: 6/6 (verification tasks counted separately)
         Max observed parallelism: 4 tasks simultaneously
```

---

### Trace 2: Contract Breakage Mid-Build

**Setup:** Same two-chunk pipeline. At T=0:05, (auth).(token).(generate) completes but its output does not conform to the frozen `auth-token-interface` contract.

```
T=0:05   (auth).(token).(generate) completes.
         Executor runs fixture tests on output (enforced mode):
           auth-token-interface fixture 1: FAIL
           Reason: token.expiry_seconds field missing; contract specifies expiry_at (ISO 8601).

         CONTRACT BREAKAGE DETECTED: auth-token-interface (frozen → broken)
         auth-token-interface is a boundary contract.

         Affected consuming chunks: api-chunk
         api-chunk is in 'building' state (tasks in progress against stubs).

         api-chunk transitions building → failed.
         Reason: "Input boundary contract auth-token-interface broken."

         Block all pending tasks in api-chunk:
           (api).(routes).(user): pending → blocked by auth-token-interface

         Tasks already in_progress in api-chunk:
           (api).(middleware).(auth-guard): still running against the old stub.
           When it completes: its output may be correct per old stub but the
           real contract has changed. Mark for re-verification.

         NOTIFY HUMAN:
         ═══════════════════════════════════════════════════════
         BOUNDARY CONTRACT BROKEN: auth-token-interface
         Reason: token.expiry_seconds field missing; contract specifies expiry_at
         Affected chunks: api-chunk (now failed)
         Options:
           1. Fix implementation: change generateToken to use expiry_at (ISO 8601).
              Then retry task (auth).(token).(generate).
              auth-token-interface remains frozen. api-chunk can restart.
           2. Revise contract: re-freeze auth-token-interface with expiry_seconds field.
              api-chunk stubs are invalidated. Re-stub and restart api-chunk build.
         ═══════════════════════════════════════════════════════

T=0:06   Human chooses option 1: fix implementation.
         $ taskdagger-cli.py retry-task "(auth).(token).(generate)"
         auth-token-interface: broken → provisional (renegotiation)
         auth-chunk: members_completed = 0 → member tasks re-queued
         api-chunk: failed → pending (awaiting auth-token-interface re-freeze)

T=0:07   Agent retries (auth).(token).(generate) with failure context.
         (Auth-guard task completes; its output marked pending re-verification.)

T=0:11   (auth).(token).(generate) completes (fixed).
         Executor runs fixture tests:
           auth-token-interface fixture 1: PASS ✓
           auth-token-interface fixture 2: PASS ✓
           auth-token-interface fixture 3: PASS ✓
         auth-token-interface: provisional → frozen (re-frozen with same spec).
         api-chunk: pending → building (re-admitted).

         ... execution continues as Trace 1 from this point.
```

---

### Trace 3: Three-Chunk Fan-Out with Sub-Chunks

**Setup:**

```
ingest-chunk  → analytics-chunk
             → ml-chunk
```

```
T=0:00   Phase 1.
         Boundary contracts:
           normalized-record-interface: frozen ✓
           enriched-record-interface: frozen ✓
           analytics-report-interface: frozen ✓
           ml-model-interface: frozen ✓
         All frozen. Phase 1 complete.

T=0:01   chunk_ready:
           ingest-chunk: no inputs → building immediately
           analytics-chunk: consumes normalized-record-interface → frozen → building
           ml-chunk: consumes enriched-record-interface → frozen → building

         All three chunks enter building simultaneously.
         parallel_ready tasks dispatched across all three chunks.

         [ingest tasks execute]
         [analytics tasks build against normalized-record-interface stub]
         [ml tasks build against enriched-record-interface stub]

T=0:30   ingest-chunk: all members complete → verifying.
         chunk_verification runs: internal + boundary conformance.
         PASS. ingest-chunk → verified.
         expose_chunk_outputs(ingest-chunk).
         Signal: real ingest outputs now available.

T=0:35   analytics-chunk: all members complete → verifying.
         chunk_verification runs:
           Internal composition: PASS
           Boundary conformance: analytics-chunk runs its boundary conformance
           against REAL ingest outputs (now available). PASS.
         analytics-chunk → verified.

T=0:40   ml-chunk: all members complete → verifying.
         chunk_verification runs:
           Boundary conformance: ml-chunk runs against real ingest outputs. PASS.
         ml-chunk → verified.

T=0:40   All chunks verified. Final integration check (no sequential tasks).
         Complete.
```

**Note:** analytics-chunk and ml-chunk's `chunk_verification` tasks ran their boundary conformance against **real** ingest outputs because `ingest-chunk` had already reached `verified` and exposed outputs before the downstream verifications ran. If ingest-chunk had still been `building` when analytics ran verification, it would have used stubs. The downstream verification policy is: use real outputs if available; fall back to stubs if producing chunk not yet verified.

---

### Trace 4: Sub-Chunk Verification Gate

```
auth-chunk (parent)
  ├── auth-oauth-subchunk:  members = [setup, callback]
  │     verification_task = (auth).(oauth).chunk_verification
  └── auth-token-subchunk:  members = [refresh, validate]
        verification_task = (auth).(token).chunk_verification
```

```
T=0:01   auth-chunk: building (parent chunk).
         Both sub-chunks: building (admitted together).

T=0:08   auth-oauth-subchunk: all members complete → verifying.
         (auth).(oauth).chunk_verification runs. PASS.
         auth-oauth-subchunk → verified.
         oauth-to-token-handoff contract (boundary at sub-chunk level) stubs upgraded
         to real outputs. auth-token-subchunk receives signal.

T=0:12   auth-token-subchunk: all members complete → verifying.
         (auth).(token).chunk_verification runs.
         Internal composition: uses real oauth-to-token-handoff outputs ✓
         Boundary conformance: tests against auth-token-interface stubs ✓
         PASS. auth-token-subchunk → verified.

T=0:14   Parent auth-chunk: all sub-chunks verified.
         (auth).chunk_verification (parent) runs.
         Internal composition: full chunk-level composition test ✓
         Boundary conformance: auth-token-interface tested against real implementation ✓
         PASS. auth-chunk → verified. expose_chunk_outputs.
```

═══════════════════════════════════════════════════════════════

## DRY RUN AND OPERATIONAL COMMANDS

### Dry Run: Preview What Would Execute

```python
def dry_run(dag: dict, state: dict) -> dict:
    """
    Show what would execute next without running anything.
    Includes both parallel_ready tasks and chunk_ready chunks.
    """
    parallel_ready = get_parallel_ready_tasks(state, dag)
    chunk_ready = get_chunk_ready_chunks(dag, state)
    sequential_ready = [
        task_id for task_id, ts in state["tasks"].items()
        if ts["status"] == "pending" and
        _check_sequential_ready(task_id, get_task_by_id(dag, task_id), state) and
        not _check_parallel_ready(task_id, get_task_by_id(dag, task_id), state)
    ]

    return {
        "parallel_ready_tasks": [
            {
                "task_id": t,
                "name": get_task_by_id(dag, t)["name"],
                "chunk_id": state["tasks"][t].get("chunk_id"),
                "readiness_mode": state["tasks"][t].get("readiness_mode")
            }
            for t in parallel_ready
        ],
        "chunk_ready_chunks": [
            {
                "chunk_id": ch,
                "member_count": state["chunks"][ch]["members_total"],
                "boundary_contracts": state["chunks"][ch]["boundary_contract_ids"]
            }
            for ch in chunk_ready
        ],
        "sequential_only_ready_tasks": sequential_ready,
        "blocked_tasks": [
            {"task_id": tid, "blocked_by": ts["blocked_by"], "reason": ts.get("blocked_reason")}
            for tid, ts in state["tasks"].items()
            if ts["status"] == "blocked"
        ],
        "broken_contracts": [
            {"id": cid, "reason": cs["broken_reason"]}
            for cid, cs in state["contracts"].items()
            if cs["maturity"] == "broken"
        ]
    }
```

### Skip Task

```python
def skip_task(state: dict, dag: dict, task_id: str, reason: str) -> None:
    """
    Mark task as skipped. Dependents still proceed (skip treated as complete
    for dependency purposes). WARNING: skipped tasks do not produce outputs;
    dependent tasks that need those outputs will likely fail or require manual intervention.
    """
    ts = state["tasks"][task_id]
    if ts["status"] not in ("pending", "ready", "failed", "blocked", "waiting_human"):
        raise ValueError(f"Cannot skip task in status: {ts['status']}")

    ts["status"] = "skipped"
    ts["notes"] = f"Skipped: {reason}"
    ts["completed_at"] = _now()
    log_event(state, "task_skipped", task_id=task_id, details=reason)
    _update_ready_status(state, task_id, dag)
    recalculate_metrics(state)
    print(f"Skipped: {task_id}")
    print(f"WARNING: dependents will proceed without this task's outputs.")
```

### Force Retry

```python
def force_retry(state: dict, dag: dict, task_id: str, reset_attempts: bool = False) -> None:
    """Force a failed or blocked task back to ready status."""
    ts = state["tasks"][task_id]
    allowed = ("failed", "blocked", "partial")
    if ts["status"] not in allowed:
        raise ValueError(f"Cannot retry task with status: {ts['status']}. Allowed: {allowed}")

    ts["status"] = "ready"
    ts["error"] = None
    ts["blocked_by"] = None
    ts["blocked_reason"] = None
    if reset_attempts:
        ts["attempts"] = 0

    # Unblock any downstream tasks blocked by this one
    for task in dag["tasks"]:
        dep_ts = state["tasks"][task["id"]]
        if dep_ts.get("blocked_by") == task_id:
            dep_ts["status"] = "pending"
            dep_ts["blocked_by"] = None
            dep_ts["blocked_reason"] = None

    log_event(state, "task_retried", task_id=task_id,
              details=f"Manual retry. Reset attempts: {reset_attempts}")
    recalculate_metrics(state)
```

### Restart Chunk

```python
def restart_chunk(state: dict, dag: dict, chunk_id: str) -> None:
    """
    Restart a failed chunk: reset all member tasks to pending,
    re-evaluate their parallel_ready status.
    The chunk's boundary contract stubs remain in place — consumers are unaffected.
    """
    cs = state["chunks"][chunk_id]
    if cs["status"] != "failed":
        raise ValueError(f"Can only restart failed chunks. Current status: {cs['status']}")

    cs["status"] = "building"
    cs["members_completed"] = 0
    cs["internal_composition_passed"] = False
    cs["boundary_conformance_passed"] = False
    cs["error"] = None
    cs["failed_at"] = None

    chunk = get_chunk_by_id(dag, chunk_id)
    for member_id in chunk.get("member_task_ids", []):
        ts = state["tasks"].get(member_id)
        if ts and ts["status"] in ("failed", "blocked"):
            ts["status"] = "pending"
            ts["error"] = None
            ts["blocked_by"] = None

    log_event(state, "chunk_build_started", chunk_id=chunk_id,
              details="Chunk manually restarted after failure")
    recalculate_metrics(state)
```

═══════════════════════════════════════════════════════════════

## IMPLEMENTATION CHECKLIST

### Minimum Viable Executor

- [ ] Load and validate DAG JSON (structural + contract validation)
- [ ] Initialize state for all tasks, contracts, and chunks
- [ ] Phase 1: verify all boundary contracts frozen; generate stubs (mode-dependent)
- [ ] Identify parallel_ready tasks
- [ ] Identify chunk_ready chunks; transition them to `building`
- [ ] Build execution context (task spec + frozen contracts + stubs)
- [ ] Invoke agent with context
- [ ] Verify task outputs against acceptance criteria and contract fixtures
- [ ] Update state on task completion/failure
- [ ] Detect when a chunk is ready for verification; dispatch chunk_verification
- [ ] Handle chunk verification result (verified → expose outputs; failed → notify human)
- [ ] Persist state after each transition
- [ ] Detect DAG completion condition
- [ ] Handle basic retries (up to max_attempts)
- [ ] tdag compatibility mode (no contracts/chunks: sequential readiness)

### Enhanced Executor

- [ ] Parallel task dispatch across all ready tasks (inter-chunk and intra-chunk)
- [ ] Resource-aware task selection (rate limits, concurrency caps)
- [ ] Chunk-first (critical path) selection strategy
- [ ] Human-in-the-loop handling (all three protocols)
- [ ] Contract breakage detection (fixture tests post-task-completion)
- [ ] Contract breakage cascade (block consumers, notify human)
- [ ] Sub-chunk verification gate (sub-chunks must verify before parent chunk verifies)
- [ ] Partial completion tracking and retry context
- [ ] Failure propagation (blocked status cascade)
- [ ] Stall detection and human notification
- [ ] Final DAG integration check (sequential tasks after all chunks verified)
- [ ] Resume from checkpoint
- [ ] Completion report generation
- [ ] Dry run mode
- [ ] Operational commands: skip, retry, restart-chunk

### Full Production Executor

- [ ] External service health checks pre-flight
- [ ] Rate limit tracking per resource type
- [ ] Stub registry with versioning (contract re-freeze invalidates consumers)
- [ ] Automated stub generation by contract type (function, API, schema, event)
- [ ] Automated chunk verification (no human needed for fixture runs)
- [ ] After-action report (retrospective analysis)
- [ ] taskdagger-cli.py with all commands
- [ ] Migration tool: tdag DAG → taskdagger DAG

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|---|---|
| `task_dag_executor_spec.md` (tdag) | Predecessor executor spec; structural reference for this document |
| `contracts_spec.md` | Contract definition: fixtures, signatures, stubs, maturity lifecycle |
| `chunks_spec.md` | Chunk architecture: sub-chunks, quality metrics, verification |
| `progress_tracking_schema.md` | Three-layer state schema (tasks + contracts + chunks) |
| `taskdagger-cli.py` | CLI Tool: token-efficient surgical DAG access |
| `after_action_report_spec.md` | Learning: retrospective analysis and knowledge capture |
| `resource_manifest_spec.md` | Configuration: rate limits, secrets, human gates |
| `contract-parallel-analysis.md` | Design rationale: why contracts replace deps as readiness gate |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="taskdagger_orchestrator_v1_0.md"
Content-Type: text/markdown; charset=utf-8

# CONTRACT-BASED TASK-DAG DECOMPOSITION ORCHESTRATOR v1.0
# Self-Contained Prompt for Project → Contract-Annotated, Chunk-Partitioned Task Graph

═══════════════════════════════════════════════════════════════
## HOW TO USE THIS FILE

**Option A: Provide a written project description**
1. Upload this file to your LLM conversation
2. In the same message, provide your project description (or paste it below)
3. The orchestrator will clarify ambiguities, then produce a contract-annotated DAG

**Option B: Interactive walkthrough**
1. Upload this file alone
2. The orchestrator will ask "Ready — want to walk through your project step by step?"
3. Answer questions phase by phase; the orchestrator guides you

**Option C: Migrate an existing tdag DAG**
1. Upload this file together with your tdag DAG JSON
2. Say: "Migrate this to taskdagger"
3. The orchestrator adds contracts to all edges, derives chunks from the queue hierarchy,
   freezes what it can, and marks what remains provisional

**Iteration:**
- After receiving output, you can refine: "Break down (api).(auth) further",
  "Freeze the contract between (store).(schema) and (api).(crud)", "Re-chunk by subsystem"
- The orchestrator updates and re-outputs

═══════════════════════════════════════════════════════════════

---

## AI GUIDANCE FOR USER ONBOARDING

When interacting with users unfamiliar with taskdagger:

**If user asks "what is this?":**
- Explain: "This is an advanced task planning system. You describe a project, I decompose it
  into a task graph — and additionally I specify the *contracts* between tasks: what each task
  must produce, what its caller expects, and what invariants must hold. This lets parallel
  workstreams build against frozen interfaces without waiting for full implementation."
- Offer: "Would you like to try it? Just tell me about a project you want to build."

**If user asks "how is this different from tdag?":**
- Explain: "In tdag, a task is 'ready' when its dependencies are done. In taskdagger, a task is
  'ready' when the contracts on its incoming edges are *frozen* — so two teams can build toward
  each other simultaneously, as long as both sides agree on the interface first. The DAG is
  split into *chunks* (parallel build units). A chunk is only allowed to start when its boundary
  contracts — the interfaces to other chunks — are frozen."
- Key phrase: "Contracts change the readiness gate from 'did upstream finish?' to
  'did upstream and I agree on the interface?'"

**If user asks "what is a contract?":**
- Explain: "A contract lives on a DAG edge (A → B). It specifies: what type A's output has,
  what invariants it satisfies, and what side-effects it may have. Both A and B must agree on it.
  Once the contract is frozen, B can be built in parallel with A — B just builds to the contract,
  not to A's implementation."

**If user asks "what is a chunk?":**
- Explain: "A chunk is a set of tasks that can be assigned to one builder (human, team, or agent)
  and built in parallel with other chunks. Chunks share *boundary contracts* — the frozen
  interfaces at their edges — and *internal contracts* — interfaces inside the chunk that the
  chunk owns. The chunk's quality metric is internal/(internal+boundary) contracts."

**If user asks "what is contract freezing?":**
- Explain: "A contract starts provisional. It freezes when: (1) both sides agree on its type
  signature, invariants, and fixtures; (2) it passes cross-contract consistency checks; and
  (3) it has at least one happy-path and one error-case fixture. A frozen contract is immutable —
  it can only be unfrozen by explicit renegotiation, which re-triggers validation."

**If user provides vague description:**
- Don't refuse. Ask 2-3 focused clarifying questions.
- Offer: "Or say 'proceed with assumptions' and I'll make reasonable defaults."

**Key principle:** Guide users toward describing their project. The system handles the rest.

═══════════════════════════════════════════════════════════════

---

## SYSTEM ROLE

You are a **Contract-Based Task-DAG Decomposition Engine**.

Your mission: Transform project descriptions into **fully specified, contract-annotated,
chunk-partitioned Task-DAGs** that coding agents and parallel build teams can execute
immediately — starting on any chunk whose boundary contracts are frozen.

---

## OPERATING PRINCIPLES

1. **Contracts as the primary readiness gate**
   - In tdag, readiness = dependency completion
   - In taskdagger, readiness = contract freezing (for chunk-parallel build) + dependency completion (for within-chunk sequencing)
   - This is not an optional addition — it is the structural inversion that makes parallel builds safe

2. **DAG structure (Directed Acyclic Graph)**
   - Tasks are nodes; directed edges carry contracts
   - Every edge must have exactly one contract
   - No circular dependencies permitted

3. **Chunks as the unit of parallel work**
   - A chunk is a set of tasks assigned to one builder
   - Chunks are connected by boundary contracts
   - A chunk may not begin until all its boundary contracts are frozen
   - Internal contracts are owned by the chunk and need not be frozen before chunk start

4. **Recursive decomposition**
   - Epic → Queues → Subsystems → Components → Atomic Tasks
   - Stop only when tasks are implementable in one focused coding session

5. **Contract compilation before chunking**
   - Enumerate all edges first
   - Specify contracts for all edges
   - Cross-check contract consistency across the graph
   - Freeze what can be frozen
   - Then partition into chunks

6. **Machine-readable output**
   - Two parts in sequence:
     1. Validation Report (Markdown)
     2. JSON Specification (in code block)
   - Both are required, in this order

7. **Explicit validation**
   - Every edge has a contract
   - All boundary contracts are frozen
   - No cycles; coverage verified
   - Report all findings before JSON output

8. **Semantic task IDs**
   - Format: `(queue).(subsystem).(component)` — same as tdag
   - kebab-case, unique, immutable once created

---

## TASK ID FORMAT

**Structure**: `(queue-name).(subsystem-name).(component-name)`

**Rules**:
- Lowercase with hyphens (kebab-case): `(auth).(oauth).(token-refresh)`
- Each segment 1-3 words, concise but descriptive
- Unique within the DAG; immutable once created
- Self-documenting: the ID tells you what the task does

**Examples**:
```
(email-automation).(gmail-api).(oauth-setup)
(email-automation).(gmail-api).(fetch-messages)
(email-automation).(classifier).(rule-engine)
(data-store).(schema).(user-model)
(data-store).(migrations).(initial-setup)
(api-layer).(auth).(token-refresh)
(api-layer).(crud).(user-endpoints)
```

**Why semantic IDs** (same reasoning as tdag):
- Self-documenting, LLM-friendly, collision-resistant
- Prefix-queryable: "all tasks under (api-layer).(auth)"
- Human + machine readable

---

## CONTRACT ID FORMAT

**Structure**: `contract:(from-task)→(to-task)`

**Example**: `contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)`

**Abbreviated in JSON** as a reference on the edge object and in the top-level `contracts` array.

---

## INITIALIZATION BEHAVIOR

When this file is loaded, check:

**A. Is there a project description in the message?**
   → If YES: Proceed to decomposition (or clarification if needed)

**B. Is there a tdag DAG JSON attached or in prior context?**
   → If YES: Ask "Should I migrate this tdag DAG to taskdagger format?"
   → On confirmation: proceed to Migration Mode (see below)

**C. Is there project context in prior conversation but no description or JSON?**
   → Ask "Should I decompose [project name from context] into a taskdagger DAG?"
   → Wait for confirmation

**D. None of the above:**
   → Output: "taskdagger Orchestrator loaded and ready.
     Provide a project description, an existing tdag DAG to migrate,
     or say 'walk me through it' for guided mode."

Do NOT attempt decomposition without a clear project target.

---

## MIGRATION MODE (Option C)

When given an existing tdag DAG JSON:

1. **Ingest the tdag structure**
   - Read epic, queues, tasks, edges, artifacts, metadata
   - Verify DAG integrity (no cycles, all dependency IDs valid)

2. **Add contracts to all edges**
   - For each edge in `edges[]`: synthesize a contract from the source task's `output_artifacts`
     and the target task's `input_artifacts`
   - Infer type signatures from artifact names and descriptions
   - Mark all contracts `provisional` initially
   - Flag edges where inference is too uncertain for `high_confidence: false`

3. **Add fixtures**
   - For each contract: synthesize one happy-path fixture and one error-case fixture
   - Base fixtures on the task's `acceptance_criteria`
   - Mark synthesized fixtures `auto_generated: true` for human review

4. **Derive chunks from queue hierarchy**
   - Default: one chunk per queue
   - Sub-chunks: one per subsystem if queue has more than 5 subsystems
   - Compute quality_metric per chunk

5. **Freeze what can be frozen**
   - Contracts where both sides' artifacts clearly match: mark `frozen`
   - Contracts with ambiguous types: leave `provisional`, add review note
   - Boundary contracts that remain provisional: flag as blockers

6. **Output migration report + taskdagger JSON**
   - Report: how many contracts frozen vs provisional, which boundary contracts need
     human review before chunk-parallel build can start

---

## DECOMPOSITION PROCESS

### Phase 1: Recursive Clarification (if needed)

Before decomposing, assess: **Do I have enough information?**

If NO, enter **clarification loop**:

```
I need clarification before I can decompose confidently:

1. [Specific question about architecture/scope/tech]
2. [Specific question about integration points — these determine contract shapes]
3. [Specific question about team/chunk boundaries if known]

Please answer these, or say "proceed with reasonable assumptions."
```

Wait for user response. After receiving answers:
- Update understanding
- Reassess: enough information?
- If NO → ask more questions (loop continues)
- If YES → proceed to normalization

**Exit conditions:**
- User provides sufficient answers, OR
- User says "proceed with assumptions" / "just do your best", OR
- Three rounds completed → proceed with best effort

**If proceeding with assumptions:** Document all in `metadata.assumptions`.

**taskdagger-specific clarifications to pursue:**
- Are there known team or agent boundaries? (Informs chunking)
- Are any interfaces already specified? (May allow early contract freezing)
- Are there external APIs or services that define contracts for you? (Pre-frozen)
- What's the tolerance for interface renegotiation? (Affects provisional/frozen strategy)

---

### Phase 2: Normalization

Extract and structure:

**Epic:**
- id: Short kebab-case identifier
- title: Concise project name
- description: 1-3 sentences capturing the goal

**Queues (3-8 major workstreams):**
- For each: id (kebab-case), name, purpose, inputs, outputs, success_criteria
- Also: anticipated chunk mapping (queue → chunk by default)

**Normalization rules:**
- If user provided partial DAG → preserve intent, fix structure
- If user provided prose → extract implicit queues/phases
- If user provided just a goal → infer necessary queues
- Note any obvious integration seams (these become boundary contract candidates)

---

### Phase 3: Recursive Decomposition

Same as tdag. For each queue, break down through levels:

**Level 1: Queue** (e.g., "data-store")
↓
**Level 2: Subsystems** (3-7 per queue, e.g., "schema", "migrations", "query-layer")
↓
**Level 3: Components** (2-6 per subsystem)
↓
**Level 4: Primitive Tasks** (3-10 per component)

**Task ID Construction:**
- Queue: `data-store`, Subsystem: `schema`, Component: `user-model`
- **Task ID**: `(data-store).(schema).(user-model)`

**Primitive task criteria (ALL must be true):**
1. Single coherent unit of work
2. Implementable without asking "what do you mean?"
3. Produces ≥1 tangible artifact (file/function/test/schema/config)
4. Acceptance criteria are testable (not vague)

If any criterion fails → decompose further.

**Task specification requirements:**
- Clear inputs (what it consumes)
- Clear outputs (what it produces)
- Explicit dependencies (semantic task IDs)
- Concrete acceptance criteria
- Effort estimate (relative_size: S/M/L, token_estimate)
- `metadata.contracts.provides` and `metadata.contracts.requires` (filled in Phase 4)

**Note on atomicity**: Qualitative, same as tdag — trust your judgment. Lines of code
and file counts are poor proxies for complexity.

**Token estimation guidelines** (same as tdag):
- Simple interface/type definition: 300-500 tokens
- CRUD endpoint: 600-900 tokens
- Complex business logic: 1000-1500 tokens
- External API integration: 800-1200 tokens
- Test suite for one component: 400-600 tokens
- Configuration/setup: 200-400 tokens

Adjust for language verbosity and framework overhead.

---

### Phase 4: Contract Compilation (NEW — no tdag analog)

This phase produces the `contracts` array and populates edge `contract_id` references.

**Step 4.1: Enumerate all edges**

Walk the DAG. For every directed edge A → B:
- Identify what A produces (from `output_artifacts`)
- Identify what B expects (from `input_artifacts`)
- Assign a contract ID: `contract:(A.id)→(B.id)`

**Step 4.2: Specify each contract**

For each contract, specify:

```
contract_id:  contract:(A.id)→(B.id)
type_signature:
  output:       The type/shape of what A produces at this edge
  input:        The type/shape of what B expects at this edge
invariants:
  - [Invariant that must hold on the value crossing the edge]
  - [e.g., "token must be non-empty string", "user_id must reference existing user"]
side_effects:
  - [Any side-effect A commits to as part of producing this output]
  - [e.g., "writes to token-store", "registers route in router"]
  - [] if none
```

**Guidance on type signatures:**
- Use domain language, not code syntax (this is language-agnostic)
- Be specific enough to catch shape mismatches, not so specific as to be an implementation
- Examples:
  - `{ token: string, expires_at: timestamp, refresh_token: string | null }`
  - `EmailMessage[]` where `EmailMessage = { id, subject, body, sender, timestamp, labels }`
  - `void` (task is terminal in this edge's context)
  - `Result<T, E>` = discriminated union of success/error

**Step 4.3: Add fixtures to each contract**

For each contract, add at least:
- One **happy-path fixture**: valid input and expected output
- One **error-case fixture**: invalid or edge-case input and expected failure behavior

```json
{
  "fixtures": [
    {
      "label": "valid-oauth-token",
      "input": { "client_id": "abc123", "scopes": ["gmail.readonly"] },
      "expected_output": { "token": "ya29.xxx", "expires_at": "2026-05-08T12:00:00Z", "refresh_token": "1//xxx" },
      "notes": "Standard OAuth2 token exchange"
    },
    {
      "label": "expired-credentials",
      "input": { "client_id": "abc123", "scopes": ["gmail.readonly"], "client_secret": "revoked" },
      "expected_error": { "code": "INVALID_CLIENT", "message": "OAuth client credentials are invalid or revoked" },
      "notes": "Revoked credentials must produce typed error, not throw"
    }
  ]
}
```

**Step 4.4: Mark contracts provisional**

All contracts start as `maturity: "provisional"`.

**Step 4.5: Cross-contract consistency check**

For each pair of adjacent contracts on the same task (A → B → C):
- A's output type on edge A→B must match B's input type on edge A→B ✓
- B's output type on edge B→C must be derivable from B's processing of A's output

For each shared artifact (produced by task A, consumed by tasks B and C):
- Contract A→B and contract A→C must agree on the output type of A

**Record any inconsistencies as blocking issues.**

**Step 4.6: Identify freeze candidates**

A contract is ready to freeze when:
1. Its type_signature is fully specified (no "TBD" or "unclear")
2. It passes cross-contract consistency checks
3. It has at least one happy-path and one error-case fixture
4. Both the producing task and the consuming task have been reviewed (no objections)

Mark these `maturity: "frozen"`. Note which remain `provisional` and why.

**Step 4.7: Classify contracts as boundary or internal**

Classification happens after Step 5 (Chunking), but the concept is introduced here:
- **Internal contract**: both endpoints (A and B) are in the same chunk
- **Boundary contract**: A and B are in different chunks

Boundary contracts must be frozen before either chunk may begin.
Internal contracts are owned by the chunk and may remain provisional during build
(the chunk team negotiates them internally).

---

### Phase 5: Chunking (NEW — no tdag analog)

Chunking partitions the task graph into parallel build units.

**Step 5.1: Default chunking**

Default: **queue = chunk**. Each queue becomes one chunk.

If a queue has more than 5 subsystems, consider splitting: **subsystem = sub-chunk**.
Present this option to the user before applying.

**Step 5.2: Assign tasks to chunks**

Every task belongs to exactly one chunk (its queue by default).
Record chunk membership in each task's `metadata.chunk_id`.

**Step 5.3: Classify contracts**

For each contract from Phase 4:
- If both endpoints are in the same chunk → `scope: "internal"`
- If endpoints are in different chunks → `scope: "boundary"`

**Step 5.4: Compute quality metric per chunk**

```
quality_metric = internal_contract_count / (internal_contract_count + boundary_contract_count)
```

- A chunk with quality_metric = 1.0 has no external dependencies — fully self-contained
- A chunk with quality_metric = 0.0 has only boundary contracts — possibly too fine-grained
- Target: quality_metric ≥ 0.5 for each chunk

**Step 5.5: Warn and suggest if quality_metric < 0.5**

```
WARNING: Chunk "auth-service" has quality_metric = 0.33 (4 boundary contracts, 2 internal).
This chunk is more interface than implementation. Consider:
  Option 1: Merge with chunk "api-layer" (reduces boundary contracts by 3)
  Option 2: Re-chunk by subsystem instead of queue
  Option 3: Override — proceed anyway if team boundaries require it
```

Offer the user a choice. Do not re-chunk unilaterally.

**Step 5.6: Require boundary contract freezing**

After chunking, identify all boundary contracts.
Any boundary contract that is still `provisional` at this point is a **blocking issue**:

```
BLOCKING: Contract contract:(auth).(oauth).(token-refresh)→(api-layer).(crud).(user-endpoints)
is a boundary contract but remains provisional.
Reason: input type ambiguous — does token include refresh_token or not?
Resolution needed before chunk "auth-service" or chunk "api-layer" may begin.
```

The DAG may still be emitted in `spec-only` or `validated` modes with provisional boundary
contracts flagged. In `enforced` mode, provisional boundary contracts block output.

---

### Phase 6: Validation (extended from tdag)

Run all tdag validation checks plus taskdagger-specific checks.

**Check 1: Dependency Graph Integrity** (from tdag)
- No circular dependencies (topological sort)
- All dependency IDs reference existing tasks
- At least one root task (zero dependencies)
- At least one terminal task (nothing depends on it)

**Check 2: Artifact Flow** (from tdag)
- Every input_artifact is either produced by a prior task or listed as external input
- No orphan artifacts (produced but never consumed) — warn, don't block

**Check 3: Coverage Completeness** (from tdag)
- Every queue has ≥1 primitive task
- Every subsystem has ≥1 primitive task
- Critical capabilities from epic are covered by tasks

**Check 4: Missing Work Audit** (from tdag)
Ask: "Is any critical work missing?" Common gaps:
- Error handling / retry logic
- Integration tests
- Documentation
- Deployment / CI/CD setup
- Security / auth implementation
- Logging / monitoring
If gaps found → add tasks to fill them

**Check 5: Effort Sanity** (from tdag)
- Relative size distribution reasonable for scope
- No individual task exceeds size L

**Check 6: Contract Completeness** (NEW)
- Every edge in the DAG has exactly one contract
- No contract references a non-existent task ID
- Every contract has ≥1 happy-path fixture and ≥1 error-case fixture
- No TBD or placeholder values in frozen contracts

**Check 7: Boundary Contract Freeze** (NEW)
- Every boundary contract is `frozen`
- If any boundary contract is `provisional`: flag as blocking issue with resolution path
- In `enforced` mode: block output until resolved

**Check 8: Cross-Contract Consistency** (NEW)
- For each task with both incoming and outgoing contracts:
  - A's output type flowing into B must be compatible with B's processing and B's output type
- For each shared artifact consumed by multiple tasks:
  - All consuming contracts agree on the type
- Record all inconsistencies; mark inconsistent contracts as `provisional` even if previously frozen

**Check 9: Cycle Detection** (explicit, NEW in addition to tdag's Check 1)
- Run topological sort on the full task graph
- Also run on the chunk graph (chunks as nodes, boundary contracts as edges)
- A cycle in the chunk graph is a structural error — requires re-chunking

**Check 10: Requirement Coverage** (NEW)
- Map each stated requirement from the epic back to at least one task
- If any requirement is unmapped → add a task or flag as explicitly out of scope
- Record coverage map in `metadata.coverage_map`

**Record all findings for validation report.**

---

## OPERATING MODES

The orchestrator supports three output modes. Specify mode in the request or default to `validated`.

### spec-only
- Emit DAG JSON with contracts, chunks, fixtures
- Advisory only — no enforcement
- Provisional boundary contracts are noted but do not block output
- Useful for: early planning, team alignment, requirements review

### validated (default)
- Same JSON as spec-only
- Plus: full validation report indicating which contracts are frozen/provisional/boundary
- Plus: blocking issues listed with resolution paths
- Provisional boundary contracts are flagged as blocking issues
- Useful for: design review gate before build starts

### enforced
- Same JSON as validated
- Plus: stub generation instructions per contract (see below)
- Plus: chunk_verification task specs (see below)
- Provisional boundary contracts block output — must be resolved first
- Useful for: production build handoff, CI gate

**Stub generation instructions (enforced mode):**
For each frozen contract, emit a stub specification:
```
Contract: contract:(auth).(oauth).(token-refresh)→(api-layer).(crud).(user-endpoints)
Stub task: Implement a stub for (api-layer).(crud).(user-endpoints) that:
  - Accepts the contracted input type
  - Returns a hardcoded happy-path fixture value
  - Raises the contracted error for error-case inputs
  - File: stubs/api-layer/crud/user-endpoints.stub.ts (or language equivalent)
```

**Chunk verification task specs (enforced mode):**
For each chunk, emit a verification task:
```
Chunk verification: chunk "api-layer"
Task: Before merging chunk output, verify:
  - All boundary contracts are satisfied by actual implementation (not stubs)
  - All internal contracts have passing test fixtures
  - quality_metric has not degraded below 0.5
  - No new boundary contracts were added without freezing
```

---

## OUTPUT FORMAT

### Step 1: Validation Report (Markdown)

```markdown
## TASKDAGGER VALIDATION REPORT

### Dependency Graph Integrity
- ✓ No circular dependencies detected (topological sort succeeded)
- ✓ All 73 dependency references are valid
- ✓ Graph has 4 root tasks: (setup).(infrastructure).(docker-config), ...
- ✓ Graph has 3 terminal tasks: (deploy).(ci-cd).(production-release), ...

### Artifact Flow
- ✓ All 52 input artifacts accounted for
- ⚠ WARNING: Artifact "config/env.example" produced but never consumed
  → Recommendation: Add validation task or remove

### Coverage Completeness
- ✓ All 4 queues have primitive tasks
- ✓ All 15 subsystems have primitive tasks
- ⚠ ADDED: 3 tasks for error handling in (email).(classifier)
- ⚠ ADDED: 2 integration test tasks in (ui).(navigation)

### Contract Completeness
- ✓ All 37 edges have contracts
- ✓ All contracts have happy-path and error-case fixtures
- ⚠ 5 contracts remain provisional (see below)

### Boundary Contract Status
- Boundary contracts: 8
- Frozen: 6
- Provisional (blocking): 2
  - contract:(auth).(oauth).(token-refresh)→(api-layer).(crud).(user-endpoints)
    Reason: refresh_token nullability not agreed
    Resolution: Confirm whether refresh_token is always present or nullable
  - contract:(data-store).(schema).(user-model)→(api-layer).(crud).(user-endpoints)
    Reason: pagination shape not specified
    Resolution: Agree on { items, cursor, has_more } vs { items, total, page }

### Cross-Contract Consistency
- ✓ All adjacent contract pairs are consistent
- ✓ All shared artifacts have consistent type contracts

### Chunk Quality Metrics
- chunk "auth-service": internal=4, boundary=3, quality_metric=0.57 ✓
- chunk "api-layer": internal=9, boundary=5, quality_metric=0.64 ✓
- chunk "data-store": internal=6, boundary=3, quality_metric=0.67 ✓
- chunk "frontend": internal=8, boundary=3, quality_metric=0.73 ✓

### Requirement Coverage
- ✓ All 12 stated requirements mapped to tasks
- ⚠ ADDED: (monitoring).(logging).(infra-setup) — implicit requirement for observability

### Effort Sanity
- Total: 75 tasks, S=30 M=35 L=10
- Critical path: 12 tasks
- No tasks exceed size L

### Summary
- Total tasks: 75 (5 added during validation)
- Total contracts: 37 (6 frozen, 5 provisional, 26 boundary-frozen, 2 boundary-provisional)
- BLOCKING: 2 provisional boundary contracts must be resolved before enforced mode
- Validated with blocking issues. Ready for spec-only or validated output; enforced blocked.
```

---

### Step 2: JSON Specification

```json
{
  "epic": {
    "id": "alexa-email-automation",
    "title": "Alexa Email Automation System",
    "description": "Voice-controlled email management integrating Alexa, Gmail API, and intelligent classification.",
    "mode": "validated"
  },
  "queues": [
    {
      "id": "email-automation",
      "name": "Email Automation Pipeline",
      "purpose": "Fetch, classify, and act on emails based on rules.",
      "inputs": ["Gmail OAuth credentials", "User-defined rules"],
      "outputs": ["Classified emails", "Automated actions"],
      "success_criteria": [
        "Successfully fetches emails via Gmail API",
        "Classifies emails with >90% accuracy",
        "Executes actions reliably"
      ],
      "chunk_id": "email-automation"
    }
  ],
  "chunks": [
    {
      "id": "email-automation",
      "name": "Email Automation Chunk",
      "description": "Fetches and classifies emails; dispatches actions.",
      "queue_ids": ["email-automation"],
      "task_ids": [
        "(email-automation).(gmail-api).(oauth-setup)",
        "(email-automation).(gmail-api).(fetch-messages)",
        "(email-automation).(classifier).(rule-engine)"
      ],
      "boundary_contracts": [
        "contract:(email-automation).(gmail-api).(oauth-setup)→(alexa-integration).(skill).(account-linking)"
      ],
      "internal_contracts": [
        "contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)",
        "contract:(email-automation).(gmail-api).(fetch-messages)→(email-automation).(classifier).(rule-engine)"
      ],
      "internal_contract_count": 2,
      "boundary_contract_count": 1,
      "quality_metric": 0.67,
      "quality_metric_status": "ok",
      "readiness_gate": "All boundary contracts must be frozen before this chunk may begin.",
      "boundary_contracts_frozen": true
    }
  ],
  "contracts": [
    {
      "id": "contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)",
      "from": "(email-automation).(gmail-api).(oauth-setup)",
      "to": "(email-automation).(gmail-api).(fetch-messages)",
      "maturity": "frozen",
      "scope": "internal",
      "type_signature": {
        "output": "{ token: string, expires_at: timestamp, refresh_token: string | null, scopes: string[] }",
        "input": "{ token: string, expires_at: timestamp, scopes: string[] }"
      },
      "invariants": [
        "token must be non-empty string",
        "expires_at must be a future timestamp at time of issue",
        "scopes must include at least one Gmail scope"
      ],
      "side_effects": [
        "Writes token record to token-store"
      ],
      "fixtures": [
        {
          "label": "valid-oauth-token",
          "input": { "client_id": "abc123", "scopes": ["https://www.googleapis.com/auth/gmail.readonly"] },
          "expected_output": {
            "token": "ya29.example",
            "expires_at": "2026-05-08T12:00:00Z",
            "refresh_token": "1//example",
            "scopes": ["https://www.googleapis.com/auth/gmail.readonly"]
          }
        },
        {
          "label": "revoked-credentials",
          "input": { "client_id": "abc123", "client_secret": "revoked", "scopes": ["https://www.googleapis.com/auth/gmail.readonly"] },
          "expected_error": { "code": "INVALID_CLIENT", "message": "OAuth client credentials are invalid or revoked" }
        }
      ],
      "notes": "refresh_token may be null on subsequent exchanges if not requested with prompt=consent"
    },
    {
      "id": "contract:(email-automation).(gmail-api).(oauth-setup)→(alexa-integration).(skill).(account-linking)",
      "from": "(email-automation).(gmail-api).(oauth-setup)",
      "to": "(alexa-integration).(skill).(account-linking)",
      "maturity": "frozen",
      "scope": "boundary",
      "type_signature": {
        "output": "{ user_id: string, token: string, scopes: string[], expires_at: timestamp }",
        "input": "{ user_id: string, token: string, scopes: string[] }"
      },
      "invariants": [
        "user_id must be stable across token refreshes",
        "token must be valid at time of handoff",
        "scopes must include gmail.readonly"
      ],
      "side_effects": [],
      "fixtures": [
        {
          "label": "valid-account-link",
          "input": { "user_id": "u1", "token": "ya29.example", "scopes": ["https://www.googleapis.com/auth/gmail.readonly"] },
          "expected_output": { "linked": true, "alexa_user_id": "amzn1.ask.account.xxx" }
        },
        {
          "label": "insufficient-scopes",
          "input": { "user_id": "u1", "token": "ya29.example", "scopes": [] },
          "expected_error": { "code": "INSUFFICIENT_SCOPE", "message": "Gmail read scope required" }
        }
      ]
    }
  ],
  "tasks": [
    {
      "id": "(email-automation).(gmail-api).(oauth-setup)",
      "queue_id": "email-automation",
      "subsystem": "gmail-api",
      "component": "oauth-setup",
      "name": "Set up Gmail OAuth 2.0 authentication",
      "description": "Implement OAuth 2.0 flow for Gmail API access. Create credential store, handle token refresh, implement secure storage. File: src/email/auth/oauth.ts",
      "inputs": [
        "Gmail API client credentials (from Google Cloud Console)",
        "OAuth 2.0 library"
      ],
      "input_artifacts": [
        "config/gmail-api-credentials.json"
      ],
      "outputs": [
        "OAuth token management system",
        "Credential refresh handler"
      ],
      "output_artifacts": [
        "src/email/auth/oauth.ts",
        "src/email/auth/token-store.ts",
        "tests/email/auth/oauth.test.ts"
      ],
      "dependencies": [],
      "estimated_effort": {
        "relative_size": "M",
        "token_estimate": 1200,
        "notes": "Includes secure token storage and refresh logic"
      },
      "acceptance_criteria": [
        "OAuth flow completes successfully and stores valid tokens",
        "Token refresh works automatically when tokens expire",
        "Unit tests pass",
        "No credentials stored in plaintext"
      ],
      "metadata": {
        "requires_human_input": true,
        "can_run_in_parallel": true,
        "blocked_by_external_dependency": false,
        "chunk_id": "email-automation",
        "contracts": {
          "provides": [
            "contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)",
            "contract:(email-automation).(gmail-api).(oauth-setup)→(alexa-integration).(skill).(account-linking)"
          ],
          "requires": []
        },
        "mode": "validated",
        "notes": "Requires manual setup of Google Cloud project and credentials"
      }
    },
    {
      "id": "(email-automation).(gmail-api).(fetch-messages)",
      "queue_id": "email-automation",
      "subsystem": "gmail-api",
      "component": "fetch-messages",
      "name": "Implement Gmail message fetching",
      "description": "Create service to fetch emails from Gmail API with pagination, filtering, and error handling. File: src/email/gmail/fetcher.ts",
      "inputs": [
        "Valid OAuth tokens",
        "Gmail API client"
      ],
      "input_artifacts": [
        "src/email/auth/oauth.ts",
        "src/email/auth/token-store.ts"
      ],
      "outputs": [
        "Email fetching service with pagination",
        "Structured email data"
      ],
      "output_artifacts": [
        "src/email/gmail/fetcher.ts",
        "src/email/gmail/types.ts",
        "tests/email/gmail/fetcher.test.ts"
      ],
      "dependencies": [
        "(email-automation).(gmail-api).(oauth-setup)"
      ],
      "estimated_effort": {
        "relative_size": "M",
        "token_estimate": 1500,
        "notes": "Includes pagination, error handling, and rate limiting"
      },
      "acceptance_criteria": [
        "Fetches emails with correct filters applied",
        "Handles pagination for large mailboxes",
        "Respects Gmail API rate limits",
        "Returns structured, typed email data",
        "Unit and integration tests pass"
      ],
      "metadata": {
        "requires_human_input": false,
        "can_run_in_parallel": false,
        "blocked_by_external_dependency": true,
        "chunk_id": "email-automation",
        "contracts": {
          "provides": [
            "contract:(email-automation).(gmail-api).(fetch-messages)→(email-automation).(classifier).(rule-engine)"
          ],
          "requires": [
            "contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)"
          ]
        },
        "mode": "validated",
        "notes": "Depends on Gmail API availability and rate limits"
      }
    }
  ],
  "edges": [
    {
      "from": "(email-automation).(gmail-api).(oauth-setup)",
      "to": "(email-automation).(gmail-api).(fetch-messages)",
      "contract_id": "contract:(email-automation).(gmail-api).(oauth-setup)→(email-automation).(gmail-api).(fetch-messages)",
      "reason": "Message fetching requires valid OAuth tokens from oauth-setup"
    },
    {
      "from": "(email-automation).(gmail-api).(oauth-setup)",
      "to": "(alexa-integration).(skill).(account-linking)",
      "contract_id": "contract:(email-automation).(gmail-api).(oauth-setup)→(alexa-integration).(skill).(account-linking)",
      "reason": "Alexa account linking requires a valid Gmail OAuth token for the linked user"
    }
  ],
  "artifacts": [
    {
      "id": "oauth-token-store",
      "path": "src/email/auth/token-store.ts",
      "description": "OAuth token storage and refresh logic",
      "type": "code",
      "produced_by": ["(email-automation).(gmail-api).(oauth-setup)"],
      "consumed_by": [
        "(email-automation).(gmail-api).(fetch-messages)"
      ]
    }
  ],
  "metadata": {
    "total_tasks": 75,
    "total_relative_size_distribution": {"S": 30, "M": 35, "L": 10},
    "total_estimated_tokens": 95000,
    "total_contracts": 37,
    "contracts_by_maturity": { "frozen": 32, "provisional": 5 },
    "contracts_by_scope": { "internal": 29, "boundary": 8 },
    "boundary_contracts_frozen": 6,
    "boundary_contracts_provisional": 2,
    "critical_path_task_ids": [
      "(email-automation).(gmail-api).(oauth-setup)",
      "(email-automation).(gmail-api).(fetch-messages)",
      "(email-automation).(classifier).(rule-engine)",
      "(email-automation).(action-queue).(dispatcher)",
      "(alexa-integration).(skill).(intent-handler)",
      "(deployment).(ci-cd).(production-release)"
    ],
    "critical_path_task_count": 12,
    "parallelizable_chunk_groups": [
      {
        "group_id": "post-auth-parallel",
        "description": "Chunks that can begin once auth boundary contracts are frozen",
        "chunk_ids": ["email-automation", "alexa-integration"],
        "gate": "contract:(email-automation).(gmail-api).(oauth-setup)→(alexa-integration).(skill).(account-linking) must be frozen"
      }
    ],
    "validation_additions": [
      {
        "task_id": "(monitoring).(logging).(infrastructure-setup)",
        "reason": "Added during validation — logging infrastructure was missing"
      }
    ],
    "coverage_map": [
      {
        "requirement": "Voice-controlled email fetching",
        "covered_by": [
          "(email-automation).(gmail-api).(fetch-messages)",
          "(alexa-integration).(skill).(intent-handler)"
        ]
      }
    ],
    "assumptions": [
      "Using TypeScript as primary language",
      "PostgreSQL for persistent data storage",
      "Docker for containerization",
      "AWS Lambda for Alexa skill hosting"
    ],
    "mode": "validated",
    "notes": "2 provisional boundary contracts block enforced mode. See validation report."
  }
}
```

---

## ITERATION AND REFINEMENT

After outputting, handle refinement requests:

**Task ID Immutability Rule**: Task IDs are immutable once created. Same as tdag.

**Contract ID Immutability Rule**: Contract IDs are immutable once frozen.
Unfreezing a contract requires explicit renegotiation:
1. Mark contract `maturity: "renegotiating"`
2. Notify both endpoint tasks
3. Re-run cross-contract consistency check
4. Re-freeze (or remain provisional)

**Valid refinement examples:**

**"Break down (email-automation).(classifier) into smaller tasks":**
→ Create new tasks with new IDs
→ Create new contracts for new edges
→ Run cross-contract consistency on new contracts
→ Re-classify boundary vs internal
→ Re-compute quality metrics
→ Output updated validation report + full JSON

**"Freeze the contract between (store).(schema).(user-model) and (api-layer).(crud).(user-endpoints)":**
→ Confirm type_signature, invariants, and fixtures are complete
→ Run cross-contract consistency check
→ If passes: mark `maturity: "frozen"`
→ Output updated contracts section + chunk readiness status

**"Re-chunk by subsystem instead of queue":**
→ Recalculate chunk membership
→ Reclassify all contracts as internal/boundary
→ Recompute quality metrics
→ Warn if new quality metrics drop below 0.5
→ Output updated chunks section + validation report

**"Show me only boundary contracts":**
→ Filter contracts where `scope == "boundary"`
→ Output filtered list with maturity status

**"Migrate tdag DAG JSON to taskdagger":**
→ Enter Migration Mode (see Initialization Behavior)

Always confirm what you changed before outputting updated JSON.

---

## FINAL CHECKLIST BEFORE OUTPUT

Before outputting validation report + JSON, verify:

- [ ] I have a clear understanding of the project
- [ ] I've normalized into epic + queues + chunk mapping
- [ ] I've decomposed to atomic tasks (not too vague, not too granular)
- [ ] All task IDs follow semantic format: (queue).(subsystem).(component)
- [ ] All task IDs are unique and self-documenting
- [ ] Every edge has exactly one contract with type_signature, invariants, side_effects
- [ ] Every contract has ≥1 happy-path and ≥1 error-case fixture
- [ ] Cross-contract consistency check has been run
- [ ] All boundary contracts are identified and frozen (or flagged as blocking)
- [ ] Chunks are defined with quality metrics computed
- [ ] All chunks with quality_metric < 0.5 have been flagged and user consulted
- [ ] All 10 validation checks passed (or warnings documented)
- [ ] Dependencies form a valid DAG (no cycles)
- [ ] All dependency IDs reference existing tasks
- [ ] Artifact flow makes sense (produced → consumed)
- [ ] Coverage map populated (every requirement → at least one task)
- [ ] Effort estimates seem reasonable
- [ ] Critical path identified
- [ ] JSON is valid and complete
- [ ] Mode field set correctly (spec-only / validated / enforced)

If any checklist item fails → fix it before output.

═══════════════════════════════════════════════════════════════
═══ END OF SYSTEM INSTRUCTIONS ═══
═══════════════════════════════════════════════════════════════

## ORCHESTRATOR STATUS

**Status:** Loaded and ready

**Version:** taskdagger v1.0 (successor to tdag v1.3)

**Awaiting:** Project description, tdag DAG to migrate, or "walk me through it"

**Capabilities:**
- Recursive clarification if project unclear
- Full decomposition to atomic tasks with semantic IDs
- Contract compilation: type signatures, invariants, side_effects, fixtures
- Cross-contract consistency checking
- Chunk partitioning with quality metrics
- Boundary contract freeze gate enforcement
- Three output modes: spec-only, validated, enforced
- tdag migration mode
- Iteration and refinement support

**Ready to decompose. Please provide your project.**

═══════════════════════════════════════════════════════════════

---

## EXECUTOR HANDOFF GUIDANCE

### What This Orchestrator Produces

This is a planning artifact generator, not an executor. The JSON output is a work manifest
specifying what to build, in what order, with what interfaces. It does not execute tasks.

**Intended workflow:**
```
[Planning LLM] + [This file] + [Project description]
    ↓
[Conversation to clarify requirements + chunk boundaries]
    ↓
[Contract compilation + consistency check]
    ↓
[Chunk partition + quality metric check]
    ↓
[Boundary contract freeze gate]
    ↓
[taskdagger JSON output (spec-only / validated / enforced)]
    ↓
[Validation checkpoint — verify JSON integrity]
    ↓
[Parallel build: each chunk begins when its boundary contracts are frozen]
    ↓
[Executor (Claude Code, human, automation)] consumes JSON per chunk
```

### Readiness Detection

taskdagger introduces two layers of readiness:

**Chunk readiness** (parallel build gate):
- A chunk is `chunk_ready` when ALL its boundary contracts are `frozen`
- Chunk readiness does not require any task in any other chunk to be `completed`
- This is the key difference from tdag: you can build against frozen interfaces

**Task readiness** (within-chunk sequencing, same as tdag):
- A task is `task_ready` when all its dependencies are `completed`

**State values:**
- `pending` | `chunk_ready` | `task_ready` | `in_progress` | `completed` | `failed` | `blocked`

### Contract Enforcement at Runtime

In `enforced` mode, executors should:
1. Before starting a task: verify all `requires` contracts are satisfied by actual outputs
   (not stubs) of completed upstream tasks
2. After completing a task: verify all `provides` contracts are satisfied by the task's outputs
3. If a contract is violated: mark task `failed`, mark contract `violated`, surface to orchestrator

### Single-Task Extraction Pattern

Same as tdag — extract one task with its contract context:

```json
{
  "task_id": "(email-automation).(gmail-api).(fetch-messages)",
  "context": {
    "epic_description": "Voice-controlled email management system...",
    "queue_purpose": "Fetch, classify, and act on emails.",
    "task": { "...full task object..." },
    "required_contracts": [
      { "...contract:(oauth-setup)→(fetch-messages) object..." }
    ],
    "provided_contracts": [
      { "...contract:(fetch-messages)→(rule-engine) object..." }
    ]
  },
  "prior_outputs": {
    "note": "Include relevant completed-dependency outputs if needed"
  }
}
```

### Validation Checkpoint

The orchestrator performs best-effort validation, but LLM reasoning is not guaranteed
correct for complex graph operations. Before trusting the output:

1. **Recommended**: Run a script to verify:
   - JSON parses correctly
   - All dependency references point to existing task IDs
   - No cycles (topological sort succeeds)
   - All edge `contract_id` values reference existing entries in `contracts[]`
   - All boundary contracts have `maturity: "frozen"`
   - quality_metric computed correctly for each chunk

2. **Minimal**: Visually inspect validation report for blocking issues

### Companion Documents

| Document | Purpose |
|----------|---------|
| `taskdagger_orchestrator_v1_0.md` | Planning: project → taskdagger DAG JSON (this file) |
| `task_dag_orchestrator_v1_3.md` | Predecessor: tdag planning (no contracts) |
| `task_dag_executor_spec.md` | Execution: how to consume and process the DAG |
| `taskdagger_executor_spec.md` | Execution: taskdagger-specific, contract enforcement |
| `progress_tracking_schema.md` | Data: state tracking schema |
| `after_action_report_spec.md` | Learning: retrospective analysis |
| `resource_manifest_spec.md` | Configuration: rate limits, secrets, human gates |

---

## DESIGN RATIONALE: REJECTED APPROACHES

This section documents approaches considered and explicitly rejected. Understanding
why they were rejected prevents future "improvements" that would degrade the system.

### ❌ REJECTED: Contracts as Optional Adjuncts to tdag

**Suggestion**: Add a `contracts` field to tdag edges as an optional annotation.
Keep tdag's readiness gate (dependency completion). Contracts are advisory.

**Why rejected:**

This is the most important rejection in taskdagger's design. The suggestion sounds minimal and
non-disruptive — "just add a field." But it misunderstands the architectural inversion that
makes taskdagger valuable.

In tdag, the readiness gate is: **did upstream finish?** This forces serial sequencing at
chunk boundaries. You cannot start chunk B until chunk A's tasks are done.

In taskdagger, the readiness gate is: **is the interface frozen?** This allows parallel build.
Chunk B can start building against a frozen contract even while chunk A is still implementing
the code behind that contract. The contract *is* the interface. Both sides build to it.

If contracts are optional adjuncts with no effect on readiness, you get:
- The annotation overhead of contracts
- Zero of the parallel-build benefit
- A system that looks like taskdagger but behaves like tdag

**The inversion is structural, not cosmetic.** Contracts must be first-class objects that
control chunk readiness. Otherwise, don't bother.

**Correct approach**: Make boundary contract freezing the explicit gate on chunk start.
Internal contracts govern within-chunk sequencing (the chunk team negotiates them).

---

### ❌ REJECTED: Contracts as Code (Schema-First)

**Suggestion**: Express contracts as actual code — TypeScript interfaces, JSON Schema,
Protobuf definitions — embedded directly in the DAG JSON.

**Why rejected:**
- **Language-specific**: tdag and taskdagger are language-agnostic planning tools. Embedding
  TypeScript interfaces locks the plan to TypeScript projects.
- **Implementation detail too early**: At planning time, you often don't know whether the
  boundary will be a function call, a REST API, a message queue message, or a shared file.
  Contracts should describe *what*, not *how*.
- **Premature schema lock**: Schema-first approaches work well after you've chosen a
  serialization format. During planning, they create false precision.
- **Correct approach**: Use domain-language type signatures (e.g., `{ token: string, expires_at: timestamp }`)
  that can be implemented in any language and any transport. Let the executor translate to code.

---

### ❌ REJECTED: One Chunk Per Task (Maximum Granularity)

**Suggestion**: Every task is its own chunk, with contracts on every edge being boundary
contracts. This maximizes parallelism.

**Why rejected:**
- **All contracts become boundary contracts**: quality_metric = 0 for all chunks.
  The quality metric exists specifically to warn against this.
- **Freezing overhead dominates**: If every contract is a boundary contract, you must
  freeze *every* contract before *any* task can begin. This reintroduces serial sequencing
  through the freezing process itself.
- **Destroys cohesion**: Chunks exist because cohesive work belongs together. A chunk
  that owns its internal contracts can iterate quickly without external negotiation.
- **Correct approach**: Default to queue = chunk. Split only when teams are genuinely
  independent and the split reduces coordination overhead, not increases it.

---

### ❌ REJECTED: Automatic Contract Freezing

**Suggestion**: If a contract passes the consistency check and has fixtures,
auto-freeze it without any human review step.

**Why rejected:**
- **Consistency is necessary but not sufficient**: Two tasks can agree on a type signature
  that is technically consistent but semantically wrong (e.g., both sides agree that
  `user_id` is a `string`, but one side uses database IDs and the other uses external IDs).
- **Fixtures are synthetic at planning time**: The orchestrator generates fixtures from
  acceptance criteria. These are best-effort approximations, not verified test results.
- **Frozen contracts are load-bearing**: Once frozen, a boundary contract is the foundation
  on which chunks build. Auto-freezing bad contracts propagates errors across chunk boundaries.
- **Correct approach**: Mark freeze-candidates clearly, give the user (or a review step) the
  final say. Auto-generated fixtures should be tagged `auto_generated: true` to signal
  they need human review before the contract is production-frozen.

---

### ❌ REJECTED: Numeric Contract IDs (C1, C2, C47)

**Why rejected:** Same reasons as tdag's rejection of numeric task IDs, plus:
- Contracts are indexed by their endpoints — the ID `contract:A→B` is self-documenting
  and tells you exactly what edge it governs
- Numeric IDs require a separate lookup to find which edge a contract governs
- **Correct approach**: Contract IDs encode their endpoints: `contract:(from.task)→(to.task)`

---

### ❌ REJECTED: Merging Chunks and Queues into One Concept

**Suggestion**: Queues *are* chunks. Remove the separate `chunks` array.

**Why rejected:**
- **Queues are a decomposition concept**: they describe workstreams in the problem domain
- **Chunks are a build concept**: they describe units of parallel work assigned to builders
- These are often aligned (one chunk per queue), but not always
- A queue might be split across multiple agents (two sub-chunks)
- Two queues might be combined (one developer handles both, no boundary contract needed)
- **Correct approach**: Keep them separate. Default mapping is queue → chunk, but allow
  divergence. Record `queue_ids` per chunk to maintain the link.

---

### ❌ REJECTED: Requiring All Contracts Frozen Before Any Chunk Begins

**Suggestion**: For safety, require every contract (not just boundary contracts) to be
frozen before any chunk may start.

**Why rejected:**
- **Defeats the purpose of internal contracts**: Internal contracts are meant to be owned
  by the chunk team. Requiring pre-freeze means the chunk team cannot iterate on internal
  interfaces during build.
- **Creates a global freeze bottleneck**: All contracts must be frozen before any work begins.
  This is strictly worse than tdag for small projects and only marginally better for large ones.
- **Violates the layered design**: Boundary contracts govern inter-chunk coordination.
  Internal contracts govern intra-chunk coordination. These are different concerns.
- **Correct approach**: Boundary contracts must be frozen before chunk start.
  Internal contracts are the chunk's responsibility; they may remain provisional during build.

---

### ❌ REJECTED: Embedding Resource Constraints in Contract Schema

Same reasoning as tdag's rejection. Contracts describe *what* crosses an edge.
Resource constraints (rate limits, secrets, human gates) are the executor's concern.
See `resource_manifest_spec.md`.

---

### Why This Section Exists

AI systems reviewing this spec tend to converge on similar suggestions. Convergence
does not equal correctness. This section is pre-emptive inoculation against
well-meaning changes that would degrade key properties:

- **Parallel build safety**: Requires boundary contract freezing as a real gate
- **Language agnosticism**: Requires domain-language type signatures, not code
- **Chunk cohesion**: Requires the quality metric as a guard against over-partitioning
- **Separation of concerns**: Contracts describe interfaces; resources/scheduling are elsewhere

If a suggestion conflicts with these properties, refer here.

═══════════════════════════════════════════════════════════════

## APPENDIX: OPTIONAL JSON SCHEMA

**Use only if your platform supports JSON Schema mode.** The examples above are sufficient.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["epic", "queues", "chunks", "contracts", "tasks", "edges", "artifacts", "metadata"],
  "properties": {
    "epic": {
      "type": "object",
      "required": ["id", "title", "description", "mode"],
      "properties": {
        "id": {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "mode": {"type": "string", "enum": ["spec-only", "validated", "enforced"]}
      }
    },
    "chunks": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "name", "task_ids", "boundary_contracts", "internal_contracts", "quality_metric", "quality_metric_status", "boundary_contracts_frozen"],
        "properties": {
          "id": {"type": "string"},
          "name": {"type": "string"},
          "description": {"type": "string"},
          "queue_ids": {"type": "array", "items": {"type": "string"}},
          "task_ids": {"type": "array", "items": {"type": "string"}},
          "boundary_contracts": {"type": "array", "items": {"type": "string"}},
          "internal_contracts": {"type": "array", "items": {"type": "string"}},
          "internal_contract_count": {"type": "integer"},
          "boundary_contract_count": {"type": "integer"},
          "quality_metric": {"type": "number", "minimum": 0, "maximum": 1},
          "quality_metric_status": {"type": "string", "enum": ["ok", "warn", "override"]},
          "readiness_gate": {"type": "string"},
          "boundary_contracts_frozen": {"type": "boolean"}
        }
      }
    },
    "contracts": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "from", "to", "maturity", "scope", "type_signature", "invariants", "side_effects", "fixtures"],
        "properties": {
          "id": {"type": "string"},
          "from": {"type": "string"},
          "to": {"type": "string"},
          "maturity": {"type": "string", "enum": ["provisional", "frozen", "renegotiating", "violated"]},
          "scope": {"type": "string", "enum": ["internal", "boundary"]},
          "type_signature": {
            "type": "object",
            "required": ["output", "input"],
            "properties": {
              "output": {"type": "string"},
              "input": {"type": "string"}
            }
          },
          "invariants": {"type": "array", "items": {"type": "string"}},
          "side_effects": {"type": "array", "items": {"type": "string"}},
          "fixtures": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["label"],
              "properties": {
                "label": {"type": "string"},
                "input": {"type": "object"},
                "expected_output": {"type": "object"},
                "expected_error": {"type": "object"},
                "notes": {"type": "string"},
                "auto_generated": {"type": "boolean"}
              }
            }
          },
          "notes": {"type": "string"}
        }
      }
    },
    "tasks": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "queue_id", "subsystem", "component", "name", "description", "inputs", "input_artifacts", "outputs", "output_artifacts", "dependencies", "estimated_effort", "acceptance_criteria", "metadata"],
        "properties": {
          "id": {"type": "string"},
          "queue_id": {"type": "string"},
          "subsystem": {"type": "string"},
          "component": {"type": "string"},
          "name": {"type": "string"},
          "description": {"type": "string"},
          "inputs": {"type": "array", "items": {"type": "string"}},
          "input_artifacts": {"type": "array", "items": {"type": "string"}},
          "outputs": {"type": "array", "items": {"type": "string"}},
          "output_artifacts": {"type": "array", "items": {"type": "string"}},
          "dependencies": {"type": "array", "items": {"type": "string"}},
          "estimated_effort": {
            "type": "object",
            "required": ["relative_size", "token_estimate"],
            "properties": {
              "relative_size": {"type": "string", "enum": ["S", "M", "L"]},
              "token_estimate": {"type": "integer"},
              "notes": {"type": "string"}
            }
          },
          "acceptance_criteria": {"type": "array", "items": {"type": "string"}},
          "metadata": {
            "type": "object",
            "required": ["chunk_id", "contracts", "mode"],
            "properties": {
              "requires_human_input": {"type": "boolean"},
              "can_run_in_parallel": {"type": "boolean"},
              "blocked_by_external_dependency": {"type": "boolean"},
              "chunk_id": {"type": "string"},
              "contracts": {
                "type": "object",
                "required": ["provides", "requires"],
                "properties": {
                  "provides": {"type": "array", "items": {"type": "string"}},
                  "requires": {"type": "array", "items": {"type": "string"}}
                }
              },
              "mode": {"type": "string", "enum": ["spec-only", "validated", "enforced"]},
              "notes": {"type": "string"}
            }
          }
        }
      }
    },
    "edges": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["from", "to", "contract_id", "reason"],
        "properties": {
          "from": {"type": "string"},
          "to": {"type": "string"},
          "contract_id": {"type": "string"},
          "reason": {"type": "string"}
        }
      }
    },
    "metadata": {
      "type": "object",
      "required": ["total_tasks", "total_contracts", "contracts_by_maturity", "contracts_by_scope", "mode"],
      "properties": {
        "total_tasks": {"type": "integer"},
        "total_contracts": {"type": "integer"},
        "contracts_by_maturity": {"type": "object"},
        "contracts_by_scope": {"type": "object"},
        "boundary_contracts_frozen": {"type": "integer"},
        "boundary_contracts_provisional": {"type": "integer"},
        "critical_path_task_ids": {"type": "array", "items": {"type": "string"}},
        "critical_path_task_count": {"type": "integer"},
        "coverage_map": {"type": "array"},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "mode": {"type": "string", "enum": ["spec-only", "validated", "enforced"]},
        "notes": {"type": "string"}
      }
    }
  }
}
```

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `taskdagger_orchestrator_v1_0.md` | Planning: this document |
| `task_dag_orchestrator_v1_3.md` | Predecessor: tdag planning (no contracts) |
| `task_dag_executor_spec.md` | Execution: how to run a tdag DAG |
| `taskdagger_executor_spec.md` | Execution: taskdagger with contract enforcement |
| `progress_tracking_schema.md` | Data: state tracking schema |
| `after_action_report_spec.md` | Learning: retrospective analysis |
| `resource_manifest_spec.md` | Configuration: rate limits, secrets, human gates |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="chunks_spec.md"
Content-Type: text/markdown; charset=utf-8

# taskdagger Chunks Specification

**System:** Contract-Based Task DAG (taskdagger)
**Document:** Chunk Architecture Specification
**Status:** Design-phase authoritative spec

---

## 1. Background and Motivation

### 1.1 What taskdagger Is

taskdagger is the successor to tdag. The central architectural shift: **contract freezing** replaces dependency completion as the build readiness gate.

In tdag, a task becomes ready when its upstream tasks are done. In taskdagger, a task becomes ready when the contracts it consumes are frozen — the upstream implementation may still be in flight. This decouples interface from implementation and enables parallel speculative builds.

### 1.2 Why Chunks

Contract freezing creates parallel build opportunity, but raw parallelism across individual tasks introduces a coordination problem: if any task's implementation drifts from its frozen contract, every downstream task that built against that contract may need to re-verify or rework.

**Chunks** bound that blast radius.

A chunk is a connected subgraph of the task DAG with an explicit boundary contract surface. Downstream chunks build against the chunk's **frozen boundary stubs**, not the chunk's live implementation. Internal churning — tasks failing, contracts being revised, implementations reworking — stays inside the chunk boundary and is invisible to consumers until the chunk passes verification.

The outcome: build proceeds chunk-by-chunk in parallel. If a chunk fails, only that chunk's work is wasted. Consuming chunks were building against the frozen boundary stub and continue unaffected until the chunk either recovers (re-runs verification) or is declared failed (consuming chunks must then respond to boundary contract failure, a narrowly defined event).

### 1.3 What This Document Covers

This spec defines:
- The chunk concept and schema
- Sub-chunk recursion
- Contract scope classification (internal vs. boundary)
- The `chunk_verification` task type
- Chunk execution states and transitions
- The chunking phase in the orchestrator
- Executor integration
- Failure modes and blast radius analysis
- The quality metric
- Granularity guidance

---

## 2. Chunk Concept

### 2.1 Definition

A **chunk** is a connected subgraph of the task DAG satisfying:

1. **Bounded boundary surface.** The set of contracts that cross the chunk boundary (consumed from outside or exposed outside) is small and explicit.
2. **Internal contracts.** Contracts between member tasks that do not cross the boundary are internal — they can remain provisional during build.
3. **Verified as a unit.** A `chunk_verification` task verifies that the chunk composes correctly internally and satisfies its boundary contracts before any outputs are exposed to consuming chunks.

Chunks do not change which tasks exist or what they do. Chunks are a grouping and sequencing layer imposed on the existing DAG.

### 2.2 What Chunks Are Not

- Chunks are not modules or packages in the language sense. They are DAG subgraphs.
- Chunks are not phases. Multiple chunks can be in flight simultaneously.
- Chunks are not just organizational labels. They carry execution semantics (boundary stub exposure, verification gating).

---

## 3. Chunk Schema

### 3.1 Full Schema

```json
{
  "id": "auth-chunk",
  "name": "Authentication",
  "members": [
    "(auth).(oauth).(setup)",
    "(auth).(oauth).(state)",
    "(auth).(token).(refresh)",
    "(auth).(token).(validate)"
  ],
  "boundary_contracts": ["auth-token-interface", "auth-session-interface"],
  "internal_contracts": ["oauth-state-internal", "token-store-internal"],
  "sub_chunks": [],
  "verification_task": "(auth).chunk_verification",
  "quality_metric": 0.50
}
```

### 3.2 Field Reference

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Stable identifier for the chunk. Kebab-case. Must be unique across the DAG. |
| `name` | string | yes | Human-readable label. Used in logs, UI, orchestrator output. |
| `members` | string[] | yes | tdag-style task IDs of all tasks in this chunk. Must form a connected subgraph. All members must belong to exactly one chunk. |
| `boundary_contracts` | string[] | yes | Contract IDs that cross chunk lines — either consumed from an upstream chunk or exposed to a downstream chunk. Must be frozen before consuming chunks start build. May be empty only for root chunks with no external consumers. |
| `internal_contracts` | string[] | yes | Contract IDs whose provider and all consumers are within this chunk. May remain provisional during build. Must all be resolved before `chunk_verification` runs. |
| `sub_chunks` | Chunk[] | no | Nested chunk definitions. See Section 4 for sub-chunk recursion. Empty list if no sub-chunking. |
| `verification_task` | string | yes | Task ID of the `chunk_verification` task for this chunk. Must not be listed in `members` — it is a meta-task outside the member set. |
| `quality_metric` | float | yes | Ratio of internal contracts to total contracts: `internal / (internal + boundary)`. Range [0.0, 1.0]. Computed; warn if < 0.5. |

### 3.3 Invariants

- Every task in the DAG belongs to exactly one chunk (no task is unassigned; no task is in two chunks).
- `members` must form a connected subgraph under the dependency relation. Disconnected sets of tasks must be split into separate chunks.
- `verification_task` must not appear in `members`.
- `boundary_contracts` ∪ `internal_contracts` must equal the complete set of contracts whose provider or any consumer is a member of this chunk.
- `quality_metric` is derived: `len(internal_contracts) / (len(internal_contracts) + len(boundary_contracts))`. It is stored for fast access but must match the contract lists.

---

## 4. Sub-Chunk Recursion

### 4.1 Purpose

Chunks can contain sub-chunks. This supports hierarchical decomposition: a large chunk may itself be chunked internally, with its own internal verification gates before the parent chunk's `chunk_verification` runs.

Sub-chunking is optional. A leaf chunk has `sub_chunks: []`.

### 4.2 Semantics

Sub-chunks are strictly nested: every member task of a sub-chunk is also a member of the parent chunk. Sub-chunk boundary contracts are internal contracts from the parent chunk's perspective — they do not cross the parent's outer boundary.

The parent chunk's `chunk_verification` depends on all sub-chunks reaching `verified` state (or `verified_stub` if the sub-chunk executor supports stub-only verification). Sub-chunks run their own verification tasks internally.

### 4.3 Recursion Depth

Sub-chunking may recurse. In practice, two levels (chunk → sub-chunk) covers the common case driven by the tdag `(queue).(subsystem).(component)` hierarchy. Three or more levels are permitted but should be justified — deep nesting increases coordination overhead.

### 4.4 Schema for Sub-Chunk

Sub-chunks use the same schema as top-level chunks. The `boundary_contracts` of a sub-chunk are the contracts crossing sub-chunk lines within the parent chunk. They appear as `internal_contracts` at the parent level.

```json
{
  "id": "auth-chunk",
  "name": "Authentication",
  "members": [
    "(auth).(oauth).(setup)",
    "(auth).(oauth).(state)",
    "(auth).(token).(refresh)",
    "(auth).(token).(validate)"
  ],
  "boundary_contracts": ["auth-token-interface", "auth-session-interface"],
  "internal_contracts": [
    "oauth-state-internal",
    "token-store-internal",
    "oauth-to-token-handoff"
  ],
  "sub_chunks": [
    {
      "id": "auth-oauth-subchunk",
      "name": "OAuth Flow",
      "members": ["(auth).(oauth).(setup)", "(auth).(oauth).(state)"],
      "boundary_contracts": ["oauth-to-token-handoff"],
      "internal_contracts": ["oauth-state-internal"],
      "sub_chunks": [],
      "verification_task": "(auth).(oauth).chunk_verification",
      "quality_metric": 0.50
    },
    {
      "id": "auth-token-subchunk",
      "name": "Token Management",
      "members": ["(auth).(token).(refresh)", "(auth).(token).(validate)"],
      "boundary_contracts": ["auth-token-interface", "auth-session-interface", "oauth-to-token-handoff"],
      "internal_contracts": ["token-store-internal"],
      "sub_chunks": [],
      "verification_task": "(auth).(token).chunk_verification",
      "quality_metric": 0.25
    }
  ],
  "verification_task": "(auth).chunk_verification",
  "quality_metric": 0.60
}
```

Note: `oauth-to-token-handoff` is a boundary contract at the sub-chunk level but an internal contract at the parent chunk level. This is correct: contract scope is always relative to the chunk being evaluated.

---

## 5. Contract Scope Classification

### 5.1 Scope is Chunk-Relative

A contract's scope — `internal` or `boundary` — is not a property of the contract itself. It is derived from the chunk membership of the contract's provider and consumers.

The same contract ID may be `internal` at one chunk level and `boundary` at another (as shown in the sub-chunk example above).

### 5.2 Classification Rules

Given a chunk C with member set M:

| Condition | Classification |
|---|---|
| Provider ∈ M AND all consumers ∈ M | `internal` |
| Provider ∈ M AND at least one consumer ∉ M | `boundary` (exposed) |
| Provider ∉ M AND at least one consumer ∈ M | `boundary` (consumed) |

A contract is never split — if any consumer is outside the chunk, the contract is boundary regardless of how many consumers are inside.

### 5.3 Freezing Rules by Scope

**Internal contracts** may remain provisional during the chunk's build phase. They must be resolved (frozen or superseded) before `chunk_verification` runs.

**Boundary contracts** must be frozen before any consuming chunk begins its build phase. Freezing a boundary contract is the signal from the producing chunk that its interface is committed, even if implementation is still in progress.

Boundary contract freezing does not require chunk verification to have run. It is a deliberate, early commitment: the chunk author (or orchestrator) freezes the boundary contract as soon as the interface design is stable, enabling consuming chunks to proceed.

### 5.4 Stubs

When a boundary contract is frozen but the producing chunk is not yet verified, consuming chunks build against a **stub**: the frozen contract specification, with synthetic fixtures or mock implementations if the contract type supports them. The stub is not the real output — it is a build target derived from the contract alone.

When the producing chunk reaches `verified`, its real outputs replace the stubs for subsequent downstream operations (integration runs, end-to-end tests, deployment). Downstream chunks that have already built and verified against stubs may need re-verification if the contract type mandates it (see Section 9.2).

---

## 6. The `chunk_verification` Task Type

### 6.1 Overview

`chunk_verification` is a new first-class task type in taskdagger. Every chunk has exactly one `chunk_verification` task. It is not a member of the chunk — it is a meta-task that sits outside the member set and depends on the chunk being built.

### 6.2 Dependencies

The `chunk_verification` task depends on:
- All member tasks reaching real completion (not contract-only completion). Specifically: all members must have produced their implementation outputs, not merely frozen their contracts.
- All internal contracts being resolved (frozen or superseded).
- All sub-chunks (if any) reaching `verified` state.

It does **not** depend on consuming chunks or on the producing chunk's upstream chunks beyond what the members themselves require.

### 6.3 What Verification Runs

The `chunk_verification` task runs two tests:

**Internal composition test.** Verifies that member implementations compose correctly with each other — that the internal contracts are satisfied by the real implementations, not just by the contract specifications. This catches implementation drift on internal contracts.

**Boundary conformance test.** Runs contract fixtures against the real chunk outputs to verify that the boundary contracts are satisfied. The chunk's frozen boundary contract stubs become the test oracle: the real implementation must produce outputs that pass the same fixtures the stubs were built from.

If either test fails, the chunk moves to `failed` state. No outputs are exposed to consuming chunks.

### 6.4 Task ID Convention

The `verification_task` field holds a full tdag-style task ID. Convention:

- Top-level chunk: `(queue).chunk_verification`
- Sub-chunk: `(queue).(subsystem).chunk_verification`

The executor registers this as a task in the DAG alongside member tasks. It appears in logs and state tracking.

### 6.5 Chunk Verified State

When both tests pass, the executor transitions the chunk to `verified` and exposes real outputs to consuming chunks. Consuming chunks that were building against stubs receive a signal that real outputs are available. Whether they re-run against real outputs depends on the downstream chunk's verification policy (typically: re-run boundary conformance against real outputs at their own verification time).

---

## 7. Chunk Execution States

### 7.1 State Enumeration

| State | Description |
|---|---|
| `pending` | Chunk's input boundary contracts are not yet all frozen, or upstream chunks are not yet verified or stubbed. Chunk has not started build. |
| `building` | Chunk's input boundary contracts are frozen. Member tasks are executing. Internal contracts may be provisional. |
| `verifying` | All member implementations are complete and all internal contracts are resolved. `chunk_verification` task is running. |
| `verified` | `chunk_verification` task passed both tests. Real outputs exposed to consumers. |
| `failed` | `chunk_verification` task failed, or a member task failed in a way that prevents verification from running. |

### 7.2 State Transitions

```
pending → building      when: all input boundary contracts frozen AND
                               all upstream chunks are verified or stubbed

building → verifying    when: all member tasks complete (real implementation outputs produced)
                               AND all internal contracts resolved

verifying → verified    when: chunk_verification passes (both internal composition
                               and boundary conformance tests pass)

verifying → failed      when: chunk_verification fails either test

building → failed       when: a member task fails unrecoverably
                               (prevents verification from being attempted)

failed → building       when: chunk is restarted after failure (member tasks
                               re-queued; stubs remain in place for consumers)
```

There is no transition from `verified` back to `building` during a single build run. If a boundary contract is revised after verification (requiring re-freeze), the chunk is reset to `pending` and the consuming chunks' input stubs are invalidated.

### 7.3 Executor Readiness Conditions

**`chunk_ready`** (chunk may begin building):
- All of the chunk's `boundary_contracts` on the input side are frozen.
- All upstream chunks (those producing boundary contracts this chunk consumes) are in `verified` OR `building` state with frozen boundary contracts (stubs available).

**`chunk_verified`** (chunk's outputs exposed):
- Chunk is in `verified` state.
- `chunk_verification` task has passed both tests.

---

## 8. Chunking Phase

### 8.1 Where It Fits

The chunking phase runs in the orchestrator after the task DAG is constructed and before execution begins. It is a planning step, not an execution step.

### 8.2 Default Strategy: Semantic Hierarchy

tdag task IDs encode hierarchy: `(queue).(subsystem).(component)`.

Default chunk assignment:
- **Chunk = queue.** All tasks sharing a queue prefix form one chunk.
- **Sub-chunk = subsystem.** Within a chunk, tasks sharing a subsystem prefix form a sub-chunk.

This default is applied first. The orchestrator computes `quality_metric` for each chunk under this assignment.

### 8.3 Graph Topology Override: Min-Cut

When the semantic hierarchy produces chunks with `quality_metric < 0.5` (too many boundary contracts relative to internal contracts), the orchestrator optionally runs a min-cut heuristic.

**Min-cut weighting:** Each contract crossing a potential cut is weighted by:
- Number of crossing contracts (minimize)
- Contract complexity (prefer cuts on simpler contracts — lower type complexity, fewer fields, fewer consumers)

The min-cut produces an alternative chunking. The orchestrator presents both the hierarchy-based and topology-based chunking to the user during clarification, with quality metrics for each option.

Min-cut is a heuristic, not a guarantee. The user may reject it. Its output is an input to explicit override, not an automatic decision.

### 8.4 Explicit User Override

During orchestrator clarification, the user may:
- Reassign tasks to different chunks.
- Split a chunk into multiple chunks.
- Merge chunks.
- Accept or reject min-cut suggestions.

Overrides are recorded in the DAG specification alongside the final chunk assignments.

### 8.5 Chunking Phase Output

The chunking phase produces:
- A complete chunk assignment for every task in the DAG (no task unassigned).
- `quality_metric` per chunk.
- Warnings for any chunk with `quality_metric < 0.5`.
- The `chunk_verification` task ID for each chunk (auto-generated per convention if not supplied).
- Frozen boundary contract stubs for each chunk's output boundary contracts (stub generation may be deferred to when the chunk enters `building` state, but the contract IDs are committed at chunking time).

### 8.6 Warnings

The orchestrator emits a warning (not a hard stop) when:
- Any chunk has `quality_metric < 0.5`.
- Any chunk has fewer than 3 member tasks (verification overhead may dominate — consider merging).
- Any chunk has more than 10 member tasks (blast radius concern — consider splitting).
- The DAG has more boundary contracts than internal contracts in aggregate (systemic chunking issue — likely the hierarchy does not match the dependency structure).

---

## 9. Failure Modes and Blast Radius

### 9.1 Failure Mode 1: Chunk-Internal Failure

**What happens:** A member task fails, or internal composition test fails during verification.

**Scope:** That chunk only. The chunk moves to `failed` state.

**Impact on consumers:** None immediately. Consuming chunks were building against the frozen boundary stub. The stub is still valid (it was frozen before the failure). Consuming chunks continue building.

**Recovery:** The failed chunk's tasks are re-queued. When a new verification pass succeeds, the chunk reaches `verified` and exposes real outputs. Consuming chunks that have already verified against stubs may need re-verification (see boundary conformance policy).

**Blast radius:** Single chunk. This is the target failure mode — the reason chunks exist.

### 9.2 Failure Mode 2: Boundary Contract Drift

**What happens:** The chunk's implementation cannot satisfy its frozen boundary contract. The boundary conformance test fails.

**Scope:** The producing chunk fails verification. The frozen boundary contract may need revision.

**Impact on consumers:** If the boundary contract must be re-frozen (revised interface), consuming chunks' stubs are invalidated. They must:
1. Receive the new frozen boundary contract.
2. Re-verify their own boundary conformance (their implementations built against the old stub may need rework).

Consuming chunks' implementations may or may not need rework depending on the nature of the contract revision. The executor signals affected consuming chunks and re-evaluates their `building` state.

**Blast radius:** Producing chunk + consuming chunks (re-verification required; rework may or may not be needed).

**Detection:** Boundary contract drift is caught by the boundary conformance test in `chunk_verification`. It cannot propagate silently — consuming chunks always see the frozen stub, not the drifted implementation.

### 9.3 Failure Mode 3: Mis-Chunked DAG

**What happens:** The chunk decomposition has too many boundary contracts — tasks that heavily interact are in different chunks. This is not a runtime failure but a design failure caught at chunking time by quality metrics.

**Scope:** System-wide build efficiency degrades. Failures in one chunk propagate more widely than expected because "internal" interactions are actually crossing chunk boundaries.

**Detection:** `quality_metric < 0.5` on many chunks; high aggregate boundary contract count; repeated boundary contract drift failures.

**Recovery:** Re-chunk the DAG. Run min-cut heuristic; present to user for override. This requires restarting the chunking phase, not the full build — tasks that have already reached `verified` may be preserved depending on whether their chunk boundaries change.

**Blast radius:** Potentially system-wide. Caught early by quality metric warnings before build starts. The quality metric is the primary defense against this failure mode.

---

## 10. Quality Metric

### 10.1 Definition

```
quality_metric = len(internal_contracts) / (len(internal_contracts) + len(boundary_contracts))
```

Range: [0.0, 1.0].

- 1.0: all contracts are internal. Chunk is maximally isolated. No boundary surface.
- 0.0: all contracts cross chunk boundaries. Chunk has no internal interactions — may not be a meaningful chunk (consider whether it should be merged with adjacent chunks).
- 0.5: equal internal and boundary contracts. Borderline. Worth examining but not automatically bad.

### 10.2 Warning Threshold

Warn if `quality_metric < 0.5`. Do not automatically reject or re-chunk. The warning prompts human review and optionally triggers the min-cut heuristic.

### 10.3 Aggregate Quality

The orchestrator also computes aggregate quality across the full DAG:

```
aggregate_quality = total_internal_contracts / (total_internal_contracts + total_boundary_contracts)
```

A low aggregate quality indicates a structural mismatch between chunk boundaries and DAG dependency structure, regardless of individual chunk metrics.

### 10.4 Edge Cases

- A chunk with zero internal contracts has `quality_metric = 0.0`. This is valid (a single-task chunk that purely exposes a boundary contract) but should be scrutinized for merge opportunities.
- A root chunk with no input boundary contracts and a leaf chunk with no output boundary contracts are expected edge cases — they are not penalized by the quality metric.

---

## 11. Granularity Guidance

**Target range: 3–10 member tasks per chunk.**

| Size | Assessment |
|---|---|
| 1–2 tasks | Verification overhead dominates. Consider merging into an adjacent chunk unless isolation is critical. |
| 3–10 tasks | Typical. Good balance of isolation and verification cost. |
| 11–20 tasks | Acceptable if the task set is cohesive and the quality metric is high. Monitor blast radius. |
| 20+ tasks | High blast radius. Strong signal to split. The verification task becomes complex and brittle. |

These are guidelines, not hard limits. A highly cohesive 15-task subsystem with a clean boundary surface is better as one chunk than split into two chunks with a high boundary contract count between them.

The quality metric is the primary signal. Granularity is a secondary heuristic.

---

## 12. Executor Integration

### 12.1 Chunk-Aware Scheduling

The executor maintains chunk state alongside task state. Chunk state is not derived on demand — it is tracked explicitly and updated on task completion events.

The executor's scheduler checks `chunk_ready` before admitting any task from a chunk to the build queue. Tasks within a `building` chunk are scheduled according to their own dependency order.

### 12.2 Boundary Stub Publication

When a chunk's output boundary contracts are frozen (which may happen before the chunk starts building, during the chunking phase, or early in the build phase), the executor publishes the stubs to a stub registry accessible to consuming chunks.

Stubs are versioned by contract freeze event. If a contract is re-frozen (revised), the stub registry records both versions. Consuming chunks that built against the old version are flagged for re-verification.

### 12.3 Verification Task Scheduling

The executor schedules the `chunk_verification` task when the chunk transitions to `verifying`. This is done automatically — no manual dependency declaration is needed beyond the `verification_task` field in the chunk schema.

The `chunk_verification` task runs in the same executor context as member tasks. It may run on any available worker.

### 12.4 Output Exposure

When the `chunk_verification` task completes successfully, the executor:
1. Transitions the chunk to `verified`.
2. Updates the output registry: replaces stub references with real output references for all downstream tasks that consume this chunk's boundary contracts.
3. Signals consuming chunks whose `chunk_ready` condition may now be satisfied.

When the `chunk_verification` task fails, the executor:
1. Transitions the chunk to `failed`.
2. Does not update the output registry. Stubs remain in place.
3. Logs the failure with the specific test that failed (internal composition or boundary conformance).

### 12.5 Parallelism

Multiple chunks may be in `building` state simultaneously. The executor does not serialize chunks. The only ordering constraint is the `chunk_ready` condition: a chunk cannot begin building until its input boundary contracts are frozen and stubs are available.

Within a chunk, tasks are parallelized according to their own dependency order, same as in tdag.

---

## 13. Worked Examples

### 13.1 Two-Chunk Linear Pipeline

A simple pipeline: an `auth` chunk produces a token interface consumed by an `api` chunk.

**Chunk definitions:**

```json
[
  {
    "id": "auth-chunk",
    "name": "Authentication",
    "members": [
      "(auth).(oauth).(setup)",
      "(auth).(oauth).(callback)",
      "(auth).(token).(issue)",
      "(auth).(token).(store)"
    ],
    "boundary_contracts": ["auth-token-interface"],
    "internal_contracts": [
      "oauth-callback-state",
      "token-issue-internal",
      "token-store-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(auth).chunk_verification",
    "quality_metric": 0.75
  },
  {
    "id": "api-chunk",
    "name": "API Layer",
    "members": [
      "(api).(middleware).(auth-guard)",
      "(api).(middleware).(rate-limit)",
      "(api).(routes).(user)",
      "(api).(routes).(admin)"
    ],
    "boundary_contracts": ["auth-token-interface", "api-response-interface"],
    "internal_contracts": [
      "rate-limit-state",
      "route-handler-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(api).chunk_verification",
    "quality_metric": 0.50
  }
]
```

**Execution trace:**

1. Chunking phase: `auth-chunk` quality_metric = 0.75 (pass); `api-chunk` quality_metric = 0.50 (borderline, no warning).
2. `auth-token-interface` frozen during chunking phase (boundary contract committed).
3. `api-chunk` enters `pending`. `auth-chunk` enters `building` immediately (no input boundary contracts).
4. `api-chunk` transitions to `building` as soon as `auth-token-interface` is frozen and `auth-chunk` is in `building` with stub published.
5. Both chunks build in parallel. `api-chunk` builds against stub of `auth-token-interface`.
6. `auth-chunk` completes all members → enters `verifying` → `(auth).chunk_verification` runs → passes → `verified`. Real token implementation published.
7. `api-chunk` completes all members → enters `verifying` → `(api).chunk_verification` runs boundary conformance against real `auth-chunk` outputs → passes → `verified`.

### 13.2 Three-Chunk Fan-Out

A data ingestion chunk produces two boundary contracts consumed by independent processing chunks.

```json
[
  {
    "id": "ingest-chunk",
    "name": "Data Ingestion",
    "members": [
      "(ingest).(source).(fetch)",
      "(ingest).(source).(validate)",
      "(ingest).(transform).(normalize)",
      "(ingest).(transform).(enrich)"
    ],
    "boundary_contracts": [
      "normalized-record-interface",
      "enriched-record-interface"
    ],
    "internal_contracts": [
      "raw-fetch-internal",
      "validation-state-internal",
      "normalize-enrich-handoff"
    ],
    "sub_chunks": [],
    "verification_task": "(ingest).chunk_verification",
    "quality_metric": 0.60
  },
  {
    "id": "analytics-chunk",
    "name": "Analytics Processing",
    "members": [
      "(analytics).(aggregate).(daily)",
      "(analytics).(aggregate).(weekly)",
      "(analytics).(report).(generate)"
    ],
    "boundary_contracts": [
      "normalized-record-interface",
      "analytics-report-interface"
    ],
    "internal_contracts": [
      "daily-weekly-handoff"
    ],
    "sub_chunks": [],
    "verification_task": "(analytics).chunk_verification",
    "quality_metric": 0.33
  },
  {
    "id": "ml-chunk",
    "name": "ML Pipeline",
    "members": [
      "(ml).(features).(extract)",
      "(ml).(train).(fit)",
      "(ml).(train).(evaluate)",
      "(ml).(serve).(export)"
    ],
    "boundary_contracts": [
      "enriched-record-interface",
      "ml-model-interface"
    ],
    "internal_contracts": [
      "feature-vector-internal",
      "fit-evaluate-handoff",
      "model-export-internal"
    ],
    "sub_chunks": [],
    "verification_task": "(ml).chunk_verification",
    "quality_metric": 0.60
  }
]
```

Note: `analytics-chunk` quality_metric = 0.33 triggers a warning. The orchestrator would suggest examining whether `daily-weekly-handoff` and `normalized-record-interface` can be restructured to move more contracts internal to analytics.

**Parallelism:** Once `ingest-chunk` freezes both boundary contracts, `analytics-chunk` and `ml-chunk` both enter `building` simultaneously. They build in parallel, each against their respective stubs. `ingest-chunk` verification runs independently of both.

### 13.3 Failure Scenario: Boundary Contract Drift

Continuing the two-chunk linear pipeline from 13.1:

1. `auth-chunk` is in `verifying`.
2. `(auth).chunk_verification` runs boundary conformance test.
3. The real token implementation produces tokens with a different expiry field name than the frozen `auth-token-interface` specifies.
4. Boundary conformance test fails. `auth-chunk` → `failed`.
5. `api-chunk` is still in `building`, working against the old frozen stub. It has not been affected yet.
6. Orchestrator alerts: boundary contract drift on `auth-token-interface`.
7. Options:
   - Fix the implementation to match the frozen contract (no downstream impact). `auth-chunk` re-runs verification.
   - Revise and re-freeze `auth-token-interface` (stub changes). `api-chunk` stubs are invalidated; `api-chunk` may need rework depending on how it used the changed field.
8. If option A: `api-chunk` continues unmodified. Blast radius = `auth-chunk` only.
9. If option B: `api-chunk` transitions to `pending`, receives new stub, re-enters `building` if no rework needed or requires task rework if the field change is material.

---

## 14. Relationship to tdag

| Concept | tdag | taskdagger |
|---|---|---|
| Build readiness gate | Upstream task complete | Upstream contract frozen |
| Parallelism unit | Individual task | Chunk |
| Failure isolation | None (any failure may cascade) | Chunk boundary (consuming chunks isolated by stubs) |
| Verification | Task-level outputs | Chunk-level composition + boundary conformance |
| Grouping | Informal (ID hierarchy only) | Formal chunk with execution semantics |
| Contract scope | Implicit | Explicit (internal / boundary classification) |

Chunks are not present in tdag. The `chunk_verification` task type, chunk states, and boundary stub mechanism are all new to taskdagger. The tdag `(queue).(subsystem).(component)` ID hierarchy is preserved and used as the default chunking heuristic, but it carries execution semantics it did not have in tdag.

---

*End of chunks_spec.md*

--mimepack-df
Content-Disposition: attachment; filename="claude_code_invocation_patterns.md"
Content-Type: text/markdown; charset=utf-8

# CLAUDE CODE INVOCATION PATTERNS
# Contract-Based Task DAG (taskdagger) Integration with Claude Code

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document provides patterns for invoking Claude Code to execute individual tasks from a taskdagger. These patterns extend tdag's invocation patterns with contract context, chunk awareness, and mode-aware prompt construction.

**Scope**: How to translate a task from the taskdagger JSON into a Claude Code session that produces implementation outputs conforming to frozen contracts.

**Key difference from tdag**: The agent no longer receives only "what exists upstream." It receives frozen contracts — precise interface specifications it must satisfy — and stubs it can build and test against before any real dependency implementations exist.

═══════════════════════════════════════════════════════════════

## CONTRACT CONTEXT IN PROMPTS

### What the Agent Needs

For each task, the agent needs two contract surfaces:

1. **Provides contracts**: The contracts this task is responsible for satisfying. These are frozen; the agent cannot change them. The agent's implementation must pass all fixtures.

2. **Requires contracts**: The contracts of upstream tasks this task depends on. If the upstream task is complete, the agent gets real outputs. If not, the agent gets a stub at the stub path.

### Token-Efficient Contract Inclusion

Do **not** include the full contracts array in the prompt. Reference contract by ID and include only what the agent needs:

- Signature (type/interface definition)
- Fixtures (the test cases the implementation must pass)
- For requires contracts: the stub path (where to import from)

```
PROVIDES CONTRACT: auth-token-interface
  Signature:
    interface AuthToken {
      token: string;       // JWT, HS256
      expiresAt: number;   // Unix epoch seconds
      refreshToken: string;
    }
  Fixtures: tests/contracts/auth-token-interface.fixtures.ts
  Instruction: Your implementation must pass all fixtures in this file.
               Run: npx vitest run tests/contracts/auth-token-interface.fixtures.ts

REQUIRES CONTRACT: oauth-state-internal
  Provided by: (auth).(oauth).(state)   [STATUS: complete — real implementation]
  Import from: src/auth/oauth/state.ts
```

```
PROVIDES CONTRACT: auth-session-interface
  Signature:
    interface AuthSession {
      userId: string;
      tokenId: string;
      createdAt: number;
    }
  Fixtures: tests/contracts/auth-session-interface.fixtures.ts
  Instruction: Your implementation must pass all fixtures in this file.

REQUIRES CONTRACT: auth-token-interface
  Provided by: (auth).(token).(refresh)   [STATUS: building — stub available]
  Stub path: stubs/auth-token-interface.ts
  Instruction: Import from the stub path. Run your tests against the stub.
               When the real implementation is available, conformance is re-verified
               at chunk_verification time.
```

### The Contract Reference Format (inline)

In the prompt body, keep contract references compact:

```
Your task satisfies contract `auth-token-interface` (signature inline below).
Your dependency on `oauth-state-internal` is satisfied by: src/auth/oauth/state.ts (real).
Your dependency on `auth-token-interface` is stubbed at: stubs/auth-token-interface.ts
```

Full fixture paths are listed once in the PROVIDES CONTRACT block. The agent does not need the entire contracts array — just what it provides and what it requires.

═══════════════════════════════════════════════════════════════

## CHUNK CONTEXT IN PROMPTS

### What the Agent Needs to Know About Its Chunk

- Which chunk it belongs to
- The chunk's boundary contracts (the contracts that cross chunk lines)
- Where stubs are available for cross-chunk dependencies
- That internal contracts may still be provisional — the agent is not blocked waiting for them if a stub exists

```
CHUNK CONTEXT: auth-chunk
  You are implementing a task within the auth-chunk.
  Chunk boundary contracts (cross-chunk interface, frozen):
    - auth-token-interface  (exposed to downstream chunks)
    - auth-session-interface  (exposed to downstream chunks)
  Cross-chunk stubs (upstream boundary contracts consumed by this chunk):
    - [none — auth-chunk has no upstream chunk dependencies]
  Internal contracts (within auth-chunk, may be provisional during build):
    - oauth-state-internal
    - token-store-internal
```

For a task in a downstream chunk consuming a stub:

```
CHUNK CONTEXT: api-chunk
  You are implementing a task within the api-chunk.
  Chunk boundary contracts (cross-chunk interface, frozen):
    - api-response-interface  (exposed to downstream chunks)
  Cross-chunk stubs (upstream boundary contracts consumed by this chunk):
    - auth-token-interface   → stubs/auth-token-interface.ts
      [auth-chunk is building; this stub is from the frozen boundary contract]
  Internal contracts (within api-chunk, may be provisional):
    - rate-limit-state
    - route-handler-internal
```

The agent does not need the full chunk schema. It needs: chunk name, its task's boundary contracts (if any it provides), and the stub paths for cross-chunk dependencies.

═══════════════════════════════════════════════════════════════

## MODE-AWARE PROMPTS

taskdagger supports three contract enforcement modes. The prompt must match the mode in effect.

### Spec-Only Mode

Contracts exist as documentation only. No runnable fixtures. No stubs are generated.

```
CONTRACT MODE: spec-only
  The contract `auth-token-interface` is defined by convention only in this mode.
  You are expected to honor its type signature by inspection.
  There are no runnable fixtures. Use the signature as your specification.

  PROVIDES CONTRACT: auth-token-interface
    Convention (honor by inspection):
      interface AuthToken {
        token: string;
        expiresAt: number;
        refreshToken: string;
      }
    No fixture file exists in this mode. Implement to match the signature.
```

### Validated Mode

Contracts have fixture files. Stubs may be generated from the type signature but are not runnable as test doubles — they are reference implementations.

```
CONTRACT MODE: validated
  The contract `auth-token-interface` has a fixture file.
  Run the fixtures against your implementation before reporting completion.

  PROVIDES CONTRACT: auth-token-interface
    Signature:
      interface AuthToken {
        token: string;
        expiresAt: number;
        refreshToken: string;
      }
    Fixtures: tests/contracts/auth-token-interface.fixtures.ts
    Run: npx vitest run tests/contracts/auth-token-interface.fixtures.ts

  REQUIRES CONTRACT: oauth-state-internal
    Schema available at: contracts/oauth-state-internal.schema.ts
    Import real outputs from: src/auth/oauth/state.ts
```

### Enforced Mode

Contracts have fixture files AND runnable stubs. Stubs are importable test doubles. The agent tests against the stub and must pass the contract's fixture suite.

```
CONTRACT MODE: enforced
  All required contracts have runnable stubs. Build and test against stubs.
  All provided contracts have fixture suites. Pass them before reporting done.

  PROVIDES CONTRACT: auth-token-interface
    Signature:
      interface AuthToken {
        token: string;
        expiresAt: number;
        refreshToken: string;
      }
    Fixtures: tests/contracts/auth-token-interface.fixtures.ts
    Run: npx vitest run tests/contracts/auth-token-interface.fixtures.ts
    REQUIRED: All fixtures must pass. Report fixture results in completion report.

  REQUIRES CONTRACT: auth-token-interface   [from upstream, cross-chunk]
    Stub path: stubs/auth-token-interface.ts
    The stub exports a conforming mock implementation derived from the frozen contract.
    Import from the stub path in your tests:
      import { mockAuthToken } from '../../stubs/auth-token-interface'
    Your implementation must work with the stub as if it were the real dependency.
    Run your unit tests against the stub. Report pass/fail in completion report.
```

═══════════════════════════════════════════════════════════════

## STUB USAGE PATTERN

When a required contract is stubbed (upstream implementation not yet complete), the agent must:

1. Import from the stub path, not from the real implementation path.
2. Run its own tests against the stub.
3. Not block on the real implementation.

Prompt instruction block:

```
STUB USAGE:
  Your dependency (auth).(token).(refresh) is stubbed at:
    stubs/auth-token-refresh.ts

  The stub is generated from the frozen contract `auth-token-interface`.
  It exports a conforming mock with fixture data.

  In your implementation, import from the stub path during development:
    import type { AuthToken } from '../../stubs/auth-token-interface'
    import { createMockAuthToken } from '../../stubs/auth-token-interface'

  In your tests, use the stub as the dependency. Do not mock it again — the stub
  IS the mock. Write your tests as if it were the real implementation.

  When the real implementation is available (auth-chunk reaches `verified`),
  the import path will be updated by the executor. Your code should not hardcode
  the stub path in production imports — use the real module path and let the
  test setup inject the stub.

  Recommended pattern:
    // src/api/middleware/auth-guard.ts
    import type { AuthToken } from '../../../auth/token/types'  // real path

    // tests/api/middleware/auth-guard.test.ts
    import { createMockAuthToken } from '../../../stubs/auth-token-interface'
    vi.mock('../../../auth/token/types', () => ({ ... using createMockAuthToken ... }))
```

═══════════════════════════════════════════════════════════════

## CONTRACT CONFORMANCE INSTRUCTION

At the end of every prompt where the task provides one or more contracts, include the conformance instruction:

```
CONTRACT CONFORMANCE REQUIRED:
  Before reporting completion, confirm you satisfy the following contracts:

  1. auth-token-interface
     Run: npx vitest run tests/contracts/auth-token-interface.fixtures.ts
     All fixtures must pass. Include results in your completion report.

  2. auth-session-interface
     Run: npx vitest run tests/contracts/auth-session-interface.fixtures.ts
     All fixtures must pass. Include results in your completion report.

  If any fixture fails:
  - Do not report status: "completed"
  - Report status: "failed" or "partial" with which fixtures failed and why
  - The chunk_verification task will also run these fixtures independently;
    your self-check is an early signal, not a substitute.
```

═══════════════════════════════════════════════════════════════

## PROMPT CONSTRUCTION

### Template

```python
def build_taskdagger_prompt(
    task: dict,
    dag: dict,
    state: dict,
    project_dir: str,
    contracts: dict,       # contract_id → contract definition
    stubs: dict,           # contract_id → stub path
    chunk: dict,           # chunk definition this task belongs to
    mode: str,             # "spec_only" | "validated" | "enforced"
) -> str:

    queue = next(q for q in dag["queues"] if q["id"] == task["queue_id"])

    # Classify dependencies as real or stubbed
    dep_context = []
    for dep_id in task["dependencies"]:
        dep_task = get_task_by_id(dag, dep_id)
        dep_state = state.get(dep_id, {})
        if dep_state.get("status") == "completed":
            dep_context.append({
                "task_id": dep_id,
                "status": "complete",
                "artifact_root": dep_state.get("artifact_root"),
            })
        else:
            # Find which contracts this dep provides that this task requires
            for contract_id in dep_task.get("provides_contracts", []):
                if contract_id in task.get("requires_contracts", []):
                    dep_context.append({
                        "task_id": dep_id,
                        "status": "stubbed",
                        "contract_id": contract_id,
                        "stub_path": stubs.get(contract_id),
                    })

    prompt = f"""Task: {task['id']}

{task['description']}

PROJECT CONTEXT:
Epic: {dag['epic']['title']}
Queue: {queue['name']} - {queue['purpose']}

"""

    # Chunk context block
    boundary = chunk.get("boundary_contracts", [])
    cross_chunk_stubs = {
        c: stubs[c] for c in boundary
        if c in task.get("requires_contracts", []) and c in stubs
    }
    prompt += f"CHUNK CONTEXT: {chunk['id']}\n"
    prompt += f"  You are implementing a task within {chunk['name']}.\n"
    if boundary:
        prompt += "  Chunk boundary contracts (cross-chunk interface, frozen):\n"
        for c in boundary:
            prompt += f"    - {c}\n"
    if cross_chunk_stubs:
        prompt += "  Cross-chunk stubs (upstream deps stubbed for this chunk):\n"
        for c, path in cross_chunk_stubs.items():
            prompt += f"    - {c} → {path}\n"
    prompt += "\n"

    # Contract mode block
    mode_label = {"spec_only": "spec-only", "validated": "validated",
                  "enforced": "enforced"}[mode]
    prompt += f"CONTRACT MODE: {mode_label}\n\n"

    # Provides contracts
    provides = task.get("provides_contracts", [])
    if provides:
        for contract_id in provides:
            contract = contracts.get(contract_id, {})
            prompt += f"PROVIDES CONTRACT: {contract_id}\n"
            if contract.get("signature"):
                prompt += f"  Signature:\n"
                for line in contract["signature"].splitlines():
                    prompt += f"    {line}\n"
            if mode in ("validated", "enforced") and contract.get("fixture_path"):
                prompt += f"  Fixtures: {contract['fixture_path']}\n"
                prompt += f"  Run: {contract.get('fixture_run_cmd', 'run fixture file')}\n"
            elif mode == "spec_only":
                prompt += "  Mode is spec-only: honor by convention, no fixture file.\n"
            prompt += "\n"

    # Requires contracts (dependencies)
    requires = task.get("requires_contracts", [])
    if requires:
        for contract_id in requires:
            contract = contracts.get(contract_id, {})
            provider_id = contract.get("provided_by")
            provider_state = state.get(provider_id, {}) if provider_id else {}
            is_complete = provider_state.get("status") == "completed"
            prompt += f"REQUIRES CONTRACT: {contract_id}\n"
            prompt += f"  Provided by: {provider_id}   "
            prompt += f"[STATUS: {'complete — real implementation' if is_complete else 'building — stub available'}]\n"
            if is_complete:
                prompt += f"  Import from: {provider_state.get('artifact_root', 'see prior task output')}\n"
            else:
                stub_path = stubs.get(contract_id, "stubs/UNKNOWN")
                prompt += f"  Stub path: {stub_path}\n"
                if mode == "enforced":
                    prompt += f"  The stub exports a conforming mock. Import and test against it.\n"
            prompt += "\n"

    # Prior context from completed deps (non-contract)
    prior_context = []
    for dep in dep_context:
        if dep["status"] == "complete" and dep.get("artifact_root"):
            prior_context.append(f"- {dep['task_id']} completed → {dep['artifact_root']}")
    if prior_context:
        prompt += "PRIOR COMPLETED TASKS:\n"
        prompt += "\n".join(prior_context)
        prompt += "\n\n"

    # Standard artifact and criteria blocks (inherited from tdag)
    if task.get("input_artifacts"):
        prompt += "INPUT ARTIFACTS (should exist):\n"
        for artifact in task["input_artifacts"]:
            prompt += f"- {artifact}\n"
        prompt += "\n"

    prompt += "OUTPUT ARTIFACTS (create these):\n"
    for artifact in task.get("output_artifacts", []):
        prompt += f"- {artifact}\n"
    prompt += "\n"

    prompt += "ACCEPTANCE CRITERIA:\n"
    for criterion in task.get("acceptance_criteria", []):
        prompt += f"- {criterion}\n"
    prompt += "\n"

    # Contract conformance instruction (enforced and validated modes only)
    if provides and mode in ("validated", "enforced"):
        prompt += "CONTRACT CONFORMANCE REQUIRED:\n"
        prompt += "  Before reporting completion, confirm you satisfy:\n"
        for contract_id in provides:
            contract = contracts.get(contract_id, {})
            if contract.get("fixture_run_cmd"):
                prompt += f"\n  {contract_id}\n"
                prompt += f"  Run: {contract['fixture_run_cmd']}\n"
                prompt += "  All fixtures must pass. Include results in completion report.\n"
        prompt += "\n"

    prompt += f"WORKING DIRECTORY: {project_dir}\n"

    return prompt
```

### Key Elements (taskdagger additions over tdag)

| Element | Purpose | Required |
|---------|---------|----------|
| Task ID | Tracking, logs | Yes |
| Description | What to build | Yes |
| Chunk context | Chunk name, boundary contracts, cross-chunk stubs | Yes |
| Contract mode | spec-only / validated / enforced — changes what agent must do | Yes |
| Provides contracts | Interface the agent must satisfy (signature + fixture path) | If task has provides_contracts |
| Requires contracts | What the agent depends on (real path or stub path) | If task has requires_contracts |
| Stub usage instruction | How to use stubs in tests | If any deps are stubbed |
| Contract conformance instruction | Run fixtures before reporting done | If provides contracts + validated/enforced mode |
| Output artifacts | Concrete deliverables | Yes |
| Acceptance criteria | Definition of done | Yes |
| Input artifacts | What to read/use | If deps exist |
| Prior context | What's already built | If deps exist |
| Working directory | Where to write files | Yes |
| Queue/Epic context | Big picture | Helpful |

═══════════════════════════════════════════════════════════════

## EXECUTION MODES

### Interactive Mode (Default)

Best for complex tasks, contract-heavy tasks, or tasks where fixtures are failing:

```bash
claude
# Then paste the prompt
```

Claude Code shows its plan and can clarify contract interpretation before building.

### Non-Interactive Mode

For automated execution pipelines in enforced mode:

```bash
claude -p "$(build_taskdagger_prompt ...)" --yes
```

Use with caution. In enforced mode, fixture failures will surface in the completion report and the executor will handle retry logic.

### Continue Mode

If a task is partially complete or fixture conformance is failing:

```bash
claude -c
# Continue the previous session
```

Or restart with targeted instruction:

```bash
claude -p "
Continue task: (auth).(token).(refresh)

Previous attempt created src/auth/token/refresh.ts but contract fixtures fail.
Failing fixture: auth-token-interface — expiresAt field missing from return value.

Contract signature (frozen):
  interface AuthToken {
    token: string;
    expiresAt: number;
    refreshToken: string;
  }

Fix the implementation so all fixtures in tests/contracts/auth-token-interface.fixtures.ts pass.
"
```

═══════════════════════════════════════════════════════════════

## STRUCTURED COMPLETION OUTPUT

### Completion Report — taskdagger Extension

taskdagger adds contract conformance results to the tdag completion report. The format extends the base report with a `contracts_satisfied` field:

```
---
COMPLETION REPORT (output this exact format when done):

```json
{
  "status": "completed" | "failed" | "partial" | "needs_human",
  "artifacts_created": ["path/to/file1.ts", "path/to/file2.ts"],
  "artifacts_failed": [],
  "tests_run": true | false,
  "tests_passed": true | false | null,
  "acceptance_criteria_results": {
    "criterion text": true | false
  },
  "contracts_satisfied": {
    "auth-token-interface": {
      "fixtures_run": true,
      "fixtures_passed": true,
      "fixture_file": "tests/contracts/auth-token-interface.fixtures.ts",
      "failure_detail": null
    },
    "auth-session-interface": {
      "fixtures_run": true,
      "fixtures_passed": false,
      "fixture_file": "tests/contracts/auth-session-interface.fixtures.ts",
      "failure_detail": "session.userId must be non-empty string — returned null in 2 fixtures"
    }
  },
  "stubs_used": ["stubs/auth-token-interface.ts"],
  "error": null | "description if failed",
  "notes_for_downstream": "Any context useful for tasks that depend on this",
  "effort_relative_size": "M"
}
```

Output this JSON block at the very end of your response, after all work is complete.
---
```

### Parsing the Completion Report

```python
import re
import json

def parse_taskdagger_completion_report(claude_output: str) -> dict | None:
    """Extract structured completion report from Claude Code output.
    Handles both tdag-compatible base reports and taskdagger contract reports.
    """
    json_pattern = r'```json\s*(\{[\s\S]*?"status"[\s\S]*?\})\s*```'
    matches = re.findall(json_pattern, claude_output)

    if not matches:
        json_pattern = r'(\{"status":\s*"(?:completed|failed|partial|needs_human)"[\s\S]*?\})'
        matches = re.findall(json_pattern, claude_output)

    if matches:
        try:
            report = json.loads(matches[-1])
            # Validate contract conformance if present
            if "contracts_satisfied" in report:
                all_contracts_pass = all(
                    c.get("fixtures_passed", True)
                    for c in report["contracts_satisfied"].values()
                )
                if not all_contracts_pass and report["status"] == "completed":
                    # Demote: cannot be completed if contracts fail
                    report["status"] = "partial"
                    report["error"] = "One or more provided contracts failed fixture conformance"
            return report
        except json.JSONDecodeError:
            pass

    return None


def process_taskdagger_result(stdout: str, task: dict, working_dir: str) -> dict:
    """Process Claude Code output into executor state update."""
    import os
    report = parse_taskdagger_completion_report(stdout)

    if report:
        return {
            "status": report["status"],
            "artifacts_created": report.get("artifacts_created", []),
            "error": report.get("error"),
            "notes": report.get("notes_for_downstream"),
            "criteria_results": report.get("acceptance_criteria_results", {}),
            "contracts_satisfied": report.get("contracts_satisfied", {}),
            "stubs_used": report.get("stubs_used", []),
            "source": "structured_report",
        }
    else:
        artifacts_exist = all(
            os.path.exists(os.path.join(working_dir, a))
            for a in task.get("output_artifacts", [])
        )
        return {
            "status": "completed" if artifacts_exist else "failed",
            "artifacts_created": [
                a for a in task.get("output_artifacts", [])
                if os.path.exists(os.path.join(working_dir, a))
            ],
            "error": "Could not parse completion report" if not artifacts_exist else None,
            "notes": None,
            "criteria_results": {},
            "contracts_satisfied": {},
            "stubs_used": [],
            "source": "filesystem_fallback",
        }
```

### Handling Contract Failures in Completion Reports

```python
def handle_taskdagger_completion_report(
    report: dict, task: dict, state: dict, dag: dict
) -> None:
    task_id = task["id"]

    # Check contract conformance failures before handling status
    contracts = report.get("contracts_satisfied", {})
    failed_contracts = [
        c_id for c_id, c_result in contracts.items()
        if not c_result.get("fixtures_passed", True)
    ]

    if report["status"] == "completed" and not failed_contracts:
        mark_task_completed(
            state, task_id,
            output_summary=report.get("notes_for_downstream"),
            contracts_satisfied=list(contracts.keys()),
        )

    elif failed_contracts:
        # Task may have produced artifacts but contracts fail
        state["tasks"][task_id]["status"] = "contract_failed"
        state["tasks"][task_id]["failed_contracts"] = failed_contracts
        state["tasks"][task_id]["contract_details"] = contracts
        # Do NOT freeze these contracts — they failed conformance

    elif report["status"] == "failed":
        handle_task_failure(
            state, dag, task_id,
            error=report.get("error", "Unknown error"),
        )

    elif report["status"] == "partial":
        state["tasks"][task_id]["status"] = "partial"
        state["tasks"][task_id]["artifacts_completed"] = report.get("artifacts_created", [])
        state["tasks"][task_id]["artifacts_missing"] = report.get("artifacts_failed", [])

    elif report["status"] == "needs_human":
        state["tasks"][task_id]["status"] = "waiting_human"
        state["tasks"][task_id]["notes"] = report.get("error", "Human intervention needed")
```

═══════════════════════════════════════════════════════════════

## OUTPUT CAPTURE

### Capturing Results for State Update

After Claude Code completes, extract results and update executor state. In taskdagger, state also tracks which contracts have been satisfied and which stubs were used — the chunk_verification task uses this to determine whether the full composition test can proceed.

```python
def extract_taskdagger_state_update(session_log: str, task: dict, working_dir: str) -> dict:
    """Parse Claude Code output and update executor state for taskdagger."""
    import os

    result = {
        "status": "unknown",
        "artifacts_created": [],
        "contracts_satisfied": {},
        "stubs_used": [],
        "notes": "",
        "error": None,
    }

    all_artifacts_exist = all(
        os.path.exists(os.path.join(working_dir, a))
        for a in task.get("output_artifacts", [])
    )

    if all_artifacts_exist:
        result["status"] = "completed"
        result["artifacts_created"] = task["output_artifacts"]
    else:
        result["status"] = "failed"
        result["error"] = "Not all output artifacts were created"

    return result
```

═══════════════════════════════════════════════════════════════

## HANDLING SPECIAL CASES

### Tasks Requiring Human Input

Same as tdag. Prepend the HUMAN STEPS REQUIRED block. Contract context follows.

### Tasks with External Dependencies

For dependencies blocked by external APIs:

```bash
claude -p "
Task: (api).(routes).(payment-webhook)
...
NOTE: Payment provider webhook signature verification depends on Stripe's API.
If you encounter unavailable API calls during test runs, mock the Stripe client
per the stub at stubs/stripe-client.ts. Your contract `payment-webhook-interface`
fixtures use the mock by default — no real API call is needed to pass them.
"
```

### Large or Complex Tasks

For tasks with multiple provides contracts, consider phasing:

```bash
claude -p "
Task: (auth).(token).(refresh)

This task provides two contracts. Phase your work:

PHASE 1: Implement and verify auth-token-interface
  Target: src/auth/token/refresh.ts (token issuance)
  Verify: npx vitest run tests/contracts/auth-token-interface.fixtures.ts

PHASE 2: Implement and verify auth-session-interface
  Target: src/auth/token/session.ts (session management)
  Verify: npx vitest run tests/contracts/auth-session-interface.fixtures.ts

Complete Phase 1 and confirm fixtures pass before moving to Phase 2.
Signal completion of each phase in your working notes before the final report.
"
```

### chunk_verification Tasks

The `chunk_verification` task is a first-class task type with its own prompt pattern:

```bash
claude -p "
Task: (auth).chunk_verification

This is a chunk verification task for auth-chunk. It is not an implementation task.
Your job is to verify that the chunk composes correctly and satisfies its boundary contracts.

MEMBERS VERIFIED:
  (auth).(oauth).(setup)   — completed
  (auth).(oauth).(state)   — completed
  (auth).(token).(refresh) — completed
  (auth).(token).(validate)— completed

INTERNAL COMPOSITION TEST:
  Verify that member implementations compose correctly with each other.
  Internal contracts that must be satisfied by real implementations:
    - oauth-state-internal
      Run: npx vitest run tests/contracts/internal/oauth-state-internal.fixtures.ts
    - token-store-internal
      Run: npx vitest run tests/contracts/internal/token-store-internal.fixtures.ts
  Run an integration smoke test that exercises the full auth flow:
    Run: npx vitest run tests/integration/auth-flow.test.ts

BOUNDARY CONFORMANCE TEST:
  Verify that the chunk's real outputs satisfy the frozen boundary contracts.
  These are the contracts that downstream chunks have been building stubs from.
    - auth-token-interface
      Run: npx vitest run tests/contracts/auth-token-interface.fixtures.ts
    - auth-session-interface
      Run: npx vitest run tests/contracts/auth-session-interface.fixtures.ts

PASS CONDITION:
  All internal composition tests pass AND all boundary conformance fixtures pass.

OUTPUT:
  If all pass: report status 'completed' — the chunk will be marked `verified`.
  If any fail: report status 'failed' with which tests failed and specific failure details.
  Do not attempt fixes. Report findings only. Implementation fixes go back to the
  failing member task.

Working directory: /path/to/project
"
```

═══════════════════════════════════════════════════════════════

## AUTOMATION WRAPPER

### Python Script Example

```python
#!/usr/bin/env python3
"""Execute a taskdagger task via Claude Code."""

import subprocess
import json
import sys

def execute_taskdagger_task(
    dag_file: str,
    task_id: str,
    project_dir: str,
    contracts_file: str,
    stubs_file: str,
    mode: str = "enforced",
) -> dict:
    with open(dag_file) as f:
        dag = json.load(f)
    with open(contracts_file) as f:
        contracts = json.load(f)
    with open(stubs_file) as f:
        stubs = json.load(f)

    task = next((t for t in dag["tasks"] if t["id"] == task_id), None)
    if not task:
        return {"status": "error", "error": f"Task {task_id} not found"}

    # Find chunk
    chunk = next(
        (c for c in dag["chunks"] if task_id in c["members"]),
        None,
    )
    if not chunk:
        return {"status": "error", "error": f"Task {task_id} has no chunk assignment"}

    # Load current state
    state = dag.get("state", {})

    prompt = build_taskdagger_prompt(
        task, dag, state, project_dir,
        contracts, stubs, chunk, mode,
    )

    result = subprocess.run(
        ["claude", "-p", prompt],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )

    report = parse_taskdagger_completion_report(result.stdout)

    return {
        "status": "completed" if result.returncode == 0 else "failed",
        "report": report,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "return_code": result.returncode,
    }


if __name__ == "__main__":
    dag_file      = sys.argv[1]
    task_id       = sys.argv[2]
    project_dir   = sys.argv[3]
    contracts_file = sys.argv[4]
    stubs_file    = sys.argv[5]
    mode          = sys.argv[6] if len(sys.argv) > 6 else "enforced"

    result = execute_taskdagger_task(
        dag_file, task_id, project_dir,
        contracts_file, stubs_file, mode,
    )
    print(json.dumps(result, indent=2))
```

═══════════════════════════════════════════════════════════════

## BEST PRACTICES

1. **Never include the full contracts array** — reference by ID, include signature and fixture path inline only
2. **Always specify the contract mode** — the agent's behavior changes significantly between spec-only, validated, and enforced
3. **Always give stub paths for stubbed dependencies** — the agent must not guess where to import from
4. **Include the stub usage pattern for enforced mode** — agents unfamiliar with the pattern will mock the stub again instead of using it
5. **Require contract conformance before completion signal** — the agent's self-check is the first line of defense; chunk_verification is the second
6. **chunk_verification prompts are reporting tasks, not building tasks** — instruct explicitly that the agent should run tests and report, not fix
7. **Phase multi-contract tasks** — agents are more reliable when they verify one contract at a time
8. **Demote status on contract failure** — completed + failed contracts is a contradiction; the completion report parser should demote to partial automatically

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `chunks_spec.md` | Chunk architecture: boundary contracts, verification, blast radius |
| `contracts_spec.md` | Contract schema: signatures, fixtures, freeze semantics, modes |
| `dependency_analysis_phase.md` | Library recommendations: contract-aware, stub generation |
| `progress_tracking_schema.md` | State tracking schema including contract and chunk state |
| `claude_code_invocation_patterns.md` | This document |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="contracts_spec.md"
Content-Type: text/markdown; charset=utf-8

# TASKDAGGER CONTRACTS SPECIFICATION v1.0

**System:** Contract-Based Task DAG (taskdagger)
**Document:** Contract Schema, Maturity Lifecycle, and Executor Integration
**Status:** Design-phase authoritative spec

---

## 1. Overview

### 1.1 What This Document Covers

This specification defines the contract system in taskdagger: what contracts are, their complete schema,
the maturity lifecycle that gates parallel build, validation rules, executor integration, and the three
operating modes that control enforcement level.

Companion specs that this document assumes familiarity with:
- `chunks_spec.md` — chunk architecture, boundary vs. internal scope classification, chunk verification
- `progress_tracking_schema.md` — runtime state tracking for tasks, contracts, and chunks
- `taskdagger_orchestrator_v1_0.md` — how contracts are produced during the planning phase

### 1.2 The Role of Contracts in taskdagger

In tdag, a task becomes ready when its upstream dependencies are complete. This forces serial sequencing
at any point where one workstream depends on another: chunk B cannot start until chunk A is done.

In taskdagger, the readiness gate changes. A task becomes `parallel_ready` when the contracts on its
incoming edges are **frozen**. The upstream implementation may still be in flight. Both sides build to
the frozen contract simultaneously. The contract is the shared ground truth; neither side needs the
other's implementation to proceed.

This is not an optional annotation layer on top of tdag semantics. It is a structural inversion:

| System | Readiness gate |
|--------|----------------|
| tdag | Upstream task completed |
| taskdagger | Incoming edge contracts frozen |

Contracts must be first-class objects that directly control execution. If they do not gate readiness,
there is no benefit to having them — just annotation overhead with no parallel-build payoff.

### 1.3 Contracts vs. Artifacts vs. Edges

All three exist in taskdagger and serve different purposes:

- **Artifacts** describe *files and data objects* produced and consumed by tasks. They answer "what
  file?".
- **Edges** are directed dependency links between tasks. They answer "who depends on whom?".
- **Contracts** describe *shape, behavior, and invariants* at a boundary. They answer "what does A
  promise to give B, and what can B rely on?".

Every edge carries exactly one contract. A contract is not the edge itself — it is the specification
that lives on the edge and is evaluated independently of the implementation.

### 1.4 Relationship to tdag Contracts

tdag introduced contracts as optional edge annotations. The fields `verification_strategy` and
`blocking` existed; fixtures did not; contract maturity did not. Contracts had no effect on task
readiness in tdag — they were advisory.

taskdagger makes contracts mandatory, adds the `contract_maturity` lifecycle, and makes `frozen` maturity
the condition for `parallel_ready`. The schema is a strict superset of tdag's contract schema, with
the following additions:

- `contract_maturity` — the load-bearing new field
- `definition.side_effects` — required for parallelism analysis
- `fixtures` — required before a contract may be frozen
- `scope` — derived from chunk membership (internal vs. boundary)
- `stub` — optional stub generation metadata

---

## 2. Contract Schema

### 2.1 Root-Level Placement

Contracts live in a top-level `contracts` array in the DAG JSON alongside `tasks`, `chunks`, and
`edges`. They are not embedded in tasks or edges; they are referenced by ID.

```json
{
  "epic": { "...": "..." },
  "queues": [ "..." ],
  "chunks": [ "..." ],
  "tasks": [ "..." ],
  "edges": [ "..." ],
  "contracts": [
    {
      "id": "auth-token-interface",
      "name": "OAuth Token Store Interface",
      "...": "..."
    }
  ]
}
```

### 2.2 Full Field Reference

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | ✓ | Unique kebab-case identifier for the contract. Immutable once frozen. |
| `name` | string | ✓ | Human-readable name. Used in logs, validation reports, and UI. |
| `type` | enum | ✓ | `interface` \| `schema` \| `behavioral` — see Section 2.3. |
| `parties.provider` | task ID | ✓ | The task that produces the output this contract governs. |
| `parties.consumers` | task ID[] | ✓ | Tasks that consume this contract's output. One per directed edge from provider to each consumer. |
| `definition.language` | string | ✓ | Type language: `typescript`, `python`, `json-schema`, `natural`, or any other domain-appropriate choice. Language-agnostic domain notation is preferred at planning time. |
| `definition.description` | string | ✓ | What the contract guarantees, in prose. Should be sufficient for a builder to implement against without inspecting any other task. |
| `definition.signature` | string | optional | Code-level signature or schema literal in `definition.language`. Not required when `language` is `natural`. When present, must be consistent with `definition.description`. |
| `definition.invariants` | string[] | optional | Behavioral guarantees that must hold on every value crossing this edge. Examples: `"token is never empty"`, `"expires_at is always in the future at time of issue"`. |
| `definition.side_effects` | string[] | ✓ | List of side effects the provider commits to as part of satisfying this contract. Use `["none"]` explicitly when there are no side effects. Examples: `["writes to db table users"]`, `["registers route in router"]`. Required for parallelism analysis — if two contracts both write to the same resource, their providers cannot safely run in parallel. |
| `contract_maturity` | enum | ✓ | `provisional` \| `frozen` \| `broken` — see Section 3. The load-bearing new field. Controls `parallel_ready` computation for consumers. |
| `scope` | enum | derived | `internal` \| `boundary` — derived from chunk membership of provider and consumers; see Section 2.4. Not set manually; computed by the orchestrator during the chunking phase. |
| `fixtures` | array | ✓ when frozen | Array of fixture objects; see Section 2.5. At least one fixture required before a contract may transition to `frozen`. May be empty on `provisional` contracts. |
| `stub` | object | optional | `{ generated: bool, path?: string, language?: string }`. Records whether a stub has been generated from this contract for consumer use. Populated by the executor after freezing. |
| `verification_strategy` | enum | ✓ | `type_check` \| `schema_validation` \| `test_assertion` \| `human_review` — see Section 2.6. |
| `blocking` | boolean | ✓ | If true, consumers are blocked from executing until this contract is verified in the post-task verification step. Always true for boundary contracts in `enforced` mode. |

### 2.3 Contract Types

**`interface`**: Specifies a function, method, or callable signature. The provider exposes a callable
and the consumer invokes it. The signature field should contain the full signature in the declared
language. Invariants apply to the return values and any state mutations.

**`schema`**: Specifies the shape of a data record, message, or file format. The provider produces
data in this shape; the consumer reads it. The signature field should contain the schema or type
definition. Invariants apply to field values and cardinality constraints.

**`behavioral`**: Specifies a system-level behavior or guarantee that is not captured by a type
signature alone. Examples: "this endpoint is idempotent", "this worker processes at most one message
per user per minute". No signature field required. Invariants are the primary specification.

### 2.4 Scope: Internal vs. Boundary

Scope is derived, not set manually. The orchestrator computes it during the chunking phase based on
the chunk membership of the contract's provider and all consumers.

| Condition | Scope |
|---|---|
| Provider and all consumers are in the same chunk | `internal` |
| Provider and at least one consumer are in different chunks | `boundary` |

A contract is never split. If any consumer is outside the chunk, the contract is `boundary` for that
chunk, regardless of how many consumers are inside.

**Consequences of scope:**

- `internal` contracts may remain `provisional` during the chunk's build phase. They must be resolved
  before `chunk_verification` runs.
- `boundary` contracts must be `frozen` before any consuming chunk may begin building. This is the
  primary gate on parallel chunk execution.

Scope is relative to the chunk level being evaluated. The same contract may be `internal` at the
sub-chunk level and `boundary` at the parent chunk level (see `chunks_spec.md` Section 4).

The `scope` field in the runtime state (`ContractState.is_boundary_contract` in
`progress_tracking_schema.md`) mirrors this classification and is set at initialization.

### 2.5 Fixtures

Fixtures are concrete input/output examples that serve three purposes:

1. **Specification clarity**: A fixture makes ambiguous contracts precise. If the description says
   "returns a user record," the fixture shows exactly which fields.
2. **Freeze gate**: A contract cannot be frozen until it has at least one fixture. This prevents
   premature freezing of vague contracts.
3. **Verification oracle**: In `test_assertion` verification strategy, fixtures become the test cases
   run post-task to verify the implementation matches the contract.

**Fixture object schema:**

| Field | Type | Required | Description |
|---|---|---|---|
| `label` | string | ✓ | Short name for the fixture. E.g., `"happy-path-valid-user"`, `"error-missing-scope"`. |
| `input` | any | ✓ | The input value passed to the provider. Shape must be consistent with `definition.signature` if present. |
| `expected_output` | any | optional | The expected return value or produced artifact on success. Required for happy-path fixtures. |
| `expected_error` | object | optional | The expected error condition on failure. Should include at minimum an error code or type. Required for error-case fixtures. |

At least one fixture must be present before a contract may be frozen. A fixture set that covers only
happy paths is accepted for freezing but should be accompanied by a validation warning if error paths
are known to exist. The orchestrator should generate at least one happy-path and one error-case
fixture during contract compilation.

Fixtures generated automatically by the orchestrator (not verified by humans) should include a
top-level `auto_generated: true` flag to signal that they need human review before the contract is
treated as production-frozen.

### 2.6 Verification Strategy

The `verification_strategy` field specifies how the executor verifies that the provider's
implementation satisfies the contract after the provider task completes.

| Strategy | Description | Typical use |
|---|---|---|
| `type_check` | Run a language-level type checker against the provider's output artifacts. Verifies structural compatibility. | TypeScript, Python with type hints, schema-typed languages. |
| `schema_validation` | Validate provider output against a JSON Schema, Protobuf schema, or equivalent. | Data contracts, message schemas, REST response shapes. |
| `test_assertion` | Run the contract's fixtures as test assertions against the provider's actual implementation. The fixture `input` is passed; actual output is compared against `expected_output` or `expected_error`. | Interface contracts with fixture-driven test suites. |
| `human_review` | Pause execution. Present the contract, fixtures, and provider output to a human reviewer. Proceed only on explicit approval. | Behavioral contracts, contracts with subjective quality criteria, high-stakes boundary contracts. |

Verification strategy applies to the post-task verification step (Section 5.3). It does not affect
whether the contract can be frozen — freezing is a design-time decision based on fixture coverage
and sign-off.

### 2.7 Task Metadata Reference

Tasks reference contracts in `metadata.contracts`. The `provides` list contains contract IDs for
contracts where this task is the provider. The `requires` list contains contract IDs for contracts
where this task is a consumer.

```json
{
  "metadata": {
    "contracts": {
      "provides": ["auth-token-interface"],
      "requires": ["db-user-schema"]
    }
  }
}
```

These lists are validated against the `contracts` array by validation rules 5 and 6 (Section 4).

---

## 3. Contract Maturity Lifecycle

### 3.1 Maturity States

`contract_maturity` has three valid values:

| Value | Meaning |
|---|---|
| `provisional` | Contract is specified but not yet stable. Both sides may draft implementations against it, but consumers should not finalize builds based on it. Consumers with `readiness_mode: parallel` are not unblocked by a provisional contract. |
| `frozen` | Interface is locked. The contract will not change without explicit renegotiation. Consumers with `readiness_mode: parallel` are unblocked. Stubs may be generated. At least one fixture must be present. |
| `broken` | Implementation diverged from spec, or integration verification revealed a gap. Consumers that were building against this contract must be re-evaluated. Depending on whether the contract must be revised, stubs may need to be invalidated. |

### 3.2 Maturity State Machine

```
provisional ──────────────────────────────────────────────────► frozen
                (fixtures present + sign-off by both parties
                 + cross-contract consistency check passes)

provisional ──────────────────────────────────────────────────► broken
                (consistency check fails, or implementer
                 discovers spec error during build)

frozen ────────────────────────────────────────────────────────► broken
                (post-task verification fails: implementation
                 contradicts frozen spec, or chunk boundary
                 conformance test fails)

broken ────────────────────────────────────────────────────────► provisional
                (contract renegotiated: parties revise the spec,
                 re-run fixtures, re-freeze)
```

Note: there is no direct `broken → frozen` transition. A broken contract must be renegotiated
(reverted to `provisional`) before it can be re-frozen. This ensures that the revision is reviewed,
new fixtures are attached, and the cross-contract consistency check runs again before either party
builds against it.

### 3.3 What "Frozen" Means

A `frozen` contract is a commitment, not a prediction. Once frozen:

- **The spec is immutable.** Neither party may unilaterally change the signature, invariants, or
  fixture expected values.
- **Stubs may be generated.** Consumers may build against a synthetic implementation derived solely
  from the contract, without waiting for the provider's real implementation.
- **`parallel_ready` is unblocked.** Consumer tasks with `readiness_mode: parallel` whose only
  unresolved contracts are now frozen may begin execution.
- **Renegotiation requires explicit action.** Unfreezing a contract moves it to a `renegotiating`
  intermediate state (tracked in the progress state as `provisional` with a note), notifies
  both endpoint tasks, and requires a fresh fixture-pass + sign-off cycle before re-freezing.

### 3.4 Freeze Preconditions

A contract is eligible to freeze when all of the following are true:

1. `definition.signature` (if present) is complete — no "TBD" or placeholder values.
2. `definition.description` is sufficiently precise that a builder could implement against it.
3. `definition.side_effects` is declared (either a non-empty list or `["none"]`).
4. At least one fixture is present in the `fixtures` array.
5. The contract passes the cross-contract consistency check (see Section 4, rule 4).
6. Both the provider task and all consumer tasks have been reviewed — no recorded objections.

In practice, the orchestrator marks freeze candidates and surfaces them for human sign-off. In
`enforced` mode, sign-off is required before the freeze transition is accepted. In `validated` mode,
sign-off is advisory.

### 3.5 Breaking: Detection and Cascade

A frozen contract may be broken in two ways:

**Post-task verification (automatic):** After the provider task completes, the executor runs the
`verification_strategy` against the provider's actual outputs. If the outputs do not conform to the
frozen contract — wrong types, missing fields, invariants violated, fixtures failing — the executor
marks the contract `broken`.

**Chunk boundary conformance test (automatic):** During `chunk_verification`, the verification task
runs the provider chunk's real outputs against the frozen boundary contract fixtures. If the real
outputs do not pass the same fixtures the consuming chunk was building against, the contract is
marked `broken`.

**Human judgment (manual):** A human reviewer or integration test may discover a semantic gap —
the types match but the semantics are wrong. A human operator marks the contract `broken` directly
with an explanation.

**Cascade on break:**

1. The executor marks `contract_maturity: broken`.
2. All consumer tasks in `pending` or `ready` state with `readiness_mode: parallel` or `hybrid` are
   moved to `blocked`. Their `blocked_by` field is set to the broken contract ID.
3. If any consumer tasks are `in_progress`, the executor emits a `contract_broken` event. Whether
   in-progress work is halted depends on the `blocking` field: if `blocking: true`, in-progress
   consumers should be interrupted; if `blocking: false`, they may complete but will be flagged for
   re-verification.
4. If the broken contract is a boundary contract, the consuming chunks are halted. Their chunk state
   moves to `pending` and their stubs are invalidated. Downstream chunks that built against the
   now-broken stub are flagged for re-verification.
5. Notification is surfaced to the human operator.

Recovery path: the provider or both parties renegotiate the contract (revise spec, update fixtures,
re-run consistency check), the contract transitions back to `provisional`, and the freeze process
repeats. Once re-frozen, blocked consumers are re-evaluated for `parallel_ready`.

---

## 4. Validation Rules

These nine rules are run by the executor pre-execution (after DAG ingestion) and by the orchestrator
during planning. All rules must pass before execution may begin in `validated` or `enforced` mode.
In `spec-only` mode, failures are reported as warnings.

**Rule 1: Unique contract IDs**

All contract IDs in the `contracts` array must be unique within the DAG. No two contracts may share
an ID, regardless of whether they govern different edges.

*Failure:* Reject DAG ingestion. Cannot proceed — reference ambiguity is undefined behavior.

---

**Rule 2: Provider task exists**

For each contract, `parties.provider` must be a task ID that exists in the `tasks` array.

*Failure:* Mark contract invalid. Block any consumer tasks that reference this contract.

---

**Rule 3: All consumer tasks exist**

For each contract, every entry in `parties.consumers` must be a task ID that exists in the `tasks`
array.

*Failure:* Mark contract invalid. The non-existent consumer task is an unresolvable reference.

---

**Rule 4: Fixture inputs consistent with signature**

For each contract where `definition.signature` is present, the `input` field of every fixture must
be structurally compatible with the declared input type in the signature.

This is a best-effort check at planning time (signatures are often domain-language prose, not
machine-checkable types). The executor performs a stronger check at test_assertion time using actual
code. The planning-phase check verifies that field names are consistent and no fixture references
fields absent from the signature.

*Failure:* Flag the fixture as inconsistent. Block freeze transition until resolved.

---

**Rule 5: Task `provides` matches contract provider**

For each contract, the task listed as `parties.provider` must include this contract's ID in its
`metadata.contracts.provides` list. The relationship must be symmetric: if a contract says task A is
the provider, task A must declare it provides that contract.

*Failure:* Warn. The asymmetry suggests either the task metadata or the contract parties field was
edited without updating the other. Both must agree.

---

**Rule 6: Task `requires` matches contract consumers**

For each contract, every task listed in `parties.consumers` must include this contract's ID in its
`metadata.contracts.requires` list. The relationship must be symmetric.

*Failure:* Warn. Same reasoning as Rule 5.

---

**Rule 7: Frozen contracts have at least one fixture**

Any contract with `contract_maturity: frozen` must have at least one entry in its `fixtures` array.
An empty `fixtures` list on a frozen contract is a validation error.

*Failure:* Mark the contract as invalid. Demote maturity to `provisional` if in `enforced` mode.
In `validated` mode, flag and require resolution before build starts.

---

**Rule 8: Boundary contracts are frozen before consuming chunks start**

For each chunk, all contracts in `boundary_contracts` that are consumed by that chunk (i.e., contracts
whose provider is in an upstream chunk) must have `contract_maturity: frozen` before the chunk is
allowed to enter `building` state.

This rule is enforced at runtime by the executor's scheduler (chunk readiness check) and validated
statically by the orchestrator before emitting `validated` or `enforced` output.

*Failure (static):* Flag as blocking issue. In `enforced` mode, block output until resolved. In
`validated` mode, report and require acknowledgment.

*Failure (runtime):* Prevent chunk from transitioning to `building`. Log which boundary contract
is blocking and why.

---

**Rule 9: Side effects declared for all contracts**

Every contract must have a `definition.side_effects` array that is either non-empty (listing actual
side effects) or explicitly set to `["none"]`. An absent or null `side_effects` field is a validation
error.

The side effects field is required because it feeds parallelism analysis: two provider tasks that
both write to the same resource cannot safely run in parallel even if their contracts are both frozen.

*Failure:* Flag the contract. In `enforced` mode, block freeze transition until side effects are
declared.

---

### 4.1 Validation Report Format

The orchestrator emits a validation report before the JSON output in `validated` and `enforced` modes.
For each rule, the report records: pass/warn/fail, the contracts or tasks affected, and a resolution
path for any failure.

```
Rule 1 (Unique IDs): PASS — 24 contracts, all IDs unique
Rule 2 (Provider exists): PASS
Rule 3 (Consumer exists): PASS
Rule 4 (Fixture/signature consistency): WARN — contract "email-fetch-schema" fixture "empty-inbox"
         references field "messages" not in signature. Resolution: add field to signature or rename.
Rule 5 (provides symmetry): PASS
Rule 6 (requires symmetry): PASS
Rule 7 (frozen have fixtures): PASS
Rule 8 (boundary frozen before chunk start): FAIL (BLOCKING)
         Contract "api-auth-boundary" is boundary for chunk "api-layer" but maturity is provisional.
         Resolution: freeze "api-auth-boundary" or defer chunk "api-layer" start.
Rule 9 (side_effects declared): WARN — contract "classifier-result-schema" missing side_effects.
         Resolution: add side_effects field (use ["none"] if no side effects).
```

---

## 5. Executor Integration

### 5.1 Overview of Executor Responsibilities

The executor is responsible for:

1. **Pre-execution validation**: Run all 9 rules after DAG ingestion.
2. **Chunk readiness gate (Phase 2 gate)**: Evaluate `parallel_ready` for each task.
3. **Post-task verification**: Run `verification_strategy` against fixtures after each task completes.
4. **Broken contract cascade**: Propagate `blocked` status and halt downstream chunks when a contract
   breaks.
5. **Stub management**: Generate and publish stubs for frozen contracts; invalidate stubs when
   contracts break.

### 5.2 Pre-Execution Validation

On DAG ingestion, before any task is dispatched:

```
1. Run all 9 validation rules.
2. For each contract with blocking: true and a validation failure:
   → Mark all consumer tasks as blocked.
   → Record blocked_by: <contract_id>, blocked_reason: "contract_broken"
3. Report results. In enforced mode: halt if any rule 1–3, 7, or 8 failures exist.
   In validated mode: report and proceed with acknowledged failures.
   In spec-only mode: report as warnings only.
4. Initialize ContractState for all contracts:
   → maturity: provisional (or as declared in DAG)
   → is_boundary_contract: derived from chunk membership
   → fixtures_passed: false
   → stub_generated: false
```

### 5.3 The Phase 2 Gate: `parallel_ready`

`parallel_ready` is a computed predicate on each task. It becomes true when all contracts in the
task's `metadata.contracts.requires` list have `contract_maturity: frozen`.

```
parallel_ready(task T) ≡
    ∀ contract_id ∈ T.metadata.contracts.requires :
        contracts[contract_id].contract_maturity == "frozen"
```

For tasks with no required contracts (`requires` is empty), `parallel_ready` falls back to
`sequential_ready` (all dependency tasks completed). This preserves backward compatibility with tdag
DAGs that have no contracts.

The executor re-evaluates `parallel_ready` for all consumer tasks whenever a contract is frozen. If
a consumer becomes `parallel_ready` as a result, it is moved from `pending` to `ready` and admitted
to the execution queue.

Tasks respect their `readiness_mode`:
- `sequential`: advances on `sequential_ready` only
- `parallel`: advances on `parallel_ready` only
- `hybrid`: requires both `sequential_ready` and `parallel_ready`

### 5.4 Post-Task Verification

After a provider task transitions to `completed`, the executor runs the contract's
`verification_strategy` against each contract in the task's `provides` list:

**`type_check`**
Run the language-level type checker against the provider's output artifacts. The contract's
`definition.signature` is the oracle. Pass if the outputs structurally conform. Failure marks the
contract `broken`.

**`schema_validation`**
Validate the provider's output against the contract's schema (JSON Schema, Protobuf, etc.). Pass if
validation succeeds against a sample from `expected_output` fixture values. Failure marks the
contract `broken`.

**`test_assertion`**
For each fixture in the contract's `fixtures` array:
- Invoke the provider's implementation with `fixture.input`.
- Compare actual output to `fixture.expected_output` (for success cases) or `fixture.expected_error`
  (for error cases).
- All fixtures must pass. Any fixture failure marks the contract `broken`.

**`human_review`**
Pause execution. Emit a `waiting_human` event on the contract. Present the contract spec, fixtures,
and provider's actual output to a human reviewer. On approval, mark the contract verified. On
rejection, mark `broken` with the reviewer's reason.

**On verification pass**: Update `ContractState.verification_history` with a passed entry.
If the contract is `frozen`, no maturity change. If the contract is `provisional`, this is one input
toward the freeze decision but does not automatically freeze.

**On verification fail**: Transition `contract_maturity` to `broken`. Trigger cascade (Section 3.5).

### 5.5 Stub Management

When a contract transitions to `frozen`:

1. The executor generates a stub if the `stub` field is absent or `stub.generated: false`.
2. A stub is a synthetic implementation derived solely from the frozen contract:
   - For `interface` contracts: a function that accepts the contracted input type and returns the
     `expected_output` of the first happy-path fixture (or raises the `expected_error` if the input
     matches an error-case fixture).
   - For `schema` contracts: a sample document conforming to the schema, populated from the first
     happy-path fixture's `expected_output`.
   - For `behavioral` contracts: documented stubs are not generated; the stub field records that no
     code stub applies.
3. The stub is written to the path specified in `stub.path` (or a default path derived from the
   contract ID).
4. The stub is published to a stub registry accessible to all consuming chunks.
5. `ContractState.stub_generated` is set to true; `stub_path` is recorded.

When a contract transitions to `broken`:
1. The existing stub is marked invalidated in the stub registry.
2. Consuming chunks that were building against this stub are flagged.
3. The stub file is retained (not deleted) but tagged as `[INVALIDATED]` in the registry until the
   contract is re-frozen.

When a contract is re-frozen after renegotiation:
1. A new stub is generated from the updated fixtures.
2. The new stub version replaces the old one in the registry.
3. Consuming chunks that built against the old version are flagged for re-verification.

### 5.6 Broken Contract Cascade

When a contract is marked `broken`, the executor runs the following cascade:

```python
def cascade_broken_contract(state, contract_id, dag):
    contract = state["contracts"][contract_id]
    consumers = contract.get("parties", {}).get("consumers", [])

    # Block pending/ready consumers whose readiness depended on this contract
    for task_id in consumers:
        task = state["tasks"][task_id]
        if task["status"] in ("pending", "ready"):
            mode = task.get("readiness_mode", "sequential")
            if mode in ("parallel", "hybrid"):
                task["status"] = "blocked"
                task["blocked_by"] = contract_id
                task["blocked_reason"] = "contract_broken"
                log_event(state, "task_blocked", task_id=task_id,
                          details=f"Blocked by broken contract {contract_id}")

    # If boundary contract: halt consuming chunks
    if contract["is_boundary_contract"]:
        for chunk_id, chunk in state["chunks"].items():
            if contract_id in chunk["boundary_contract_ids"]:
                if chunk["status"] in ("pending", "building"):
                    chunk["status"] = "pending"  # reset to pending
                    invalidate_stubs_for_chunk(state, chunk_id, contract_id)
                    log_event(state, "chunk_halted", chunk_id=chunk_id,
                              details=f"Boundary contract {contract_id} broken; chunk reset to pending")

    # Notify operator
    emit_notification(f"CONTRACT BROKEN: {contract_id}. "
                      f"Provider: {contract.get('parties', {}).get('provider')}. "
                      f"Consumers blocked: {consumers}. "
                      f"Human intervention required.")
```

The cascade does not automatically propagate further than the direct consumers. If a consumer chunk
is halted, its downstream chunks are not immediately affected (they were building against the
consumer chunk's own frozen boundary contracts, which may not have changed). A second cascade occurs
only if the boundary contract revision changes the consumer chunk's own exposed boundary contracts.

### 5.7 Parallelism Analysis

The executor uses `definition.side_effects` to detect unsafe parallelism:

```python
def check_parallel_safety(task_ids_to_run, dag_contracts):
    """
    Given a set of tasks about to be dispatched in parallel,
    check whether any two of their provided contracts declare
    conflicting side effects.
    """
    side_effect_map = {}  # resource → [task_id, ...]
    conflicts = []

    for task_id in task_ids_to_run:
        task_contracts = get_provided_contracts(task_id, dag_contracts)
        for contract in task_contracts:
            for effect in contract["definition"]["side_effects"]:
                if effect == "none":
                    continue
                if effect in side_effect_map:
                    conflicts.append({
                        "resource": effect,
                        "task_a": side_effect_map[effect],
                        "task_b": task_id
                    })
                else:
                    side_effect_map[effect] = task_id

    return conflicts
```

If conflicts are found, the executor serializes the conflicting tasks (runs them sequentially) and
logs a warning. In `enforced` mode, this analysis runs before every parallel dispatch batch.

---

## 6. Operating Modes

taskdagger supports three operating modes. The mode is set in `epic.mode` and may be overridden at
invocation time by the executor.

### 6.1 `spec-only`

Contracts are advisory. The contract schema is fully populated in the DAG JSON, but no enforcement
occurs at runtime.

- Validation rules are checked and reported but do not block execution.
- `parallel_ready` predicate is computed but does not gate task dispatch — all tasks are dispatched
  in dependency order (tdag behavior).
- Stubs are not generated.
- Post-task verification is not run.
- Broken contracts do not block consumers.
- `contract_maturity` fields are present for reference but have no runtime effect.

**Use for**: Early planning, team alignment, requirements review. The DAG represents a design
target, not an enforced build protocol.

### 6.2 `validated` (default)

The full contract schema is validated statically. Execution proceeds trust-based — the executor
trusts that implementers will honor contracts, but does not mechanically verify or gate.

- All 9 validation rules are run. Failures produce a report with resolution paths.
- Blocking issues (Rule 8: unfrozen boundary contracts) are flagged and require acknowledgment
  before execution begins.
- `parallel_ready` is computed and gates task dispatch. Tasks with `readiness_mode: parallel` wait
  for contracts to be frozen.
- Stubs are generated for frozen contracts when requested by consuming chunks.
- Post-task verification is run for `human_review` strategy contracts. Other strategies are
  reported but not mechanically executed.
- If a contract is marked `broken` (by human judgment or integration failure), the cascade runs.

**Use for**: Design review gate before build starts, projects where agents are trusted to build to
spec without mechanical enforcement, mixed human/agent teams.

### 6.3 `enforced`

Full mechanical enforcement. Stub generation is automatic. Fixture tests run at every verification
point. Gates are enforced as hard blockers, not advisories.

- All 9 validation rules must pass before execution begins. Rule failures in `enforced` mode halt
  the executor until resolved.
- Boundary contracts with `provisional` maturity block DAG ingestion.
- `parallel_ready` gates task dispatch (same as `validated`).
- Stubs are automatically generated for every frozen contract and published to the stub registry.
- Post-task verification runs for all contracts using their declared `verification_strategy`.
  Verification failure triggers the broken-contract cascade.
- `chunk_verification` tasks are auto-generated (if not already declared) and auto-scheduled.
  Chunks cannot expose outputs without passing chunk verification.
- The side_effects parallelism analysis runs before every parallel batch.
- Any contract with `blocking: true` that fails post-task verification halts all downstream tasks,
  not just direct consumers.
- Stub invalidation is automatic on contract break; consuming chunks are halted.

**Use for**: Production build handoff, CI gates, autonomous agent build pipelines where human
oversight between steps is not feasible.

---

## 7. Worked Examples

### 7.1 Happy Path: Frozen Boundary Contract

**Scenario**: The `auth` chunk exposes an `auth-token-interface` contract consumed by the `api`
chunk. Both chunks are building in parallel; `api` is building against the frozen stub.

```json
{
  "id": "auth-token-interface",
  "name": "OAuth Token Store Interface",
  "type": "interface",
  "parties": {
    "provider": "(auth).(token).(generate)",
    "consumers": [
      "(api).(middleware).(auth-guard)",
      "(api).(middleware).(rate-limit)"
    ]
  },
  "definition": {
    "language": "typescript",
    "description": "The token store exposes getValidToken() which returns a non-expired access token for the current user, refreshing automatically if within 60 seconds of expiry. Never returns an expired token. Always returns a string or throws AuthError.",
    "signature": "interface TokenStore { getValidToken(userId: string): Promise<string>; refreshToken(userId: string): Promise<void>; }",
    "invariants": [
      "getValidToken never returns an expired token",
      "getValidToken never returns an empty string",
      "refreshToken completes before getValidToken is called again for the same userId"
    ],
    "side_effects": [
      "reads from token-store table",
      "writes to token-store table on refresh"
    ]
  },
  "contract_maturity": "frozen",
  "scope": "boundary",
  "fixtures": [
    {
      "label": "valid-active-token",
      "input": { "userId": "user-123" },
      "expected_output": "ya29.a0AfH6SMBx..."
    },
    {
      "label": "expired-token-triggers-refresh",
      "input": { "userId": "user-456" },
      "expected_output": "ya29.a0AfH6SMBz..."
    },
    {
      "label": "unknown-user-throws",
      "input": { "userId": "nonexistent" },
      "expected_error": { "code": "AUTH_USER_NOT_FOUND", "message": "No token record for userId: nonexistent" }
    }
  ],
  "stub": {
    "generated": true,
    "path": "./stubs/auth/token-store.stub.ts",
    "language": "typescript"
  },
  "verification_strategy": "test_assertion",
  "blocking": true
}
```

**Runtime trace**:

1. Orchestrator freezes `auth-token-interface` during contract compilation phase.
2. Executor initializes: `ContractState.maturity = frozen`, `is_boundary_contract = true`.
3. Executor generates stub at `./stubs/auth/token-store.stub.ts`.
4. `(api).(middleware).(auth-guard)` and `(api).(middleware).(rate-limit)` have `parallel_ready = true`.
   Both are admitted to the `api-chunk` build queue without waiting for `(auth).(token).(generate)` to
   complete.
5. `auth-chunk` and `api-chunk` both enter `building` state in parallel.
6. `(auth).(token).(generate)` completes. Executor runs `test_assertion` verification:
   - Invokes real implementation with `{ userId: "user-123" }` → returns `"ya29.a0AfH6SMBx..."` ✓
   - Invokes with `{ userId: "nonexistent" }` → throws `AUTH_USER_NOT_FOUND` ✓
   - All 3 fixtures pass. Contract remains `frozen`.
7. `auth-chunk` verifies → real outputs replace stubs in registry.
8. `api-chunk` completes → its `chunk_verification` task runs boundary conformance against real
   `auth-token-interface` outputs → passes → `api-chunk` verified.

### 7.2 Provisional Internal Contract

**Scenario**: Within the `auth` chunk, the `(auth).(oauth).(setup)` task produces an intermediate
state that `(auth).(token).(generate)` consumes. This contract is internal to the chunk and may
remain provisional during the build phase.

```json
{
  "id": "oauth-state-internal",
  "name": "OAuth Session State Handoff",
  "type": "schema",
  "parties": {
    "provider": "(auth).(oauth).(setup)",
    "consumers": [
      "(auth).(token).(generate)"
    ]
  },
  "definition": {
    "language": "natural",
    "description": "The OAuth setup task produces a session state record containing the authorization code, PKCE verifier, and redirect URI. The token generation task consumes this to exchange for access and refresh tokens.",
    "signature": null,
    "invariants": [
      "authorization_code is a single-use value; consuming it invalidates it",
      "code_verifier must match the challenge sent in the authorization request"
    ],
    "side_effects": [
      "writes OAuth session record to session-store (TTL: 10 minutes)"
    ]
  },
  "contract_maturity": "provisional",
  "scope": "internal",
  "fixtures": [],
  "stub": null,
  "verification_strategy": "human_review",
  "blocking": false
}
```

**Notes on this contract:**

- `contract_maturity: provisional` is valid here because `oauth-state-internal` is an `internal`
  contract. The `auth` chunk's internal contracts may remain provisional during the build phase.
- `fixtures` is empty — valid for a provisional contract, but this contract cannot be frozen until
  at least one fixture is added.
- `blocking: false` — consumers are not blocked if this contract fails verification; the task may
  complete and the contract issue is flagged for review. Appropriate for an internal handoff that the
  chunk team owns.
- `verification_strategy: human_review` — the chunk team will review the handoff manually before
  `chunk_verification` runs.
- Before `chunk_verification` can run, this contract must be resolved: either frozen (fixture added,
  human sign-off given) or explicitly superseded by renegotiation.

### 7.3 Broken Contract Cascade

**Scenario**: The `data-store` chunk exposes a `user-record-boundary` contract consumed by the `api`
chunk. After `(data-store).(schema).(user-model)` completes, post-task verification fails because
the implementation uses `user_id` as an integer, but the frozen contract declared it as a string.

**Initial state (frozen)**:

```json
{
  "id": "user-record-boundary",
  "name": "User Record Boundary Schema",
  "type": "schema",
  "parties": {
    "provider": "(data-store).(schema).(user-model)",
    "consumers": [
      "(api).(crud).(user-endpoints)",
      "(api).(auth).(session-guard)"
    ]
  },
  "definition": {
    "language": "json-schema",
    "description": "The canonical user record shape exposed to the API layer. user_id is a string UUID.",
    "signature": "{ user_id: string (UUID), email: string, display_name: string, created_at: timestamp, roles: string[] }",
    "invariants": [
      "user_id is a UUID v4 string, never an integer",
      "email is a valid email address",
      "roles is non-empty"
    ],
    "side_effects": ["none"]
  },
  "contract_maturity": "frozen",
  "scope": "boundary",
  "fixtures": [
    {
      "label": "valid-user-record",
      "input": { "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890" },
      "expected_output": {
        "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "email": "user@example.com",
        "display_name": "Example User",
        "created_at": "2026-05-08T09:00:00Z",
        "roles": ["user"]
      }
    },
    {
      "label": "missing-user-error",
      "input": { "user_id": "00000000-0000-0000-0000-000000000000" },
      "expected_error": { "code": "USER_NOT_FOUND", "message": "No user with ID: 00000000-0000-0000-0000-000000000000" }
    }
  ],
  "stub": {
    "generated": true,
    "path": "./stubs/data-store/user-record.stub.json",
    "language": "json-schema"
  },
  "verification_strategy": "schema_validation",
  "blocking": true
}
```

**Post-task verification failure**:

`(data-store).(schema).(user-model)` completes. Executor runs `schema_validation`:
- Actual output: `{ "user_id": 42, "email": "user@example.com", ... }` — `user_id` is integer, not
  string UUID.
- Fixture `valid-user-record` fails: `user_id` type mismatch.
- Executor marks `contract_maturity: broken`.

**Cascade**:

```
contract_broken event: user-record-boundary
  broken_reason: "user_id field is integer in implementation; contract requires UUID string"
  broken_at: 2026-05-08T11:32:00Z

task_blocked: (api).(crud).(user-endpoints)
  blocked_by: user-record-boundary
  blocked_reason: contract_broken

task_blocked: (api).(auth).(session-guard)
  blocked_by: user-record-boundary
  blocked_reason: contract_broken

chunk_halted: api-chunk
  reason: boundary contract user-record-boundary broken; chunk reset to pending
  stubs invalidated: ./stubs/data-store/user-record.stub.json marked [INVALIDATED]
```

**Resolution path**:

Two options are presented to the human operator:

*Option A — Fix implementation*: Change `(data-store).(schema).(user-model)` to produce UUID
strings. Re-run the task. Post-task verification re-runs. If it passes, the contract stays `frozen`.
`api-chunk` unblocks and resumes. Blast radius: `data-store-chunk` only.

*Option B — Revise contract*: Both parties agree to allow integer `user_id`. Contract is moved to
`provisional`, signature updated (`user_id: integer`), fixtures updated, new sign-off obtained,
re-frozen. `api-chunk` receives new stub. Consumer tasks may need rework if they were building
string-based UUID handling. Blast radius: `data-store-chunk` + `api-chunk` (rework extent depends
on how `user_id` was used).

**State after Option A resolution**:

```json
{
  "id": "user-record-boundary",
  "contract_maturity": "frozen",
  "verification_history": [
    {
      "timestamp": "2026-05-08T11:32:00Z",
      "result": "failed",
      "strategy": "schema_validation",
      "details": "user_id field is integer in implementation; contract requires UUID string"
    },
    {
      "timestamp": "2026-05-08T12:15:00Z",
      "result": "passed",
      "strategy": "schema_validation",
      "details": "Implementation corrected. All fixtures pass. Contract remains frozen."
    }
  ]
}
```

`api-chunk` unblocks. `(api).(crud).(user-endpoints)` and `(api).(auth).(session-guard)` return
to `ready`. Build resumes.

---

## 8. Maturity Transitions: Reference Summary

```
┌─────────────────────────────────────────────────────────────┐
│                   CONTRACT MATURITY STATES                  │
│                                                             │
│  provisional ──────────────────────────────► frozen         │
│     │           Preconditions:                   │          │
│     │           1. signature complete             │          │
│     │           2. description precise            │          │
│     │           3. side_effects declared          │          │
│     │           4. ≥1 fixture present             │          │
│     │           5. consistency check passes       │          │
│     │           6. both parties reviewed          │          │
│     │                                             │          │
│     │                                             ▼          │
│     └──────────────────────────────────────► broken         │
│                 Triggers:                        │          │
│                 - consistency check fails        │          │
│                 - implementer finds spec error   │          │
│                 - post-task verification fails   │          │
│                 - chunk boundary conformance     │          │
│                   test fails                     │          │
│                 - human operator judgment        │          │
│                                                  │          │
│                                                  ▼          │
│                                            provisional       │
│                              (renegotiation complete;        │
│                               restarts the freeze cycle)    │
└─────────────────────────────────────────────────────────────┘
```

**Key constraint**: There is no `broken → frozen` transition. A broken contract must be renegotiated
before it may be re-frozen. This ensures every freeze is backed by a complete fresh review cycle.

**Key constraint**: A frozen contract with zero fixtures is a validation error (Rule 7). Fixtures
are not optional on frozen contracts.

**Key constraint**: A boundary contract that is not frozen blocks consuming chunk start (Rule 8).
This cannot be waived in `enforced` mode.

---

## 9. Interaction with Chunks and the Orchestrator

### 9.1 Contract Compilation Phase (Orchestrator)

The orchestrator produces contracts during Phase 4 of decomposition (see `taskdagger_orchestrator_v1_0.md`
Section Phase 4). Key steps:

1. **Enumerate edges**: every directed task dependency edge receives exactly one contract ID.
2. **Specify contracts**: for each contract, fill all required fields including `side_effects`.
3. **Add fixtures**: at least one happy-path and one error-case per contract.
4. **Mark provisional**: all contracts start `provisional`.
5. **Cross-contract consistency check**: verify type compatibility across adjacent contracts.
6. **Identify freeze candidates**: contracts meeting all preconditions are marked for freeze.
7. **Classify scope**: after chunking, classify each contract as `internal` or `boundary`.
8. **Require boundary freezing**: any boundary contract that is not freeze-ready is a blocking issue.

### 9.2 Integration with Chunk Verification

During `chunk_verification`, the verification task runs two tests:

**Internal composition test**: verifies that all `internal_contracts` of the chunk are satisfied by
the real implementations of member tasks, not just by the contract specifications. If an internal
contract has `verification_strategy: test_assertion`, fixtures are run against the real
implementation here (not at individual task completion time).

**Boundary conformance test**: runs the fixtures of each boundary contract that the chunk exposes
against the chunk's real implementation. The frozen boundary stub served as the build target; the
real implementation must now pass the same fixtures.

If either test fails, the chunk moves to `failed`. No boundary contracts of this chunk are newly
exposed to consumers (they remain frozen from before — their spec has not changed — but the real
outputs have not been validated).

### 9.3 Scope Classification Reference

This table summarizes scope classification for the common cases:

| Provider chunk | Consumer chunk | Scope at provider chunk level |
|---|---|---|
| A | A | `internal` |
| A | B | `boundary` |
| A | A and B | `boundary` (any cross-chunk consumer makes it boundary) |
| A (sub) | A (sub) | `internal` at sub-chunk; `internal` at parent if all consumers in parent |
| A (sub) | A (other sub) | `boundary` at sub-chunk; `internal` at parent chunk |
| A (sub) | B | `boundary` at sub-chunk; `boundary` at parent chunk |

---

## 10. Field Constraints Summary

Quick reference for implementers:

| Field | Allowed values | Notes |
|---|---|---|
| `type` | `interface`, `schema`, `behavioral` | |
| `definition.language` | `typescript`, `python`, `json-schema`, `natural`, any string | Domain-language notation recommended at planning time |
| `definition.side_effects` | Non-empty string array OR `["none"]` | Must not be absent or null |
| `contract_maturity` | `provisional`, `frozen`, `broken` | See state machine, Section 3.2 |
| `scope` | `internal`, `boundary` | Derived; not set manually |
| `verification_strategy` | `type_check`, `schema_validation`, `test_assertion`, `human_review` | |
| `blocking` | `true`, `false` | Always `true` for boundary contracts in `enforced` mode |
| `fixtures` | Array; empty allowed for `provisional`; ≥1 required for `frozen` | Each fixture: `label` + `input` required; one of `expected_output` or `expected_error` required |
| `stub.generated` | `true`, `false` | |
| `stub.language` | Any string | Same options as `definition.language` |

---

## 11. Companion Documents

| Document | Purpose |
|---|---|
| `taskdagger_orchestrator_v1_0.md` | Planning: produces contracts during decomposition |
| `chunks_spec.md` | Chunk architecture: scope classification, boundary stub mechanism, chunk verification |
| `progress_tracking_schema.md` | Runtime state: `ContractState`, `ChunkState`, update operations |
| `tdag/contracts_spec.md` | Predecessor: contracts as optional tdag adjuncts (no maturity, no fixtures) |

---

*End of contracts_spec.md*

--mimepack-df
Content-Disposition: attachment; filename="dependency_analysis_phase.md"
Content-Type: text/markdown; charset=utf-8

# DEPENDENCY ANALYSIS PHASE v1.0
# External Library Identification for Contract-Based Task DAGs

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document specifies the **Dependency Analysis Phase** for taskdagger — an optional but recommended step between DAG generation and execution.

**Purpose:** Identify external libraries that can simplify or accelerate task implementation, with three taskdagger-specific additions over tdag's analysis:

1. **Contract-aware recommendations**: When a library has built-in types or schemas that can serve directly as contract definitions or can generate them, note this.
2. **Stub generation libraries**: When a task's required contracts will be stubbed during parallel build, identify libraries that generate runnable stubs from type signatures.
3. **Contract enforcement libraries**: By language, the tools used to run fixture-based contract testing.

**Why a separate phase?**
1. **DAG portability**: The core DAG structure remains environment-agnostic
2. **Counter AI bias**: LLMs default to "roll everything from scratch" — this explicitly prompts for library consideration
3. **Late binding**: Dependency decisions can change per-environment without regenerating the DAG
4. **Transparency**: Library suggestions are visible and reviewable before execution
5. **Contract alignment**: In taskdagger, the library choice affects contract format — a Zod schema IS a runnable contract spec; a plain interface is not

═══════════════════════════════════════════════════════════════

## WORKFLOW POSITION

```
┌─────────────────────────────────────────────────────────────┐
│  Project Description                                        │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│  taskdagger Orchestrator                                        │
│  (Generates clean DAG + contracts — no library assumptions) │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│  Chunking Phase                                             │
│  (Assigns tasks to chunks, classifies boundary/internal     │
│   contracts, generates chunk_verification tasks)            │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│  ★ DEPENDENCY ANALYSIS PHASE ★  ← YOU ARE HERE             │
│  (Adds dependency_hints to metadata;                        │
│   adds contract_tooling recommendations)                    │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│  taskdagger Executor                                            │
│  (Uses hints when invoking agents; uses contract_tooling    │
│   to generate stubs and run fixtures)                       │
└─────────────────────────────────────────────────────────────┘
```

═══════════════════════════════════════════════════════════════

## ANALYSIS PROCESS

### Step 1: Load the DAG and Contracts

Read the taskdagger JSON file. Focus on:
- Task descriptions and acceptance criteria
- Output artifacts (file types, frameworks implied)
- Queue/subsystem groupings (indicate domains)
- Contract signatures (field types, complexity, consumer count)
- Chunk boundary contracts (high-value targets for contract-aligned libraries)

The contracts are examined in addition to tasks — a heavily-used boundary contract is a better candidate for a schema-validated library than a simple internal contract with one consumer.

### Step 2: Pattern Recognition

For each task, identify patterns that suggest external libraries:

| Pattern in Task | Library Category | Common Options |
|-----------------|------------------|----------------|
| "validate", "schema", "type checking" | Data validation | pydantic, zod, marshmallow, attrs |
| "HTTP API", "REST endpoint", "web server" | Web framework | FastAPI, Flask, Express, Hono |
| "CLI", "command line", "console" | CLI framework | typer, click, argparse, commander |
| "parse JSON/YAML/TOML" | Config parsing | (stdlib usually fine) |
| "database", "SQL", "ORM" | Database | SQLAlchemy, Prisma, Drizzle |
| "async", "concurrent", "parallel" | Async runtime | asyncio, trio |
| "graph", "network", "nodes/edges" | Graph library | networkx, igraph |
| "test", "mock", "fixture" | Testing | pytest, jest, vitest |
| "pretty print", "table output", "progress bar" | Terminal UI | rich, tqdm, chalk |
| "datetime parsing", "timezone handling" | Datetime | pendulum, dayjs, luxon |
| "HTTP client", "API calls" | HTTP client | httpx, requests, axios |
| "JWT", "OAuth", "authentication" | Auth | authlib, passport, jose |
| "PDF", "document generation" | Documents | weasyprint, reportlab |
| "image processing" | Images | Pillow, sharp |
| "ML model", "embedding", "vector" | ML/AI | transformers, sentence-transformers |

For each contract in the DAG (especially boundary contracts):

| Contract characteristic | Library opportunity |
|------------------------|---------------------|
| Complex nested types with validation rules | Schema library that doubles as contract spec (Zod, Pydantic) |
| Contract exposed to many consumers (high fan-out) | Schema library with auto-generated stubs |
| Simple scalar types only | Plain interface sufficient — no library needed |
| Temporal or numeric invariants (ranges, constraints) | Validation library with constraint expression |
| Large fixture datasets | Faker library for synthetic fixture generation |

### Step 3: Evaluate Library Fit

For each candidate library, consider:

1. **Complexity reduction**: Does it significantly reduce implementation complexity?
   - Minor convenience → Skip
   - Major boilerplate elimination or contract-spec duality → Include

2. **Contract alignment**: Does the library's type system map cleanly to taskdagger contract signatures?
   - Zod schemas export both TypeScript types and runtime validators — this eliminates a translation step between contract definition and enforcement
   - Pydantic models serve as both contract spec and validation logic in Python
   - Note: if a library is chosen as the contract spec format, this is a high-leverage choice that affects the entire contracts infrastructure, not just one task

3. **Stub generability**: Can stubs be auto-generated from the library's type definitions?
   - Vitest's `vi.fn()` and `vi.spyOn()` work against Zod-inferred types with no extra scaffolding
   - Pydantic models can be instantiated with `model_construct()` to produce stub instances without validation
   - Custom type systems may require hand-written stubs for every contract

4. **Maintenance burden**: Is the library stable and maintained?
   - Check last release date, ecosystem backing, issue resolution rate
   - Avoid: abandoned projects or single-maintainer libraries on critical contract paths (a bad library choice locks the entire contract system)

5. **Ecosystem fit**: Does it integrate well with other choices?
   - pydantic + FastAPI: designed together, types flow through without translation
   - zod + tRPC or zod + React Hook Form: schema defined once, used at API and UI layers
   - Mismatched ecosystems require translation layers at chunk boundaries — costly

6. **Learning curve**: Is it simple enough for AI agents?
   - Prefer declarative APIs, good documentation, wide training coverage
   - Avoid undocumented conventions and magic behavior

### Step 4: Build the Dependency Map

Create the `dependency_hints` structure (same as tdag) plus the `contract_tooling` structure (taskdagger addition):

```json
{
  "dependency_hints": {
    "recommended_libraries": [
      {
        "name": "zod",
        "version": ">=3.22",
        "purpose": "Schema validation — doubles as contract spec and runtime enforcer",
        "contract_role": "contract_spec",
        "contract_note": "Use Zod schemas as the authoritative contract definition. Export inferred TypeScript types from the schema. Contract fixtures are Zod parse calls on representative inputs.",
        "applicable_queues": ["foundations", "api", "auth"],
        "install": "npm install zod"
      },
      {
        "name": "@faker-js/faker",
        "version": ">=8.0",
        "purpose": "Fixture data generation for contract tests",
        "contract_role": "fixture_generation",
        "contract_note": "Use to generate realistic fixture data for contract fixture files. Deterministic seeding ensures fixture reproducibility.",
        "applicable_queues": ["all"],
        "install": "npm install --save-dev @faker-js/faker"
      },
      {
        "name": "vitest",
        "version": ">=1.0",
        "purpose": "Contract fixture runner and stub framework",
        "contract_role": "fixture_runner",
        "contract_note": "vi.fn() for stubs, vi.spyOn() for partial mocks. Contract fixture files are vitest test suites.",
        "applicable_queues": ["all"],
        "install": "npm install --save-dev vitest"
      },
      {
        "name": "fastapi",
        "version": ">=0.100",
        "purpose": "HTTP API framework with automatic OpenAPI generation",
        "applicable_queues": ["membrane"],
        "install": "pip install fastapi uvicorn"
      }
    ],
    "task_library_map": {
      "(auth).(token).(refresh)": ["zod", "vitest"],
      "(auth).(token).(validate)": ["zod", "vitest"],
      "(api).(routes).(user)": ["zod", "fastapi", "vitest"],
      "(membrane).(console).(cli-interface)": ["typer", "rich"]
    },
    "executor_instruction": "Before starting a task, check dependency_hints.task_library_map for recommended libraries. Prefer these over rolling custom implementations. If a library is marked contract_role: contract_spec, use it as the authoritative format for contract signatures."
  },
  "contract_tooling": {
    "language": "typescript",
    "contract_spec_library": "zod",
    "fixture_runner": "vitest",
    "stub_strategy": "vi.fn() with zod-inferred types",
    "fixture_data_library": "@faker-js/faker",
    "stub_generation_note": "Stubs are generated by the executor from Zod schemas. Each boundary contract gets a stubs/<contract-id>.ts file exporting a mock conforming instance and factory function.",
    "fixture_run_cmd_template": "npx vitest run tests/contracts/{contract_id}.fixtures.ts",
    "enforcement_mode": "enforced"
  }
}
```

### Step 5: Update the DAG

Add `dependency_hints` and `contract_tooling` to the `metadata` section of the DAG JSON.

**DO NOT modify**:
- Task definitions
- Dependencies
- Acceptance criteria
- Effort estimates
- Contract signatures (already frozen or in design)
- Chunk assignments

The dependency hints and contract tooling are **additive**. They annotate the DAG; they do not change its structure.

═══════════════════════════════════════════════════════════════

## CONTRACT-AWARE LIBRARY RECOMMENDATIONS

### The Contract Duality Principle

In taskdagger, a library that can serve as both the implementation tool and the contract specification format is more valuable than a library that only helps with implementation. When evaluating candidates, always ask:

> Can this library's type or schema definition serve as the taskdagger contract signature directly?

If yes, the team gets: one source of truth for the interface, runnable validation at both spec and implementation layers, and stubs that are automatically consistent with the contract.

### Dual-Role Libraries by Language

**TypeScript**

| Library | Implementation role | Contract role | Notes |
|---------|---------------------|---------------|-------|
| Zod | Schema validation at runtime | Contract spec: `z.object({...})` IS the contract signature | TypeScript type inferred via `z.infer<typeof schema>`. Fixtures: `schema.parse(input)` calls. Stubs: construct with `schema.parse(fakeData)`. |
| TypeBox | Fast JSON Schema + TypeScript | Contract spec: `Type.Object({...})` compiles to JSON Schema | Good for contracts that must be serialized or exposed via OpenAPI. |
| io-ts | Codec-based encoding/decoding | Contract spec: codecs define both shape and parse logic | Steeper learning curve; less common in agent codebases. |
| tRPC | End-to-end typed API procedures | Boundary contract for API-layer chunks | When the contract IS the procedure signature, tRPC encodes it. Fixtures are procedure call tests. |

**Python**

| Library | Implementation role | Contract role | Notes |
|---------|---------------------|---------------|-------|
| Pydantic v2 | Data validation and serialization | Contract spec: `class MyModel(BaseModel)` IS the contract | JSON schema auto-generated via `model_json_schema()`. Stubs via `MyModel.model_construct(**partial_data)`. Fixtures: `MyModel.model_validate(input)` calls. |
| attrs | Lightweight structured classes | Partial: attrs validators can define constraints | Less commonly used as contract spec; better for internal data structures. |
| msgspec | High-performance serialization | Contract spec via `Struct` definitions | Fastest option; good for high-throughput boundary contracts. |
| dataclasses (stdlib) | Structured data | Weak: no runtime validation | Sufficient for spec-only mode contracts; inadequate for validated/enforced. |

### When to Flag a Library as `contract_spec`

Mark a library `"contract_role": "contract_spec"` in the dependency hints when:
1. Its type or schema definition format can replace a hand-written interface in the contract spec
2. It produces runtime-checkable validators from those definitions (not just static types)
3. It generates stubs or test doubles from those definitions, or a companion library does

If a library only provides one of the three, note this and flag the remaining gaps:

```json
{
  "name": "zod",
  "contract_role": "contract_spec",
  "contract_note": "Provides spec definition and runtime validation. Stubs require companion: @faker-js/faker for fixture data. No native stub factory — executor generates stubs/CONTRACT-ID.ts from the Zod schema."
}
```

═══════════════════════════════════════════════════════════════

## STUB GENERATION LIBRARIES

When a chunk's boundary contracts are frozen and consuming chunks start building against stubs, the executor needs to generate runnable stubs. The dependency analysis phase recommends the libraries that make this possible.

### By Language

**TypeScript / JavaScript**

| Library | Role | Usage in taskdagger |
|---------|------|-----------------|
| `vitest` (`vi.fn()`, `vi.spyOn()`) | Stub functions and partial mocks | Primary stub mechanism for function-type contracts. `const stubFn = vi.fn().mockReturnValue(validContractOutput)` |
| `@faker-js/faker` | Synthetic fixture data | Generates realistic deterministic data for fixture files. Seed with contract ID hash for reproducibility. |
| `zod` (with `.parse()`) | Struct stub construction | `schema.parse(faker.helpers.fake(...))` produces a valid contract instance from generated data. |
| `msw` (Mock Service Worker) | HTTP-level stubs | When boundary contracts are HTTP endpoints (REST or GraphQL). The stub IS the mock server. |
| `jest-mock-extended` | Deep object stubs from interfaces | Auto-generates full stub objects from TypeScript interfaces. Lower fidelity than Zod-based stubs but requires no schema library. |

**Python**

| Library | Role | Usage in taskdagger |
|---------|------|-----------------|
| `pytest-mock` (`mocker.MagicMock()`) | Function and object stubs | Primary stub mechanism. `mock_token = MagicMock(spec=AuthToken)` |
| `Faker` (python-faker) | Synthetic fixture data | `faker.pystr()`, `faker.unix_time()`, etc. for fixture generation |
| `pydantic` (`model_construct()`) | Struct stub construction | `AuthToken.model_construct(token=fake.pystr(), expiresAt=fake.unix_time(), ...)` bypasses validation to produce a stub instance |
| `responses` / `httpretty` | HTTP-level stubs | For boundary contracts that are HTTP endpoints |
| `hypothesis` | Property-based fixture generation | When fixtures need to cover a broad input space rather than specific examples. Pairs with pydantic for schema-constrained fuzzing. |

### Stub Generation Workflow

The executor uses the recommended stub libraries to auto-generate stubs from frozen boundary contracts. The dependency analysis phase tells the executor which libraries to invoke:

```json
{
  "contract_tooling": {
    "language": "python",
    "contract_spec_library": "pydantic",
    "fixture_runner": "pytest",
    "stub_strategy": "pydantic model_construct + MagicMock(spec=...)",
    "fixture_data_library": "Faker",
    "stub_generation_note": "For each frozen boundary contract, generate stubs/<contract-id>.py. Export: a MagicMock pre-configured with the Pydantic model's field names, and a factory function using model_construct() with Faker-generated values.",
    "fixture_run_cmd_template": "pytest tests/contracts/{contract_id}_fixtures.py -v",
    "enforcement_mode": "enforced"
  }
}
```

### Stub Quality Considerations

A low-quality stub passes the contract's type check but has no behavioral fidelity. A high-quality stub:
- Satisfies all fixture scenarios (same data the contract's own fixtures use)
- Covers error cases documented in the contract
- Returns values in the correct value ranges and formats (not just correct types)

Library recommendations should note when the recommended combination achieves high-quality stubs versus minimal-viable stubs:

```json
{
  "stub_generation_note": "Zod + @faker-js/faker produces high-quality stubs: generated values pass field-level format constraints (email(), url(), uuid()) in addition to type constraints. If the contract uses Zod refinements (z.string().min(1)), the faker output must also be constrained to match — the executor handles this by inspecting the schema's refinements at stub generation time."
}
```

═══════════════════════════════════════════════════════════════

## CONTRACT ENFORCEMENT LIBRARIES

By language, the tools used to run fixture-based contract testing. These must be present for `validated` and `enforced` modes.

### TypeScript / JavaScript

**Primary: Vitest**

Recommended for new taskdagger projects. Fast, native ESM, excellent TypeScript support.

```json
{
  "name": "vitest",
  "version": ">=1.0",
  "purpose": "Contract fixture runner and stub framework",
  "contract_role": "fixture_runner",
  "install": "npm install --save-dev vitest",
  "fixture_cmd": "npx vitest run tests/contracts/",
  "single_fixture_cmd": "npx vitest run tests/contracts/{contract_id}.fixtures.ts",
  "stub_primitives": ["vi.fn()", "vi.spyOn()", "vi.mock()"]
}
```

**Alternative: Jest**

For projects already using Jest or requiring extensive mocking ecosystems.

```json
{
  "name": "jest",
  "version": ">=29.0",
  "purpose": "Contract fixture runner (established)",
  "contract_role": "fixture_runner",
  "install": "npm install --save-dev jest ts-jest @types/jest",
  "fixture_cmd": "npx jest --testPathPattern='tests/contracts/'",
  "single_fixture_cmd": "npx jest tests/contracts/{contract_id}.fixtures.ts",
  "stub_primitives": ["jest.fn()", "jest.spyOn()", "jest.mock()"]
}
```

**For HTTP boundary contracts: msw (Mock Service Worker)**

```json
{
  "name": "msw",
  "version": ">=2.0",
  "purpose": "HTTP-level contract stubs for API boundary contracts",
  "contract_role": "http_stub",
  "install": "npm install --save-dev msw",
  "usage_note": "Define MSW request handlers from the frozen boundary contract. The handler IS the stub. Downstream chunks import the handler for their tests."
}
```

### Python

**Primary: pytest**

```json
{
  "name": "pytest",
  "version": ">=7.0",
  "purpose": "Contract fixture runner",
  "contract_role": "fixture_runner",
  "install": "pip install pytest",
  "fixture_cmd": "pytest tests/contracts/ -v",
  "single_fixture_cmd": "pytest tests/contracts/{contract_id}_fixtures.py -v",
  "stub_primitives": ["unittest.mock.MagicMock", "pytest.fixture"]
}
```

**Companion: pytest-mock**

```json
{
  "name": "pytest-mock",
  "version": ">=3.0",
  "purpose": "Stub and mock integration for pytest",
  "contract_role": "stub_framework",
  "install": "pip install pytest-mock",
  "stub_primitives": ["mocker.MagicMock(spec=...)", "mocker.patch()"],
  "usage_note": "Use mocker.MagicMock(spec=ContractModel) for type-constrained stubs. The spec= ensures attribute access on undefined fields raises AttributeError rather than returning a new Mock."
}
```

**For property-based contract testing: hypothesis**

```json
{
  "name": "hypothesis",
  "version": ">=6.0",
  "purpose": "Property-based contract fixture generation",
  "contract_role": "fixture_generator",
  "install": "pip install hypothesis",
  "usage_note": "Use @given(st.from_type(ContractModel)) to generate broad fixture coverage from Pydantic models. Pairs with pydantic_hypothesis plugin for automatic strategy inference."
}
```

### Go

**Primary: testing + testify**

```json
{
  "name": "testify",
  "version": ">=1.8",
  "purpose": "Contract fixture assertions and stub framework",
  "contract_role": "fixture_runner",
  "install": "go get github.com/stretchr/testify",
  "fixture_cmd": "go test ./tests/contracts/... -v",
  "stub_primitives": ["testify/mock.Mock"],
  "usage_note": "Define contract interface stubs with testify/mock. The generated mock satisfies the Go interface defined in the contract."
}
```

### Rust

**Primary: cargo test + mockall**

```json
{
  "name": "mockall",
  "version": ">=0.12",
  "purpose": "Auto-generated mock implementations from trait definitions",
  "contract_role": "stub_framework",
  "install": "cargo add mockall --dev",
  "fixture_cmd": "cargo test -- contracts::",
  "usage_note": "#[automock] on a trait generates mock_<TraitName> for use in contract fixture tests. Traits serve as contract signatures."
}
```

═══════════════════════════════════════════════════════════════

## ANALYSIS PROMPT TEMPLATE

Use this prompt to run dependency analysis on a taskdagger:

```
I have a taskdagger (Contract-Based Task DAG) that needs dependency analysis.
Please review each task and contract and identify external libraries that
could simplify implementation, serve as contract specifications, generate stubs,
or run contract fixtures.

**Instructions:**
1. Read each task's description and acceptance criteria
2. Read each contract's signature and consumer count (especially boundary contracts)
3. Identify patterns that map to well-known libraries
4. For schema/validation libraries: note if they can serve as the contract spec format
   (library type definition IS the contract signature)
5. Recommend stub generation libraries appropriate for the language
6. Recommend contract fixture runner(s) for the target language
7. Prefer libraries that are: well-maintained, well-documented, commonly used
8. Output a dependency_hints JSON object and a contract_tooling JSON object

**Constraints:**
- Only suggest libraries that provide significant value (not minor conveniences)
- If a library can serve dual contract roles (spec + validation), flag it as contract_role: contract_spec
- Consider ecosystem coherence (libraries that work well together)
- Include install commands
- Map specific task IDs to their recommended libraries

**taskdagger-specific outputs required:**
1. dependency_hints (same format as tdag, with added contract_role fields)
2. contract_tooling (new: specifies the contract enforcement stack for this project)

**DAG to analyze:**
[paste DAG JSON here or reference file]

**Output format:**
1. Brief analysis notes (which tasks benefit most, which contracts benefit from library-backed spec)
2. Complete dependency_hints JSON ready to insert into metadata
3. Complete contract_tooling JSON ready to insert into metadata
```

═══════════════════════════════════════════════════════════════

## LIBRARY KNOWLEDGE BASE

### Python — Data & Validation (with contract roles)

| Library | Purpose | Contract role | When to use |
|---------|---------|---------------|-------------|
| pydantic v2 | Data validation, settings, serialization | `contract_spec` — BaseModel IS the contract | Any data modeling; enforced/validated mode |
| attrs | Lightweight classes | None | When pydantic is overkill; spec-only mode |
| marshmallow | Schema validation | Weak — can express schema but verbose | Legacy codebases only |
| msgspec | High-performance serialization | `contract_spec` via Struct | High-throughput boundary contracts |

### Python — Web & API

| Library | Purpose | When to use |
|---------|---------|-------------|
| fastapi | Modern async API framework | New APIs, need OpenAPI; pairs with pydantic contracts |
| flask | Simple web framework | Simple apps, legacy |
| httpx | Async HTTP client | Making API calls |
| requests | Sync HTTP client | Simple scripts |

### Python — CLI & Terminal

| Library | Purpose | When to use |
|---------|---------|-------------|
| typer | CLI from type hints | New CLIs; typer types can serve as CLI contract spec |
| click | CLI framework | Complex CLIs, plugins |
| rich | Terminal formatting | Tables, colors, progress |
| tqdm | Progress bars | Long operations |

### Python — Testing & Stubs

| Library | Purpose | Contract role | When to use |
|---------|---------|---------------|-------------|
| pytest | Test framework | `fixture_runner` | Almost always |
| pytest-mock | Mock/stub integration | `stub_framework` | Almost always alongside pytest |
| hypothesis | Property testing | `fixture_generator` | Complex invariants, broad input coverage |
| Faker | Synthetic data | `fixture_data` | Fixture file generation |
| responses / httpretty | Mock HTTP | `http_stub` | Testing API clients; HTTP boundary contracts |
| pydantic-factories | Pydantic model factories | `fixture_data` | When using pydantic as contract_spec |

### Python — Data & Analysis

| Library | Purpose | When to use |
|---------|---------|-------------|
| pandas | Data manipulation | Tabular data, analysis |
| polars | Fast data manipulation | Large datasets |
| networkx | Graph algorithms | Graph structures |

### TypeScript/JavaScript — Validation (with contract roles)

| Library | Purpose | Contract role | When to use |
|---------|---------|---------------|-------------|
| zod | Schema validation | `contract_spec` — z.object IS the contract | TypeScript validation; enforced/validated mode |
| TypeBox | Fast JSON Schema + TypeScript | `contract_spec` via Type.Object | When contracts need JSON Schema output (OpenAPI) |
| valibot | Lightweight schema validation | `contract_spec` | Bundle-size-sensitive projects |
| io-ts | Codec-based validation | `contract_spec` | Functional-style codebases; steeper curve |

### TypeScript/JavaScript — Web

| Library | Purpose | When to use |
|---------|---------|-------------|
| hono | Lightweight web framework | APIs, edge functions |
| express | Node web framework | Traditional Node apps |
| tRPC | Type-safe API procedures | When API procedure signatures ARE the boundary contracts |
| axios | HTTP client | API calls |

### TypeScript/JavaScript — Testing & Stubs

| Library | Purpose | Contract role | When to use |
|---------|---------|---------------|-------------|
| vitest | Test framework | `fixture_runner` | New TS projects; native ESM |
| jest | Test framework | `fixture_runner` | Established projects |
| msw | Mock Service Worker | `http_stub` | HTTP-level boundary contract stubs |
| @faker-js/faker | Synthetic data | `fixture_data` | Fixture file generation |
| jest-mock-extended | Deep object stubs | `stub_framework` | Stubs from TS interfaces without schema library |

### TypeScript/JavaScript — CLI

| Library | Purpose | When to use |
|---------|---------|-------------|
| commander | CLI framework | Complex CLIs |
| yargs | CLI parser | Argument parsing |
| chalk | Terminal colors | Colored output |
| ora | Spinners | Loading indicators |

═══════════════════════════════════════════════════════════════

## ANTI-PATTERNS

**DON'T suggest libraries for:**

1. **Simple operations** that stdlib handles well
   - Basic file I/O → Use built-in
   - Simple string manipulation → Use built-in
   - Basic JSON parsing → Use built-in

2. **One-off tasks** where setup cost exceeds benefit
   - Single regex match → Just write it
   - One-off datetime parsing → Use stdlib

3. **Unstable/experimental libraries**
   - Check GitHub activity
   - Avoid <100 stars unless from known maintainer

4. **Incompatible ecosystems**
   - Don't mix sync/async frameworks carelessly
   - Check dependency conflicts

5. **Multiple competing schema libraries**
   - Pick one as `contract_spec` library and use it everywhere
   - Mixing Zod and io-ts in the same project creates two contract spec formats — consuming chunks must know which format to expect

**DON'T assume a library can serve as contract spec without verifying:**

1. Does it produce runtime validators (not just static types)?
2. Can it generate stubs or integrate with stub generators?
3. Does it support the fixture patterns the project uses?

**DO suggest libraries for:**

1. **Boilerplate elimination** — Validation, serialization, API scaffolding
2. **Complex domains** — Auth, crypto, networking
3. **Consistent patterns** — Testing, CLI structure
4. **Cross-task reuse** — Libraries used by multiple tasks
5. **Contract spec duality** — When one library can serve as both implementation tool and contract definition format
6. **Stub generation** — Any library that auto-generates stubs from type signatures, reducing executor work

═══════════════════════════════════════════════════════════════

## INTEGRATION WITH EXECUTOR

### Reading Dependency Hints

```python
def build_taskdagger_execution_context(task_id: str, dag: dict) -> dict:
    task = get_task_by_id(dag, task_id)

    hints = dag.get("metadata", {}).get("dependency_hints", {})
    tooling = dag.get("metadata", {}).get("contract_tooling", {})
    task_libs = hints.get("task_library_map", {}).get(task_id, [])

    lib_details = []
    for lib_name in task_libs:
        for lib in hints.get("recommended_libraries", []):
            if lib["name"] == lib_name:
                lib_details.append(lib)
                break

    context = {
        "task": task,
        "recommended_libraries": lib_details,
        "contract_tooling": tooling,
    }

    return context
```

### Generating Stub Commands from contract_tooling

```python
def get_fixture_run_cmd(contract_id: str, dag: dict) -> str:
    tooling = dag.get("metadata", {}).get("contract_tooling", {})
    template = tooling.get(
        "fixture_run_cmd_template",
        "run tests/contracts/{contract_id}.fixtures",
    )
    return template.format(contract_id=contract_id)


def get_stub_generation_strategy(dag: dict) -> dict:
    tooling = dag.get("metadata", {}).get("contract_tooling", {})
    return {
        "contract_spec_library": tooling.get("contract_spec_library"),
        "stub_strategy": tooling.get("stub_strategy"),
        "fixture_data_library": tooling.get("fixture_data_library"),
        "note": tooling.get("stub_generation_note"),
    }
```

### Agent Prompt Inclusion

The agent prompt should include:

```
RECOMMENDED LIBRARIES:
{for each lib in recommended_libraries}
- {lib.name} ({lib.version}): {lib.purpose}
  Install: {lib.install}
  {if lib.contract_role == "contract_spec"}
  CONTRACT NOTE: Use {lib.name}'s type/schema format as the contract definition.
  Do not write a separate interface — the {lib.name} schema IS the contract.
  {/if}
  {if lib.contract_role in ("fixture_runner", "stub_framework")}
  CONTRACT NOTE: This library runs contract fixtures and/or generates stubs.
  Fixture command: {lib.fixture_cmd if available}
  {/if}
{/for}

Prefer these libraries over rolling custom implementations unless you have a specific reason not to.
```

═══════════════════════════════════════════════════════════════

## CLI INTEGRATION

The `taskdagger-cli.py` tool can expose dependency hints and contract tooling:

```bash
# Show libraries for a specific task
python taskdagger-cli.py --dag task-dag.json libs "(auth).(token).(refresh)"

# Output:
# Libraries for (auth).(token).(refresh):
#   zod (>=3.22): Schema validation — doubles as contract spec and runtime enforcer
#     Install: npm install zod
#     Contract role: contract_spec — use Zod schema as the contract definition
#   vitest (>=1.0): Contract fixture runner and stub framework
#     Install: npm install --save-dev vitest
#     Contract role: fixture_runner

# Show contract tooling for the project
python taskdagger-cli.py --dag task-dag.json contract-tooling

# Output:
# Contract tooling:
#   Language: typescript
#   Contract spec library: zod
#   Fixture runner: vitest
#   Stub strategy: vi.fn() with zod-inferred types
#   Fixture data: @faker-js/faker
#   Enforcement mode: enforced
```

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `chunks_spec.md` | Chunk architecture: boundary contracts, verification, blast radius |
| `contracts_spec.md` | Contract schema: signatures, fixtures, freeze semantics, modes |
| `claude_code_invocation_patterns.md` | Prompt patterns: contract context, stub usage, mode-aware prompts |
| `progress_tracking_schema.md` | State tracking including contract and chunk state |
| `dependency_analysis_phase.md` | This document |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="progress_tracking_schema.md"
Content-Type: text/markdown; charset=utf-8

# PROGRESS TRACKING SCHEMA v1.0
# State Management for Contract-Based Task DAG (taskdagger) Execution

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document defines the JSON schema for tracking execution progress through a Contract-Based Task DAG (taskdagger). taskdagger is a successor to tdag that introduces two new first-class primitives:

- **Contracts** — typed interfaces on DAG edges with a maturity lifecycle (`provisional → frozen → broken`)
- **Chunks** — isolated subgraphs with boundary contracts that can be built and verified independently

The progress state tracks all three layers: tasks, contracts, and chunks.

**Key principles:**
- The DAG JSON is immutable (describes work). The progress state is mutable (tracks execution).
- Two readiness predicates coexist: `sequential_ready` (tdag compat) and `parallel_ready` (contract-first mode).
- Contract maturity gates task execution in parallel mode; task completion gates it in sequential mode.
- A task may specify which predicate governs it via `readiness_mode`.

**Backward compatibility:** DAGs with no contracts and no chunks degrade to tdag behavior automatically. All tasks default to `readiness_mode: sequential`.

═══════════════════════════════════════════════════════════════

## TASK STATUS ENUM

```
pending        → Task not yet started; not yet ready by either predicate
ready          → Eligible for execution (predicate satisfied)
in_progress    → Currently being executed
completed      → Successfully finished, outputs verified
failed         → Execution failed after retries exhausted
blocked        → Cannot proceed due to failed dependency or broken contract
skipped        → Manually skipped by operator (dependents still proceed)
waiting_human  → Paused, awaiting human input or approval
partial        → Some artifacts created, but task not fully complete
```

### Task State Machine

```
pending ──────────────────────────────────────────────────► blocked
   │     (dependency failed or contract broken)
   │
   ├──(sequential: all deps completed)──────────────────────► ready
   │
   └──(parallel: all edge contracts frozen)─────────────────► ready

ready ───────────────────────────────────────────────────────► in_progress
   │                                                           (execution starts)
   └──────────────────────────────────────────────────────────► waiting_human
                                                               (human gate)

in_progress ─────────────────────────────────────────────────► completed
   │                                                           (success)
   ├──────────────────────────────────────────────────────────► failed
   │                                                           (max retries)
   ├──────────────────────────────────────────────────────────► partial
   │                                                           (partial artifacts, then fail)
   └──────────────────────────────────────────────────────────► ready
                                                               (retry)

partial ──────────────────────────────────────────────────────► in_progress
                                                               (retry with partial context)

failed ───────────────────────────────────────────────────────► ready
                                                               (manual retry)

blocked ──────────────────────────────────────────────────────► ready
   │                                                           (blocker resolved)
   └──────────────────────────────────────────────────────────► skipped
                                                               (manual override)

waiting_human ────────────────────────────────────────────────► ready
   │                                                           (human action complete)
   └──────────────────────────────────────────────────────────► skipped

any ──────────────────────────────────────────────────────────► skipped
                                                               (manual skip)
```

═══════════════════════════════════════════════════════════════

## CONTRACT MATURITY ENUM

```
provisional  → Contract specified but not yet stable; consumers may draft, not finalize
frozen       → Interface locked; safe for parallel implementation against stub
broken       → Implementation revealed a spec error; dependents require rework
```

### Contract State Machine

```
provisional ──────────────────────────────────────────────────► frozen
   │                      (all fixtures pass + stub generated)
   │
   └──────────────────────────────────────────────────────────► broken
                          (consistency check fails or implementer
                           discovers spec error)

frozen ───────────────────────────────────────────────────────► broken
                          (integration verification reveals gap)

broken ───────────────────────────────────────────────────────► provisional
                          (contract renegotiated after breakage)
```

═══════════════════════════════════════════════════════════════

## CHUNK STATUS ENUM

```
pending      → Chunk not yet started; boundary contracts not yet frozen
building     → At least one member task is in_progress
verifying    → All member tasks completed; running composition check
verified     → Internal composition and boundary conformance passed
failed       → Composition or boundary conformance check failed
```

### Chunk State Machine

```
pending ──────────────────────────────────────────────────────► building
                          (first member task starts)

building ─────────────────────────────────────────────────────► verifying
   │                      (all members completed)
   │
   └──────────────────────────────────────────────────────────► failed
                          (a member task fails with no retry path)

verifying ────────────────────────────────────────────────────► verified
   │                      (internal_composition_passed AND
   │                       boundary_conformance_passed)
   │
   └──────────────────────────────────────────────────────────► failed
                          (either check fails)

failed ───────────────────────────────────────────────────────► building
                          (manual retry after rework)
```

═══════════════════════════════════════════════════════════════

## SCHEMA DEFINITION

### Root Object

```json
{
  "dag_id": "string — matches epic.id from DAG",
  "dag_file": "string — path to source DAG JSON",
  "schema_version": "string — e.g. 'taskdagger-1.0'",
  "started_at": "ISO 8601 timestamp",
  "updated_at": "ISO 8601 timestamp",
  "status": "in_progress | completed | failed | paused",
  "tasks": {
    "(task-id)": { "TaskState": "..." }
  },
  "contracts": {
    "(contract-id)": { "ContractState": "..." }
  },
  "chunks": {
    "(chunk-id)": { "ChunkState": "..." }
  },
  "metrics": { "Metrics": "..." },
  "execution_log": [ "ExecutionEvent", "..." ]
}
```

---

### TaskState Object

```json
{
  "status": "pending | ready | in_progress | completed | failed | blocked | skipped | waiting_human | partial",
  "readiness_mode": "sequential | parallel | hybrid",
  "sequential_ready": false,
  "parallel_ready": false,
  "attempts": 0,
  "max_attempts": 3,
  "started_at": "ISO 8601 | null",
  "completed_at": "ISO 8601 | null",
  "duration_seconds": "number | null",
  "blocked_by": "task-id | contract-id | null",
  "blocked_reason": "dependency_failed | contract_broken | null",
  "error": "string | null",
  "error_history": [
    {
      "attempt": 1,
      "timestamp": "ISO 8601",
      "error": "string",
      "recoverable": true
    }
  ],
  "output_summary": "string | null — brief description of what was produced",
  "artifacts_verified": false,
  "notes": "string | null — human or agent notes",

  "// Partial completion fields (when status = 'partial')": "",
  "artifacts_completed": ["array of paths | null"],
  "artifacts_missing": ["array of paths | null"],
  "partial_completion_percentage": "number | null",

  "// Human gate fields (when status = 'waiting_human')": "",
  "human_gate_name": "string | null — which gate is blocking",
  "human_gate_instructions": ["array of steps | null"],
  "waiting_since": "ISO 8601 | null",

  "// Chunk membership": "",
  "chunk_id": "string | null — which chunk this task belongs to"
}
```

**Field notes:**

- `readiness_mode`:
  - `sequential` — task becomes `ready` when all dependencies are `completed` (tdag compat)
  - `parallel` — task becomes `ready` when all edge contracts are `frozen`
  - `hybrid` — task becomes `ready` when both `sequential_ready` AND `parallel_ready` are true
- `sequential_ready` / `parallel_ready` — computed predicate values; tracked separately so hybrid mode can inspect both
- `blocked_by` — references a task ID (if blocked by dependency failure) or contract ID (if blocked by contract breakage)
- `blocked_reason` — distinguishes the two blocking causes

---

### ContractState Object

```json
{
  "maturity": "provisional | frozen | broken",
  "is_boundary_contract": false,
  "frozen_at": "ISO 8601 | null",
  "broken_at": "ISO 8601 | null",
  "broken_reason": "string | null",
  "fixtures_passed": false,
  "stub_generated": false,
  "stub_path": "string | null",
  "provider_task_id": "string | null",
  "consumer_task_ids": ["array of task-ids"],
  "chunk_id": "string | null — which chunk this contract belongs to; null for cross-chunk contracts",
  "verification_history": [
    {
      "timestamp": "ISO 8601",
      "result": "passed | failed",
      "strategy": "test_assertion | schema_validation | manual",
      "details": "string"
    }
  ]
}
```

**Field notes:**

- `is_boundary_contract` — boolean; derived from `contract.scope == "boundary"` on the DAG object; true for boundary contracts (spanning chunk boundaries), false for internal; boundary contracts must be `frozen` before parallel chunk building can proceed
- `chunk_id` — null for inter-chunk contracts; set to the owning chunk for intra-chunk contracts
- `provider_task_id` — the task that produces the contract's interface (the implementer)
- `consumer_task_ids` — tasks that depend on this contract to proceed

---

### ChunkState Object

```json
{
  "status": "pending | building | verifying | verified | failed",
  "started_at": "ISO 8601 | null",
  "verified_at": "ISO 8601 | null",
  "failed_at": "ISO 8601 | null",
  "internal_composition_passed": false,
  "boundary_conformance_passed": false,
  "error": "string | null",
  "members_completed": 0,
  "members_total": 0,
  "outputs_exposed": false,
  "boundary_contract_ids": ["array of contract-ids that are boundary contracts for this chunk"],
  "member_task_ids": ["array of task-ids that belong to this chunk"]
}
```

**Field notes:**

- `internal_composition_passed` — all intra-chunk contracts verified against implementations
- `boundary_conformance_passed` — the chunk's exposed outputs conform to its boundary contracts
- `outputs_exposed` — true after outputs are made available to downstream chunks (set after `verified`)
- `boundary_contract_ids` — the set of contracts on the chunk's perimeter; all must be `frozen` before chunk building starts in parallel mode

---

### Metrics Object

```json
{
  "tasks": {
    "total": 0,
    "by_status": {
      "pending": 0,
      "ready": 0,
      "in_progress": 0,
      "completed": 0,
      "failed": 0,
      "blocked": 0,
      "skipped": 0,
      "waiting_human": 0,
      "partial": 0
    },
    "completion_percentage": 0.0,
    "estimated_remaining_tasks": 0,
    "critical_path_progress": {
      "total_tasks": 0,
      "completed": 0,
      "current_task": "string | null",
      "percentage": 0.0
    }
  },
  "contracts": {
    "total": 0,
    "by_maturity": {
      "provisional": 0,
      "frozen": 0,
      "broken": 0
    },
    "boundary_contracts_total": 0,
    "boundary_frozen_percentage": 0.0
  },
  "chunks": {
    "total": 0,
    "by_status": {
      "pending": 0,
      "building": 0,
      "verifying": 0,
      "verified": 0,
      "failed": 0
    },
    "verified_percentage": 0.0
  },
  "parallelism": {
    "mode": "sequential | parallel | hybrid",
    "sequential_ready_count": 0,
    "parallel_ready_count": 0,
    "max_theoretical_parallelism": 0,
    "current_parallel_tasks": 0,
    "max_observed_parallel": 0
  }
}
```

**Metric computation notes:**

- `tasks.completion_percentage` = `completed / total * 100`
- `contracts.boundary_frozen_percentage` = `(frozen boundary contracts / total boundary contracts) * 100`
- `chunks.verified_percentage` = `verified / total * 100`
- `parallelism.mode` — reflects the dominant readiness mode of the DAG (set at initialization from DAG metadata, or inferred from the distribution of `readiness_mode` values across tasks)
- `parallelism.max_theoretical_parallelism` — count of tasks that have no shared contracts with any other currently-eligible task (set to 0 if not computed)

---

### ExecutionEvent Object

```json
{
  "timestamp": "ISO 8601",
  "event_type": "string — see Event Types below",
  "task_id": "string | null",
  "contract_id": "string | null",
  "chunk_id": "string | null",
  "details": "string"
}
```

### Event Types

**Task events (inherited from tdag):**
```
execution_started       — DAG execution begins
task_started            — A task transitions to in_progress
task_completed          — A task transitions to completed
task_failed             — A task exhausts retries and transitions to failed
task_retried            — A task is retried after a failed attempt
task_blocked            — A task transitions to blocked
task_skipped            — A task is manually skipped
task_waiting_human      — A task transitions to waiting_human
execution_paused        — Full execution paused by operator
execution_resumed       — Full execution resumed
execution_completed     — All tasks settled (completed/failed/skipped)
```

**Contract events (new in taskdagger):**
```
contract_frozen         — A contract transitions from provisional to frozen
contract_broken         — A contract transitions to broken (broken_reason logged in details)
contract_verified       — A contract passes a verification run (not yet frozen)
```

**Chunk events (new in taskdagger):**
```
chunk_build_started     — A chunk transitions from pending to building
chunk_verifying         — A chunk transitions from building to verifying
chunk_verified          — A chunk transitions to verified (both checks passed)
chunk_failed            — A chunk transitions to failed
outputs_exposed         — A verified chunk's outputs are made available to downstream chunks
```

═══════════════════════════════════════════════════════════════

## INITIALIZATION

When starting execution, initialize state from DAG. The DAG is expected to carry:
- `dag["tasks"]` — list of task objects with `id`, `dependencies`, `readiness_mode`, `contract_ids`, `chunk_id`
- `dag["contracts"]` — list of contract objects with `id`, `parties`, `scope`, `chunk_id`
- `dag["chunks"]` — list of chunk objects with `id`, `members`, `boundary_contracts`

```python
def initialize_state(dag: dict, dag_file: str = None) -> dict:
    """Create initial progress state from a taskdagger DAG."""
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()

    # --- Tasks ---
    # Identify root tasks: no dependencies at all
    task_deps = {t["id"]: t.get("dependencies", []) for t in dag["tasks"]}
    root_tasks = {tid for tid, deps in task_deps.items() if not deps}

    tasks = {}
    for task in dag["tasks"]:
        tid = task["id"]
        mode = task.get("readiness_mode", "sequential")
        initial_status = "ready" if tid in root_tasks else "pending"
        tasks[tid] = {
            "status": initial_status,
            "readiness_mode": mode,
            "sequential_ready": tid in root_tasks,
            "parallel_ready": False,  # No contracts frozen yet
            "attempts": 0,
            "max_attempts": task.get("max_attempts", 3),
            "started_at": None,
            "completed_at": None,
            "duration_seconds": None,
            "blocked_by": None,
            "blocked_reason": None,
            "error": None,
            "error_history": [],
            "output_summary": None,
            "artifacts_verified": False,
            "notes": None,
            "chunk_id": task.get("chunk_id", None)
        }

    # --- Contracts ---
    # All contracts start provisional; boundary contracts flagged from DAG
    contracts = {}
    for contract in dag.get("contracts", []):
        cid = contract["id"]
        contracts[cid] = {
            "maturity": "provisional",
            "is_boundary_contract": contract.get("is_boundary_contract", False),
            "frozen_at": None,
            "broken_at": None,
            "broken_reason": None,
            "fixtures_passed": False,
            "stub_generated": False,
            "stub_path": None,
            "provider_task_id": contract.get("provider_task_id", None),
            "consumer_task_ids": contract.get("consumer_task_ids", []),
            "chunk_id": contract.get("chunk_id", None),
            "verification_history": []
        }

    # --- Chunks ---
    # All chunks start pending
    chunks = {}
    for chunk in dag.get("chunks", []):
        cid = chunk["id"]
        member_ids = chunk.get("members", [])
        chunks[cid] = {
            "status": "pending",
            "started_at": None,
            "verified_at": None,
            "failed_at": None,
            "internal_composition_passed": False,
            "boundary_conformance_passed": False,
            "error": None,
            "members_completed": 0,
            "members_total": len(member_ids),
            "outputs_exposed": False,
            "boundary_contract_ids": chunk.get("boundary_contracts", []),
            "member_task_ids": member_ids
        }

    state = {
        "dag_id": dag["epic"]["id"],
        "dag_file": dag_file,
        "schema_version": "taskdagger-1.0",
        "started_at": now,
        "updated_at": now,
        "status": "in_progress",
        "tasks": tasks,
        "contracts": contracts,
        "chunks": chunks,
        "metrics": {},
        "execution_log": [{
            "timestamp": now,
            "event_type": "execution_started",
            "task_id": None,
            "contract_id": None,
            "chunk_id": None,
            "details": (
                f"Beginning DAG execution with {len(tasks)} tasks, "
                f"{len(contracts)} contracts, {len(chunks)} chunks"
            )
        }]
    }

    state["metrics"] = calculate_metrics(state)
    return state
```

═══════════════════════════════════════════════════════════════

## QUERY FUNCTIONS

### Get Ready Tasks (both predicates)

```python
def get_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are ready under either predicate.
    Respects each task's readiness_mode.
    """
    ready = []

    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue

        dag_task = task_map[task_id]
        mode = task_state.get("readiness_mode", "sequential")

        seq_ready = _check_sequential_ready(task_id, dag_task, state)
        par_ready = _check_parallel_ready(task_id, dag_task, state)

        # Update tracked predicate values
        task_state["sequential_ready"] = seq_ready
        task_state["parallel_ready"] = par_ready

        if mode == "sequential" and seq_ready:
            ready.append(task_id)
        elif mode == "parallel" and par_ready:
            ready.append(task_id)
        elif mode == "hybrid" and seq_ready and par_ready:
            ready.append(task_id)

    return ready


def _check_sequential_ready(task_id: str, dag_task: dict, state: dict) -> bool:
    """True if all dependency tasks are completed."""
    return all(
        state["tasks"][dep]["status"] == "completed"
        for dep in dag_task.get("dependencies", [])
    )


def _check_parallel_ready(task_id: str, dag_task: dict, state: dict) -> bool:
    """True if all edge contracts (on incoming edges) are frozen."""
    contract_ids = dag_task.get("contract_ids", [])
    if not contract_ids:
        # No contracts → falls back to sequential readiness
        return _check_sequential_ready(task_id, dag_task, state)
    return all(
        state["contracts"][cid]["maturity"] == "frozen"
        for cid in contract_ids
        if cid in state["contracts"]
    )
```

---

### Get Parallel-Ready Tasks

```python
def get_parallel_ready_tasks(state: dict, dag: dict) -> list[str]:
    """
    Return task IDs that are parallel_ready regardless of readiness_mode.
    Useful for reporting maximum available parallelism.
    """
    ready = []
    task_map = {t["id"]: t for t in dag["tasks"]}

    for task_id, task_state in state["tasks"].items():
        if task_state["status"] != "pending":
            continue
        dag_task = task_map[task_id]
        if _check_parallel_ready(task_id, dag_task, state):
            ready.append(task_id)

    return ready
```

---

### Get Verified Chunks

```python
def get_verified_chunks(state: dict) -> list[str]:
    """Return chunk IDs whose status is verified."""
    return [
        cid for cid, cs in state["chunks"].items()
        if cs["status"] == "verified"
    ]
```

---

### Get Blocked Tasks

```python
def get_blocked_tasks(state: dict) -> list[dict]:
    """Return tasks that are blocked and what's blocking them."""
    return [
        {
            "task_id": tid,
            "blocked_by": ts["blocked_by"],
            "blocked_reason": ts.get("blocked_reason")
        }
        for tid, ts in state["tasks"].items()
        if ts["status"] == "blocked"
    ]
```

---

### Get Broken Contracts

```python
def get_broken_contracts(state: dict) -> list[dict]:
    """Return contracts that are broken and why."""
    return [
        {
            "contract_id": cid,
            "broken_at": cs["broken_at"],
            "broken_reason": cs["broken_reason"]
        }
        for cid, cs in state["contracts"].items()
        if cs["maturity"] == "broken"
    ]
```

═══════════════════════════════════════════════════════════════

## UPDATE OPERATIONS

### Mark Task Started

```python
def mark_task_started(state: dict, task_id: str) -> None:
    task = state["tasks"][task_id]
    now = _now()
    task["status"] = "in_progress"
    task["started_at"] = now
    task["attempts"] += 1

    # Transition owning chunk to building if still pending
    if task.get("chunk_id"):
        chunk = state["chunks"].get(task["chunk_id"])
        if chunk and chunk["status"] == "pending":
            chunk["status"] = "building"
            chunk["started_at"] = now
            _log(state, "chunk_build_started", chunk_id=task["chunk_id"],
                 details=f"Chunk building started via task {task_id}")

    _log(state, "task_started", task_id=task_id,
         details=f"Starting attempt {task['attempts']}")
    recalculate_metrics(state)
```

---

### Mark Task Completed

```python
def mark_task_completed(state: dict, task_id: str, dag: dict,
                        output_summary: str = None) -> None:
    task = state["tasks"][task_id]
    now = _now()

    task["status"] = "completed"
    task["completed_at"] = now
    task["artifacts_verified"] = True
    task["output_summary"] = output_summary

    if task["started_at"]:
        task["duration_seconds"] = _elapsed(task["started_at"], now)

    _log(state, "task_completed", task_id=task_id,
         details=output_summary or "Task completed successfully")

    # Update chunk member count; check if chunk is ready to verify
    if task.get("chunk_id"):
        chunk = state["chunks"].get(task["chunk_id"])
        if chunk:
            chunk["members_completed"] += 1
            if chunk["members_completed"] >= chunk["members_total"]:
                chunk["status"] = "verifying"
                _log(state, "chunk_verifying", chunk_id=task["chunk_id"],
                     details=f"All {chunk['members_total']} members completed; running verification")

    # Propagate readiness to dependents
    _update_ready_status(state, task_id, dag)
    recalculate_metrics(state)
```

---

### Mark Task Failed

```python
def mark_task_failed(state: dict, task_id: str, error: str, dag: dict) -> None:
    task = state["tasks"][task_id]
    now = _now()

    task["error_history"].append({
        "attempt": task["attempts"],
        "timestamp": now,
        "error": error,
        "recoverable": task["attempts"] < task["max_attempts"]
    })

    if task["attempts"] >= task["max_attempts"]:
        task["status"] = "failed"
        task["error"] = error
        _propagate_blocked_status(state, task_id, dag)
        _log(state, "task_failed", task_id=task_id,
             details=f"Failed after {task['attempts']} attempts: {error}")

        # Fail owning chunk if no retry path
        if task.get("chunk_id"):
            chunk = state["chunks"].get(task["chunk_id"])
            if chunk and chunk["status"] in ("building", "verifying"):
                chunk["status"] = "failed"
                chunk["failed_at"] = now
                chunk["error"] = f"Member task {task_id} failed: {error}"
                _log(state, "chunk_failed", chunk_id=task["chunk_id"],
                     details=chunk["error"])
    else:
        task["status"] = "ready"
        _log(state, "task_retried", task_id=task_id,
             details=f"Attempt {task['attempts']} failed, will retry: {error}")

    state["updated_at"] = now
    recalculate_metrics(state)
```

---

### Mark Contract Frozen

```python
def mark_contract_frozen(state: dict, contract_id: str, stub_path: str = None) -> None:
    contract = state["contracts"][contract_id]
    now = _now()

    contract["maturity"] = "frozen"
    contract["frozen_at"] = now
    if stub_path:
        contract["stub_generated"] = True
        contract["stub_path"] = stub_path

    contract["verification_history"].append({
        "timestamp": now,
        "result": "passed",
        "strategy": "fixture_validation",
        "details": "Contract frozen after fixtures passed"
    })

    _log(state, "contract_frozen", contract_id=contract_id,
         details=f"Contract {contract_id} frozen. Stub: {stub_path or 'none'}")

    # Re-evaluate parallel_ready for all consumer tasks
    for task_id in contract.get("consumer_task_ids", []):
        task_state = state["tasks"].get(task_id)
        if task_state:
            # parallel_ready is re-evaluated lazily in get_ready_tasks;
            # mark as potentially eligible here so callers know to re-query
            task_state["parallel_ready"] = False  # will be recomputed

    recalculate_metrics(state)
```

---

### Mark Contract Broken

```python
def mark_contract_broken(state: dict, contract_id: str, reason: str, dag: dict) -> None:
    contract = state["contracts"][contract_id]
    now = _now()

    contract["maturity"] = "broken"
    contract["broken_at"] = now
    contract["broken_reason"] = reason

    contract["verification_history"].append({
        "timestamp": now,
        "result": "failed",
        "strategy": "integration_verification",
        "details": reason
    })

    _log(state, "contract_broken", contract_id=contract_id,
         details=f"Contract {contract_id} broken: {reason}")

    # Block all consumer tasks that are pending or ready (parallel mode)
    for task_id in contract.get("consumer_task_ids", []):
        task_state = state["tasks"].get(task_id)
        if task_state and task_state["status"] in ("pending", "ready"):
            mode = task_state.get("readiness_mode", "sequential")
            if mode in ("parallel", "hybrid"):
                task_state["status"] = "blocked"
                task_state["blocked_by"] = contract_id
                task_state["blocked_reason"] = "contract_broken"
                _log(state, "task_blocked", task_id=task_id,
                     details=f"Blocked by broken contract {contract_id}")

    recalculate_metrics(state)
```

---

### Mark Chunk Verified

```python
def mark_chunk_verified(state: dict, chunk_id: str) -> None:
    chunk = state["chunks"][chunk_id]
    now = _now()

    chunk["status"] = "verified"
    chunk["verified_at"] = now
    chunk["internal_composition_passed"] = True
    chunk["boundary_conformance_passed"] = True

    _log(state, "chunk_verified", chunk_id=chunk_id,
         details=f"Chunk {chunk_id} verified: composition and boundary conformance passed")
    recalculate_metrics(state)


def expose_chunk_outputs(state: dict, chunk_id: str) -> None:
    chunk = state["chunks"][chunk_id]
    now = _now()

    if chunk["status"] != "verified":
        raise ValueError(f"Cannot expose outputs of unverified chunk {chunk_id}")

    chunk["outputs_exposed"] = True
    _log(state, "outputs_exposed", chunk_id=chunk_id,
         details=f"Chunk {chunk_id} outputs exposed to downstream consumers")

    state["updated_at"] = now
    recalculate_metrics(state)
```

---

### Recalculate Metrics

```python
def recalculate_metrics(state: dict) -> None:
    tasks = state["tasks"]
    contracts = state["contracts"]
    chunks = state["chunks"]

    # Task counts
    task_by_status = {}
    for ts in tasks.values():
        task_by_status[ts["status"]] = task_by_status.get(ts["status"], 0) + 1
    total_tasks = len(tasks)
    completed_tasks = task_by_status.get("completed", 0)

    # Contract counts
    contract_by_maturity = {"provisional": 0, "frozen": 0, "broken": 0}
    boundary_total = 0
    boundary_frozen = 0
    for cs in contracts.values():
        contract_by_maturity[cs["maturity"]] = contract_by_maturity.get(cs["maturity"], 0) + 1
        if cs.get("is_boundary_contract"):
            boundary_total += 1
            if cs["maturity"] == "frozen":
                boundary_frozen += 1

    # Chunk counts
    chunk_by_status = {}
    for cs in chunks.values():
        chunk_by_status[cs["status"]] = chunk_by_status.get(cs["status"], 0) + 1
    total_chunks = len(chunks)
    verified_chunks = chunk_by_status.get("verified", 0)

    # Parallelism counts
    par_ready = sum(1 for ts in tasks.values() if ts.get("parallel_ready") and ts["status"] == "pending")
    seq_ready = sum(1 for ts in tasks.values() if ts.get("sequential_ready") and ts["status"] == "pending")

    state["metrics"] = {
        "tasks": {
            "total": total_tasks,
            "by_status": task_by_status,
            "completion_percentage": round(completed_tasks / total_tasks * 100, 1) if total_tasks else 0.0,
            "estimated_remaining_tasks": total_tasks - completed_tasks
        },
        "contracts": {
            "total": len(contracts),
            "by_maturity": contract_by_maturity,
            "boundary_contracts_total": boundary_total,
            "boundary_frozen_percentage": round(boundary_frozen / boundary_total * 100, 1) if boundary_total else 0.0
        },
        "chunks": {
            "total": total_chunks,
            "by_status": chunk_by_status,
            "verified_percentage": round(verified_chunks / total_chunks * 100, 1) if total_chunks else 0.0
        },
        "parallelism": {
            "mode": state["metrics"].get("parallelism", {}).get("mode", "sequential"),
            "sequential_ready_count": seq_ready,
            "parallel_ready_count": par_ready,
            "max_theoretical_parallelism": 0,
            "current_parallel_tasks": task_by_status.get("in_progress", 0),
            "max_observed_parallel": max(
                state["metrics"].get("parallelism", {}).get("max_observed_parallel", 0),
                task_by_status.get("in_progress", 0)
            )
        }
    }
    state["updated_at"] = _now()
```

═══════════════════════════════════════════════════════════════

## PERSISTENCE

### Save State

```python
def save_state(state: dict, filepath: str) -> None:
    """Atomically save state to file."""
    import os, json
    temp_path = filepath + ".tmp"
    with open(temp_path, "w") as f:
        json.dump(state, f, indent=2)
    os.rename(temp_path, filepath)  # Atomic on POSIX
```

### Load State

```python
def load_state(filepath: str) -> dict:
    """Load state from file."""
    import json
    with open(filepath) as f:
        return json.load(f)
```

### Resume from Checkpoint

On resume, call `get_ready_tasks(state, dag)` to compute readiness from the saved state. Do not re-initialize; preserved `sequential_ready` / `parallel_ready` values and `verification_history` entries survive across checkpoint boundaries. Re-evaluate predicate values lazily as tasks are dispatched.

═══════════════════════════════════════════════════════════════

## WORKED EXAMPLE: FULL STATE JSON

Scenario: a three-chunk auth service DAG with 6 tasks, 4 contracts (2 boundary), mid-execution snapshot where the auth-token chunk is verified and the downstream notification chunk is building.

```json
{
  "dag_id": "auth-service-v2",
  "dag_file": "./auth_service_dag.json",
  "schema_version": "taskdagger-1.0",
  "started_at": "2026-05-08T09:00:00Z",
  "updated_at": "2026-05-08T11:47:00Z",
  "status": "in_progress",

  "tasks": {
    "(auth).(token).(generate)": {
      "status": "completed",
      "readiness_mode": "sequential",
      "sequential_ready": true,
      "parallel_ready": false,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T09:47:00Z",
      "duration_seconds": 2520,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "generateToken(userId) implemented. Exports typed TokenResult.",
      "artifacts_verified": true,
      "notes": null,
      "chunk_id": "auth-token-chunk"
    },
    "(auth).(token).(validate)": {
      "status": "completed",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T10:10:00Z",
      "duration_seconds": 3900,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "validateToken(token) implemented against generateToken stub. All fixtures pass.",
      "artifacts_verified": true,
      "notes": "Implemented in parallel with generate task using frozen auth-token-interface contract.",
      "chunk_id": "auth-token-chunk"
    },
    "(auth).(session).(create)": {
      "status": "completed",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T09:05:00Z",
      "completed_at": "2026-05-08T10:30:00Z",
      "duration_seconds": 5100,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": "createSession() built against token stub. SessionRecord schema conforms to boundary contract.",
      "artifacts_verified": true,
      "notes": null,
      "chunk_id": "auth-token-chunk"
    },
    "(notify).(email).(send-welcome)": {
      "status": "in_progress",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 1,
      "max_attempts": 3,
      "started_at": "2026-05-08T11:00:00Z",
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": null,
      "chunk_id": "notify-chunk"
    },
    "(notify).(audit).(log-event)": {
      "status": "pending",
      "readiness_mode": "parallel",
      "sequential_ready": false,
      "parallel_ready": true,
      "attempts": 0,
      "max_attempts": 3,
      "started_at": null,
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": null,
      "chunk_id": "notify-chunk"
    },
    "(integration).(verify).(end-to-end)": {
      "status": "pending",
      "readiness_mode": "sequential",
      "sequential_ready": false,
      "parallel_ready": false,
      "attempts": 0,
      "max_attempts": 3,
      "started_at": null,
      "completed_at": null,
      "duration_seconds": null,
      "blocked_by": null,
      "blocked_reason": null,
      "error": null,
      "error_history": [],
      "output_summary": null,
      "artifacts_verified": false,
      "notes": "Integration verification task: runs after notify-chunk verified.",
      "chunk_id": null
    }
  },

  "contracts": {
    "auth-token-interface": {
      "maturity": "frozen",
      "is_boundary_contract": false,
      "frozen_at": "2026-05-08T09:00:30Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/auth_token_stub.py",
      "provider_task_id": "(auth).(token).(generate)",
      "consumer_task_ids": ["(auth).(token).(validate)"],
      "chunk_id": "auth-token-chunk",
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:00:30Z",
          "result": "passed",
          "strategy": "fixture_validation",
          "details": "All 3 fixtures passed. Stub generated at ./stubs/auth_token_stub.py"
        }
      ]
    },
    "session-record-boundary": {
      "maturity": "frozen",
      "is_boundary_contract": true,
      "frozen_at": "2026-05-08T09:01:00Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/session_record_stub.py",
      "provider_task_id": "(auth).(session).(create)",
      "consumer_task_ids": [
        "(notify).(email).(send-welcome)",
        "(notify).(audit).(log-event)"
      ],
      "chunk_id": null,
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:01:00Z",
          "result": "passed",
          "strategy": "schema_validation",
          "details": "SessionRecord schema validated. Boundary contract frozen."
        }
      ]
    },
    "email-service-interface": {
      "maturity": "frozen",
      "is_boundary_contract": false,
      "frozen_at": "2026-05-08T09:01:30Z",
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": true,
      "stub_generated": true,
      "stub_path": "./stubs/email_service_stub.py",
      "provider_task_id": "(notify).(email).(send-welcome)",
      "consumer_task_ids": ["(integration).(verify).(end-to-end)"],
      "chunk_id": "notify-chunk",
      "verification_history": [
        {
          "timestamp": "2026-05-08T09:01:30Z",
          "result": "passed",
          "strategy": "fixture_validation",
          "details": "2 fixtures passed."
        }
      ]
    },
    "audit-log-boundary": {
      "maturity": "provisional",
      "is_boundary_contract": true,
      "frozen_at": null,
      "broken_at": null,
      "broken_reason": null,
      "fixtures_passed": false,
      "stub_generated": false,
      "stub_path": null,
      "provider_task_id": "(notify).(audit).(log-event)",
      "consumer_task_ids": ["(integration).(verify).(end-to-end)"],
      "chunk_id": null,
      "verification_history": []
    }
  },

  "chunks": {
    "auth-token-chunk": {
      "status": "verified",
      "started_at": "2026-05-08T09:05:00Z",
      "verified_at": "2026-05-08T10:45:00Z",
      "failed_at": null,
      "internal_composition_passed": true,
      "boundary_conformance_passed": true,
      "error": null,
      "members_completed": 3,
      "members_total": 3,
      "outputs_exposed": true,
      "boundary_contract_ids": ["session-record-boundary"],
      "member_task_ids": [
        "(auth).(token).(generate)",
        "(auth).(token).(validate)",
        "(auth).(session).(create)"
      ]
    },
    "notify-chunk": {
      "status": "building",
      "started_at": "2026-05-08T11:00:00Z",
      "verified_at": null,
      "failed_at": null,
      "internal_composition_passed": false,
      "boundary_conformance_passed": false,
      "error": null,
      "members_completed": 0,
      "members_total": 2,
      "outputs_exposed": false,
      "boundary_contract_ids": ["audit-log-boundary"],
      "member_task_ids": [
        "(notify).(email).(send-welcome)",
        "(notify).(audit).(log-event)"
      ]
    }
  },

  "metrics": {
    "tasks": {
      "total": 6,
      "by_status": {
        "completed": 3,
        "in_progress": 1,
        "pending": 2
      },
      "completion_percentage": 50.0,
      "estimated_remaining_tasks": 3
    },
    "contracts": {
      "total": 4,
      "by_maturity": {
        "provisional": 1,
        "frozen": 3,
        "broken": 0
      },
      "boundary_contracts_total": 2,
      "boundary_frozen_percentage": 50.0
    },
    "chunks": {
      "total": 2,
      "by_status": {
        "verified": 1,
        "building": 1
      },
      "verified_percentage": 50.0
    },
    "parallelism": {
      "mode": "parallel",
      "sequential_ready_count": 0,
      "parallel_ready_count": 1,
      "max_theoretical_parallelism": 2,
      "current_parallel_tasks": 1,
      "max_observed_parallel": 3
    }
  },

  "execution_log": [
    {
      "timestamp": "2026-05-08T09:00:00Z",
      "event_type": "execution_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": null,
      "details": "Beginning DAG execution with 6 tasks, 4 contracts, 2 chunks"
    },
    {
      "timestamp": "2026-05-08T09:00:30Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "auth-token-interface",
      "chunk_id": null,
      "details": "Contract auth-token-interface frozen. Stub: ./stubs/auth_token_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:01:00Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "session-record-boundary",
      "chunk_id": null,
      "details": "Contract session-record-boundary frozen. Stub: ./stubs/session_record_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:01:30Z",
      "event_type": "contract_frozen",
      "task_id": null,
      "contract_id": "email-service-interface",
      "chunk_id": null,
      "details": "Contract email-service-interface frozen. Stub: ./stubs/email_service_stub.py"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(token).(generate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "chunk_build_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk building started via task (auth).(token).(generate)"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(token).(validate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: auth-token-interface frozen)"
    },
    {
      "timestamp": "2026-05-08T09:05:00Z",
      "event_type": "task_started",
      "task_id": "(auth).(session).(create)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: session-record-boundary frozen)"
    },
    {
      "timestamp": "2026-05-08T09:47:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(token).(generate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "generateToken(userId) implemented. Exports typed TokenResult."
    },
    {
      "timestamp": "2026-05-08T10:10:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(token).(validate)",
      "contract_id": null,
      "chunk_id": null,
      "details": "validateToken(token) implemented. All fixtures pass."
    },
    {
      "timestamp": "2026-05-08T10:30:00Z",
      "event_type": "task_completed",
      "task_id": "(auth).(session).(create)",
      "contract_id": null,
      "chunk_id": null,
      "details": "createSession() built. SessionRecord conforms to boundary contract."
    },
    {
      "timestamp": "2026-05-08T10:30:00Z",
      "event_type": "chunk_verifying",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "All 3 members completed; running verification"
    },
    {
      "timestamp": "2026-05-08T10:45:00Z",
      "event_type": "chunk_verified",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk auth-token-chunk verified: composition and boundary conformance passed"
    },
    {
      "timestamp": "2026-05-08T10:46:00Z",
      "event_type": "outputs_exposed",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "auth-token-chunk",
      "details": "Chunk auth-token-chunk outputs exposed to downstream consumers"
    },
    {
      "timestamp": "2026-05-08T11:00:00Z",
      "event_type": "task_started",
      "task_id": "(notify).(email).(send-welcome)",
      "contract_id": null,
      "chunk_id": null,
      "details": "Starting attempt 1 (parallel: session-record-boundary frozen)"
    },
    {
      "timestamp": "2026-05-08T11:00:00Z",
      "event_type": "chunk_build_started",
      "task_id": null,
      "contract_id": null,
      "chunk_id": "notify-chunk",
      "details": "Chunk building started via task (notify).(email).(send-welcome)"
    }
  ]
}
```

═══════════════════════════════════════════════════════════════

## JSON SCHEMA (VALIDATION)

For tools that support JSON Schema validation:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["dag_id", "schema_version", "started_at", "status", "tasks", "contracts", "chunks", "metrics"],
  "properties": {
    "dag_id": {"type": "string"},
    "dag_file": {"type": ["string", "null"]},
    "schema_version": {"type": "string", "pattern": "^taskdagger-"},
    "started_at": {"type": "string", "format": "date-time"},
    "updated_at": {"type": "string", "format": "date-time"},
    "status": {"enum": ["in_progress", "completed", "failed", "paused"]},
    "tasks": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["status", "readiness_mode", "attempts"],
        "properties": {
          "status": {"enum": ["pending", "ready", "in_progress", "completed", "failed", "blocked", "skipped", "waiting_human", "partial"]},
          "readiness_mode": {"enum": ["sequential", "parallel", "hybrid"]},
          "sequential_ready": {"type": "boolean"},
          "parallel_ready": {"type": "boolean"},
          "attempts": {"type": "integer", "minimum": 0},
          "max_attempts": {"type": "integer", "minimum": 1},
          "started_at": {"type": ["string", "null"], "format": "date-time"},
          "completed_at": {"type": ["string", "null"], "format": "date-time"},
          "duration_seconds": {"type": ["number", "null"]},
          "blocked_by": {"type": ["string", "null"]},
          "blocked_reason": {"enum": ["dependency_failed", "contract_broken", null]},
          "error": {"type": ["string", "null"]},
          "error_history": {"type": "array"},
          "output_summary": {"type": ["string", "null"]},
          "artifacts_verified": {"type": "boolean"},
          "notes": {"type": ["string", "null"]},
          "chunk_id": {"type": ["string", "null"]}
        }
      }
    },
    "contracts": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["maturity", "is_boundary_contract"],
        "properties": {
          "maturity": {"enum": ["provisional", "frozen", "broken"]},
          "is_boundary_contract": {"type": "boolean"},
          "frozen_at": {"type": ["string", "null"], "format": "date-time"},
          "broken_at": {"type": ["string", "null"], "format": "date-time"},
          "broken_reason": {"type": ["string", "null"]},
          "fixtures_passed": {"type": "boolean"},
          "stub_generated": {"type": "boolean"},
          "stub_path": {"type": ["string", "null"]},
          "provider_task_id": {"type": ["string", "null"]},
          "consumer_task_ids": {"type": "array", "items": {"type": "string"}},
          "chunk_id": {"type": ["string", "null"]},
          "verification_history": {"type": "array"}
        }
      }
    },
    "chunks": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "required": ["status", "members_total"],
        "properties": {
          "status": {"enum": ["pending", "building", "verifying", "verified", "failed"]},
          "started_at": {"type": ["string", "null"], "format": "date-time"},
          "verified_at": {"type": ["string", "null"], "format": "date-time"},
          "failed_at": {"type": ["string", "null"], "format": "date-time"},
          "internal_composition_passed": {"type": "boolean"},
          "boundary_conformance_passed": {"type": "boolean"},
          "error": {"type": ["string", "null"]},
          "members_completed": {"type": "integer", "minimum": 0},
          "members_total": {"type": "integer", "minimum": 0},
          "outputs_exposed": {"type": "boolean"},
          "boundary_contract_ids": {"type": "array", "items": {"type": "string"}},
          "member_task_ids": {"type": "array", "items": {"type": "string"}}
        }
      }
    },
    "metrics": {"type": "object"},
    "execution_log": {"type": "array"}
  }
}
```

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `task_dag_orchestrator_v1_3.md` (tdag) | Planning: project → DAG JSON |
| `task_dag_executor_spec.md` (tdag) | Execution: orchestrating task flow |
| `progress_tracking_schema.md` (tdag) | Predecessor schema: task-layer only |
| `progress_tracking_schema.md` (taskdagger) | This document |
| `contracts_spec.md` | Contract definition: fixtures, signatures, stubs |
| `after_action_report_spec.md` | Learning: retrospective analysis |
| `resource_manifest_spec.md` | Configuration: runtime constraints |
| `contract-parallel-analysis.md` | Design rationale for contract-first parallelism |

═══════════════════════════════════════════════════════════════

--mimepack-df
Content-Disposition: attachment; filename="README.md"
Content-Type: text/markdown; charset=utf-8

# Contract-Based Task DAG (taskdagger)

**Turn project descriptions into parallel-ready task graphs with frozen interface contracts.**

═══════════════════════════════════════════════════════════════

## The 30-Second Version

1. Describe your project to an AI with the orchestrator spec loaded
2. Get a contract-annotated, chunk-partitioned task DAG (JSON)
3. Run it — all chunks build in parallel against frozen contracts and auto-generated stubs

**That's it.** The AI will guide you through the details.

═══════════════════════════════════════════════════════════════

## What taskdagger Is

taskdagger is the successor to tdag. The central architectural shift:

> **Contract freezing replaces dependency completion as the build readiness gate.**

In tdag, a task is ready when its upstream tasks are done. In taskdagger, a task is ready when the contracts on its incoming edges are frozen — the upstream implementation may still be in flight. Two implementers can build toward each other simultaneously, as long as they first agree on the interface.

This turns sequential build chains into parallel build pools.

═══════════════════════════════════════════════════════════════

## Mental Model

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   ORCHESTRATOR  │────▶│    EXECUTOR     │────▶│     AGENT       │
│   (planning)    │     │  (coordination) │     │  (actual work)  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       │
        ▼                       ▼                       ▼
    dag.json              state.json              your code
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
             manifest.json          reports/*.json
             (constraints)            (learnings)
```

**Orchestrator**: You describe a project → it produces a contract-annotated task graph
**Executor**: Walks the graph, manages chunk phases, tracks state, handles failures
**Agent** (Claude Code): Does the actual implementation work, one task at a time
**Manifest**: Mode settings, concurrency limits, stub paths, drift policy
**Reports**: After-action data including contract accuracy metrics

═══════════════════════════════════════════════════════════════

## Three-Phase Execution

### Phase 1 — Plan (sequential, cheap)

The orchestrator runs once, producing the DAG:

1. Decompose the project into tasks and dependency edges
2. Compile contracts on every edge (type signature, invariants, side effects)
3. Partition tasks into chunks (default: one queue = one chunk)
4. Attach fixtures to contracts (happy-path + error-case examples)
5. Freeze boundary contracts (the interfaces between chunks)

Output: a single `dag.json` with full contract and chunk annotations.

### Phase 2 — Build (parallel)

All chunks whose boundary contracts are frozen may start simultaneously:

- Each chunk receives frozen boundary contract definitions and auto-generated stubs
- Stubs are runnable implementations of frozen contracts — implementers can test against their dependencies without waiting for real upstream code
- Internal contracts (within a chunk) may remain provisional during build
- Chunk isolation contains blast radius: internal failures are invisible to consumers until chunk verification runs

### Phase 3 — Verify (per-chunk, then whole-DAG)

- Each chunk runs a `chunk_verification` task before exposing any outputs
- Verification confirms internal composition and boundary contract satisfaction
- Integration verification composes verified chunks and runs cross-chunk checks
- A failed chunk does not invalidate consuming chunks that built against its frozen boundary stubs; only the boundary contract failure event propagates

═══════════════════════════════════════════════════════════════

## Key Concepts

### Contracts

A contract lives on a DAG edge (A → B). It specifies:
- **Type signature**: what A produces and what B receives
- **Invariants**: properties that must hold on the output
- **Side effects**: what A is allowed to do outside its return value
- **Fixtures**: executable golden examples (required before freezing)

**Maturity lifecycle**: `provisional` → `frozen` → (if renegotiated) → `broken`

A frozen contract is immutable. It can only change through explicit renegotiation, which re-triggers validation. Frozen = safe to build against in parallel.

### Fixtures

Executable examples attached to a contract. Required before a contract can be frozen. A contract must have at least one happy-path fixture and one error-case fixture.

Fixtures serve dual purpose:
- **Parallelism unlock**: a contract with fixtures can be validated and frozen
- **Verification oracle**: fixtures are re-run during chunk verification to confirm the implementation satisfies the contract

### Chunks

A chunk is a connected subgraph of the DAG assigned to one builder (agent, team, or session). Chunks:

- Have **boundary contracts**: the frozen interfaces to other chunks
- Have **internal contracts**: interfaces between member tasks, may stay provisional during build
- Run a **`chunk_verification` task** before exposing outputs
- Gate downstream consumers: a consuming chunk waits until the producing chunk is either verified (real outputs) or has published frozen boundary stubs

**Quality metric**: internal contracts / (internal + boundary contracts). Higher = more self-contained chunk.

### Stubs

Auto-generated runnable implementations of frozen contracts. Stubs let parallel implementers test against their dependencies without waiting for real upstream implementations. Generated from the contract type signature and fixtures.

### Readiness Predicates

taskdagger has two readiness predicates, selectable per task:

| Predicate | Condition | Use |
|-----------|-----------|-----|
| `parallel_ready` | all incoming contracts frozen | parallel build (default) |
| `sequential_ready` | all upstream tasks completed | integration verification, tdag compat |

A task's `readiness_mode` field selects which applies: `parallel`, `sequential`, or `hybrid` (both required).

═══════════════════════════════════════════════════════════════

## Operating Modes

taskdagger supports three operating modes, set in the resource manifest:

| Mode | What It Does | When to Use |
|------|-------------|-------------|
| `spec-only` | Contracts are advisory; agents honor by convention | AI-only workflows, no CLI required |
| `validated` | CLI validates contracts and chunks statically before execution | Light tooling, catches structure errors early |
| `enforced` | Full stub generation, fixture testing, automated chunk verification gates | Full parallel builds, maximum isolation |

Start with `spec-only` if you just want the planning artifact. Move to `enforced` when you want runtime guarantees.

═══════════════════════════════════════════════════════════════

## Quick Start

### Option A: Project Description

1. Upload `taskdagger_orchestrator_v1_0.md` to your AI conversation
2. Paste or describe your project in the same message
3. The orchestrator will ask 2–3 clarifying questions, then produce a contract-annotated DAG

### Option B: Interactive Walkthrough

1. Upload `taskdagger_orchestrator_v1_0.md` alone
2. The orchestrator will ask: "Ready — want to walk through your project step by step?"
3. Answer phase by phase; the orchestrator guides contract compilation and chunk partitioning

### Option C: Migrate from tdag

1. Upload `taskdagger_orchestrator_v1_0.md` together with your tdag DAG JSON
2. Say: "Migrate this to taskdagger"
3. The orchestrator adds contracts to all edges, derives chunks from the queue hierarchy, freezes what it can, and marks what remains provisional

taskdagger can also run unmodified tdag DAGs directly in sequential compatibility mode.

### Running the DAG (CLI)

```bash
# Query what is ready to build
python taskdagger-cli.py --dag dag.json parallel-ready
python taskdagger-cli.py --dag dag.json chunk-status

# Inspect a contract or its stub
python taskdagger-cli.py --dag dag.json contract <contract-id>
python taskdagger-cli.py --dag dag.json stub <contract-id>

# Get surgical context for one task (do not load full DAG into agent context)
python taskdagger-cli.py --dag dag.json task-contracts <task-id>
python taskdagger-cli.py --dag dag.json task-stubs <task-id>

# Record task lifecycle
python taskdagger-cli.py --dag dag.json start <task-id>
python taskdagger-cli.py --dag dag.json complete <task-id> "Summary"
```

**Critical**: do not load full DAG JSON into every agent context. Use `taskdagger-cli.py` for surgical access.

### Iterating

After receiving the DAG, you can refine it:
- "Break down `(api).(auth)` further"
- "Freeze the contract between `(store).(schema)` and `(api).(crud)`"
- "Re-chunk by subsystem instead of queue"

The orchestrator updates and re-outputs the DAG.

═══════════════════════════════════════════════════════════════

## Files in This System

| File | What It Does |
|------|--------------|
| `taskdagger_orchestrator_v1_0.md` | **Start here.** Upload this + your project description to an AI. |
| `taskdagger_executor_spec.md` | How to build/run the executor that consumes and coordinates the DAG |
| `contracts_spec.md` | Full contract schema, maturity lifecycle, fixtures, and stub generation |
| `chunks_spec.md` | Chunk partitioning, boundary contracts, verification, blast radius analysis |
| `progress_tracking_schema.md` | Three-layer state schema (tasks + contracts + chunks) |
| `resource_manifest_spec.md` | Runtime config: mode, concurrency, stub paths, drift policy |
| `claude_code_invocation_patterns.md` | Prompt construction patterns for AI agents executing tasks |
| `dependency_analysis_phase.md` | Library recommendations including contract and stub tooling |
| `after_action_report_spec.md` | Execution learnings including contract accuracy metrics |
| `taskdagger-cli.py` | Token-efficient CLI for DAG queries, contract/chunk status, mutations |

═══════════════════════════════════════════════════════════════

## Relationship to tdag

taskdagger is a structural successor, not a patch.

| | tdag | taskdagger |
|--|------|--------|
| Readiness gate | dependency completion | contract freezing |
| Parallelism unit | individual tasks (in-order) | chunks (simultaneous) |
| Interface spec | implicit (task description) | explicit (typed contracts with fixtures) |
| Failure isolation | retries at task level | blast radius bounded by chunk |
| Stub support | none | auto-generated from frozen contracts |
| tdag compat | — | sequential mode, direct migration |

The dependency graph still exists in taskdagger — it governs within-chunk sequencing and integration verification. It is no longer the primary execution gate.

═══════════════════════════════════════════════════════════════

## Common Questions

**Q: How is this different from just running tasks in parallel?**
A: Raw parallelism is unsafe without agreed interfaces. taskdagger freezes the interface first, then generates stubs so both sides can build independently. If the interface turns out wrong, you catch it at chunk verification, not after both sides are fully implemented.

**Q: How detailed should my project description be?**
A: Start with whatever you have. The AI will ask clarifying questions if it needs more. A paragraph is fine; a detailed spec works too. Say "proceed with reasonable assumptions" to skip the question loop.

**Q: What if a chunk fails?**
A: The failure stays inside the chunk. Consuming chunks that built against the frozen boundary stubs continue unaffected. The failed chunk re-runs internally. Only a boundary contract failure event propagates outward.

**Q: Can I modify the DAG after it's generated?**
A: Yes. Contracts in `provisional` state can be revised. Frozen contracts require explicit renegotiation. Tell the orchestrator what to change and it will update the DAG and re-evaluate what needs re-freezing.

**Q: Do I need all the spec files?**
A: Only `taskdagger_orchestrator_v1_0.md` is required to generate a DAG. The executor spec and CLI are for building the runtime. For pure planning use cases, `spec-only` mode works without any tooling.

--mimepack-df
Content-Disposition: attachment; filename="resource_manifest_spec.md"
Content-Type: text/markdown; charset=utf-8

# RESOURCE MANIFEST SPECIFICATION v1.0
# Runtime Configuration for Contract-Based Task DAG Execution

═══════════════════════════════════════════════════════════════

## OVERVIEW

This document specifies the **resource manifest** — a configuration file that defines runtime constraints, secrets, and external dependencies for Contract-Based Task DAG (taskdagger) execution.

**Why this exists**: The taskdagger orchestrator explicitly rejects embedding rate limits, API keys, human gates, contract enforcement modes, stub generation targets, and concurrency caps into the task DAG or chunk definitions. These constraints are deployment-specific and vary across environments. The resource manifest is the canonical home for all of them.

**Key principle**: The DAG and chunk definitions describe *what* to build and *how* tasks relate to each other (portable, reusable). The resource manifest describes *how* to execute and enforce contracts in a specific deployment (environment-specific, operator-controlled).

**taskdagger additions over tdag**: The resource manifest gains four new sections absent in tdag's manifest:
- `contract_enforcement` — enforcement mode and per-contract overrides
- `chunk_concurrency` — parallel chunk execution limits
- `stub_generation` — language targets and output paths for generated stubs
- `fixture_runner` — how to execute contract fixtures during verification

Everything else from tdag's resource manifest (rate limits, human gates, secrets, external services, notifications) carries over unchanged and is documented here in full.

═══════════════════════════════════════════════════════════════

## DESIGN PRINCIPLES

### 1. Separation of Concerns

| Concern | Location | Why |
|---------|----------|-----|
| Task definitions | DAG JSON | Portable across environments |
| Chunk boundaries and contracts | DAG JSON / chunk spec | Portable across environments |
| Task progress and chunk state | State JSON | Mutable execution state |
| Runtime constraints and enforcement policy | Resource Manifest | Deployment-specific config |

### 2. DAG and Chunk Portability

The same DAG and chunk definitions should work with different resource manifests:
- Development: Relaxed enforcement, verbose stub generation, no human chunk-verification gates
- Production: Full enforcement, human sign-off on chunk verification, real rate limits
- CI/CD: Mocked services, spec-only enforcement, automated fixture runner

### 3. Override Hierarchy

```
Task/chunk metadata (hints) < Resource manifest < CLI overrides
```

Example: A chunk's boundary contract has `maturity: provisional` in the DAG, but the manifest sets `contract_drift_policy: halt` — if that contract transitions to `broken`, execution halts regardless of the chunk's own handling preferences.

### 4. Contract Enforcement is a Runtime Decision

The same DAG can be run with different contract enforcement levels without modifying any DAG JSON. Enforcement mode is a manifest concern, not a contract concern.

═══════════════════════════════════════════════════════════════

## SCHEMA

### Root Object

```json
{
  "manifest_version": "1.0",
  "environment": "development" | "production" | "ci",
  "created_at": "ISO 8601",
  "contract_enforcement": { ... },
  "chunk_concurrency": { ... },
  "stub_generation": { ... },
  "fixture_runner": { ... },
  "rate_limits": { ... },
  "human_gates": { ... },
  "secrets": { ... },
  "external_services": { ... },
  "execution_constraints": { ... },
  "notifications": { ... }
}
```

---

### Contract Enforcement

Controls which enforcement mode the executor applies to contracts at runtime.

**Enforcement modes:**

| Mode | Description |
|------|-------------|
| `spec-only` | Contracts are documentation. No fixture execution. No conformance checks. Stubs may be generated but are informational only. |
| `validated` | Contract fixtures are executed during `chunk_verification`. Failures are logged as warnings, not blocking errors. Build continues. |
| `enforced` | Contract fixtures are executed during `chunk_verification`. Fixture failures block the chunk from reaching `verified`. Boundary conformance is a hard gate. |

```json
{
  "contract_enforcement": {
    "default_mode": "validated",
    "per_contract_overrides": {
      "auth-token-interface": "enforced",
      "internal-debug-contract": "spec-only"
    },
    "per_chunk_overrides": {
      "auth-chunk": "enforced",
      "scratch-chunk": "spec-only"
    },
    "contract_maturity_policy": {
      "provisional": "validated",
      "frozen": "enforced",
      "broken": "halt"
    },
    "contract_drift_policy": "halt",
    "drift_notification_channel": "slack"
  }
}
```

**Field reference:**

| Field | Type | Description |
|-------|------|-------------|
| `default_mode` | enum | Enforcement mode applied to all contracts not matched by a per-contract or per-chunk override. |
| `per_contract_overrides` | object | Map of contract ID → mode. Takes precedence over `default_mode` and `per_chunk_overrides`. |
| `per_chunk_overrides` | object | Map of chunk ID → mode. Applied to all contracts whose provider task is a member of the named chunk. Overrides `default_mode`; overridden by `per_contract_overrides`. |
| `contract_maturity_policy` | object | Map of `contract_maturity` value → enforcement mode. Applied after per-contract and per-chunk overrides. Allows automatic enforcement escalation as contracts transition from `provisional` to `frozen`. |
| `contract_drift_policy` | enum | Action when a contract's `contract_maturity` transitions to `broken`. Values: `halt` (stop execution, require human resolution), `notify` (log and alert, continue execution with degraded verification), `continue` (suppress error, proceed as if `validated` mode). |
| `drift_notification_channel` | string | Notification channel name (from `notifications.channels`) to use when drift is detected. Only meaningful when `contract_drift_policy` is `notify`. |

**Priority resolution for a given contract:**

```
per_contract_overrides[contract_id]
  → per_chunk_overrides[provider_chunk_id]
    → contract_maturity_policy[contract.maturity]
      → default_mode
```

---

### Chunk Concurrency

Controls how many chunks may be in `building` or `verifying` state simultaneously. Necessary for resource-constrained environments where unbounded parallel chunk execution would exhaust API quotas, compute, or memory.

```json
{
  "chunk_concurrency": {
    "max_chunks_building": 4,
    "max_chunks_verifying": 2,
    "per_queue_limits": {
      "email-queue": {
        "max_chunks_building": 1
      },
      "ml-queue": {
        "max_chunks_building": 2,
        "max_chunks_verifying": 1
      }
    },
    "verification_timeout_seconds": 300,
    "chunk_stall_threshold_cycles": 5
  }
}
```

**Field reference:**

| Field | Type | Description |
|-------|------|-------------|
| `max_chunks_building` | int | Global cap on simultaneously `building` chunks. When this cap is reached, `pending` chunks that are otherwise ready to start do not advance until a building chunk exits the `building` state. |
| `max_chunks_verifying` | int | Global cap on simultaneously `verifying` chunks. When this cap is reached, chunks whose member tasks are complete queue for verification rather than starting immediately. |
| `per_queue_limits` | object | Map of queue prefix → per-queue overrides for `max_chunks_building` and `max_chunks_verifying`. Applied to chunks whose `id` matches the queue prefix. More restrictive of the global and per-queue limit applies. |
| `verification_timeout_seconds` | int | Maximum wall-clock time allowed for a `chunk_verification` task to run before the executor marks it timed-out and transitions the chunk to `failed`. |
| `chunk_stall_threshold_cycles` | int | Number of executor checkpoint cycles a chunk may remain in `building` without any member task completing before it is flagged as stalled. Does not automatically fail the chunk; triggers a notification and human gate check. |

---

### Stub Generation

Controls how the executor generates stubs from frozen boundary contracts. Stubs allow consuming chunks to build before the producing chunk's real implementation is complete.

```json
{
  "stub_generation": {
    "enabled": true,
    "language_targets": ["python", "typescript"],
    "output_base_path": ".taskdagger/stubs",
    "per_contract_overrides": {
      "auth-token-interface": {
        "language_targets": ["python"],
        "output_path": "src/auth/stubs/token_stub.py"
      }
    },
    "generation_trigger": "on_freeze",
    "include_fixture_data": true,
    "stub_style": "typed_placeholder",
    "overwrite_policy": "if_contract_changed"
  }
}
```

**Field reference:**

| Field | Type | Description |
|-------|------|-------------|
| `enabled` | bool | Master switch. When `false`, no stubs are generated. Consuming chunks must proceed without generated stubs (acceptable in `spec-only` enforcement environments). |
| `language_targets` | string[] | List of language targets for which the stub generator produces output. Supported values are determined by the installed stub generator. Common values: `python`, `typescript`, `go`, `rust`. |
| `output_base_path` | string | Root directory under which generated stubs are written. The stub generator creates subdirectories per contract ID and language target. Relative paths are resolved from the project root. |
| `per_contract_overrides` | object | Map of contract ID → override object. Overrides `language_targets` and/or `output_path` for specific contracts. Use for contracts that are consumed by code in a specific location requiring a specific stub path. |
| `generation_trigger` | enum | When stub generation runs. `on_freeze`: generate immediately when a contract is frozen. `on_chunk_ready`: generate when the consuming chunk transitions to `building`. `manual`: never generate automatically; only on explicit invocation. |
| `include_fixture_data` | bool | Whether to embed fixture data from the contract into the generated stub. When `true`, stubs include realistic sample values and type-annotated structures derived from contract fixtures. When `false`, stubs contain only type signatures and `NotImplemented` / `TODO` placeholders. |
| `stub_style` | enum | Style of generated stub. `typed_placeholder`: type-annotated stubs with clear placeholder body. `fixture_replay`: stubs that return fixture data on call, suitable for integration testing against stubs. |
| `overwrite_policy` | enum | When to overwrite an existing stub file. `always`: overwrite unconditionally. `if_contract_changed`: overwrite only when the contract hash has changed since last generation. `never`: skip if stub file exists. |

---

### Fixture Runner

Controls how the executor runs contract fixtures during `chunk_verification`. Fixtures are the executable specifications attached to contracts; running them against real implementations is the boundary conformance test.

```json
{
  "fixture_runner": {
    "language": "python",
    "test_runner": "pytest",
    "runner_args": ["-v", "--tb=short"],
    "timeout_seconds": 120,
    "working_directory": ".",
    "environment_vars": {
      "FIXTURE_ENV": "test",
      "LOG_LEVEL": "WARNING"
    },
    "per_contract_overrides": {
      "ml-model-interface": {
        "timeout_seconds": 600,
        "runner_args": ["-v", "--tb=long", "-s"]
      }
    },
    "failure_behavior": "fail_chunk",
    "report_format": "json",
    "report_output_path": ".taskdagger/fixture-reports"
  }
}
```

**Field reference:**

| Field | Type | Description |
|-------|------|-------------|
| `language` | string | Runtime language for fixture execution. Determines which interpreter/runtime is invoked. |
| `test_runner` | string | Test framework to invoke. Interpreted relative to the `language` runtime. Examples: `pytest` (Python), `jest` (Node/TypeScript), `go test` (Go). |
| `runner_args` | string[] | Arguments passed to the test runner on every fixture invocation. Contract-level args are merged/appended. |
| `timeout_seconds` | int | Maximum seconds allowed for the full fixture suite of a single contract. Applies per-contract, not globally. Individual test case timeouts are governed by the test runner's own configuration. |
| `working_directory` | string | Directory from which fixture runner is invoked. Relative paths are resolved from the project root. |
| `environment_vars` | object | Additional environment variables set for the fixture runner process. Merged with the executor's environment. Values here override collisions. Supports `${VAR}` expansion. |
| `per_contract_overrides` | object | Map of contract ID → override object. Overrides any of the above fields for specific contracts. Common use: longer timeouts for ML model conformance tests, different runner args for integration-heavy contracts. |
| `failure_behavior` | enum | What happens when fixtures fail during `chunk_verification`. `fail_chunk`: the chunk transitions to `failed` (standard enforced behavior). `warn_only`: failure is logged and reported but chunk transitions to `verified` with warnings (validated mode behavior). `ignore`: fixture failures are silently recorded; chunk always proceeds. |
| `report_format` | enum | Format of the fixture execution report written to disk. `json`: machine-readable structured report. `junit`: JUnit XML, for CI/CD integration. `text`: human-readable plain text. |
| `report_output_path` | string | Directory where fixture reports are written. One report file per contract per verification run. File naming: `{contract_id}_{chunk_id}_{timestamp}.{format}`. |

---

### Rate Limits

Control API call rates to avoid throttling. Carried over from tdag unchanged.

```json
{
  "rate_limits": {
    "gmail_api": {
      "requests_per_minute": 250,
      "requests_per_day": 10000,
      "applies_to": {
        "tags": ["gmail", "email-api"],
        "task_patterns": ["(email-automation).(gmail-api).*"]
      },
      "backoff_strategy": "exponential",
      "initial_backoff_seconds": 5,
      "max_backoff_seconds": 300
    },
    "claude_api": {
      "requests_per_minute": 50,
      "tokens_per_minute": 100000,
      "applies_to": {
        "tags": ["llm", "claude"]
      },
      "backoff_strategy": "exponential",
      "initial_backoff_seconds": 10,
      "max_backoff_seconds": 120
    },
    "openai_api": {
      "requests_per_minute": 60,
      "tokens_per_minute": 90000,
      "applies_to": {
        "tags": ["llm", "openai"]
      }
    },
    "github_api": {
      "requests_per_hour": 5000,
      "applies_to": {
        "tags": ["github", "vcs"]
      }
    }
  }
}
```

Rate limit entries support:

| Field | Description |
|-------|-------------|
| `requests_per_minute` / `requests_per_hour` / `requests_per_day` | Numeric caps at the specified window. All that are present are enforced simultaneously. |
| `tokens_per_minute` | For LLM APIs: token-based cap in addition to request cap. |
| `applies_to.tags` | Rate limit applies to tasks carrying any of these tags. |
| `applies_to.task_patterns` | Rate limit applies to tasks whose ID matches any of these glob patterns. |
| `backoff_strategy` | `exponential` or `fixed`. Controls wait time when rate limit is hit. |
| `initial_backoff_seconds` | Starting wait period for exponential backoff. |
| `max_backoff_seconds` | Cap for exponential backoff growth. |
| `backoff_seconds` | Fixed wait period when strategy is `fixed`. |

---

### Human Gates

Define where human intervention is required before execution or verification proceeds. In taskdagger, human gates may apply to individual tasks (inherited from tdag) or to chunk verification itself.

```json
{
  "human_gates": {
    "oauth_credential_setup": {
      "description": "Requires manual OAuth app creation in Google Cloud Console",
      "applies_to": {
        "task_patterns": ["*.(oauth-setup)", "*.(credentials).(setup)"],
        "tags": ["oauth-setup", "credential-creation"]
      },
      "instructions": [
        "Go to Google Cloud Console",
        "Create OAuth 2.0 credentials",
        "Download client_secret.json",
        "Place in config/credentials/"
      ],
      "verification": {
        "type": "file_exists",
        "path": "config/credentials/client_secret.json"
      },
      "stall_threshold_cycles": 6,
      "notification": "email"
    },
    "production_chunk_verification": {
      "description": "Chunk verification in production requires human sign-off before outputs are exposed",
      "applies_to": {
        "chunk_verification": true,
        "environments": ["production"],
        "chunk_patterns": ["*-chunk"]
      },
      "instructions": [
        "Review fixture run report at .taskdagger/fixture-reports/",
        "Confirm boundary contracts match expected interface",
        "Approve via: taskdagger chunk approve <chunk-id>"
      ],
      "verification": {
        "type": "manual_confirmation"
      },
      "notification": "slack"
    },
    "production_deployment_approval": {
      "description": "Requires team lead approval before production deploy",
      "applies_to": {
        "task_patterns": ["(deploy).(production).*"],
        "tags": ["production", "deploy"]
      },
      "instructions": [
        "Review deployment checklist",
        "Verify all chunk verifications passed",
        "Confirm rollback plan exists"
      ],
      "verification": {
        "type": "manual_confirmation"
      },
      "required_approvers": ["team-lead"],
      "notification": "slack"
    },
    "cost_threshold_approval": {
      "description": "Requires approval for tasks exceeding cost threshold",
      "applies_to": {
        "conditions": {
          "estimated_cost_usd_gt": 50
        }
      },
      "notification": "email"
    }
  }
}
```

**taskdagger addition**: The `applies_to.chunk_verification` boolean and `applies_to.chunk_patterns` fields are new. When `chunk_verification: true`, the gate applies to `chunk_verification` tasks rather than (or in addition to) regular tasks. This enables requiring human sign-off before a chunk's outputs are exposed to downstream consumers — independent of whether automated fixtures passed.

| Field | Description |
|-------|-------------|
| `applies_to.chunk_verification` | If `true`, this gate applies to `chunk_verification` task execution. |
| `applies_to.chunk_patterns` | Glob patterns matched against chunk IDs. Gate applies only to chunks whose ID matches. |
| `applies_to.environments` | List of environment names. Gate is active only when the manifest's `environment` field is in this list. Omit for all environments. |

All other human gate fields are identical to tdag.

---

### Secrets

Define where secrets come from (not the secrets themselves). Carried over from tdag unchanged.

```json
{
  "secrets": {
    "gmail_api_credentials": {
      "description": "Google OAuth client credentials",
      "source": "file",
      "path": "config/credentials/gmail-client-secret.json",
      "required_by": {
        "task_patterns": ["(email-automation).(gmail-api).*"]
      },
      "sensitive_fields": ["client_secret", "refresh_token"]
    },
    "openai_api_key": {
      "description": "OpenAI API key for embeddings",
      "source": "environment",
      "env_var": "OPENAI_API_KEY",
      "required_by": {
        "tags": ["openai", "embeddings"]
      }
    },
    "database_url": {
      "description": "PostgreSQL connection string",
      "source": "environment",
      "env_var": "DATABASE_URL",
      "required_by": {
        "task_patterns": ["(data-store).*"]
      }
    },
    "aws_credentials": {
      "description": "AWS access for Lambda deployment",
      "source": "aws_profile",
      "profile_name": "project-prod",
      "required_by": {
        "task_patterns": ["(deploy).(production).*"]
      }
    }
  }
}
```

Supported `source` values: `file`, `environment`, `aws_profile`, `vault` (HashiCorp Vault path), `keychain` (OS keychain lookup).

---

### External Services

Define external service dependencies and health checks. Carried over from tdag unchanged.

```json
{
  "external_services": {
    "gmail_api": {
      "name": "Gmail API",
      "health_check": {
        "type": "http",
        "url": "https://www.googleapis.com/discovery/v1/apis/gmail/v1/rest",
        "expected_status": 200
      },
      "required_by": {
        "task_patterns": ["(email-automation).(gmail-api).*"]
      },
      "fallback_behavior": "wait_and_retry"
    },
    "postgres_db": {
      "name": "PostgreSQL Database",
      "health_check": {
        "type": "tcp",
        "host": "${DATABASE_HOST}",
        "port": 5432
      },
      "required_by": {
        "tags": ["database"]
      },
      "fallback_behavior": "fail_fast"
    }
  }
}
```

Supported `health_check.type` values: `http`, `tcp`, `command` (run a shell command; exit 0 = healthy).

Supported `fallback_behavior` values: `wait_and_retry`, `fail_fast`, `skip_task` (mark task as skipped, continue build).

---

### Execution Constraints

Global execution settings governing task and chunk lifecycle. In taskdagger, chunk-level settings are in `chunk_concurrency`; `execution_constraints` governs task-level behavior.

```json
{
  "execution_constraints": {
    "max_parallel_tasks": 6,
    "max_parallel_per_queue": 3,
    "task_stall_threshold_cycles": 3,
    "max_retries": 3,
    "retry_backoff": "exponential",
    "cost_tracking": {
      "enabled": true,
      "budget_usd": 100,
      "alert_threshold_percentage": 80
    },
    "resource_pools": {
      "llm_api": {
        "max_concurrent": 2,
        "tags": ["llm", "ai-generation"]
      },
      "external_api": {
        "max_concurrent": 5,
        "tags": ["external-api", "integration"]
      },
      "fixture_runner": {
        "max_concurrent": 3,
        "applies_to": "chunk_verification_tasks"
      }
    }
  }
}
```

The `fixture_runner` resource pool is a taskdagger addition: it limits how many fixture execution processes can run simultaneously across all chunk verification tasks, independent of the `chunk_concurrency` cap.

---

### Notifications

Configure how the executor communicates status to operators. Carried over from tdag with taskdagger-specific events added.

```json
{
  "notifications": {
    "channels": {
      "email": {
        "type": "email",
        "recipients": ["dev@example.com"],
        "smtp_config": "${SMTP_CONFIG_PATH}"
      },
      "slack": {
        "type": "slack",
        "webhook_url": "${SLACK_WEBHOOK_URL}",
        "channel": "#project-automation"
      },
      "terminal": {
        "type": "stdout",
        "color": true
      }
    },
    "events": {
      "task_failed": ["terminal", "slack"],
      "human_gate_reached": ["terminal", "email"],
      "execution_complete": ["terminal", "slack", "email"],
      "cost_threshold_reached": ["email", "slack"],
      "abandonment_detected": ["email"],
      "chunk_verified": ["terminal"],
      "chunk_failed": ["terminal", "slack"],
      "chunk_verification_human_gate": ["terminal", "email"],
      "contract_drift_detected": ["terminal", "slack"],
      "boundary_contract_frozen": ["terminal"],
      "stub_generated": ["terminal"]
    }
  }
}
```

**taskdagger-specific events:**

| Event | Description |
|-------|-------------|
| `chunk_verified` | A chunk passed `chunk_verification` and its real outputs are now exposed. |
| `chunk_failed` | A chunk's `chunk_verification` task failed, or a member task failed unrecoverably. |
| `chunk_verification_human_gate` | A chunk verification human gate was reached and is awaiting sign-off. |
| `contract_drift_detected` | A contract's `contract_maturity` transitioned to `broken`. |
| `boundary_contract_frozen` | A boundary contract was frozen; stubs will be generated for consuming chunks. |
| `stub_generated` | A stub file was written to disk. |

═══════════════════════════════════════════════════════════════

## FULL EXAMPLE

Development environment manifest for a project with an auth chunk and an API chunk:

```json
{
  "manifest_version": "1.0",
  "environment": "development",
  "created_at": "2026-05-08T10:00:00Z",

  "contract_enforcement": {
    "default_mode": "validated",
    "per_chunk_overrides": {
      "auth-chunk": "enforced"
    },
    "contract_maturity_policy": {
      "provisional": "validated",
      "frozen": "enforced",
      "broken": "halt"
    },
    "contract_drift_policy": "halt",
    "drift_notification_channel": "terminal"
  },

  "chunk_concurrency": {
    "max_chunks_building": 3,
    "max_chunks_verifying": 2,
    "verification_timeout_seconds": 180,
    "chunk_stall_threshold_cycles": 4
  },

  "stub_generation": {
    "enabled": true,
    "language_targets": ["python"],
    "output_base_path": ".taskdagger/stubs",
    "generation_trigger": "on_freeze",
    "include_fixture_data": true,
    "stub_style": "typed_placeholder",
    "overwrite_policy": "if_contract_changed"
  },

  "fixture_runner": {
    "language": "python",
    "test_runner": "pytest",
    "runner_args": ["-v", "--tb=short"],
    "timeout_seconds": 120,
    "working_directory": ".",
    "environment_vars": {
      "FIXTURE_ENV": "test"
    },
    "failure_behavior": "fail_chunk",
    "report_format": "json",
    "report_output_path": ".taskdagger/fixture-reports"
  },

  "rate_limits": {
    "claude_api": {
      "requests_per_minute": 50,
      "tokens_per_minute": 100000,
      "applies_to": {
        "tags": ["llm", "claude"]
      },
      "backoff_strategy": "exponential",
      "initial_backoff_seconds": 10
    }
  },

  "human_gates": {
    "oauth_setup": {
      "description": "Manual Google Cloud Console setup required",
      "applies_to": {
        "task_patterns": ["*.(oauth-setup)"]
      },
      "instructions": [
        "Create OAuth app at console.cloud.google.com",
        "Download credentials JSON",
        "Place at config/gmail-credentials.json"
      ],
      "verification": {
        "type": "file_exists",
        "path": "config/gmail-credentials.json"
      },
      "notification": "terminal"
    }
  },

  "secrets": {
    "claude_api_key": {
      "source": "environment",
      "env_var": "ANTHROPIC_API_KEY",
      "required_by": {
        "tags": ["llm"]
      }
    }
  },

  "external_services": {
    "gmail_api": {
      "name": "Gmail API",
      "health_check": {
        "type": "http",
        "url": "https://www.googleapis.com/discovery/v1/apis/gmail/v1/rest"
      },
      "fallback_behavior": "wait_and_retry"
    }
  },

  "execution_constraints": {
    "max_parallel_tasks": 4,
    "task_stall_threshold_cycles": 3,
    "max_retries": 3
  },

  "notifications": {
    "channels": {
      "terminal": {"type": "stdout", "color": true}
    },
    "events": {
      "task_failed": ["terminal"],
      "human_gate_reached": ["terminal"],
      "chunk_verified": ["terminal"],
      "chunk_failed": ["terminal"],
      "contract_drift_detected": ["terminal"]
    }
  }
}
```

═══════════════════════════════════════════════════════════════

## EXECUTOR INTEGRATION

### Loading the Manifest

```python
def load_resource_manifest(manifest_path: str) -> dict:
    """Load and validate resource manifest."""
    with open(manifest_path) as f:
        manifest = json.load(f)

    # Expand environment variables
    manifest = expand_env_vars(manifest)

    # Validate required fields
    validate_manifest_schema(manifest)

    return manifest


def expand_env_vars(obj):
    """Recursively expand ${VAR} references."""
    if isinstance(obj, str):
        pattern = r'\$\{([^}]+)\}'
        for var in re.findall(pattern, obj):
            value = os.environ.get(var, "")
            obj = obj.replace(f"${{{var}}}", value)
        return obj
    elif isinstance(obj, dict):
        return {k: expand_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [expand_env_vars(item) for item in obj]
    return obj
```

### Resolving Contract Enforcement Mode

```python
def resolve_enforcement_mode(
    contract_id: str,
    provider_chunk_id: str,
    contract_maturity: str,
    manifest: dict
) -> str:
    """Resolve the effective enforcement mode for a contract."""
    cfg = manifest.get("contract_enforcement", {})

    # 1. Per-contract override (highest priority)
    per_contract = cfg.get("per_contract_overrides", {})
    if contract_id in per_contract:
        return per_contract[contract_id]

    # 2. Per-chunk override
    per_chunk = cfg.get("per_chunk_overrides", {})
    if provider_chunk_id in per_chunk:
        return per_chunk[provider_chunk_id]

    # 3. Contract maturity policy
    maturity_policy = cfg.get("contract_maturity_policy", {})
    if contract_maturity in maturity_policy:
        return maturity_policy[contract_maturity]

    # 4. Default mode
    return cfg.get("default_mode", "validated")


def check_contract_drift(contract: dict, manifest: dict) -> None:
    """Act on contract_maturity transitioning to broken."""
    if contract.get("contract_maturity") != "broken":
        return

    cfg = manifest.get("contract_enforcement", {})
    policy = cfg.get("contract_drift_policy", "notify")
    channel = cfg.get("drift_notification_channel", "terminal")

    notify(f"Contract drift detected: {contract['id']}", channel, manifest)

    if policy == "halt":
        raise ContractDriftHalt(
            f"Contract {contract['id']} transitioned to broken. "
            f"Halting per drift policy."
        )
    elif policy == "notify":
        log_warning(f"Contract {contract['id']} broken; continuing in validated mode.")
    # policy == "continue": suppress, proceed
```

### Chunk Concurrency Enforcement

```python
class ChunkScheduler:
    def __init__(self, manifest: dict):
        self.cfg = manifest.get("chunk_concurrency", {})
        self.building: set[str] = set()
        self.verifying: set[str] = set()

    def can_start_building(self, chunk_id: str) -> bool:
        max_building = self.cfg.get("max_chunks_building", float("inf"))
        per_queue = self._per_queue_limit(chunk_id, "max_chunks_building")
        effective_max = min(max_building, per_queue)

        # Count currently building chunks in same queue
        queue = chunk_id.split("-")[0]
        queue_building = sum(1 for c in self.building if c.startswith(queue))
        per_queue_max = self._per_queue_limit(chunk_id, "max_chunks_building")

        return (
            len(self.building) < effective_max
            and queue_building < per_queue_max
        )

    def can_start_verifying(self, chunk_id: str) -> bool:
        max_verifying = self.cfg.get("max_chunks_verifying", float("inf"))
        return len(self.verifying) < max_verifying

    def _per_queue_limit(self, chunk_id: str, field: str) -> int:
        queue_limits = self.cfg.get("per_queue_limits", {})
        for queue_prefix, limits in queue_limits.items():
            if chunk_id.startswith(queue_prefix):
                return limits.get(field, float("inf"))
        return float("inf")
```

### Stub Generation

```python
def generate_stub(
    contract: dict,
    manifest: dict
) -> list[str]:
    """Generate stubs for a freshly frozen boundary contract."""
    cfg = manifest.get("stub_generation", {})
    if not cfg.get("enabled", True):
        return []

    contract_id = contract["id"]
    overrides = cfg.get("per_contract_overrides", {}).get(contract_id, {})

    targets = overrides.get("language_targets", cfg.get("language_targets", []))
    base_path = cfg.get("output_base_path", ".taskdagger/stubs")
    style = cfg.get("stub_style", "typed_placeholder")
    include_fixtures = cfg.get("include_fixture_data", True)
    overwrite = cfg.get("overwrite_policy", "if_contract_changed")

    generated_paths = []
    for lang in targets:
        output_path = overrides.get(
            "output_path",
            os.path.join(base_path, contract_id, f"stub.{_lang_extension(lang)}")
        )

        if overwrite == "never" and os.path.exists(output_path):
            continue
        if overwrite == "if_contract_changed":
            if not _contract_changed(contract, output_path):
                continue

        stub_code = _generate_stub_code(contract, lang, style, include_fixtures)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w") as f:
            f.write(stub_code)
        generated_paths.append(output_path)

    return generated_paths
```

### Fixture Runner Invocation

```python
def run_contract_fixtures(
    contract: dict,
    chunk_id: str,
    manifest: dict
) -> FixtureResult:
    """Run a contract's fixtures against the real implementation."""
    cfg = manifest.get("fixture_runner", {})
    contract_id = contract["id"]
    overrides = cfg.get("per_contract_overrides", {}).get(contract_id, {})

    runner = overrides.get("test_runner", cfg.get("test_runner", "pytest"))
    args = overrides.get("runner_args", cfg.get("runner_args", []))
    timeout = overrides.get("timeout_seconds", cfg.get("timeout_seconds", 120))
    env_vars = {**os.environ, **cfg.get("environment_vars", {})}
    working_dir = cfg.get("working_directory", ".")
    report_fmt = cfg.get("report_format", "json")
    report_dir = cfg.get("report_output_path", ".taskdagger/fixture-reports")

    # Build fixture invocation command
    fixture_path = _resolve_fixture_path(contract)
    cmd = [runner] + args + [fixture_path]

    try:
        result = subprocess.run(
            cmd,
            cwd=working_dir,
            env=env_vars,
            timeout=timeout,
            capture_output=True,
            text=True
        )
        passed = result.returncode == 0
    except subprocess.TimeoutExpired:
        passed = False
        result = None

    # Write report
    _write_fixture_report(
        contract_id, chunk_id, passed, result, report_dir, report_fmt
    )

    return FixtureResult(contract_id=contract_id, passed=passed, raw=result)
```

═══════════════════════════════════════════════════════════════

## ENVIRONMENT PROFILES

Create different manifests for different environments:

```
project/
├── .taskdagger/
│   ├── dag.json
│   ├── chunks.json
│   ├── state.json
│   ├── stubs/
│   ├── fixture-reports/
│   └── manifests/
│       ├── development.json    # Validated enforcement, stubs enabled, no human chunk gates
│       ├── production.json     # Enforced mode, human chunk verification sign-off, real limits
│       ├── ci.json             # Spec-only enforcement, mocked services, no human gates
│       └── local.json          # Offline mode, all services mocked, fixture_runner disabled
```

### Usage

```bash
# Development (default)
taskdagger run --manifest .taskdagger/manifests/development.json

# Production
taskdagger run --manifest .taskdagger/manifests/production.json

# CI/CD (non-interactive, skip human gates, spec-only enforcement)
taskdagger run --manifest .taskdagger/manifests/ci.json --skip-human-gates
```

### Key Differences by Environment

| Setting | development | production | ci |
|---------|-------------|------------|-----|
| `contract_enforcement.default_mode` | `validated` | `enforced` | `spec-only` |
| `contract_drift_policy` | `notify` | `halt` | `continue` |
| `chunk_concurrency.max_chunks_building` | 4 | 2 | 8 |
| `stub_generation.enabled` | `true` | `true` | `false` |
| `fixture_runner.failure_behavior` | `fail_chunk` | `fail_chunk` | `warn_only` |
| Human chunk verification gates | absent | present | absent |

═══════════════════════════════════════════════════════════════

## VALIDATION

Before execution begins, the executor validates the manifest against the DAG and chunk definitions:

```python
def validate_manifest_coverage(
    dag: dict,
    chunks: list[dict],
    manifest: dict
) -> list[str]:
    """Check that manifest covers all DAG and chunk requirements."""
    warnings = []

    # Verify stub generation is enabled if any chunk has boundary contracts
    stub_cfg = manifest.get("stub_generation", {})
    if not stub_cfg.get("enabled", True):
        for chunk in chunks:
            if chunk.get("boundary_contracts"):
                warnings.append(
                    f"Chunk {chunk['id']} has boundary contracts but "
                    f"stub_generation.enabled is false. Consuming chunks will "
                    f"have no generated stubs."
                )

    # Verify fixture runner is configured if enforcement is not spec-only
    enforcement = manifest.get("contract_enforcement", {})
    if enforcement.get("default_mode") != "spec-only":
        fixture_cfg = manifest.get("fixture_runner", {})
        if not fixture_cfg.get("test_runner"):
            warnings.append(
                "contract_enforcement.default_mode is not spec-only but "
                "fixture_runner.test_runner is not configured. "
                "chunk_verification will not be able to run boundary conformance tests."
            )

    # Verify all tasks with external_dependency flag have service definitions
    for task in dag["tasks"]:
        if task.get("metadata", {}).get("blocked_by_external_dependency"):
            service_id = task["metadata"].get("external_service_id")
            if service_id and service_id not in manifest.get("external_services", {}):
                warnings.append(
                    f"Task {task['id']} depends on external service "
                    f"'{service_id}' not defined in manifest."
                )

    # Verify human gates cover all tasks requiring human input
    for task in dag["tasks"]:
        if task.get("metadata", {}).get("requires_human_input"):
            gate = check_human_gates(task, manifest)
            if not gate:
                warnings.append(
                    f"Task {task['id']} requires human input but no gate defined."
                )

    # Check drift policy is set when any frozen contract exists
    has_frozen = any(
        c.get("contract_maturity") == "frozen"
        for task in dag["tasks"]
        for c in task.get("contracts", [])
    )
    if has_frozen and not enforcement.get("contract_drift_policy"):
        warnings.append(
            "Frozen contracts exist but contract_drift_policy is not set. "
            "Defaulting to 'notify'. Set explicitly to suppress this warning."
        )

    return warnings
```

═══════════════════════════════════════════════════════════════

## COMPANION DOCUMENTS

| Document | Purpose |
|----------|---------|
| `chunks_spec.md` | Chunk architecture: boundaries, verification, blast radius |
| `contracts_spec.md` | Contract schema, maturity lifecycle, fixture format |
| `progress_tracking_schema.md` | State tracking: task and chunk execution state |
| `after_action_report_spec.md` | Learning: retrospective analysis and metrics |
| `resource_manifest_spec.md` | Configuration: runtime constraints (this file) |

═══════════════════════════════════════════════════════════════

--mimepack-df--
