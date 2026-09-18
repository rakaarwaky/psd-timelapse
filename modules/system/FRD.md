# FRD — System Module

**Audience:** Engineers and QA implementing the local sequential controller, run lifecycle, and cross-cutting services.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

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

### FR-001: Load typed local configuration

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

### FR-002: Accept and reject render requests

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

### FR-003: Represent process state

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

### FR-004: Aggregate progress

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

### FR-005: Provide structured logging and error context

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

### FR-006: Handle cancellation and cleanup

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

### FR-007: Manage local output and run evidence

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

### FR-008: Support retry after terminal state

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

| Operation       | Input                                   | Output                               | Description                                                                  |
| --------------- | --------------------------------------- | ------------------------------------ | ---------------------------------------------------------------------------- |
| `load_config`   | Optional local config source            | `SystemConfig`                       | Load and validate typed local configuration.                                 |
| `start_render`  | PSD input path and optional overrides   | `RunHandle` or structured rejection | Start one sequential render if no active job exists.                         |
| `get_state`     | Optional run identifier                 | Controller state                     | Return current controller state.                                             |
| `get_progress`  | Optional run identifier                 | Progress snapshot                    | Return stage, current value, total value, percentage, and message.           |
| `cancel_render` | Optional run identifier                 | Cancellation result                  | Request cancellation and cleanup of the active render.                       |
| `get_run_result`| Optional run identifier                 | Run result metadata                  | Return terminal state, output path, error identifier, and evidence references. |

The System module’s API is a coordination contract. It must not expose operations that bypass Scripting validation, Animator determinism, or Compositor capability ownership.

## State Contract

| State           | Meaning                                                                 | New render allowed |
| --------------- | ----------------------------------------------------------------------- | -----------------: |
| `IDLE`        | No render has started. After a terminal state the controller reports that terminal state as the ready state; a new start transitions directly to `VALIDATING` |                Yes |
| `VALIDATING`  | Input and pre-planning validation are active                            |                 No |
| `PLANNING`    | Scripting manifest generation is active                                 |                 No |
| `ANIMATING`   | Animator keyframe generation is active                                  |                 No |
| `COMPOSITING` | Compositor scene assembly and frame stream generation are active        |                 No |
| `ENCODING`    | Renderer rasterization/sequential encode/finalization is active         |                 No |
| `COMPLETED`   | Output MP4 is available                                                 |                Yes |
| `FAILED`      | Render stopped with an error                                            |                Yes |
| `CANCELLED`   | Render stopped by caller                                                |                Yes |

## Error Contract

| Error scenario                       | Required behavior                                                                                   |
| ------------------------------------ | --------------------------------------------------------------------------------------------------- |
| Invalid configuration                | Reject before render start and expose configuration error                                           |
| Missing input                        | Reject before planning and expose input error                                                       |
| Unsupported extension detected early | Reject with clear unsupported-extension message; Scripting remains authoritative for PSD validation |
| Active render exists                 | Reject second request without mutating active state                                                 |
| Scripting failure                    | Transition to`FAILED` with Scripting error context                                                |
| Animator failure                     | Transition to`FAILED` with Animator error context                                                 |
| Compositor failure                   | Transition to`FAILED` with Compositor capability error context                                    |
| Renderer/rasterization failure       | Transition to`FAILED` with Renderer capability error context                                      |
| Encoding failure                     | Request encoder cancellation, remove partial output, transition to`FAILED`                        |
| User cancellation                    | Remove partial output and transition to`CANCELLED`                                                |
| Cleanup failure                      | Preserve primary terminal result and log secondary cleanup error                                    |
| Unwritable output/workspace dir or disk full at prepare | Reject before planning with `OUTPUT_UNAVAILABLE`; do not report a missing input |
| Logging failure                      | Preserve primary operation result and continue with safe fallback logging                           |

Recommended structured error identifiers include:

```text
CONFIG_INVALID
INPUT_MISSING
INPUT_UNSUPPORTED
ACTIVE_JOB_CONFLICT
VALIDATION_FAILED
PLANNING_FAILED
ANIMATION_FAILED
COMPOSITING_FAILED
ENCODING_FAILED
CANCELED_BY_CALLER
CLEANUP_FAILED
OUTPUT_UNAVAILABLE
```

> Note: `CANCELED_BY_CALLER` is the exact implemented code string (US spelling) in the system error-code taxonomy and is part of the public API error envelope; terminal state spelling uses `CANCELLED`. Consumers must match these strings verbatim.

### Error Code → Surface → Recovery

API payload is the standard `{error:{code,message,stage}}` envelope; `code` carries the value shown below.

