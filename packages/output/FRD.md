# FRD — output Feature Unit

**Audience:** Engineers and QA implementing MP4 output retrieval in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`output/` (`<corresponding module file>x`) exposes the generated MP4 after a run completes. The download link is gated on the API's `output/meta` response; the unit never invents a link.

Included:

- A download link shown only when `GET /api/renders/{run_id}/output/meta` reports `available: true`.
- The local output path and size, as the API reports them.

Out of scope / spec-only (hosted, P3, unbuilt):

- Tenant-scoped output retrieval (client FR-009). Marked "hosted, P3, unbuilt".

## Functional Requirements

### FR-OUTPUT-008: Output retrieval

**Description:** After completion, the unit shall expose the generated MP4 output.

#### Business Logic

- The download link appears only when `output/meta` reports `available: true`.
- No download link is fabricated for a failed or cancelled run; a terminal non-completed run shows an output-unavailable message.
- The output remains local in P2: the panel shows the local path alongside the link.

#### Edge Cases

- `output/meta` reports `available: false`.
- Terminal run is non-completed (failed/cancelled).
- Download link clicked before output available.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | After completion, the unit shall expose the generated MP4 output. |
| Business Rules | The download link appears only when `output/meta` reports `available: true`. No download link is fabricated for a failed or cancelled run; a terminal non-completed run shows an output-unavailable message. The output remains local in P2: the panel shows the local path alongside the link. |
| Edge Cases | `output/meta` reports `available: false`. Terminal run is non-completed (failed/cancelled). Download link clicked before output available. |
| Capability | MP4 output retrieval and download link display. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `OutputRequestVO` — run id |
| Output | `OutputResponseVO` — download link, path, size |
| Error | output unavailable for non-completed run |
| Event | output retrieved |
| Test | Output panel shows download link only when `output/meta` is available and shows output-unavailable message for non-completed or unavailable runs. |
| Metric | Output meta fetch latency < 300ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Output panel shows download link only when `output/meta` is available and shows output-unavailable message for non-completed or unavailable runs. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Output meta fetch latency < 300ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `OutputOrchestrator` |
| Aggregate | `IOutputAggregate` |
| Method | `execute` |
| Request | `OutputRequestVO` |
| Response | `OutputResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
