# Feature Backlog: Web UI auth

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Last Updated: 2026-09-17

## Progress Overview

Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap. `{FR-AUTH-001}` spec recorded.
In Progress: None.
Blocked: `API-04` (hosted profile) in modules/api is unbuilt.
Next Action: Nothing before P3 opens. P3 posture: hosted builds are non-functional until the auth/tenant/upload/jobs units are implemented; the recommendation is to fail fast with an explicit message. That is recorded as an open item here, not implemented yet.

## Backlog Status

### FR-AUTH-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| FR-AUTH-001 | FR-AUTH-001 | Authentication and session | P3 | Deferred | No code; auth presumes the hosted profile (`API-04` in modules/api), which is unbuilt. | Unassigned | API-04 | 2026-09-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
