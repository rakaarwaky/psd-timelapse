# FRD — PSD Timelapse Compositor

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Reference

- [Project PRD](../../PRD.md)
- [Renderer FRD](../renderer/FRD.md)
- [Shared FRD](../shared/FRD.md)
- [Scripting FRD](../scripting/FRD.md)
- [Animator FRD](../animator/FRD.md)
- [System FRD](../system/FRD.md)
- [Backlog](BACKLOG.md)

## System Overview

The PSD Timelapse Compositor converts one extracted PSD project into an immutable `Iterator[SceneFrame]` scene stream through a layered 2.5D scene pipeline. The compositor is controlled by one Agent Compositor Orchestrator. One pipeline run processes exactly one video, while independent subprocesses inside that run may execute concurrently when their dependencies allow it.

The scene contains independent planes for the Photoshop UI, extracted document canvas, mockup, design layers, cursor, and brush overlay. All planes use one shared Canvas Mapping result and are projected through one Camera Projection capability. Pixel rasterization and video encoding are owned by the Renderer module (`modules/renderer/`); the compositor never rasterizes pixels or invokes FFmpeg.

```text
One PSD input
     |
     v
Agent Compositor Orchestrator
     |
     v
Canvas Mapping
     |
     +------------------+------------------+
     |                  |                  |
     v                  v                  v
Interaction UI    Photoshop UI       Design Mockup
     +------------------+------------------+
                         |
                         v
                  Camera Projection
                         |
                         v
        immutable Iterator[SceneFrame] stream
                         |
                         v
              Renderer (modules/renderer)
```

The nine capabilities are the feature owners in the compositor: `CapabilitiesCanvasMapping`, `CapabilitiesInteractionUI`, `CapabilitiesPhotoshopUI`, `CapabilitiesDesignMockup`, `CapabilitiesCameraProjection`, `CapabilitiesCompositorRunPlanning`, `CapabilitiesCompositorSceneAssembly`, `CapabilitiesCompositorFrameComposition`, and `CapabilitiesDebugInspection` (the latter four introduced by the X-A4 split). The orchestrator owns coordination and dependency order; it does not duplicate capability responsibilities.

## Functional Requirements

### FR-COMPOSITOR-001: Interaction UI Capability

- **Description**: The Interaction UI capability renders and maps cursor UI, drag pointer UI, and brush ring UI for the active animation action in the 9:16 video coordinate system.
- **Input**: Canvas Mapping, animator motion and brush data, layer bounds, action type (`DRAG` or `BRUSH`), frame index, output size, and interaction assets.
- **Output**: A transparent per-frame interaction plane containing the cursor or brush UI, mapped position, tool size, action state, and visibility state.
- **Coordinate space**: Animator `motion_keyframes` x,y are absolute per-frame positions in **Base Canvas Coordinates (pixels)** — never normalized [0..1] fractions. The pixel→scene displacement (keyframe position minus manifest layer bounds center) is computed exclusively by the Canvas Mapping contract (`CanvasMapping.animator_keyframe_delta`), the same helper the Design Mockup capability consumes (PRD 2.4, coordinate ownership). This capability must not define a private coordinate formula.
- **Business Rules**: Cursor UI is visible during active drag actions. Brush UI is visible during active brush actions. Positions must use Canvas Mapping. Brush size must follow the active brush tool and target object geometry. Interaction UI must not render artwork or Photoshop shell pixels. No fade animation may replace the declared drag or brush behavior.
- **Edge Cases**: An action with no active frame produces an invisible transparent plane. Missing brush path data uses only the documented manifest directional fallback. A target with zero dimensions uses the configured minimum brush size (`BRUSH_MIN_RADIUS` = 8.0 px).
- **Error Handling**: Invalid action ranges, malformed animator keyframes (non-numeric or non-finite keyframe positions), unsupported action types, or missing required assets produce a capability-owned validation error before frame rendering.

### FR-COMPOSITOR-002: Compositor Run Planning Capability

- **Description**: The compositor reserves per-run texture and manifest directories, reads and validates both generated manifests, and archives them into the XDG run folder.
- **Input**: The source PSD path and the active run workspace directory.
- **Output**: Reserved per-run paths, validated scripting and animator manifest values, and the archive location.
- **Business Rules**: Run planning is a pure filesystem capability; it never touches render artifacts or scene data.
- **Edge Cases**: A missing manifest file or a manifest that fails validation.
- **Error Handling**: Raise a domain error naming the missing or invalid manifest; the run is not advanced.

