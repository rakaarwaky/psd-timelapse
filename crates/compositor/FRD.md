# FRD — PSD Timelapse Compositor

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks enforced with `lint-arwaky-cli`.

## Feature Overview

`psd-compositor` (L2 feature member) converts an extracted PSD document and its Scripting/Animator manifests into `SceneFrame` streams through a layered 2.5D scene pipeline. `CompositorOrchestrator` exposes the single `CompositorAggregate::execute` entry point and delegates per-stage verbs to `CompositorCapability` (`ICompositorProtocol`). Static layer pixel data is shared with `std::sync::Arc<image::RgbaImage>` through `LayerImageMap` and `SceneLayer::shared_image_data`; per-frame builds can stream lazily through `BuildFrame` instead of materializing the entire timeline.

All scene planes (workspace background, document canvas, design mockup layers, Photoshop chrome, cursor, and brush overlays) share one `CanvasMapping` and are projected through `CapabilitiesCameraProjection`. `CompositorContainer` wires `ScriptingAggregate`, `AnimatorAggregate`, all Compositor capabilities, `CapabilitiesSoftwareRasterizer` (`IRasterizerProtocol`), and `NoopSurfaceDigestProtocol` (`ISurfaceDigestProtocol`), carrying zero `render` dependencies.

## Functional Requirements

### FR-COMPOSITOR-001: Interaction UI Capability

**Description:** Renders and maps cursor UI, drag pointer UI, and brush ring UI for the active animation action in the 9:16 video coordinate system.

#### Business Logic

- Cursor UI is visible during active drag actions; brush UI is visible during active brush actions.
- Positions use `CanvasMapping` and `ScreenSpaceTransform` or live camera projection.

#### Edge Cases

- An action with no active frame produces `InteractionSpriteVO::empty()`.
- Missing `canvas_mapping` returns a validation error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IInteractionUIProtocol` |
| Method | `generate_interaction_ui` |
| Input | `InteractionFrameContext` and `frame_index`. |
| Output | `InteractionSpriteVO` with projected cursor/brush positions and sprites. |
| Error | `CompositorDomainError::Validation` when `canvas_mapping` is missing. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-001 | Generate interaction UI for a brush layer | Brush sprite and positive radius are returned; missing mapping fails |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |

### FR-COMPOSITOR-002: Compositor Run Planning Capability

**Description:** Reserves per-run texture and manifest directories, reads and validates both generated manifests, and archives them into the run folder.

#### Business Logic

- Reserves `scene-textures/` and manifest paths under `work_dir`.
- Validates positive `total_frames` and finite positive `fps`.

#### Edge Cases

- Zero `total_frames` or non-positive `fps` returns `CompositorDomainError::Validation`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorRunPlanningProtocol` |
| Method | `reserve_run_paths`, `read_generated_manifests`, `archive_generated_manifests`, `validate_frame_timing` |
| Input | Source PSD path and `work_dir`. |
| Output | `CompositorRunPathsVO`, `CompositorManifestsVO`, `CompositorTimingVO`. |
| Error | `CompositorDomainError::Io` or `CompositorDomainError::Validation`. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-002 | Read, validate, and archive generated manifests | Manifests are parsed, timing validated, and copies archived |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Validation Coverage | 100% |

### FR-COMPOSITOR-003: Compositor Scene Assembly Capability

**Description:** Resolves run-static scene layout and assembles the immutable `CompositedSceneVO`.

#### Business Logic

- Builds static workspace background (`z = -200`) and document canvas (`z = -100`) planes.
- Validates the assembled `CompositedSceneVO` before streaming.

#### Edge Cases

- Invalid scene dimensions or empty timeline returns `CompositorDomainError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorSceneAssemblyProtocol` |
| Method | `resolve_layout`, `assemble_scene` |
| Input | `CompositorRunPathsVO`, `CompositorManifestsVO`, `CompositorTimingVO`, `SceneLayoutVO`, `PsdToMp4Config`. |
| Output | `SceneLayoutVO` and `CompositedSceneVO`. |
| Error | `CompositorDomainError::Validation` or `CompositorDomainError::SceneAssembly`. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-003 | Assemble scene from layout and manifests | Valid `CompositedSceneVO` is produced |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Scene Invariant Coverage | 100% |

