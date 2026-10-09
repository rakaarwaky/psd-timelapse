# Feature Backlog: Web UI jobs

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
- Next Action: Nothing before P3 opens. URL routing (`/login`, `/jobs`, `/jobs/{id}`) is a P3 task decided when this unit is built; the local app today has no router.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-004 | FR-004 | Job creation and submission | P3 | Deferred | No code; submission presumes the hosted routes in shared FRD § 4.2 (no version segment), which are the API-04 contract. | Unassigned | API-04 | 2026-09-17 |
| CLIENT-FR-005 | FR-005 | Job list | P3 | Deferred | No code; listing would consume `list_runs`, itself deferred as `API-02` in modules/api, and presumes `API-04`. | Unassigned | API-02, API-04 | 2026-09-17 |
| CLIENT-FR-006 | FR-006 | Job detail and progress | P3 | Deferred | No code; presumes the hosted routes in shared FRD § 4.2 (`API-04`). | Unassigned | API-04 | 2026-09-17 |

## Blockers

`CLIENT-FR-004`..`006` — the hosted profile `API-04` in modules/api must be built first.

## Dependencies

Everything routes through modules/api `API-04` (and `API-02` for `list_runs`).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Deferred | No tests exist for this unit; the directory holds the FRD only. |
| Scenario evidence | Deferred | HAC-003..HAC-005 define the acceptance criteria for an unbuilt unit. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; the deferred state is documented here. |
| P3 posture | Idea | Health is On Track: deferral is the designed state, and the gate is the local UI. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: spec-only unit created for the hosted job half; CLIENT-FR-004..006 rows carried over against the un-versioned hosted routes in shared FRD § 4.2 (CLIENT-01 alignment closed). URL routing noted as a P3 task. | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`). | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
