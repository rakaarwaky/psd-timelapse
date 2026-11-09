# PRD — PSD Timelapse

> Product Requirements Document. Describes WHAT this project does and WHY.
> Audience: Stakeholders, PM, Design, Engineering leads.
> Condition: [ROADMAP.md](ROADMAP.md) (workspace) + each feature [BACKLOG.md](BACKLOG.md).
> This file is specification only.

## Project Overview

PSD Timelapse converts layered Photoshop (.psd) documents into cinematic timelapse MP4 videos without manual screen recording, which is fragile and non-deterministic.

## Goals

- Reproducible PSD-to-MP4 rendering: same PSD input yields identical MP4 output.
- One-command local render: CLI command completes end-to-end.
- p95 render under 2 seconds on a 4-core CI runner.

## Non-Goals

- Manual screen recording workflows.
- Multi-user SaaS hosting (future roadmap item, not P0).
- Remote API or web UI surfaces (not required in P0).

## Target Users

| Persona | Need | Current Pain | Desired Outcome |
|---------|------|--------------|-----------------|
| Design studio / user | Showcase PSD design processes | Manual screen recording is fragile and non-deterministic | Reproducible PSD → MP4 showcase video |
| Local CLI operator | Deterministic PSD-to-MP4 rendering | No local pipeline exists | One-command local render, stable output |
| AI-agent tool consumer | Agent-friendly rendering platform | No structured surface for agents | CLI and agent tools with fixed contract |

## Scope

### In Scope

- Read one `.psd` file per process.
- Validate the document and map top-level layer structure into domain objects.
- Classify layers and compute sequential timing.
- Write the scripting manifest consumed by Animator.
- Generate cinematic motion in Animator.
- Produce scene graph frames in Compositor.
- Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.
- Enforce sequential job execution.

### Out of Scope

- Manual screen recording workflows.
- Multi-user SaaS hosting (future roadmap item, not P0).
- Remote API or web UI surfaces (not required in P0).

---

## Project Requirements

### PR-PSD-001: animator — Read one PSD file per process

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to drop a layered .psd file into the CLI | I can get a reproducible MP4 showcase video | P0 |

#### Proposed Solution

The system reads one .psd file per process, validates the document structure, and maps top-level layers into domain objects without modifying the input file.

#### Main User Flow

1. User runs the CLI with a .psd input path.
2. The system validates the document and extracts layer structure.
3. The system writes the scripting manifest consumed by Animator.

### PR-PSD-002: api — Classify layers and compute timing

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Animator | to know each layer's type and timing | I can choreograph sequential assembly pace | P1 |

#### Proposed Solution

Layers are classified (`NONE`, `BRUSH`, `DRAG`) and assigned sequential timing computed from the PSD structure.

#### Main User Flow

1. The system classifies each top-level layer.
2. The system computes sequential timing for each layer.
3. The timing data is passed to Animator for motion generation.

### PR-PSD-003: auth — Generate cinematic motion and scene frames

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to see cinematic motion from layered PSD | I can showcase apparel designs as video | P1 |

#### Proposed Solution

Animator generates cinematic motion from classified layers and Compositor produces scene graph frames.

#### Main User Flow

1. Animator generates cinematic motion from layer timing data.
2. Compositor produces scene graph frames from the motion data.
3. Frames are handed to Renderer for MP4 encoding.

### PR-PSD-004: cli — Encode H.264 MP4 at 1080x1920, 30fps

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Viewer | to watch the final timelapse as MP4 | I can share the showcase on any platform | P2 |

#### Proposed Solution

Renderer encodes H.264 MP4 at 1080x1920, 30fps, CRF 18 from Compositor's scene graph frames.

#### Main User Flow

1. Renderer receives scene graph frames from Compositor.
2. Renderer encodes H.264 MP4 at 1080x1920, 30fps, CRF 18.
3. The MP4 output is written to the configured output directory.

### PR-PSD-005: client — Enforce sequential job execution

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to run jobs sequentially without overlap | I get deterministic, stable output | P2 |

#### Proposed Solution

System enforces sequential job execution so no two renders overlap and output stays deterministic.

#### Main User Flow

1. User submits one or more render jobs.
2. System queues jobs and executes them one at a time.
3. Each job completes before the next begins.

### PR-PSD-006: compositor

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to see compositor frames assembled | I can verify cinematic scene composition | P1 |

#### Proposed Solution

Compositor assembles camera projections, canvas mapping, and frame composition from upstream animator motion data.

#### Main User Flow

1. Compositor receives motion data from Animator.
2. Compositor assembles scene graph frames.
3. Frames are handed to Renderer for MP4 encoding.

### PR-PSD-007: config

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to configure render output settings | I can control resolution, fps, and output path | P1 |

#### Proposed Solution

Config surface provides output settings controls: resolution, fps, CRF, and output directory.

#### Main User Flow

1. User opens config panel.
2. User sets render parameters.
3. Settings are applied to the render pipeline.

### PR-PSD-008: errors

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to see error details in the UI | I can diagnose and resolve render failures | P1 |

#### Proposed Solution

Error panel surface displays structured error signals with dismiss and retry actions.

#### Main User Flow

1. A render job fails and emits an error signal.
2. Error panel displays the error with context.
3. User dismisses or retries the failed job.

### PR-PSD-009: gallery

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to browse completed renders in a gallery | I can showcase and export finished timelapses | P2 |

#### Proposed Solution

Gallery surface lists completed renders with featured highlight, recent grid, and download actions.

#### Main User Flow

1. User opens the gallery page.
2. Featured render and recent grid are displayed.
3. User downloads or plays a completed render.

