# PSD Timelapse Engine — PRD v4.1

**Status:** Tiered roadmap contract — P0 CLI-only core, P1 AI agent surface, P2 admin dashboard, P3 SaaS expansion; aligned with the Scripting, Animator, and Compositor FRDs

**Product:** Local-first PSD-to-MP4 cinematic timelapse controller, extensible to hosted multi-user SaaS

**Input:** One `.psd` file per process

**Output:** One `.mp4` file per process

**Execution model:** Sequential jobs: only one PSD render job is active at a time. Intra-run parallelism is allowed only as an implementation detail after shared dependencies are complete, especially inside the Compositor after Canvas Mapping, and only when it does not change the externally visible job contract, determinism, output frame order, or completion order.

**Documentation authority:** PRD = product scope and source of truth. FRD = module behavior contract. README = developer operation. Where any two docs disagree, PRD wins unless the PRD is updated first.

## 1. Problem Statement

Users or design studios often manually screen record to showcase the design process of a PSD. This approach is time-consuming, inconsistent across devices, and difficult to synchronize with the actual sequence driven by different layer actions.

PSD Timelapse Engine solves this problem by reading the PSD layer structure, defining the sequence of layer actions based on the layer order in the file, generating cinematic motion, and combining it into a single consistent MP4 without manual screen recording. The roadmap expands the product from a local CLI core into an AI-agent-friendly platform, then an admin dashboard, and finally a hosted multi-user SaaS.

## 2. Goals, non-goals, and quality constraints

### 2.1 Primary goals

Deliver a deterministic, repeatable PSD-to-MP4 pipeline that can be operated from a local CLI surface first, then through AI-agent tools, then through an admin dashboard, and finally through a hosted SaaS surface without changing the core rendering contract.

### 2.2 Tiered scope

| Tier | Audience                       | Surface                   | Goal                                                                                                          |
| ---- | ------------------------------ | ------------------------- | ------------------------------------------------------------------------------------------------------------- |
| P0   | Developer / power user         | Local CLI only            | Core PSD-to-MP4 pipeline is complete, deterministic, and test-driven                                          |
| P1   | AI agent / automation engineer | MCP + skills + agent docs | The product is operable and discoverable by autonomous AI agents through standardized tools and documentation |
| P2   | Product owner / admin          | Local web dashboard       | Admin-facing local dashboard exposes control, logs, progress, and output management                           |
| P3   | End-user / customer            | Hosted web app SaaS       | Multi-user hosting, account model, upload queue, and managed rendering service                                |

### 2.3 Non-goals

| Not implemented                                    | Reason                                                                                                              |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Batch processing in P0                             | P0 is intentionally single-job CLI core                                                                             |
| Parallel jobs across runs                          | Only one active PSD job is allowed at any given time                                                                |
| Public SaaS in P0/P1/P2                            | SaaS is explicitly P3 expansion only                                                                                |
| Public REST API in P0/P1                           | Internal/local transport only until P3                                                                              |
| JWT/accounts/rate limiting in P0/P1/P2             | Not required before hosted multi-user SaaS                                                                          |
| Cloud deployment in P0/P1/P2                       | Local-first execution until P3                                                                                      |
| H.265 as mandatory target                          | H.264 is mandatory; additional codecs are extensions                                                                |
| AI narrative planning unrelated to agent operation | Not core to P1 agent operability                                                                                    |
| Scheduler and distributed lock in P0/P1/P2         | No parallel jobs across runs or distributed workers before P3                                                       |
| Advanced PSD blend-mode emulation in P0            | P0 FRDs define alpha compositing, reveal, clipping, and transparency; additional blend modes require a separate FRD |

### 2.4 Non-functional Requirements

- **Determinism:** identical input PSD, Scripting manifest, Animator manifest, configuration, and seed state must produce identical capability outputs, camera states, manifest/state transitions, and output MP4.
- **Performance:** a reference single-layer and five-layer fixture must complete within the CI performance budget declared in the repository CI configuration or system/controller FRD.
- **Reliability:** one active render job is enforced; a second job start must be rejected with a clear status. The Compositor orchestrator must also reject a concurrent second video within the same pipeline run.
- **Observability:** every run must emit structured logs, controller state, progress percentage, and final success/failure evidence for dashboard/agent display.
- **Portability:** output must be playable on standard MP4 players with H.264 + yuv420p.
- **Agent operability:** P1 surfaces must expose machine-readable contracts, error codes, and retry guidance suitable for autonomous agents.
- **Coordinate ownership:** Canvas Mapping is the shared coordinate contract for the Compositor. No capability may define a private coordinate formula that bypasses Canvas Mapping.
- **Transparency:** the pipeline must preserve alpha transparency and must not introduce a black matte or black background where transparency is expected.

