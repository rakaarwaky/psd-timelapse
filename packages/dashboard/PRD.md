# PRD — Admin Dashboard Module

**Status:** P2 local admin dashboard; TypeScript frontend; consumes the Python API local profile.

**Audience:** Engineers and QA implementing the local Admin Dashboard UI and its integration with the Python API.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 1. System Overview

The Admin Dashboard module is the local web frontend used by a product owner or admin to operate one local PSD Timelapse render. It is implemented in TypeScript and runs in the browser. It communicates only with the Python API local profile and must not directly invoke Scripting, Animator, Compositor, Renderer, FFmpeg, ModernGL, or local pipeline internals.

The dashboard is a control and observability surface. It allows the admin to inspect input, configure basic output options, start one render, monitor state and progress, view errors, cancel an active render, and retrieve the final MP4 output.

```text
Browser Admin Dashboard (TypeScript)
            ↓ HTTP/JSON
Python API local profile
            ↓ delegate
System Controller → Scripting → Animator → Compositor → Renderer
            ↓
state / progress / logs / output metadata / MP4
```

The dashboard does not own pipeline state. It mirrors the state exposed by the Python API and the System controller.

## 2. Scope

The Admin Dashboard is in scope for P2.

Included:

- local dashboard UI built with TypeScript,
- connection to Python API local profile,
- input selection via local filesystem path for one local PSD,
- basic output configuration,
- start, cancel, retry,
- state and progress display,
- error and log display,
- local output metadata and download access.

Explicitly out of scope for P2:

- public SaaS hosting,
- mandatory JWT or OAuth,
- multi-user accounts,
- multi-tenant isolation,
- cloud object storage,
- public API versioning,
- billing,
- remote job queues,
- batch processing.

## 3. Functional Requirements

### FR-001: Dashboard shell and local API status

- **Description**: The dashboard shall show the connection status of the local Python API and the current controller state.
- **Input**: API health/state endpoint responses.
- **Output**: Visible API status, controller state, and active run summary.
- **Business Rules**:
  - The dashboard shall poll or request state from the Python API.
  - It shall not assume the pipeline is active if the API is unreachable.
  - It shall display clear offline or disconnected state when the Python API cannot be reached.
- **Edge Cases**:
  - Python API not started.
  - API temporarily unavailable.
  - Controller state changed outside the dashboard, for example through CLI.
- **Error Handling**: Connection failures shall be displayed as actionable local API errors.

### FR-002: Input selection and inspection

- **Description**: The dashboard shall allow the admin to select or upload one local PSD and inspect it before rendering.
- **Input**: A local PSD filesystem path (primary flow for the P2 local profile; browser upload is hosted-only, P3).
- **Output**: PSD inspection result, validation metadata, layer summary, or validation error.
- **Business Rules**:
  - The dashboard shall delegate inspection to the Python API.
  - It shall not parse PSD files directly in the browser.
  - It shall not start a render from an invalid or uninspected input.
- **Edge Cases**:
  - Unsupported extension.
  - Missing file.
  - Corrupt PSD.
  - File too large for local upload, if upload mode is used.
- **Error Handling**: Inspection errors shall be shown as actionable validation messages.

### FR-003: Basic output configuration

- **Description**: The dashboard shall expose basic output configuration options supported by the local API.
- **Input**: Admin-selected output options.
- **Output**: Configuration payload sent to the Python API when starting a render.
- **Business Rules**:
  - The dashboard shall use API-provided defaults when available.
  - It shall not expose unsafe or unsupported configuration options.
  - The default output contract should align with PRD and Compositor/Renderer defaults: `1080×1920`, `30 FPS`, H.264, CRF `18`, and `yuv420p`, unless changed by configuration.
- **Edge Cases**:
  - Missing config endpoint.
  - Invalid admin-entered value.
  - Unsupported override rejected by API.
- **Error Handling**: Invalid configuration shall be shown before start and shall not create an active render.

### FR-004: Start one render

