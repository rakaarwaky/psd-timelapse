# FRD — PSD Timelapse Compositor

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks enforced with `lint-arwaky-cli`.

## Feature Overview

`psd-compositor` (L2 feature member) reads the scripting and animator manifests produced upstream and converts one extracted PSD document into an EffectCraft composition. It creates a vertical 1080×1920 composition, imports the PSD or any supported media with layer-size mapping, shifts layers on the timeline, applies all keyframes from the animator manifest (opacity, position, rotation, scale, brush, and drag), and creates a 3D camera with zoom and follow-track keyframes. Every step runs through the EffectCraft CLI (`file.import`, `prop.addKey`, `prop.toggleAnimation`, `comp.addCamera`, and related commands) and saves into a single `.ecproj` that `effectcraft-cli render` consumes. The Rust frame pipeline (`SceneFrame` descriptors and CPU rasterization) remains available as a legacy path until the EffectCraft rendering path is verified end-to-end.

`CompositorOrchestrator` exposes the single `CompositorAggregate::execute` entry point and delegates per-stage verbs to `CompositorCapability` (`ICompositorProtocol`).

All scene planes (workspace background, document canvas, design mockup layers, Photoshop chrome, cursor, and brush overlays) share one `CanvasMapping` and are projected through `CapabilitiesCameraProjection` in the legacy path. `CompositorContainer` wires `ScriptingAggregate`, `AnimatorAggregate`, all Compositor capabilities, the five EffectCraft capabilities, `CapabilitiesSoftwareRasterizer` (`IRasterizerProtocol`), and `NoopSurfaceDigestProtocol` (`ISurfaceDigestProtocol`), carrying zero `render` dependencies.

## Functional Requirements

### EffectCraft Integration Capabilities

These five capabilities form the EffectCraft-driven path. Each one turns scripting/animator manifest data into EffectCraft CLI commands and saves the result into one `.ecproj` file.

### FR-COMPOSITOR-010: EffectCraft Composition Setup Capability

**Description:** Creates a new EffectCraft project (`.ecproj`) and a vertical 1080×1920 composition with the frame rate, total duration, and work area from the manifests.

#### Business Logic

- Creates or opens a `.ecproj` at the path supplied by the run planner.
- Creates a composition named `PSD Timelapse <psd-stem>` at 1080×1920 (9:16 vertical).
- Reads `fps`, `total_frames`, and `total_duration` from the scripting and animator manifests.
- Sets motion blur quality to Best and enables 3D transforms on the composition.
- Makes the composition active before any layer import or keyframe operation.

#### Edge Cases

- A missing output directory is created.
- An existing `.ecproj` at the target path is opened and its previous composition replaced.
- `fps` of 0 or a negative total duration returns a domain error naming the manifest value.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftSetupProtocol` |
| Method | `create_effectcraft_comp` |
| Input | `.ecproj` path, frame rate, total duration (seconds), source PSD path. |
| Output | `.ecproj` path on disk; the active composition is recovered by later capabilities. |
| EffectCraft Commands | `file.newProject`, `comp.new`, `comp.settings`, `comp.open` |
| Error | `CompositorDomainError` naming the validation failure or the EffectCraft CLI exit code. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Manifest with fps 30 and total_duration 10.2 s | `create_effectcraft_comp` runs | `.ecproj` exists; active comp is 1080×1920, 30 fps, 10.2 s. |
| Output directory missing | `create_effectcraft_comp` runs | Directory is created and `.ecproj` is written. |
| fps is 0 | `create_effectcraft_comp` runs | Domain error; no file is written. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Setup Success Rate | 100% |
| CLI Invocation Latency (p95) | < 5 s |

### FR-COMPOSITOR-011: EffectCraft Media Importer Capability

**Description:** Wraps the EffectCraft `file.import` command to bring a PSD, video, or still image into the active composition as layers with auto layer sizes, then enables 3D transforms and motion blur on every imported layer.

#### Business Logic

- Accepts any media type supported by EffectCraft's importer.
- Uses `importAs: compositionLayerSizes` so each PSD layer becomes a composition layer and preserves layer order, blend mode, and opacity.
- Enables 3D transforms and motion blur on all imported layers.
- Produces a `HashMap<manifest layer ID, EffectCraft item ID>` for downstream capabilities.

#### Edge Cases

- An unsupported file returns a domain error carrying the EffectCraft CLI message.
- An import with 0 layers returns an error noting the PSD has no visible content layers.
- `addToComp: true` is used when a comp is active; `newComp: true` is used otherwise.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftImporterProtocol` |
| Method | `import_media` |
| Input | Media file path, import mode (PSD layers or footage), optional `addToComp`. |
| Output | EffectCraft item IDs and the layer-ID mapping. |
| EffectCraft Commands | `file.import` |
| Error | `CompositorDomainError` naming the import failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| PSD with 5 visible layers | `import_media` runs | 5 items returned; mapping has 5 entries. |
| Unsupported extension | `import_media` runs | Domain error with the EffectCraft message. |
| PNG imported as footage | `import_media` runs | One footage item is returned. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| PSD Layer Import Success Rate | 100% for valid PSDs |
| Import Latency (p95) | < 10 s |

