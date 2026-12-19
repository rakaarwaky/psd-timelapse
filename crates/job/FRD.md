# FRD — Job

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Job crate (`psd-job`) provides four capabilities for the Job feature: `run`, `list`, `status`, and `cancel`. It is an L2 composition root that owns the single production agent entrypoint `JobOrchestrator` and wires default capability seams into one aggregate surface.

`JobOrchestrator` is the single production agent entrypoint. The container wires job capabilities into the orchestrator for default composition, while L3 composition roots may inject custom protocols through `build_job_orchestrator(...)`, `JobOrchestrator::new(...)`, and `JobContainer::new()`.

```text
JobRequest → JobOrchestrator::execute()
           → dispatches on JobOperationVO →
             → IJobRunProtocol / IJobListProtocol / IJobStatusProtocol / IJobCancelProtocol →
             → JobRegistry (shared) → JobResponseVO
```

## Functional Requirements

### FR-JOB-001: Execute a Job verb

**Description:** The aggregate orchestrator shall receive a `JobRequest`, dispatch on its `operation` variant, and delegate to the corresponding capability protocol. The orchestrator owns the `JobRegistry` and passes it to each capability so they share state.

#### Business Logic

- `Run`: require `input_path` on the request, create a `JobRunVO`, insert it into the registry, return `JobResponseVO::RunCreated`.
- `List`: read all items from the registry, return `JobResponseVO::JobList`.
- `Status`: require `job_id` on the request, query the registry, return `JobResponseVO::JobStatus`.
- `Cancel`: require `job_id` on the request, validate cancellable state, update registry status to `Cancelled`, return `JobResponseVO::Cancelled`.

#### Edge Cases

- Missing `input_path`, an input that is not an existing file, or a non-`.psd` input for `Run` → `JobError`; no record is created.
- Missing `job_id` for `Status`/`Cancel` → `JobError`.
- Cancelling a `Completed`/`Failed` job → `JobError`.
- Input filename with no readable stem (e.g. a bare `.psd` name) → stem defaults to `untitled` for the output directory and file name.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobAggregate` |
| Method | `execute` |
| Input | `JobRequestVO` with operation variant and optional `input_path`/`job_id` |
| Output | `Result<JobResponseVO, JobError>` |
| Error | `JobError` variant per operation failure |
| Event | `JobCreated`, `JobCancelled`, `JobCompleted`, `JobFailed` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-001 | Run with valid `input_path` | Registry gains new `JobRunVO`; response is `RunCreated` |
| FR-JOB-001 | List after multiple runs | Response contains all registered job items |
| FR-JOB-001 | Status for active job | Response returns progress with current stage label |
| FR-JOB-001 | Cancel a running job | Registry status updates to `Cancelled`; response returns `Cancelled` |
| FR-JOB-001 | Cancel a completed job | `JobError` terminal-state violation returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Registry state consistency | 100% for sequential run → status → cancel flows |

### FR-JOB-002: Query live telemetry for a running job

**Description:** The aggregate exposes live telemetry for a running job via its identifier. Queries `JobRegistry` by `job_id`, maps `JobStatusVO` to a stage label, and returns `JobProgressVO` with percentage and human-readable message.

#### Business Logic

- Missing `job_id` returns a `JobError`.
- Stage labels: `queued`, `running`, `completed`, `cancelled`, `failed`.
- Progress percentage is taken from the job's progress snapshot when available; when no snapshot is present it is `0` for queued/running jobs and `100` for completed jobs.
- Message is `"status: {label}"`.

#### Edge Cases

- Unknown `job_id` → `JobError` not-found.
- Job in terminal state → valid response (status is readable in any state).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobStatusProtocol` |
| Method | `status` |
| Input | `job_id: Uuid` |
| Output | `JobProgressVO { job_id, stage, percent, message }` |
| Error | `JobError::new("job not found")` when id is not in registry |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-002 | Status after a run | Returns `JobProgressVO` with `stage: "queued"` |
| FR-JOB-002 | Status with unknown id | `JobError` not-found returned |
| FR-JOB-002 | Status after cancel | Returns `stage: "cancelled"` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Status accuracy | 100% for all registered job ids |

### FR-JOB-003: Cancel a running or queued job

**Description:** The aggregate cancels a job in a cancellable state (`Queued` or `Running`). Cancelling a terminal state (`Completed`/`Failed`) returns an error.

#### Business Logic

- Missing `job_id` returns a `JobError`.
- Cancellable states: `Queued` and `Running`.
- Terminal states: `Completed` and `Failed` — cancellation returns a `JobError` with a terminal-state message.
- On success, registry status updates to `Cancelled` and the response carries the updated `JobListItemVO`.

#### Edge Cases

- Unknown `job_id` → `JobError` not-found.
- Job already `Cancelled` → terminal-state error (not re-cancellable).
- Concurrent cancel of same job → last-writer-wins via `Mutex` registry.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobCancelProtocol` |
| Method | `cancel_job` |
| Input | `job_id: Uuid` |
| Output | `JobListItemVO { job_id, status, input_path, output_path }` |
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

### FR-JOB-004: Configuration support

**Description:** The orchestrator accepts a `JobConfigVO` at construction time, exposing optional output directory and preset name overrides. The config threads through to `CapabilitiesJobRun` for output path derivation.

#### Business Logic

- `output_dir: Some(dir)` → output file placed under `dir` with name `{input_stem}.mp4`.
- `output_dir: None` → output file placed under the XDG data directory `~/.local/share/psd-timelapse/<stem>-<timestamp>/` with name `{input_stem}.mp4`. The directory is created automatically with error propagation.
- `preset` is passed through; no downstream consumer in the in-memory model yet.

#### Edge Cases

- Non-`.psd` inputs are rejected before stem extraction, so no stem fallback applies to them.
- Relative input path (no parent directory) → output placed under the XDG data dir.
- Input filename with no readable stem (e.g. a bare `.psd` name) → stem defaults to `untitled` for the output directory and file name.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRunProtocol` |
| Method | `run_job` |
| Input | `request: &JobRequestVO`, `config: &JobConfigVO` |
| Output | `JobRunVO { job_id, status, input_path, output_path }` |
| Error | `JobError` when `input_path` missing from request, not an existing file, or not a `.psd` extension |
| Event | `JobCreated { job_id, status: Queued }` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-004 | Run with `output_dir: Some("/tmp/out")` | Output path is `/tmp/out/{stem}.mp4` |
| FR-JOB-004 | Run with `output_dir: None` | Output path is `~/.local/share/psd-timelapse/{stem}-{ts}/{stem}.mp4` |
| FR-JOB-004 | Run with missing `input_path` | `JobError` input-path-missing returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Output path derivation accuracy | 100% for valid input paths |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `JobOrchestrator` |
| Aggregate | `IJobAggregate` |
| Method | `execute` |
| Request | `JobRequestVO` with `operation: JobOperationVO`, `input_path: Option<String>`, `job_id: Option<Uuid>` |
| Response | `JobResponseVO` with `RunCreated`, `JobList`, `JobStatus`, `Cancelled` variants |
| Capabilities | `CapabilitiesJobRun`, `CapabilitiesJobList`, `CapabilitiesJobStatus`, `CapabilitiesJobCancel` |
| Container | `JobContainer` (AES702) |
| Downstream contract | Job registry shared across all four capabilities |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Product scope and source of truth | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| Agent | `JobOrchestrator` — single production agent entrypoint | |
| Root | `JobContainer` — dependency wiring (AES702) | |
