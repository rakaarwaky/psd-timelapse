# Feature Backlog: Web UI tenant

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap.
- In Progress: None.
- Blocked: `API-04` (hosted profile) in modules/api is unbuilt.
- Next Action: Nothing before P3 opens.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-002 | FR-002 | Tenant workspace | P3 | Deferred | No code; tenancy presumes `API-04` in modules/api. | Unassigned | API-04 | 2026-09-17 |

## Blockers

`CLIENT-FR-002` — the hosted profile `API-04` in modules/api must be built first.

## Dependencies

Everything routes through modules/api `API-04` (hosted profile).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Deferred | No tests exist for this unit; the directory holds the FRD only. |
| Scenario evidence | Deferred | HAC-008 defines the acceptance criterion for an unbuilt unit. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; the deferred state is documented here. |
| P3 posture | Idea | Health is On Track: deferral is the designed state, and the gate is the local UI. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: spec-only unit created for the hosted tenant half; `CLIENT-FR-002` row carried over. | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`). | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
