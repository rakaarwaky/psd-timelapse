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

### FR-SYSTEM-001: Typed configuration

**Description:** The System module accepts one `.psd` input path, loads typed local configuration, validates `schema_version` before override keys, and discovers config through an ordered rule shared by CLI, API, and library callers.

#### Business Logic

- Configuration discovery order: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psd/config.json`, XDG config dir.
- A named config file that is missing is an error.
- The optional integer `schema_version` is validated before override keys, so a file this build cannot read reports the version instead of its keys as unknown.

#### Edge Cases

- Missing config file → error naming the offending key.
- Unknown config key → rejected.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The System module accepts one `.psd` input path, loads typed local configuration, validates `schema_version` before override keys, and discovers config through an ordered rule shared by CLI, API, and library callers. |
| Business Rules | Configuration discovery order: caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, `.psd/config.json`, XDG config dir. A named config file that is missing is an error. The optional integer `schema_version` is validated before override keys. |
| Edge Cases | Missing config file → error naming the offending key. Unknown config key → rejected. |
| Capability | CapabilitiesSystemConfiguration |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Config path (optional) or discovery rule |
| Output | Typed local configuration |
| Error | Missing file is an error; unknown key rejected |
| Event | None |
| Test | `load_configuration()` without config file returns PRD-aligned output defaults; unknown config key provided is rejected |
| Metric | None |

### FR-SYSTEM-002: Structured logging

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
| Description | Structured logging records run id and stage on every logged event; the terminal state and slot release are atomic via `_publish_terminal`. |
| Business Rules | Every log line carries run id and stage. Terminal state publication and slot release are one lock section on all three terminal paths. A terminal snapshot is never observable while the slot is still claimed. |
| Edge Cases | Cancel request during active run → terminal published at frame boundary, one step before reservation release. Retry fired at t0 after terminal observed → accepted. |
| Capability | CapabilitiesSystemLogging |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Run lifecycle event |
| Output | Structured log entry with run id and stage |
| Error | Terminal state not observable while slot claimed |
| Event | None |
| Test | Log event emitted records run id and stage; cancel during active run publishes terminal at frame boundary |
| Metric | None |

### FR-SYSTEM-003: Local path management

**Description:** Local path management resolves run folders and workspace directories, honouring configured `output_dir`/`workspace_dir`.

#### Business Logic

- `prepare()` honours configured `output_dir`/`workspace_dir`.
- Output path confines to managed directories.

#### Edge Cases

- Invalid output path → rejected before any run folder.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Local path management resolves run folders and workspace directories, honouring configured `output_dir`/`workspace_dir`. |
| Business Rules | `prepare()` honours configured `output_dir`/`workspace_dir`. Output path confines to managed directories. |
| Edge Cases | Invalid output path → rejected before any run folder. |
| Capability | CapabilitiesSystemPaths |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Configured output_dir, workspace_dir |
| Output | Resolved run folder paths |
| Error | Invalid path rejected |
| Event | None |
| Test | `prepare()` with configured output_dir honours output_dir; output path escaping managed dirs is rejected |
| Metric | None |

### FR-SYSTEM-004: Run-state observability

**Description:** Run-state observability tracks progress and terminal state; `overall_percent` freezes at the last active stage on terminal (FAILED/CANCELLED).

#### Business Logic

- A failed or cancelled run freezes `overall_percent` at the last active stage instead of reporting 100.
- All documented states are observable through progress events.

#### Edge Cases

- Failed run → percent frozen, not 100.
- Cancelled run → percent frozen, not 100.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Run-state observability tracks progress and terminal state; `overall_percent` freezes at the last active stage on terminal (FAILED/CANCELLED). |
| Business Rules | A failed or cancelled run freezes `overall_percent` at the last active stage instead of reporting 100. All documented states are observable through progress events. |
| Edge Cases | Failed run → percent frozen, not 100. Cancelled run → percent frozen, not 100. |
| Capability | CapabilitiesSystemProgress |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Stage transition event |
| Output | Progress percentage and stage |
| Error | Percent not reset to 100 on terminal |
| Event | None |
| Test | Failed run freezes `overall_percent` at last active stage; cancelled run freezes `overall_percent` at last active stage |
| Metric | None |

### FR-SYSTEM-005: Cancellation signaling

**Description:** Cancellation signaling supports spawn rollback, per-stage timeout budgets, cancellation flush, progress reset, and `CLEANUP_FAILED`.

#### Business Logic

- Spawn rollback cancels an in-flight spawn.
- Per-stage timeout budgets abort overlong stages.
- Cancellation flush drains pending progress.
- `CLEANUP_FAILED` is reported when cleanup cannot complete safely.

#### Edge Cases

- Cleanup cannot start (controller active or unsafe cleanup) → structured rejection.
- Cancel during run → flush then terminal.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Cancellation signaling supports spawn rollback, per-stage timeout budgets, cancellation flush, progress reset, and `CLEANUP_FAILED`. |
| Business Rules | Spawn rollback cancels an in-flight spawn. Per-stage timeout budgets abort overlong stages. Cancellation flush drains pending progress. `CLEANUP_FAILED` is reported when cleanup cannot complete safely. |
| Edge Cases | Cleanup cannot start (controller active or unsafe cleanup) → structured rejection. Cancel during run → flush then terminal. |
| Capability | CapabilitiesSystemLifecycle |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Cancel request |
| Output | Cancellation acknowledged / `CLEANUP_FAILED` |
| Error | Structured rejection if cleanup cannot start |
| Event | None |
| Test | Cancel during active run rolls back spawn and enforces timeout budgets; cleanup that cannot start is structured rejection |
| Metric | None |

### FR-SYSTEM-006: Cleanup

**Description:** Cleanup removes orphan run folders at import time and collects smoke test results.

#### Business Logic

- Orphan run folders are removed by cleanup.
- Smoke test runs at import time and collects tests.

#### Edge Cases

- None (cleanup is best-effort).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Cleanup removes orphan run folders at import time and collects smoke test results. |
| Business Rules | Orphan run folders are removed by cleanup. Smoke test runs at import time and collects tests. |
| Edge Cases | None (cleanup is best-effort). |
| Capability | CapabilitiesSystemWorkspace |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Run folder paths |
| Output | Orphan folders removed |
| Error | Best-effort; no error raised |
| Event | None |
| Test | Orphan run folders exist → `cleanup()` removes folders |
| Metric | None |

### FR-SYSTEM-007: Retry support

**Description:** Retry support allows a new run after a terminal state, with the refused window reduced from 257 ms to 5 ms.

#### Business Logic

- A retry fired at t0 (after terminal observed) is accepted instead of 409.
- Refused window measured live went from 257 ms to 5 ms.

#### Edge Cases

- Retry before terminal observed → 409 `ACTIVE_JOB_CONFLICT`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Retry support allows a new run after a terminal state, with the refused window reduced from 257 ms to 5 ms. |
| Business Rules | A retry fired at t0 (after terminal observed) is accepted instead of 409. Refused window measured live went from 257 ms to 5 ms. |
| Edge Cases | Retry before terminal observed → 409 `ACTIVE_JOB_CONFLICT`. |
| Capability | CapabilitiesSystemLifecycle |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Retry request |
| Output | Fresh run identity |
| Error | 409 if retry before terminal observed |
| Event | None |
| Test | Terminal observed → retry request accepted fresh run; retry before terminal → 409 `ACTIVE_JOB_CONFLICT` |
| Metric | None |

### FR-SYSTEM-008: Packaging metadata

**Description:** Packaging metadata matches PRD requirements for the System module package.

#### Business Logic

- Package metadata fields match PRD specification.

#### Edge Cases

- None.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | Packaging metadata matches PRD requirements for the System module package. |
| Business Rules | Package metadata fields match PRD specification. |
| Edge Cases | None. |
| Capability | CapabilitiesSystemLifecycle |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Input | Package definition |
| Output | Metadata matching PRD |
| Error | None |
| Event | None |
| Test | Package metadata checked → `validate_metadata()` matches PRD |
| Metric | None |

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
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../root_psd_timelapse_container.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
