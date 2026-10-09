# FRD — Web API Transport Module

**Audience:** Engineers designing the web API transport used by the web UI feature units and SaaS frontends.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

- PRD: `../../PRD.md`
- System FRD: `../system/FRD.md`
- Scripting FRD: `../scripting/FRD.md`
- Animator FRD: `../animator/FRD.md`
- Compositor FRD: `../compositor/FRD.md`
- Renderer FRD: `../renderer/FRD.md`
- README: `../../README.md`

## 1. System Overview

The Web API module is the transport boundary for web-based surfaces that operate the PSD Timelapse pipeline. It is intended to be shared by two frontend families:

1. **Local web UI**
   - The P2 web UI shipped as feature units under `packages/`, local-first, no accounts.
   - The same UI in hosted mode (`VITE_DEPLOYMENT=hosted`) later serves the P3 admin experience.

2. **SaaS Web**
   - Hosted end-user web app in P3.
   - Provides upload, job submission, progress, cancellation, and output retrieval for hosted users.

The API module is a transport and delegation layer. It does not own PSD parsing, manifest planning, animation generation, compositing, rendering, or encoding business logic. It must delegate pipeline behavior to the authorized execution backend:

- In the **local profile**, the API delegates to the sequential System controller.
- In the **hosted profile**, the API delegates to the hosted job intake/queue/managed rendering service, which must preserve the same core pipeline contract.

The API must not create a second pipeline implementation, duplicate controller state, bypass validation rules, or introduce hidden rendering behavior.

```text
Local web UI ──────┐
                  ├──── Web API transport ──── authorized execution backend
SaaS Web ──────────┘              |
                                    ├─ local profile → sequential System controller
                                    └─ hosted profile → auth/tenant/upload/queue/managed renderer
```

### 2. Deployment Profiles
The same API contract may be exposed through different deployment profiles.

#### 2.1 Local profile
Used by P1 internal transport and P2 local web UI.

Constraints:

- Local-only or localhost-bound transport.
- Single-process, single active render job.
- No mandatory JWT, user accounts, multi-tenancy, cloud storage, public API versioning, or rate limiting.
- Input may be selected as a local PSD path.
- Output metadata refers to local filesystem artifacts.

#### 2.2 Hosted profile
Used by P3 hosted SaaS Web and hosted admin experiences.

Constraints:

- Hosted HTTP transport.
- Authenticated users and tenant-scoped resources.
- Uploaded PSD assets instead of direct local filesystem paths.
- Job submission may respect hosted queue or managed rendering policies.
- Output artifacts are retrieved through tenant-scoped download metadata.
- Public API versioning, auditability, and abuse protection may be introduced.

The hosted profile must not alter the deterministic core pipeline contract established in P0.

### 3. Scope
The API module defines the shared transport contract for:

- inspecting or validating input,
- starting a render,
- reading state and progress,
- cancelling a render,
- retrieving output metadata,
- listing runs or jobs where supported by the profile.

The transport is fixed: HTTP/JSON for requests and responses, server-sent events for progress streaming (§ 3.1). The local profile mounts its routes under the `/api` prefix (§ 5.1). A bidirectional socket is not part of this contract; progress data travels server to client only, and starting, cancelling, and configuring a render are already `POST`/`GET` routes.

#### 3.1 Progress event stream
One run exposes one stream: `GET /api/renders/{run_id}/events`. It is a read-only push channel over the progress model defined in FR-004; it does not own state, accept commands, or calculate a second progress model.

| Event | Payload | Stream effect |
|---|---|---|
| `state` | current controller state and stage | opens the stream; re-emitted first on reconnect |
| `progress` | stage, current value, total value, percentage, message | continues the run |
| `terminal` | terminal state, plus error identifiers or the output reference when the backend reports one | closes the stream |

Rules:

- The stream opens with the run's current `state` event, then emits one `progress` event per backend progress report, in order.
- The `state` event payload fixes exactly three fields: `run_id`, `state` (a § 7 state identifier, serialized with the same wire value the § 5 view route exposes), and `stage` (the in-flight pipeline stage, null once the state is terminal).
- Each `progress` event carries a monotonically increasing sequence number as its event id. A reconnecting client sends that id in the `Last-Event-ID` request header to report the last progress value it applied.
- A reconnect re-emits the run's latest `state` event and then continues with live progress. The stream does not replay the events the client missed.
- The `terminal` event is the last event on the stream and the server closes the connection after emitting it. A client that wants another run opens a new stream.
- A stream opened against a run that is already terminal delivers `terminal` and closes.
- A stream against an unknown `run_id` returns the not-found result defined in FR-004 and never opens.
- The stream reports the backend's terminal state verbatim: `FAILED` and `CANCELLED` arrive as `terminal`, never as success.

