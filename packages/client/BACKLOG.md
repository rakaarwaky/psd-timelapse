# Feature Backlog: SaaS Web Client

FRD: [PRD.md](PRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Idea
Last Updated: 2026-09-15

## Progress Overview

Done: None — `packages/client/` holds [PRD.md](PRD.md) only, no `src/`, no `package.json`, no tests; that is the intended state for v1.0, not a gap.
In Progress: None.
Blocked: None.
Next Action: Nothing before the P2 sign-off; when P3 opens, resolve CLIENT-01 first.

## Backlog Status

### CLIENT-FR-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-001 | FR-001 | Authentication and session | P3 | Deferred | No code; auth presumes the hosted profile (`API-04` in modules/api), which is unbuilt. | Unassigned | API-04 | 2026-09-15 |

### CLIENT-FR-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-002 | FR-002 | Tenant workspace | P3 | Deferred | No code; tenancy presumes `API-04`. | Unassigned | API-04 | 2026-09-15 |

### CLIENT-FR-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-003 | FR-003 | PSD upload | P3 | Deferred | No code; upload is deferred as `API-03` in modules/api. | Unassigned | API-03, API-04 | 2026-09-15 |

### CLIENT-FR-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-004 | FR-004 | Job creation and submission | P3 | Deferred | No code; submission presumes the `/api/v1/*` routes PRD § 4 assumes but the API FRD does not define (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |

### CLIENT-FR-005

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-005 | FR-005 | Job list | P3 | Deferred | No code; listing would consume `list_runs`, itself deferred as `API-02`. | Unassigned | API-02, API-04 | 2026-09-15 |

### CLIENT-FR-006

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-006 | FR-006 | Job detail and progress | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |

### CLIENT-FR-007

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-007 | FR-007 | Cancel job | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |

### CLIENT-FR-008

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-008 | FR-008 | Retry or resubmit | P3 | Deferred | No code; presumes PRD § 4 routes (CLIENT-01). | Unassigned | API-04, CLIENT-01 | 2026-09-15 |

### CLIENT-FR-009

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-009 | FR-009 | Output retrieval | P3 | Deferred | No code; tenant-scoped retrieval presumes `API-04`. | Unassigned | API-04 | 2026-09-15 |

### CLIENT-FR-010

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---|---|---|---|---|---|
| CLIENT-FR-010 | FR-010 | Hosted error, quota, and entitlement states | P3 | Deferred | No code; quota and entitlement responses exist in no deployed profile (`API-04`). | Unassigned | API-04 | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG | Progress and remaining work | [BACKLOG.md](BACKLOG.md) |
