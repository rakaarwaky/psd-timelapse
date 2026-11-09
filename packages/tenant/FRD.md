# FRD — tenant Feature Unit

**Audience:** Engineers and QA implementing the tenant workspace feature in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

`tenant/` will display the authenticated user's tenant workspace: the job list, usage hints, and primary actions — all tenant-scoped data returned by the hosted API.

Included:

- A tenant workspace surface listing tenant-scoped jobs and usage hints.
- Protocol `ITenantWorkspaceProtocol` defines `loadTenantWorkspace`.
- Aggregate `ITenantAggregate` exposes tenant workspace loading.

Out of scope:

- Hosted API implementation (API-04 is upstream in modules/api).
- Multi-tenant switching UI.

## Functional Requirements

### FR-TENANT-001: Tenant workspace

**Description:** The unit shall display the authenticated user's tenant workspace.

#### Business Logic

- Display only tenant-scoped data returned by the API.

#### Edge Cases

- User in multiple tenants.
- Tenant with no previous jobs.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | TenantRequestVO — tenant scope |
| Output | TenantWorkspaceResponse — job list, usage hints, primary actions |
| Protocol | ITenantWorkspaceProtocol defines loadTenantWorkspace. |
| Method | loadTenantWorkspace |
| Event | tenant workspace loaded |
| Error | `403` forbidden or tenant context failure |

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
| Agent      | TenantOrchestrator |
| Aggregate  | ITenantAggregate |
| Method     | loadTenantWorkspace |
| Request    | TenantRequestVO |
| Response   | TenantWorkspaceResponse |

## Reference

| Artifact     | Purpose                                         | Link                       |
|--------------|-------------------------------------------------|----------------------------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