#### 3.2 Out of scope
Explicitly out of scope for P0/P1/P2:

- public SaaS API publishing,
- mandatory JWT or OAuth,
- user accounts,
- tenant isolation,
- cloud object storage,
- remote job queues,
- billing enforcement,
- multi-worker orchestration,
- public API versioning,
- external webhooks.

These are P3 hosted-profile concerns and must not leak into the P0/P1/P2 local controller contract.

## 4. Functional Requirements

### FR-API-001: Shared operation contract

- **Description**: The API shall expose one consistent operation contract consumed by the local web UI and SaaS Web frontends.
- **Input**: API requests containing operation type, run/job identifier where applicable, input source, and profile-specific context.
- **Output**: Structured result containing state, metadata, progress, output reference, or structured error.
- **Business Rules**:
  - All operations shall delegate to the authorized execution backend for the active profile.
  - The API shall not calculate pipeline results, re-implement progress logic, or duplicate state-machine ownership.
  - The API shall return machine-readable error identifiers and human-readable messages.
  - The same core run states should be exposed across profiles unless a hosted-only state such as `QUEUED` is required by P3.
- **Edge Cases**:
  - An operation not supported by the active profile returns a structured unsupported-operation error.
  - Malformed request payloads return validation errors without touching pipeline state.
- **Error Handling**: Request validation errors are returned before delegation; backend errors are forwarded without losing their primary error identity.

### FR-API-002: Inspect or validate input

- **Description**: The API shall allow a frontend to inspect or validate PSD input before starting a render.
- **Input**:
  - Local profile: one local PSD path.
  - Hosted profile: uploaded PSD asset identifier.
- **Output**: Input validation metadata, document summary, layer summary, or actionable validation error.
- **Business Rules**:
  - Inspection shall not start a render.
  - Inspection shall not mutate active run state.
  - Detailed PSD validation remains owned by Scripting; the API only transports the result.
- **Edge Cases**:
  - Missing local path.
  - Unsupported extension.
  - Uploaded asset not ready or not found.
  - Corrupt PSD detected during validation.
- **Error Handling**: Validation errors are returned as structured results and do not transition the controller into an active render state.

### FR-API-003: Start one render

- **Description**: The API shall start one render or submit one render job depending on the active profile.
- **Input**:
  - Local profile: PSD path and basic output configuration.
  - Hosted profile: uploaded PSD asset identifier, output configuration, tenant/user context, and optional idempotency key.
- **Output**: Accepted run/job state, active-run conflict, or hosted queue acknowledgement.
- **Business Rules**:
  - Local profile shall start a render only when the System controller is idle or in a terminal state.
  - A second local start request while a render is active shall return a conflict-style result without mutating the active run.
  - Hosted profile may return `QUEUED` or accepted-submission status when hosted queue policies apply.
  - The API shall not create a second local pipeline or bypass the single active job rule in the local profile.
- **Edge Cases**:
  - Active local render conflict.
  - Missing input source.
  - Invalid output configuration.
  - Duplicate hosted submission with the same idempotency key.
- **Error Handling**: Start failures return structured errors such as `INPUT_MISSING`, `CONFIG_INVALID`, `ACTIVE_JOB_CONFLICT`, or `UPLOAD_NOT_READY`.

### FR-API-004: Read state and progress

- **Description**: The API shall expose current run/job state and progress for frontend display.
- **Input**: Run/job identifier or current-run selector for local profile.
- **Output**: State, stage, current value, total value, percentage, message, terminal error if present, and profile-specific run metadata.
- **Business Rules**:
  - Progress shall mirror the execution backend state.
  - The API shall not calculate a second progress model.
  - Local progress shall align with System controller progress aggregation.
  - The same snapshot shall be reachable by polling and by the push stream in § 3.1; the stream adds no fields the polled route does not return.
  - Hosted progress may include hosted job states such as `QUEUED` before active rendering begins.
- **Edge Cases**:
  - Unknown run identifier.
  - Run finished before progress polling.
  - Hosted job queued but not yet active.
- **Error Handling**: Unknown runs return not-found-style results; backend progress failures return sanitized actionable errors.

### FR-API-005: Cancel one render