### FR-COMPOSITOR-003: Compositor Scene Assembly Capability

- **Description**: The compositor resolves shell geometry for an output size and assembles the static scene graph from extracted layers.
- **Input**: The target output size and the resolved Photoshop shell layout.
- **Output**: An immutable composited scene value object carrying the static layer graph.
- **Business Rules**: Scene assembly is the boundary where static layout meets per-frame data; the graph is immutable once built.
- **Edge Cases**: An output size that does not match the configured 9:16 ratio.
- **Error Handling**: Raise a domain error naming the mismatched dimension; the scene is not assembled.

### FR-COMPOSITOR-004: Photoshop UI Capability

- **Description**: The Photoshop UI capability renders the adaptive Photoshop shell around the document scene, including header, footer, left sidebar, right sidebar, document viewport, and Layers panel.
- **Input**: Canvas Mapping, Photoshop UI assets, output size, extracted layer metadata, manifest layer order, active layer identity, and frame index.
- **Output**: A transparent Photoshop shell plane and document viewport geometry at the configured 9:16 resolution.
- **Business Rules**: Header, footer, sidebars, and icons must preserve their proportions. The document viewport must adapt to the output ratio and available Layers panel space. The Layers panel must display layers in the manifest-declared order from Scripting. The active layer state must follow the same action state as the current design plane. The viewport artwork area must remain transparent; the shell must not introduce a black matte.
- **Edge Cases**: Missing optional decorative assets use the documented neutral UI asset fallback without changing the viewport geometry. A layer without an active action remains listed but is not highlighted.
- **Error Handling**: Missing required shell assets, invalid output dimensions, invalid panel geometry, or inconsistent layer metadata produce a capability-owned UI validation error.

### FR-COMPOSITOR-005: Design Mockup Capability

- **Description**: The Design Mockup capability maps the extracted base/mockup and design layers into independent 2.5D scene planes and evaluates their motion, visibility, reveal, and clipping for each frame.
- **Input**: Extracted PSD layer pixels, native layer bounds, Canvas Mapping, scripting manifest, animator manifest, frame index, texture workspace, and the manifest-declared layer order.
- **Output**: Ordered independent scene planes following the manifest order, including native placement, motion transform, visibility, alpha, brush reveal mask, and clipping mask state.
- **Business Rules**: Layer order is defined by the scripting manifest, which follows PSD bottom-to-top order. `DRAG` moves the full-alpha design from its declared start position to its native target. `BRUSH` reveals the design progressively using brush path, direction, pressure, and progress. A completed design remains visible unless the manifest says otherwise. Clipping begins only after the motion or reveal completes and progresses as a wipe against the base silhouette. The base silhouette, including its bottom edge, must not be cropped or clipped. Scene planes must preserve transparency and must not contain a black background.
- **Edge Cases**: An extracted layer with empty alpha remains a valid transparent plane but cannot become the base silhouette. A design that extends outside the fixture artwork is clipped only during the declared post-action clipping phase. A missing optional mask uses the base alpha when the manifest requests silhouette clipping.
- **Error Handling**: Missing layer identity, invalid native bounds, malformed motion keyframes, invalid brush data, or an invalid clipping interval produces a capability-owned design-mockup error and prevents dependent projection for that frame.

### FR-COMPOSITOR-006: Canvas Mapping Capability

- **Description**: The Canvas Mapping capability creates the shared coordinate mapping consumed by Interaction UI, Photoshop UI, Design Mockup, and Camera Projection.
- **Input**: Output dimensions, extracted scene bounds, extracted scene origin, UI asset geometry, and the configured 9:16 output ratio.
- **Output**: An immutable Canvas Mapping contract containing output size, scene size, scene origin, adaptive document viewport, UI scale, scene fit scale, scene-to-output conversion, output-to-scene conversion, animator keyframe delta conversion (Base Canvas pixels to scene delta), scene-to-world conversion, and design clip bounds.
- **Business Rules**: The default output is 1080×1920. Extracted layer bounds, not the PSD document canvas dimensions, define the scene bounds. Every other capability must use this mapping rather than defining a private coordinate formula. Relative layer placement must remain stable when output dimensions change. Animator spatial data is provided as absolute Base Canvas Coordinates (pixels); see FR-001 Coordinate space and the Canvas Mapping keyframe-delta operation. Clip bounds must cover the scene without clipping the full base silhouette.
- **Edge Cases**: Empty extracted bounds, zero output dimensions, negative scene dimensions, or an invalid viewport leave the mapping invalid and block dependent capabilities. Non-default output sizes are supported when they retain a valid positive aspect ratio.
- **Error Handling**: Invalid dimensions, invalid scene origin, non-finite scale values, or failed coordinate round-trip validation produce a capability-owned mapping error before stage-2 execution.

