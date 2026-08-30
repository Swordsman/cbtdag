# Resource Manifest Reference

The manifest configures runtime behavior. The DAG describes *what* to build; the manifest describes *how* to execute. Same DAG, different manifests = different execution behavior.

Override hierarchy: task/chunk metadata (hints) < manifest < CLI overrides.

## Schema

```json
{
  "manifest_version": "1.0",
  "environment": "development|production|ci",
  "created_at": "ISO 8601",
  "contract_enforcement": {
    "default_mode": "spec-only|validated|enforced",
    "chunk_gate": "contract|stub|verified",
    "per_contract_overrides": { "contract-id": { "mode": "enforced" } },
    "contract_drift_policy": "notify|halt|continue"
  },
  "chunk_concurrency": {
    "max_chunks_building": 4,
    "max_tasks_per_chunk": 8,
    "global_max_tasks_in_progress": 16
  },
  "stub_generation": {
    "enabled": true,
    "language_targets": ["typescript", "python"],
    "output_base_path": ".taskdagger/stubs",
    "stub_style": "typed_placeholder",
    "include_fixture_data": true,
    "overwrite_policy": "if_contract_changed|always|never",
    "per_contract_overrides": {}
  },
  "fixture_runner": {
    "test_runner": "pytest|vitest|jest",
    "runner_args": [],
    "timeout_seconds": 120,
    "failure_behavior": "fail_chunk|warn_only|retry",
    "max_retries": 2,
    "working_directory": ".",
    "report_format": "json",
    "report_output_path": ".taskdagger/fixture-reports",
    "environment_vars": {},
    "per_contract_overrides": {}
  },
  "rate_limits": {
    "global": { "requests_per_minute": 60, "tokens_per_minute": 100000 },
    "per_service": { "service-id": { "requests_per_minute": 10 } }
  },
  "human_gates": [
    {
      "task_pattern": "(deploy).*",
      "gate_type": "approval_required",
      "approvers": ["user"],
      "timeout_minutes": 1440
    }
  ],
  "secrets": {
    "resolution": "env_var|file|vault",
    "env_prefix": "TASKDAGGER_SECRET_",
    "vault_path": "secret/taskdagger/"
  },
  "external_services": {
    "service-id": {
      "name": "string",
      "health_check": "url",
      "timeout_seconds": 30,
      "mock_available": true
    }
  },
  "design": {
    "recursion": "off|inline|delegated",
    "recursion_depth_limit": 3
  },
  "wash": {
    "design": true,
    "blueprint": true,
    "executor": true,
    "worker": false,
    "record_path": ".taskdagger/wash",
    "token_budget": {
      "design": 0,
      "blueprint": 0,
      "executor": 0,
      "worker": 50000
    },
    "per_task_overrides": { "task-id": true }
  },
  "drone": {
    "default_provider": "string — provider key, e.g. deepseek",
    "providers": {
      "provider-key": {
        "endpoint": "string — API endpoint URL",
        "model": "string — model identifier",
        "timeout_seconds": 120,
        "max_rounds_per_task": 5
      }
    },
    "eligible_tiers": ["* — or specific tier ids"],
    "per_task_overrides": { "task-id": { "provider": "provider-key", "max_rounds": 3 } }
  },
  "execution_constraints": {
    "max_retries_per_task": 3,
    "checkpoint_interval_tasks": 5,
    "max_total_failures": 10
  },
  "notifications": {
    "on_task_failure": { "channel": "slack|email|log", "target": "string" },
    "on_chunk_verified": { "channel": "log" },
    "on_contract_broken": { "channel": "slack|email|log", "target": "string" }
  }
}
```

## Environment profiles

| Setting | development | production | ci |
|---|---|---|---|
| `contract_enforcement.default_mode` | `validated` | `enforced` | `spec-only` |
| `contract_enforcement.chunk_gate` | `contract` | `stub` | `contract` |
| `contract_drift_policy` | `notify` | `halt` | `continue` |
| `chunk_concurrency.max_chunks_building` | 4 | 2 | 8 |
| `stub_generation.enabled` | true | true | false |
| `fixture_runner.failure_behavior` | `fail_chunk` | `fail_chunk` | `warn_only` |
| Human chunk verification gates | absent | present | absent |
| `wash.design` / `wash.blueprint` | true | true | true |
| `wash.executor` | true | true | false |
| `wash.worker` | false | false | false |

## Validation

Before execution, validate manifest against DAG:
- Stub generation enabled if any chunk has boundary contracts
- Fixture runner configured if enforcement is not `spec-only`
- All external service dependencies have service definitions
- Human gates cover all tasks requiring human input
- Drift policy set when frozen contracts exist
- `chunk_gate: stub` requires `stub_generation.enabled: true` — stubs cannot gate what is not generated
- `wash.blueprint` enabled when the DAG contains contracts that will be frozen (disabling it is a deliberate choice to freeze unswept interfaces)
- `design.recursion_depth_limit` ≥ 1 when `design.recursion` is not `off` — a bound of zero disables the thing it is bounding

