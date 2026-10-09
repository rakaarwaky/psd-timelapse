# FRD — tenant Feature Unit

**Audience:** Engineers and QA planning the hosted SaaS web client tenant workspace.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

- [shared/FRD.md](../shared/FRD.md)
- [auth/FRD.md](../auth/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## System Overview

`tenant/` will display the authenticated user's tenant workspace: the job list, usage hints, and primary actions — all tenant-scoped data returned by the hosted API. No code exists yet; this is a spec-only unit.

#### Scope

Included (P3, spec-only):

- The workspace home with job list, usage hints, and primary actions.
- Display of tenant-scoped data only: user identity, tenant name, job history.

Out of scope:

- Requesting or displaying another tenant's jobs.
- Tenant database ownership, billing calculation, object-storage administration.

## Functional Requirements

- **FR-002 (client)**: The unit shall display the authenticated user's tenant workspace.
  - Display only tenant-scoped data returned by the API.
  - Do not request or display another tenant's jobs.
  - May show user identity, tenant name, and job history.
  - Tenant context failures force re-authentication or show a forbidden/tenant error.
  - Edge cases: a user in multiple tenants (if the API supports it), a tenant with no previous jobs, and unavailable quota/entitlement data.

## API Contract References

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

{

- {...}

## Assumptions & Constraints

- The hosted profile provides tenant context (`API-04` in modules/api), which is unbuilt.

## Glossary

- **Tenant**: the isolated organizational or account scope in hosted mode.
