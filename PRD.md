# PRD — PSD Timelapse

## Project Overview

PSD Timelapse converts layered Photoshop (.psd) documents into cinematic timelapse MP4 videos without manual screen recording, which is fragile and non-deterministic. It replaces manual capture by driving the layer tree through a deterministic rendering pipeline. Compositing and rendering are delegated to EffectCraft: the Compositor crate builds an EffectCraft `.ecproj` project and renders it with the EffectCraft CLI.

The project matters because a local operator currently has no one-command way to turn a layered design document into a stable showcase video, and manual screen recording produces frames that are fragile and not reproducible. Without it, a design studio must record, edit, and re-run every reveal by hand, and the same document yields a different result each time.

## Goals

- Reproducible PSD-to-MP4 rendering: same PSD input yields identical MP4 output.
- One-command local render: a single CLI command completes the PSD-to-video pipeline end to end.
- p95 render under 2 seconds on a 4-core CI runner.

## Non-Goals

- Manual screen recording workflows.
- Multi-user SaaS hosting (a future roadmap item, not in this release).
- Remote API or web UI surfaces (not required for this release).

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
- Produce a prepared EffectCraft project (.ecproj) in Compositor.
- Use the EffectCraft render queue to produce H.264 MP4 at 1080x1920, 30fps, CRF 18.
- Enforce sequential job execution.
- An interactive terminal screen (`psd-timelapse tui`) over the same job, pipeline, and workspace aggregates.

### Out of Scope

- Manual screen recording workflows.
- Multi-user SaaS hosting (a future roadmap item, not in this release).
- Remote API or web UI surfaces (not required for this release).

---

## Project Requirements

### PR-PSD-001: animator
<!-- Tier P0 -->

#### User Stories

| As a       | I want                                                            | So that                                                | Priority |
| ---------- | ----------------------------------------------------------------- | ------------------------------------------------------- | -------- |
| Compositor | to receive deterministic layer motion paths and reveal timelines  | I can prepare an EffectCraft project for rendering | P0       |

#### Proposed Solution

Animator reads the scripting manifest, generates deterministic drag and brush motion paths and reveal timelines per layer, and emits the motion data and camera tracks that the Compositor consumes.

#### Main User Flow

1. Animator receives the scripting manifest.
2. Animator computes drag and brush motion paths for each layer and derives camera tracks.
3. The motion data is passed to Compositor for project preparation.

### PR-PSD-002: job
<!-- Tier P0 -->

#### User Stories

| As a     | I want                                                    | So that                                              | Priority |
| -------- | --------------------------------------------------------- | ----------------------------------------------------- | -------- |
| Operator | to submit, inspect, and cancel renders through a single job queue | I can drive and monitor local renders with a stable contract | P0   |

#### Proposed Solution

Job provides one ordered queue that submits renders, tracks each job's status and progress, and cancels jobs that have not finished, with sequential execution enforced.

#### Main User Flow

1. Operator submits a render job.
2. Job runs the render sequentially and records its status and progress.
3. Operator lists jobs, checks a job's status, and cancels a running job.

### PR-PSD-003: workspace
<!-- Tier P0 -->

#### User Stories

| As a     | I want                                                         | So that                                                | Priority |
| -------- | -------------------------------------------------------------- | ------------------------------------------------------- | -------- |
| Operator | a clean workspace that ignores PSD inputs and links shared data | I get deterministic output paths and a clean version-control state | P0 |

#### Proposed Solution

Workspace prepares the runtime environment before processing: it keeps PSD inputs out of version control, links shared data into the workspace, and resolves the default workspace root.

#### Main User Flow

1. Operator prepares the workspace for a render.
2. Workspace writes the ignore rules, links shared data, and resolves the root.
3. The pipeline runs against the prepared workspace.

### PR-PSD-004: cli
<!-- Tier P1 -->

#### User Stories

| As a     | I want                                                                                                                     | So that                                                                         | Priority |
| -------- | ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | -------- |
| Operator | to run `job`, `debug`, `init`, and `help` commands from the terminal | I can manage jobs, prepare a workspace, and inspect pipeline stages | P1       |

#### Proposed Solution

CLI provides a command-line surface for job management, workspace initialization, and pipeline stage debugging. The standalone `render`, `scripting`, `animator`, `account`, and `studio` commands and JSON output were removed from scope; scripting and animator remain available under `debug`.

#### Main User Flow

1. Operator invokes `psd-timelapse` with a command and optional flags.
2. CLI validates arguments, delegates to the target operation, and prints human-readable output.
3. CLI exits with a deterministic status code.

### PR-PSD-005: compositor
<!-- Tier P1 -->

#### User Stories

| As a     | I want                                                        | So that                                      | Priority |
| -------- | ------------------------------------------------------------- | --------------------------------------------- | -------- |
| Renderer | to have a prepared EffectCraft project (.ecproj) from the PSD | the final MP4 shows a clean studio timelapse | P1       |

#### Proposed Solution

Compositor drives `effectcraft-cli` to create and edit an EffectCraft `.ecproj` from the upstream Animator motion data and camera tracks, then hands the saved project to the render step.

#### Main User Flow

1. Compositor receives motion data from Animator.
2. Compositor prepares the EffectCraft project and persists the `.ecproj`.
3. The render step (`job render`) invokes `effectcraft-cli render` on the `.ecproj` and encodes the final MP4.

### PR-PSD-006: scripting
<!-- Tier P1 -->

#### User Stories

| As a     | I want                                       | So that                                           | Priority |
| -------- | -------------------------------------------- | ------------------------------------------------- | -------- |
| Operator | to have the PSD scripting manifest generated | Animator can read the manifest and produce motion | P1       |

#### Proposed Solution

Scripting reads the PSD file, classifies layers (`NONE`, `BRUSH`, `DRAG`), computes sequential timing, and writes the scripting manifest.

#### Main User Flow

1. Scripting reads the PSD input.
2. Layers are classified and timing is computed.
3. The scripting manifest is written for Animator.

### PR-PSD-007: tui
<!-- Tier P2 -->

#### User Stories

| As a     | I want                                                                                     | So that                                                                    | Priority |
| -------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- | -------- |
| Operator | to queue, render, cancel, and watch jobs on one screen that refreshes itself                | I stop copying job ids between commands and stop re-running `job status`    | P2       |
| Operator | to run the three debug stages from the same screen and see which stage failed              | I can tell where a run broke without reading a log                          | P2       |
| Operator | to run workspace `init` and see its two invariants                                          | I know the workspace is ready before I queue a render                      | P2       |

#### Proposed Solution

A ratatui/crossterm terminal surface (`crates/tui`, `psd-tui`) with four tabs — Jobs, Pipeline, Workspace, Help — over the existing job, scripting, animator, compositor, and workspace aggregates. It adds no new domain behaviour: every action maps to an existing CLI verb, destructive actions go through confirm dialogs, and long calls run on a worker thread so the screen stays responsive. `NO_COLOR` is honoured and every state carries a glyph and a word.

#### Main User Flow

1. Operator runs `psd-timelapse tui` in an interactive terminal.
2. The Jobs tab lists the queue; the operator queues a PSD with `n`, renders with `r`, and cancels with `c`.
3. The Pipeline tab runs the three debug stages and shows each row's state.
4. The Workspace tab runs `init` and reports the `.gitignore` and `.psd` checks.

## Reference

| Artifact     | Purpose                                           | Link                               |
| ------------ | ------------------------------------------------- | ---------------------------------- |
| ROADMAP      | Timeline, phasing, and dependencies               | [ROADMAP.md](ROADMAP.md)           |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](ARCHITECTURE.md) |
