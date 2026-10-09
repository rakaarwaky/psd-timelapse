# Feature Backlog: Web UI auth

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
- Next Action: Nothing before P3 opens. P3 posture: hosted builds are non-functional until the auth/tenant/upload/jobs units are implemented; the recommendation is to fail fast with an explicit message. That is recorded as an open item here, not implemented yet.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-001 | FR-001 | Authentication and session | P3 | Deferred | No code; auth presumes the hosted profile (`API-04` in modules/api), which is unbuilt. | Unassigned | API-04 | 2026-09-17 |
| P3-SAAS | § 2 | Hosted SaaS multi-user: accounts, tenancy, upload, queue, public API, billing states | P3 | Deferred | Kept out of v1.0 by design; upstream `API-04` (modules/api) must build the hosted profile first. | Unassigned | API-04 | 2026-09-17 |

### P3 Posture

Hosted builds are non-functional until the auth/tenant/upload/jobs units are implemented. Recommendation: fail fast with an explicit message when a hosted build hits an unbuilt hosted route. Recorded as an open item; not implemented yet.

## Blockers

`CLIENT-FR-001` and `P3-SAAS` — the hosted profile `API-04` in modules/api must be built first.

## Dependencies

Everything routes through modules/api `API-04` (hosted profile).

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Deferred | No tests exist for this unit; the directory holds the FRD only. |
| Scenario evidence | Deferred | HAC-001 defines the acceptance criterion for an unbuilt unit. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; the deferred state is documented here. |
| P3 posture | Idea | Health is On Track: deferral is the designed state, and the gate is the local UI. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-17 | Merged single web frontend: spec-only unit created for the hosted auth half; `CLIENT-FR-001` and `P3-SAAS` rows carried over; P3 posture (fail-fast message) recorded as open item. | @raka |
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`). | @raka |

## Scenario Evidence

{...}

## Deferred

{...}
