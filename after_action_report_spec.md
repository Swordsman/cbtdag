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
