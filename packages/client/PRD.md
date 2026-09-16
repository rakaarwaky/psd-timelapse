# PRD — SaaS Web Client Module

**Status:** P3 hosted SaaS web client; TypeScript frontend; consumes the Python API hosted profile.

**Audience:** Engineers and QA implementing the hosted SaaS web client and its integration with the Python API hosted profile.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 1. System Overview

The SaaS Web Client module is the hosted frontend used by end-user customers to upload PSD files, submit render jobs, monitor progress, cancel jobs, and download generated MP4 outputs. It is implemented in TypeScript and communicates with the Python API hosted profile.

The client is not a rendering engine. It does not execute pipeline logic in the browser. It does not directly call Scripting, Animator, Compositor, Renderer, FFmpeg, or storage internals. It is a transport and presentation layer for hosted jobs managed by the Python API and the hosted execution backend.

```text
Browser SaaS Web Client (TypeScript)
            ↓ HTTPS/JSON + upload
Python API hosted profile
            ↓ delegate
Auth / tenant / upload / queue / managed renderer
            ↓
core PSD-to-MP4 pipeline contract
            ↓
job state / progress / output metadata / MP4 download
```

The client supports hosted SaaS behavior such as authentication, tenant-scoped job lists, upload progress, queued jobs, and secure output retrieval.

## 2. Scope

The SaaS Web Client is in scope for P3.

Included:

- hosted web application implemented in TypeScript,
- user authentication session handling,
- tenant-scoped workspace,
- PSD upload,
- job submission,
- job list and job detail,
- queued and active job progress,
- cancellation,
- retry or resubmission,
- output download,
- hosted error and quota handling.

Explicitly out of scope for the client itself:

- pipeline business logic,
- PSD parsing,
- animation generation,
- compositing,
- rendering and encoding,
- tenant database ownership,
- billing calculation,
- direct object-storage administration.

Billing, quota, and entitlement enforcement may be exposed through API responses, but the client must not be the source of truth for those rules.

## 3. Functional Requirements

### FR-001: Authentication and session

- **Description**: The client shall allow users to authenticate and maintain a session for API calls.
- **Input**: User credentials or identity provider redirect/session.
- **Output**: Authenticated session/token used for hosted API requests.
- **Business Rules**:
  - The client shall attach authentication information to hosted API requests.
  - It shall handle unauthorized and forbidden responses gracefully.
  - It shall not store secrets or service credentials in browser-accessible storage.
- **Edge Cases**:
  - Session expired.
  - Token refresh failure.
  - User logs out from another device.
- **Error Handling**: Unauthorized responses redirect or prompt re-authentication; forbidden responses show tenant/permission errors.

### FR-002: Tenant workspace

- **Description**: The client shall display the authenticated user's tenant workspace.
- **Input**: Authenticated session and tenant context from API.
- **Output**: Workspace home with job list, usage hints, and primary actions.
- **Business Rules**:
  - The client shall display only tenant-scoped data returned by the API.
  - It shall not request or display another tenant's jobs.
  - It may show user identity, tenant name, and job history.
- **Edge Cases**:
  - User belongs to multiple tenants, if supported by API.
  - Tenant has no previous jobs.
  - Tenant quota or entitlement data unavailable.
- **Error Handling**: Tenant context failures shall force re-authentication or show a forbidden/tenant error.

### FR-003: PSD upload

- **Description**: The client shall allow users to upload one PSD file per job submission flow.
- **Input**: PSD file selected by drag-drop or file picker.
- **Output**: Uploaded asset identifier and upload status.
- **Business Rules**:
  - The client shall validate basic file type and size before upload when possible.
  - Upload shall be delegated to the hosted API upload endpoint.
  - The client shall show upload progress and upload failure states.
- **Edge Cases**:
  - Unsupported extension.
  - File too large.
  - Network interruption.
  - Duplicate upload attempts.
- **Error Handling**: Upload errors shall be actionable and shall not create a job unless the API confirms the uploaded asset is valid.

### FR-004: Job creation and submission

- **Description**: The client shall submit a render job using an uploaded PSD asset and selected output options.
- **Input**: Uploaded asset identifier, output configuration, optional idempotency key.
- **Output**: Created job, queued state, accepted state, or submission error.
- **Business Rules**:
  - The client shall not start rendering locally.
  - The client shall rely on the API for queue and execution policy decisions.
  - The client may show `QUEUED` when the hosted backend has accepted but not started the job.
