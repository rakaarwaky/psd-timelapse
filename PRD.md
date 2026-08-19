# PSD Timelapse Engine — PRD v3.0

**Status:** Baseline contract — documentation-driven development

**Product:** Local PSD-to-MP4 cinematic timelapse controller

**Input:** One `.psd` file per process

**Output:** One `.mp4` file per process

**Execution model:** Sequential jobs: only one PSD render job is active at a time. Intra-run parallelism is allowed as a sequencing/implementation detail only when it does not change the externally visible job contract, determinism, or completion order.

**Documentation authority:** PRD = product scope and source of truth. FRD = module behavior contract. README = developer operation. Where any two docs disagree, PRD wins unless the PRD is updated first.

## 1. Problem Statement

Users or design studios often manually screen record to showcase the design process of a PSD. This approach is time-consuming, inconsistent across devices, and difficult to synchronize with the actual sequence driven by different layer actions.

The PSD Timelapse Engine solves this problem by reading the PSD layer structure, defining the sequence of layer actions based on the layer order in the file, generating cinematic motion, and combining it into a single consistent MP4 without manual screen recording.

## 2. Goals, non-goals, and quality constraints

### 2.1 Primary goals

The product's goal is to produce an accurate and cinematic design process video from the PSD layer structure. Core visual quality comes from the correct layer sequence matching the PSD layer order, motion paths, camera direction, brush simulation, drag animation, blending, cursor, and consistent MP4 encoding.

### 2.2 Non-goals


| Not implemented                                 | Reason                                                                      |
| ------------------------------------------------- | ----------------------------------------------------------------------------- |
| Batch processing                                | The product only processes one video at a time.                             |
| Parallel jobs across runs                       | Only one active PSD job is allowed at any given time.                       |
| Public SaaS or multi-tenant                     | The dashboard is strictly a local controller for the application.           |
| Public REST API                                 | Internal dashboard endpoints are not a public API product.                  |
| JWT, user accounts, rate limiting               | There is no remote user model within this scope.                            |
| Separate WebSocket platform                     | Progress is adequately presented by the dashboard via the local controller. |
| Cloud deployment and MinIO                      | Local storage is sufficient for the product target.                         |
| H.265 as a mandatory target                     | H.264 is the mandatory output; additional codecs are only extensions.       |
| AI narrative planning and custom theme platform | Not core value in this product phase.                                       |
| Scheduler and distributed lock                  | No parallel jobs across runs or distributed workers.                        |

### 2.3 Non-functional Requirements

- Determinism: identical input PSD, config, and seed state must produce identical output MP4 bytes and manifest/state transitions.
- Performance: a reference single-layer and five-layer fixture must complete within the CI performance budget declared in the system module FRD.
- Reliability: one active render job is enforced; a second job start must be rejected with a clear status.
- Observability: every run must emit structured logs, controller state, progress percentage, and final success/failure evidence for dashboard display.
- Portability: output must be playable on standard MP4 players with H.264 + yuv420p.

## 3. Target Users


| Persona            | Primary needs                                                       |
| -------------------- | --------------------------------------------------------------------- |
| Digital artist     | Converting PSDs into process videos for portfolios or social media. |
| Freelance designer | Achieving cinematic output without manual screen recording.         |
| Design educator    | Accurately showcasing the design build sequence.                    |

Studio managers with needs for batch processing, API integration, and queue orchestration are out of scope for this version.

## 4. Layer sequence and user control

- The single source of truth for the layer sequence is the layer order in the PSD file, not the layer names.
- The bottommost layer in the PSD file becomes the base/mockup and is executed first.
- Subsequent layers are executed one by one according to the layer order in the PSD file.
- Users control the sequence by arranging the layer order in the PSD file before running the process.
- Documentation or examples mentioning specific layer names must be marked as fixture examples, not universal requirements.

## 5. P0 product pipeline

```text
PSD
  ↓
Scripting: parse, validate, classify, sequence, duration, manifest
  ↓
Animator: motion path, brush reveal, drag motion, camera keyframes
  ↓
Compositor: coordinate mapping, layer blending, z-order, cursor/UI overlay
  ↓
Rendering: frame encoding, progress, H.264 MP4
  ↓
Local Dashboard: status, logs, preview metadata, download output
```

The pipeline runs within a single application controller with explicit states:

```text
IDLE
  → VALIDATING
  → PLANNING
  → ANIMATING
  → COMPOSITING
  → ENCODING
  → COMPLETED
```

On error or cancellation, the controller transitions to `FAILED` or `CANCELLED`. Only one processing job is allowed to be active. New inputs must be rejected when the controller is in a state other than `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

## 5. P0 Scope — all core features are mandatory

### P0.1 Scripting and PSD analysis

Scripting is required to read the PSD layer structure through the reader contract, validate the PSD, calculate complexity based on area ratio, classify layers, construct the action sequence based on the PSD layer order, and generate a manifest that serves as the single source of truth for the animator.

The acceptance criteria are that a four- or five-layer fixture produces the same number of actions as the animated layers; the background layer can be marked as non-animated; classification supports BRUSH, DRAG, and NONE; duration is calculated from one official capability; and the manifest can be read without losing names, z-order, bounds, visibility, and timing.

### P0.2 Animator and cinematic motion

The animator must support cubic Bezier motion paths, linear/ease-in/ease-out easing, drag animation, brush reveal mask, pressure simulation, and camera pan/zoom. The camera state must have at least two keyframes and be clamped to canvas bounds. The product only has two layer animation modes: `drag` moves the layer at full opacity, while `brush` opens up the artwork area through a progressive reveal mask; a full-layer opacity fade-in is not a valid behavior.

The acceptance criteria are that every action produces a reproducible animation state; invalid paths fall back to linear; brush animations produce a valid reveal mask; drag motion does not produce position jumps; and the camera moves according to keyframes without exceeding canvas bounds.

### P0.3 Compositor and visual correctness

The compositor must assemble frames based on world/canvas/camera/viewport coordinate mapping, opacity, visibility, z-order, and blend mode according to the manifest sequence from Scripting. At minimum, the modes that must be validated are Normal, Multiply, Screen, and Overlay; support for additional modes can be added after basic correctness is stable. Cursor brush/drag and UI overlays are part of the core because the video must show the process, not just the final result.

The acceptance criteria are that five layers produce a frame buffer with correct z-order and pixel output; hidden layers are not rendered; opacity is applied consistently; invalid blends fall back to Normal; the cursor is positioned at the animation state; and frame assembly does not alter the output size.

### P0.4 Rendering MP4

Rendering must produce H.264 MP4 with a default of 1080×1920, 30 FPS, CRF 18, and yuv420p pixel format. Encoding must accept the compositor frame buffer, emit progress to the controller, and clean up temporary resources upon completion, failure, or cancellation.

The acceptance criteria are that a real PSD fixture can produce a valid MP4 that passes ffprobe; the frame count, frame rate, resolution, codec, and pixel format match the configuration; progress increases monotonically; and FFmpeg errors are forwarded as displayable dashboard errors.

### P0.5 Sequential application controller

The system layer only provides config, structured logging, local output paths, cancellation, progress aggregation, and a single sequential process controller. Intra-run parallelism can be used as an implementation detail as long as it does not alter the external job contract, determinism, or completion order.

The acceptance criteria are that only one process can run at a time; a second process is rejected with a clear status; cancel halts the active stage and cleans up temporary output; failure saves the error ID and log context; a rerun can be performed after completion or failure; and all state transitions can be tested without Redis or external services.

### P0.6 Local web dashboard controller

The web dashboard is the only primary UI. The dashboard must be able to select or upload a single local PSD, choose basic output configurations, start the process, display the state and progress per stage, display logs/errors, cancel the process, and provide a link to the MP4 when finished.

The dashboard is not designed as a SaaS. The dashboard backend may use internal HTTP endpoints, polling, or simple local mechanisms for browser-controller communication, but these endpoints are not a public API contract and do not require JWT, user accounts, rate limiting, tenant isolation, or cloud storage.

The acceptance criteria are that a user can run a single render from the dashboard until the MP4 is available; the start button is disabled when a process is active; cancel updates the state; errors are displayed with actionable messages; and the output can be downloaded from the local machine.

## 6. P1 Scope — MCP and API module integration

P1 is only worked on after all P0 features pass end-to-end acceptance tests. P0 documentation must explain inputs, outputs, state transitions, error handling, and acceptance evidence before P1 implementation begins.

The main P1 features are an API module for the dashboard and an MCP adapter to invoke operations already available on the application controller: inspect PSD, validate PSD, start sequential render, read progress, cancel render, and retrieve output metadata.

The MCP and API modules must not add new business logic or bypass the dashboard/controller. They only serve as additional interfaces to the same contract. If time permits, the CLI can be retained as a developer utility for local diagnostics, but the CLI is not a product acceptance gate and must not shift P0 completion.

## 7. Revised feature matrix


| Feature                                    | Priority | Target status              |
| -------------------------------------------- | :--------: | ---------------------------- |
| PSD layer analysis                         |    P0    | Mandatory                  |
| Layer classification and sequencing        |    P0    | Mandatory                  |
| Timeline and duration single-source        |    P0    | Mandatory                  |
| Cubic Bezier and easing                    |    P0    | Mandatory                  |
| Brush stroke/reveal simulation             |    P0    | Mandatory                  |
| Drag animation                             |    P0    | Mandatory                  |
| Camera pan/zoom                            |    P0    | Mandatory                  |
| Coordinate mapping                         |    P0    | Mandatory                  |
| Layer blending and z-order                 |    P0    | Mandatory                  |
| Cursor and UI overlay                      |    P0    | Mandatory                  |
| H.264 MP4 encoding                         |    P0    | Mandatory                  |
| Progress and cancellation                  |    P0    | Mandatory                  |
| Sequential one-video controller            |    P0    | Mandatory                  |
| Local web dashboard controller             |    P0    | Mandatory                  |
| API module for dashboard                   |    P1    | After P0 controller        |
| Batch processing                           | Removed | Not implemented            |
| Parallel worker/scheduler/distributed lock | Removed | Not implemented            |
| Public REST API/SaaS                       | Removed | Not implemented            |
| JWT/rate limiting/multi-tenant storage     | Removed | Not implemented            |
| CLI as primary surface                     | Deferred | Optional developer utility |
| MCP integration                            |    P1    | Worked on after P0         |
| AI narrative planning                      | Removed | Not implemented            |
| Custom themes platform                     | Removed | Not implemented            |
| Cloud deployment                           | Removed | Not implemented            |

## 8. New implementation sequence


| Order | Work package                                  | Mandatory output                                                                                    |
| ------: | ----------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
|     1 | Baseline branch and pipeline contracts        | Branch from`origin/develop`, green quality gates, documented input/output contracts for each stage. |
|     2 | Pipeline integration hardening                | Official`PSD → scripting → animator → compositor → rendering → MP4` tests.                     |
|     3 | Animator acceptance tests and refinement      | Bezier, easing, brush, drag, camera, bounds, and fallback tests.                                    |
|     4 | Compositor correctness and golden-frame tests | Coordinate mapping, z-order, blend, cursor, overlay, and frame buffer tests.                        |
|     5 | Sequential application controller             | State machine, cancel, failure, manual retry, one-active-process invariant.                         |
|     6 | Local dashboard controller                    | Start, progress, logs, cancel, output metadata, and local download.                                 |
|     7 | End-to-end P0 hardening                       | Regression fixtures, performance baseline, cleanup, packaging, and CI gates.                        |
|     8 | MCP adapter                                   | MCP tools/resources for inspect, render, progress, cancel, and output metadata.                     |

## 9. Definition of Done P0

P0 is considered complete when a single user can run a single PSD through the local dashboard, the pipeline processes all stages sequentially, the MP4 output meets specifications, progress and cancellation work, errors are explainable through logs, a second process is rejected when the first is active, and all test/lint/type/security/build gates pass.

No P0 acceptance criteria require batch processing, parallel execution, public API, JWT, SaaS deployment, cloud storage, or a multi-user dashboard.

## Open Questions / Risks

- The actual layer sequence in the reference fixture needs to be verified once from the original PSD file, as the current documentation has cross-document notes that are not yet uniform.
- The performance threshold for CI and the golden-frame baseline needs to be defined before P0 is considered release-ready.
- Support for `.psb`/`.pdd` is excluded from the current product scope; if user needs arise, that change must start from the PRD first.

## References

[1]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/PRD.md
[2]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/ARCHITECTURE.md
[3]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/scripting/FRD.md
[4]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/animator/FRD.md
[5]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/compositor/FRD.md
[6]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/system/FRD.md
[7]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/modules/api/FRD.md