## 3. Target Users

| Persona                        | Primary needs                                                                      |
| ------------------------------ | ---------------------------------------------------------------------------------- |
| Developer / power user         | Run deterministic PSD-to-MP4 locally from CLI                                      |
| AI agent / automation engineer | Operate, inspect, and control the pipeline through MCP/skills without human UI     |
| Product owner / admin          | Monitor, manage, and operate local/admin dashboard with logs, progress, and output |
| End-user / customer            | Upload PSD through hosted SaaS and receive rendered MP4                            |

Studio managers with needs for batch processing, multi-tenant orchestration, and queue management are in scope only for P3.

## 4. Layer sequence and user control

- The single source of truth for the layer sequence is the top-level layer order in the PSD file, not the layer names.
- The bottom-most top-level layer in the PSD file becomes the base/mockup and is executed first.
- Subsequent top-level layers are executed one by one according to the layer order in the PSD file.
- Users control the sequence by arranging the top-level layer order in the PSD file before running the process.
- Documentation or examples mentioning specific layer names must be marked as fixture examples, not universal requirements.
- The Scripting manifest is the downstream source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, visible frame range, and timing.
- The Animator must preserve the Scripting manifest's layer metadata and ordering. It may add motion and brush keyframe data but must not replace or reorder the Scripting layer sequence.

## 5. Core pipeline

