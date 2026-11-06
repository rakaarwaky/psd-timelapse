# PRD — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

```text
PSD → Scripting → Animator → Compositor → Renderer → MP4
```

One `.psd` file in, one `.mp4` file out, per process. Sequential jobs: only one PSD render job is active at a time.

**Documentation authority:** PRD = product scope and source of truth. FRD = module behavior contract. README = developer operation. Where any two docs disagree, PRD wins unless the PRD is updated first.

## Goals

- Deterministic, repeatable PSD-to-MP4 rendering operated from a local CLI surface first, then AI-agent tools, then web UI, then hosted SaaS without changing the core rendering contract.
- Preserve the author's intent: bottom-to-top PSD layer order, layer classification, and sequential timing carry through to the final frames.
- Operator-visible determinism: same PSD input yields the same MP4 output, frame order and completion order included.

## Non-Goals

- Manual screen recording workflows are not supported.
- Multi-user SaaS hosting is a future roadmap item, not part of P0.
- Remote API or web UI surfaces are not required in P0.

## Target Users

| Persona                     | Need                                        | Current Pain                          | Desired Outcome                       |
|-----------------------------|---------------------------------------------|---------------------------------------|----------------------------------------|
| Design studio / user        | Showcase PSD design processes               | Manual screen recording is fragile    | Reproducible PSD → MP4 showcase video  |
| Local CLI operator          | Deterministic PSD-to-MP4 rendering          | No local pipeline exists              | One-command local render, stable output |
| AI-agent tool consumer      | Agent-friendly rendering platform           | No structured surface for agents      | CLI and agent tools with fixed contract |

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

### PR-PSD-001: Read and validate the PSD document
<!-- Tier P0: entry -001 is always P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Local CLI operator | to load one `.psd` per process and validate its document | I can map the top-level layer structure into domain objects while preserving bottom-to-top order | P0 |

#### Proposed Solution

Read one `.psd` file per process, validate the document, and map the top-level layer structure into domain objects. Preserve PSD bottom-to-top layer order.

#### Main User Flow

1. Supply one `.psd` file per process.
2. Validate the document.
3. Map the top-level layer structure into domain objects.

### PR-PSD-002: Classify layers and compute sequential timing
<!-- Tier P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Local CLI operator | to classify layers `NONE` / `BRUSH` / `DRAG` and compute sequential timing | I get the scripting manifest consumed by Animator | P0 |

#### Proposed Solution

Classify layers and compute sequential timing for animated layers; write the scripting manifest consumed by Animator.

#### Main User Flow

1. Classify layers (`NONE`, `BRUSH`, `DRAG`).
2. Compute sequential timing for animated layers.
3. Write the scripting manifest.

### PR-PSD-003: Generate cinematic motion and scene graph frames
<!-- Tier P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Design studio / user | cinematic motion in Animator and scene graph frames in Compositor | I get a reproducible PSD → MP4 showcase video | P0 |

#### Proposed Solution

Generate cinematic motion in Animator; produce scene graph frames in Compositor.

#### Main User Flow

1. Generate cinematic motion in Animator.
2. Produce scene graph frames in Compositor.

### PR-PSD-004: Encode H.264 MP4 output
<!-- Tier P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Design studio / user | H.264 MP4 at 1080x1920, 30fps, CRF 18 | I get the final render artifact | P0 |

#### Proposed Solution

Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.

#### Main User Flow

1. Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.

### PR-PSD-005: Enforce sequential job execution
<!-- Tier P0. -->

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Local CLI operator | one active render at a time | new inputs are rejected when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED` | P0 |

#### Proposed Solution

Enforce sequential job execution: only one render active at a time; reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

#### Main User Flow

1. Enforce sequential job execution: one active render.
2. Reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

## Reference

| Artifact        | Purpose                                        | Link                            |
|-----------------|------------------------------------------------|---------------------------------|
| ROADMAP.md      | How the priority progresses                    | [ROADMAP.md](ROADMAP.md)        |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies      | [ARCHITECTURE.md](ARCHITECTURE.md) |
