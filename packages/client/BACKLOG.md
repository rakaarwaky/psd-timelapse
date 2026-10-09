# Feature Backlog: SaaS Web Client

FRD: [PRD.md](PRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea
Health: On Track
Last Updated: 2026-09-15

## Current Condition

- Done: None — `packages/client/` holds [PRD.md](PRD.md) only, no `src/`, no `package.json`, no tests; that is the intended state for v1.0, not a gap.
- In Progress: None
- Blocked: None
- Next Action: Nothing before the P2 sign-off; when P3 opens, resolve CLIENT-01 first.

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| CLIENT-FR-001 | FR-001 | Authentication and session | P3 | Deferred | No code; auth presumes the hosted profile (`API-04` in modules/api), which is unbuilt. | Unassigned | API-04 | 2026-09-15 |
| CLIENT-FR-002 | FR-002 | Tenant workspace | P3 | Deferred | No code; tenancy presumes `API-04`. | Unassigned | API-04 | 2026-09-15 |
| CLIENT-FR-003 | FR-003 | PSD upload | P3 | Deferred | No code; upload is deferred as `API-03` in modules/api. | Unassigned | API-03, API-04 | 2026-09-15 |
| CLIENT-FR-004 | FR-004 | Job creation and submission | P3 | Deferred | No code; submission presumes the `/api/v1/*` routes PRD § 4 assumes but the API FRD does not define (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |
| CLIENT-FR-005 | FR-005 | Job list | P3 | Deferred | No code; listing would consume `list_runs`, itself deferred as `API-02`. | Unassigned | API-02, API-04 | 2026-09-15 |
| CLIENT-FR-006 | FR-006 | Job detail and progress | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |
| CLIENT-FR-007 | FR-007 | Cancel job | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |
| CLIENT-FR-008 | FR-008 | Retry or resubmit | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |
| CLIENT-FR-009 | FR-009 | Output retrieval | P3 | Deferred | No code; tenant-scoped retrieval presumes `API-04`. | Unassigned | API-04 | 2026-09-15 |
| CLIENT-FR-010 | FR-010 | Hosted error, quota, and entitlement states | P3 | Deferred | No code; quota and entitlement responses exist in no deployed profile (`API-04`). | Unassigned | API-04 | 2026-09-15 |
| P3-SAAS | § 2 | Hosted SaaS multi-user: accounts, tenancy, upload, queue, public API, billing states | P3 | Deferred | The PRD keeps this out of v1.0; upstream `API-04` (modules/api) must build the hosted profile first. | Unassigned | API-04 | 2026-09-15 |
| CLIENT-01 | § 4 | PRD § 4 assumes `/api/v1/*` routes that the API FRD does not define | P3 | Deferred | The PRD marks the shapes "recommended", so this is a spec-alignment task, not a defect — resolve it when P3 starts, not before. | Unassigned | API-04 | 2026-09-15 |

## Blockers

P3-SAAS, CLIENT-01 and FR-001..FR-010 — the P2 dashboard sign-off (`P2-02` in packages/dashboard) is open — @raka reopens P3 scope once P2 closes; the v1.0 gate is the local dashboard, not the hosted client.

## Dependencies

Everything here routes through modules/api `API-04` (hosted profile); nothing in this package can start before the P2 sign-off.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Deferred | No tests exist for this package; the directory holds the PRD only. |
| Scenario evidence | Deferred | PRD § 6 defines AC-001..AC-010 for a client that is not built. |
| Docs | Done | [PRD.md](PRD.md) is specification-only; the deferred state is documented here and in the root backlog. |
| P3 posture | Idea | Health is On Track rather than Blocked: deferral is the designed v1.0 state, and the v1.0 gate is the local dashboard. |

## Deferred

| ID | FRD Ref | Item | Reason |
|---|---|---|---|
| P3-SAAS | § 2 | Hosted SaaS multi-user client | Post-P2 by PRD design; out of v1.0; upstream API-04 unbuilt. |
| CLIENT-01 | § 4 | `/api/v1/*` route alignment with the API FRD | Spec-alignment task; resolve when P3 starts, not before. |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | Backlog decentralized out of root specs (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | Re-verified: directory still holds the PRD only — no `src/`, no tests | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped "build anything" row | @raka |

## Scenario Evidence

{...}
