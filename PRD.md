# PSD Timelapse Engine — PRD v4.0

**Status:** Tiered roadmap contract — P0 CLI-only core, P1 AI agent surface, P2 admin dashboard, P3 SaaS expansion

**Product:** Local-first PSD-to-MP4 cinematic timelapse controller, extensible to hosted multi-user SaaS

**Input:** One `.psd` file per process

**Output:** One `.mp4` file per process

**Execution model:** Sequential jobs: only one PSD render job is active at a time. Intra-run parallelism is allowed as an implementation detail only when it does not change the externally visible job contract, determinism, or completion order.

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

| Not implemented                                    | Reason                                                        |
| -------------------------------------------------- | ------------------------------------------------------------- |
| Batch processing in P0                             | P0 is intentionally single-job CLI core                       |
| Parallel jobs across runs                          | Only one active PSD job is allowed at any given time          |
| Public SaaS in P0/P1/P2                            | SaaS is explicitly P3 expansion only                          |
| Public REST API in P0/P1                           | Internal/local transport only until P3                        |
| JWT/accounts/rate limiting in P0/P1/P2             | Not required before hosted multi-user SaaS                    |
| Cloud deployment in P0/P1/P2                       | Local-first execution until P3                                |
| H.265 as mandatory target                          | H.264 is mandatory; additional codecs are extensions          |
| AI narrative planning unrelated to agent operation | Not core to P1 agent operability                              |
| Scheduler and distributed lock in P0/P1/P2         | No parallel jobs across runs or distributed workers before P3 |

### 2.4 Non-functional Requirements

- Determinism: identical input PSD, config, and seed state must produce identical output MP4 bytes and manifest/state transitions.
- Performance: a reference single-layer and five-layer fixture must complete within the CI performance budget declared in the system module FRD.
- Reliability: one active render job is enforced; a second job start must be rejected with a clear status.
- Observability: every run must emit structured logs, controller state, progress percentage, and final success/failure evidence for dashboard/agent display.
- Portability: output must be playable on standard MP4 players with H.264 + yuv420p.
- Agent operability: P1 surfaces must expose machine-readable contracts, error codes, and retry guidance suitable for autonomous agents.

## 3. Target Users

| Persona                        | Primary needs                                                                      |
| ------------------------------ | ---------------------------------------------------------------------------------- |
| Developer / power user         | Run deterministic PSD-to-MP4 locally from CLI                                      |
| AI agent / automation engineer | Operate, inspect, and control the pipeline through MCP/skills without human UI     |
| Product owner / admin          | Monitor, manage, and operate local/admin dashboard with logs, progress, and output |
| End-user / customer            | Upload PSD through hosted SaaS and receive rendered MP4                            |

Studio managers with needs for batch processing, multi-tenant orchestration, and queue management are in scope only for P3.

## 4. Layer sequence and user control

- The single source of truth for the layer sequence is the layer order in the PSD file, not the layer names.
- The bottommost layer in the PSD file becomes the base/mockup and is executed first.
- Subsequent layers are executed one by one according to the layer order in the PSD file.
- Users control the sequence by arranging the layer order in the PSD file before running the process.
- Documentation or examples mentioning specific layer names must be marked as fixture examples, not universal requirements.

## 5. Core pipeline

