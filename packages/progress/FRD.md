# FRD — progress Feature Unit

**Audience:** Engineers and QA implementing progress display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`progress/` (`<corresponding module file>x`) displays the current state and progress of the active or most recent render, exactly as the API reports it. The unit owns no progress model.

Included:

- Stage, current/total, percentage, and progress message, rendered verbatim from the API snapshot.
- Polling at 1 s while the run is non-terminal; polling stops at terminal states.

Out of scope:

- Computing a separate progress model or re-deriving percentages locally.
- Hosted job progress (P3, spec-only in the jobs/ unit).

## Functional Requirements

### FR-PROGRESS-005: State and progress display

**Description:** The unit shall display the current state and progress of the active or most recent render.

#### Business Logic

- Progress mirrors the API/System controller state: stage, current/total, percentage, and message are shown verbatim, as reported.
- Polling is at 1 s while the run is non-terminal; it stops when a terminal state (`COMPLETED`, `FAILED`, or `CANCELLED`) is reached.
- A transient progress-fetch failure is a non-fatal warning and polling continues, unless the run has already terminated.
- The unit never calculates a separate progress model.

#### Edge Cases

- Progress fetch fails transiently.
- Run reaches terminal state mid-poll.
- Percentage exceeds 100 due to API anomaly.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall display the current state and progress of the active or most recent render. |
| Business Rules | Progress mirrors the API/System controller state: stage, current/total, percentage, and message are shown verbatim, as reported. Polling is at 1 s while the run is non-terminal; it stops when a terminal state (`COMPLETED`, `FAILED`, or `CANCELLED`) is reached. A transient progress-fetch failure is a non-fatal warning and polling continues, unless the run has already terminated. The unit never calculates a separate progress model. |
| Edge Cases | Progress fetch fails transiently. Run reaches terminal state mid-poll. Percentage exceeds 100 due to API anomaly. |
| Capability | State and progress display for active renders from the API snapshot. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `ProgressRequestVO` — run id |
| Output | `ProgressResponseVO` — stage, current/total, percentage, message |
| Error | transient fetch failure (non-fatal warning) |
| Event | progress updated |
| Test | Progress panel mirrors API state verbatim at 1s polling while non-terminal, stops polling at terminal states, and never calculates a separate progress model. |
| Metric | Progress poll interval 1s |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Progress panel mirrors API state verbatim at 1s polling while non-terminal, stops polling at terminal states, and never calculates a separate progress model. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Progress poll interval 1s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `ProgressOrchestrator` |
| Aggregate | `IProgressAggregate` |
| Method | `execute` |
| Request | `ProgressRequestVO` |
| Response | `ProgressResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
