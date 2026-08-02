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
