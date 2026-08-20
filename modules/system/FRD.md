# FRD — System Module

**Status:** P0 contract baseline

**Audience:** Engineers and QA implementing the local process controller and cross-cutting services.

## 1. System Overview

The System module owns cross-cutting concerns for one local sequential render: typed configuration, structured logging, local paths, progress aggregation, cancellation signaling, and process-state observability. It does not own PSD analysis, animation, pixel composition, or MP4 encoding.

Only one render job may be active at a time. Intra-run parallelism is permitted only as an implementation detail when it preserves the external job contract, determinism, and completion order. The product deliberately does not require batch queues, parallel workers, scheduling, distributed locks, Redis, multi-tenant storage, or cloud coordination. Any legacy queue or lock code is not part of the P0 acceptance contract.

```text
local config + local paths + structured logs
              ↓
      one sequential controller
              ↓
 state/progress/cancel/error → dashboard or CLI surface
```

## 2. Functional Requirements

### FR-001: Load typed local configuration

The module shall provide validated defaults for output dimensions, frame rate, codec, quality, local output paths, and temporary working paths. Configuration loading shall not require a remote service.

### FR-002: Provide structured logging

The module shall emit structured records containing stage, severity, message, and optional context such as input path, output path, frame index, or error identifier. Logging failure must not conceal the primary pipeline error.

### FR-003: Represent process state

The controller shall expose explicit states:

```text
IDLE → VALIDATING → PLANNING → ANIMATING → COMPOSITING → ENCODING → COMPLETED
```

Failure transitions to `FAILED`; caller cancellation transitions to `CANCELLED`. A second render request must be rejected while an active state is in progress.

### FR-004: Aggregate progress

Progress shall expose stage, current value, total value, percentage, and human-readable message. Progress updates must be monotonic within a render and must be consumable by a local dashboard or developer CLI.

### FR-005: Handle cancellation and cleanup

Cancellation shall be observed at sequential stage/frame boundaries. The controller shall stop starting new work, cancel the encoder when active, remove partial output, and expose `CANCELLED` with a clear message.

### FR-006: Support retry after terminal state

After `COMPLETED`, `FAILED`, or `CANCELLED`, the controller may be invoked again with a new or repeated input. Temporary state from a prior run must not leak into the next run.

## 3. State and Error Contract

| State                          | Meaning                      | New render allowed |
| ------------------------------ | ---------------------------- | -----------------: |
| `IDLE`                       | No render has started        |                Yes |
| `VALIDATING` to `ENCODING` | Active sequential render     |                 No |
| `COMPLETED`                  | Output is available          |                Yes |
| `FAILED`                     | Render stopped with an error |                Yes |
| `CANCELLED`                  | Render stopped by caller     |                Yes |

| Error scenario       | Required behavior                                                         |
| -------------------- | ------------------------------------------------------------------------- |
| Invalid input        | Reject before planning and expose validation error                        |
| Active render exists | Reject second request without mutating active state                       |
| Encoding failure     | Cancel encoder, remove partial output, transition to`FAILED`            |
| User cancellation    | Remove partial output and transition to`CANCELLED`                      |
| Logging failure      | Preserve primary operation result and continue with safe fallback logging |

## 4. Non-functional Requirements

The controller shall be local-first, deterministic, observable, and testable without Redis or an external scheduler. State transitions and cancellation shall be unit-testable. The module must satisfy repository lint, type, security, build, and AES gates without bypass comments.

## 5. Acceptance Criteria

| ID     | Acceptance criterion                                                        |
| ------ | --------------------------------------------------------------------------- |
| AC-001 | All documented states are observable in the P0 integration test             |
| AC-002 | A second render is rejected while the first is active                       |
| AC-003 | Progress is monotonic and includes stage/current/total/message              |
| AC-004 | Cancellation removes partial output and exposes`CANCELLED`                |
| AC-005 | Failure exposes an actionable message and permits a later retry             |
| AC-006 | No queue, scheduler, distributed lock, or remote service is required for P0 |

## 6. Testing Strategy

Unit tests cover configuration defaults, state transitions, progress aggregation, cancellation, re-entrancy, and cleanup. Integration tests cover the controller across PSD validation, planning, animation, composition, encoding, and terminal states.

## References

[1]: ../../PRD.md
[2]: ../compositor/FRD.md
[3]: ../../tests/integration/test_p0_psd_to_mp4.py
