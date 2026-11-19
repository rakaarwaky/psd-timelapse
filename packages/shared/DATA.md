# DATA — shared

## Data Overview

This kernel manages the wire value objects for every API route, the HTTP client contract, the error taxonomy, and the single-source-of-truth transport state that every feature unit consumes. The shared layer owns the domain language of the web UI's communication with the Python API. All feature units read these data shapes; only this layer writes their definitions.

## Data Requirements

### DT-SHARED-001: Wire value objects for health and config

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-001 | HealthResponsePayload | response | API health status and controller state |
| DO-002 | ConfigResponsePayload | response | Render configuration (width, fps, crf, codec, dirs) |
| DO-003 | SystemHealthVO | vo | Domain health state read by surfaces |
| DO-004 | SystemConfigVO | vo | Domain config state read by surfaces |

### DT-SHARED-002: Wire value objects for inspect and render

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-005 | InspectInputRequest | request | PSD input path for inspection |
| DO-006 | InspectResponsePayload | response | Layer list with classification and geometry |
| DO-007 | StartRenderRequest | request | PSD input path and optional output path |
| DO-008 | RunHandleResponsePayload | response | Accepted run ID and initial state |
| DO-009 | LayerPayload | response | Single inspected layer with bounds and classification |

### DT-SHARED-003: Wire value objects for progress and lifecycle

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-010 | ProgressResponsePayload | response | Stage, percentage, current/total, message |
| DO-011 | ProgressSnapshotVO | vo | Domain progress snapshot with run identity |
| DO-012 | RunResultResponsePayload | response | Terminal evidence with output metadata |
| DO-013 | CancelResponsePayload | response | Cancellation confirmation |
| DO-014 | RunViewResponsePayload | response | Combined view of run state and progress |

### DT-SHARED-004: Wire value objects for output and errors

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-015 | OutputMetaResponsePayload | response | MP4 availability (size, path, state) |
| DO-016 | ApiErrorEnvelopePayload | response | Structured error with code, message, stage |
| DO-017 | RunErrorDetailPayload | response | Terminal error detail on a run |

### DT-SHARED-005: Error taxonomy and transport constants

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-018 | ClientError | error | Base error with code, retryable, status, cause |
| DO-019 | ApiTransportError | error | HTTP transport failure with status code |
| DO-020 | NetworkConnectionError | error | Fetch-level network failure (retryable) |
| DO-021 | ServerStreamError | error | SSE stream failure (retryable) |
| DO-022 | PipelineStageVO | vo | Union type matching live PipelineStage StrEnum |
| DO-023 | RunIdVO | vo | Opaque run identifier value object |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Work tracking and status | [BACKLOG.md](BACKLOG.md) |