# FRD — System Module

**Audience:** Engineers and QA implementing the local sequential controller, run lifecycle, and cross-cutting services.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

- PRD: `../../PRD.md`
- Scripting FRD: `../scripting/FRD.md`
- Animator FRD: `../animator/FRD.md`
- Compositor FRD: `../compositor/FRD.md`
- Renderer FRD: `../renderer/FRD.md`
- Test strategy: `../../TEST.md`

## System Overview

The System module owns the local sequential render controller and cross-cutting runtime services for one PSD-to-MP4 run. Its responsibilities are typed configuration, structured logging, local path management, run-state observability, progress aggregation, cancellation signaling, cleanup, and retry support after terminal states.

The System module coordinates the product-level pipeline stages exposed by the controller. It does not own PSD parsing, layer classification, manifest planning, motion keyframe generation, brush reveal generation, scene assembly, GPU rendering, or FFmpeg encoding.

- PSD parsing, validation, classification, timing, and scripting manifest ownership belong to **Scripting**.
- Motion keyframes, brush keyframes, and animator manifest metadata preservation belong to **Animator**.
- Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, Camera Projection, and scene stream generation belong to **Compositor**.
- Render context management, texture/surface caching, frame rasterization, and sequential FFmpeg encoding belong to **Renderer**.

Only one render job may be active at a time. Intra-run parallelism is permitted only as an implementation detail when it preserves the external job contract, determinism, output frame order, and completion order. The product deliberately does not require batch queues, parallel workers, scheduling, distributed locks, Redis, multi-tenant storage, or cloud coordination in P0/P1/P2.

```text
CLI / Web API / Dashboard request
            ↓
    System Controller
config / logs / paths / state / progress / cancel
            ↓
Scripting → Animator → Compositor → Renderer
                          |             |
        scene stream (Iterator[SceneFrame])
                                        +→ sequential FFmpeg encode
            ↓
terminal state + local MP4 + run evidence
```

## Functional Requirements

### FR-SYSTEM-001: Load typed local configuration

- **Description**: The System module shall load and validate local configuration for a render run.
- **Input**: Optional local config file, environment values, or caller-provided overrides.
- **Output**: Typed `SystemConfig` containing output dimensions, frame rate, codec, quality, pixel format, local output paths, temporary workspace paths, log level, and cleanup policy.
- **Business Rules**:
  - The default output contract shall align with PRD and Compositor FRD: `1080×1920`, `30 FPS`, H.264, CRF `18`, and `yuv420p` unless explicitly overridden.
  - Configuration loading shall not require a remote service.
  - Discovery shall check, in order: a caller-supplied path, `$PSD_TIMELAPSE_CONFIG`, the project workspace config file, then the user config directory. Every entry point uses this order.
  - Invalid configuration shall fail before a render starts.
- **Edge Cases**:
  - Missing config file uses validated defaults.
  - A config file may declare an integer `schema_version`. Absent means the current version; a version the build cannot read is rejected before any key is interpreted.
  - Unknown config fields are rejected with a configuration error that names them and lists the supported keys.
  - Invalid output dimensions, non-positive frame rate, unsupported codec, or unwritable output path are rejected.
- **Error Handling**: Invalid configuration produces a structured configuration error and prevents transition into an active render state.

### FR-SYSTEM-002: Accept and reject render requests

