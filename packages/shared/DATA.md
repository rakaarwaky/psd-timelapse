# DATA — shared

## Data Overview

This kernel manages the wire value objects for every API route, the HTTP client contract, and the single-source-of-truth state hook that every feature unit consumes. The shared layer owns the domain language of the web UI's communication with the Python API. All feature units read these data shapes; only this layer writes their definitions.

## Data Requirements

### DT-SHARED-001: Wire value objects for health and config

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-001 | health_response | response | API health status (reachable, state) |
| DO-002 | config_response | response | Render configuration (width, fps, crf) |

### DT-SHARED-002: Wire value objects for inspect and start

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-003 | inspect_request | request | PSD input path for inspection |
| DO-004 | inspect_response | response | Layer list with classification and geometry |
| DO-005 | start_request | request | PSD input path and optional output path |

### DT-SHARED-003: Wire value objects for run and progress

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-006 | run_handle | response | Active run ID and initial state |
| DO-007 | progress_snapshot | response | Stage, percentage, current/total, message |

### DT-SHARED-004: Wire value objects for result and lifecycle

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-008 | run_result | response | Terminal run evidence with output metadata |
| DO-009 | cancel_response | response | Cancellation confirmation |
| DO-010 | retry_response | response | New run handle from retry |
| DO-011 | output_meta | response | MP4 file metadata (size, duration, path) |

### DT-SHARED-005: Wire value objects for errors and terminal state

| ID | Field | Type | Description |
|----|-------|------|-------------|
| DO-012 | api_error_signal | event | Structured error with code, message, retryable flag |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Work tracking and status | [BACKLOG.md](BACKLOG.md) |
