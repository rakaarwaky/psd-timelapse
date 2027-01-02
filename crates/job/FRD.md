# FRD — Job

## Feature Overview

```text
CLI `job` verb → JobContainer → JobOrchestrator::execute()
             → dispatch on JobOperationVO →
               IJobRunProtocol (run) / IJobRenderProtocol (render) / IJobListProtocol (list) / IJobStatusProtocol (status) / IJobCancelProtocol (cancel) → JobRegistry → JobResponseVO
```

The Job feature owns the `run`, `render`, `list`, `status`, and `cancel` verbs for local renders. It is an L2 composition root exposing one aggregate surface (`IJobAggregate::execute`) wired to five capability protocols through a shared job registry.

## Functional Requirements

### FR-JOB-001: Execute a Job verb

**Description:** The aggregate shall accept a `JobRequestVO`, dispatch on its `operation` verb (`run`, `render`, `list`, `status`, `cancel`) to the matching capability protocol, and return a `JobResponseVO` envelope describing the outcome. The orchestrator owns one shared registry that all capabilities read from and write to on every call.

#### Business Logic

- `run`: queue a new job for the existing `input_path`.
- `render`: auto-prepare the `.ecproj` scene when missing, invoke `effectcraft-cli render` on it, and record `Completed`/`Failed` telemetry with duration (FR-JOB-005).
- `list`: read every registered job record; return `JobList`.
- `status`: require `job_id`; query the registry; return `JobStatus` telemetry.
- `cancel`: require `job_id`; only `Queued` or `Running` jobs may be cancelled; terminal states are rejected; on success mark the record `Cancelled`, publish `JobCancelled { job_id, previous_status }` to the event sink, and return the updated item.

#### Edge Cases

- Missing `input_path`, an input that is not an existing file, or a non-`.psd` input for `Run` → `JobError`; no record is created.
- Missing `job_id` for `Status`/`Cancel` → `JobError`.
- Cancelling a `Completed`/`Failed` job → `JobError`.
- Input filename with no readable stem (e.g. a bare `.psd` name) → stem defaults to `untitled` for the output directory and file name.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRunProtocol` |
| Method | `execute` |
| Input | `JobRequestVO` (operation verb plus optional `input_path` / `job_id`) |
| Output | `Result<JobResponseVO, JobError>` |
| Error | `JobError` variant per operation failure |
| Event | `JobCreated` on run, `JobCancelled` on cancel, `JobCompleted`/`JobFailed` on render (published through the optional event sink) |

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
- Stage labels: `queued`, `rendering`, `rendered` (completed render), `completed`, `cancelled`, `failed`; a stored progress snapshot's stage and message pass through except for stale non-terminal stages, which are realigned to the status label.
- Progress percentage is taken from the job's progress snapshot when available; when no snapshot is present it is `0` for queued/running jobs and `100` for completed jobs.
- Message is `"status: {label}"` when no snapshot is present; a snapshot message (e.g. `render complete`) passes through.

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

### FR-JOB-005: Render a queued job (render verb + auto-prepare)

**Description:** The aggregate shall execute the `render` verb for a `Queued` job: auto-prepare the per-job `.ecproj` scene when missing (via the injected prepare capability), invoke `effectcraft-cli render` on it, and record `Completed`/`Failed` with a duration. Rendering is owned by this verb (PR-PSD-005); the compositor runner performs no render calls.

#### Business Logic

- `render` requires a `job_id`; the record must exist (otherwise `JobError` not-found, id 5001).
- Precondition: the job status is `Queued`; any other status is rejected with `JobError` invalid-operation (id 5002) so the record is retryable as-is.
- Auto-prepare: when the per-job `.ecproj` (`<work_dir>/<job_id>/psd-timelapse.ecproj`) is missing, the prepare capability (scripting → animator → compositor) builds the scene into the job's isolated scene directory; a missing input after preparation fails the verb without touching the record.
- Formats: `--format mp4` (default, PRD H.264/1080×1920/30 fps/CRF 18 carried via the encoder quality flags) or `--format png-sequence` (frames under `<work_dir>/<job_id>/frames/`); `--frame N` renders a single frame as a PNG image and forces the PNG output.
- Claim: the record transitions `Queued → Running` atomically (registry CAS; cross-process ledger claim when persistence is enabled) so a second concurrent claim is rejected with `JobError` queue-busy (id 5004).
- Failure/cancel: any encode failure marks the record `Failed` (last-known percent preserved); a cancel observed during the render terminates the encoder, removes partial output, and leaves the record `Cancelled` — a terminal record is never resurrected by progress/completion writes.
- Output path: on success the response carries the job with the final output path (MP4 file, or the frames directory for PNG sequences).

#### Edge Cases

- Encode failure (non-zero exit, missing executable) → record `Failed`, error detail preserved, `JobError` returned.
- Cancel mid-render (same or second process) → encoder terminated, partial output removed, record stays `Cancelled`, `JobError` domain.
- `--frame N` with a non-numeric value is rejected at the CLI surface before dispatch.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRenderProtocol` (+ `IJobPrepareProtocol` for auto-prepare) |
| Method | `render_job` |
| Input | `job_id`, optional format, optional frame index |
| Output | `JobRunVO` (Completed) |
| Error | `JobError`: not-found 5001, invalid-operation 5002, queue-busy 5004, domain (encode/cancel) |
| Event | `JobCompleted { job_id, duration_s }`, `JobFailed { job_id, reason }` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-005 | Render a queued job (fake CLI) | Record `Completed`, output file written |
| FR-JOB-005 | Render a non-queued job | `JobError` invalid-operation, record unchanged |
| FR-JOB-005 | Second claim while one renders | `JobError` queue-busy (5004), second record stays `Queued` |
| FR-JOB-005 | Cancel during render | Record `Cancelled`, child terminated, partial output removed |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Render lifecycle accuracy | 100% of terminal records match the operator's last intent |

