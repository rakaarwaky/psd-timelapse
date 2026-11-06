# Feature Backlog: Web UI upload

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Last Updated: 2026-09-17

## Current Condition

- Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap.
- In Progress: None.
- Blocked: `API-03` (upload route) and `API-04` (hosted profile) in modules/api are unbuilt.
- Next Action: Nothing before P3 opens.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-003 | FR-003 | PSD upload | P3 | Deferred | No code; upload deferred as `API-03` in modules/api; presumes hosted profile `API-04`. | Unassigned | API-03, API-04 | 2026-09-17 |

### P3 Posture

Hosted builds are non-functional until auth/tenant/upload/jobs units are implemented.

## Blockers

`CLIENT-FR-003` — `API-03` and `API-04` in modules/api must be built first.

## Dependencies

- modules/api `API-03` (upload route)
- modules/api `API-04` (hosted profile)

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| DESIGN | Visual and interaction contract | N/A |
