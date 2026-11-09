# FRD — input Feature Unit

**Audience:** Engineers and QA implementing PSD input selection and inspection in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`input/` (`<corresponding module file>x`) lets an admin select one local PSD by filesystem path and inspect it before a render. Inspection is delegated to the Python API; the browser never parses a PSD.

Included:

- A local PSD path field + **Inspect** action posting `POST /api/inspect`.
- The layer summary returned by the API, rendered verbatim.
- Gating: a render may not start from an uninspected or invalid input.

Out of scope:

- Browser upload of a PSD — that is the hosted-only flow and lives in the [upload/ unit](../upload/FRD.md), not here.
- PSD validation logic (owned by the API/pipeline).

## Functional Requirements

### FR-INPUT-002: Input selection and inspection

**Description:** The unit shall allow the admin to select one local PSD and inspect it before rendering.

#### Business Logic

- Input: a local PSD filesystem path (the primary P2 local flow; browser upload is hosted-only, P3).
- Output: the API's inspection result — layer summary, or a validation error.
- Delegate inspection to `POST /api/inspect`; do not parse PSD files in the browser.
- Do not start a render from an invalid or uninspected input.
- Inspection errors are shown as actionable validation messages (code + message + stage).
- Edge cases: unsupported extension, missing file, corrupt PSD.

#### Edge Cases

- Unsupported file extension selected.
- Missing or inaccessible file path.
- Corrupt PSD file passed to inspect.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall allow the admin to select one local PSD and inspect it before rendering. |
| Business Rules | Input: a local PSD filesystem path. Output: the API's inspection result — layer summary, or a validation error. Delegate inspection to `POST /api/inspect`; do not parse PSD files in the browser. Do not start a render from an invalid or uninspected input. Inspection errors are shown as actionable validation messages (code + message + stage). Edge cases: unsupported extension, missing file, corrupt PSD. |
| Edge Cases | Unsupported file extension selected. Missing or inaccessible file path. Corrupt PSD file passed to inspect. |
| Capability | PSD input selection and inspection via the local API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `InputRequestVO` — local PSD filesystem path |
| Output | `InputResponseVO` — layer summary or validation error |
| Error | validation error with code + message + stage |
| Event | inspection completed |
| Test | Inspection validates local PSD path input, renders layer summary verbatim, shows actionable validation messages for invalid/missing/corrupt inputs. |
| Metric | Inspect latency < 1000ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Inspection validates local PSD path input, renders layer summary verbatim, shows actionable validation messages for invalid/missing/corrupt inputs. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Inspect latency < 1000ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `InputOrchestrator` |
| Aggregate | `IInputAggregate` |
| Method | `execute` |
| Request | `InputRequestVO` |
| Response | `InputResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