- **Description**: The API shall forward cancellation requests to the execution backend.
- **Input**: Run/job identifier or current-run selector.
- **Output**: Resulting state after cancellation request.
- **Business Rules**:
  - The API shall not kill unrelated processes.
  - The API shall not delete files outside the managed working/output paths owned by the execution backend.
  - Local cancellation delegates to the System controller.
  - Hosted cancellation delegates to the hosted job service and must respect tenant ownership.
- **Edge Cases**:
  - Cancel after completion returns terminal state.
  - Cancel during cleanup returns cancellation-in-progress or terminal cancelled state.
  - Hosted job is still queued and can be cancelled before execution.
- **Error Handling**: Cancellation failures return structured errors while preserving the backend’s terminal state.

### FR-API-006: Retrieve output metadata

- **Description**: After completion, the API shall expose output metadata for the generated MP4.
- **Input**: Completed run/job identifier.
- **Output**: Output metadata containing local path, download metadata, file size if available, completion state, and profile-specific access information.
- **Business Rules**:
  - Output metadata shall be exposed only for completed runs/jobs.
  - Local profile shall expose local output path or local download metadata.
  - Hosted profile shall expose tenant-scoped download metadata.
  - The API shall not fabricate a download link when output is unavailable.
- **Edge Cases**:
  - Run failed or cancelled.
  - Output file missing after completion.
  - Hosted output not yet published to download storage.
- **Error Handling**: Output unavailability returns a terminal-state error or structured output-pending result, never a fake success.

### FR-API-007: List runs or jobs

- **Description**: The API may expose run/job listing for web UI inspection.
- **Input**: Profile-specific filter or pagination data.
- **Output**: List of run/job summaries.
- **Business Rules**:
  - Local profile may expose current active run and local run history if implemented.
  - Hosted profile shall expose only tenant-scoped jobs unless the caller has authorized admin access.
  - Listing shall not mutate run state.
- **Edge Cases**:
  - No previous runs.
  - Local history disabled or unavailable.
  - Hosted tenant has no jobs.
- **Error Handling**: Unauthorized listing attempts return structured authorization errors.

### FR-API-008: Profile and security enforcement

- **Description**: The API shall enforce the security rules of the active deployment profile.
- **Input**: Request context, transport origin, profile configuration, and optional authentication data.
- **Output**: Accepted request or structured security rejection.
- **Business Rules**:
  - Local profile shall remain local-only unless explicitly reconfigured by a later hosted deployment.
  - Local profile shall not require JWT, accounts, or cloud credentials in P1/P2.
  - Hosted profile shall authenticate callers and enforce tenant-scoped access.
  - Hosted profile shall not expose another tenant’s runs, inputs, or outputs.
- **Edge Cases**:
  - Local request received by hosted profile without authentication.
  - Hosted request missing tenant context.
  - Cross-tenant run access attempt.
- **Error Handling**: Security violations return structured unauthorized or forbidden errors and must not leak private run metadata.

### 5. Contract Table
| Operation | Input | Output | Local profile rule | Hosted profile rule | Availability |
|---|---|---|---|---|---|
| `inspect` | Local PSD path or uploaded asset | Validation metadata or error | No render starts | No job starts | Both profiles |
| `upload` | PSD binary payload | Uploaded asset identifier | Not required — local input is a filesystem path. | Required before start | Hosted profile only |
| `start` | Input source and output config | Accepted, conflict, or queued | One active local render | Tenant-scoped job submission | Both profiles |
| `state` | Run/job identifier | State snapshot | Mirrors System controller | Mirrors hosted job service | Both profiles |
| `progress` | Run/job identifier | Progress snapshot | No duplicate progress model | May include hosted queue state | Both profiles |
| `cancel` | Run/job identifier | Resulting state | Delegates to controller | Delegates to hosted job service | Both profiles |
| `output` | Completed run/job identifier | Output metadata | Local path/download metadata | Tenant-scoped download metadata | Both profiles |
| `list_runs` | Optional filters | Run/job summaries | Optional per FR-007; the local profile defines no route for it, so a local client reads one known `run_id`. | Tenant-scoped listing | Hosted profile; optional in the local profile |

#### 5.1 Local routes
The local profile mounts every route under the single `/api` prefix. There is no version segment: the local surface is not a public, versioned API, and `/api/v1/*` names routes this contract does not define. A hosted profile introduces its own versioned public surface when P3 specs it.

