# FRD — config Feature Unit

**Audience:** Engineers and QA implementing the output configuration display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`config/` (`<corresponding module file>x`) shows the local output configuration the API serves as read-only defaults. The UI does not author or override these values in P2.

Included:

- A read-only panel listing the defaults from `GET /api/config`: `1080×1920`, `30 FPS`, H.264, CRF `18`, `veryfast` preset, `yuv420p` pixel format.

Out of scope:

- Editing or overriding output options (values are locked in P2).
- Hosted quota/entitlement configuration (P3, spec-only).

## Functional Requirements

### FR-CONFIG-003: Output configuration

**Description:** The unit shall expose the basic output configuration supported by the local API as a read-only view.

#### Business Logic

- Use the API-provided defaults when available.
- The default output contract aligns with the PRD and Compositor/Renderer defaults: `1080×1920`, `30 FPS`, H.264, CRF `18`, `veryfast`, `yuv420p`.
- Values are locked in P2: the panel displays them, it does not offer overrides.
- A config-endpoint failure must not block an otherwise valid render: the panel degrades to an empty/unavailable state and Start remains usable.

#### Edge Cases

- Config endpoint returns empty body.
- API unreachable during config fetch.
- Partial config with missing fields.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall expose the basic output configuration supported by the local API as a read-only view. |
| Business Rules | Use the API-provided defaults when available. The default output contract aligns with the PRD and Compositor/Renderer defaults: `1080×1920`, `30 FPS`, H.264, CRF `18`, `veryfast`, `yuv420p`. Values are locked in P2: the panel displays them, it does not offer overrides. A config-endpoint failure must not block an otherwise valid render: the panel degrades to an empty/unavailable state and Start remains usable. |
| Edge Cases | Config endpoint returns empty body. API unreachable during config fetch. Partial config with missing fields. |
| Capability | Read-only output configuration display from the local API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `ConfigRequestVO` — no fields, fetch-only |
| Output | `ConfigResponseVO` — resolution, fps, codec, crf, preset, pixel format |
| Error | `500` config endpoint failure |
| Event | config retrieved |
| Test | Config panel renders defaults read-only when the endpoint is healthy and degrades to empty/unavailable while keeping Start usable when the endpoint fails. |
| Metric | Config fetch latency < 200ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Config panel renders defaults read-only when the endpoint is healthy and degrades to empty/unavailable while keeping Start usable when the endpoint fails. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Config fetch latency < 200ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `ConfigOrchestrator` |
| Aggregate | `IConfigAggregate` |
| Method | `execute` |
| Request | `ConfigRequestVO` |
| Response | `ConfigResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
