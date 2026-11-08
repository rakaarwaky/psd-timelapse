# Feature Backlog: Web UI tenant

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Last Updated: 2026-09-17

## Progress Overview

Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap. `{FR-TENANT-002}` spec recorded.
Blocked: `API-04` (hosted profile) in modules/api is unbuilt.
Next Action: Nothing before P3 opens.

## Backlog Status

### FR-TENANT-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-TENANT-002 | FR-TENANT-002 | Tenant workspace | P3 | Deferred | Kept out of v1.0 by design; upstream `API-04` (modules/api) must build the hosted profile first. | Unassigned | API-04 | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
