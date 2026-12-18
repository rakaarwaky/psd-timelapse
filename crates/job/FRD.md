# FRD — Job

## Feature Overview

```text
CLI `job` verb → JobContainer → JobOrchestrator::execute()
             → dispatch on JobOperationVO →
               IJobRunProtocol (run) / IJobListProtocol (list) / IJobStatusProtocol (status) / IJobCancelProtocol (cancel) → JobRegistry → JobResponseVO
```

The Job feature owns the `run`, `list`, `status`, and `cancel` verbs for local renders. It is an L2 composition root exposing one aggregate surface (`IJobAggregate::execute`) wired to four capability protocols through a shared job registry.

## Functional Requirements

### FR-JOB-001: Execute a Job verb

**Description:** The aggregate shall accept a `JobRequestVO`, dispatch on its `operation` verb (`run`, `list`, `status`, `cancel`) to the matching capability protocol, and return a `JobResponseVO` envelope describing the outcome. The orchestrator owns one shared registry that all capabilities read from and write to on every call.

#### Business Logic

- `run`: require `input_path` present and pointing to an existing file; create a job record in `Queued` status; emit `JobCreated { job_id, status: Queued }`; return `RunCreated`.
- `list`: read every registered job record; return `JobList`.
- `status`: require `job_id`; query the registry; return `JobStatus` telemetry.
- `cancel`: require `job_id`; only `Queued` or `Running` jobs may be cancelled; terminal states are rejected; on success mark the record `Cancelled`, emit `JobCancelled { job_id, previous_status }`, and return the updated item.

#### Edge Cases

- `run` with missing `input_path` → `JobError`; no record is created.
- `run` with an input path that is not an existing file → `JobError`; no record is created.
- `status` or `cancel` with missing `job_id` → `JobError`.
- `status` or `cancel` with an unknown `job_id` → `JobError` not-found.
- `cancel` of a `Completed`/`Failed`/`Cancelled` job → `JobError` terminal-state violation.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRunProtocol` |
| Method | `execute` |
| Input | `JobRequestVO` (operation verb plus optional `input_path` / `job_id`) |
| Output | `Result<JobResponseVO, JobError>` |
| Error | `JobError` variant per operation failure |
| Event | `JobCreated`, `JobCancelled` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-001 | Run with valid existing `input_path` | Registry gains one `Queued` job record; response is `RunCreated` |
| FR-JOB-001 | List after multiple runs | Response contains all registered job items |
| FR-JOB-001 | Status for a registered job | Response returns `JobProgressVO` with the job's stage label |
| FR-JOB-001 | Cancel a running job | Registry status updates to `Cancelled`; response returns `Cancelled` |
| FR-JOB-001 | Cancel a completed job | `JobError` terminal-state violation returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Registry state consistency | 100% for sequential run → status → cancel flows |

### FR-JOB-002: Query live telemetry for a running job

**Description:** The aggregate shall expose live telemetry for a job identified by `job_id`: a stage label, progress percentage, and human-readable message. Telemetry is readable in any lifecycle state, including terminal states.

#### Business Logic

- Missing `job_id` → `JobError`.
- Stage labels: `queued`, `running`, `completed`, `cancelled`, `failed`.
- Progress percentage is an integer 0..=100; 0 when no telemetry is available.
- Message is `status: {label}`.
- Terminal-state jobs still return a valid status response.

#### Edge Cases

- Unknown `job_id` → `JobError` not-found.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobStatusProtocol` |
| Method | `status` |
| Input | `job_id` |
| Output | `JobProgressVO { job_id, stage, percent, message }` |
| Error | `JobError` not-found when id is not in registry |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-002 | Status after a run | Returns `JobProgressVO` with `stage: queued` |
| FR-JOB-002 | Status with unknown id | `JobError` not-found returned |
| FR-JOB-002 | Status after cancel | Returns `stage: cancelled` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Status accuracy | 100% for all registered job ids |

### FR-JOB-003: Cancel a running or queued job

**Description:** The aggregate shall cancel a job in a cancellable state (`Queued` or `Running`) and reject cancellation of any terminal state (`Completed`, `Failed`, `Cancelled`).

#### Business Logic

- Missing `job_id` → `JobError`.
- Cancellable states: `Queued` and `Running`.
- Terminal states: `Completed`, `Failed`, `Cancelled` — cancellation returns a `JobError` terminal-state message.
- On success, registry status updates to `Cancelled` and the response carries the updated job item (`job_id`, `status`, `input_path`, `output_path`).
- Concurrent cancellation of the same job resolves last-writer-wins.

#### Edge Cases

- Unknown `job_id` → `JobError` not-found.
- Job already `Cancelled` → terminal-state error (not re-cancellable).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobCancelProtocol` |
| Method | `cancel_job` |
| Input | `job_id` |
| Output | Job item `{ job_id, status, input_path, output_path }` |
| Error | `JobError` for unknown id or terminal state |
| Event | `JobCancelled { job_id, previous_status }` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-003 | Cancel a queued job | Registry status becomes `Cancelled`; response returns `Cancelled` item |
| FR-JOB-003 | Cancel a completed job | `JobError` terminal-state message returned |
| FR-JOB-003 | Cancel unknown id | `JobError` not-found returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Cancellation state accuracy | 100% for all cancellable states |

### FR-JOB-004: Output path derivation and configuration

**Description:** The orchestrator shall accept a `JobConfigVO` at construction time (optional output directory and preset name) and derive the output MP4 path from the input PSD stem, threading the config through to the run capability.

#### Business Logic
- `output_dir: Some(dir)` → output file placed under `dir` with name `{input_stem}.mp4`.
- `output_dir: None` → output file placed next to the input PSD.
- Input path with no `.psd` extension → stem is the full file name.
- Input path without a parent directory (relative path) → output placed in the current directory.
- `preset` is passed through unchanged; no downstream consumer acts on it yet.
- `run` with missing `input_path` → `JobError` input-path-missing; no record created.
- On success emit `JobCreated { job_id, status: Queued }`.

#### Edge Cases
- Missing `input_path` on a `run` request → error before any record is created.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRunProtocol` |
| Method | `run_job` |
| Input | `JobRequestVO` plus `JobConfigVO` |
| Output | Job record `{ job_id, status, input_path, output_path }` |
| Error | `JobError` when `input_path` missing from request |
| Event | `JobCreated { job_id, status: Queued }` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-004 | Run with `output_dir: Some("/tmp/out")` | Output path is `/tmp/out/{stem}.mp4` |
| FR-JOB-004 | Run with `output_dir: None` | Output path is `{input_parent}/{stem}.mp4` |
| FR-JOB-004 | Run with missing `input_path` | `JobError` input-path-missing returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Output path derivation accuracy | 100% for valid input paths |

## Public Interface

| Aspect     | Detail            |
|------------|-------------------|
| Agent      | `JobOrchestrator` |
| Aggregate  | `IJobAggregate`   |
| Method     | `execute`         |
| Request    | `JobRequestVO`    |
| Response   | `JobResponseVO`   |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Product scope and source of truth               | [PRD.md](../../PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](../../ARCHITECTURE.md) |