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

### DT-PSD-001: PSD domain value objects

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-024 | PsdDocumentVO | vo | In-memory parsed PSD (width, height, layers[]) |
| DO-025 | LayerVO | vo | Single layer with id, name, visible, bounds, optional classification |
| DO-026 | LayerBoundsVO | vo | Layer geometry (x, y, width, height) |
| DO-027 | PsdFileInfoVO | vo | Source file info (name, sizeBytes, type) |
| DO-028 | PsdValidationVO | vo | Validation result (valid, errors, summary, layerCount) |
| DO-029 | PsdEditResultVO | vo | Edit result (ok, editedLayerId, layerCount) |
| DO-030 | PsdEditOperationVO | vo | Union: validate | rearrange_layers | toggle_visibility | remove_layer |

### DT-PSD-002: PSD aggregate dispatch envelope

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-031 | PsdExecuteInput | vo | Aggregate dispatch input (operation + optional file/document/indices) |
| DO-032 | PsdExecuteOutput | vo | Aggregate dispatch output (validation/document/editResult/blob) |
| DO-033 | IPsdAggregate | aggregate | Single execute() dispatch contract over PsdEditOperationVO |

### DT-PSD-003: PSD requests and responses

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-034 | ValidatePsdRequest | request | PSD file to validate |
| DO-035 | RearrangeLayersRequest | request | Document + fromIndex/toIndex for layer sort |
| DO-036 | ToggleVisibilityRequest | request | Document + layerId + visible flag |
| DO-037 | RemoveLayerRequest | request | Document + layerId to remove |
| DO-038 | ValidatePsdResponsePayload | response | Validation result payload |
| DO-039 | LayerEditResponsePayload | response | Layer-edit result payload (ok, editedLayerId, layerCount, document) |

### DT-PSD-004: PSD error taxonomy and constants

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-040 | PsdError | error | Base error with code, retryable, status, cause |
| DO-041 | PsdParseError | error | PSD parse failure (retryable=false) |
| DO-042 | PsdValidationError | error | PSD validation failure (retryable=false) |
| DO-043 | PSD_MAGIC_BYTES | constant | 8BPS magic-byte signature |
| DO-044 | MAX_PSD_FILE_SIZE_BYTES | constant | Default max file size (500 MB) |
| DO-045 | MAX_LAYER_COUNT | constant | Default max layer count (10,000) |

### DT-PSD-005: PSD subsystem protocols

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-046 | IPsdValidateProtocol | protocol | validatePsdFile / validatePsdDocument |
| DO-047 | IPsdLayerRearrangeProtocol | protocol | rearrangeLayers |
| DO-048 | IPsdLayerVisibilityProtocol | protocol | toggleVisibility |
| DO-049 | IPsdLayerRemoveProtocol | protocol | removeLayer |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DATA | Feature specification and contract | [DATA.md](DATA.md) |
| BACKLOG | Work tracking and status | [BACKLOG.md](BACKLOG.md) |