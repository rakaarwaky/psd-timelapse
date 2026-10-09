# FRD — progress Feature Unit

**Status:** P2 local; built. Progress mirrors the API snapshot verbatim.

**Audience:** Engineers and QA implementing progress display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`progress/` (`surface_progress_bar_component.tsx`) displays the current state and progress of the active or most recent render, exactly as the API reports it. The unit owns no progress model.

### 2. Scope
Included:

- Stage, current/total, percentage, and progress message, rendered verbatim from the API snapshot.
- Polling at 1 s while the run is non-terminal; polling stops at terminal states.

Out of scope:

- Computing a separate progress model or re-deriving percentages locally.
- Hosted job progress (P3, spec-only in the jobs/ unit).

## 3. Functional Requirements

- **FR-005**: The unit shall display the current state and progress of the active or most recent render.
  - Progress mirrors the API/System controller state: stage, current/total, percentage, and message are shown verbatim, as reported.
  - Polling is at 1 s while the run is non-terminal; it stops when a terminal state (`COMPLETED`, `FAILED`, or `CANCELLED`) is reached.
  - A transient progress-fetch failure is a non-fatal warning and polling continues, unless the run has already terminated.
  - The unit never calculates a separate progress model.

## 4. API Contract References

- Progress: `GET /api/renders/{run_id}/progress` → `{stage, current, total, percent, message}`. See [shared/FRD.md](../shared/FRD.md) § 4.1.

## 5. Non-functional Requirements

- The bar is a real `role=progressbar` with `aria-valuenow` taken from the API value.
- Transient failures degrade to a warning; they do not corrupt UI state.

### 6. Acceptance Criteria
- **LAC-004**: Progress mirrors Python API/System controller state.

### 7. Testing Strategy
- Component test: each snapshot field is rendered verbatim (no recomputed percentage); polling stops on COMPLETED/FAILED/CANCELLED; a transient fetch failure raises a warning and keeps polling.

## 8. Assumptions & Constraints

- The API `progress` payload is authoritative and monotonic within a run.

## 9. Glossary

- **Progress snapshot**: the `{stage, current, total, percent, message}` object the API reports for a run.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## Integration Points

{...}

## Test Scenarios

{...}
