# PRD — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

```text
PSD → Scripting → Animator → Compositor → Renderer → MP4
```

One `.psd` file in, one `.mp4` file out, per process. Sequential jobs: only one PSD render job is active at a time.

## Goals

- Deterministic, repeatable PSD-to-MP4 rendering operated from a local CLI surface first, then AI-agent tools, then web UI, then hosted SaaS without changing the core rendering contract.
- Preserve the author's intent: bottom-to-top PSD layer order, layer classification, and sequential timing carry through to the final frames.
- Operator-visible determinism: same PSD input yields the same MP4 output, frame order and completion order included.

## Non-Goals

- Manual screen recording workflows are not supported.
- Multi-user SaaS hosting is a future roadmap item, not part of P0.
- Remote API or web UI surfaces are not required in P0.

## Target Users

| Persona                | Need                               | Current Pain                       | Desired Outcome                         |
| ---------------------- | ---------------------------------- | ---------------------------------- | --------------------------------------- |
| Design studio / user   | Showcase PSD design processes      | Manual screen recording is fragile | Reproducible PSD → MP4 showcase video   |
| Local CLI operator     | Deterministic PSD-to-MP4 rendering | No local pipeline exists           | One-command local render, stable output |
| AI-agent tool consumer | Agent-friendly rendering platform  | No structured surface for agents   | CLI and agent tools with fixed contract |

## Scope

### In Scope

- Read one `.psd` file per process.
- Validate the document and map the top-level layer structure into domain objects.
- Classify layers (`NONE`, `BRUSH`, `DRAG`) and compute sequential timing for animated layers.
- Write the scripting manifest consumed by Animator.
- Generate cinematic motion in Animator.
- Produce scene graph frames in Compositor.
- Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.
- Enforce sequential job execution: only one render active at a time.
- Reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

### Out of Scope

- Manual screen recording workflows.
- Multi-user SaaS hosting (future roadmap item, not P0).
- Remote API or web UI surfaces (not required in P0).

---

## Project Requirements

### PR-PSD-001 : scripting

<!-- Tier P0: entry -001 is always P0. -->

#### User Stories

| As a               | I want                                                   | So that                                                                                          | Priority |
| ------------------ | -------------------------------------------------------- | ------------------------------------------------------------------------------------------------ | -------- |
| Local CLI operator | to load one `.psd` per process and validate its document | I can map the top-level layer structure into domain objects while preserving bottom-to-top order | P0       |

#### Proposed Solution

Read one `.psd` file per process, validate the document, and map the top-level layer structure into domain objects. Preserve PSD bottom-to-top layer order.

#### Main User Flow

1. Supply one `.psd` file per process.
2. Validate the document.
3. Map the top-level layer structure into domain objects.

### PR-PSD-002 : animator

<!-- Tier P0. -->

#### User Stories

| As a               | I want                                                                     | So that                                           | Priority |
| ------------------ | -------------------------------------------------------------------------- | ------------------------------------------------- | -------- |
| Local CLI operator | to classify layers `NONE` / `BRUSH` / `DRAG` and compute sequential timing | I get the scripting manifest consumed by Animator | P0       |

#### Proposed Solution

Classify layers and compute sequential timing for animated layers; write the scripting manifest consumed by Animator.

#### Main User Flow

1. Classify layers (`NONE`, `BRUSH`, `DRAG`).
2. Compute sequential timing for animated layers.
3. Write the scripting manifest.

### PR-PSD-003 : compositor

<!-- Tier P0. -->

#### User Stories

| As a                 | I want                                                            | So that                                       | Priority |
| -------------------- | ----------------------------------------------------------------- | --------------------------------------------- | -------- |
| Design studio / user | cinematic motion in Animator and scene graph frames in Compositor | I get a reproducible PSD → MP4 showcase video | P0       |

#### Proposed Solution

Generate cinematic motion in Animator; produce scene graph frames in Compositor.

#### Main User Flow

1. Generate cinematic motion in Animator.
2. Produce scene graph frames in Compositor.

### PR-PSD-004 : renderer

<!-- Tier P0. -->

#### User Stories

