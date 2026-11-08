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
| Input | Config path (optional) or discovery rule |
| Output | Typed local configuration |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Missing file is an error; unknown key rejected |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Defaults apply without any config file | `load_configuration()` | PRD-aligned output defaults |
| Unknown config key provided | `load_configuration()` | Key rejected |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Run lifecycle event |
| Output | Structured log entry with run id and stage |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Terminal state not observable while slot claimed |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Log event emitted | Controller logs | Run id and stage present |
| Cancel during active run | `cancel()` | Terminal published at frame boundary |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Configured output_dir, workspace_dir |
| Output | Resolved run folder paths |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Invalid path rejected |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Configured output_dir provided | `prepare()` | output_dir honoured |
| Output path escapes managed dirs | `prepare()` | Rejected |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Stage transition event |
| Output | Progress percentage and stage |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Percent not reset to 100 on terminal |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Failed run | Render fails | `overall_percent` frozen at last active stage |
| Cancelled run | Render cancelled | `overall_percent` frozen at last active stage |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Cancel request |
| Output | Cancellation acknowledged / `CLEANUP_FAILED` |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Structured rejection if cleanup cannot start |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Cancel during active run | `cancel()` | Spawn rolled back, timeout budgets enforced |
| Cleanup cannot start | Controller active | Structured rejection |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Run folder paths |
| Output | Orphan folders removed |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | Best-effort; no error raised |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Orphan run folders exist | `cleanup()` | Folders removed |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Retry request |
| Output | Fresh run identity |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | 409 if retry before terminal observed |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Terminal observed | Retry request | Fresh run accepted |
| Retry before terminal | Retry request | 409 `ACTIVE_JOB_CONFLICT` |

#### Metric

| Target Metric | Value |
|---------------|-------|

### FR-SYSTEM-008: Packaging metadata

**Description:** Packaging metadata matches PRD requirements for the System module package.

#### Business Logic

- Package metadata fields match PRD specification.

#### Edge Cases

- None.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Input | Package definition |
| Output | Metadata matching PRD |
| Protocol | `ISystemOperatorProtocol` |
| Method | `execute` |
| Event | None |
| Error | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Package metadata checked | `validate_metadata()` | Matches PRD |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
