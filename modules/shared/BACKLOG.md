# BACKLOG — Shared Contracts and Taxonomy

DATA: [DATA.md](DATA.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-09-18

## Progress Overview

DT-SHARED-001..DT-SHARED-005 shipped and green — `pytest modules/shared -q` → 28 passed at `b8a624d` (2026-09-15), after SHARED-01 restored the module's own test collection. In Progress: None. Blocked: None. No open Shared item; scenario evidence for shared contracts accrues in the consuming modules' audits (`COMP-01`, `RENDER-01`, `SYSTEM-01`). Deferred: `SHARED-ANIM-01` (camera_keyframes field tracker) and `SHARED-COMP-01` (RasterizerProtocol added to shared renderer contracts).

## Backlog Status

### DT-SHARED-001: Pipeline state values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Pipeline state values declared in DATA.md § DT-SHARED-001 (pipeline_stage, pipeline_progress, pipeline_config, pipeline_error, job_state). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### DT-SHARED-002: Compositor geometry values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Compositor geometry values declared in DATA.md § DT-SHARED-002 (camera_state, camera_motion, composited_scene, scene_frame, easing_function, drag_path, brush_path). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### DT-SHARED-003: Renderer values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Renderer values declared in DATA.md § DT-SHARED-003 (frame_raster, video_encoder_config). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### DT-SHARED-004: Scripting manifest values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Scripting manifest values declared in DATA.md § DT-SHARED-004 (layer_manifest, scripting_manifest). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### DT-SHARED-005: System configuration values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | System configuration values declared in DATA.md § DT-SHARED-005 (system_config). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
