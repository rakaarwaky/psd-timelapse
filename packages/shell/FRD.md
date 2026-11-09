# FRD — shell Feature Unit

**Audience:** Engineers and QA implementing the web UI shell and status display.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

`shell/` is the application shell: it mounts the page (`App`) and renders the status surface. It holds no render state of its own; everything it displays comes from the shared state hook, which mirrors the Python API.

## Functional Requirements

### FR-SHELL-001: Shell + API status

**Description:** The shell shall show the connection status of the local Python API and the current controller state, plus the active-run summary.

#### Business Logic

- Poll or request state from the API; do not assume the pipeline is active if the API is unreachable.
- Display an offline banner and disable render controls until the API responds again.
- Mirrors the controller state verbatim; shows active-run summary (run id, state, percentage) exactly as the API reports it.

#### Edge Cases

- API unreachable when shell mounts.
- Controller state transitions mid-view.
- Offline banner shown while render controls disabled.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | `DashboardRequest` — shell state request |
| Output | `DashboardResponse` — shell state plus active-run summary |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Event | shell status updated |
| Error | API unreachable, offline banner shown |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| API reachable | shell panel loads | connection status shown |
| API unreachable | shell panel loads | offline banner shown, render controls disabled |
| controller state transitions | shell polls state | transition reflected verbatim |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Status poll interval | 1s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Interface | `IDashboardApiProtocol` — HTTP client contract for health, config, inspect, start, cancel, retry, output, refresh |
| Type | `DashboardSnapshot` — Read-only state snapshot type |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
