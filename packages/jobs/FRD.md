# FRD — jobs Feature Unit

**Audience:** Engineers and QA planning hosted render jobs in the SaaS web client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`jobs/` will manage hosted render jobs: create/submit one, list the tenant's jobs, and show one job's detail and progress. The unit is a transport and presentation layer; it never renders locally and never implements pipeline, rendering, encoding, or tenant authorization logic. No code exists yet; this is a spec-only unit.

URL routing (`/login`, `/jobs`, `/jobs/{id}`) is a P3 task decided when this unit is built. Today's local app has no router: it is a single page using react + react-dom only.

Included (P3, spec-only):

- Job creation and submission (FR-JOBS-004): submit a render job from an uploaded asset and selected output options; show the `QUEUED` state when the backend accepted but not started the job; no local rendering; rely on the API for queue/execution policy; idempotency-key support for duplicate-submission safety.
- Job list (FR-JOBS-005): the tenant-scoped job history and active jobs; refresh or poll for state changes; no mutation of job state from the list view; respect API pagination/filtering.
- Job detail and progress (FR-JOBS-006): state, stage, progress, queued position, error details, and output status for one job; mirror hosted API state; no local progress model; poll or use server push when provided.

Out of scope:

- Local rendering, PSD parsing, compositing, encoding, tenant database ownership, billing.

## Functional Requirements

### FR-JOBS-004: Job creation and submission

**Description:** The unit shall submit a render job using an uploaded PSD asset and selected output options.

#### Business Logic

- Show the `QUEUED` state when the backend accepted but not started the job.
- Rely on the API for queue/execution policy; no local rendering.
- Idempotency-key support for duplicate-submission safety.

#### Edge Cases

- Duplicate submission with same idempotency key.
- API returns queue full or over capacity.
- Uploaded asset invalid or missing.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall submit a render job using an uploaded PSD asset and selected output options. |
| Business Rules | Show the `QUEUED` state when the backend accepted but not started the job. Rely on the API for queue/execution policy; no local rendering. Idempotency-key support for duplicate-submission safety. |
| Edge Cases | Duplicate submission with same idempotency key. API returns queue full or over capacity. Uploaded asset invalid or missing. |
| Capability | Job creation and submission via uploaded PSD asset and output options. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `JobsRequestVO` — PSD asset reference + output options |
| Output | `JobsResponseVO` — job id and QUEUED state |
| Error | `409` active job conflict or validation failure |
| Event | job submitted |
| Test | Job submission shows QUEUED state, dedups identical idempotency keys, and surfaces validation failures as `409`. |
| Metric | Job submission latency < 500ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Job submission shows QUEUED state, dedups identical idempotency keys, and surfaces validation failures as `409`. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Job submission latency < 500ms |

### FR-JOBS-005: Job list

**Description:** The unit shall show the tenant-scoped job history and active jobs.

#### Business Logic

- Refresh or poll for state changes.
- No mutation of job state from the list view.
- Respect API pagination/filtering.

#### Edge Cases

- Empty job history for new tenant.
- Pagination across many jobs.
- Filtering by job state.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall show the tenant-scoped job history and active jobs. |
| Business Rules | Refresh or poll for state changes. No mutation of job state from the list view. Respect API pagination/filtering. |
| Edge Cases | Empty job history for new tenant. Pagination across many jobs. Filtering by job state. |
| Capability | Tenant-scoped job list display with pagination and filtering. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `JobsRequestVO` — pagination and filter params |
| Output | `JobsResponseVO` — paginated job list |
| Error | `404` tenant not found |
| Event | job list refreshed |
| Test | Job list displays tenant-scoped history, supports empty state for new tenants, and handles pagination/filtering. |
| Metric | Job list load latency < 300ms |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Job list displays tenant-scoped history, supports empty state for new tenants, and handles pagination/filtering. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Job list load latency < 300ms |

### FR-JOBS-006: Job detail and progress

**Description:** The unit shall show state, stage, progress, queued position, error details, and output status for one job.

#### Business Logic

- Mirror hosted API state; no local progress model.
- Poll or use server push when provided.

#### Edge Cases

- Job transitions to terminal state mid-view.
- Polling interrupted or fails.
- Output unavailable for failed job.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall show state, stage, progress, queued position, error details, and output status for one job. |
| Business Rules | Mirror hosted API state; no local progress model. Poll or use server push when provided. |
| Edge Cases | Job transitions to terminal state mid-view. Polling interrupted or fails. Output unavailable for failed job. |
| Capability | Job detail and progress display for one job. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `JobsRequestVO` — job id |
| Output | `JobsResponseVO` — job state, stage, progress, output status |
| Error | `404` job not found |
| Event | job detail updated |
| Test | Job detail mirrors API state verbatim while active and stops polling at terminal state. |
| Metric | Progress poll interval 1s |

#### Test

| Aspect | Detail |
|--------|--------|
| Test | Job detail mirrors API state verbatim while active and stops polling at terminal state. |

#### Metric

| Aspect | Detail |
|--------|--------|
| Metric | Progress poll interval 1s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `JobsOrchestrator` |
| Aggregate | `IJobsAggregate` |
| Method | `execute` |
| Request | `JobsRequestVO` |
| Response | `JobsResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
