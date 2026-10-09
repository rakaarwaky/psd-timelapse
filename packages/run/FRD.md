# FRD — run Feature Unit

**Status:** P2 local; built. Start / cancel / retry of one local render. Hosted job cancel + retry are spec-only (P3).

**Audience:** Engineers and QA implementing render start, cancel, and retry in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [jobs/FRD.md](../jobs/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [jobs/FRD.md](../jobs/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`run/` (`surface_run_controls_component.tsx`) exposes the three run lifecycle actions against the local API: start, cancel, and retry. Every action delegates to the Python API; the unit owns no run state of its own.

#### 2. Scope
Included (P2, local, built):

- Start one render (FR-004).
- Cancel the active render (FR-007).
- Retry after a terminal state (FR-009).

Out of scope / spec-only (hosted, P3, unbuilt):

- Cancel a hosted job (client FR-007) and retry/resubmit a hosted job (client FR-008). These are the HAC-side notes for this unit; they live in the [jobs/](../jobs/FRD.md) and [auth/](../auth/FRD.md) units and are not implemented yet.

## 3. Functional Requirements

- **FR-004 — Start one render.**
  - Enabled only when the controller is idle or in a terminal state and input is valid.
  - Disabled while a render is active (including a render started outside this UI, e.g. via CLI).
  - Single-flight: no double submit. A `409 ACTIVE_JOB_CONFLICT` is surfaced as code + message (with the API state refreshed) and no second run is adopted.
- **FR-007 — Cancel active render.**
  - The cancel control is visible only while a run is active.
  - Cancellation is delegated to `POST /api/renders/{run_id}/cancel`; the unit never kills browser-side timers as a substitute.
  - If the API is unreachable when cancel is requested, the last known state is preserved and an actionable offline error is shown (no silent retry loop).
- **FR-009 — Retry after terminal state.**
  - After `COMPLETED`, `FAILED`, or `CANCELLED`, retry creates a new logical run via `POST /api/renders/{run_id}/retry`.
  - The new `run_id` is adopted and previous terminal evidence is dropped; polling moves to the new run.
  - The previous error state does not block a new run unless the API still reports an active state.
- **Hosted half (spec-only, P3, unbuilt)**: cancel a queued/active job (`POST /api/jobs/{id}/cancel`) and retry/resubmit a terminal job (`POST /api/jobs/{id}/retry` or a new job). Marked "hosted, P3, unbuilt"; see [jobs/FRD.md](../jobs/FRD.md).

## 4. API Contract References
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |
### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## 5. Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

{
- {...}

## 8. Assumptions & Constraints

- The API enforces single-flight; the UI reflects the 409 rather than fighting it.
- Hosted job routes are not built (`API-04`); the hosted half is a spec note only.

## 8. Assumptions & Constraints

- The API enforces single-flight; the UI reflects the 409 rather than fighting it.
- Hosted job routes are not built (`API-04`); the hosted half is a spec note only.

## 9. Glossary

- **Single-flight**: at most one active render per API process; concurrent start attempts get `409 ACTIVE_JOB_CONFLICT`.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.

## 9. Glossary

- **Single-flight**: at most one active render per API process; concurrent start attempts get `409 ACTIVE_JOB_CONFLICT`.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.

## 2. Scope

Included (P2, local, built):

- Start one render (FR-004).
- Cancel the active render (FR-007).
- Retry after a terminal state (FR-009).

Out of scope / spec-only (hosted, P3, unbuilt):

- Cancel a hosted job (client FR-007) and retry/resubmit a hosted job (client FR-008). These are the HAC-side notes for this unit; they live in the [jobs/](../jobs/FRD.md) and [auth/](../auth/FRD.md) units and are not implemented yet.

#### 6. Acceptance Criteria
- **LAC-002**: Start is disabled while a render is active.
- **LAC-003**: A second start request cannot create a second render.
- **LAC-005**: Cancel reaches the Python API and the resulting state is shown.
- **LAC-010**: Retry after terminal state starts a clean new run through the API.
- **HAC-006 / HAC (retry)**: hosted cancel + retry — spec-only, P3, unbuilt.

#### 7. Testing Strategy
- Start: enabled-state matrix (idle/terminal + valid input), double-click posts once, 409 renders code + message with no run adopted.
- Cancel: the cancel route is called, the resulting state is mirrored, no fabricated output.
- Retry: the new `run_id` is adopted and the old run is no longer polled.
