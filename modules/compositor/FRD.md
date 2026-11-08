# FRD — PSD Timelapse Compositor

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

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

**Description:** The Interaction UI capability renders and maps cursor UI, drag pointer UI, and brush ring UI for the active animation action in the 9:16 video coordinate system.

#### Business Logic

- Cursor UI is visible during active drag actions.
- Brush UI is visible during active brush actions.
- Positions must use Canvas Mapping.
- Brush size must follow the active brush tool and target object geometry.
- Interaction UI must not render artwork or Photoshop shell pixels.
- No fade animation may replace the declared drag or brush behavior.

#### Edge Cases

- An action with no active frame produces an invisible transparent plane.
- Missing brush path data uses only the documented manifest directional fallback.
- A target with zero dimensions uses the configured minimum brush size (`BRUSH_MIN_RADIUS` = 8.0 px).

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Canvas Mapping, animator motion and brush data, layer bounds, action type (`DRAG` or `BRUSH`), frame index, output size, and interaction assets. |

| **Output** | A transparent per-frame interaction plane containing the cursor or brush UI, mapped position, tool size, action state, and visibility state. |

| Protocol | `IInteractionUICapability` |

| **Method** | `generate_interaction_ui` |

| **Event** | None |

| **Error** | Invalid action ranges, malformed animator keyframes (non-numeric or non-finite keyframe positions), unsupported action types, or missing required assets produce a capability-owned validation error before frame rendering. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| A drag action is active at frame index N | The capability renders frame N | The cursor UI is visible at the mapped drag position |

| A brush action is active at frame index N | The capability renders frame N | The brush ring UI is visible at the mapped brush position |

| No active frame for the action | The capability renders frame N | An invisible transparent plane is returned |

| Invalid action range is passed | The capability is called | A capability-owned validation error is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Frame Render Latency | < 50 ms |

| Validation Error Rate | 0% |

### FR-COMPOSITOR-002: Compositor Run Planning Capability

**Description:** The compositor reserves per-run texture and manifest directories, reads and validates both generated manifests, and archives them into the XDG run folder. Run planning is a pure filesystem capability; it never touches render artifacts or scene data.

#### Business Logic

- The run planning capability creates one set of per-run directories reserved exclusively for this pipeline run.
- Both scripting and animator manifests are read and validated before the run advances.
- Generated manifests are archived into the XDG run folder.
- The capability is a pure filesystem operation and must not mutate scene data or render artifacts.

#### Edge Cases

- A missing manifest file or a manifest that fails validation blocks the run.
- An invalid manifest raises a domain error naming the missing or invalid manifest.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | The source PSD path and the active run workspace directory. |

| **Output** | Reserved per-run paths, validated scripting and animator manifest values, and the archive location. |

| Protocol | `ICompositorRunPlanningProtocol` |

| **Method** | `reserve_run_paths`, `read_generated_manifests`, `archive_generated_manifests`, `validate_frame_timing` |

| **Event** | None |

| **Error** | Raise a domain error naming the missing or invalid manifest; the run is not advanced. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| Both manifests exist and are valid | `read_generated_manifests` is called | Manifest values are returned without error |

| A manifest is missing | `read_generated_manifests` is called | A domain error naming the missing manifest is raised |

| A manifest has an invalid key | `validate_frame_timing` is called | A `ValueError` naming the missing key is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Manifest Validation Error Rate | 0% |

### FR-COMPOSITOR-003: Compositor Scene Assembly Capability

**Description:** The compositor resolves shell geometry for an output size and assembles the static scene graph from extracted layers. Scene assembly is the boundary where static layout meets per-frame data; the graph is immutable once built.

#### Business Logic

- The layout resolution uses the target output size and the resolved Photoshop shell layout.
- The assembled scene graph is immutable after construction.
- The capability raises a domain error for output sizes that do not match the configured 9:16 ratio.

#### Edge Cases

- An output size that does not match the configured 9:16 ratio blocks scene assembly.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | The target output size and the resolved Photoshop shell layout. |

| **Output** | An immutable composited scene value object carrying the static layer graph. |

| Protocol | `ICompositorSceneAssemblyProtocol` |

| **Method** | `resolve_layout`, `assemble_scene` |

| **Event** | None |

| **Error** | Raise a domain error naming the mismatched dimension; the scene is not assembled. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| A valid 9:16 output size is passed | `assemble_scene` is called | An immutable `CompositedSceneVO` is returned |

| A non-9:16 output size is passed | `assemble_scene` is called | A domain error naming the mismatched dimension is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Scene Assembly Error Rate | 0% |

### FR-COMPOSITOR-004: Photoshop UI Capability

**Description:** The Photoshop UI capability renders the adaptive Photoshop shell around the document scene, including header, footer, left sidebar, right sidebar, document viewport, and Layers panel.

#### Business Logic

- Header, footer, sidebars, and icons must preserve their proportions.
- The document viewport must adapt to the output ratio and available Layers panel space.
- The Layers panel must display layers in the manifest-declared order from Scripting.
- The active layer state must follow the same action state as the current design plane.
- The viewport artwork area must remain transparent; the shell must not introduce a black matte.