| Error code | CLI display | API payload | Suggested recovery |
| --- | --- | --- | --- |
| `CONFIG_INVALID` | Config error on stderr, non-zero exit | `CONFIG_INVALID` | Fix config file / `--config` |
| `INPUT_MISSING` | Input error on stderr, non-zero exit | `INPUT_MISSING` | Check input path exists |
| `INPUT_UNSUPPORTED` | Unsupported-extension message | `INPUT_UNSUPPORTED` | Use a supported `.psd` input |
| `ACTIVE_JOB_CONFLICT` | Active-render conflict status | `ACTIVE_JOB_CONFLICT` | Wait for active job or cancel it |
| `VALIDATION_FAILED` | Validation error with detail | `VALIDATION_FAILED` | Correct the input that failed validation |
| `PLANNING_FAILED` | Stage `PLANNING` failure | `PLANNING_FAILED` | Read stderr / poll run error for stage detail |
| `ANIMATION_FAILED` | Stage `ANIMATING` failure | `ANIMATION_FAILED` | Read stderr / poll run error for stage detail |
| `COMPOSITING_FAILED` | Stage `COMPOSITING` failure | `COMPOSITING_FAILED` | Read stderr / poll run error for stage detail |
| `ENCODING_FAILED` | Stage `ENCODING` failure | `ENCODING_FAILED` | Read stderr / poll run error for stage detail |
| `CANCELED_BY_CALLER` | `CANCELLED` terminal status | `CANCELED_BY_CALLER` | Re-run after cancellation; no fix required |
| `CLEANUP_FAILED` | Cleanup failure accompanying a terminal result | `CLEANUP_FAILED` | Non-fatal; logged alongside terminal result |
| `OUTPUT_UNAVAILABLE` | Output-not-ready error | `OUTPUT_UNAVAILABLE` | Prepare failed (output dir unwritable or disk full): fix the output destination, then retry. A terminal run with `OUTPUT_UNAVAILABLE` after completion does not apply; completion always publishes `COMPLETED` to evidence before download. |

## Integration Points

- **3rd Party**: None required for P0 controller behavior. FFmpeg is used by the Renderer Video Encoder capability, not directly by the System module.
- **Internal**:
  - **Scripting** provides PSD validation, classification, timing, and scripting manifest output.
  - **Animator** provides motion/brush keyframes and animator manifest metadata preservation.
  - **Compositor** provides Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, Camera Projection, and the immutable `Iterator[SceneFrame]` scene stream.
  - **Renderer** provides render context management, texture/surface caching, frame rasterization, and sequential FFmpeg encoding.
  - **CLI**, **Web API**, and future **Dashboard** surfaces consume System controller state, progress, cancellation, and run result metadata.
- **Shared taxonomy**: `ControllerState`, `ProgressSnapshot`, `RunResult`, `SystemConfig`, and structured error identifiers should be shared across surfaces to avoid duplicate state logic.

## Non-functional Requirements

- **Local-first**: P0 controller behavior must work without remote services, Redis, cloud storage, or external schedulers.
- **Determinism**: Identical input PSD, manifests, configuration, and controller state produce identical external run behavior and terminal result.
- **Observability**: Every run emits structured logs, controller state, progress percentage, and final success/failure evidence.
- **Reliability**: One active render job is enforced; active-run conflicts are rejected clearly.
- **Testability**: State transitions, cancellation, retry, progress aggregation, and cleanup are unit-testable without a real GPU or real FFmpeg binary when using test doubles.
- **Error isolation**: A failed pipeline stage produces a structured error at the controller boundary and does not leave the controller permanently active.
- **Security**: The module shall not execute arbitrary code from PSD files and shall not require elevated privileges for local rendering.
- **Maintainability**: The System module must not duplicate Scripting, Animator, or Compositor business logic.

## Test Scenarios

Verification state for these scenarios lives in [BACKLOG.md](BACKLOG.md).

- Default configuration loads with PRD-aligned output defaults.
- Invalid configuration is rejected before render start.
- A render request with missing input path is rejected before planning.
- All documented states are observable in a P0 integration test.
- A second render is rejected while the first render is active.
- Active-run rejection does not mutate or cancel the active run.
- Progress is monotonic and includes stage, current value, total value, percentage, and message.
- Progress can be consumed by CLI and Web API / web UI surfaces.
- Cancellation removes partial output and exposes `CANCELLED`.
- Failure exposes an actionable message, error identifier, and log context.
- Encoding failure is reported as failure and does not leave partial MP4 as completed output.
- Retry after `COMPLETED`, `FAILED`, or `CANCELLED` starts a clean new run.
- Temporary state from a previous run does not leak into the next run.
- No queue, scheduler, distributed lock, or remote service is required for P0.
- `ENCODING` state is observable while Renderer rasterization/encoding is active, without System owning FFmpeg encoding logic.

## Assumptions & Constraints

- The System module coordinates pipeline execution but does not replace module contracts.
- Scripting, Animator, Compositor, and Renderer expose deterministic capability results and structured errors.
- The Compositor and Renderer report scene-generation and rasterization/encoding progress sufficiently for controller aggregation.
- One run is single-shot. The controller renders frame 0 to the last frame and keeps no frame-level checkpoint, so a failure in any stage, including FFmpeg dying mid-encode, ends the run, and `retry_render` starts a new run from frame 0 rather than continuing the interrupted one. Resumable rendering is out of scope for P0; it is filed as `WS-16` in the root `BACKLOG.md`.
- P0 surfaces are local-only; remote multi-user behavior is deferred to P3.
- Legacy queue, lock, scheduler, or distributed rendering code is not part of the P0 acceptance contract.

## Glossary

- **Controller**: The System-owned sequential process controller for one local render run.
- **Run**: One logical PSD-to-MP4 execution with a unique run identity.
- **Terminal state**: `COMPLETED`, `FAILED`, or `CANCELLED`.
- **Active state**: Any state from `VALIDATING` through `ENCODING`.
- **Progress snapshot**: A point-in-time structured progress report.
- **Run evidence**: Logs, state history, error identifiers, and output metadata explaining the final result.

## References

- PRD: `../../PRD.md`
- Scripting FRD: `../scripting/FRD.md`
- Animator FRD: `../animator/FRD.md`
- Compositor FRD: `../compositor/FRD.md`
- Renderer FRD: `../renderer/FRD.md`
- Test strategy: `../../TEST.md`