### FR-COMPOSITOR-004: Compositor Runner Capability

**Description:** Enforces single-run reservation, orchestrates `ScriptingAggregate` and `AnimatorAggregate`, streams `SceneFrame`s, and invalidates surface digests via `ISurfaceDigestProtocol`.

#### Business Logic

- Reports progress every `PROGRESS_REPORT_INTERVAL` frames.
- Dispatches digest invalidation through `ISurfaceDigestProtocol` without importing `render`.

#### Edge Cases

- Concurrent `prepare_scene` or `iter_frames` returns `RunReservationError`.
- Cancellation returns `PipelineCancelledError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorProtocol` |
| Method | `prepare_scene`, `iter_frames`, `build_frame`, `set_progress_callback`, `cancel`, `active`, `stage` |
| Input | PSD path, work directory, shared prepared scene, and `CompositedSceneVO`. |
| Output | `CompositedSceneVO`, `Vec<SceneFrame>` for legacy batch requests, and one `SceneFrame` for `BuildFrame`. |
| Error | `RunReservationError`, `PipelineCancelledError`, or `CompositorDomainError`. |
| Event | `PipelineProgress` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-004 | Stream frames through `CompositorOrchestrator` | `ISurfaceDigestProtocol` is called once per frame; frames are monotonic |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Reservation Safety | 100% |

### FR-COMPOSITOR-005: Design Mockup & Photoshop UI Capabilities

**Description:** Extracts root PSD layers within `PSD_EXTRACTION_MAX_BYTES`, fits the silhouette into the safe zone, applies per-frame brush/drag effects, and renders Photoshop chrome planes.

#### Business Logic

- Enforces two-phase PSD byte budget (`PSD_EXTRACTION_MAX_BYTES`).
- Clips brush reveals against static silhouettes when active.

#### Edge Cases

- Corrupt PSDs or budget overflows return `PsdExtractionBudgetError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDesignMockupProtocol` |
| Method | `infer_scene_space`, `map_layers`, `adaptive_safe_zone_transform`, `generate_design_mockup`, `load_psd_root_layers`, `render_photoshop_chrome` |
| Input | `LayerImageMap`, `DesignMockupFrameRequest`, and PSD path. |
| Output | `SceneSpaceVO`, `ScreenSpaceTransform`, and `Vec<SceneLayer>`. |
| Error | `CompositorDomainError::PsdExtractionBudget`. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-005 | Load real PSD fixtures and infer scene space | Root layers load within budget; corrupt PSDs fail cleanly |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Budget Enforcement | 100% |

### FR-COMPOSITOR-006: Canvas Mapping Capability

**Description:** Computes the shared 9:16 `CanvasMapping` from output size, scene size, scene origin, and optional document rect.

#### Business Logic

- Clamps non-positive output dimensions safely and computes `scene_fit_scale`.

#### Edge Cases

