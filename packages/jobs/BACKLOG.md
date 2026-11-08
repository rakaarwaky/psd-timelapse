# Feature Backlog: Web UI jobs

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Last Updated: 2026-09-17

## Progress Overview

Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap. `{FR-JOBS-004}` `{FR-JOBS-005}` `{FR-JOBS-006}` specs recorded.
Blocked: `API-04` (hosted profile) in modules/api is unbuilt.

## Backlog Status

### FR-JOBS-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-JOBS-004 | FR-JOBS-004 | Job creation and submission | P3 | Deferred | No code; submission presumes the hosted routes in shared FRD § 4.2 (no version segment), which are the API-04 contract. | Unassigned | API-04 | 2026-09-17 |

### FR-JOBS-005

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-JOBS-005 | FR-JOBS-005 | Job list | P3 | Deferred | No code; listing would consume `list_runs`, itself deferred as `API-02` in modules/api, and presumes `API-04`. | Unassigned | API-02, API-04 | 2026-09-17 |

### FR-JOBS-006

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-JOBS-006 | FR-JOBS-006 | Job detail and progress | P3 | Deferred | No code; presumes the hosted routes in shared FRD § 4.2 (`API-04`). | Unassigned | API-04 | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