#### Edge Cases

- Missing optional decorative assets use the documented neutral UI asset fallback without changing the viewport geometry.
- A layer without an active action remains listed but is not highlighted.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Canvas Mapping, Photoshop UI assets, output size, extracted layer metadata, manifest layer order, active layer identity, and frame index. |

| **Output** | A transparent Photoshop shell plane and document viewport geometry at the configured 9:16 resolution. |

| Protocol | `IPhotoshopUICapability` |

| **Method** | `generate_photoshop_ui` |

| **Event** | None |

| **Error** | Missing required shell assets, invalid output dimensions, invalid panel geometry, or inconsistent layer metadata produce a capability-owned UI validation error. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| All shell assets are present | `generate_photoshop_ui` is called | A transparent shell plane and viewport geometry are returned |

| An optional decorative asset is missing | `generate_photoshop_ui` is called | The neutral UI asset fallback is used without changing viewport geometry |

| A layer has no active action | `generate_photoshop_ui` is called | The layer is listed in the panel but not highlighted |

| A required shell asset is missing | `generate_photoshop_ui` is called | A capability-owned UI validation error is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Shell Render Latency | < 100 ms |

| UI Validation Error Rate | 0% |

### FR-COMPOSITOR-005: Design Mockup Capability

**Description:** The Design Mockup capability maps the extracted base/mockup and design layers into independent 2.5D scene planes and evaluates their motion, visibility, reveal, and clipping for each frame.

#### Business Logic

- Layer order is defined by the scripting manifest, which follows PSD bottom-to-top order.
- `DRAG` moves the full-alpha design from its declared start position to its native target.
- `BRUSH` reveals the design progressively using brush path, direction, pressure, and progress.
- A completed design remains visible unless the manifest says otherwise.
- Clipping begins only after the motion or reveal completes and progresses as a wipe against the base silhouette.
- The base silhouette, including its bottom edge, must not be cropped or clipped.
- Scene planes must preserve transparency and must not contain a black background.

#### Edge Cases

- An extracted layer with empty alpha remains a valid transparent plane but cannot become the base silhouette.
- A design that extends outside the fixture artwork is clipped only during the declared post-action clipping phase.
- A missing optional mask uses the base alpha when the manifest requests silhouette clipping.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Extracted PSD layer pixels, native layer bounds, Canvas Mapping, scripting manifest, animator manifest, frame index, texture workspace, and the manifest-declared layer order. |

| **Output** | Ordered independent scene planes following the manifest order, including native placement, motion transform, visibility, alpha, brush reveal mask, and clipping mask state. |

| Protocol | `IDesignMockupCapability` |

| **Method** | `generate_design_mockup` |

| **Event** | None |

| **Error** | Missing layer identity, invalid native bounds, malformed motion keyframes, invalid brush data, or an invalid clipping interval produces a capability-owned design-mockup error and prevents dependent projection for that frame. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| A valid layer set with a manifest is passed | `generate_design_mockup` is called | Ordered scene planes are returned in manifest order |

| A layer has no identity | `generate_design_mockup` is called | A capability-owned design-mockup error is raised |

| A malformed motion keyframe is present | `generate_design_mockup` is called | A capability-owned design-mockup error is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Plane Composition Determinism | 100% |

### FR-COMPOSITOR-006: Canvas Mapping Capability

**Description:** The Canvas Mapping capability creates the shared coordinate mapping consumed by Interaction UI, Photoshop UI, Design Mockup, and Camera Projection. Every other capability must use this mapping rather than defining a private coordinate formula.

#### Business Logic

- The default output is 1080×1920.
- Extracted layer bounds, not the PSD document canvas dimensions, define the scene bounds.
- Relative layer placement must remain stable when output dimensions change.
- Animator spatial data is provided as absolute Base Canvas Coordinates (pixels).
- Clip bounds must cover the scene without clipping the full base silhouette.

#### Edge Cases

- Empty extracted bounds, zero output dimensions, negative scene dimensions, or an invalid viewport leave the mapping invalid and block dependent capabilities.
- Non-default output sizes are supported when they retain a valid positive aspect ratio.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Output dimensions, extracted scene bounds, extracted scene origin, UI asset geometry, and the configured 9:16 output ratio. |

| **Output** | An immutable Canvas Mapping contract containing output size, scene size, scene origin, adaptive document viewport, UI scale, scene fit scale, scene-to-output conversion, output-to-scene conversion, animator keyframe delta conversion (Base Canvas pixels to scene delta), scene-to-world conversion, and design clip bounds. |

| Protocol | `ICanvasMappingCapability` |

| **Method** | `build_canvas_mapping` |

| **Event** | None |

| **Error** | Invalid dimensions, invalid scene origin, non-finite scale values, or failed coordinate round-trip validation produce a capability-owned mapping error before stage-2 execution. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| Valid output dimensions and scene bounds are provided | `build_canvas_mapping` is called | An immutable `CanvasMapping` is returned |

| Zero output dimensions are passed | `build_canvas_mapping` is called | A capability-owned mapping error is raised |

| A failed coordinate round-trip is detected | `build_canvas_mapping` is called | A capability-owned mapping error is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Coordinate Round-Trip Accuracy | 100% |