### FR-COMPOSITOR-012: EffectCraft Timeline Capability

**Description:** Shifts layers on the EffectCraft timeline so each layer appears at the frame its animation begins and stays visible until the composition ends (or the manifest says otherwise).

#### Business Logic

- For each animated layer, sets `in` to `action.start_time` and `out` to `action.start_time + action.duration + action.clip_duration`, or `total_duration` when the layer stays visible.
- Static layers (reveal style `None`) get `in: 0`, `out: total_duration`.
- Brush-reveal layers start at the brush start frame; drag-reveal layers start at the drag start frame.
- Preserves the layer order from the scripting manifest.

#### Edge Cases

- A start time past `total_duration` clamps to `total_duration` with a warning.
- A manifest layer ID missing from the import mapping returns a domain error naming the ID.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftTimelineProtocol` |
| Method | `apply_timeline` |
| Input | Layer mapping, animator manifest actions, total duration. |
| Output | Updated `.ecproj` with all layer `in`/`out` times. |
| EffectCraft Commands | `layer.setSwitch`, `comp.setSwitch` |
| Error | `CompositorDomainError` naming the layer or timing issue. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Drag action starting at frame 30 (1 s at 30 fps) | `apply_timeline` runs | Layer `in` is 1.0 s; `out` is at least total_duration. |
| Layer with no animator entry | `apply_timeline` runs | Layer `in: 0`, `out: total_duration`. |
| Manifest layer ID missing from mapping | `apply_timeline` runs | Domain error naming the missing ID. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Timeline Application Success Rate | 100% |
| Layer Timing Accuracy | < 1 frame offset |

### FR-COMPOSITOR-013: EffectCraft Keyframe Capability

**Description:** Applies all animator keyframes to the target EffectCraft layers: opacity, position X/Y, rotation, and scale, plus brush and drag keyframes and 3D transform properties.

#### Business Logic

- `prop.toggleAnimation` is called before the first key on each property.
- `prop.addKey` is called for each keyframe at `frame_index / fps`.
- Interpolation defaults to linear and uses ease-in-out when the manifest declares silk easing.
- Opacity keys go to `opacity`; position keys to `transform/position/X` and `transform/position/Y`; rotation keys to `transform/rotation`.
- Brush keyframes map to opacity ramps (progress → opacity 0→100) on the reveal layer.
- Drag keyframes map to position keys from start to target.

#### Edge Cases

- Keyframe times past `total_duration` are clamped with a warning.
- A property that does not exist on a 2D layer enables 3D first, then adds the key.
- Layers without manifest keyframes stay static.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftKeyframeProtocol` |
| Method | `apply_keyframes` |
| Input | Layer mapping, animator keyframe list, fps, total duration. |
| Output | Updated `.ecproj` with all keyframes applied. |
| EffectCraft Commands | `prop.toggleAnimation`, `prop.addKey`, `keys.move`, `keys.interpolation` |
| Error | `CompositorDomainError` naming the keyframe that failed. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Opacity keys at frames 10 (0.33 s) and 30 (1.0 s) | `apply_keyframes` runs | Two opacity keys exist at those times. |
| X position 0→100 px over 30 frames | `apply_keyframes` runs | Two X keys at 0 s and 1.0 s with linear interpolation. |
| Brush progress 0.0→1.0 over 20 frames | `apply_keyframes` runs | Opacity ramps 0→100 across the window. |
| Rotation key on a 2D layer | `apply_keyframes` runs | 3D is enabled and the rotation key is applied. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe Application Success Rate | 100% |
| Keyframe Time Accuracy | < 1 frame offset |

