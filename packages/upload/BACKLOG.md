# Feature Backlog: Web UI upload

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea (spec-only, no `src/`)
Health: On Track
Last Updated: 2026-09-17

## Current Condition

- Done: None — this unit holds [FRD.md](FRD.md) only; no `src/`, no tests. That is the intended spec-only state, not a gap.
- In Progress: None.
- Blocked: `API-03` (upload route) and `API-04` (hosted profile) in modules/api are unbuilt.
- Next Action: Nothing before P3 opens.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-003 | FR-003 | PSD upload | P3 | Deferred | No code; upload is deferred as `API-03` in modules/api, and presumes the hosted profile `API-04`. | Unassigned | API-03, API-04 | 2026-09-17 |

## Blockers

`CLIENT-FR-003` — the upload route (`API-03`) and the hosted profile (`API-04`) in modules/api must be built first.

## Dependencies

Everything routes through modules/api `API-03` + `API-04`.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Deferred | No tests exist for this unit; the directory holds the FRD only. |
| Scenario evidence | Deferred | HAC-002 defines the acceptance criterion for an unbuilt unit. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; the deferred state is documented here. |
| P3 posture | Idea | Health is On Track: deferral is the designed state, and the gate is the local UI. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: spec-only unit created for the hosted upload half; `CLIENT-FR-003` row carried over with `API-03` + `API-04` dependencies. | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`). | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
