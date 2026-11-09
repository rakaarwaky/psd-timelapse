# FRD — run Feature Unit

**Audience:** Engineers and QA implementing render start, cancel, and retry in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`run/` (`<corresponding module file>x`) exposes the three run lifecycle actions against the local API: start, cancel, and retry. Every action delegates to the Python API; the unit owns no run state of its own.

Included (P2, local, built):

- Start one render (FR-RUN-004).
- Cancel the active render (FR-RUN-007).
- Retry after a terminal state (FR-RUN-009).

Out of scope / spec-only (hosted, P3, unbuilt):

## Functional Requirements

### FR-RUN-004: Start one render

**Description:** Start one render when the controller is idle or in a terminal state and input is valid.

#### Business Logic

- Enabled only when the controller is idle or in a terminal state and input is valid.
- Disabled while a render is active (including a render started outside this UI, e.g. via CLI).
- Single-flight: no double submit. A `409 ACTIVE_JOB_CONFLICT` is surfaced as code + message (with the API state refreshed) and no second run is adopted.

#### Edge Cases

- Controller busy when start requested.
- `409 ACTIVE_JOB_CONFLICT` returned by API.
- Input invalid at start time.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Start one render when the controller is idle or in a terminal state and input is valid. |
| Business Rules | Enabled only when the controller is idle or in a terminal state and input is valid. Disabled while a render is active (including a render started outside this UI, e.g. via CLI). Single-flight: no double submit. A `409 ACTIVE_JOB_CONFLICT` is surfaced as code + message (with the API state refreshed) and no second run is adopted. |
| Edge Cases | Controller busy when start requested. `409 ACTIVE_JOB_CONFLICT` returned by API. Input invalid at start time. |
| Capability | Start one render through the local API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `RunRequestVO` — start operation |
| Output | `RunResponseVO` — new run handle |
| Error | `409` active job conflict |
| Event | render started |
| Test | Start renders when controller is idle with valid input, prevents double submit when render already active, and surfaces `409 ACTIVE_JOB_CONFLICT` as code + message. |
| Metric | Start latency < 500ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Start renders when controller is idle with valid input, prevents double submit when render already active, and surfaces `409 ACTIVE_JOB_CONFLICT` as code + message. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Start latency < 500ms |

### FR-RUN-007: Cancel active render

**Description:** Cancel the active render when one is running.

#### Business Logic

- The cancel control is visible only while a run is active.
- Cancellation is delegated to `POST /api/renders/{run_id}/cancel`; the unit never kills browser-side timers as a substitute.
- If the API is unreachable when cancel is requested, the last known state is preserved and an actionable offline error is shown (no silent retry loop).

#### Edge Cases

- API unreachable when cancel requested.
- Run already terminal when cancel clicked.
- Cancel clicked rapidly multiple times.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Cancel the active render when one is running. |
| Business Rules | Cancellation is delegated to `POST /api/renders/{run_id}/cancel`; the unit never kills browser-side timers as a substitute. If the API is unreachable when cancel is requested, the last known state is preserved and an actionable offline error is shown (no silent retry loop). |
| Edge Cases | API unreachable when cancel requested. Run already terminal when cancel clicked. Cancel clicked rapidly multiple times. |
| Capability | Cancel active render through the local API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `RunRequestVO` — cancel operation |
| Output | `RunResponseVO` — cancellation result |
| Error | API unreachable, offline error shown |
| Event | render cancelled |
| Test | Cancel delegates to the API, preserves last known state and shows offline error when unreachable, with no silent retry loop. |
| Metric | Cancel latency < 500ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Cancel delegates to the API, preserves last known state and shows offline error when unreachable, with no silent retry loop. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Cancel latency < 500ms |

### FR-RUN-009: Retry after terminal state

**Description:** Retry after `COMPLETED`, `FAILED`, or `CANCELLED` by creating a new logical run.

#### Business Logic

- Retry creates a new logical run via `POST /api/renders/{run_id}/retry`.
- The new `run_id` is adopted and previous terminal evidence is dropped; polling moves to the new run.

#### Edge Cases

- Retry after COMPLETED state.
- Retry after FAILED state.
- Retry after CANCELLED state.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Retry after `COMPLETED`, `FAILED`, or `CANCELLED` by creating a new logical run. |
| Business Rules | Retry creates a new logical run via `POST /api/renders/{run_id}/retry`. The new `run_id` is adopted and previous terminal evidence is dropped; polling moves to the new run. |
| Edge Cases | Retry after COMPLETED state. Retry after FAILED state. Retry after CANCELLED state. |
| Capability | Retry after terminal run state via the local API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `RunRequestVO` — retry operation |
| Output | `RunResponseVO` — new run handle |
| Error | terminal state not retryable |
| Event | retry initiated |
| Test | Retry creates a new run and moves polling to it after terminal state; rejects retry from non-terminal state. |
| Metric | Retry latency < 500ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Retry creates a new run and moves polling to it after terminal state; rejects retry from non-terminal state. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Retry latency < 500ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `RunOrchestrator` |
| Aggregate | `IRunAggregate` |
| Method | `execute` |
| Request | `RunRequestVO` |
| Response | `RunResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
