# BACKLOG — Compositor (`psd-compositor`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

Ported `modules/compositor` into `crates/compositor` (`psd-compositor`, L2 composition root) with the §5 `compositor ↔ renderer` cycle break applied:

- **Zero `render` imports**: `taxonomy_compositor_warp_vo.rs`, `InteractionSpriteVO`, and `PROGRESS_REPORT_INTERVAL` live in `compositor` taxonomy; `IRasterizerProtocol` and `ISurfaceDigestProtocol` live in `contract_compositor_protocol.rs`; `CapabilitiesSoftwareRasterizer` wraps `utility_software_rasterizer::render_scene_software`.
- **`root_compositor_container.rs`**: wires `ScriptingAggregate`, `AnimatorAggregate`, all Compositor capabilities, `CapabilitiesSoftwareRasterizer`, `NoopSurfaceDigestProtocol`, and `CompositorOrchestrator`.
- **Known AES404 gap (documented)**: ten `utility_*` files remain in-crate under `crates/compositor/src/` (`utility_brush_reveal.rs`, `utility_camera_framing.rs`, `utility_manifest_ui.rs`, `utility_photoshop_chrome.rs`, `utility_photoshop_geometry.rs`, `utility_photoshop_layers.rs`, `utility_psd_loader.rs`, `utility_scene_planes.rs`, `utility_software_rasterizer.rs`, `utility_texture_registry.rs`), matching the Python tree's feature-local `utility_*` files. Moving feature-local utilities into `crates/shared` is deferred and tracked workspace-wide. `utility_psd_loader.rs` exposes `pub` functions (`load_psd_root_layers`, `write_fx_clip_sidecar`) for `debug` per AES201 #8.

In Progress: None. Blocked: None.

## Backlog Status

### FR-COMPOSITOR-001: Interaction UI Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesInteractionUI` behind `IInteractionUIProtocol` with `InteractionSpriteVO` re-homed to `compositor` taxonomy (§5 step 4). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-002: Compositor Run Planning Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCompositorRunPlanning` behind `ICompositorRunPlanningProtocol` (`reserve_run_paths`, `read_generated_manifests`, `archive_generated_manifests`, `validate_frame_timing`). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-003: Compositor Scene Assembly Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCompositorSceneAssembly` behind `ICompositorSceneAssemblyProtocol` with workspace background and document canvas plane construction. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-004: Compositor Runner Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CompositorCapability` behind `ICompositorProtocol`, using `PROGRESS_REPORT_INTERVAL` and `ISurfaceDigestProtocol` (§5 step 4). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-005: Design Mockup & Photoshop UI Capabilities

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesDesignMockup` and `CapabilitiesPhotoshopUI` behind `IDesignMockupProtocol`, plus `load_psd_root_layers` and `write_fx_clip_sidecar`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-006: Canvas Mapping Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCanvasMapping` behind `ICanvasMappingProtocol`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-007: Compositor Frame Composition Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCompositorFrameComposition` behind `ICompositorFrameCompositionProtocol`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-008: Camera Projection & CPU Software Rasterizer Capabilities

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesCameraProjection` (`animator::silk_ease`) and `CapabilitiesSoftwareRasterizer` (`IRasterizerProtocol`, §5 step 2). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-COMPOSITOR-EC-006: EffectCraft Session (Persistent Transport)

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | `EffectcraftTransport::Fake` variant and `EffectcraftSession::with_fake_transport()` (plan `d77e51ff` PR4): in-memory state, `exec`/`batch`/`info`/`save`, unit tests (`tests/unit_compositor_fake_session.rs`). PR2 (`McpStdio`) and PR3 (`BridgeTcp`) transport backends merged. PR5 runner migration: `CompositorCapability` owns a `Mutex<EffectcraftSession>` (injected via `with_session`); `execute_preparation` resolves transport (`EFFECTCRAFT_TRANSPORT` / default `Subprocess`) — `Subprocess` keeps the per-capability protocol path unchanged, `McpStdio`/`BridgeTcp` connect the session and drive setup/import/timeline/drag+brush keyframes/camera via `exec`/`info`/`save` (one save) then `close()`; `CompositorContainer` constructs the session and wires it (AES503). PR6: test suite migrated to the Fake transport — `CompositorContainer::with_fake_transport()` builder (call before `with_aggregates`), `EFFECTCRAFT_TRANSPORT=fake` env marker routed through the persistent drive path (`fake_transport_selected()`, single shared env read with `resolve_transport()`), richer `fake_exec` stubs (`file.import` comp/items shape, `layer.addItem`/`layer.newCamera` id results); state-pin, env-matrix `fake` arm, `.ecproj` content, and `#[ignore]`-gated Subprocess tests cover the new surface. |
| In Progress | PR7 feature flag/CLI/env selection. |
| Updated | 2026-12-20 |
| Risk | Persistent path re-implements the Subprocess keyframe/import shapes inline (session has no ecproj-per-call); drift is bounded by the shared command ids and covered once PR6 routes tests through `Fake`. |
| Updated | 2026-12-20 |

### FR-COMPOSITOR-EC-009: BridgeTcp Transport

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Added `EffectcraftTransport::BridgeTcp` to `EffectcraftSession`: TCP connect + HMAC-SHA256 challenge handshake, JSON-lines protocol. On connect/handshake/auth failure falls back to `McpStdio` with `tracing::warn!`. Token precedence: caller → `EFFECTCRAFT_CONTROL_TOKEN` env → `~/.config/effectcraft/control/<port>.token` file. IPv6 bracketed addrs not parsed (`host:port` only). |
| In Progress | None |
| Risk | Silent fallback masks bridge errors; surfacing the downgrade to callers is deferred to PR 5 runner wiring (post-fallback `McpStdio` returns `NotConnected` until wired). |
| Updated | 2026-12-20 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
