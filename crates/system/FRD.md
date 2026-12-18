# FRD — System Module

**Audience:** Engineers and QA implementing the local sequential controller, run lifecycle, and cross-cutting services.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview
The System module owns the local sequential render controller and cross-cutting runtime services for one PSD-to-MP4 run. Its responsibilities are typed configuration, structured logging, local path management, run-state observability, progress aggregation, cancellation signaling, cleanup, and retry support after terminal states.

The System module coordinates the product-level pipeline stages exposed by the controller. It does not own PSD parsing, layer classification, manifest planning, motion keyframe generation, brush reveal generation, scene assembly, GPU rendering, or video encoding.

- PSD parsing, validation, classification, timing, and scripting manifest ownership belong to **Scripting**.
- Motion keyframes, brush keyframes, and animator manifest metadata preservation belong to **Animator**.
- Canvas Mapping, Interaction UI, Design Mockup, Camera Projection, and scene stream generation belong to **Compositor**.
- Render context management, texture/surface caching, frame rasterization, and sequential video encoding belong to **Render**.

Only one render job may be active at a time. Intra-run parallelism is permitted only as an implementation detail when it preserves the external job contract, determinism, output frame order, and completion order. The product deliberately does not require batch rendering.

## Functional Requirements

### FR-SYSTEM-001: Configuration

**Description:** The System module accepts one `.psd` input path, loads typed local configuration, validates `schema_version` before override keys, and discovers config through an ordered rule shared by CLI, API, and library callers.

#### Business Logic

- Configuration discovery order: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psdtimelapse/config.json`, XDG config dir.
- A named config file that is missing is an error.
- The optional integer `schema_version` is validated before override keys, so a file this build cannot read reports the version instead of its keys as unknown.
- Missing config file → error naming the offending path.
- Locked output-spec keys (`width`, `height`, `fps`, `crf`, `codec`, `pixel_format`) → rejected.
- Unknown config key → rejected.

#### Edge Cases

- Config file with unknown keys → rejected.
- Config file with invalid `schema_version` → rejected.
- Config file with locked output-spec keys → rejected.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemConfigurationProtocol` |
| Method | `load` |
| Input | Config path (optional) or discovery rule |
| Output | Typed local configuration |
| Error | Missing file is an error; locked or unknown key rejected |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-001 | Load config with discovery, schema, or override checks | Typed config returned or structured error raised |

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
- Flush after terminal state → no-op returning `false`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemEvidenceProtocol` |
| Method | `initialize`, `record_progress`, `record_error`, `log_path`, `flush` |
| Input | Run paths, progress snapshot, error details |
| Output | Evidence JSONL files written |
| Error | Best-effort drop + app log warning on write failure |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-002 | Initialize, record progress/error, flush | Valid JSONL lines with shared envelope |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-003: Logging

**Description:** Structured logging records run events via an injected logging port; terminal state publication and slot release are atomic.

#### Business Logic

- All orchestrator log calls route through `ISystemLoggingProtocol` (no direct global logger calls in the agent).
- Rotating file logging writes to the XDG state dir unless disabled via `PSD_TL_LOG_FILE=0`.
- Terminal state publication and slot release are one lock section on all three terminal paths.
- A terminal snapshot is never observable while the slot is still claimed.

#### Edge Cases

- Cancel request during active run → terminal published at frame boundary, one step before reservation release.
- Retry fired immediately after terminal observed → accepted.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ISystemLoggingProtocol` |
| Method | `debug`, `info`, `warning`, `error` |
| Input | Formatted log message |
| Output | Rotating app log entries |
| Error | Degrades silently on unwritable log destination |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-SYSTEM-003 | Emit log records and publish terminal state | Rotating log written; terminal state and slot release atomic |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-004: Pipeline

**Description:** Pipeline coordination manages the render pipeline lifecycle: render execution, cancellation, and active state tracking.

#### Business Logic

- `active()` returns whether the downstream pipeline is active.
- `render()` executes one render through Compositor and Render aggregates and adapts its result to System taxonomy.
- `cancel()` requests cancellation from the active downstream pipeline.

#### Edge Cases

- Cancel when no pipeline is active → no-op.
- Render when pipeline is already active → reject with `ACTIVE_JOB_CONFLICT`.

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
| FR-SYSTEM-004 | Execute pipeline render and cancel | MP4 produced or cancellation propagated |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-005: Progress

**Description:** Progress aggregation tracks monotonic run progress and produces a snapshot at each stage transition.

#### Business Logic

- `snapshot()` returns a monotonic System progress snapshot.
- `reset()` forgets monotonic tracking for one finished run identity.
- `overall_percent` freezes at the last active stage on terminal (`failed` / `cancelled`).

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
| FR-SYSTEM-005 | Report stage transitions and terminal states | Monotonic percent; frozen on failed/cancelled |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-SYSTEM-006: Workspace

**Description:** Local path management resolves run folders and workspace directories, honouring configured `output_dir`/`workspace_dir` and pruning orphaned run folders.

#### Business Logic

- `validate_input()` validates that a requested PSD exists and is supported.
- `prepare()` honours configured `output_dir`/`workspace_dir` and sweeps orphaned run folders.
- `cleanup()` removes temporary and unsuccessful output artifacts while preserving `log/` evidence.
- `init_workspace()` initializes local `.psdtimelapse` directory with XDG symlinks and `.gitignore`.

#### Edge Cases

- Missing or non-PSD input → rejected before any run folder is created.
- Cleanup fails → best-effort with `CLEANUP_FAILED` logging.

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
| FR-SYSTEM-006 | Validate, prepare, cleanup, init workspace | Deterministic run paths and orphan sweep |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

## Public Interface

| Symbol | Role | Responsibility |
|--------|------|----------------|
| `ISystemAggregate` | Aggregate | Single `execute` entry point over all System operations |
| `ISystemConfigurationProtocol` | Protocol | Load and validate typed local configuration |
| `ISystemWorkspaceProtocol` | Protocol | Validate inputs, prepare run paths, clean up artifacts, and initialize `.psdtimelapse` |
| `ISystemProgressProtocol` | Protocol | Aggregate monotonic run-level progress snapshots |
| `ISystemEvidenceProtocol` | Protocol | Persist structured per-run JSONL evidence |
| `ISystemLoggingProtocol` | Protocol | Write level-filtered records to the rotating app log |
| `ISystemPipelineProtocol` | Protocol | Coordinate downstream Compositor and Render execution |
| `SystemContainer` | Composition Root | Wire all 6 subsystems and defer GPU/pipeline initialization |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