- Zero output dimensions fall back to `(1, 1)` rather than panicking.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICanvasMappingProtocol` |
| Method | `build_canvas_mapping` |
| Input | `output_size`, `scene_size`, `scene_origin`, optional `CanvasRect`. |
| Output | `CanvasMapping`. |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-006 | Build default 9:16 canvas mapping | `output_size` and `document_rect` match `(1080, 1920)` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Coordinate Round-Trip Accuracy | 100% |

### FR-COMPOSITOR-007: Compositor Frame Composition Capability

**Description:** Composes the ordered plane stack for one `SceneFrame` per frame index.

#### Business Logic

- Resolves per-frame camera state and design planes, rescales background and canvas planes, and attaches interaction overlays.

#### Edge Cases

- Invalid frame output size returns `SceneAssemblyError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorFrameCompositionProtocol` |
| Method | `build_scene_frame` |
| Input | `CompositedSceneVO` and `frame_index`. |
| Output | Immutable `SceneFrame`. |
| Error | `CompositorDomainError::SceneAssembly`. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-007 | Compose frames across a multi-frame scene | Every `SceneFrame` carries background, canvas, and overlay planes |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Frame Stack Determinism | 100% |

### FR-COMPOSITOR-009: Lazy Frame Streaming and Shared Pixel Buffers

**Description:** Supports on-demand single-frame construction and shared pixel payload buffers for long renders.

#### Business Logic

- `ICompositorProtocol::build_frame` builds one immutable `SceneFrame` for a prepared scene without materializing all frames.
- `CompositorRequestVO::BuildFrame` carries a shared `Arc<CompositedSceneVO>` and a frame index.
- `LayerImageMap` stores layer pixels as `Arc<image::RgbaImage>` so cloned frame requests share pixel buffers.
- `SceneLayer` can use `shared_image_data` for zero-copy pixel references in addition to `image_data`.

#### Edge Cases

- `BuildFrame` without a prepared scene returns `CompositorDomainError::Validation`.
- `BuildFrame` without a frame index returns `CompositorDomainError::Validation`.
- Cancellation stops lazy frame construction at the next digest boundary.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorProtocol`, `CompositorAggregate` |
| Method | `build_frame` |
| Input | `Arc<CompositedSceneVO>` and `frame_index`. |
| Output | `CompositorResponseVO::frame` containing one `SceneFrame`. |
| Error | `CompositorDomainError::Validation`, `RunReservationError`, or `PipelineCancelledError`. |
| Event | `PipelineProgress` |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Prepared scene with 306 frames | `BuildFrame` requests one index | Only that frame is returned; other frames are not materialized |
| Cloned `DesignMockupFrameRequest` layer map | Per-frame mockup generation runs | Layer pixel buffers are shared through `Arc` rather than copied |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Per-frame static pixel allocation | 0 bytes for shared layers |
| Lazy frame materialization | bounded by one `SceneFrame` plus shared scene data |

### FR-COMPOSITOR-008: Camera Projection & CPU Software Rasterizer Capabilities

**Description:** Projects 2.5D planes through a perspective camera using `psd_animator::silk_ease` and rasterizes `SceneFrame`s on CPU via `IRasterizerProtocol`.

#### Business Logic

- `CapabilitiesCameraProjection` computes `CameraState` and full-frame plane scales.
- `CapabilitiesSoftwareRasterizer` implements `IRasterizerProtocol` over `render_scene_software`.

#### Edge Cases

- Non-positive output size or plane behind camera returns `CompositorDomainError`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICameraProjectionProtocol`, `IRasterizerProtocol` |
| Method | `camera_state_from_motion`, `world_anchor_for_output_point`, `plane_scale_for_full_frame`, `compute_frame_camera_state`, `rasterize`, `rasterize_with_resolver` |
| Input | `CameraMotion`, `SceneFrame`, and optional `SurfaceImageResolver`. |
| Output | `CameraState` and `image::RgbaImage`. |
| Error | `CompositorDomainError` or `String`. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-COMPOSITOR-008 | Project camera motion and CPU-rasterize fixture layers | Valid `CameraState` and non-empty RGBA image matching direct rasterizer |

#### Metric

| Target Metric | Value |
|---------------|-------|
| CPU Rasterizer Parity | 100% |

## Public Interface

`psd-compositor` exposes `CompositorContainer`, `CompositorOrchestrator` (`CompositorAggregate`), `CompositorCapability` (`ICompositorProtocol`), `CapabilitiesSoftwareRasterizer` (`IRasterizerProtocol`), `NoopSurfaceDigestProtocol` (`ISurfaceDigestProtocol`), `load_psd_root_layers`, `write_fx_clip_sidecar`, and `render_scene_software`.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Backlog | Implementation status and gaps | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
