# PSD Timelapse Engine — PRD v4.1

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

**Input:** One `.psd` file per process

**Output:** One `.mp4` file per process

**Execution model:** Sequential jobs: only one PSD render job is active at a time. Intra-run parallelism is allowed only as an implementation detail after shared dependencies are complete, especially inside the Compositor after Canvas Mapping, and only when it does not change the externally visible job contract, determinism, output frame order, or completion order.

**Documentation authority:** PRD = product scope and source of truth. FRD = module behavior contract. README = developer operation. Where any two docs disagree, PRD wins unless the PRD is updated first.

## Non-Goals

- Manual screen recording workflows are not supported.
- Multi-user SaaS hosting is a future roadmap item, not part of P0.
- Remote API or web UI surfaces are not required in P0.

## Goals

Deliver a deterministic, repeatable PSD-to-MP4 pipeline that can be operated from a local CLI surface first, then through AI-agent tools, then through the web UI feature units, and finally through a hosted SaaS surface without changing the core rendering contract.

## Project Requirements

- Read one `.psd` file per process.
- Validate the document and map the top-level layer structure into domain objects.
- Preserve PSD bottom-to-top layer order.
- Classify layers (`NONE`, `BRUSH`, `DRAG`).
- Compute sequential timing for animated layers.
- Write the scripting manifest consumed by Animator.
- Generate cinematic motion in Animator.
- Produce scene graph frames in Compositor.
- Encode H.264 MP4 at 1080x1920, 30fps, CRF 18 in Renderer.
- Enforce sequential job execution: only one render active at a time.
- Reject new inputs when the controller is not in `IDLE`, `COMPLETED`, `FAILED`, or `CANCELLED`.

## Target Users

- Users or design studios who want to showcase PSD design processes without manual screen recording.
- Local CLI operators who need deterministic PSD-to-MP4 rendering.
- AI-agent tool consumers who need an agent-friendly rendering platform.

## Reference

FRD = module behavior contract; README = developer operation. Where any two docs disagree, PRD wins unless the PRD is updated first.