| Route | Method | Operation |
|---|---|---|
| `/api/health` | `GET` | Liveness and controller state |
| `/api/config` | `GET` | Validated local configuration |
| `/api/inspect` | `POST` | `inspect` (FR-002) |
| `/api/renders` | `POST` | `start` (FR-003) |
| `/api/renders/{run_id}` | `GET` | `state` — terminal run result (FR-004) |
| `/api/renders/{run_id}/progress` | `GET` | `progress` by polling (FR-004) |
| `/api/renders/{run_id}/view` | `GET` | One polled run view: state, stage, progress, output, error |
| `/api/renders/{run_id}/events` | `GET` | `state`, `progress`, and `terminal` as one server-sent stream (§ 3.1) |
| `/api/renders/{run_id}/cancel` | `POST` | `cancel` (FR-005) |
| `/api/renders/{run_id}/retry` | `POST` | `start` for a terminal run (FR-003) |
| `/api/renders/{run_id}/output/meta` | `GET` | `output` availability (FR-006) |
| `/api/renders/{run_id}/output` | `GET` | MP4 download (FR-006) |

`GET /openapi.json` publishes the request and response shapes of these routes. Run listing (`list_runs`) has no route, so no path is reserved for it.

### 6. Data Contract
Recommended shared fields:

| Field | Required meaning |
|---|---|
| `run_id` | Unique identifier for one render run or hosted job |
| `profile` | Active transport profile: `local` or `hosted` |
| `state` | Controller/job state exposed to the frontend |
| `stage` | Active pipeline stage, when applicable |
| `progress.current` | Current progress value |
| `progress.total` | Total progress value |
| `progress.percentage` | Monotonic percentage within the run |
| `progress.message` | Human-readable progress message |
| `error.code` | Structured error identifier |
| `error.message` | Actionable error message |
| `output.path` | Local output path for local profile |
| `output.download` | Download metadata for hosted profile |
| `created_at` | Run/job creation timestamp |
| `updated_at` | Last state update timestamp |

Hosted profile may add:

| Field | Required meaning |
|---|---|
| `tenant_id` | Tenant owning the job |
| `user_id` | User who submitted the job |
| `queue_position` | Position in hosted queue, if queued |
| `uploaded_asset_id` | Uploaded PSD asset reference |

### 7. State Mapping
The API should expose the core controller states:

```text
IDLE
VALIDATING
PLANNING
ANIMATING
COMPOSITING
ENCODING
COMPLETED
FAILED
CANCELLED
```

Hosted profile may additionally expose:

```text
QUEUED
UPLOADING
PENDING_OUTPUT
```

Mapping rules:

- `QUEUED` is hosted-only and represents a job waiting for a managed renderer.
- Local profile shall not require `QUEUED`.
- Terminal states remain `COMPLETED`, `FAILED`, and `CANCELLED`.
- The API shall not silently convert backend failure states into success states.

### 8. Error Handling
| Scenario | Required behavior |
|---|---|
| Invalid local path | Return validation error without starting render |
| Invalid uploaded asset | Return validation error without starting hosted job |
| Active local render | Return conflict-style result and preserve active state |
| Unknown run/job | Return not-found-style local or tenant-scoped result |
| Controller failure | Return sanitized actionable error and preserve backend error context |
| Hosted job failure | Return tenant-scoped error metadata |
| Output unavailable | Return terminal-state error; do not fabricate download link |
| Unauthorized hosted request | Return structured unauthorized error |
| Cross-tenant access attempt | Return structured forbidden error without leaking private metadata |
| Unsupported profile operation | Return structured unsupported-operation error |

Recommended structured error identifiers:

```text
REQUEST_INVALID
INPUT_MISSING
INPUT_UNSUPPORTED
UPLOAD_NOT_READY
CONFIG_INVALID
ACTIVE_JOB_CONFLICT
RUN_NOT_FOUND
JOB_NOT_FOUND
STATE_CONFLICT
CANCEL_FAILED
CANCELED_BY_CALLER
OUTPUT_UNAVAILABLE
CONTROLLER_ERROR
UNAUTHORIZED
FORBIDDEN
TENANT_MISMATCH
QUOTA_EXCEEDED
UNSUPPORTED_OPERATION
```

> `CANCELED_BY_CALLER` is the exact implemented error-code string (US spelling) and is part of the
> public error envelope, while the terminal state it pairs with is `CANCELLED` (UK spelling).
> Consumers must match both strings verbatim. Source of truth: `modules/system/FRD.md`.

Every failure body carries the error object only:

