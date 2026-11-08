# DATA — shared

## Data Overview

This kernel manages the value objects, error envelopes, and protocol definitions that every feature module depends on. The shared layer owns the domain language of pipeline state, compositor geometry, animator paths, renderer frames, scripting manifests, and system configuration. All feature modules read these data shapes; only this layer writes their definitions.

## Data Requirements

### DT-SHARED-001: Pipeline state values

| Type | Description |
|------|-------------|
| pipeline_stage | Current stage of the render pipeline |
| pipeline_progress | Percentage and frame count during render |
| pipeline_config | Immutable render configuration (dimensions, fps, codec) |
| pipeline_error | Structured error envelope with code, message, stage |
| job_state | Terminal state enum (completed/failed/cancelled) |

### DT-SHARED-002: Compositor geometry values

| Type | Description |
|------|-------------|
| camera_state | Perspective camera position, target, up, frustum |
| camera_motion | Pan/tilt/zoom keyframes for camera animation |
| composited_scene | Complete scene description for a render run |
| scene_frame | Immutable frame descriptor with layer images and camera |
| easing_function | Silk easing curve for natural motion |
| drag_path | Quadratic Bezier path for drag animation |
| brush_path | Brush stroke path with pressure/size |

### DT-SHARED-003: Renderer values

| Type | Description |
|------|-------------|
| frame_raster | Rendered frame with pixel data and metadata |
| video_encoder_config | H.264 encoder settings (CRF, preset, profile) |

### DT-SHARED-004: Scripting manifest values

| Type | Description |
|------|-------------|
| layer_manifest | PSD layer list with classification and geometry |
| scripting_manifest | Sequential timing and animation manifest |

### DT-SHARED-005: System configuration values

| Type | Description |
|------|-------------|
| system_config | Local workspace and XDG directory config |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
