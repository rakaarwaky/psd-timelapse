# DATA — shared

## Reference

- PRD: [../../PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## Data Overview

This kernel manages the wire value objects for every API route, the HTTP client contract, and the single-source-of-truth state hook that every feature unit consumes. The shared layer owns the domain language of the web UI's communication with the Python API. All feature units read these data shapes; only this layer writes their definitions.

## Data Domain

| ID | Field | Type | Description |
|---|---|---|---|
| DO-001 | health_response | response | API health status (reachable, state) |
| DO-002 | config_response | response | Render configuration (width, fps, crf) |
| DO-003 | inspect_request | request | PSD input path for inspection |
| DO-004 | inspect_response | response | Layer list with classification and geometry |
| DO-005 | start_request | request | PSD input path and optional output path |
| DO-006 | run_handle | response | Active run ID and initial state |
| DO-007 | progress_snapshot | response | Stage, percentage, current/total, message |
| DO-008 | run_result | response | Terminal run evidence with output metadata |
| DO-009 | cancel_response | response | Cancellation confirmation |
| DO-010 | retry_response | response | New run handle from retry |
| DO-011 | output_meta | response | MP4 file metadata (size, duration, path) |
| DO-012 | api_error_signal | event | Structured error with code, message, stage, status |
| DO-013 | terminal_state | vo | Terminal state enum (completed/failed/cancelled) |
| DO-014 | dashboard_deps | vo | DI bundle for state hook (api, baseUrl, toErrorSignal) |
| DO-015 | dashboard_controller | vo | UI state bundle (health, run, config, inspect, progress, result) |

## Assumptions & Constraints

- All types cross the layer boundary only via taxonomy_shared_api_vo.
- The API client and state hook accept all external dependencies via DI.
- No pipeline model: states are opaque strings; only classification is terminal-state set.
- Data shapes must survive refactor without document updates.
