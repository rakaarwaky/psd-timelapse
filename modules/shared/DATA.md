# DATA — shared

## Reference

- PRD: [../../PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## Data Overview

This kernel manages the value objects, error envelopes, and protocol definitions that every feature module depends on. The shared layer owns the domain language of pipeline state, compositor geometry, animator paths, renderer frames, scripting manifests, and system configuration. All feature modules read these data shapes; only this layer writes their definitions.

## Data Domain

| ID | Field | Type | Description |
|---|---|---|---|
| DO-001 | pipeline_stage | vo | Current stage of the render pipeline |
| DO-002 | pipeline_progress | vo | Percentage and frame count during render |
| DO-003 | pipeline_config | vo | Immutable render configuration (dimensions, fps, codec) |
| DO-004 | pipeline_error | vo | Structured error envelope with code, message, stage |
| DO-005 | camera_state | vo | Perspective camera position, target, up, frustum |
| DO-006 | camera_motion | vo | Pan/tilt/zoom keyframes for camera animation |
| DO-007 | composited_scene | vo | Complete scene description for a render run |
| DO-008 | scene_frame | vo | Immutable frame descriptor with layer images and camera |
| DO-009 | easing_function | vo | Silk easing curve for natural motion |
| DO-010 | drag_path | vo | Quadratic Bezier path for drag animation |
| DO-011 | brush_path | vo | Brush stroke path with pressure/size |
| DO-012 | frame_raster | vo | Rendered frame with pixel data and metadata |
| DO-013 | video_encoder_config | vo | H.264 encoder settings (CRF, preset, profile) |
| DO-014 | layer_manifest | vo | PSD layer list with classification and geometry |
| DO-015 | scripting_manifest | vo | Sequential timing and animation manifest |
| DO-016 | system_config | vo | Local workspace and XDG directory config |
| DO-017 | job_state | vo | Terminal state enum (completed/failed/cancelled) |

## Assumptions & Constraints

- All VOs are frozen dataclasses with validated constructors.
- Protocol ABCs define only public promises; no implementation detail.
- No file in this folder carries I/O, network, or side effects.
- Data shapes must survive refactor without document updates.