- **Edge Cases**:
  - Uploaded asset expired.
  - Output configuration invalid.
  - Quota exceeded.
  - Duplicate submission from double-click.
- **Error Handling**: Submission errors shall show structured API error codes and preserve uploaded asset state where useful.

### FR-005: Job list

- **Description**: The client shall display tenant-scoped job history and active jobs.
- **Input**: Job list endpoint responses.
- **Output**: List of jobs with state, creation time, progress summary, and output availability.
- **Business Rules**:
  - The list shall refresh or poll for state changes.
  - The client shall not mutate job state from the list view except through explicit API actions.
  - The list shall respect pagination or filtering provided by the API.
- **Edge Cases**:
  - No jobs.
  - Many jobs requiring pagination.
  - Job state changes while list is visible.
- **Error Handling**: List fetch failures show retryable error state.

### FR-006: Job detail and progress

- **Description**: The client shall show detailed status for one selected job.
- **Input**: Job identifier.
- **Output**: Job state, stage, progress, queued position if applicable, error details, and output status.
- **Business Rules**:
  - Progress shall mirror hosted API state.
  - The client shall not calculate pipeline progress locally.
  - The client may poll or use server-push mechanisms if provided by the API.
- **Edge Cases**:
  - Job is queued.
  - Job completed between polls.
  - Job failed with actionable error.
  - Job was cancelled.
- **Error Handling**: Progress fetch failures show stale state warning or retry control.

### FR-007: Cancel job

- **Description**: The client shall allow cancellation of queued or active jobs when permitted by the API.
- **Input**: Cancel action for one job.
- **Output**: Resulting job state.
- **Business Rules**:
  - Cancel shall delegate to the hosted API.
  - The client shall not assume cancellation succeeded until API confirms terminal or cancelling state.
  - Cancel may be unavailable for completed jobs.
- **Edge Cases**:
  - Job completes before cancel request.
  - Job is already cancelled.
  - Cancel request fails due to permission or state conflict.
- **Error Handling**: Cancellation errors shall display the API-provided reason.

### FR-008: Retry or resubmit

- **Description**: The client shall allow users to retry or resubmit failed/cancelled jobs when allowed.
- **Input**: Previous job metadata or uploaded asset reference.
- **Output**: New job submission.
- **Business Rules**:
  - Retry shall create a new hosted job unless the API defines another supported retry mechanism.
  - The client shall not alter the original terminal job state.
  - The client may prefill output configuration from the previous job.
- **Edge Cases**:
  - Uploaded asset no longer available.
  - Previous job failed due to invalid PSD.
  - User quota no longer allows retry.
- **Error Handling**: Retry errors shall be handled as normal job submission errors.

### FR-009: Output retrieval

- **Description**: The client shall allow users to retrieve completed MP4 output.
- **Input**: Completed job identifier.
- **Output**: Download action or secure output metadata.
- **Business Rules**:
  - Output shall be available only for completed jobs.
  - The client shall use tenant-scoped output endpoints or URLs.
  - The client shall not expose another tenant’s output.
- **Edge Cases**:
  - Output expired.
  - Output pending publication.
  - Download interrupted.
- **Error Handling**: Output unavailability shall show a clear message and retry option where appropriate.

### FR-010: Hosted error, quota, and entitlement states

- **Description**: The client shall display hosted-specific failures returned by the API.
- **Input**: API error responses and account/tenant metadata.
- **Output**: User-visible error, quota warning, or entitlement restriction.
- **Business Rules**:
  - The client shall not bypass quota or entitlement errors.
  - It shall show actionable messages for common hosted failures.
  - Billing-related decisions are owned by backend services, not the client.
- **Edge Cases**:
  - Quota exceeded.
  - Tenant disabled.
  - Upload storage limit reached.
  - Concurrent hosted job limit reached.
- **Error Handling**: Hosted errors shall be shown with structured codes and guidance, such as upgrade, retry, or contact support.

## 4. API Integration Contract

The client consumes the Python API hosted profile. Exact route naming may follow the API module implementation, but the client requires the following operations.