```text
PSD
  ↓
Scripting: parse, validate, classify, sequence, duration, manifest
  ↓
Animator: motion path, brush reveal, drag motion
  ↓
Compositor: canvas mapping, layer blending, z-order, 2.5D scene (Photoshop UI shell, camera projection, cursor/brush overlay, clipping wipe), H.264 encode → MP4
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

**Implementation note — encoding ownership (no tier change):** Per `modules/compositor/FRD.md` (FR-006 Technical Rendering), H.264 MP4 encoding (ModernGL framebuffer → `encode_frame` → FFmpeg) is a *capability of the Compositor module*. The PRD no longer describes a separate `Rendering` pipeline stage or a `modules/rendering/` module. This is an implementation-ownership clarification only and does **not** alter any P0–P3 tier contract, priority, or acceptance criterion.

## 6. P0 Scope — CLI-only core

P0 is the local CLI-only core. The only required surface is the local CLI. No dashboard, no MCP, no AI-agent packaging, and no SaaS behavior is required in P0.

### P0.1 Scripting and PSD analysis

Scripting reads the PSD layer structure, validates the PSD, calculates complexity based on area ratio, classifies layers, constructs the action sequence based on the PSD layer order, and generates a manifest that serves as the single source of truth for the animator.

Acceptance criteria: a four- or five-layer fixture produces the same number of actions as the animated layers; the background layer can be marked as non-animated; classification supports BRUSH, DRAG, and NONE; duration follows the fixed P0 values defined in `modules/scripting/FRD.md` (FR-003): `DRAG = 3.0s`, `BRUSH = 2.5s`, `NONE = 0.0s`; and the manifest can be read without losing names, z-order, bounds, visibility, and timing.

### P0.2 Animator and cinematic motion

The animator supports cubic Bezier motion paths, linear/ease-in/ease-out easing, drag animation, brush reveal mask, and pressure simulation. The product only has two layer animation modes: `drag` moves the layer at full opacity, while `brush` opens up the artwork area through a progressive reveal mask; a full-layer opacity fade-in is not valid behavior.

Acceptance criteria: every action produces a reproducible animation state; invalid paths fall back to linear; brush animations produce a valid reveal mask; and drag motion does not produce position jumps.

The detailed motion-path and pressure-simulation contract is specified in `modules/animator/FRD.md`. Camera projection (CameraState, keyframes, transition/clamp) is a compositor concern — see `modules/compositor/FRD.md` (FR-005 Camera Projection).

### P0.3 Compositor and visual correctness

The compositor assembles frames based on world/canvas/camera/viewport coordinate mapping, opacity, visibility, z-order, and blend mode according to the manifest sequence from Scripting. At minimum, the modes that must be validated are Normal, Multiply, Screen, and Overlay; support for additional modes can be added after basic correctness is stable. Cursor brush/drag and UI overlays are core because the video must show the process, not just the final result.

Acceptance criteria: five layers produce a frame buffer with correct z-order and pixel output; hidden layers are not rendered; opacity is applied consistently; invalid blends fall back to Normal; the cursor is positioned at the animation state; the camera projects the scene and is clamped so it never exceeds canvas bounds; and frame assembly does not alter the output size.

The compositor owns six capabilities per `modules/compositor/FRD.md`: Canvas Mapping (FR-004, the shared coordinate system), Interaction UI (FR-001, cursor/brush overlay), Photoshop UI (FR-002, the Photoshop shell), Design Mockup (FR-003, layer planes and post-action clipping wipe), Camera Projection (FR-005, produces CameraState and the camera transition/clamp logic), and Technical Rendering (FR-006, ModernGL + `encode_frame` → FFmpeg H.264 encode). There is no separate `modules/rendering/` module — encoding lives inside the compositor. The Normal/Multiply/Screen/Overlay blend-mode requirement above remains in force; the FRD expands the compositor's scope beyond pure blending to the full cinematic scene assembly.

### P0.4 Video encoding Compositor Technical Rendering

The Compositor's Technical Rendering capability produces H.264 MP4 with a default of 1080×1920, 30 FPS, CRF 18, and yuv420p pixel format. It accepts the projected RGBA frame from the compositor, feeds frames to FFmpeg in order, emits progress to the controller, and cleans up temporary resources upon completion, failure, or cancellation.

Acceptance criteria: a real PSD fixture can produce a valid MP4 that passes ffprobe; the frame count, frame rate, resolution, codec, and pixel format match the configuration; progress increases monotonically; and FFmpeg errors are forwarded as displayable errors.

### P0.5 Sequential application controller

The system layer provides config, structured logging, local output paths, cancellation, progress aggregation, and a single sequential process controller. Intra-run parallelism can be used as an implementation detail as long as it does not alter the external job contract, determinism, or completion order.

Acceptance criteria: only one process can run at a time; a second process is rejected with a clear status; cancel halts the active stage and cleans up temporary output; failure saves the error ID and log context; a rerun can be performed after completion or failure; and all state transitions can be tested without Redis or external services.

### P0.6 Local CLI surface

The only required P0 surface is the local CLI. The CLI invokes the sequential controller, prints parsed layers, classifies layers, validates PSD, generates manifests, invokes animator/compositor utilities, and reports local system status. The CLI is a developer/power-user surface; it is not a product acceptance gate for higher tiers.

Acceptance criteria: the CLI can start a render from a local PSD path; diagnostic commands delegate to the same controller and do not create a second pipeline; help and error messages are actionable; and no remote service is required.

## 7. P1 Scope — AI agent integration

P1 starts only after P0 passes end-to-end acceptance tests. P1 makes the product operable by autonomous AI agents through MCP, skills, and agent-facing documentation.

### P1.1 MCP adapter

Add MCP tools/resources for inspect PSD, validate PSD, start sequential render, read progress, cancel render, and retrieve output metadata. The MCP adapter must delegate to the same controller contract and must not add business logic or bypass controller rules.

Acceptance criteria: an agent can complete a full render lifecycle through MCP; active-run conflicts are returned as structured results; progress and cancellation are exposed through MCP; and output metadata is retrievable after completion.

### P1.2 Agent skills and documentation

Add or refine `SKILL.md` files and agent guides so AI agents can discover, install, and operate PSD Timelapse without bespoke prompting. This includes command contracts, error taxonomy, retry guidance, fixture usage, and configuration discovery.

Acceptance criteria: an agent can locate the relevant skill files; skill instructions are consistent with the actual CLI/MCP surface; and agent-facing docs include deterministic behavior notes and failure recovery steps.

### P1.3 API module for local transport

Formalize the internal local transport boundary used by agent and dashboard surfaces. It is not a public REST platform. It delegates all behavior to the sequential controller.

Acceptance criteria: transport operations mirror controller state without duplicating state logic; a second start cannot create a second render; cancel reaches the controller; and output metadata is local-only.

## 8. P2 Scope — Admin web dashboard

P2 starts only after P1 acceptance is complete. P2 provides a local web dashboard for the product owner/admin.

### P2.1 Dashboard controller

The local web dashboard can select or upload one local PSD, choose basic output configurations, start the process, display state and progress per stage, display logs/errors, cancel the process, and provide a link to the MP4 when finished.

Acceptance criteria: a user can run a single render from the dashboard until MP4 is available; the start button is disabled when a process is active; cancel updates state; errors display actionable messages; and output can be downloaded locally.

### P2.2 Admin features

Admin features may include local user/task inspection, log search, output cleanup, fixture management, and configuration review. Multi-user accounts, authentication, and cloud storage remain out of scope for P2.

Acceptance criteria: admin tasks are performed through local dashboard actions; no remote account model is required; and all admin actions preserve the single-job controller contract.

## 9. P3 Scope — Hosted SaaS expansion

P3 starts only after P2 is stable. P3 expands the project into a hosted application where users can upload PSDs, queue renders, and receive downloadable outputs through a multi-tenant web app.

### P3.1 Hosting and multi-user model

Introduce hosting, user accounts, job queues, multi-tenant storage, and managed rendering workers. The core pipeline contract remains unchanged; only the transport, storage, and execution boundaries change.

Acceptance criteria: hosted users can upload PSDs and receive MP4 outputs; job submission respects sequential or queued execution policies; and tenant data is isolated.

### P3.2 API and extensibility

Public-facing APIs, webhooks, and integrations may be added in P3. These are explicitly out of scope for P0/P1/P2.

Acceptance criteria: API contracts are versioned; external integrations do not bypass controller determinism; and usage limits and billing hooks are separated from core pipeline logic.

## 10. Revised feature matrix

| Feature                                    | Priority | Target status          |
| ------------------------------------------ | :------: | ---------------------- |
| PSD layer analysis                         |    P0    | Mandatory              |
| Layer classification and sequencing        |    P0    | Mandatory              |
| Timeline and duration single-source        |    P0    | Mandatory              |
| Cubic Bezier and easing                    |    P0    | Mandatory              |
| Brush stroke/reveal simulation             |    P0    | Mandatory              |
| Drag animation                             |    P0    | Mandatory              |
| Camera pan/zoom                            |    P0    | Mandatory              |
| Coordinate mapping                         |    P0    | Mandatory              |
| Layer blending and z-order                 |    P0    | Mandatory              |
| Cursor and UI overlay                      |    P0    | Mandatory              |
| H.264 MP4 encoding                         |    P0    | Mandatory              |
| Progress and cancellation                  |    P0    | Mandatory              |
| Sequential one-video controller            |    P0    | Mandatory              |
| Local CLI surface                          |    P0    | Mandatory              |
| MCP adapter                                |    P1    | After P0               |
| Agent skills and docs                      |    P1    | After P0               |
| Local transport API module                 |    P1    | After P0               |
| Local admin web dashboard                  |    P2    | After P1               |
| Admin inspection and cleanup               |    P2    | After P1               |
| Hosted SaaS multi-user app                 |    P3    | After P2               |
| Public REST API/webhooks                   |    P3    | After P2               |
| Accounts, billing, queue orchestration     |    P3    | After P2               |
| Batch processing                           | Removed | Not in P0/P1/P2        |
| Parallel worker/scheduler/distributed lock | Removed | Not in P0/P1/P2        |
| JWT/rate limiting in P0/P1/P2              | Removed | Not required before P3 |
| Cloud deployment in P0/P1/P2               | Removed | Not required before P3 |

**Encoding note:** H.264 MP4 encoding (row above) is implemented *within* the Compositor module as the Technical Rendering capability (ModernGL + `encode_frame` → FFmpeg, `modules/compositor/FRD.md` FR-006). There is no separate `modules/rendering/` module and no standalone `Rendering` pipeline stage.

## 11. Implementation sequence

| Order | Work package                              | Mandatory output                                                          |
| ----: | ----------------------------------------- | ------------------------------------------------------------------------- |
|     1 | Baseline branch and P0 pipeline contracts | Green quality gates; CLI-only P0 surface                                  |
|     2 | P0 integration hardening                  | Official PSD → scripting → animator → compositor (encode) → MP4 tests |
|     3 | P0 acceptance tests                       | Animator, compositor, controller, and CLI tests                           |
|     4 | P1 MCP and agent skills                   | MCP tools/resources, skill docs, agent operability guide                  |
|     5 | P1 local transport API                    | Delegation contract, active-run conflict, progress/cancel/output metadata |
|     6 | P2 local dashboard                        | Start, progress, logs, cancel, output metadata, local download            |
|     7 | P2 admin hardening                        | Admin fixtures, cleanup, local config review                              |
|     8 | P3 SaaS expansion                         | Hosting, accounts, upload queue, managed rendering, public API            |

## 12. Definition of Done

- P0 is complete when one user can run one PSD through the local CLI, the pipeline processes all stages sequentially, output MP4 meets specifications, progress and cancellation work, errors are explainable through logs, a second process is rejected when the first is active, and all test/lint/type/security/build gates pass.
- P1 is complete when an autonomous AI agent can operate the same pipeline through MCP/skills with deterministic outcomes, structured errors, and documented retry guidance.
- P2 is complete when the product owner can operate the local dashboard for control, logs, progress, and output management without remote services.
- P3 is complete when the project is hosted, multi-user upload is supported, job execution is managed, and public integration points are versioned and billed separately from core pipeline logic.

## 13. Open Questions / Risks

- The exact P3 hosting target, queue backend, and tenant isolation model are intentionally deferred.
- Agent skill taxonomy and MCP tool naming should be validated by actual agent usage before P1 is considered complete.
- The performance threshold for CI and golden-frame baseline needs to be defined before P0 is considered release-ready.

## References

[1]: ../../README.md
[2]: ../../ARCHITECTURE.md
[3]: ../../modules/scripting/FRD.md
[4]: ../../modules/animator/FRD.md
[5]: ../../modules/compositor/FRD.md
[6]: ../../modules/system/FRD.md
[7]: ../../modules/api/FRD.md
[8]: ../../TEST.md
