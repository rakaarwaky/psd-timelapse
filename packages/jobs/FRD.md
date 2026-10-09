# FRD — jobs Feature Unit

**Status:** P3 hosted; spec-only, unbuilt (no `src/`). Hosted job creation, list, and detail/progress.

**Audience:** Engineers and QA planning hosted render jobs in the SaaS web client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [upload/FRD.md](../upload/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`jobs/` will manage hosted render jobs: create/submit one, list the tenant's jobs, and show one job's detail and progress. The unit is a transport and presentation layer; it never renders locally and never implements pipeline, rendering, encoding, or tenant authorization logic. No code exists yet; this is a spec-only unit.

URL routing (`/login`, `/jobs`, `/jobs/{id}`) is a P3 task decided when this unit is built. Today's local app has no router: it is a single page using react + react-dom only.

### 2. Scope
Included (P3, spec-only):

- Job creation and submission (FR-004): submit a render job from an uploaded asset and selected output options; show the `QUEUED` state when the backend accepted but not started the job; no local rendering; rely on the API for queue/execution policy; idempotency-key support for duplicate-submission safety.
- Job list (FR-005): the tenant-scoped job history and active jobs; refresh or poll for state changes; no mutation of job state from the list view; respect API pagination/filtering.
- Job detail and progress (FR-006): state, stage, progress, queued position, error details, and output status for one job; mirror hosted API state; no local progress model; poll or use server push when provided.

Out of scope:

- Local rendering, PSD parsing, compositing, encoding, tenant database ownership, billing.

## 3. Functional Requirements

- **FR-004 (client)**: The unit shall submit a render job using an uploaded PSD asset and selected output options.
  - No local rendering; queue and execution policy decisions come from the API.
  - Show `QUEUED` when the hosted backend accepted but has not started the job.
  - Support an idempotency key so a double-click does not create two jobs.
  - Edge cases: expired uploaded asset, invalid output configuration, quota exceeded, duplicate double-click submission.
- **FR-005 (client)**: The unit shall display tenant-scoped job history and active jobs.
  - Refresh or poll for state changes; do not mutate job state from the list view except through explicit API actions.
  - Respect pagination or filtering provided by the API.
  - Edge cases: no jobs, many jobs requiring pagination, state changing while the list is visible.
  - List fetch failures show a retryable error state.
- **FR-006 (client)**: The unit shall show detailed status for one selected job.
  - Progress mirrors hosted API state; the client does not calculate pipeline progress locally.
  - May poll or use server-push if provided by the API.
  - Edge cases: job queued, job completed between polls, job failed with actionable error, job cancelled.
  - Progress fetch failures show a stale-state warning or a retry control.

## 4. API Contract References
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |
### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## 5. Non-functional Requirements

- No duplication of submissions on network retries or double-clicks.
- Tenant isolation: only the current tenant's jobs are presented.

### 6. Acceptance Criteria
- **HAC-003**: The user can submit a render job through the hosted API.
- **HAC-004**: Queued and active job states are visible.
- **HAC-005**: Progress mirrors hosted API state.

### 7. Testing Strategy
- Unit/component tests for job list, job detail, and progress states (to be written when the unit is built).
- Contract tests against a mocked hosted API verifying job payloads, tenant-scoped responses, and idempotency.

## 8. Assumptions & Constraints

- The hosted profile provides the job routes (`API-04` in modules/api), which are unbuilt.
- Polling is acceptable unless the API provides server-push.

## 9. Glossary

- **Job**: a hosted render submission that may be queued before becoming active.
- **QUEUED**: the state where the backend accepted the job but has not started it.

## 2. Scope

- [shared/FRD.md](../shared/FRD.md)
- [upload/FRD.md](../upload/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## Integration Points

{...}

## Test Scenarios

{...}
