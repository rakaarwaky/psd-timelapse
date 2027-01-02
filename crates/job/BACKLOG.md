# BACKLOG — Job

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2027-01-02

## Progress Overview

FR-JOB-001..FR-JOB-006 implemented in `crates/job/src/` (`psd-job`, L2 composition root).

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

### FR-JOB-005: Render a queued job (render verb + auto-prepare)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesJobRender::render_with_executable` claims a `Queued` record (registry-wide sequential guard in `JobRegistry::try_transition_from_queued`; cross-process ledger claim via `utility_job_persistence::claim_job_for_render` when persistence is enabled), spawns `effectcraft-cli render` with the canonical CRF flags, records `Completed`/`Failed` with duration, and handles cancel/interrupt (encoder terminated, partial output removed, terminal record never resurrected). A second concurrent claim is rejected with `JobError::QueueBusy` (5004). Sequential execution across processes is enforced by the advisory-ledger claim (SA-S4-002, decision: enforce the guard per PRD In Scope "Enforce sequential job execution"; Q-5 answered conservatively). |
| In Progress | None |
| Risk | None |
| Updated | 2027-01-02 |

### FR-JOB-006: Prepare/validate pipeline inputs

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesJobPrepare` exposes `validate_psd` (scripting validation verb) and `prepare_scene` (compositor aggregate into the job's isolated scene directory via `job_ecproj_path`); the render verb auto-uses it when the per-job `.ecproj` is missing. |
| In Progress | None |
| Risk | None |
| Updated | 2027-01-02 |

### FR-JOB-007: Sequential job execution

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | In-process and persistent ledger claims enforce one running job; stale running records are reconciled on load. |
| In Progress | None |
| Risk | Cross-process rejection has not been verified by a separate two-process test. |
| Updated | 2027-01-02 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
