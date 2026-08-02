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
