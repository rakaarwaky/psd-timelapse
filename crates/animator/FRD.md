# FRD — Animator

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Animator crate (`psd-animator`, L2 composition root) reads the `ScriptingManifest` produced by `psd-scripting` (L1), derives deterministic layer and camera animation tracks, and writes the `AnimatorManifestVO` JSON file consumed by `psd-compositor`.

The crate generates motion, brush, and drag keyframes from PSD-native geometry. It also owns canvas mapping and camera projection calculations needed to produce compositor-ready coordinates and camera keyframes. The animator manifest is the handoff contract: it contains the complete layer and camera keyframes needed by the compositor to apply the animation to EffectCraft. The `silk_ease` and `natural_arc` curves are exposed as crate-level functions for internal and downstream use.

**Ownership:** canvas mapping and camera projection are implemented in `psd-animator` (`capabilities_animator_canvas_mapping`, `capabilities_animator_camera_projection`, `utility_animator_camera_projection`). The compositor depends on these through thin adapters (`capabilities_canvas_mapping`, `capabilities_camera_projection`) that delegate to the animator crates and only map errors. The compositor's older duplicated VO definitions and camera math were removed (move-not-copy, AES305).

`AnimatorOrchestrator` is the single production agent entrypoint. `AnimatorContainer` wires `AnimatorCapability`, `BrushPathAnimator`, `DragPathAnimator`, and `ManifestWriter` into `AnimatorOrchestrator` for default composition, while L3 composition roots may inject custom protocols via `build_animator_orchestrator(...)`.

```text
ScriptingManifest → AnimatorOrchestrator::execute()
                 → read → calculate → write → AnimatorManifestVO JSON
```

## Functional Requirements

### FR-ANIMATOR-001: Read and parse a scripting manifest

**Description:** The crate shall read a `ScriptingManifest` JSON file, validate its schema, and expose the typed layer metadata required to calculate keyframes.

#### Business Logic

- A missing or malformed manifest must stop the pipeline with `AnimatorManifestError`.
- The crate shall not silently substitute a different manifest.

#### Edge Cases

- Missing input file.
- Malformed JSON (truncated, wrong type for a field).
- `layers` key absent or not a list.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IManifestWriterProtocol` |
| Method | `read_scripting_manifest` |
| Input | File path to a `ScriptingManifest` JSON. |
| Output | Typed `ScriptingManifest` struct. |
| Error | Return `AnimatorManifestError` with a descriptive message on missing or malformed input. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-001 | Read valid and malformed scripting manifests | Valid manifest deserializes; malformed manifest raises `AnimatorManifestError` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Schema validation coverage | 100% of required fields verified on fixtures |

### FR-ANIMATOR-002: Generate brush reveal keyframes

**Description:** For layers with `animation_type = "brush"`, the crate shall generate motion + brush keyframe pairs, sweeping along the longest layer axis with `silk_ease` progress and a perpendicular stroke wobble (AN-17). A lead-in frame is emitted when the reveal starts past frame 0.

#### Business Logic

- The sweep axis is horizontal when `width >= height`, vertical otherwise.
- Wobble amplitude is `max(width, height) * BRUSH_WOBBLE_RATIO`.
- Brush pressure is monotonic from 0 to 1 over the reveal window.
- Non-finite or zero-dimension bounds produce `BrushPathError`.

#### Edge Cases

- Non-finite bound values (NaN, inf).
- Zero-dimension bounds (`width <= 0` or `height <= 0`).
- Reveal window starting at frame 0 (no lead-in frame emitted).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimateBrushProtocol` |
| Method | `generate_brush_path` |
| Input | Layer bounds and reveal window. |
| Output | Motion keyframes and brush keyframes for one layer. |
| Error | Return `BrushPathError` on non-finite or zero-dimension bounds. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-002 | Generate brush paths for valid, non-finite, and zero-dimension bounds | Valid path produces monotonic motion; invalid bounds produce `BrushPathError` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` brush layers |

### FR-ANIMATOR-003: Generate drag reveal keyframes

**Description:** For layers with `animation_type = "drag"`, the crate shall generate motion + drag keyframe pairs, starting from a source edge and traveling to layer bounds with a minimum-jerk quintic travel and one-lobe sine overshoot settlement. A lead-in frame is emitted when the reveal starts past frame 0.

#### Business Logic

- Arc strength is `min(PATH_MARGIN / 2, distance * DRAG_ARC_DISTANCE_RATIO)` for left/right sources.
- Off-screen margin is `max(DRAG_OFFSCREEN_MIN_DISTANCE, bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR, bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR)`.
- Invalid bounds fall back to a sanitized linear path.

#### Edge Cases

- Non-finite bound values (falls back to sanitized linear path).
- Reveal window starting at frame 0 (no lead-in frame emitted).
- `center` source direction (linear path, no arc).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDragPathGeneratorProtocol` |
| Method | `generate_drag_path` |
| Input | Source direction, target bounds, and reveal window. |
| Output | Motion keyframes and drag keyframes for one layer. |
| Error | None (invalid bounds use sanitized linear fallback). |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-003 | Generate drag paths for all 9 source directions with valid and invalid bounds | Valid paths are smooth; invalid bounds fall back to linear |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Keyframe parity | 100% match on `fixtures/*.psd` drag layers |

