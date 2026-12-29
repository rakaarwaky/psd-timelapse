# BACKLOG — Compositor (`psd-compositor`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-29

## Progress Overview

`crates/compositor` (`psd-compositor`, L2) is an **EffectCraft-only capability adapter** for the System job pipeline: `capabilities_compositor_runner::execute_preparation` → `drive_persistent_session` (setup / import / timeline / drag + brush keyframes / mask-reveal / camera / save) over `EffectcraftSession`, persisting the `.ecproj`. Downstream consumers (`crates/cli`, `crates/job`) call `CompositorRequestVO::prepare_scene` and read the `.ecproj`; `CompositorOperationVO` carries only `PrepareScene`, `SetProgressCallback`, `Cancel`, `GetActive`, and `GetStage`.

In Progress: None. Blocked: None.

## Backlog Status

### FR-COMPOSITOR-001: Drive the EffectCraft preparation session

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftSessionDrive` behind `ICompositorEffectcraftSessionDriveProtocol` drives setup, import, timeline, drag and brush keyframe phases over `EffectcraftSession`; covered by `tests/unit_compositor_session.rs`, `tests/unit_compositor_camera_brush.rs`, and `tests/unit_compositor_drag.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-002: Apply camera keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftCamera` behind `ICompositorEffectcraftCameraProtocol` creates the camera null and camera, applies position keyframes, and enforces the 3D whitelist; covered by `tests/unit_compositor_camera_brush.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-003: Manage the EffectCraft session

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `EffectcraftSession` behind `ICompositorEffectcraftSessionProtocol` connects, executes/batches engine commands, reads project info, saves, and closes; transports are `mcp-stdio` (default) and `fake` only; `--effectcraft-transport` overrides `EFFECTCRAFT_TRANSPORT`; covered by `tests/unit_compositor_fake_session.rs`, `tests/unit_compositor_session.rs`, and `tests/unit_effectcraft_spawn.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-004: Apply brush mask reveal

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftMaskReveal` behind `ICompositorEffectcraftMaskRevealProtocol` creates the rounded-rectangle capsule layer and alpha track matte for brush-revealed layers; covered by `tests/unit_compositor_mask_reveal.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-005: Run the compositor pipeline

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CompositorCapability` behind `ICompositorProtocol` exposes `prepare_scene`, active/stage reporting, progress callback registration, and cancel; `CompositorOrchestrator` / `CompositorAggregate` wire the pipeline; `PROGRESS_REPORT_INTERVAL` remains in `taxonomy_compositor_constant.rs`; covered by `tests/unit_compositor.rs`, `tests/acceptance_compositor.rs`, and `tests/smoke_compositor.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