### FR-COMPOSITOR-007: Compositor Debug Protocol Capability

- **Description**: The compositor exposes visual-debug composition operations for rendering a single transparent Photoshop UI shell frame and debug contact-sheet frames.
- **Input**: The PSD input path, an optional frame index, and an optional output directory.
- **Output**: A rendered debug frame path or a contact-sheet image.
- **Business Rules**: Debug rendering is a visual aid only; it never mutates production render output.
- **Edge Cases**: A frame index outside the manifest range.
- **Error Handling**: Raise a domain error naming the out-of-range frame; no debug frame is written.

### FR-COMPOSITOR-008: Compositor Frame Composition Capability

- **Description**: The compositor assembles all mapped planes into one ordered scene-frame descriptor per frame.
- **Input**: Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, and the active frame index.
- **Output**: One immutable scene frame carrying every visible plane, its transform, depth, and the frame index.
- **Business Rules**: Plane composition is deterministic; the same inputs always yield the same frame descriptor.
- **Edge Cases**: A frame index that has no active plane.
- **Error Handling**: Raise a domain error naming the missing plane; the frame is not composed.

### FR-COMPOSITOR-009: Camera Projection Capability

- **Description**: The Camera Projection capability assembles all mapped planes (Photoshop UI shell, Interaction UI overlays, Design Mockup artwork layers) and applies one deterministic perspective 3D camera to produce final frame descriptors for every frame.
- **Input**: Canvas Mapping, Interaction UI output, Photoshop UI output, Design Mockup output, frame index, action focus state, camera transition parameters, and output size.
- **Output**: An immutable `SceneFrame` (produced by `CapabilitiesCompositorFrameComposition.build_scene_frame`) containing every visible plane, one CameraState, transforms, z-depth, output dimensions, and frame index. `SceneFrame` no longer carries `clip_bounds` (removed in X-T3; no production consumer).
- **Business Rules**: The same camera must affect the canvas, mockup, design layers, Photoshop UI, cursor, and brush planes simultaneously. Camera motion must be deterministic and free of random vibration or duplicated transforms. During a brush action it may follow the active brush target with a close-up; when the active action changes it must transition to the next target. The camera must preserve the complete base artwork and required Photoshop shell regions in frame. No plane may be composited afterward in screen space to bypass the camera.
- **Edge Cases**: No active action uses the neutral scene target. A missing optional focus target falls back to the mapped scene center. A requested zoom that would crop required content is clamped to a safe camera state. Numerical bounds: `SAFE_ZONE_FIT_FACTOR` = 0.92, `SAFE_ZONE_MARGIN_PX` = 24, `SAFE_ZONE_MARGIN_RATIO` = 0.04, `DOCUMENT_SAFE_INSET_PX` = 12; camera projection margin default = 1.02.
- **Error Handling**: Invalid focal length, invalid near/far clip range, non-finite camera coordinates, or an incomplete stage-2 result produces a capability-owned projection error and blocks downstream rendering.

## API Contract

Aggregate operations (consumed by the System controller):

| Operation       | Owner                   | Input                                   | Output                            | Description                                                    |
| --------------- | ----------------------- | --------------------------------------- | --------------------------------- | -------------------------------------------------------------- |
| `prepare_scene` | `CompositorOrchestrator` | One PSD input path and workspace directory | Immutable `CompositedSceneVO`    | Load PSD, plan manifests, resolve mappings/planes/camera trajectory. |
| `iter_frames`   | `CompositorOrchestrator` | One `CompositedSceneVO`                 | Immutable `Iterator[SceneFrame]`  | Yield final frame descriptors on demand, in monotonic order.   |

Capability operations (real implementations):

