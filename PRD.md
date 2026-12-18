# PRD — PSD Timelapse

## Project Overview

PSD Timelapse converts layered Photoshop (.psd) documents into cinematic timelapse MP4 videos without manual screen recording, which is fragile and non-deterministic. It replaces manual capture by driving the layer tree through a deterministic rendering pipeline. Compositing and rendering are delegated to [EffectCraft](https://github.com/storytold/effectcraft): the Compositor crate builds an EffectCraft `.ecproj` via `effectcraft-cli` and renders it with `effectcraft-cli render`.

## Goals

- Reproducible PSD-to-MP4 rendering: same PSD input yields identical MP4 output.
- One-command local render: CLI command completes end-to-end.
- p95 render under 2 seconds on a 4-core CI runner.

## Non-Goals

- Manual screen recording workflows.
- Multi-user SaaS hosting (future roadmap item, not P0).
- Remote API or web UI surfaces (not required in P0).

## Target Users


| Persona                | Need                               | Current Pain                                             | Desired Outcome                         |
| ---------------------- | ---------------------------------- | -------------------------------------------------------- | --------------------------------------- |
| Design studio / user   | Showcase PSD design processes      | Manual screen recording is fragile and non-deterministic | Reproducible PSD → MP4 showcase video   |
| Local CLI operator     | Deterministic PSD-to-MP4 rendering | No local pipeline exists                                 | One-command local render, stable output |
| AI-agent tool consumer | Agent-friendly rendering platform  | No structured surface for agents                         | CLI and agent tools with fixed contract |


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

### PR-PSD-001: animator

#### User Stories


| As a       | I want                                                           | So that                                                | Priority |
| ---------- | ---------------------------------------------------------------- | ------------------------------------------------------ | -------- |
| Compositor | to receive deterministic layer motion paths and reveal timelines | I can assemble cinematic frames from the PSD structure | P0       |


#### Proposed Solution

Animator reads the scripting manifest, generates drag and brush motion paths with deterministic reveal timelines, and emits motion data for Compositor.

#### Main User Flow

1. Animator receives the scripting manifest.
2. Animator computes drag and brush motion paths for each layer.
3. Motion data is passed to Compositor for scene assembly.

### PR-PSD-004: cli

#### User Stories


| As a     | I want                                                                                                               | So that                                                                         | Priority |
| -------- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | -------- |
| Operator | to run `render`, `job`, `debug`, `scripting`, `animator`, `account`, `init`, and `studio` commands from the terminal | I can render timelapses, inspect PSDs, and manage local accounts in one command | P1       |


#### Proposed Solution

CLI provides a passive command-line and interactive studio surface over System, Scripting, Animator, Compositor, Renderer, and local account management (`account create|list|delete`).

#### Main User Flow

1. Operator invokes `psd-timelapse` with a command and optional flags.
2. CLI validates arguments, delegates to the target aggregate or account utility, and prints human or JSON output.
3. CLI exits with a deterministic status code.

### PR-PSD-006: compositor

#### User Stories


| As a     | I want                                                                | So that                                      | Priority |
| -------- | --------------------------------------------------------------------- | -------------------------------------------- | -------- |
| Renderer | to receive composed scene graph frames with cursor and brush overlays | the final MP4 shows a clean studio timelapse | P1       |


#### Proposed Solution

Compositor assembles camera projections, canvas mapping, cursor tracking, and frame composition from upstream Animator motion data.

#### Main User Flow

1. Compositor receives motion data from Animator.
2. Compositor assembles scene graph frames.
3. Frames are handed to Renderer for MP4 encoding.

### PR-PSD-014: scripting

#### User Stories


| As a     | I want                                       | So that                                           | Priority |
| -------- | -------------------------------------------- | ------------------------------------------------- | -------- |
| Operator | to have the PSD scripting manifest generated | Animator can read the manifest and produce motion | P1       |


#### Proposed Solution

Scripting module reads the PSD file, classifies layers (`NONE`, `BRUSH`, `DRAG`), computes sequential timing, and writes the scripting manifest.

#### Main User Flow

1. Scripting reads the PSD input.
2. Layers are classified and timing is computed.
3. The scripting manifest is written for Animator.

## Reference


| Artifact     | Purpose                                           | Link                               |
| ------------ | ------------------------------------------------- | ---------------------------------- |
| ROADMAP      | Timeline, phasing, and dependencies               | [ROADMAP.md](ROADMAP.md)           |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](ARCHITECTURE.md) |
