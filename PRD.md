# PRD — PSD Timelapse

## Project Overview

```mermaid
graph LR
    A[PSD file] --> B[Scripting manifest]
    B --> C[Animator manifest]
    C --> D[EffectCraft scene]
    D --> E[MP4 output]
```

PSD Timelapse converts a layered Photoshop document into a deterministic cinematic timelapse MP4, end to end in Rust. The Rust workspace replaces the previous Python + TypeScript stack: a sequential pipeline of planning, motion, scene assembly, and rendering jobs runs without a browser UI or a managed HTTP server. It serves the local operator who wants one command from PSD to MP4, and the AI agent that needs a stable, scriptable pipeline. Without it, the pipeline cannot run the render on the machine, the operator cannot inspect or manage individual pipeline stages, and the project cannot retire the Python implementation.

## Goals

- Same PSD input produces a byte-identical MP4 output, run to run, on CPU and GPU raster backends.
- One CLI command renders a PSD to MP4 without manual screen capture.
- The whole hot path, from PSD parse to encode, runs in Rust with no Python on the render path.
- p95 per-frame render time under 2 seconds on a 4-core CI runner.

## Non-Goals

- Manual screen recording workflows.
- Multi-user SaaS hosting or remote multi-tenant API.
- A browser-based studio, queue, or gallery surface.
- An in-repo HTTP API and CLI binary in this workspace.

## Target Users

| Persona | Need | Current Pain | Desired Outcome |
|---------|------|--------------|-----------------|
| Local operator | Convert a PSD to a deterministic timelapse MP4 | No local, repeatable pipeline exists | One command, stable byte-identical output |
| Pipeline maintainer | Inspect and extend individual pipeline stages | Stages are opaque and hard to test in isolation | Each stage is a typed, testable Rust crate |
| AI agent tool consumer | Drive the render pipeline programmatically | No structured, stable contract for agents | A typed crate contract, one call per pipeline stage |

## Scope

### In Scope

- Parse one `.psd` document per pipeline run and map its top-level layer structure into domain objects.
- Classify layers into animation types and compute a sequential reveal timeline.
- Compute deterministic drag, brush, and camera motion paths per layer.
- Assemble a per-layer EffectCraft scene and drive the render into an MP4 deliverable.
- Queue, inspect, and cancel sequential render jobs against the pipeline.
- Prepare an isolated workspace: managed data directory, private base dirs, PSD symlinks, and `.psd` gitignore rules.

### Out of Scope

- Browser-based studio, queue, gallery, or marketing surfaces.
- Multi-user SaaS hosting or a remotely exposed API.
- Manual screen recording workflows.
- The Python modules and TypeScript packages that preceded this workspace.

---

## Project Requirements

### PR-PSD-001: shared

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Pipeline crate | to import a single source of truth for pipeline types, errors, constants, and utility helpers | every stage shares one domain language and one error envelope | P0 |

#### Proposed Solution

The shared crate is the L0 kernel of the Rust workspace. It owns the cross-crate value objects (layer bounds, opacity, frame rate, blend mode), the domain error types, pipeline state, and the stateless utility helpers for authentication, accounts, filesystem layout, and output policy. Feature crates depend on shared; shared depends on nothing else in the workspace.

#### Main User Flow

1. A pipeline crate declares a dependency on the shared crate.
2. The crate imports the domain value objects and error types it needs from shared.
3. A run of the pipeline emits progress and error values defined once in shared.

### PR-PSD-002: scripting

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Animator | to receive a deterministic scripting manifest from a PSD input | I can plan layer motion without re-parsing the document | P0 |
| Operator | to classify layers and compute their sequential reveal timing | the timelapse follows a fixed, reviewable order | P1 |

#### Proposed Solution

The scripting crate reads one PSD document, validates the file and its layer tree, classifies each top-level layer into an animation type, and computes a sequential timeline. It writes a scripting manifest that names every layer, its bounds, its visibility range, and its animation parameters, which is the single input to the animator stage.

#### Main User Flow

1. The scripting stage receives one `.psd` path.
2. The crate parses the document, validates its layer tree, and classifies each layer.
3. The crate computes the sequential timeline and writes the scripting manifest.

### PR-PSD-003: animator

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Compositor | to receive deterministic layer motion paths, camera keyframes, and a canvas mapping | I can assemble cinematic frames without re-deriving motion | P0 |

#### Proposed Solution

The animator crate reads the scripting manifest and produces the full motion plan: drag paths, brush keyframes, camera keyframes, and a canvas mapping for the output frame. Its output is the animator manifest, the complete handoff contract for the compositor stage.

#### Main User Flow

1. The animator stage reads the scripting manifest.
2. The crate computes drag, brush, and camera tracks for every animated layer.
3. The crate writes the animator manifest for the compositor.

### PR-PSD-004: compositor

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Renderer | to receive a prepared EffectCraft scene with per-layer timing, keyframes, and camera state | I can rasterize and encode frames from a single, stable input | P1 |

#### Proposed Solution

The compositor crate drives the EffectCraft pipeline. It reserves a run, builds the scripting and animator manifests, creates the project file, imports the PSD layers, and applies per-layer timing and keyframes. Its frame descriptors are consumed by the render step.

#### Main User Flow

1. The compositor stage receives the animator manifest.
2. The crate creates the EffectCraft project and imports the PSD layers with their timing.
3. The crate emits a prepared scene descriptor for the render step.

### PR-PSD-005: job

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to queue, inspect, and cancel sequential render jobs | I can run multiple PSDs without babysitting each one | P0 |
| Operator | to read live progress for an active job | I can watch a render and decide whether to cancel it | P1 |

#### Proposed Solution

The job crate owns the sequential render queue. It runs a PSD through the full pipeline, lists queued and completed jobs, reports live stage and progress for a running job, and cancels a job on request.

#### Main User Flow

1. The operator submits one `.psd` path to the job queue.
2. The job stage runs the pipeline sequentially for that input.
3. The operator reads the live status or cancels the job by its identifier.

### PR-PSD-006: workspace

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have an isolated data directory, private base dirs, and a PSD workspace layout | my renders and pipeline artifacts do not leak into the project checkout | P0 |
| Pipeline | to link the XDG data directory into the workspace root | the pipeline finds its artifacts through one stable path | P1 |

#### Proposed Solution

The workspace crate prepares the runtime layout for a render run. It creates the managed base and runtime directories with private permissions, symlinks the XDG data directory into the workspace, and writes `.psd` rules into the project `.gitignore` so pipeline artifacts stay out of version control.

#### Main User Flow

1. The workspace stage creates or reuses the managed data and runtime directories.
2. The stage symlinks the XDG data directory into the workspace root.
3. The stage appends `.psd` patterns to the project `.gitignore`.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, layer rules, and tech stack | [ARCHITECTURE.md](ARCHITECTURE.md) |