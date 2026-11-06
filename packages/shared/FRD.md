# FRD — shared Feature Unit

**Audience:** Engineers and QA implementing the PSD Timelapse web UI and its integration with the Python API.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

- [ARCHITECTURE.md](../../ARCHITECTURE.md)
- [RULES_AES.md](../../.agents/rules/RULES_AES.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [modules/api/PRD.md](../../modules/api/PRD.md)

## System Overview

`shared/` is the layer every web feature unit builds on: the HTTP client, the single-source-of-truth state hook, the wire value objects, and `styles.css`. It is the only place that knows the API's wire shapes.

```text
Feature units (shell, input, config, run, progress, errors, output)
            ↓ depend on
shared/ (API client + state hook + wire VOs + styles)
            ↓ HTTP/JSON
Python API local profile
```

The unit must not parse PSD files, compute pipeline progress, or import feature-unit components. It keeps no pipeline model of its own: states are opaque strings, and the only classification is the terminal-state set.

Included:

- HTTP client targeting the reconciled route tables below.
- State hook: health polled continuously; progress polled at 1 s only while a run is non-terminal; terminal evidence and output availability fetched once the API reports a terminal state.
- Wire value objects for every request and response body in the route tables.
- Styles shared across all feature units.

Out of scope:

- Rendering any pixel of UI (that belongs to the shell and the surface units).
- Hosted-profile code in a local build.
- PSD parsing, pipeline logic, auth token storage.

## Functional Requirements

### FR-S1: Route-table conformity

**Description:** The client targets exactly the reconciled route tables in § 4 and nothing else.

### FR-S2: State hook as single source of truth

**Description:** The hook mirrors API state for health, progress, and terminal evidence; surfaces consume only via the hook.

## API Contract References

| Method | Input | Output | Error | Description |
|--------|-------|--------|-------|-------------|
| `GET /health` | none | health response | error | API reachability and controller state |
| `GET /config` | none | config response | error | Render configuration |
| `POST /inspect` | inspect request | inspect response | error | PSD layer list with classification |
| `POST /start` | start request | run handle | error | Start a render run |
| `GET /progress/{runId}` | none | progress snapshot | error | Current run progress |
| `POST /cancel` | cancel request | cancel response | error | Cancel active run |
| `POST /retry` | none | retry response | error | Retry failed run |
| `GET /output/{runId}` | none | output metadata | error | MP4 file metadata |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| Python API | bidirectional | HTTP/JSON wire protocol | connection refused, route not found |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| Health poll interval | continuous | `useEffect` polling |
| Progress poll interval | 1 s while run non-terminal | `useEffect` polling |

## Assumptions & Constraints

- States are opaque strings; classification uses only the terminal-state set.

## Glossary

- **Wire value object**: TypeScript interface describing an API request/response body.
- **Terminal state**: `completed`, `failed`, or `cancelled`.
- **Idle state**: API idle before a render starts (`idle`).