```json
{"error": {"code": "ACTIVE_JOB_CONFLICT", "message": "…", "stage": "VALIDATING"}}
```

The CLI machine envelope is `{"ok": false, "error": {…}}` (`modules/cli/FRD.md` FR-004). The two envelopes are separate by design, not drift: an HTTP response already signals success or failure through its status code, so a status field in the body would be redundant, while a process exit code plus stdout carries no such marker and needs the explicit `ok`. Each surface keeps its own shape; neither adopts the other's.

Transport failures (connection refused, timeout, DNS, TLS) originate below this contract, so the
API emits no error identifier for them. Detecting an unreachable API and presenting an offline
state is frontend-owned; see `packages/progress/FRD.md` FR-007 (offline state display).

### 9. Acceptance Criteria
| ID | Acceptance criterion |
|---|---|
| AC-001 | API operations delegate to one authorized execution backend per profile |
| AC-002 | A second local start cannot create a second render |
| AC-003 | Local progress mirrors System controller state without a duplicate state machine |
| AC-004 | Cancel reaches the execution backend and exposes the resulting state |
| AC-005 | Completed local output is available from the local machine |
| AC-006 | No JWT, rate limiting, cloud storage, or public API contract is required for P1/P2 local profile |
| AC-007 | Hosted profile requires authentication and tenant-scoped access |
| AC-008 | Hosted profile does not expose one tenant’s jobs or outputs to another tenant |
| AC-009 | Hosted job submission may return queued status without violating core pipeline determinism |
| AC-010 | The API does not duplicate Scripting, Animator, Compositor, or System controller business logic |
| AC-011 | One run exposes one stream carrying `state`, `progress`, and a closing `terminal` event, and a reconnect re-emits the latest state (§ 3.1) |

## 10. Non-functional Requirements

- **Delegation-first**: The API shall transport requests and results; it shall not own pipeline behavior.
- **Determinism**: Identical pipeline input and backend state produce identical API-visible results.
- **Local-first for P1/P2**: The local profile must operate without remote services.
- **Observability**: API requests and delegated backend failures should produce structured logs and error identifiers.
- **Security**: Hosted profile must enforce authentication, authorization, and tenant isolation. Local profile should remain local-only by default.
- **Compatibility**: The same core operation contract should serve the local web UI and SaaS Web without forcing P1/P2 to implement P3 concerns.
- **Extensibility**: P3 features such as webhooks, public versioning, billing hooks, and queue metadata may be added without changing the core pipeline contract.

### 11. Testing Strategy
Contract tests shall verify:

- delegation to a fake System controller in local profile,
- active-run conflict handling,
- progress propagation,
- progress streaming: event names and order, one stream per run, the `terminal` event closing the stream, and the state re-emit after a reconnect,
- cancellation delegation,
- terminal error propagation,
- output metadata behavior,
- local run listing if implemented.

Hosted profile tests shall verify:

- authentication enforcement,
- tenant-scoped access,
- uploaded asset handling,
- queued job submission,
- hosted output metadata,
- cross-tenant isolation.

Browser integration tests belong to the web UI feature units and SaaS Web phases and must not bypass the API or controller contracts.

## 12. Assumptions & Constraints

- The web UI feature units and SaaS Web do not directly invoke Scripting, Animator, Compositor, or Renderer internals.
- The API is the transport boundary for web frontends.
- Local P2 web UI behavior remains local-first.
- Hosted SaaS behavior is enabled only in P3.
- The hosted profile may introduce queue and storage boundaries, but the core PSD-to-MP4 pipeline contract remains unchanged.

## 13. Glossary

- **Local profile**: API deployment mode for internal local transport and the local web UI.
- **Hosted profile**: API deployment mode for hosted SaaS Web and hosted admin experiences.
- **Run**: One logical render execution in the local controller.
- **Job**: A hosted render submission that may be queued before becoming an active render.
- **Transport boundary**: The API layer that carries requests and responses between frontends and the execution backend.
- **Authorized execution backend**: The System controller in local profile or the hosted job service in hosted profile.

## References

- PRD: `../../PRD.md`
- System FRD: `../system/FRD.md`
- Scripting FRD: `../scripting/FRD.md`
- Animator FRD: `../animator/FRD.md`
- Compositor FRD: `../compositor/FRD.md`
- Renderer FRD: `../renderer/FRD.md`
- README: `../../README.md`

## API Contract

{...}

## Integration Points

{...}

## Test Scenarios

{...}
