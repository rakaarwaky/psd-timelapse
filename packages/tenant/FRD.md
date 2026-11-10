# FRD — tenant Feature Unit

**Audience:** Engineers and QA implementing the tenant workspace feature in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

`tenant/` will display the authenticated user's tenant workspace: the job list, usage hints, and primary actions — all tenant-scoped data returned by the hosted API. The unit never invents a link.

Included:

- A tenant workspace surface listing tenant-scoped jobs and usage hints.
- Protocol `ITenantWorkspaceProtocol` defines `loadTenantWorkspace`.
- Aggregate `ITenantAggregate` exposes tenant workspace loading.

Out of scope:

- Hosted API implementation (API-04 is upstream in modules/api).
- Multi-tenant switching UI.

## Functional Requirements

### FR-TENANT-001: Tenant workspace

**Description:** After completion, the unit shall display the tenant workspace.

#### Business Logic

- Display only tenant-scoped data returned by the API.
- No output link is fabricated for a failed or cancelled context; a terminal non-completed context shows a context-unavailable message.

#### Edge Cases

- `tenant/workspace` reports `available: false`.
- Terminal run is non-completed (failed/cancelled).
- Workspace data clicked before available.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | TenantRequestVO — tenant scope |
| Output | TenantWorkspaceResponse — job list, usage hints, primary actions |
| Protocol | ITenantWorkspaceProtocol defines loadTenantWorkspace. |
| Method | loadTenantWorkspace |
| Event | tenant workspace loaded |
| Error | context unavailable for non-completed run |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `tenant/workspace` available: true | panel loads | tenant-scoped job list shown |
| `tenant/workspace` available: false | panel loads | context-unavailable message |
| Terminal non-completed run | panel loads | no workspace data, unavailable message |
| Data clicked early | before available | unavailable state shown |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Tenant workspace load latency | < 300ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | TenantOrchestrator |
| Aggregate | ITenantAggregate |
| Method | loadTenantWorkspace |
| Request | TenantRequestVO |
| Response | TenantWorkspaceResponse |

## Reference

| Artifact     | Purpose                                         | Link                       |
|--------------|-------------------------------------------------|----------------------------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