### FR-JOB-006: Prepare/validate pipeline inputs

**Description:** The prepare capability validates PSD inputs at queue time and builds the EffectCraft scene (scripting → animator → compositor) on demand. It is the single owner of the auto-prepare policy used by the render verb.

#### Business Logic

- `validate_psd` runs the scripting validation verb against the input path; missing/unreadable/non-`.psd` inputs fail before a record is created.
- `prepare_scene` runs the compositor aggregate's prepare flow into the job's isolated scene directory, resolving the transport override (request, then environment, then `mcp-stdio`).

#### Edge Cases

- Missing work directory → created with error propagation.
- Upstream pipeline failure → `JobError` domain, no partial scene reported as success.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobPrepareProtocol` |
| Method | `validate_psd`, `prepare_scene` |
| Input | PSD path / work directory / optional transport |
| Output | `CompositedSceneVO` (prepare) or `()` (validate) |
| Error | `JobError` domain on I/O or pipeline failure |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-JOB-006 | Validate an existing PSD input | Passes, record may be created |
| FR-JOB-006 | Prepare a missing scene into a fresh dir | `.ecproj` produced in the job's scene directory |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Prepare success rate | 100% for valid PSD inputs with a working transport |

### FR-JOB-007: Sequential job execution (SA-S4-002)

**Description:** At most one job is `Running` at any time, across processes. This enforces the PRD In Scope commitment "Enforce sequential job execution" (PR-PSD-002) and is the answer to review question Q-5 ("is cross-process sequential enforcement in scope?"): **yes, the guard is enforced** — the conservative PRD-aligned choice, recorded 2027-01-02 in this FRD and in `BACKLOG.md` FR-JOB-005.

#### Business Logic

- **In-process guard:** `JobRegistry::try_transition_from_queued` scans for any other record with status `Running` and returns `JobError::QueueBusy` (5004) when one exists, so the in-memory registry enforces the sequential rule even without persistence.
- **Cross-process claim:** when persistence is enabled (production container), `render_job` claims the job via `utility_job_persistence::claim_job_for_render`, which re-reads the ledger under the advisory `jobs.json.lock`, verifies the target is `Queued` and no other job is `Running`, persists the `Running` record (with `owner_pid`) **before** the encoder spawns, and returns the claimed record. A second concurrent process — including a second CLI invocation of `job render` on the same or a different queued job — is rejected with `QueueBusy` (5004) rather than starting a second encoder.
- **Stale running records:** a `Running` record whose owner PID no longer exists (dead process) is reconciled to `Failed` on reload, so a crashed process cannot permanently block the queue; a live owner is never reconciled away.
- **Failure is terminal and released:** when the encoder fails, the record becomes `Failed` (a terminal state), which clears the "other job running" slot; no explicit lock release step is needed because the guard is a status scan under the advisory lock, not a held lock.

#### Edge Cases

- Two processes claim different queued jobs simultaneously → exactly one claim succeeds (advisory lock serialises the read-modify-write); the other sees `QueueBusy` and its record stays `Queued` (retryable).
- One process holds a claim and crashes → owner PID goes stale, next load reconciles the record to `Failed`, and other jobs can claim.
- In-memory (non-persisted) registry, e.g. unit tests → the in-process guard applies within that process; cross-process sequencing is a persistence-time property.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IJobRenderProtocol` |
| Method | `render_job` |
| Input | Queued job ID |
| Output | Claimed job or completed render |
| Error | `JobError::QueueBusy` (5004) when another job is running |
| Event | `JobCompleted` or `JobFailed` |

The in-process registry and the persistent ledger both enforce the guard. Stale running records are reconciled on load. A concurrent two-thread test checks that only one claim succeeds; a separate two-process test would be needed to verify rejection across processes.

#### Metric

| Target Metric | Value |
|---------------|-------|
| Concurrent encoders at any time | ≤ 1 |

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