| Operation | Recommended API shape | Client behavior |
|---|---|---|
| Session/user | `GET /api/v1/me` | Show authenticated user/tenant |
| Upload PSD | `POST /api/v1/uploads` | Upload PSD and get uploaded asset ID |
| Create job | `POST /api/v1/jobs` | Submit render job |
| List jobs | `GET /api/v1/jobs` | Show tenant-scoped job list |
| Job detail | `GET /api/v1/jobs/{id}` | Show selected job state |
| Job progress | `GET /api/v1/jobs/{id}/progress` | Poll or subscribe to progress |
| Cancel job | `POST /api/v1/jobs/{id}/cancel` | Cancel queued/active job |
| Job output | `GET /api/v1/jobs/{id}/output` | Retrieve completed output metadata |
| Retry/resubmit | `POST /api/v1/jobs/{id}/retry` or new job creation | Create a new job from previous context |

Expected hosted error payload shape:

```json
{
  "error": {
    "code": "QUOTA_EXCEEDED",
    "message": "Your tenant has exceeded the allowed number of active jobs."
  }
}
```

The client shall use HTTPS for all hosted API communication.

Spelling is part of the contract: caller cancellation arrives as the error code `CANCELED_BY_CALLER` (US spelling) while the terminal job state is `CANCELLED` (UK spelling). Match both strings verbatim; do not normalize one into the other.

## 5. Non-functional Requirements

- **Language**: The client shall be implemented in TypeScript.
- **Hosting**: The client is intended for hosted deployment in P3.
- **Security**: The client shall not store sensitive backend secrets. Tokens/session data must be handled securely.
- **Tenant isolation**: The client shall only present data authorized for the current tenant/user.
- **Resilience**: Network failures shall not corrupt job state or duplicate submissions.
- **Performance**: Uploads, job lists, and progress polling should remain responsive for typical SaaS usage.
- **Accessibility**: Core flows including upload, start, cancel, and download should be keyboard-accessible and screen-reader friendly.
- **Observability**: Client-side errors and API error codes should be surfaced clearly for users and support diagnostics.
- **Determinism boundary**: The client does not affect pipeline determinism except through user-submitted input and configuration.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | Hosted user can authenticate and access tenant workspace |
| AC-002 | User can upload a PSD through the client |
| AC-003 | User can submit a render job through the hosted API |
| AC-004 | Queued and active job states are visible |
| AC-005 | Progress mirrors hosted API state |
| AC-006 | User can cancel a queued or active job when allowed |
| AC-007 | Completed output can be downloaded through tenant-scoped access |
| AC-008 | Client does not expose another tenant's jobs or outputs |
| AC-009 | Client handles quota, upload, and permission errors with actionable messages |
| AC-010 | Client does not implement pipeline, rendering, encoding, or tenant authorization logic itself |

## 7. Testing Strategy

- Unit/component tests cover authentication states, upload flow, job list, job detail, cancel/retry actions, and error banners.
- Contract tests use a mocked hosted Python API to verify request payloads, auth headers, tenant-scoped responses, and error handling.
- Integration tests verify the client against a hosted-style API test environment.
- End-to-end tests may cover login → upload → job → progress → output, but must not bypass the hosted API.
- Tenant isolation tests verify that UI cannot access unauthorized job identifiers through normal flows.

## 8. Assumptions & Constraints

- The Python API hosted profile exists and implements authentication, tenant context, uploads, queue/job state, and output metadata.
- The client is not responsible for managed rendering workers.
- P3 backend may introduce queue, storage, billing, and entitlement boundaries.
- The core PSD-to-MP4 pipeline contract remains unchanged from P0.
- Real-time updates are optional; polling is acceptable unless the API provides push notifications.

## 9. Glossary

- **Hosted profile**: Python API deployment mode for SaaS Web and hosted admin experiences.
- **Job**: A hosted render submission that may be queued before becoming active.
- **Uploaded asset**: A server-side reference to a user-uploaded PSD file.
- **Tenant**: The isolated organizational or account scope in hosted mode.
- **Output metadata**: Information needed to retrieve the completed MP4.

## 10. References

- PRD: `../../PRD.md`
- API FRD: `../../modules/api/FRD.md`
- System FRD: `../../modules/system/FRD.md`
- Dashboard PRD: `../dashboard/PRD.md`
- Compositor FRD: `../../modules/compositor/FRD.md`
- Renderer FRD: `../../modules/renderer/FRD.md`