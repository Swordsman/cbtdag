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