### PR-PSD-010: homepage

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Visitor | to land on a marketing homepage | I can learn about Timelapse Studio and enter the app | P1 |

#### Proposed Solution

Homepage surface renders hero, features grid, showcase reel, workflow steps, CTA, and footer as a passive marketing page.

#### Main User Flow

1. Visitor lands on the homepage.
2. Marketing sections are rendered with shared design tokens.
3. CTA links route to studio or queue pages.

### PR-PSD-011: input

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to set input and output paths in the UI | I can configure the render pipeline | P1 |

#### Proposed Solution

Input panel surface accepts PSD input path and output directory configuration.

#### Main User Flow

1. User sets the input PSD path.
2. User sets the output directory.
3. Configuration is passed to the dashboard orchestrator.

### PR-PSD-012: jobs

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to manage render jobs | I can track and control concurrent work | P2 |

#### Proposed Solution

Jobs surface manages the queue of render jobs with start, cancel, and completion tracking.

#### Main User Flow

1. User submits a render job.
2. Job is queued and executed sequentially.
3. Completion state is reported.

### PR-PSD-013: output

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to see output download links | I can retrieve finished MP4 renders | P1 |

#### Proposed Solution

Output panel surface displays download links and metadata for completed renders.

#### Main User Flow

1. A render completes.
2. Output panel shows the download URL and file metadata.
3. User downloads the MP4.

### PR-PSD-014: progress

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to see render progress | I know how long a job will take | P1 |

#### Proposed Solution

Progress bar surface renders stage, percentage, and estimated time remaining for active renders.

#### Main User Flow

1. A render job starts.
2. Progress bar updates with stage and percentage.
3. Completion is indicated at 100%.

### PR-PSD-015: queue

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to manage the render queue | I can pause, cancel, and reorder active jobs | P2 |

#### Proposed Solution

Queue surface shows active, queued, and completed jobs with pause and cancel controls.

#### Main User Flow

1. User opens the queue page.
2. Active and completed jobs are displayed.
3. User pauses or cancels a queued job.

### PR-PSD-016: renderer

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have frames encoded to MP4 | I get a final video deliverable | P1 |

#### Proposed Solution

Renderer encodes scene graph frames into H.264 MP4 at 1080x1920, 30fps, CRF 18.

#### Main User Flow

1. Renderer receives frames from Compositor.
2. Frames are encoded to H.264 MP4.
3. The MP4 is written to the output directory.

### PR-PSD-017: run

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to control run start and stop | I can manage the render pipeline interactively | P1 |

#### Proposed Solution

Run controls surface provides start, cancel, and retry actions for the render pipeline.

#### Main User Flow

1. User clicks start.
2. The render pipeline begins.
3. User can cancel or retry at any point.

### PR-PSD-018: scripting

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have the PSD scripting manifest generated | Animator can read the manifest and produce motion | P0 |

#### Proposed Solution

Scripting module reads the PSD file, classifies layers, computes sequential timing, and writes the scripting manifest.

#### Main User Flow

1. Scripting reads the PSD input.
2. Layers are classified and timing is computed.
3. The scripting manifest is written for Animator.

### PR-PSD-019: shared

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | to have shared domain types available | All modules can reference common VOs and constants | P0 |

#### Proposed Solution

Shared module provides taxonomy value objects, state constants, and common error types consumed by all pipeline stages.

#### Main User Flow

1. Shared types are defined.
2. Modules import shared types.
3. No module duplicates shared definitions.

### PR-PSD-020: shared

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | to have shared domain types available | All modules can reference common VOs and constants | P0 |

#### Proposed Solution

Shared module provides taxonomy value objects, state constants, and common error types consumed by all pipeline stages.

#### Main User Flow

1. Shared types are defined.
2. Modules import shared types.
3. No module duplicates shared definitions.

### PR-PSD-021: shell

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have a consistent shell layout | The dashboard feels unified across pages | P1 |

#### Proposed Solution

Shell layout surface provides the app chrome: header, status bar, and content routing for all dashboard pages.

#### Main User Flow

1. App boots and mounts the shell layout.
2. Status bar and header render.
3. Content area routes to the active page.

### PR-PSD-022: studio

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to see the studio landing surface | I can enter the Timelapse Studio experience | P1 |

#### Proposed Solution

Studio landing surface is a passive React surface that sells Timelapse Studio with hero, features, showcase, and CTA sections.

#### Main User Flow

1. User navigates to #studio.
2. Studio landing page renders.
3. CTA routes to the dashboard.

### PR-PSD-023: system

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have system configuration and logging | The pipeline runs with proper evidence and diagnostics | P0 |

#### Proposed Solution

System module provides configuration, evidence, logging, progress, pipeline, and workspace capabilities for the render pipeline.

#### Main User Flow

1. System configuration is loaded.
2. Pipeline progress is tracked.
3. Evidence and logs are written.

### PR-PSD-024: tenant

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | to have tenant-scoped workspace data | Multi-tenant features can be built on a stable seam | P2 |

#### Proposed Solution

Tenant workspace protocol and aggregate define the tenant-scoped data seam for the web dashboard.

#### Main User Flow

1. Tenant workspace is loaded.
2. Tenant-scoped data is surfaced to the dashboard.
3. Tenant context is maintained across sessions.

### PR-PSD-025: upload

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to upload a PSD file | I can start a new render | P0 |

#### Proposed Solution

Upload surface accepts a PSD file via drag-and-drop or file picker and passes the input path to the render pipeline.

#### Main User Flow

1. User drops or selects a PSD file.
2. File path is passed to the input panel.
3. The render pipeline can begin.

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](ARCHITECTURE.md) |