### FR-COMPOSITOR-014: EffectCraft Camera Capability

**Description:** Creates a 3D camera in the active composition and applies camera keyframes from the animator manifest: zoom in/out and follow-track motion that mirrors a target layer's path.

#### Business Logic

- Creates a 3D camera at the start of the composition.
- Derives camera keys from the animator's camera keyframe entries (follow-track plus independent zoom).
- Animates `position`, `orientation/X`, `orientation/Y`, `orientation/Z`, and `zoom`.
- Follow-track: camera position keys mirror the target layer's position keys with the manifest's offset.
- Zoom keys are applied to the camera `zoom` property.
- Creates no camera when the manifest has no camera keyframes.

#### Edge Cases

- Keyframe times past `total_duration` are clamped.
- A follow-track target missing from the import mapping returns a domain error naming it.
- A zoom that would crop required content is clamped to the safe zone before applying.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICompositorEffectcraftCameraProtocol` |
| Method | `apply_camera` |
| Input | Layer mapping, camera keyframes, fps, total duration, safe-zone config. |
| Output | Updated `.ecproj` with a 3D camera layer and its keys. |
| EffectCraft Commands | `comp.addCamera`, `prop.toggleAnimation`, `prop.addKey`, `keys.move` |
| Error | `CompositorDomainError` naming the camera or keyframe issue. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Zoom-in over 60 frames | `apply_camera` runs | A camera exists with 2 zoom keys at start and end. |
| Follow-track camera targeting "hoodie" | `apply_camera` runs | Camera position keys mirror the hoodie's position keys. |
| No camera keyframes | `apply_camera` runs | No camera is created. |
| Follow-track target missing | `apply_camera` runs | Domain error naming the missing layer. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Camera Keyframe Success Rate | 100% |
| Camera Motion Smoothness | 100% (no duplicated or skipped keys) |

### Frame Pipeline Capabilities (legacy, retained until EffectCraft rendering is verified)

The FRs below describe the original frame-descriptor pipeline that streams `SceneFrame`s to the Rust renderer. They stay valid until the EffectCraft path above becomes the primary renderer.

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

`psd-compositor` exposes `CompositorContainer`, `CompositorOrchestrator` (`CompositorAggregate`), `CompositorCapability` (`ICompositorProtocol`), `CapabilitiesCompositorEffectcraftSetup`, `CapabilitiesCompositorEffectcraftImporter`, `CapabilitiesCompositorEffectcraftTimeline`, `CapabilitiesCompositorEffectcraftKeyframe`, `CapabilitiesCompositorEffectcraftCamera`, `CapabilitiesSoftwareRasterizer` (`IRasterizerProtocol`), `NoopSurfaceDigestProtocol` (`ISurfaceDigestProtocol`), `load_psd_root_layers`, `write_fx_clip_sidecar`, and `render_scene_software`.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Backlog | Implementation status and gaps | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
