# BACKLOG — Compositor (`psd-compositor`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-29

## Progress Overview

`crates/compositor` (`psd-compositor`, L2) is an **EffectCraft-only capability adapter** for the System job pipeline: `capabilities_compositor_runner::execute_preparation` → `drive_persistent_session` (setup / import / timeline / camera / mask-reveal / save) over `EffectcraftSession`, persisting the `.ecproj`. Drag, brush, and MCP stdio transport application are owned by their own capability seams (`CapabilitiesCompositorEffectcraftDragApply`, `CapabilitiesCompositorEffectcraftBrushApply`, `McpStdioTransport`) reached through the preparation drive. Downstream consumers (`crates/cli`, `crates/job`) call `CompositorRequestVO::prepare_scene` and read the `.ecproj`; `CompositorOperationVO` carries only `PrepareScene`, `SetProgressCallback`, `Cancel`, `GetActive`, and `GetStage`.

In Progress: None. Blocked: None.

## Backlog Status

### FR-COMPOSITOR-001: Drive the EffectCraft preparation session

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftSessionDrive` behind `ICompositorEffectcraftSessionDriveProtocol` drives setup, import, timeline, layer timing, mask reveal, camera, save, and close over `EffectcraftSession`, delegating drag and brush keyframe application to their capabilities; covered by `tests/unit_compositor_session.rs`, `tests/unit_compositor_camera_brush.rs`, and `tests/unit_compositor_drag.rs`. |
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

### FR-COMPOSITOR-006: Apply drag keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftDragApply` behind `ICompositorEffectcraftDragApplyProtocol` applies drag positions, imports the cursor overlay once, and keys cursor opacity over coalesced drag windows; covered by `tests/unit_compositor_drag.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-007: Apply brush keyframes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesCompositorEffectcraftBrushApply` behind `ICompositorEffectcraftBrushApplyProtocol` clamps keys into the active range, imports the brush overlay once, and applies position, scale, and opacity keys; covered by `tests/unit_compositor_camera_brush.rs` and `tests/unit_probe_brush.rs`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-29 |

### FR-COMPOSITOR-008: Frame the MCP stdio transport

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `McpStdioTransport` behind `ICompositorEffectcraftMcpTransportProtocol` spawns the `effectcraft-cli mcp` child, frames JSON-RPC 2.0 tool calls with the 65 s read deadline, and reaps the child on close; covered by `tests/unit_effectcraft_spawn.rs`. |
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
