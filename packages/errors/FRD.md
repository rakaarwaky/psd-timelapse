# FRD — errors Feature Unit

**Audience:** Engineers and QA implementing error display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`errors/` (`<corresponding module file>x`) surfaces the last structured error returned by any API call: code, message, and stage. It is a presentation surface; the unit decides nothing about the pipeline.

Included:

- The last structured error from any API call, with the machine code primary and the message beside it.
- Unknown codes rendered raw (never blank).
- A terminal run error is surfaced from the run result.
- A dismiss control.

Out of scope / spec-only (hosted, P3, unbuilt):

- Hosted quota/entitlement/tenant error states (client FR-010). Marked "hosted, P3, unbuilt".

## Functional Requirements

### FR-ERRORS-006: Error and log display

**Description:** The unit shall display errors and available run diagnostics from the Python API.

#### Business Logic

- The last structured error from any API call is shown: the machine `code` is primary and the human `message` sits beside it (with `stage` when present).
- Unknown codes are rendered raw; nothing renders blank.
- A terminal run error is surfaced in the panel.
- The panel is dismissible.
- The unit shall not conceal controller or pipeline errors.

#### Edge Cases

- Error with no message field.
- Multiple errors in quick succession.
- Dismiss control clicked while error is active.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall display errors and available run diagnostics from the Python API. |
| Business Rules | The last structured error from any API call is shown: the machine `code` is primary and the human `message` sits beside it (with `stage` when present). Unknown codes are rendered raw; nothing renders blank. A terminal run error is surfaced in the panel. The panel is dismissible. The unit shall not conceal controller or pipeline errors. |
| Edge Cases | Error with no message field. Multiple errors in quick succession. Dismiss control clicked while error is active. |
| Capability | Error and log display from the Python API. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `ApiErrorBody` — structured error envelope |
| Output | rendered error panel (code, message, stage) |
| Error | unknown error code rendered raw |
| Event | error displayed |
| Test | Error panel displays structured errors with code primary and message beside it, renders unknown codes raw without blanking, dismisses on user action. |
| Metric | Error display latency < 100ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `ErrorsOrchestrator` |
| Aggregate | `IErrorsAggregate` |
| Method | `execute` |
| Request | `ErrorsRequestVO` |
| Response | `ErrorsResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