- **Description**: The controller shall accept render requests only when no other render is active.
- **Input**: Render request containing at least a local PSD input path and optional output/configuration overrides.
- **Output**: Accepted run handle or structured rejection.
- **Business Rules**:
  - A render may start only from `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.
  - Only one active render job is allowed at any time.
  - A second request while a render is active shall be rejected without mutating the active run state.
  - The one-active-render rule is per process. P0 takes no machine-wide lock: a CLI process and an API process hold separate reservations.
  - The controller may perform lightweight request validation, such as missing path detection, but detailed PSD validation belongs to Scripting.
- **Edge Cases**:
  - Repeated request after a terminal state is allowed as a new run.
  - Missing input path is rejected before planning.
  - Unsupported file extension may be rejected early, with Scripting remaining the authoritative PSD validator.
- **Error Handling**: Rejections shall return a clear state and structured error identifier, such as `ACTIVE_JOB_CONFLICT` or `INPUT_MISSING`.

### FR-SYSTEM-003: Represent process state

- **Description**: The controller shall expose explicit product states for one render run.
- **Input**: Stage lifecycle events from Scripting, Animator, Compositor, and controller-internal coordination.
- **Output**: Observable controller state.
- **Business Rules**:
  - The controller shall expose the PRD-required states:

    ```text
    IDLE
      → VALIDATING
      → PLANNING
      → ANIMATING
      → COMPOSITING
      → ENCODING
      → COMPLETED
    ```

  - Failure transitions to `FAILED`.
  - Caller cancellation transitions to `CANCELLED`.
  - `PLANNING` corresponds to Scripting manifest generation.
  - `ANIMATING` corresponds to Animator keyframe generation.
  - `COMPOSITING` corresponds to Compositor scene assembly and `SceneFrame` stream generation responsibilities.
  - `ENCODING` corresponds to the Renderer rasterization/encoding subphase, including sequential FFmpeg frame handoff and MP4 finalization.
  - The System module may expose `ENCODING` as a controller-visible state even though rasterization and encoding implementation ownership remains inside the Renderer.
- **Edge Cases**:
  - Cancellation during any active state transitions to `CANCELLED` after cleanup.
  - Failure during cleanup still results in a terminal state and must not leave the controller active.
  - Invalid state transitions shall be ignored or logged, not silently accepted.
- **Error Handling**: State corruption or invalid transition attempts produce structured controller errors and leave the controller in a safe terminal or idle state.

### FR-SYSTEM-004: Aggregate progress

- **Description**: The controller shall aggregate progress from pipeline stages into one run-level progress snapshot.
- **Input**: Stage progress events from Scripting, Animator, Compositor, and rasterization/encoding activity reported by Renderer Video Encoder.
- **Output**: Progress snapshot containing stage, current value, total value, percentage, and human-readable message.
- **Business Rules**:
  - Overall progress percentage shall be monotonic within one render run.
  - Progress shall be consumable by CLI, Web API, and local web UI surfaces.
  - Progress shall not duplicate business logic from Scripting, Animator, Compositor, or Renderer.
  - Progress may include sub-stage or capability labels when useful, but the external contract shall remain one run-level progress source.
- **Edge Cases**:
  - A stage that does not emit fine-grained progress may report coarse start/end progress.
  - Missing progress details fall back to a valid generic stage message.
  - Progress reporter failure shall not conceal or replace the primary render result.
  - A failed or cancelled run freezes at the last *reported* percentage, which may lag the stage that actually failed.
- **Error Handling**: Progress aggregation failures produce non-fatal warnings unless they prevent controller observability, in which case the run fails with a structured controller error.

### FR-SYSTEM-005: Provide structured logging and error context

- **Description**: The System module shall emit structured logs for run lifecycle, stage transitions, errors, cancellation, cleanup, and final result.
- **Input**: Runtime events from controller and pipeline stages.
- **Output**: Structured log records.
- **Business Rules**:
  - Logging runs two channels with a shared correlation point (request id / run id). The rotating app log carries severity but no run id (by design, ARCHITECTURE §12); the per-run JSONL evidence carries run id and stage but no severity field (status is lifecycle state, not severity).
  - Each app-log record shall include at least severity, stage or component, and message.
  - Logs may include input path, output path, frame index, stage name, error identifier, and timing context.
  - Failure logs shall preserve the primary error identifier and enough context for diagnosis.
  - Logging shall not execute remote calls in P0.
- **Edge Cases**:
  - Logging backend failure shall fall back to safe minimal logging and must not conceal the primary pipeline error.
  - Sensitive local paths may be included because P0 is local-first, but secrets or credentials must never be logged.
- **Error Handling**: A logging failure is secondary to the primary run result and shall be reported without replacing it.

### FR-SYSTEM-006: Handle cancellation and cleanup

- **Description**: The controller shall support caller cancellation and deterministic cleanup for active runs.
- **Input**: Cancel request from CLI, Web API, web UI, or internal failure policy.
- **Output**: Terminal `CANCELLED` state and cleaned local artifacts.
- **Business Rules**:
  - Cancellation shall be observed at sequential stage or frame boundaries.
  - Upon cancellation, the controller shall stop starting new work, signal the active stage, request encoder cancellation when active, remove partial output, and expose `CANCELLED`.
  - Partial MP4 output shall not remain as a valid completed artifact. This build exposes no preserve-debug-artifacts setting; `cleanup_on_failure = false` is the only retention switch.
  - Cleanup shall also remove temporary run state that could leak into a future run.
- **Edge Cases**:
  - Cancel after a terminal state is a no-op.
  - Cleanup failure shall not hide the cancellation result; it shall be logged as a cleanup warning or secondary error.
  - If cancellation occurs during encoding, the Renderer encoder boundary is notified through the controller cancellation signal.
- **Error Handling**: Cancellation failures produce a structured cancellation error, but the controller must still reach a terminal state.

### FR-SYSTEM-007: Manage local output and run evidence

- **Description**: The System module shall manage local output paths and run result evidence for one render.
- **Input**: System configuration, run identifier, final MP4 path, manifest paths, and terminal state.
- **Output**: Run result metadata containing state, output path, error information if failed, and final evidence references.
- **Business Rules**:
  - The final MP4 is exposed only when the run reaches `COMPLETED`.
  - Failed or cancelled runs shall not expose partial MP4 output as a successful artifact by default.
  - The System module owns local path conventions but does not own manifest contents or MP4 encoding implementation.
  - Output artifacts shall be local filesystem artifacts in P0.
- **Edge Cases**:
  - Disk full, unwritable directory, or missing parent directory fails with a local output error.
  - A completed run may be followed by a new run that creates new output artifacts without depending on previous temporary state.
- **Error Handling**: Local output failures produce structured path or IO errors and prevent false success reporting.

### FR-SYSTEM-008: Support retry after terminal state

- **Description**: After a terminal state, the controller shall allow a new render request.
- **Input**: New or repeated PSD input path and optional configuration overrides.
- **Output**: New run execution from `IDLE` or equivalent ready state.
- **Business Rules**:
  - After `COMPLETED`, `FAILED`, or `CANCELLED`, the controller may be invoked again.
  - Temporary state from a prior run must not leak into the next run.
  - A retry shall create a new logical run identity for logs, progress, and output evidence.
  - The same input PSD may be reused for a retry.
- **Edge Cases**:
  - Retry after cancellation must not reuse partial output as valid input.
  - Retry after failure should preserve previous logs/artifacts only according to configured retention policy.
- **Error Handling**: If retry cannot start because the controller is still active or cleanup failed unsafely, the controller returns a structured rejection.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one method covering all capabilities |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | one row per public method |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| ... | ... | ... | ... |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| ... | ... | ... |

## Test Scenarios

- **Scenario**: system controller lifecycle transitions fire the documented progress events end to end.
- **Scenario**: a cancelled render leaves no partial MP4 and reports `CANCELLED` in the result payload.
- **Scenario**: an invalid config path is rejected before any pipeline work and the error envelope names the offending key.

## Assumptions & Constraints

{...}

## Glossary

- **Term**: {...}
