# FRD — Web API Transport Module

**Audience:** Engineers designing the web API transport used by the web UI feature units and SaaS frontends.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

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
SaaS Web ──────────┘
```

## Functional Requirements

### FR-API-001: Shared operation contract

**Description:** One delegate-only controller serves every operation. Every route declares a `response_model` and its error statuses; `GET /openapi.json` is the machine-readable promise.

#### Business Logic

- Every JSON success response carries a typed body documented in OpenAPI.
- Every JSON failure carries a structured error envelope naming the offending key.
- Every route name is unique across both profiles.

#### Edge Cases

- Unknown route → 404 with an error envelope.
- Invalid JSON body → 422 with a validation error envelope.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | N/A |
| Output | Typed JSON body per route |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Structured error envelope naming the offending key |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A request targets any documented route | `GET /openapi.json` | Every route declares a `response_model` and its error statuses |
| A request body fails validation | POST with malformed JSON | 422 with a validation error envelope |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-002: Inspect or validate input

**Description:** The inspect/validate route accepts an input path, confirms the file exists with a supported extension, and reports document metadata without starting a render.

#### Business Logic

- A missing input path is rejected before any pipeline work.
- An unsupported extension is rejected.
- Document metadata (dimensions, layer count, visibility) is returned on success.

#### Edge Cases

- Missing input file → 400 with the offending key named.
- `.psb` or `.pdd` extension → 400 rejected extension.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Input path (string) |
| Output | Document dimensions, layer count, layer names, visibility |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Rejected with accepted extensions for unsupported files |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A missing input path is provided | POST /inspect | Rejected before any render planning |
| A `.psb` file is provided | POST /inspect | Unsupported extension rejected |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-003: Start one render

**Description:** The start route accepts a render request, validates `output_path`, and dispatches one render run through the authorized backend.

#### Business Logic

- `output_path` must resolve inside the configured output/workspace directories (unless `PSD_TL_ALLOW_ANY_OUTPUT=1`).
- `output_path` must end in `.mp4`.
- One render job may be active at a time; a second request while active is refused 409.

#### Edge Cases

- `output_path` is a directory → 400.
- `output_path` escapes the output/workspace dir → 400.
- A run is already active → 409 `ACTIVE_JOB_CONFLICT`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Render request (run_id, input_path, output_path, fps, preset) |
| Output | Run identity and accepted stage |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | 400 for invalid output_path, 409 for active job conflict |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `output_path` is a directory | POST /renders | 400 |
| A run is already active | POST /renders | 409 `ACTIVE_JOB_CONFLICT` |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-004: Read state and progress

**Description:** The state/progress routes return `run_id`, `stage`, `progress`, `output_path` (null until a completed artifact exists) and `error` (null until the run stopped with one).

#### Business Logic

- `GET /api/renders/{run_id}/progress` returns the current stage and progress percentage.
- `GET /api/renders/{run_id}/view` returns one polled view over the same contract.
- A completed run reports `output_path`; a failed/cancelled run reports `error`.

#### Edge Cases

- Unknown run id → 404.
- Run not yet started → IDLE stage with progress 0.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Run id (string) |
| Output | `run_id`, `stage`, `progress`, `output_path`, `error` |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | 404 for unknown run id |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A completed run exists | GET /api/renders/{run_id}/view | `output_path` present |
| An unknown run id | GET /api/renders/{run_id}/progress | 404 |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-005: Cancel one render

**Description:** The cancel route arms cancellation on an active run; the terminal `CANCELED_BY_CALLER` is emitted at the frame boundary where the run actually stops.

#### Business Logic

- `POST /api/renders/{run_id}/cancel` returns 202 when the run is active and cancelable.
- The terminal `CANCELLED` is published one step before the reservation is released.
- A retry fired at t0 (after terminal observed) is accepted.

#### Edge Cases

- Run already terminal → 409.
- No active run → 404.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Run id (string) |
| Output | 202 accepted, then `CANCELLED` terminal |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | 409 for terminal run, 404 for no active run |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| An active run exists | POST /api/renders/{run_id}/cancel | 202, then `CANCELLED` at frame boundary |
| A terminal run | POST /api/renders/{run_id}/cancel | 409 |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-006: Retrieve output metadata

**Description:** The output metadata route reports availability and the download route streams the MP4.

#### Business Logic

- `GET /output/meta` always reports availability (200).
- `GET /output` returns 409 when the run ended without an artifact (FAILED/CANCELLED).
- `GET /output` returns 404 for unknown run or completed file since deleted.
- Download answers `FileResponse` with `video/mp4`.

#### Edge Cases

- Completed file deleted since run → 404.
- Run failed → 409 on download.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Run id (string) |
| Output | Metadata or streamed MP4 bytes |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | 404 for unknown/deleted, 409 for FAILED/CANCELLED |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| A run ended FAILED | GET /output | 409 |
| A completed file was deleted | GET /output | 404 |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-007: `list_runs` has no route

**Description:** FR-007 says "may"; the controller keeps no run history and it is not required for deploy.

#### Business Logic

- No `list_runs` route exists.
- Revisit if the web UI needs history.

#### Edge Cases

- None (no route).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | N/A |
| Output | N/A |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | N/A |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| No run history is kept | GET /api/renders | No route registered |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-API-008: Profile and security enforcement

**Description:** The local-profile rules are enforced; the hosted profile (auth, tenancy, queue) is unbuilt and deferred.

#### Business Logic

- `allow_origins` must not carry `"*"`; loopback matches `LOOPBACK_ORIGIN_REGEX` for `localhost`, `127/8` and `[::1]` on any port; `PSD_API_CORS_ORIGINS` appends only explicit origins and drops `*`.
- `output_path` outside configured dirs is rejected unless `PSD_TL_ALLOW_ANY_OUTPUT=1`.
- `PSD_API_HOST` non-loopback is refused unless `PSD_TIMELAPSE_HOSTED=1`.
- `PSD_API_PORT` invalid → exit 2.
- Raw exception messages are only echoed while loopback-bound.

#### Edge Cases

- CORS origin `*` → dropped.
- Hosted profile requested on loopback → allowed but unbuilt.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Host, port, CORS origins, output path |
| Output | Enforcement decision (accept/reject/exit 2) |
| Protocol | `IApiOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Exit 2 for invalid port or non-loopback host |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `allow_origins` carries `"*"` | App startup | `*` entry dropped |
| `output_path` escapes output dir | POST /renders | 400 |
| Non-loopback `PSD_API_HOST` without `PSD_TIMELAPSE_HOSTED=1` | App startup | Refused, exit 2 |

#### Metric

| Target Metric | Value |
|---------------|-------|

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `ApiOperator` |
| Aggregate | `ApiAggregate` |
| Method | `execute` |
| Request | `ApiRequestVO` |
| Response | `ApiResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| DESIGN | UI and component layout | [DESIGN.md](DESIGN.md) |