| Operation                   | Owner                                                        | Input                                                    | Output                                  | Description                                            |
| --------------------------- | ------------------------------------------------------------ | -------------------------------------------------------- | --------------------------------------- | ------------------------------------------------------ |
| `build_canvas_mapping`      | `CapabilitiesCanvasMapping`                                  | Output size and extracted scene bounds                   | Canvas Mapping                          | Establish the shared coordinate system.                |
| `generate_interaction_ui`   | `CapabilitiesInteractionUI`                                  | Canvas Mapping, animator action data, frame index        | Transparent interaction plane (PNG)     | Render cursor or brush UI and determine visibility.    |
| `generate_photoshop_ui`     | `CapabilitiesPhotoshopUI`                                    | Canvas Mapping, UI assets, layer metadata                | Transparent Photoshop UI plane (Image)  | Render adaptive shell and Layers panel.                |
| `generate_design_mockup`    | `CapabilitiesDesignMockup`                                   | Extracted layers, manifests, Canvas Mapping, frame index | Ordered scene planes                    | Map motion, visibility, reveal, and clipping.          |
| `build_scene_frame`         | `CapabilitiesCompositorFrameComposition`                      | Stage-2 plane outputs and camera state                   | SceneFrame                              | Assemble all mapped planes into one immutable frame.   |
| `reserve_run_paths`         | `CapabilitiesCompositorRunPlanning`                           | Source path and work directory                           | CompositorRunPathsVO                    | Reserve per-run texture and manifest directories.      |
| `read_generated_manifests`  | `CapabilitiesCompositorRunPlanning`                           | CompositorRunPathsVO                                     | CompositorManifestsVO                   | Read and validate both generated manifests.            |
| `archive_generated_manifests` | `CapabilitiesCompositorRunPlanning`                         | CompositorRunPathsVO                                     | None                                    | Move manifests into the run's XDG archive folder.      |
| `validate_frame_timing`     | `CapabilitiesCompositorRunPlanning`                           | CompositorManifestsVO                                    | CompositorTimingVO                      | Assert frame timing consistency.                       |
| `resolve_layout`            | `CapabilitiesCompositorSceneAssembly`                         | Output size                                              | PhotoshopShellLayout                    | Resolve shell geometry for the output.                 |
| `assemble_scene`            | `CapabilitiesCompositorSceneAssembly`                         | Resolved layout and extracted layers                     | CompositedSceneVO                       | Build the static scene graph.                          |

Out of scope: pixel rasterization, GPU context management, texture VRAM management, and FFmpeg encoding belong to the Renderer module (`modules/renderer/FRD.md`).

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## Non-functional Requirements (Detailed)

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

Verification state for these scenarios lives in [BACKLOG.md](BACKLOG.md).

- Canvas Mapping round-trips representative scene and output points within tolerance.
- Interaction UI shows the cursor during `DRAG`, the brush ring during `BRUSH`, and hides both outside their action ranges.
- Photoshop UI renders proportional header, footer, sidebars, document viewport, and Layers panel at 1080×1920.
- Design Mockup preserves manifest-declared order from Scripting, not a hardcoded fixture order.
- The bottom-most PSD layer is treated as the base plane; upper layers follow in file order.
- Brush reveal is progressive and follows the selected object-oriented direction.
- Clipping starts after motion or reveal completion and appears as a wipe rather than a flicker.
- Camera translation and zoom affect UI and artwork together without jitter.
- `iter_frames` yields `SceneFrame` objects with monotonically increasing indices and no GPU dependencies.
- One orchestrator run rejects a concurrent second video.

## Assumptions & Constraints

- One pipeline run receives exactly one PSD input.
- The output ratio is 9:16 and the default output is 1080×1920 at 30 FPS.
- The extracted PSD layer set contains one mockup and independent design layers; the compositor does not flatten them before scene assembly.
- Animation types in this feature are limited to `DRAG` and `BRUSH`.
- The Agent Orchestrator coordinates capabilities but does not replace their contracts or implement duplicate scene logic.
- The Compositor depends on neither ModernGL/EGL nor FFmpeg; those belong exclusively to the Renderer module.

## Glossary

- **Capability**: A single owned feature responsibility with one implementation boundary and one contract protocol.
- **Scene plane**: An independent textured layer positioned in the 2.5D compositing scene.
- **Canvas Mapping**: The shared conversion between extracted scene, output pixels, animator coordinates, and camera world coordinates.
- **SceneFrame**: The complete set of visible scene planes and one camera state for one frame.
- **CompositedSceneVO**: The immutable run-static scene description (mappings, planes, timeline metadata) consumed by `iter_frames`.
- **DRAG**: Full-alpha layer motion from a declared start position to the native target anchor.
- **BRUSH**: Progressive organic reveal driven by brush path, direction, pressure, and progress.
- **NONE**: Static layer with no animation; remains visible throughout the timeline (base/mockup layer).
- **Clipping wipe**: The post-action progressive transition that clips a design to the mockup silhouette.
