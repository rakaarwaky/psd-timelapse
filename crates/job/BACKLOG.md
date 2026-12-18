# BACKLOG — Job

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-18

## Progress Overview

FR-JOB-001..FR-JOB-004 implemented in `crates/job/src/` (`psd-job`, L2 composition root).

- **`root_job_container.rs`**: provided in `crates/job/src/root_job_container.rs` (matching AES702). Custom wiring available via `build_job_orchestrator(...)`, `JobContainer::new()`.
- **AES501 resolution**: `FRD.md` + `BACKLOG.md` at feature root satisfy AES6xx doc invariants and AES501 orphan entry-point check.

In Progress: end-to-end execution, durable FIFO queueing and real progress. Blocked: EffectCraft MP4 integration and end-to-end acceptance are not yet verified.

## Backlog Status

### FR-JOB-001: Execute a Job verb

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `JobOrchestrator` implements `IJobAggregate`; dispatches on `JobOperationVO` to four capability protocols; shared `JobRegistry` passed to each; all errors propagate via `JobError`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

### FR-JOB-002: Query live telemetry for a running job

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesJobStatus::status()` reads `JobRegistry`, maps `JobStatusVO` to stage label, returns `JobProgressVO` with `percent: 0` and status message. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

### FR-JOB-003: Cancel a running or queued job

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesJobCancel::cancel_job()` validates cancellable state, updates registry to `Cancelled`, returns updated `JobListItemVO`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

### FR-JOB-004: Configuration support

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `JobConfigVO` exposes `output_dir: Option<String>` and `preset: Option<String>`; orchestrator threads it through to `CapabilitiesJobRun` for output path derivation. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
