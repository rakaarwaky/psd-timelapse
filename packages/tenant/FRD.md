# FRD — tenant Feature Unit

**Audience:** Engineers and QA planning the hosted SaaS web client tenant workspace.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`tenant/` will display the authenticated user's tenant workspace: the job list, usage hints, and primary actions — all tenant-scoped data returned by the hosted API. No code exists yet; this is a spec-only unit.

Included (P3, spec-only):

- The workspace home with job list, usage hints, and primary actions.
- Display of tenant-scoped data only: user identity, tenant name, job history.

Out of scope:

- Requesting or displaying another tenant's jobs.
- Tenant database ownership, billing calculation, object-storage administration.

## Functional Requirements

### FR-TENANT-002: Tenant workspace

**Description:** The unit shall display the authenticated user's tenant workspace.

#### Business Logic
- Display only tenant-scoped data returned by the API.
- Do not request or display another tenant's jobs.
- May show user identity, tenant name, and job history.
- Tenant context failures force re-authentication or show a forbidden/tenant error.
- Edge cases: a user in multiple tenants (if the API supports it), a tenant with no previous jobs, and unavailable quota/entitlement data.

#### Edge Cases
- User in multiple tenants.
- Tenant with no previous jobs.
- Quota/entitlement data unavailable.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `TenantRequestVO` — tenant scope |
| **Output** | `TenantResponseVO` — job list, usage hints, primary actions |
| **Protocol** | `IDashboardApiProtocol` |
| **Method** | `execute` |
| **Event** | tenant workspace loaded |
| **Error** | `403` forbidden or tenant context failure |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| authenticated tenant | panel loads | tenant-scoped job list shown |
| tenant context fails | panel loads | re-authentication or forbidden error |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Tenant workspace load latency | < 300ms |

## Public Interface

| Aspect     | Detail            |
|------------|-------------------|
| Agent      | `TenantOrchestrator` |
| Aggregate  | `ITenantAggregate`   |
| Method     | `execute`          |
| Request    | `TenantRequestVO`   |
| Response   | `TenantResponseVO`  |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules                    | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD          | Feature specification and contract              | [FRD.md](FRD.md) |
