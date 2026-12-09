# PRD — PSD Timelapse

> Product Requirements Document. Describes WHAT this project does and WHY.
> Audience: Stakeholders, PM, Design, Engineering leads.
> Condition: [ROADMAP.md](ROADMAP.md) (workspace) + each feature [BACKLOG.md](BACKLOG.md).
> This file is specification only.

## Project Overview

PSD Timelapse converts layered Photoshop (.psd) documents into cinematic timelapse MP4 videos without manual screen recording, which is fragile and non-deterministic. It replaces manual capture by driving the layer tree through a deterministic rendering pipeline. The system ships a local CLI and HTTP API, account-based Web UI login, and Web UI surfaces (Studio, Queue, Gallery, Home, Header, Footer, Shell) that exercise the pipeline.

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

### PR-PSD-001: animator

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Compositor | to receive deterministic layer motion paths and reveal timelines | I can assemble cinematic frames from the PSD structure | P0 |

#### Proposed Solution

Animator reads the scripting manifest, generates drag and brush motion paths with deterministic reveal timelines, and emits motion data for Compositor.

#### Main User Flow

1. Animator receives the scripting manifest.
2. Animator computes drag and brush motion paths for each layer.
3. Motion data is passed to Compositor for scene assembly.

### PR-PSD-002: api

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Web UI client | to invoke inspect, upload, render, stream, output, and auth endpoints over HTTP | I can drive the local render pipeline from the browser | P1 |

#### Proposed Solution

API exposes a typed local HTTP and SSE transport over System and Scripting, including `/api/health`, `/api/config`, `/api/inspect`, `/api/upload`, `/api/renders`, `/api/renders/{run_id}/events`, `/api/renders/{run_id}/output`, and `/auth/login`.

#### Main User Flow

1. Client authenticates via `/auth/login` when login is configured.
2. Client inspects or uploads a PSD and starts a render via `POST /api/renders`.
3. Client streams progress via SSE and retrieves the MP4 output.

### PR-PSD-003: auth

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to sign in through a themed login modal and protect studio, queue, and gallery routes | unauthorized users cannot trigger renders or access gated surfaces | P2 |

#### Proposed Solution

Auth provides `LoginSurface` (a passive modal form with inline error feedback, close button, autofocus, and focus trap) paired with session-backed bearer token storage and route guards that restore the intended gated route after login.

#### Main User Flow

1. Unauthenticated user navigates to a gated route (`#studio`, `#queue`, `#gallery`) or clicks Log in.
2. The login modal opens over the home page and submits credentials to `/auth/login`.
3. On success, the bearer token is stored in session storage and the user is routed to the intended page.

### PR-PSD-004: cli

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to run `render`, `inspect`, `manifest`, `debug`, `job`, `init`, `studio`, and `account` commands from the terminal | I can render timelapses, inspect PSDs, and manage local accounts in one command | P1 |

#### Proposed Solution

CLI provides a passive command-line and interactive studio surface over System, Scripting, Animator, Compositor, Renderer, and local account management (`account create|list|delete`).

#### Main User Flow

1. Operator invokes `psd-timelapse` with a command and optional flags.
2. CLI validates arguments, delegates to the target aggregate or account utility, and prints human or JSON output.
3. CLI exits with a deterministic status code.

### PR-PSD-005: client

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Web UI container | to call typed HTTP and SSE operations with error-envelope handling | UI surfaces stay decoupled from transport details | P2 |

#### Proposed Solution

Client provides typed capabilities for HTTP transport, PSD inspection, file upload, render lifecycle management, SSE telemetry streaming, and system health diagnostics.

#### Main User Flow

1. Smart container dispatches a typed operation through the client aggregate.
2. Client sends the request (with bearer token when present) and parses the response or error envelope.
3. Typed result or error VO is returned to the container.

### PR-PSD-006: compositor

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Renderer | to receive composed scene graph frames with Photoshop UI chrome and cursor overlays | the final MP4 shows a realistic studio timelapse | P1 |

#### Proposed Solution

Compositor assembles camera projections, canvas mapping, Photoshop UI shell, cursor tracking, and frame composition from upstream Animator motion data.

#### Main User Flow

1. Compositor receives motion data from Animator.
2. Compositor assembles scene graph frames.
3. Frames are handed to Renderer for MP4 encoding.

### PR-PSD-007: footer

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Visitor | to see a consistent glass footer with quick links and system status | every page shares coherent navigation and status cues | P2 |

#### Proposed Solution

Footer renders a passive glassmorphism footer bar with brand copyright, quick links, and status indicator using shared design tokens.

#### Main User Flow

1. Shell renders the footer slot at the bottom of the page.
2. Footer displays copyright, quick links, and current status label.
3. User clicks quick links to navigate between surfaces.

### PR-PSD-008: gallery

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to browse completed renders, play videos inline, and download MP4 outputs | I can review and export finished timelapses | P1 |

#### Proposed Solution

Gallery surface lists completed renders with a featured highlight, recent grid, loading state, inline video playback modal, and MP4 download actions.

#### Main User Flow

1. User opens the gallery page.
2. Featured render and recent grid are displayed.
3. User plays a timelapse in the modal player or downloads the MP4.

### PR-PSD-009: header

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Visitor | to navigate between surfaces and sign in or out from a shared glass header | I can move across Home, Studio, Queue, and Gallery and manage my session | P0 |

#### Proposed Solution

