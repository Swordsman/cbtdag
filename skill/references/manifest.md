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
    "output_base_path": ".cbtdag/stubs",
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
    "report_output_path": ".cbtdag/fixture-reports",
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
    "env_prefix": "CBTDAG_SECRET_",
    "vault_path": "secret/cbtdag/"
  },
  "external_services": {
    "service-id": {
      "name": "string",
      "health_check": "url",
      "timeout_seconds": 30,
      "mock_available": true
    }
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
| `contract_drift_policy` | `notify` | `halt` | `continue` |
| `chunk_concurrency.max_chunks_building` | 4 | 2 | 8 |
| `stub_generation.enabled` | true | true | false |
| `fixture_runner.failure_behavior` | `fail_chunk` | `fail_chunk` | `warn_only` |
| Human chunk verification gates | absent | present | absent |

## Validation

Before execution, validate manifest against DAG:
- Stub generation enabled if any chunk has boundary contracts
- Fixture runner configured if enforcement is not `spec-only`
- All external service dependencies have service definitions
- Human gates cover all tasks requiring human input
- Drift policy set when frozen contracts exist