## Chunk gate

`contract_enforcement.chunk_gate` controls what a producing chunk must provide before a consuming chunk may start Phase 2. Default: `contract`.

| Value | Consuming chunk starts when | Verification can claim |
|---|---|---|
| `contract` | Producing chunk's boundary contracts are frozen | Boundary conformance against contract specification. Cannot assert the consumer was built against running producer code. |
| `stub` | Producing chunk's frozen boundary stubs are published | Boundary conformance against generated stubs. Consumer tested against stub behavior. |
| `verified` | Producing chunk reaches `verified` state | Full boundary conformance against real implementations. Strongest guarantee; serialises chunks. |

`contract` is the default because it unlocks the most parallelism and matches the common case — the Dragonglass PoC ran both pools concurrently on frozen contracts alone. `stub` is the natural choice when `enforced` mode is generating stubs anyway. `verified` is for builds where no consumer should start until the producer is proven correct.

The completion report records which gate each consuming chunk entered on. See `executor.md` → Chunk gate.

## Design recursion

`design.recursion` controls whether Phase 0 decomposes its own boundaries before handing the suite to DAG assembly. Default `off`. See `design_phase.md` → step 6 for the method, the axiom test and what each level emits.

| Value | Meaning |
|---|---|
| `off` | **Default.** Phase 0 produces a flat suite. Right for most projects — the design phase already lands components at a workable granularity. |
| `inline` | The main design thread decomposes each oversized boundary in turn, one at a time. Lower coordination cost, whole recursion in one context, sequential. |
| `delegated` | One sub-agent per boundary, decomposing in parallel. Higher throughput, and it obliges the main thread to verify that independent decompositions are consistent with each other, not merely each sound on its own. |

`design.recursion_depth_limit` (default 3) bounds how deep the recursion may go. Hitting the bound stops that branch and flags it for human review; it never continues silently. Reaching it should be read as a signal that the boundary is misspecified at the parent, not as a normal outcome.

**This is a project-level decision, not an environment-level one**, which is why it has no row in the environment profiles above. Whether a project's boundaries need sub-decomposition is a fact about the project's architecture and does not change between development, production and CI.

Validation: `recursion_depth_limit` must be at least 1 when `recursion` is not `off`, and `wash.design` should stay on when recursion is enabled — each level produces new design artifacts, and turning the gate off means entering DAG assembly on sub-specs nothing swept.

## Wash configuration

`wash.<phase>` turns the phase's wash gate on or off. Defaults are on everywhere
except workers.

| Phase | Default | Reasoning |
|---|---|---|
| `design` | **on** | The spec is irreplaceable and nothing mechanical checks it. |
| `blueprint` | **on** | Frozen contracts are immutable; a miss here cannot be cheaply undone. |
| `executor` | **on** | Chunk verification and integration are the executor's real artifact boundaries. |
| `worker` | **off** | Fixtures plus unit tests already gate the worker objectively, and a wash per task multiplies your most-repeated cost. Turn it on where semantic alignment matters more than throughput — conventions-heavy tasks, unfamiliar domains, workers whose output has burned you before. |

`per_task_overrides` enables or disables the worker wash for specific tasks
without changing the global default, which is the usual way to use it: off
broadly, on for the handful of tasks where a silent semantic mismatch would be
expensive.

`token_budget` is an optional per-phase token cap, recorded in the wash record
so an AAR can see whether a sweep ran to exhaustion or was cut short. Defaults are
0 (unlimited) for design, blueprint and executor, and 50 000 for workers.

`record_path` is where wash records are written, relative to the project root.

### The machine's keys are shelved

`closure_confidence`, `skepticism_after_passes`, `emphasis_after_passes`,
`escalate_after_stalled_passes` and `machine_path` configured the multi-pass
washing machine, which is now at `shelf/washing_machine.py` and out of the
bundle. A one-shot sweep has no pass counter and no withheld closure, so none of
them have anything to act on. Leaving them in a manifest is harmless and does
nothing. See `wash.md` → The multi-pass cycle is shelved.

### Who carries these

A worker never sees the manifest, so the executor renders the decision into the
work order: whether the wash runs at all, where the record goes, and the token
budget if one is set. Everything else the worker needs is in `wash.md`, which
ships with the skill.

Configuration decides **whether a cycle runs**. It never decides when a running
cycle ends — that belongs to the machine, and routing it back through config
would restore exactly the self-adjudicated exit the machine exists to remove.

## Drone configuration

`drone.default_provider` names the provider key used when a task is dispatched for drone execution (see `drone_execution.md`). Each provider entry specifies an endpoint, model, per-call timeout, and a retry bound.

`eligible_tiers` controls which tiers may use drone pilots. `["*"]` means all. `per_task_overrides` selects a different provider or retry bound for specific tasks.

The provider configuration is deliberately not DeepSeek-specific — any API-accessible model that accepts a chat-completion-shaped request works. The `deepseek-api` skill documents the specific vendor surface; this manifest entry is the interface the executor reads.
