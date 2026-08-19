# FRD — Local Dashboard Transport Module

**Status:** P1 module; implemented during the dashboard phase after P0 controller hardening.

**Audience:** Engineers designing the local browser-to-controller transport.

## 1. System Overview

The API module is an internal transport boundary for the local web dashboard. It is not a public REST platform, SaaS API, multi-tenant job service, or authentication service. It shall delegate all business behavior to the sequential application controller and must not create a second pipeline implementation.

```text
Local browser dashboard → internal transport → sequential controller
                                         ↘ state/progress/output metadata
```

## 2. Scope

The transport may use local HTTP endpoints, polling, or another local mechanism. The exact transport is an implementation decision for the dashboard phase. The contract is local-only and single-process.

The following are explicitly out of scope: JWT, user accounts, public API versioning, rate limiting, WebSocket platform requirements, MinIO/cloud storage, remote job listing, batch submission, and multi-tenant isolation.

## 3. Functional Requirements

### FR-001: Inspect local input

The dashboard transport shall accept or select one local PSD path through the controller boundary and return validation metadata or an actionable validation error.

### FR-002: Start one render

The transport shall start one sequential render only when the controller is in an idle or terminal state. A second start request while a render is active shall return a conflict-style result without mutating the active run.

### FR-003: Read progress

The transport shall expose the controller's current stage, current value, total value, percentage, message, and terminal error if present. It shall not calculate a second progress model.

### FR-004: Cancel one render

The transport shall forward cancellation to the controller and return the resulting state. It shall not kill unrelated processes or delete files outside the controller's managed working/output paths.

### FR-005: Retrieve output metadata

After completion, the transport shall expose local output path or download metadata for the generated MP4. It shall not upload the file to cloud storage.

## 4. Contract Table

| Operation | Input | Output | Rule |
|---|---|---|---|
| `inspect` | One PSD path | Dimensions, layer summary, validation result | No render starts |
| `start` | PSD path and basic output config | Accepted state or active-run conflict | One active process |
| `progress` | Current controller run | Stage and progress snapshot | Read-only |
| `cancel` | Current controller run | `CANCELLED` or terminal state | Delegates to controller |
| `output` | Completed run | Local MP4 metadata | Only after completion |

## 5. Error Handling

| Scenario | Required behavior |
|---|---|
| Invalid local path | Return validation error without starting render |
| Active render | Return conflict-style result and preserve active state |
| Unknown run | Return not-found-style local result |
| Controller failure | Return sanitized actionable error and preserve controller error context |
| Output unavailable | Return terminal-state error; do not fabricate a download link |

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | Transport operations delegate to one controller contract |
| AC-002 | A second start cannot create a second render |
| AC-003 | Progress mirrors controller state without a duplicate state machine |
| AC-004 | Cancel reaches the controller and exposes the resulting state |
| AC-005 | Completed output is available from the local machine |
| AC-006 | No JWT, rate limiting, cloud storage, or public API contract is required |

## 7. Testing Strategy

Contract tests shall use a fake sequential controller to verify delegation, active-run conflict, progress propagation, cancellation, terminal errors, and output metadata. Browser integration tests belong to the dashboard phase and must not bypass the controller.

## References

[1]: ../../PRD.md "Product requirements for the local dashboard controller"

[2]: ../system/FRD.md "Sequential controller state and progress contract"

[3]: ../../README.md "Developer onboarding and supported surfaces"