### FR-COMPOSITOR-007: Compositor Debug Protocol Capability

**Description:** The compositor exposes visual-debug composition operations for rendering a single transparent Photoshop UI shell frame and debug contact-sheet frames. Debug rendering is a visual aid only; it never mutates production render output.

#### Business Logic

- Debug rendering produces one transparent Photoshop UI shell frame and optional contact-sheet images.
- A frame index outside the manifest range produces a domain error.
- No debug frame is written when the frame index is out of range.

#### Edge Cases

- A frame index outside the manifest range.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | The PSD input path, an optional frame index, and an optional output directory. |

| **Output** | A rendered debug frame path or a contact-sheet image. |

| Protocol | `ICompositorDebugProtocol` |

| **Method** | `run_debug` |

| **Event** | None |

| **Error** | Raise a domain error naming the out-of-range frame; no debug frame is written. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| A valid frame index within the manifest range is passed | `run_debug` is called | A debug frame path is returned |

| A frame index outside the manifest range is passed | `run_debug` is called | A domain error naming the out-of-range frame is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Debug Render Error Rate | 0% |

### FR-COMPOSITOR-008: Compositor Frame Composition Capability

**Description:** The compositor assembles all mapped planes into one ordered scene-frame descriptor per frame. Plane composition is deterministic; the same inputs always yield the same frame descriptor.

#### Business Logic

- All mapped planes are assembled into one ordered scene-frame descriptor.
- The same inputs always produce the same frame descriptor.
- A frame index with no active plane produces a domain error.

#### Edge Cases

- A frame index that has no active plane.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, and the active frame index. |

| **Output** | One immutable scene frame carrying every visible plane, its transform, depth, and the frame index. |

| Protocol | `ICompositorFrameCompositionProtocol` |

| **Method** | `build_scene_frame` |

| **Event** | None |

| **Error** | Raise a domain error naming the missing plane; the frame is not composed. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| All planes are present for the frame index | `build_scene_frame` is called | An immutable `SceneFrame` is returned |

| No active plane exists for the frame index | `build_scene_frame` is called | A domain error naming the missing plane is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Frame Composition Determinism | 100% |

### FR-COMPOSITOR-009: Camera Projection Capability

**Description:** The Camera Projection capability assembles all mapped planes (Photoshop UI shell, Interaction UI overlays, Design Mockup artwork layers) and applies one deterministic perspective 3D camera to produce final frame descriptors for every frame.

#### Business Logic

- The same camera must affect the canvas, mockup, design layers, Photoshop UI, cursor, and brush planes simultaneously.
- Camera motion must be deterministic and free of random vibration or duplicated transforms.
- During a brush action the camera may follow the active brush target with a close-up.
- When the active action changes, the camera must transition to the next target.
- The camera must preserve the complete base artwork and required Photoshop shell regions in frame.
- No plane may be composited afterward in screen space to bypass the camera.

#### Edge Cases

- No active action uses the neutral scene target.
- A missing optional focus target falls back to the mapped scene center.
- A requested zoom that would crop required content is clamped to a safe camera state.
- Numerical bounds: `SAFE_ZONE_FIT_FACTOR` = 0.92, `SAFE_ZONE_MARGIN_PX` = 24, `SAFE_ZONE_MARGIN_RATIO` = 0.04, `DOCUMENT_SAFE_INSET_PX` = 12; camera projection margin default = 1.02.

#### Technical Specification

| Aspect | Detail |

|--------|--------|

| **Input** | Canvas Mapping, Interaction UI output, Photoshop UI output, Design Mockup output, frame index, action focus state, camera transition parameters, and output size. |

| **Output** | An immutable `SceneFrame` (produced by `CapabilitiesCompositorFrameComposition.build_scene_frame`) containing every visible plane, one CameraState, transforms, z-depth, output dimensions, and frame index. `SceneFrame` no longer carries `clip_bounds` (removed in X-T3; no production consumer). |

| Protocol | `ICameraProjectionCapability` |

| **Method** | `project_camera` |

| **Event** | None |

| **Error** | Invalid focal length, invalid near/far clip range, non-finite camera coordinates, or an incomplete stage-2 result produces a capability-owned projection error and blocks downstream rendering. |

#### Test

| Context | When Action | Then Observable Result |

|---------|-------------|------------------------|

| A brush action is active with a valid focus target | `project_camera` is called | The camera follows the active brush target with a close-up |

| No active action exists | `project_camera` is called | The neutral scene target is used |

| An invalid focal length is passed | `project_camera` is called | A capability-owned projection error is raised |

#### Metric

| Target Metric | Value |

|---------------|-------|

| Camera Determinism | 100% |

| Projection Error Rate | 0% |

## Public Interface

| Aspect | Detail |

|--------|--------|

| Agent | `CompositorOrchestrator` |

| Aggregate | `CompositorAggregate` |

| Method | `execute` |

| Request | `CompositorRequestVO` |

| Response | `CompositorResponseVO` |

## Reference

| Artifact | Purpose | Link |

|----------|---------|------|

| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |

| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |

| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |

| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
