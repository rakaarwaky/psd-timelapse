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
| Description | The Interaction UI capability renders and maps cursor UI, drag pointer UI, and brush ring UI for the active animation action in the 9:16 video coordinate system. |
| Business Rules | Cursor UI is visible during active drag actions. Brush UI is visible during active brush actions. Positions must use Canvas Mapping. Brush size must follow the active brush tool and target object geometry. Interaction UI must not render artwork or Photoshop shell pixels. No fade animation may replace the declared drag or brush behavior. |
| Edge Cases | An action with no active frame produces an invisible transparent plane. Missing brush path data uses only the documented manifest directional fallback. A target with zero dimensions uses the configured minimum brush size (`BRUSH_MIN_RADIUS` = 8.0 px). |
| Capability | CapabilitiesInteractionUI |
| Protocol | `IInteractionUICapability` |
| Method | `generate_interaction_ui` |
| Input | Canvas Mapping, animator motion and brush data, layer bounds, action type (`DRAG` or `BRUSH`), frame index, output size, and interaction assets. |
| Output | A transparent per-frame interaction plane containing the cursor or brush UI, mapped position, tool size, action state, and visibility state. |
| Error | Invalid action ranges, malformed animator keyframes (non-numeric or non-finite keyframe positions), unsupported action types, or missing required assets produce a capability-owned validation error before frame rendering. |
| Event | None |
| Test | A drag action active at frame N renders cursor UI at mapped drag position; brush action active at frame N renders brush ring UI at mapped brush position; no active frame returns invisible transparent plane |
| Metric | Frame Render Latency < 50 ms; Validation Error Rate 0% |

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
| Description | The compositor reserves per-run texture and manifest directories, reads and validates both generated manifests, and archives them into the XDG run folder. Run planning is a pure filesystem capability; it never touches render artifacts or scene data. |
| Business Rules | The run planning capability creates one set of per-run directories reserved exclusively for this pipeline run. Both scripting and animator manifests are read and validated before the run advances. Generated manifests are archived into the XDG run folder. The capability is a pure filesystem operation and must not mutate scene data or render artifacts. |
| Edge Cases | A missing manifest file or a manifest that fails validation blocks the run. An invalid manifest raises a domain error naming the missing or invalid manifest. |
| Capability | CapabilitiesCompositorRunPlanning |
| Protocol | `ICompositorRunPlanningProtocol` |
| Method | `reserve_run_paths`, `read_generated_manifests`, `archive_generated_manifests`, `validate_frame_timing` |
| Input | The source PSD path and the active run workspace directory. |
| Output | Reserved per-run paths, validated scripting and animator manifest values, and the archive location. |
| Error | Raise a domain error naming the missing or invalid manifest; the run is not advanced. |
| Event | None |
| Test | `read_generated_manifests` on both valid manifests returns values without error; missing manifest raises domain error naming it; `validate_frame_timing` on invalid key raises `ValueError` naming missing key |
| Metric | Manifest Validation Error Rate 0% |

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
| Description | The compositor resolves shell geometry for an output size and assembles the static scene graph from extracted layers. Scene assembly is the boundary where static layout meets per-frame data; the graph is immutable once built. |
| Business Rules | The layout resolution uses the target output size and the resolved Photoshop shell layout. The assembled scene graph is immutable after construction. The capability raises a domain error for output sizes that do not match the configured 9:16 ratio. |
| Edge Cases | An output size that does not match the configured 9:16 ratio blocks scene assembly. |
| Capability | CapabilitiesCompositorSceneAssembly |
| Protocol | `ICompositorSceneAssemblyProtocol` |
| Method | `resolve_layout`, `assemble_scene` |
| Input | The target output size and the resolved Photoshop shell layout. |
| Output | An immutable composited scene value object carrying the static layer graph. |
| Error | Raise a domain error naming the mismatched dimension; the scene is not assembled. |
| Event | None |
| Test | A valid 9:16 output size returns an immutable `CompositedSceneVO`; a non-9:16 output size raises a domain error naming the mismatched dimension |
| Metric | Scene Assembly Error Rate 0% |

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
| Description | The Photoshop UI capability renders the adaptive Photoshop shell around the document scene, including header, footer, left sidebar, right sidebar, document viewport, and Layers panel. |
| Business Rules | Header, footer, sidebars, and icons must preserve their proportions. The document viewport must adapt to the output ratio and available Layers panel space. The Layers panel must display layers in the manifest-declared order from Scripting. The active layer state must follow the same action state as the current design plane. The viewport artwork area must remain transparent; the shell must not introduce a black matte. |
| Edge Cases | Missing optional decorative assets use the documented neutral UI asset fallback without changing the viewport geometry. A layer without an active action remains listed but is not highlighted. |
| Capability | CapabilitiesPhotoshopUI |
| Protocol | `IPhotoshopUICapability` |
| Method | `generate_photoshop_ui` |
| Input | Canvas Mapping, Photoshop UI assets, output size, extracted layer metadata, manifest layer order, active layer identity, and frame index. |
| Output | A transparent Photoshop shell plane and document viewport geometry at the configured 9:16 resolution. |
| Error | Missing required shell assets, invalid output dimensions, invalid panel geometry, or inconsistent layer metadata produce a capability-owned UI validation error. |
| Event | None |
| Test | All shell assets present returns transparent shell plane and viewport geometry; missing optional decorative asset uses neutral UI fallback without changing viewport geometry; layer with no active action listed but not highlighted; missing required shell asset raises UI validation error |
| Metric | Shell Render Latency < 100 ms; UI Validation Error Rate 0% |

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
| Description | The Design Mockup capability maps the extracted base/mockup and design layers into independent 2.5D scene planes and evaluates their motion, visibility, reveal, and clipping for each frame. |
| Business Rules | Layer order is defined by the scripting manifest, which follows PSD bottom-to-top order. `DRAG` moves the full-alpha design from its declared start position to its native target. `BRUSH` reveals the design progressively using brush path, direction, pressure, and progress. A completed design remains visible unless the manifest says otherwise. Clipping begins only after the motion or reveal completes and progresses as a wipe against the base silhouette. The base silhouette, including its bottom edge, must not be cropped or clipped. Scene planes must preserve transparency and must not contain a black background. |
| Edge Cases | An extracted layer with empty alpha remains a valid transparent plane but cannot become the base silhouette. A design that extends outside the fixture artwork is clipped only during the declared post-action clipping phase. A missing optional mask uses the base alpha when the manifest requests silhouette clipping. |
| Capability | CapabilitiesDesignMockup |
| Protocol | `IDesignMockupCapability` |
| Method | `generate_design_mockup` |
| Input | Extracted PSD layer pixels, native layer bounds, Canvas Mapping, scripting manifest, animator manifest, frame index, texture workspace, and the manifest-declared layer order. |
| Output | Ordered independent scene planes following the manifest order, including native placement, motion transform, visibility, alpha, brush reveal mask, and clipping mask state. |
| Error | Missing layer identity, invalid native bounds, malformed motion keyframes, invalid brush data, or an invalid clipping interval produces a capability-owned design-mockup error and prevents dependent projection for that frame. |
| Event | None |
| Test | `generate_design_mockup` on valid layer set returns ordered scene planes in manifest order; layer with no identity raises design-mockup error; malformed motion keyframe raises design-mockup error |
| Metric | Plane Composition Determinism 100% |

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
| Description | The Canvas Mapping capability creates the shared coordinate mapping consumed by Interaction UI, Photoshop UI, Design Mockup, and Camera Projection. Every other capability must use this mapping rather than defining a private coordinate formula. |
| Business Rules | The default output is 1080×1920. Extracted layer bounds, not the PSD document canvas dimensions, define the scene bounds. Relative layer placement must remain stable when output dimensions change. Animator spatial data is provided as absolute Base Canvas Coordinates (pixels). Clip bounds must cover the scene without clipping the full base silhouette. |
| Edge Cases | Empty extracted bounds, zero output dimensions, negative scene dimensions, or an invalid viewport leave the mapping invalid and block dependent capabilities. Non-default output sizes are supported when they retain a valid positive aspect ratio. |
| Capability | CapabilitiesCanvasMapping |
| Protocol | `ICanvasMappingCapability` |
| Method | `build_canvas_mapping` |
| Input | Output dimensions, extracted scene bounds, extracted scene origin, UI asset geometry, and the configured 9:16 output ratio. |
| Output | An immutable Canvas Mapping contract containing output size, scene size, scene origin, adaptive document viewport, UI scale, scene fit scale, scene-to-output conversion, output-to-scene conversion, animator keyframe delta conversion (Base Canvas pixels to scene delta), scene-to-world conversion, and design clip bounds. |
| Error | Invalid dimensions, invalid scene origin, non-finite scale values, or failed coordinate round-trip validation produce a capability-owned mapping error before stage-2 execution. |
| Event | None |
| Test | Valid output dimensions and scene bounds returns immutable `CanvasMapping`; zero output dimensions raises mapping error; failed coordinate round-trip raises mapping error |
| Metric | Coordinate Round-Trip Accuracy 100% |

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
| Description | The compositor exposes visual-debug composition operations for rendering a single transparent Photoshop UI shell frame and debug contact-sheet frames. Debug rendering is a visual aid only; it never mutates production render output. |
| Business Rules | Debug rendering produces one transparent Photoshop UI shell frame and optional contact-sheet images. A frame index outside the manifest range produces a domain error. No debug frame is written when the frame index is out of range. |
| Edge Cases | A frame index outside the manifest range. |
| Capability | CapabilitiesDebugInspection |
| Protocol | `ICompositorDebugProtocol` |
| Method | `run_debug` |
| Input | The PSD input path, an optional frame index, and an optional output directory. |
| Output | A rendered debug frame path or a contact-sheet image. |
| Error | Raise a domain error naming the out-of-range frame; no debug frame is written. |
| Event | None |
| Test | `run_debug` on valid frame index within manifest range returns debug frame path; frame index outside manifest range raises domain error naming out-of-range frame |
| Metric | Debug Render Error Rate 0% |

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
| Description | The compositor assembles all mapped planes into one ordered scene-frame descriptor per frame. Plane composition is deterministic; the same inputs always yield the same frame descriptor. |
| Business Rules | All mapped planes are assembled into one ordered scene-frame descriptor. The same inputs always produce the same frame descriptor. A frame index with no active plane produces a domain error. |
| Edge Cases | A frame index that has no active plane. |
| Capability | CapabilitiesCompositorFrameComposition |
| Protocol | `ICompositorFrameCompositionProtocol` |
| Method | `build_scene_frame` |
| Input | Canvas Mapping, Interaction UI, Photoshop UI, Design Mockup, and the active frame index. |
| Output | One immutable scene frame carrying every visible plane, its transform, depth, and the frame index. |
| Error | Raise a domain error naming the missing plane; the frame is not composed. |
| Event | None |
| Test | `build_scene_frame` with all planes present returns immutable `SceneFrame`; no active plane raises domain error naming missing plane |
| Metric | Frame Composition Determinism 100% |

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
| Description | The Camera Projection capability assembles all mapped planes (Photoshop UI shell, Interaction UI overlays, Design Mockup artwork layers) and applies one deterministic perspective 3D camera to produce final frame descriptors for every frame. |
| Business Rules | The same camera must affect the canvas, mockup, design layers, Photoshop UI, cursor, and brush planes simultaneously. Camera motion must be deterministic and free of random vibration or duplicated transforms. During a brush action the camera may follow the active brush target with a close-up. When the active action changes, the camera must transition to the next target. The camera must preserve the complete base artwork and required Photoshop shell regions in frame. No plane may be composited afterward in screen space to bypass the camera. |
| Edge Cases | No active action uses the neutral scene target. A missing optional focus target falls back to the mapped scene center. A requested zoom that would crop required content is clamped to a safe camera state. Numerical bounds: `SAFE_ZONE_FIT_FACTOR` = 0.92, `SAFE_ZONE_MARGIN_PX` = 24, `SAFE_ZONE_MARGIN_RATIO` = 0.04, `DOCUMENT_SAFE_INSET_PX` = 12; camera projection margin default = 1.02. |
| Capability | CapabilitiesCameraProjection |
| Protocol | `ICameraProjectionCapability` |
| Method | `project_camera` |
| Input | Canvas Mapping, Interaction UI output, Photoshop UI output, Design Mockup output, frame index, action focus state, camera transition parameters, and output size. |
| Output | An immutable `SceneFrame` (produced by `CapabilitiesCompositorFrameComposition.build_scene_frame`) containing every visible plane, one CameraState, transforms, z-depth, output dimensions, and frame index. `SceneFrame` no longer carries `clip_bounds` (removed in X-T3; no production consumer). |
| Error | Invalid focal length, invalid near/far clip range, non-finite camera coordinates, or an incomplete stage-2 result produces a capability-owned projection error and blocks downstream rendering. |
| Event | None |
| Test | `project_camera` on brush action with valid focus target follows the brush target with close-up; no active action uses neutral scene target; invalid focal length raises projection error |
| Metric | Camera Determinism 100%; Projection Error Rate 0% |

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
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
