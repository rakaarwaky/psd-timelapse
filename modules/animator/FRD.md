# FRD — PSD Timelapse Animator

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Reference

- [Project PRD](../../PRD.md)
- [Scripting FRD](../scripting/FRD.md)
- [Compositor FRD](../compositor/FRD.md)
- [Shared FRD](../shared/FRD.md)
- [System FRD](../system/FRD.md)
- [Backlog](BACKLOG.md)

## System Overview

The Animator module converts the Scripting manifest into deterministic animation data for the Compositor. It generates motion keyframes, brush pressure/path data. It is the sole owner of motion and temporal logic. It does not read PSD pixels, decide layer order, composite images, or encode MP4.

```text
Scripting manifest → Animator manifest → Compositor
```

## Functional Requirements

### FR-ANIMATOR-001: Drag Path Animator

- **Description**: The Animator generates reproducible keyframes for each animated layer describing continuous movement.
- **Input**: Scripting manifest layer coordinates, source direction, and frame timing.
- **Output**: `motion_keyframes` containing explicit per-frame positions in Base Canvas Coordinates (pixels).
- **Business Rules**: Drag keyframes shall describe a continuous movement from the selected source direction to the layer's PSD-native destination. The source point lies one off-screen margin before the destination along the axis the direction names, where that margin is `max(DRAG_OFFSCREEN_MIN_DISTANCE, bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR, bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR)` over the layer's sanitized bounds, with `DRAG_OFFSCREEN_MIN_DISTANCE = 1750.0` and `DRAG_OFFSCREEN_SCALE_FACTOR = 2.2`: a small layer still enters past the frame edge, and a layer larger than the frame enters past its own extent. A `center` source names no entrance offset: the layer settles in place. The final keyframe shall hold the target position for all later frames.
- **Edge Cases**: Invalid bounds (NaN/non-finite coordinates, zero or negative dimensions) shall fall back to a sanitized linear path from the source edge.
- **Error Handling**: Missing required keyframes must reconstruct from valid neighboring boundary states.

### FR-ANIMATOR-002: Brush Path Animator

- **Description**: The Animator generates reveal progress data for objects using the `BRUSH` action.
- **Input**: Scripting manifest layer metadata (layer bounds) and reveal timing intervals; brush paths are always generated internally along the layer's longest axis.
- **Output**: `brush_keyframes` containing brush path, size, pressure progression, and frame timing.
- **Business Rules**: Pressure shall progress monotonically from unrevealed to fully revealed while the artwork alpha remains full (opacity is `1.0`).
- **Edge Cases**: Missing or invalid brush path uses a valid directional fallback along the object's longest axis.
- **Error Handling**: An unresolvable brush path reports a capability-owned validation error.

### FR-ANIMATOR-003: Manifest Writer

- **Description**: The Animator carries forward required layer metadata from Scripting.
- **Input**: Scripting manifest.
- **Output**: Animator manifest.
- **Business Rules**: It shall preserve layer IDs, names, frame ranges, animation types, and source directions from Scripting. It shall not replace the Scripting manifest's layer ordering.
- **Edge Cases**: Unknown layer metadata fields are ignored.
- **Error Handling**: Schema mismatch between Scripting output and Animator expectation stops execution with a validation error.

## API Contract

Agent operations (`AnimatorOrchestrator`):

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `read_manifest` | Scripting manifest file path (`FilePath`) | `ScriptingManifest` | Reads and validates one bounds-bearing Scripting manifest |
| `calculate_timeline` | `ScriptingManifest` | `AnimatorManifestVO`: `total_frames`, `fps`, `duration_seconds`, `layers` (keyed by layer id) | Generates keyframes per layer while preserving metadata and order |
| `write_manifest` | `AnimatorManifestVO`, output path, source PSD path (optional) | Saved JSON file path | Persists the Animator manifest for downstream stages |
| `orchestrate` | Manifest path, output path, PSD path | Saved JSON file path | Runs read → calculate → write in order |

Capability operations:

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `generate_drag_path` | `SourceDirectionVO`, target `Rect2D` bounds, reveal `FrameRangeVO` | `motion_keyframes` + `drag_keyframes` (per-frame: `frame`, `x`, `y`) | Reproducible eased movement from source edge to PSD-native center |
| `generate_brush_path` | Layer `Rect2D` bounds, reveal `FrameRangeVO` | `motion_keyframes` + `brush_keyframes` (`frame`, `pressure`, `size`, `opacity`) | Longest-axis sweep with monotonic pressure progression |
| `read_scripting_manifest` | `FilePath` | `ScriptingManifest` with `LayerManifest`: `id`, `name`, `bounds`, `visible_range`, `animation_type`, `motion`, `source_direction`, `duration`, `clip_duration` | Deserializes and validates the scripting manifest |
| `create_animator_manifest` | `AnimatorManifestVO`, output path, PSD path | JSON file path; layer entries carry carried-forward metadata plus `motion_keyframes`, `brush_keyframes`, `drag_keyframes` | Serializes one Animator manifest to disk |

Each animator layer entry (`AnimatorLayerManifestVO`) contains: `layer_id`, `name`, `animation_type`, `source_direction`, `frame_range`, `bounds`, `motion_keyframes`, `brush_keyframes`, `drag_keyframes`.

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

- Drag keyframes settle at PSD-native base-canvas coordinates.
- Brush keyframes output deterministic reveal pressure/path data.
- Animator preserves scripting manifest layer order and metadata.

## Assumptions & Constraints

- Requires valid input manifest from Scripting module.
- `compute_reveal_frame_range` returns `(reveal_start, reveal_end, clamped)`; the log-once clamp warning lives in the orchestrator (agent layer may hold state; the utility stays stateless per AES404).

## Glossary

- **Base Canvas Coordinates**: Pixel coordinates of the base canvas.
- **Motion Keyframes**: Per-frame positions (`MotionKeyframeVO`: `frame`, `x`, `y`, `opacity`).
- **Brush Keyframes**: Brush reveal data per frame (`BrushKeyframeVO`: `frame`, `pressure`, `size`, `opacity`).
- **Drag Keyframes**: Per-frame drag positions (`DragKeyframeVO`: `frame`, `x`, `y`).
