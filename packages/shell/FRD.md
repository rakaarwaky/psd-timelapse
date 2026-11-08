# FRD — shell Feature Unit

**Audience:** Engineers and QA implementing the web UI shell and status display.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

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
| API reachable | shell mounts | connection status shown |
| API unreachable | shell mounts | offline banner shown, controls disabled |
| controller state changes | polling updates | state bar reflects new state verbatim |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Status poll interval | 1s |

## Public Interface

| Interface | Role |
|-----------|------|
| `IDashboardApiProtocol` | HTTP client contract for health, config, inspect, start, cancel, retry, output, refresh |
| `DashboardSnapshot` | Read-only state snapshot type |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
