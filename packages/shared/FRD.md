# FRD — shared Feature Unit

**Audience:** Engineers and QA implementing the web UI shared layer: wire VOs, API client protocol, state hook, and utilities used by every feature unit.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The shared layer owns the wire value objects for every API route, the HTTP client contract, and the single-source-of-truth state hook that every feature unit consumes. All feature units read these data shapes; only this layer writes their definitions.

## Functional Requirements

### FR-SHARED-001: Typed wire VOs and read-only state hook

**Description:** Every API response is a typed wire VO; the state hook exposes them read-only via the shared `DashboardSnapshot`.

#### Business Logic

- All API responses are typed wire VOs consumed by every feature unit.
- The state hook exposes data shapes read-only; only the shared layer writes their definitions.
- State classification uses the taxonomy terminal/idle sets so the contract owns the boundary.

#### Edge Cases

- API returns malformed response body.
- State hook accessed before first API response.
- Concurrent feature units reading shared snapshot.

| Aspect | Detail |
|--------|--------|
| Description | Every API response is a typed wire VO; the state hook exposes them read-only via the shared `DashboardSnapshot`. |
| Business Rules | All API responses are typed wire VOs consumed by every feature unit. The state hook exposes data shapes read-only; only the shared layer writes their definitions. State classification uses the taxonomy terminal/idle sets so the contract owns the boundary. |
| Edge Cases | API returns malformed response body. State hook accessed before first API response. Concurrent feature units reading shared snapshot. |
| Capability | Typed wire VOs and read-only state hook for all API responses. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `DashboardRequest` — dashboard operation |
| Output | `DashboardResponse` — ok state plus `DashboardSnapshot` |
| Error | `ApiErrorBody` — structured error with code, message, stage |
| Event | state snapshot updated |
| Test | Typed wire VOs are consumed read-only via the shared state hook; malformed API responses return `ApiErrorBody`. |
| Metric | State hook read latency < 100ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Typed wire VOs are consumed read-only via the shared state hook; malformed API responses return `ApiErrorBody`. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | State hook read latency < 100ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Interface | `IDashboardApiProtocol` — HTTP client contract for health, config, inspect, start, cancel, retry, output, refresh |
| Interface | `IDashboardAggregate` — Aggregate facade with a single `execute()` entry point |
| Interface | `DashboardOrchestratorLifecycle` — Structural lifecycle interface (start/stop polling, subscribe) |
| Type | `DashboardSnapshot` — Read-only state snapshot type |

| Constant | Role |
|----------|------|
| `TERMINAL_STATES` | Terminal pipeline state set |
| `IDLE_STATE` | Idle pipeline state name |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| Data | Wire VOs and domain data model | [DATA.md](DATA.md) |