| As a                 | I want                                | So that                         | Priority |
| -------------------- | ------------------------------------- | ------------------------------- | -------- |
| Design studio / user | H.264 MP4 at 1080x1920, 30fps, CRF 18 | I get the final render artifact | P0       |

#### Proposed Solution

Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.

#### Main User Flow

1. Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.

### PR-PSD-005 : system

<!-- Tier P0. -->

#### User Stories

| As a               | I want                      | So that                                                                                             | Priority |
| ------------------ | --------------------------- | --------------------------------------------------------------------------------------------------- | -------- |
| Local CLI operator | one active render at a time | new inputs are rejected when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED` | P0       |

#### Proposed Solution

Enforce sequential job execution: only one render active at a time; reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

#### Main User Flow

1. Enforce sequential job execution: one active render.
2. Reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

### PR-PSD-006 : cli

<!-- Tier P0: CLI is the P0 entry surface per PRD Goals. -->

#### User Stories

| As a               | I want                                                    | So that                                                           | Priority |
| ------------------ | --------------------------------------------------------- | ----------------------------------------------------------------- | -------- |
| Local CLI operator | one-command local PSD-to-MP4 rendering with stable output | I can run and inspect a render from the terminal without a web UI | P0       |

#### Proposed Solution

A thin local CLI surface over the Scripting, System, Animator, Compositor, and Renderer aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

#### Main User Flow

1. Parse and validate command-line arguments; unknown subcommand or missing required argument exits non-zero.
2. Dispatch to the matching agent method: inspect PSD, generate manifest, or start a render.
3. Sequential jobs enforced by the System controller: only one render active at a time.

### PR-PSD-007 : api

<!-- Tier P0: agent-facing structured surface per PRD Goals. -->

#### User Stories

| As a                   | I want                                                     | So that                                                | Priority |
| ---------------------- | ---------------------------------------------------------- | ------------------------------------------------------ | -------- |
| AI-agent tool consumer | an agent-friendly rendering platform with a fixed contract | I can submit renders and read state/progress over HTTP | P0       |

#### Proposed Solution

A delegate-only Web API transport layer. It owns no PSD parsing, manifest planning, animation, compositing, rendering, or encoding business logic. In the local profile it delegates to the sequential System controller; in the hosted profile it delegates to the hosted job intake/queue/managed rendering service, preserving the same core pipeline contract.

#### Main User Flow

1. POST a render request with an input `.psd` and an output `.mp4` path; the API validates the path and delegates start to the System controller.
2. GET state and progress routes return the current job status.
3. The API never duplicates controller state or bypasses validation rules.

### PR-PSD-008 : jobs

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                   | So that                                                           | Priority |
| --------------- | ------------------------ | ----------------------------------------------------------------- | -------- |
| Web UI operator | job lifecycle management | I can start, inspect, and cancel render jobs from the Web surface | P1       |

#### Proposed Solution

A Web UI feature unit that owns render job lifecycle (start, state, cancel) for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Start a render job.
2. Read job state and progress.
3. Cancel the job when requested.

### PR-PSD-009 : run

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                   | So that                                                             | Priority |
| --------------- | ------------------------ | ------------------------------------------------------------------- | -------- |
| Web UI operator | a one-action run control | I can start a full render from the Web surface without manual steps | P1       |

#### Proposed Solution

A Web UI feature unit that owns the one-action run control for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Trigger the run action.
2. Delegate the render to the execution backend.
3. Track the job to completion.

### PR-PSD-010 : input

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                     | So that                                                   | Priority |
| --------------- | -------------------------- | --------------------------------------------------------- | -------- |
| Web UI operator | validated PSD input intake | I can submit only well-formed input files to a render job | P1       |

#### Proposed Solution

A Web UI feature unit that owns PSD input intake and validation for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Intake a `.psd` input.
2. Validate it against the pipeline contract.
3. Pass the validated input to the execution backend.

### PR-PSD-011 : output

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                        | So that                                                  | Priority |
| --------------- | ----------------------------- | -------------------------------------------------------- | -------- |
| Web UI operator | retrieval of the rendered MP4 | I can get the final render artifact from the Web surface | P1       |

#### Proposed Solution

A Web UI feature unit that owns MP4 output retrieval for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Request the rendered MP4 for a completed job.
2. Validate the output path.
3. Retrieve and surface the artifact.

### PR-PSD-012 : config

<!-- Web UI feature unit. -->

#### User Stories

| As a     | I want                                  | So that                                                             | Priority |
| -------- | --------------------------------------- | ------------------------------------------------------------------- | -------- |
| Operator | typed, validated pipeline configuration | I get predictable, safe render settings applied before a job starts | P1       |

#### Proposed Solution

A Web UI feature unit that owns typed configuration for the pipeline surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Load and validate pipeline configuration.
2. Apply settings to the render request.
3. Delegate to the execution backend with the validated config.

### PR-PSD-013 : errors

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                                    | So that                                                      | Priority |
| --------------- | ----------------------------------------- | ------------------------------------------------------------ | -------- |
| Web UI operator | structured, display-ready error envelopes | I get clear, consistent failure context across every surface | P1       |

#### Proposed Solution

A Web UI feature unit that owns error modeling and display-ready envelopes for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Catch a pipeline failure.
2. Map it to a structured error envelope.
3. Surface it consistently in the UI.

### PR-PSD-014 : progress

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                        | So that                                                       | Priority |
| --------------- | ----------------------------- | ------------------------------------------------------------- | -------- |
| Web UI operator | live render progress feedback | I can watch a job advance frame by frame from the Web surface | P1       |

#### Proposed Solution

A Web UI feature unit that owns live progress streaming for the Web surface. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Subscribe to job progress events.
2. Render live progress in the UI.
3. Stop the stream when the job completes.

### PR-PSD-015 : client

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want                                         | So that                                                           | Priority |
| --------------- | ---------------------------------------------- | ----------------------------------------------------------------- | -------- |
| Web UI operator | a typed client to drive the pipeline over HTTP | I get a stable contract surface to submit and inspect render jobs | P1       |

#### Proposed Solution

A Web UI feature unit that provides the typed client surface for driving the pipeline over the Web API. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Open a typed client against the Web API.
2. Submit render requests and read job state.
3. Delegate all pipeline behavior to the execution backend.

### PR-PSD-016 : shell

<!-- Web UI feature unit. -->

#### User Stories

| As a            | I want           | So that                                                                 | Priority |
| --------------- | ---------------- | ----------------------------------------------------------------------- | -------- |
| Web UI operator | the Web UI shell | I get the app frame, navigation, and surface composition for the Web UI | P1       |

#### Proposed Solution

A Web UI feature unit that owns the shell: app frame, navigation, and surface composition for the Web UI. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Mount the app frame and navigation.
2. Compose the pipeline surfaces.
3. Delegate pipeline behavior to the execution backend.

### PR-PSD-017 : auth

<!-- Web UI feature unit. -->

#### User Stories

| As a        | I want                                    | So that                                                                                        | Priority |
| ----------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------- | -------- |
| Hosted user | tenant-scoped auth and session management | I can operate a render job in a multi-tenant hosted profile without leaking cross-tenant state | P3       |

#### Proposed Solution

A Web UI feature unit that owns authentication and tenancy for the hosted profile. It must not duplicate controller state or bypass validation rules; it delegates to the System controller for pipeline behavior.

#### Main User Flow

1. Authenticate and resolve a tenant scope.
2. Resolve the tenant's render job surface.
3. Delegate render operations to the System controller.

### PR-PSD-018 : tenant

<!-- Web UI feature unit. -->

#### User Stories

| As a        | I want                    | So that                                                  | Priority |
| ----------- | ------------------------- | -------------------------------------------------------- | -------- |
| Hosted user | a tenant-scoped workspace | I can operate my render jobs isolated from other tenants | P3       |

#### Proposed Solution

A Web UI feature unit that owns the tenant-scoped workspace for the hosted profile. It must not duplicate controller state or bypass validation rules; it delegates to the authorized execution backend.

#### Main User Flow

1. Resolve the active tenant.
2. Scope all job surfaces to that tenant.
3. Delegate pipeline behavior to the execution backend.

## Reference

| Artifact        | Purpose                                   | Link                                                               |
| --------------- | ----------------------------------------- | ------------------------------------------------------------------ |
| ROADMAP.md      | How the priority progresses               | [root_psd_timelapse_container.md](root_psd_timelapse_container.md) |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md)                                 |
