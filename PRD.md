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

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](PRD.md) |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](ARCHITECTURE.md) |