```text
PSD
  ↓
Scripting: parse, validate, classify, sequence, duration, scripting manifest
  ↓
Animator: preserve manifest metadata, drag motion keyframes, brush reveal keyframes
  ↓
Compositor:
  Canvas Mapping
    → Interaction UI
    → Photoshop UI
    → Design Mockup
    → Camera Projection
    → Technical Rendering
    → sequential FFmpeg encode
  ↓
One MP4
  ↓
Surface: CLI / MCP / Dashboard / SaaS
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

**Implementation note — encoding ownership:** Per `modules/compositor/FRD.md`, H.264 MP4 encoding is a capability of the Compositor module's Technical Rendering capability. The PRD does not define a separate `Rendering` pipeline stage or a `modules/rendering/` module. This is an implementation-ownership clarification and does not alter any P0–P3 tier contract, priority, or acceptance criterion.

**Implementation note — intra-run parallelism:** The Compositor may build Interaction UI, Photoshop UI, and Design Mockup concurrently after Canvas Mapping when dependencies allow. Frame projection, rendering, encoding, and external job completion order must remain sequential and deterministic.

## 6. P0 Scope — CLI-only core

P0 is the local CLI-only core. The only required surface is the local CLI. No dashboard, no MCP, no AI-agent packaging, and no SaaS behavior is required in P0.

### P0.1 Scripting and PSD analysis

Scripting reads one PSD, validates the document, maps the top-level layer structure into domain objects, preserves PSD bottom-to-top order, classifies layers, computes sequential timing, and writes the scripting manifest consumed by Animator.

Scripting does not render pixels, animate frames, encode video, or expose a public API. Its manifest is the single source of truth for layer identity, z-order, bounds, visibility, animation type, source direction, and visible frame range.

Acceptance criteria:

- A four- or five-layer fixture produces the same number of animated actions as the animated top-level layers.
- The bottom-most top-level layer can be classified as `NONE` and remains visible throughout the timeline.
- Classification supports `NONE`, `BRUSH`, and `DRAG`.
- Animated layers have sequential, non-overlapping visible ranges.
- Duration follows the fixed P0 values defined in `modules/scripting/FRD.md`: `DRAG = 3.0s`, `BRUSH = 2.5s`, `NONE = 0.0s`.
- The manifest preserves layer identity, stable human-readable names, bottom-to-top z-order, PSD-native bounds, visibility, animation type, source direction, visible range, and timing.
- The manifest contains enough information for downstream stages to determine which layers are visible at a frame without re-reading PSD semantics.
- Missing input, unsupported extensions, corrupt documents, and invalid layer bounds fail with actionable validation errors.
- `.psb` and `.pdd` inputs are rejected with a clear unsupported-extension message.
- Re-running the same input produces the same classification, source directions, timing, and manifest contents.

### P0.2 Animator and cinematic motion

The Animator converts the Scripting manifest into deterministic animation data for the Compositor. It generates motion keyframes for `DRAG` layers, brush keyframes for `BRUSH` layers, and carries forward required Scripting manifest metadata.

The Animator is a pure logic module. It does not read PSD pixels, decide layer order, composite images, or encode MP4.

The product only has two layer animation modes:

- `DRAG` moves the layer at full opacity from its declared source direction to its PSD-native destination.
- `BRUSH` reveals the artwork progressively using brush path, direction, pressure, and progress. A full-layer opacity fade-in is not valid behavior.

Acceptance criteria:

- Every animated action produces reproducible keyframe data.
- Drag keyframes describe continuous movement from the selected source direction to the layer's PSD-native destination.
- The final drag keyframe holds the target position for all later frames.
- Drag motion does not produce position jumps.
- Invalid drag paths fall back to a valid linear path from the source edge.
- Missing required keyframes are reconstructed from valid neighboring boundary states when possible.
- Brush keyframes include brush path, size, pressure progression, and frame timing.
- Brush pressure progresses monotonically from unrevealed to fully revealed while artwork alpha remains full.
- Missing or invalid brush path data uses a deterministic directional fallback along the object's longest axis.
- An unresolvable brush path reports a capability-owned validation error.
- The Animator manifest preserves Scripting layer IDs, names, frame ranges, animation types, source directions, and layer order.
- The Animator does not replace the Scripting manifest's layer ordering.

### P0.3 Compositor and visual correctness

The Compositor converts one extracted PSD project into one 9:16 MP4 through a layered 2.5D scene pipeline. It is controlled by one Agent Compositor Orchestrator. One pipeline run processes exactly one video.

The Compositor has six capability owners:

1. **Canvas Mapping** — creates the shared coordinate mapping used by all other Compositor capabilities.
2. **Interaction UI** — renders cursor UI, drag pointer UI, and brush ring UI for the active animation action.
3. **Photoshop UI** — renders the adaptive Photoshop shell, including header, footer, sidebars, document viewport, and Layers panel.
4. **Design Mockup** — maps extracted base/mockup and design layers into independent scene planes and evaluates motion, visibility, reveal, and clipping.
5. **Camera Projection** — assembles mapped planes and applies one deterministic perspective camera to the complete scene.
6. **Technical Rendering** — renders projected scene frames into RGBA pixels and sequentially feeds FFmpeg for H.264 encoding.

The Compositor does not flatten the extracted PSD layer set before scene assembly. It preserves the manifest-declared order from Scripting.

Acceptance criteria:

- Canvas Mapping is established from output dimensions, extracted scene bounds, extracted scene origin, UI asset geometry, and the configured 9:16 output ratio.
- Extracted layer bounds, not PSD document canvas dimensions, define the scene bounds.
- Canvas Mapping round-trips representative scene and output points within tolerance.
- Invalid Canvas Mapping blocks dependent capabilities before projection or rendering.
- Interaction UI shows the cursor during `DRAG`, the brush ring during `BRUSH`, and hides both outside their action ranges.
- Interaction UI positions use Canvas Mapping and do not render artwork or Photoshop shell pixels.
- Brush UI size follows the active brush tool and target object geometry, using a configured minimum size for zero-dimension targets.
- Photoshop UI renders proportional header, footer, sidebars, document viewport, and Layers panel at the configured output resolution.
- The Photoshop UI Layers panel displays layers in the manifest-declared order from Scripting.
- The active layer state in the Photoshop UI follows the same action state as the current design plane.
- The Photoshop UI viewport artwork area remains transparent and does not introduce a black matte.
- Design Mockup preserves manifest-declared order from Scripting, not a hardcoded fixture order.
- The bottom-most PSD layer is treated as the base plane; upper layers follow file order.
- `DRAG` moves the full-alpha design from its declared start position to its native target.
- `BRUSH` reveals the design progressively using brush path, direction, pressure, and progress.
- A completed design remains visible unless the manifest says otherwise.
- Clipping begins only after motion or reveal completion and progresses as a wipe against the base silhouette.
- The base silhouette, including its bottom edge, is not cropped or clipped by the post-action clipping wipe.
- Hidden or invisible planes are skipped without corrupting other plane depth or visibility state.
- Scene planes preserve transparency and do not contain a black background.
- Camera projection applies one deterministic camera to canvas, mockup, design layers, Photoshop UI, cursor, and brush planes simultaneously.
- Camera motion is deterministic and free of random vibration or duplicated transforms.
- During a brush action, the camera may follow the active brush target with a close-up; when the active action changes, it transitions to the next target.
- The camera preserves the complete base artwork and required Photoshop shell regions in frame.
- A requested zoom that would crop required content is clamped to a safe camera state.
- No plane is composited afterward in screen space to bypass the camera.
- Technical Rendering clears the framebuffer to transparent `(0, 0, 0, 0)`, preserves alpha, and applies clipping only to design planes where required.
- Technical Rendering releases per-frame GPU resources deterministically.
- FFmpeg receives frames in sequential order and produces one H.264 1080×1920 MP4 by default.

P0 visual correctness is defined by z-order, visibility, alpha compositing, reveal, clipping, camera projection, and transparency. PSD blend-mode emulation beyond normal alpha compositing is not a P0 acceptance gate unless added by a future FRD.

### P0.4 Technical Rendering and video encoding

The Compositor's Technical Rendering capability produces H.264 MP4 output. The default output is 1080×1920, 30 FPS, CRF 18, and yuv420p pixel format. It accepts the projected RGBA frame from the Compositor, feeds frames to FFmpeg in order, emits progress to the controller, and cleans up temporary resources upon completion, failure, or cancellation.

Acceptance criteria:

- A real PSD fixture produces a valid MP4 that passes ffprobe.
- The frame count, frame rate, resolution, codec, and pixel format match the configuration.
- Output frames have the exact configured output dimensions.
- Frames are handed to FFmpeg in monotonically increasing frame order.
- Progress increases monotonically.
- FFmpeg errors are forwarded as displayable errors.
- Temporary rendering and encoding resources are cleaned up on completion, failure, or cancellation.
- The renderer is headless-CI compatible and preserves alpha channel expectations required by the encoding stage.

### P0.5 Sequential application controller

The system layer provides config, structured logging, local output paths, cancellation, progress aggregation, and a single sequential process controller. Intra-run parallelism can be used as an implementation detail as long as it does not alter the external job contract, determinism, output frame order, or completion order.

Acceptance criteria:

- Only one process can run at a time.
- A second process is rejected with a clear status.
- Cancel halts the active stage and cleans up temporary output.
- Failure saves the error ID and log context.
- A rerun can be performed after completion or failure.
- All state transitions can be tested without Redis or external services.
- Progress aggregation reflects Scripting, Animator, Compositor, and encoding stage state without duplicating module business logic.

### P0.6 Local CLI surface

The only required P0 surface is the local CLI. The CLI invokes the sequential controller, prints parsed layers, classifies layers, validates PSD, generates manifests, invokes animator/compositor utilities, and reports local system status. The CLI is a developer/power-user surface; it is not a product acceptance gate for higher tiers.

Acceptance criteria:

- The CLI can start a render from a local PSD path.
- Diagnostic commands delegate to the same controller and do not create a second pipeline.
- Help and error messages are actionable.
- No remote service is required.
- CLI output exposes enough state information for a developer to understand whether the run is idle, active, completed, failed, or cancelled.

## 7. P1 Scope — AI agent integration

P1 starts only after P0 passes end-to-end acceptance tests. P1 makes the product operable by autonomous AI agents through MCP, skills, and agent-facing documentation.

### P1.1 MCP adapter

Add MCP tools/resources for inspect PSD, validate PSD, start sequential render, read progress, cancel render, and retrieve output metadata. The MCP adapter must delegate to the same controller contract and must not add business logic or bypass controller rules.

Acceptance criteria:

- An agent can complete a full render lifecycle through MCP.
- Active-run conflicts are returned as structured results.
- Progress and cancellation are exposed through MCP.
- Output metadata is retrievable after completion.
- MCP errors include machine-readable error codes and retry guidance where appropriate.

### P1.2 Agent skills and documentation

Add or refine `SKILL.md` files and agent guides so AI agents can discover, install, and operate PSD Timelapse without bespoke prompting. This includes command contracts, error taxonomy, retry guidance, fixture usage, and configuration discovery.

Acceptance criteria:

- An agent can locate the relevant skill files.
- Skill instructions are consistent with the actual CLI/MCP surface.
- Agent-facing docs include deterministic behavior notes and failure recovery steps.
- Documentation examples using layer names are explicitly marked as fixture examples, not universal requirements.

### P1.3 API module for local transport

Formalize the internal local transport boundary used by agent and dashboard surfaces. It is not a public REST platform. It delegates all behavior to the sequential controller.

Acceptance criteria:

- Transport operations mirror controller state without duplicating state logic.
- A second start cannot create a second render.
- Cancel reaches the controller.
- Output metadata is local-only.
- The API boundary does not alter Scripting, Animator, or Compositor capability contracts.

## 8. P2 Scope — Admin web dashboard

P2 starts only after P1 acceptance is complete. P2 provides a local web dashboard for the product owner/admin.

### P2.1 Dashboard controller

The local web dashboard can select or upload one local PSD, choose basic output configurations, start the process, display state and progress per stage, display logs/errors, cancel the process, and provide a link to the MP4 when finished.

Acceptance criteria:

- A user can run a single render from the dashboard until MP4 is available.
- The start button is disabled when a process is active.
- Cancel updates state.
- Errors display actionable messages.
- Output can be downloaded locally.
- Dashboard progress reflects the same controller state used by CLI and MCP.

### P2.2 Admin features

Admin features may include local user/task inspection, log search, output cleanup, fixture management, and configuration review. Multi-user accounts, authentication, and cloud storage remain out of scope for P2.

Acceptance criteria:

- Admin tasks are performed through local dashboard actions.
- No remote account model is required.
- All admin actions preserve the single-job controller contract.
- Cleanup actions do not delete active-run artifacts required for deterministic failure diagnosis.

## 9. P3 Scope — Hosted SaaS expansion

P3 starts only after P2 is stable. P3 expands the project into a hosted application where users can upload PSDs, queue renders, and receive downloadable outputs through a multi-tenant web app.

### P9.1 Hosting and multi-user model

Introduce hosting, user accounts, job queues, multi-tenant storage, and managed rendering workers. The core pipeline contract remains unchanged; only the transport, storage, and execution boundaries change.

Acceptance criteria:

- Hosted users can upload PSDs and receive MP4 outputs.
- Job submission respects sequential or queued execution policies.
- Tenant data is isolated.
- The core Scripting → Animator → Compositor contract remains unchanged.

### P9.2 API and extensibility

Public-facing APIs, webhooks, and integrations may be added in P3. These are explicitly out of scope for P0/P1/P2.

Acceptance criteria:

- API contracts are versioned.
- External integrations do not bypass controller determinism.
- Usage limits and billing hooks are separated from core pipeline logic.
- Public APIs do not alter the deterministic output contract established in P0.

## 10. Feature matrix

| Feature                                                     | Priority | Target status          |
| ----------------------------------------------------------- | :------: | ---------------------- |
| PSD top-level layer analysis                                |    P0    | Mandatory              |
| Layer classification and sequencing                         |    P0    | Mandatory              |
| Sequential timeline and duration single-source              |    P0    | Mandatory              |
| Animator manifest metadata preservation                     |    P0    | Mandatory              |
| Deterministic drag motion keyframes                         |    P0    | Mandatory              |
| Brush reveal keyframes and pressure progression             |    P0    | Mandatory              |
| Canvas Mapping coordinate contract                          |    P0    | Mandatory              |
| Interaction UI cursor/brush overlay                         |    P0    | Mandatory              |
| Photoshop UI shell and Layers panel                         |    P0    | Mandatory              |
| Design Mockup plane order, visibility, reveal, and clipping |    P0    | Mandatory              |
| Camera projection pan/zoom/focus/clamp                      |    P0    | Mandatory              |
| Layer z-order, alpha compositing, and transparency          |    P0    | Mandatory              |
| Technical Rendering and H.264 MP4 encoding                  |    P0    | Mandatory              |
| Progress and cancellation                                   |    P0    | Mandatory              |
| Sequential one-video controller                             |    P0    | Mandatory              |
| Local CLI surface                                           |    P0    | Mandatory              |
| MCP adapter                                                 |    P1    | After P0               |
| Agent skills and docs                                       |    P1    | After P0               |
| Local transport API module                                  |    P1    | After P0               |
| Local admin web dashboard                                   |    P2    | After P1               |
| Admin inspection and cleanup                                |    P2    | After P1               |
| Hosted SaaS multi-user app                                  |    P3    | After P2               |
| Public REST API/webhooks                                    |    P3    | After P2               |
| Accounts, billing, queue orchestration                      |    P3    | After P2               |
| Batch processing                                            | Removed | Not in P0/P1/P2        |
| Parallel worker/scheduler/distributed lock                  | Removed | Not in P0/P1/P2        |
| JWT/rate limiting in P0/P1/P2                               | Removed | Not required before P3 |
| Cloud deployment in P0/P1/P2                                | Removed | Not required before P3 |

**Encoding note:** H.264 MP4 encoding is implemented within the Compositor module as the Technical Rendering capability. There is no separate `modules/rendering/` module and no standalone `Rendering` pipeline stage.

**Motion note:** The Animator contract is defined by deterministic keyframe generation, fallback behavior, and manifest preservation. Specific interpolation techniques such as Bezier or easing curves are implementation details only when they satisfy the Animator FRD's determinism and fallback requirements.

**Blend-mode note:** P0 requires correct z-order, visibility, alpha compositing, reveal, clipping, and transparency. Additional PSD blend-mode support is an extension and requires a future FRD before becoming mandatory.

## 11. Implementation sequence

| Order | Work package                              | Mandatory output                                                                                                            |
| ----: | ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
|     1 | Baseline branch and P0 pipeline contracts | Green quality gates; CLI-only P0 surface                                                                                    |
|     2 | P0 integration hardening                  | Official PSD → Scripting → Animator → Compositor Canvas Mapping/UI/Design/Camera/Technical Rendering encode → MP4 tests |
|     3 | P0 acceptance tests                       | Scripting, Animator, Compositor, controller, and CLI tests                                                                  |
|     4 | P1 MCP and agent skills                   | MCP tools/resources, skill docs, agent operability guide                                                                    |
|     5 | P1 local transport API                    | Delegation contract, active-run conflict, progress/cancel/output metadata                                                   |
|     6 | P2 local dashboard                        | Start, progress, logs, cancel, output metadata, local download                                                              |
|     7 | P2 admin hardening                        | Admin fixtures, cleanup, local config review                                                                                |
|     8 | P3 SaaS expansion                         | Hosting, accounts, upload queue, managed rendering, public API                                                              |

## 12. Definition of Done

- P0 is complete when one user can run one PSD through the local CLI, the pipeline processes all stages sequentially, Scripting produces a valid manifest, Animator preserves manifest order and produces deterministic keyframes, the Compositor's six capabilities produce a correct MP4, output MP4 meets specifications, progress and cancellation work, errors are explainable through logs, a second process is rejected when the first is active, and all test/lint/type/security/build gates pass.
- P1 is complete when an autonomous AI agent can operate the same pipeline through MCP/skills with deterministic outcomes, structured errors, and documented retry guidance.
- P2 is complete when the product owner can operate the local dashboard for control, logs, progress, and output management without remote services.
- P3 is complete when the project is hosted, multi-user upload is supported, job execution is managed, and public integration points are versioned and billed separately from core pipeline logic.

## 13. Open Questions / Risks

- The exact P3 hosting target, queue backend, and tenant isolation model are intentionally deferred.
- Agent skill taxonomy and MCP tool naming should be validated by actual agent usage before P1 is considered complete.
- The performance threshold for CI and golden-frame baseline needs to be defined before P0 is considered release-ready.
- The exact animator coordinate representation consumed by Canvas Mapping must be locked in the shared Animator/Compositor taxonomy and validated by integration tests. The product requirement is that Canvas Mapping is the sole conversion owner and that coordinate round-trips are deterministic.
- If future PSD blend-mode support becomes required, it must be introduced through a new or updated Compositor FRD before being added to P0 acceptance.

## References

[1]: README.md
[2]: ARCHITECTURE.md
[3]: modules/scripting/FRD.md
[4]: modules/animator/FRD.md
[5]: modules/compositor/FRD.md
[6]: modules/system/FRD.md
[7]: modules/api/FRD.md
[8]: TEST.md