- **Description**: The dashboard shall start one local render through the Python API.
- **Input**: Valid inspected input and basic output configuration.
- **Output**: Accepted render state, active-run conflict, or start error.
- **Business Rules**:
  - Start shall be enabled only when the controller is idle or in a terminal state and input is valid.
  - Start shall be disabled while a render is active.
  - The dashboard shall not create a second render if the API returns an active-run conflict.
- **Edge Cases**:
  - User clicks start twice quickly.
  - Another surface, such as CLI, already started a render.
  - Input becomes invalid before start.
- **Error Handling**: Start failures shall show structured API error codes and messages.

### FR-005: State and progress display

- **Description**: The dashboard shall display the current state and progress of the active or most recent render.
- **Input**: State and progress responses from the Python API.
- **Output**: Stage, percentage, progress message, state badge, and terminal error when present.
- **Business Rules**:
  - Progress shall mirror the API/System controller state.
  - The dashboard shall not calculate a separate progress model.
  - Progress percentage shall be displayed as reported by the API.
- **Edge Cases**:
  - Run finishes between polling intervals.
  - Progress endpoint temporarily fails.
  - Terminal state reached while dashboard is open.
- **Error Handling**: Progress fetch failures shall show a non-fatal warning and retry, unless the run has already terminated.

### FR-006: Error and log display

- **Description**: The dashboard shall display errors and available run diagnostics from the Python API.
- **Input**: API error payloads, run result metadata, and optional log endpoints.
- **Output**: Human-readable error panel with error code and context.
- **Business Rules**:
  - The dashboard shall not conceal controller or pipeline errors.
  - It shall display actionable messages returned by the API.
  - It may show structured log entries if the API exposes them.
- **Edge Cases**:
  - No logs available.
  - Error context is large.
  - Secondary cleanup error appears after primary failure.
- **Error Handling**: The primary error shall remain visible even if log fetching fails.

### FR-007: Cancel active render

- **Description**: The dashboard shall allow the admin to cancel the active render.
- **Input**: Cancel action from the UI.
- **Output**: Resulting state after cancellation request.
- **Business Rules**:
  - Cancel shall be visible only when a render is active or cancellation is allowed by the API.
  - The dashboard shall delegate cancellation to the Python API.
  - It shall not kill browser-side timers as a substitute for API cancellation.
  - If the API is unreachable when cancel is requested, the dashboard preserves the last known state and shows an actionable offline error (no silent retry loop).
- **Edge Cases**:
  - Cancel after render already completed.
  - Cancel while API is offline.
  - Cancel during cleanup.
- **Error Handling**: Cancellation failures shall show an actionable error and preserve the latest known state.

### FR-008: Output retrieval and download

- **Description**: After completion, the dashboard shall expose the generated MP4 output.
- **Input**: Completed run state and output metadata from the Python API.
- **Output**: Local download action, local path display, or output metadata.
- **Business Rules**:
  - Output shall be shown only when the run is completed.
  - The dashboard shall not fabricate a download link for failed or cancelled runs.
  - The output remains local in P2.
- **Edge Cases**:
  - Output file missing after completion.
  - Browser cannot directly download a local filesystem path without an API-provided file endpoint.
  - Output was cleaned up externally.
- **Error Handling**: Missing output shall show a terminal-state error or output-unavailable message.

### FR-009: Retry after terminal state

- **Description**: The dashboard shall allow a new render after `COMPLETED`, `FAILED`, or `CANCELLED`.
- **Input**: Previous input/config or newly selected input.
- **Output**: New render start request.
- **Business Rules**:
  - Retry shall create a new logical run through the API.
  - The dashboard shall not reuse partial output as valid final output.
  - Previous error state shall not block a new run unless the API still reports active state.
- **Edge Cases**:
  - Retry with same PSD.
  - Retry after cancellation.
  - Retry after configuration error.
- **Error Handling**: Retry failures follow the normal start error handling contract.

## 4. API Integration Contract

The dashboard consumes the Python API local profile. These are the reconciled routes served by the API module (`/api` prefix); the client targets exactly this table.

