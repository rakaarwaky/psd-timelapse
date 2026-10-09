# FRD — shared Feature Unit

**Status:** Spec. Shared web-frontend layer: API client, state hook, wire value objects, styles. Local profile built; hosted route contract spec-only.

**Audience:** Engineers and QA implementing the PSD Timelapse web UI and its integration with the Python API.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- Root PRD: `../../PRD.md`
- API FRD: `../../modules/api/FRD.md`
- System FRD: `../../modules/system/FRD.md`
- Sibling units: [shell](../shell/FRD.md), [input](../input/FRD.md), [config](../config/FRD.md), [run](../run/FRD.md), [progress](../progress/FRD.md), [errors](../errors/FRD.md), [output](../output/FRD.md), [auth](../auth/FRD.md), [tenant](../tenant/FRD.md), [upload](../upload/FRD.md), [jobs](../jobs/FRD.md)

## 1. System Overview

`shared/` is the layer every web feature unit builds on: the HTTP client (`surface_shared_api_controller.ts`), the single-source-of-truth state hook (`surface_shared_state_hook.ts`), the wire value objects (`taxonomy_shared_api_vo.ts`), and `styles.css`. It is the only place that knows the API's wire shapes.

```text
Feature units (shell, input, config, run, progress, errors, output)
            ↓ depend on
shared/ (API client + state hook + wire VOs + styles)
            ↓ HTTP/JSON
Python API local profile
```

The unit must not parse PSD files, compute pipeline progress, or import feature-unit components. It keeps no pipeline model of its own: states are opaque strings, and the only classification is the terminal-state set in `taxonomy_shared_api_vo.ts`.

## 3. Functional Requirements

- **FR-S1**: The client targets exactly the reconciled route tables in § 4 and nothing else.
- **FR-S2**: The state hook is the single source of truth for the UI; every displayed value originates from an API response.
- **FR-S3**: A transient fetch failure is non-fatal: it is surfaced as a warning, and polling resumes (see the progress unit for the exact display rule).
- **FR-S4**: The hook accepts its external dependencies (API client, timers) via dependency injection so the layer boundary only crosses taxonomy types.

## 4. API Contract
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one method covering all capabilities |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one row per public method |

## 5. Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## 8. Assumptions & Constraints

- The Python API local profile implements the route table in § 4.1.
- The hosted profile is unbuilt (modules/api `API-04`); § 4.2 is a contract target, not a running service.
- Browser file access is limited: local input is a filesystem path; browser upload exists only in the hosted profile.

## 9. Glossary

- **Local profile**: Python API deployment mode for local UI and local controller operation.
- **Hosted profile**: Python API deployment mode for SaaS usage, auth, tenancy, queue.
- **Run**: One local render execution managed by the System controller.
- **Job**: A hosted render submission that may be queued before becoming active.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.

## 2. Scope

Included:

- HTTP client targeting the reconciled route tables below.
- State hook: health polled continuously; progress polled at 1 s only while a run is non-terminal; terminal evidence and output availability fetched once the API reports a terminal state.
- Wire value objects for every request and response body in the route tables.
- Styles shared across all feature units.

Out of scope:

- Rendering any pixel of UI (that belongs to the shell and the surface units).
- Hosted-profile code in a local build (see § 4.2 and § 5).
- PSD parsing, pipeline logic, auth token storage.

## 6. Acceptance Criteria

Local (renumbered from the P2 dashboard criteria):

| ID | Acceptance criterion |
|---|---|
| LAC-001 | Admin can run one local render from the UI until MP4 is available |
| LAC-002 | Start is disabled while a render is active |
| LAC-003 | A second start request cannot create a second render |
| LAC-004 | Progress mirrors Python API/System controller state |
| LAC-005 | Cancel reaches the Python API and the resulting state is shown |
| LAC-006 | Errors display actionable messages with API error codes |
| LAC-007 | Completed output can be downloaded or accessed locally |
| LAC-008 | The UI works without JWT, accounts, or cloud storage in P2 |
| LAC-009 | The UI does not directly call Scripting, Animator, Compositor, or Renderer internals |
| LAC-010 | Retry after terminal state starts a clean new run through the API |

Hosted (renumbered from the P3 client criteria; spec-only until P3):

| ID | Acceptance criterion |
|---|---|
| HAC-001 | Hosted user can authenticate and access tenant workspace |
| HAC-002 | User can upload a PSD through the client |
| HAC-003 | User can submit a render job through the hosted API |
| HAC-004 | Queued and active job states are visible |
| HAC-005 | Progress mirrors hosted API state |
| HAC-006 | User can cancel a queued or active job when allowed |
| HAC-007 | Completed output can be downloaded through tenant-scoped access |
| HAC-008 | Client does not expose another tenant's jobs or outputs |
| HAC-009 | Client handles quota, upload, and permission errors with actionable messages |
| HAC-010 | Client does not implement pipeline, rendering, encoding, or tenant authorization logic itself |

## 7. Testing Strategy

- Contract tests drive the client against a mocked `fetch` router: request payloads, route table, error-envelope parsing, `VITE_API_BASE` handling.
- State-hook tests run under fake timers: health polling, 1 s progress polling, polling stops at terminal states.
- Feature-unit tests render the real app against the mocked API; the client is never mocked below this layer.
