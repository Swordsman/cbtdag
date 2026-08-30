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
    "machine_path": ".claude/skills/taskdagger/references/washing_machine.py",
    "record_path": ".taskdagger/wash",
    "closure_confidence": 2,
    "skepticism_after_passes": 20,
    "emphasis_after_passes": 10,
    "escalate_after_stalled_passes": 8,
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
- `wash.machine_path` resolves to a real file when any wash phase is enabled — workers may be elsewhere and cannot resolve skill-relative paths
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

Neither wash threshold caps a cycle.

`skepticism_after_passes` (20) is the point at which slot A admissions should get
a higher bar, because the false-positive rate climbs on long cycles. The machine
says so and keeps going.

`escalate_after_stalled_passes` (8) watches for a sweep that stops reaching new
ground even with the importance qualifier in play, judged across a wide window.
Neither pass count nor the shape of the yield curve is a reliable abort signal on
its own: cycles run fifteen or twenty passes routinely, and real yields plateau,
rebound and spike late — `12 9 7 7 5 5 3 1 1 3 2 12 8 2 0` is an ordinary run. A
threshold set below what the window actually holds just stops the sweep short of
its purpose.

`closure_confidence` (2) is how much confirmation the machine requires before it
closes a cycle. Raise it for very large or complex contexts; lowering it to 1
trades confidence for speed. What it actually measures is deliberately not
documented here — this file is agent-loadable, and the mechanics belong to the
machine. Operators: see `wash_operator_notes.md`.

`emphasis_after_passes` (10) re-asserts the load-bearing rules in heavy emphasis
every pass from then on, and immediately on either drift signature — an
unbalanced load (slot A filling while slot B stays empty) or a restatement of
something already surfaced. Those two are what real stalls look like; both mean
the agent has drifted from its instructions, and a distracted model reads
emphasis when it has stopped reading prose.

No threshold here terminates a cycle. See `wash_operator_notes.md` for what does.

`token_budget` is an optional per-phase token cap. The agent reports `tokens_used`
in each submission; the machine sums them and stops the cycle on exhaustion with
`budget_exhausted` — a distinct state from `clean`, so the record shows whether
the wash converged or was truncated. Defaults are 0 (unlimited) for design,
blueprint and executor, and 50 000 for workers. A worker wash that runs away can
topple the quota before anything notices; the budget is the backstop. Design and
executor cycles should generally run to convergence, so their budget defaults to
unlimited — set one only when a specific cost ceiling is needed.

### Who applies these

Nothing reads the manifest on the machine's behalf — it is a standalone tool with
no taskdagger dependency, deliberately, so a worker on another host can run it with
nothing but a Python interpreter. **The executor is what carries these values
across**, and a value nobody passes is a value that does nothing:

```
washing_machine.py start --phase executor --about "chunk-3" \
  --confidence {wash.closure_confidence} \
  --skepticism-after {wash.skepticism_after_passes} \
  --emphasis-after {wash.emphasis_after_passes} \
  --escalate-after-stalled {wash.escalate_after_stalled_passes} \
  --token-budget {wash.token_budget.executor}
```

For a worker, the executor renders the same flags into the work order's Wash
section, since the worker never sees the manifest. It also sets
`TASKDAGGER_WASH_ID` per dispatched worker so concurrent cycles do not share a
current-cycle pointer, and `TASKDAGGER_WASH_DIR` if `record_path` differs from the
default.

Omitting the flags is legitimate — the machine's built-in defaults match the
values above. But then the manifest block is documentation of the defaults
rather than configuration, and editing it changes nothing.

Configuration decides **whether a cycle runs**. It never decides when a running
cycle ends — that belongs to the machine, and routing it back through config
would restore exactly the self-adjudicated exit the machine exists to remove.

## Drone configuration

`drone.default_provider` names the provider key used when a task is dispatched for drone execution (see `drone_execution.md`). Each provider entry specifies an endpoint, model, per-call timeout, and a retry bound.

`eligible_tiers` controls which tiers may use drone pilots. `["*"]` means all. `per_task_overrides` selects a different provider or retry bound for specific tasks.

The provider configuration is deliberately not DeepSeek-specific — any API-accessible model that accepts a chat-completion-shaped request works. The `deepseek-api` skill documents the specific vendor surface; this manifest entry is the interface the executor reads.