| Operation | Method + Route | Dashboard behavior |
|---|---|---|
| Health/state | `GET /api/health` | Show API status and controller state |
| Config defaults | `GET /api/config` | Load default output configuration |
| Inspect PSD | `POST /api/inspect` | Validate PSD before start |
| Start render | `POST /api/renders` | Start one local render |
| Progress | `GET /api/renders/{run_id}/progress` | Poll state and progress |
| Result | `GET /api/renders/{run_id}` | Read terminal run result |
| Cancel | `POST /api/renders/{run_id}/cancel` | Cancel active render |
| Retry | `POST /api/renders/{run_id}/retry` | Re-run a terminal render |
| Output availability | `GET /api/renders/{run_id}/output/meta` | Gate download on `available: true` |
| Download MP4 | `GET /api/renders/{run_id}/output` | Download finished MP4 |

Run history (`GET /api/renders`) is optional per API FRD FR-007; the dashboard shows only the current run state.

Expected error payload shape:

```json
{
  "error": {
    "code": "ACTIVE_JOB_CONFLICT",
    "message": "A render is already active."
  }
}
```

The dashboard shall treat API error codes as the primary machine-readable source and the message as the human-readable explanation.

Spelling is part of the contract: caller cancellation arrives as the error code `CANCELED_BY_CALLER` (US spelling) while the terminal run state is `CANCELLED` (UK spelling). Match both strings verbatim; do not normalize one into the other.

## 5. Non-functional Requirements

- **Language**: The dashboard shall be implemented in TypeScript.
- **Architecture**: The dashboard shall be a frontend-only application that communicates with the Python API.
- **Local-first**: P2 dashboard operation shall work without remote accounts or cloud services.
- **Determinism**: The dashboard shall not alter pipeline determinism; it only sends requests and displays results.
- **Observability**: The dashboard shall show state, progress, errors, and output status clearly.
- **Resilience**: Temporary API failures shall not corrupt UI state or duplicate render requests.
- **Security**: The dashboard shall not store secrets in browser storage. Local API access should remain localhost-bound by default.
- **Accessibility**: Controls for start, cancel, retry, and download should be keyboard-accessible and clearly labeled.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | Admin can run one local render from the dashboard until MP4 is available |
| AC-002 | Start is disabled while a render is active |
| AC-003 | A second start request cannot create a second render |
| AC-004 | Progress mirrors Python API/System controller state |
| AC-005 | Cancel reaches the Python API and the resulting state is shown |
| AC-006 | Errors display actionable messages with API error codes |
| AC-007 | Completed output can be downloaded or accessed locally |
| AC-008 | Dashboard works without JWT, accounts, or cloud storage in P2 |
| AC-009 | Dashboard does not directly call Scripting, Animator, Compositor, or Renderer internals |
| AC-010 | Retry after terminal state starts a clean new run through the API |

## 7. Testing Strategy

- Unit/component tests cover UI state rendering, start/cancel/retry buttons, progress display, and error panels.
- Contract tests use a mocked Python API to verify request payloads, error handling, polling, and state transitions.
- Integration tests run against a local Python API and a test PSD fixture.
- Browser end-to-end tests may cover the full local flow, but must not bypass the Python API.

## 8. Assumptions & Constraints

- The Python API local profile is available and implements the API module contract.
- The dashboard does not own PSD validation or rendering logic.
- Browser file access is limited; local file handling may require upload to the local Python API or explicit local path support.
- P2 remains local-only. Hosted SaaS behavior belongs to the Client module and P3.

## 9. Glossary

- **Local profile**: Python API deployment mode for local dashboard and local controller operation.
- **Run**: One local render execution managed by the System controller.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.
- **Output metadata**: Information describing the final MP4 artifact.

## 10. References

- PRD: `../../PRD.md`
- API FRD: `../../modules/api/FRD.md`
- System FRD: `../../modules/system/FRD.md`
- Compositor FRD: `../../modules/compositor/FRD.md`
- Renderer FRD: `../../modules/renderer/FRD.md`
- Client PRD: `../client/PRD.md`