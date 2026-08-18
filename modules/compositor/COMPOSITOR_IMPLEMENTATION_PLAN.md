# Compositor Implementation Plan

## Purpose

This document describes how to implement the six capabilities defined in `FRD.md`. It is an execution plan, not a feature requirements document. It does not define additional features and must not be used to add requirements to the FRD.

## Capability implementation targets

| Capability | Implementation target | Contract protocol | Execution stage |
|---|---|---|---:|
| Interaction UI | `capabilities_interaction_ui.py` | `contract_interaction_ui_protocol.py` | 2A |
| Photoshop UI | `capabilities_photoshop_ui.py` | `contract_photoshop_ui_protocol.py` | 2B |
| Design Mockup | `capabilities_design_mockup.py` | `contract_design_mockup_protocol.py` | 2C |
| Canvas Mapping | `capabilities_canvas_mapping.py` | `contract_canvas_mapping_protocol.py` | 1 |
| Camera Projection | `capabilities_camera_projection.py` | `contract_camera_projection_protocol.py` | 3 |
| Technical Rendering | `capabilities_technical_rendering.py` | `contract_technical_rendering_protocol.py` | 4 |

## Execution sequence

The Agent Compositor Orchestrator accepts one PSD input and creates one isolated video run. It validates and extracts the input, builds Canvas Mapping, and then starts Interaction UI, Photoshop UI, and Design Mockup as independent subprocesses within the same run. A barrier waits for all three results. Camera Projection assembles the complete scene frame, Technical Rendering renders one frame, and FFmpeg receives frames sequentially in order.

A second video must not enter while the first run is active. Parallelism is limited to the three stage-2 subprocesses within one video. Encoding remains sequential and never receives out-of-order frames.

## Migration sequence

1. Freeze the six capability ownership boundaries from `FRD.md`.
2. Move cursor and brush responsibilities into `capabilities_interaction_ui.py`.
3. Move Photoshop shell and Layers panel responsibilities into `capabilities_photoshop_ui.py`.
4. Move extracted mockup/design mapping, motion, visibility, reveal, and clipping responsibilities into `capabilities_design_mockup.py`.
5. Build `capabilities_canvas_mapping.py` as the only shared coordinate conversion owner.
6. Extract camera state and complete scene-frame assembly into `capabilities_camera_projection.py`.
7. Move ModernGL, shader, texture, alpha, depth, clipping, and framebuffer responsibilities into `capabilities_technical_rendering.py`.
8. Update the Agent Compositor Orchestrator and dependency-injection container to consume only the six new capability boundaries.
9. Update root entries and tests to import the new owner names.
10. Remove former capability files and duplicate shared contracts after all imports have migrated.
11. Do not add compatibility aliases, hidden fallbacks, `# noqa`, `# type: ignore`, or broad exception suppression to preserve old imports.

## Verification gates

The implementation is ready for integration only when the following gates pass:

| Gate | Command or inspection | Expected result |
|---|---|---|
| Documentation | Inspect `modules/compositor/FRD.md` | Exactly six `FR-xxx` headings, one per capability. |
| Plan separation | Inspect this file | Migration and deletion work appears here, not as feature requirements. |
| Legacy scan | Search source and tests for removed module names | No import or compatibility reference remains. |
| Unit tests | `PYTHONPATH=. .venv-ci/bin/pytest -q modules/compositor/tests/unit` | All compositor unit tests pass. |
| Lint | `.venv-ci/bin/ruff check modules/compositor/src modules/compositor/tests/unit` | No lint errors. |
| Full render | Run the PSD fixture through the root compositor CLI | One non-empty MP4 is produced. |
| Metadata | Inspect the MP4 with `ffprobe` | 1080×1920, 30 FPS, H.264, and `yuv420p` by default. |
| Visual review | Inspect first, action midpoint, clipping, and final frames | No black matte, full hoodie silhouette, correct order, visible UI overlays, and camera movement affecting all planes. |

## Current migration risks

The current pipeline still has a root PSD entry that performs some frame assembly directly. That entry must be reduced to orchestration and capability invocation rather than becoming a second capability owner. Camera movement must be validated visually after the capability boundary is active. Transparent framebuffer and transparent UI viewport behavior must be validated independently so black matte regressions are fixed at their source.