Header renders the shared glass top bar (`HeaderMenu`) with brand badge, capsule navigation, queue count badge, mobile menu toggle, and a glass `Log in` / `Log out` action, plus the reusable `HeaderMenuHero` section.

#### Main User Flow

1. Shell renders `HeaderMenu` at the top of every page.
2. User clicks nav links to switch surfaces or clicks the glass `Log in` / `Log out` pill.
3. Queue count badge reflects active and queued jobs.

### PR-PSD-010: home

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Visitor | to land on a marketing homepage | I can learn about Timelapse Studio and enter the app | P0 |

#### Proposed Solution

Home surface renders hero, features grid, showcase reel, workflow steps, CTA, and footer as a passive marketing page.

#### Main User Flow

1. Visitor lands on the homepage.
2. Marketing sections are rendered with shared design tokens.
3. CTA links route to studio or queue pages.

### PR-PSD-011: psd

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Studio user | to validate, inspect, reorder, toggle, and remove PSD layers in the browser | I can preview and adjust layer structure immediately before rendering | P0 |

#### Proposed Solution

PSD package provides client-side PSD binary validation and parsing, plus layer sort, visibility toggle, and layer removal capabilities behind `IPsdAggregate`.

#### Main User Flow

1. User selects a `.psd` file in the browser.
2. Client-side PSD parser validates the header and extracts layer metadata.
3. User toggles visibility or reorders layers before starting a render.

### PR-PSD-012: queue

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to add PSD files to a serial render queue and monitor active, queued, and completed jobs | multiple PSD renders run sequentially without manual babysitting | P2 |

#### Proposed Solution

Queue surface shows active, queued, and completed jobs with Add PSD upload, serial enqueue and auto-promotion, cancel, retry, and download controls.

#### Main User Flow

1. User opens `#queue` and adds one or more `.psd` files.
2. Queued items promote serially to the active render slot as each run completes.
3. Completed runs move to the completed section with preview and download actions.

### PR-PSD-013: renderer

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have scene graph frames rasterized and encoded into H.264 MP4 | I get a deterministic video deliverable | P2 |

#### Proposed Solution

Renderer rasterizes Compositor scene graph frames (GPU EGL or CPU fallback) and encodes H.264 MP4 at 1080x1920, 30fps, CRF 18.

#### Main User Flow

1. Renderer receives scene graph frames from Compositor.
2. Renderer rasterizes frames and encodes H.264 MP4 at 1080x1920, 30fps, CRF 18.
3. The MP4 output is written to the configured output directory.

### PR-PSD-014: scripting

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have the PSD scripting manifest generated | Animator can read the manifest and produce motion | P1 |

#### Proposed Solution

Scripting module reads the PSD file, classifies layers (`NONE`, `BRUSH`, `DRAG`), computes sequential timing, and writes the scripting manifest.

#### Main User Flow

1. Scripting reads the PSD input.
2. Layers are classified and timing is computed.
3. The scripting manifest is written for Animator.

### PR-PSD-015: shell

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Developer | to have a single shell layout wrapping header, hero, and footer | every app page shares one consistent chrome without duplication | P0 |

#### Proposed Solution

Shell surface is a passive React layout (`ShellLayout`) that composes the shared header, optional hero, page content, and footer into one wrapper.

#### Main User Flow

1. A page root (queue, gallery, studio) wraps its content in `ShellLayout`.
2. `ShellLayout` renders the header, optional hero, content, and footer slots.
3. The `pt-shell pt-app-page` wrapper activates the shared dark glassmorphism canvas.

### PR-PSD-016: studio

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Designer | to pick a PSD, inspect and adjust layers, start a render, and preview or download the resulting MP4 | I can produce and verify a timelapse in one interactive workspace | P0 |

#### Proposed Solution

Studio surface provides an interactive canvas (with live progress, render preview playback, caption, download, and functional retry), layer panel, and studio landing view.

#### Main User Flow

1. User opens `#studio` and selects a `.psd` file.
2. Layers appear immediately; user adjusts visibility or order and clicks Render.
3. Studio uploads and renders the PSD, then plays the finished MP4 preview with download.

### PR-PSD-017: system

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to have system configuration, job orchestration, and evidence logging | the pipeline runs sequentially with proper diagnostics | P0 |

#### Proposed Solution

System module provides configuration, evidence, logging, progress, pipeline orchestration, and workspace capabilities for the render pipeline.

#### Main User Flow

1. System configuration is loaded.
2. Pipeline progress is tracked across Scripting, Animator, Compositor, and Renderer.
3. Evidence and logs are written.

### PR-PSD-018: debug

#### User Stories

| As a | I want | So that | Priority |
|------|--------|---------|----------|
| Operator | to render diagnostic frames and safe-area inspection reports from a PSD | I can inspect visual output without a full timelapse render | P1 |

#### Proposed Solution

Debug module owns the visual-debug composition surface: a transparent Photoshop UI shell frame, mockup frames with safe-area overlays and optional contact sheets, isolated cursor overlay frames, and safe-area inspection audits.

#### Main User Flow

1. Operator invokes `debug ui`, `debug mockup`, or `debug cursor` with a PSD and a frame index.
2. The Debug container stages manifests, renders the requested frame or frames, and writes PNGs to the resolved output directory.
3. Operator runs `debug inspect` for read-only 2.5D geometry and safe-area metrics.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](ARCHITECTURE.md) |