### FR-ANIMATOR-004: Write the animator manifest

**Description:** The crate shall serialize the `AnimatorManifestVO` to JSON (2-space indent, matching Python `AnimatorManifestVO.to_json()`) and write it to the resolved output path.

#### Business Logic

- Output path resolution: explicit file path → write there; directory path → `animator-manifest-{psd_stem}.json` inside it; no path → XDG directory or timestamp-based file name.
- Parent directories are created as needed.

#### Edge Cases

- Output path is a directory (file name is appended).
- Output path is an explicit file (written directly).
- No output path and no PSD path (timestamp-based file name).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IManifestWriterProtocol` |
| Method | `create_animator_manifest` |
| Input | Animator manifest, optional output path, optional PSD path, optional timestamp. |
| Output | File path to the written JSON file. |
| Error | Return `AnimatorManifestError` on serialization or write failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-004 | Write manifests to directory, explicit file, and XDG default paths | All three paths produce valid JSON; schema matches Python output |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Manifest JSON parity | 100% schema and value parity on `fixtures/*.psd` |

### FR-ANIMATOR-005: Expose path easing curves

**Description:** The crate shall expose deterministic path easing functions as crate-level public APIs so downstream capability crates can import them directly. These curves model the natural silk-thread reveal easing and the asymmetric arc deflection used by brush and drag paths.

#### Business Logic

- The silk easing maps linear progress through a cubic bezier curve clamped to `[0.0, 1.0]`.
- The natural arc function computes asymmetric deflection amplitude along flight progress.

#### Edge Cases

- Progress outside `[0.0, 1.0]` (clamped).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IAnimateBrushProtocol` |
| Method | `silk_ease` |
| Input | Linear progress value in `[0.0, 1.0]`. |
| Output | Eased progress value in `[0.0, 1.0]`. |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-ANIMATOR-005 | Evaluate easing at 0.0, 0.5, and 1.0 | Returns approximately 0.0, 0.8004, and 1.0 respectively |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Easing parity | Within 1e-3 of Python reference values |

### FR-ANIMATOR-006: Build shared canvas mapping

**Description:** The Animator shall map PSD-native scene coordinates into the target output canvas and provide one deterministic mapping for layer, cursor, brush, and camera calculations.

#### Business Logic

- Build a `CanvasMapping` from output dimensions, scene dimensions and origin, and an optional document rectangle.
- Use the configured output size; the EffectCraft compositor target defaults to vertical 1080×1920.
- Compute scene-fit scale and coordinate conversions once per composition so every generated track uses the same mapping.
- Clamp invalid or non-positive output dimensions to a safe 1×1 mapping, preserving the current behavior of `CapabilitiesCanvasMapping`.

#### Edge Cases

- Missing document rectangle defaults to the full output canvas.
- Zero-sized scene dimensions use a minimum divisor of one for scale calculations.
- Invalid output dimensions produce the safe fallback mapping and do not panic.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICanvasMappingProtocol` |
| Method | `build_canvas_mapping` |
| Input | Output size, scene size, scene origin, optional document rectangle. |
| Output | A shared `CanvasMapping` with coordinate conversion and scene-fit data. |
| Error | None; invalid output dimensions use the safe fallback. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| 1080×1920 output with valid scene bounds | Build mapping | Mapping retains output/scene bounds and computes a positive fit scale. |
| Missing document rectangle | Build mapping | Document rectangle covers the full output. |
| Zero output dimension | Build mapping | Safe 1×1 output mapping is returned. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Coordinate Mapping Determinism | 100% for equal inputs |

#### Status

**Done** — implemented in `capabilities_animator_canvas_mapping.rs`; VOs in `taxonomy_animator_canvas_vo.rs`. Acceptance tests verify determinism and safe fallback.

### FR-ANIMATOR-007: Project camera motion

**Description:** The Animator shall calculate camera projection and per-frame camera state from layer motion, framing configuration, and camera keyframes, then serialize the camera track into the animator manifest for the compositor to apply in EffectCraft.

#### Business Logic

- Build a scene-scoped camera timeline from the scripting manifest and reuse it while calculating frame samples.
- Derive camera pan/follow-track behavior from animated layer positions and visible ranges.
- Support camera zoom in/out keyframes independently of the followed layer motion.
- Calculate camera state, world anchors, and the plane scale needed to cover the output frame from the shared canvas mapping and framing configuration.
- Use deterministic interpolation and the animator easing functions for generated camera transitions.
- Write complete camera keyframes (frame index, pan/position, orientation/tilt, and zoom) into `AnimatorManifestVO` JSON.
- Keep projection calculations in Animator; the compositor consumes the resulting camera track and applies it to EffectCraft.

#### Edge Cases

- No animated layers produces a canonical stationary camera track.
- A configured follow target missing from the scripting manifest falls back to the mapped scene center.
- Non-finite or non-positive camera zoom uses the validated default zoom.
- Output dimensions that are zero or negative use the safe canvas mapping fallback.
- Camera keyframe times outside the composition range are clamped to valid frame indices.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICameraProjectionProtocol` |
| Methods | `compute_frame_camera_state`, `camera_state_from_motion`, `world_anchor_for_output_point`, `plane_scale_for_full_frame` |
| Input | Scripting manifest layers, animator layer tracks, camera framing config, camera motion/timeline, frame index, output size. |
| Output | Deterministic camera state/projection values and serialized camera keyframes in `AnimatorManifestVO`. |
| Error | Animator domain error for invalid framing or projection values. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Animated target layer with valid motion | Generate camera track | Camera follow keys track the target deterministically. |
| Zoom-in then zoom-out camera config | Generate camera track | Camera zoom keys preserve both transitions and frame indices. |
| No animated target | Generate camera track | Canonical stationary camera track is emitted. |
| Equal manifests and config | Generate camera track twice | Both camera tracks are byte-for-byte equivalent after serialization. |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Camera Track Determinism | 100% for equal inputs |
| Camera Keyframe Frame Accuracy | < 1 frame offset |

#### Status

**Done** — implemented in `capabilities_animator_camera_projection.rs` and `utility_animator_camera_projection.rs`; VOs in `taxonomy_animator_camera_vo.rs`. Animator runner emits `canvas_mapping`, `camera_keyframes`, `camera_motion`, `camera_framing_config` in `AnimatorManifestVO`. Acceptance tests verify determinism and frame accuracy.

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `AnimatorOrchestrator` |
| Aggregate | `AnimatorAggregate` |
| Method | `execute` |
| Request | `AnimatorRequestVO` |
| Response | `AnimatorResponseVO` containing `AnimatorManifestVO` with layer, brush, drag, and camera keyframe tracks |
| Animator-owned capabilities | `CapabilitiesCanvasMapping`, `CapabilitiesCameraProjection` |
| Downstream contract | Compositor consumes the complete manifest and applies its tracks to EffectCraft |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
