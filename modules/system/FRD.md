# FRD — System Module

**Audience:** Engineers and QA implementing the local sequential controller, run lifecycle, and cross-cutting services.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview
The System module owns the local sequential render controller and cross-cutting runtime services for one PSD-to-MP4 run. Its responsibilities are typed configuration, structured logging, local path management, run-state observability, progress aggregation, cancellation signaling, cleanup, and retry support after terminal states.

The System module coordinates the product-level pipeline stages exposed by the controller. It does not own PSD parsing, layer classification, manifest planning, motion keyframe generation, brush reveal generation, scene assembly, GPU rendering, or FFmpeg encoding.

- PSD parsing, validation, classification, timing, and scripting manifest ownership belong to **Scripting**.
- Motion keyframes, brush keyframes, and animator manifest metadata preservation belong to **Animator**.
- Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, Camera Projection, and scene stream generation belong to **Compositor**.
- Render context management, texture/surface caching, frame rasterization, and sequential FFmpeg encoding belong to **Renderer**.

Only one render job may be active at a time. Intra-run parallelism is permitted only as an implementation detail when it preserves the external job contract, determinism, output frame order, and completion order. The product deliberately does not require batch rendering.

## Functional Requirements

### FR-SYSTEM-001: Configuration

**Description:** The System module accepts one `.psd` input path, loads typed local configuration, validates `schema_version` before override keys, and discovers config through an ordered rule shared by CLI, API, and library callers.

#### Business Logic

- Configuration discovery order: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psd/config.json`, XDG config dir.
- A named config file that is missing is an error.
- The optional integer `schema_version` is validated before override keys, so a file this build cannot read reports the version instead of its keys as unknown.
- Missing config file → error naming the offending key.
- Unknown config key → rejected.

#### Edge Cases

- Config file with unknown keys → rejected.
- Config file with invalid schema_version → rejected.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemConfigurationProtocol` |
| Method | `load` |
| Input | Config path (optional) or discovery rule |
| Output | Typed local configuration |
| Error | Missing file is an error; unknown key rejected |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-001 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-002: Evidence

**Description:** Evidence persistence records structured lifecycle events, progress snapshots, and error records for one run, and writes them to a local evidence destination.

#### Business Logic

- `initialize()` creates the run evidence destination.
- `record_progress()` persists one lifecycle/progress record.
- `record_error()` persists one failure or cancellation record with code/stage context.
- `log_path()` returns the local evidence path for a run.
- `flush()` writes out and releases the evidence destination at terminal state.

#### Edge Cases

- Evidence destination cannot be created → structured error.
- Flush after terminal state → no-op.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemEvidenceProtocol` |
| Method | `initialize`, `record_progress`, `record_error`, `log_path`, `flush` |
| Input | Run paths, progress snapshot, error details |
| Output | Evidence files written |
| Error | Structured error if destination cannot be created |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-002 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-003: Logging

**Description:** Structured logging records run id and stage on every logged event; the terminal state and slot release are atomic via `_publish_terminal`.

#### Business Logic

- Every log line carries run id and stage.
- Terminal state publication and slot release are one lock section on all three terminal paths.
- A terminal snapshot is never observable while the slot is still claimed.

#### Edge Cases

- Cancel request during active run → terminal published at frame boundary, one step before reservation release.
- Retry fired at t0 after terminal observed → accepted.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | N/A (logging utility) |
| Method | Log |
| Input | Run id, stage, message |
| Output | Structured log entries |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-003 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-004: Pipeline

**Description:** Pipeline coordination manages the render pipeline lifecycle: render execution, cancellation, and active state tracking.

#### Business Logic

- `active` property returns whether the downstream pipeline is active.
- `render()` executes one render and adapts its result to System taxonomy.
- `cancel()` requests cancellation from the active downstream pipeline.

#### Edge Cases

- Cancel when no pipeline is active → no-op.
- Render when pipeline is already active → reject.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemPipelineProtocol` |
| Method | `render`, `cancel`, `active` |
| Input | Run id, render request, progress callback |
| Output | Pipeline result, cancellation acknowledgment |
| Error | Rejection if pipeline is already active |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-004 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-005: Progress

**Description:** Progress aggregation tracks monotonic run progress and produces a snapshot at each stage transition.

#### Business Logic

- `snapshot()` returns a monotonic System progress snapshot.
- `reset()` forgets monotonic tracking for one finished run identity.
- `overall_percent` freezes at the last active stage on terminal (FAILED/CANCELLED).

#### Edge Cases

- Failed run → percent frozen, not 100.
- Cancelled run → percent frozen, not 100.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemProgressProtocol` |
| Method | `snapshot`, `reset` |
| Input | Run id, pipeline progress |
| Output | Progress snapshot |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-005 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-006: Workspace

**Description:** Local path management resolves run folders and workspace directories, honouring configured `output_dir`/`workspace_dir`.

#### Business Logic

- `validate_input()` validates that a requested PSD exists and is supported.
- `prepare()` honours configured `output_dir`/`workspace_dir`.
- `cleanup()` removes temporary and unsuccessful output artifacts.
- `init_workspace()` initializes local `.psdtimelapse` directory with XDG symlinks.
- Output path confines to managed directories.
- Invalid output path → rejected before any run folder.

#### Edge Cases

- Invalid output path → rejected.
- Cleanup fails → structured error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemWorkspaceProtocol` |
| Method | `validate_input`, `prepare`, `cleanup`, `init_workspace` |
| Input | Render request, run id, config |
| Output | Resolved run folder paths, workspace initialization |
| Error | Invalid path rejected; cleanup failure reported |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-006 | Test | observable |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `SystemController` |
| Aggregate | `SystemAggregate` |
| Method | `execute` |
| Request | `SystemRequestVO` |
| Response | `SystemResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |