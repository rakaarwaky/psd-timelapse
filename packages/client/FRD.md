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
| Input      | endpoint and query params|
| Output     | parsed API response      |
| Protocol | `IDashboardApiProtocol`  |
| Method     | `execute`                |
| Event      | api response received    |
| Error      | `500` API endpoint failure|

#### Test

| Context                  | When Action     | Then Observable Result        |
|--------------------------|-----------------|-------------------------------|
| API endpoint healthy     | client loads    | defaults rendered read-only   |
| API endpoint fails       | client loads    | degrades to unavailable state |

#### Metric

| Target Metric    | Value  |
|------------------|--------|
| API fetch latency| < 200ms|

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
| Input      | any thrown or rejected value|
| Output     | normalized error body    |
| Protocol | `IErrorHandlingProtocol` |
| Method     | `toErrorSignal`          |
| Event      | error normalized         |
| Error      | none                     |

#### Test

| Context                  | When Action     | Then Observable Result        |
|--------------------------|-----------------|-------------------------------|
| Error thrown             | handler called  | normalized error returned     |
| Non-Error value thrown   | handler called  | normalized error returned     |

#### Metric

| Target Metric    | Value  |
|------------------|--------|
| Error conversion | 100%   |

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
| Input      | client snapshot          |
| Output     | client snapshot          |
| Protocol | client lifecycle         |
| Method     | start, stop, subscribe   |
| Event      | state changed            |
| Error      | polling failures surfaced|

#### Test

| Context                  | When Action     | Then Observable Result        |
|--------------------------|-----------------|-------------------------------|
| Polling started          | agent runs      | state updates periodically    |
| Polling stopped          | stop called     | state updates cease           |

#### Metric

| Target Metric    | Value  |
|------------------|--------|
| Poll interval    | < 5s   |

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
| PRD          | Business goals, user stories, and scope         | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
