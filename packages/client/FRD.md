# FRD — client Feature Unit

**Audience:** Engineers and QA implementing the web UI client: API client, error handling, and dashboard orchestrator.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`client/` owns the client capabilities and agent layer: API client, error handling, and the `DashboardOrchestrator` agent that polls the local Python API and drives surface state. No render state is held here — surfaces consume the shared state hook.

Included:

- HTTP client to the local API endpoints.
- Error handling protocol implementation.
- Client agent that polls API state and notifies subscribers.

Out of scope:

- Surface rendering.
- Root composition.

## Functional Requirements

### FR-CLIENT-001: Client API client

**Description:** The unit shall expose an HTTP client for the local Python API endpoints.

#### Business Logic

- Fetch health and configuration endpoints from the local API.
- Convert network failures to normalized error signals.

#### Edge Cases

- API unreachable during health fetch.
- Config endpoint returns empty body.
- Partial config with missing fields.

#### Technical Specification

| Aspect     | Detail                   |
|------------|--------------------------|
| Description | The unit shall expose an HTTP client for the local Python API endpoints. |
| Business Rules | Fetch health and configuration endpoints from the local API. Convert network failures to normalized error signals. |
| Edge Cases | API unreachable during health fetch. Config endpoint returns empty body. Partial config with missing fields. |
| Capability | HTTP client access to local Python API endpoints. |
| Protocol | `IDashboardApiProtocol` |
| Method     | `execute`                |
| Input      | endpoint and query params|
| Output     | parsed API response      |
| Error      | `500` API endpoint failure|
| Event      | api response received    |
| Test | HTTP client validates endpoint connectivity, normalizes network failures into error signals, and degrades gracefully when the API endpoint fails. |
| Metric | API fetch latency < 200ms |

#### Test

| Aspect     | Detail                   |
|------------|--------------------------|
| Test | HTTP client validates endpoint connectivity, normalizes network failures into error signals, and degrades gracefully when the API endpoint fails. |

#### Metric

| Aspect     | Detail                   |
|------------|--------------------------|
| Metric | API fetch latency < 200ms |

### FR-CLIENT-002: Client error handling

**Description:** The unit shall convert thrown errors into consistent error signals.

#### Business Logic

- Errors from the API client are normalized to a consistent error shape.
- Error signals are consumed by surfaces for offline banners and error states.

#### Edge Cases

- Non-Error values thrown.
- Error with missing code or message.

#### Technical Specification

| Aspect     | Detail                   |
|------------|--------------------------|
| Description | The unit shall convert thrown errors into consistent error signals. |
| Business Rules | Errors from the API client are normalized to a consistent error shape. Error signals are consumed by surfaces for offline banners and error states. |
| Edge Cases | Non-Error values thrown. Error with missing code or message. |
| Capability | Error normalization and signal generation. |
| Protocol | `IErrorHandlingProtocol` |
| Method     | `toErrorSignal`          |
| Input      | any thrown or rejected value|
| Output     | normalized error body    |
| Error      | none                     |
| Event      | error normalized         |
| Test | Error handling converts thrown errors into normalized error signals consumed by surfaces for offline banners and error states. |
| Metric | Error conversion 100% |

#### Test

| Aspect     | Detail                   |
|------------|--------------------------|
| Test | Error handling converts thrown errors into normalized error signals consumed by surfaces for offline banners and error states. |

#### Metric

| Aspect     | Detail                   |
|------------|--------------------------|
| Metric | Error conversion 100% |

### FR-CLIENT-003: Client orchestrator

**Description:** The unit shall run the client agent that polls API state and notifies subscribers.

#### Business Logic

- Start and stop periodic polling of API health and config.
- Notify subscribers on state change.
- Implement the client lifecycle interface from taxonomy.

#### Edge Cases

- Polling while API is unreachable.
- Subscribe before first poll.
- Stop on already-stopped orchestrator.

#### Technical Specification

| Aspect     | Detail                   |
|------------|--------------------------|
| Description | The unit shall run the client agent that polls API state and notifies subscribers. |
| Business Rules | Start and stop periodic polling of API health and config. Notify subscribers on state change. Implement the client lifecycle interface from taxonomy. |
| Edge Cases | Polling while API is unreachable. Subscribe before first poll. Stop on already-stopped orchestrator. |
| Capability | Client agent lifecycle orchestration and polling. |
| Protocol | client lifecycle         |
| Method     | start, stop, subscribe   |
| Input      | client snapshot          |
| Output     | client snapshot          |
| Error      | polling failures surfaced|
| Event      | state changed            |
| Test | Client agent polls API state on a periodic interval, notifies subscribers on state change, and handles polling failures as surfaced errors. |
| Metric | Poll interval < 5s |

#### Test

| Aspect     | Detail                   |
|------------|--------------------------|
| Test | Client agent polls API state on a periodic interval, notifies subscribers on state change, and handles polling failures as surfaced errors. |

#### Metric

| Aspect     | Detail                   |
|------------|--------------------------|
| Metric | Poll interval < 5s |

## Public Interface

| Aspect     | Detail                   |
|------------|--------------------------|
| Agent      | `DashboardOrchestrator`  |
| Aggregate  | `IDashboardAggregate`    |
| Method     | `execute`                |
| Request    | `DashboardRequest`       |
| Response   | `DashboardResponse`      |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md] |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md] |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
